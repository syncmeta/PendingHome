#!/usr/bin/env python3
"""亚克力图纸生成(激光切割 SVG,1:1 mm)。

v2 板框 130×164 mm，四周各留 5 mm。底板承托全部九个安装孔，
顶板只使用 H1–H5。孔位直接读取 PCB，坐标系与装配方向一致。
切割线统一红色 0.1mm 描边(激光厂商通用约定)。
"""
import re
from pathlib import Path

OUT = Path(__file__).parent / "acrylic"
OUT.mkdir(exist_ok=True)

board = (OUT.parent / "cct-main.kicad_pcb").read_text()
holes = {}
for footprint in board.split('\n\t(footprint ')[1:]:
    ref = re.search(r'\(property "Reference" "(H[0-9]+)"', footprint)
    if ref:
        at = re.search(r'^\t\t\(at ([\d.-]+) ([\d.-]+)', footprint, re.M)
        holes[ref[1]] = tuple(map(float, at.groups()))
if set(holes) != {f"H{i}" for i in range(1, 10)}:
    raise ValueError("请核对 v2 安装孔 H1–H9")

PLATE_W, PLATE_H = 140, 174
TOP_HOLES = [holes[f"H{i}"] for i in range(1, 6)]
PCB_HOLES = [holes[f"H{i}"] for i in range(1, 10)]
M3 = 3.2 / 2          # M3 通孔半径
PEG = 5.5 / 2         # 挂钩孔半径(宜家 SKÅDIS 钩 ~φ4.8 / 通用洞洞板钩)

def svg(name, w, h, body):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" '
            f'viewBox="0 0 {w} {h}">\n'
            f'<g fill="none" stroke="#FF0000" stroke-width="0.1">\n')
    (OUT / name).write_text(head + body + "</g>\n</svg>\n")
    print(f"  {name}  {w}×{h}")

def rect(x, y, w, h, r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" ry="{r}"/>\n'

def circle(cx, cy, r):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}"/>\n'

def keyhole(cx, cy, flip=False):
    """葫芦孔:大孔 φ9 圆心在 (cx,cy),槽宽 4.5 延伸 8mm(默认向 -y;flip 向 +y)。
    挂 M4/M5 螺丝头(头径 ≤8.5 可穿大孔,杆 ≤4.2 滑入槽)。单一闭合轮廓。
    图纸方向 = 上墙方向,所以槽口一律朝上(向 -y),挂上去往下滑就锁住。"""
    R, rr = 4.5, 2.25
    import math
    dy = math.sqrt(R*R - rr*rr)
    s = 1 if flip else -1
    y0 = cy + s*dy
    y1 = y0 + s*8
    sweep_slot = 0 if flip else 1
    sweep_big = 0 if flip else 1
    return (f'<path d="M {cx-rr} {y0} L {cx-rr} {y1} '
            f'A {rr} {rr} 0 0 {sweep_slot} {cx+rr} {y1} L {cx+rr} {y0} '
            f'A {R} {R} 0 1 {sweep_big} {cx-rr} {y0} Z"/>\n')

def slot(cx, cy, length, width, vertical=False):
    if vertical:
        return rect(cx - width/2, cy - length/2, width, length, r=width/2)
    return rect(cx - length/2, cy - width/2, length, width, r=width/2)

# ============ 1. 顶板 140×174 ============
b = rect(0.01, 0.01, PLATE_W-0.02, PLATE_H-0.02, r=3)
for (hx, hy) in TOP_HOLES:
    b += circle(hx + 5, hy + 5, M3)
# 六个灯带插头共用长窗，右侧电源螺钉单独开窗；中间保留 7 mm 连桥。
b += rect(8, 140, 99, 21, r=3)
b += rect(114, 140, 20, 21, r=3)
svg("driver-top.svg", PLATE_W, PLATE_H, b)

# ============ 2. 底板 140×174 ============
b = rect(0.01, 0.01, PLATE_W-0.02, PLATE_H-0.02, r=3)
occupied = []
for (hx, hy) in PCB_HOLES:
    b += circle(hx + 5, hy + 5, M3)
    occupied.append((hx + 5, hy + 5, 6))
# 葫芦孔 ×2:在板子上缘(挂墙的那一头),板坐标 y=18,槽口朝上
for kx in (36, 104):
    b += keyhole(kx, 18)
    occupied.append((kx, 14, 9))
# 20mm 网格挂孔(兼容 SKÅDIS 40mm 钩距与通用单点挂钩),边距 ≥10
for gy in range(15, PLATE_H-10, 20):
    for gx in range(20, PLATE_W-10, 20):
        if any((gx-ox)**2 + (gy-oy)**2 < (orad+PEG+2)**2 for (ox, oy, orad) in occupied):
            continue
        b += circle(gx, gy, PEG)
svg("driver-bottom.svg", PLATE_W, PLATE_H, b)

# ============ 3. 共用背板 240×400 ============
# 布局自上而下:葫芦孔 → 电源 LRS-350-24 → 驱动板三明治(端子朝下)→ 绕线区
# 所有线(电源出线、灯带线、下行的传感器线)从底部离开背板。
W, H = 240, 400
b = rect(0.01, 0.01, W-0.02, H-0.02, r=5)
# 顶部葫芦孔 ×3(y=21,x=40/120/200)
for kx in (40, 120, 200):
    b += keyhole(kx, 21)
# 侧缘挂孔列(挂 SKÅDIS/洞洞板用),x=15/225,y 40~360 每 40
for gx in (15, 225):
    for gy in range(40, 370, 40):
        b += circle(gx, gy, PEG)
# —— 电源区(y 35~150):LRS-350-24 底面 215×115,腰形槽 ×4 适配未知孔位 ——
PX, PY = 12.5, 35
for (sx, sy) in [(45, 25), (170, 25), (45, 90), (170, 90)]:
    b += slot(PX + sx, PY + sy, 20, 4.5)
# 安装孔均为贯穿切割；定位角标不应送入激光刀路。
DX, DY = (W - PLATE_W) / 2, 160
for (hx, hy) in PCB_HOLES:
    b += circle(DX + 5 + hx, DY + 5 + hy, M3)
# 扎带孔对(φ3.5 ×2):传感器线(接口在上)沿两侧下行
for ty in (180, 220, 260, 300):
    for tx in (35, 205):
        b += circle(tx, ty, 1.75) + circle(tx + 6 if tx < 120 else tx - 6, ty, 1.75)
# 绕线盘上缘与夹板下缘留 7 mm。
for (px, py) in [(70, 356), (120, 356), (170, 356), (70, 382), (120, 382), (170, 382)]:
    b += circle(px, py, M3)
svg("backing-board.svg", W, H, b)

# ============ 4. 绕线桩顶盘 φ30 ×6(+2 备用) ============
b = ""
for i in range(8):
    cx = 20 + (i % 4) * 36
    cy = 20 + (i // 4) * 36
    b += circle(cx, cy, 15) + circle(cx, cy, M3)
svg("winding-discs.svg", 150, 76, b)

print("✅ SVG 输出至 acrylic/")
