#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 costs.py
./verify.sh
p=power4.kicad_pcb
d=review
mkdir -p "$d"
tmp=$(mktemp -d)
kicad-cli pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts -o "$tmp/" "$p"
kicad-cli pcb export drill --format excellon -o "$tmp/" "$p"
kicad-cli pcb export pos --units mm --format csv --side front -o "$tmp/pos.csv" "$p"
python3 review.py "$tmp"
kicad-cli pcb export svg --mode-single --page-size-mode 2 --exclude-drawing-sheet --layers F.Cu,F.Silkscreen,Edge.Cuts -o placement.svg "$p"
kicad-cli sch export pdf -o "$d/schematic.pdf" power4.kicad_sch
kicad-cli pcb render --side top --quality basic -w 1440 -h 1640 --zoom .89 -o "$d/board.png" "$p"
