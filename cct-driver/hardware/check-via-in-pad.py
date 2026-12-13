#!/usr/bin/env python3
"""用 KiCad Python 检查普通过孔的钻孔是否压到贴片焊盘。

同网络孔压盘不会触发铜间距 DRC。按实际钻径扩张贴片焊盘来筛查。
U2 封装内的专用散热孔是通孔焊盘，需单独核对钢网和背面盖油。
"""
from pathlib import Path
import sys

import pcbnew


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("cct-main.kicad_pcb")
    board = pcbnew.LoadBoard(str(path))
    vias = [(v.GetPosition(), v.GetDrillValue() // 2) for v in board.GetTracks()
            if v.Type() == pcbnew.PCB_VIA_T]
    hits = 0
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            for pos, radius in vias:
                if pad.HitTest(pos, radius):
                    print(f"{fp.GetReference()}.{pad.GetNumber()}  {pad.GetNetname()}  "
                          f"({pcbnew.ToMM(pos.x):.3f}, {pcbnew.ToMM(pos.y):.3f}) mm")
                    hits += 1
    print(f"普通过孔 {len(vias)} 颗，钻孔与贴片焊盘相交 {hits} 处")
    return int(hits != 0)


if __name__ == "__main__":
    sys.exit(main())
