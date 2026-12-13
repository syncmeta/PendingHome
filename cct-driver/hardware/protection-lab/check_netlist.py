"""Compare a KiCad XML schematic export to every numbered pad and the lab BOM."""
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew

here = Path(__file__).resolve().parent
xml = ET.parse(sys.argv[1])
components = {c.get("ref"): (c.findtext("value"), c.findtext("footprint"))
              for c in xml.findall("./components/comp")}
pins = {(node.get("ref"), node.get("pin")): net.get("name")
        for net in xml.findall("./nets/net") for node in net.findall("node")
        if not net.get("name").startswith("unconnected-")}

with (here / "bom.csv").open() as f:
    bom = {r["Reference"]: (r["Value"], r["Footprint"]) for r in csv.DictReader(f)}
board = pcbnew.LoadBoard(str(here / "branch-guard.kicad_pcb"))
footprints = {}
connected = set()
for fp in board.GetFootprints():
    ref = fp.GetReference()
    footprints[ref] = (fp.GetValue(), fp.GetFPIDAsString())
    for pad in fp.Pads():
        if not pad.GetNumber():
            continue
        key = (ref, pad.GetNumber())
        # All nine thermal drills share U1.25 with the exposed pad.
        if pad.GetNetname() != pins.get(key, ""):
            sys.exit(f"{key}: PCB {pad.GetNetname()} vs schematic {pins.get(key)}")
        if pad.GetNetname():
            connected.add(key)
if connected != set(pins):
    sys.exit(f"Missing pads: {set(pins) - connected}")
for name, entries in [("PCB", footprints), ("BOM", bom)]:
    if components != entries:
        sys.exit(f"{name}: {set(components.items()) ^ set(entries.items())}")
print(f"Matched {len(components)} components, {len(connected)} connections, "
      f"{len(set(pins.values()))} nets")
