import math

from kit import Fig, GREY, INK, LINE, REQ, SMALL, THIN, polar

ID = "filler-neck"
CAPTION = "연료 주입관의 최소 요구사항"
CLAUSE = "CF 2.6.1, CF 2.6.3"

BORE = 35            # CF 2.6.1 minimum inner diameter (mm)
SIGHT = 125          # CF 2.6.1 minimum vertical length of the sight tube (mm)
MAX_TILT = 30        # CF 2.6.3 maximum angle from the vertical above the sight tube's lowest point (°)

# schematic geometry (drawing units, not to scale)
TILT = 24            # drawn inclination, inside the limit
W = 60               # drawn bore
WALL = 7
L = 270              # drawn neck length above the tank
ST0, ST1 = 100, 250  # sight tube along the neck
TUBE = 26            # sight tube centre, from the neck's outer wall
R = 330              # radius of the angle dimension about the pivot
BORE_AT = 46         # station of the bore dimension along the neck
TAIL_PX = 150        # the bore dimension's tail, which carries its value


def build() -> Fig:
    f = Fig(760, 470)
    f.view(-270, -70, 400, 470, box=(10, 10, 750, 460))
    t = math.radians(TILT)
    u = (math.sin(t), math.cos(t))           # along the axis, upward
    n = (math.cos(t), -math.sin(t))          # across, to the right
    at = lambda s, w: (u[0] * s + n[0] * w, u[1] * s + n[1] * w)
    h = W / 2
    low = at(ST0, h + WALL + TUBE)           # the sight tube's lowest point
    high = at(ST1, h + WALL + TUBE)
    pivot = at(low[1] / u[1], 0)             # on the axis, at the height of the sight tube's lowest point

    # neck: wall and bore; cap
    f.poly([at(-40, -h - WALL), at(L, -h - WALL), at(L, h + WALL), at(-40, h + WALL)], stroke=GREY, width=1.6, fill="#d6d6d6")
    f.poly([at(-40, -h), at(L, -h), at(L, h), at(-40, h)], stroke="none", width=0, fill="white")
    f.poly([at(L, -h - WALL - 8), at(L, h + WALL + 8), at(L + 24, h + WALL + 8), at(L + 24, -h - WALL - 8)],
           stroke=GREY, width=1.4, fill="#8f8f8f")
    # sight tube on the right side, joined at both ends
    f.line(at(ST0, h + WALL), low, stroke=GREY, width=1.8)
    f.line(at(ST1, h + WALL), high, stroke=GREY, width=1.8)
    f.poly([at(ST0, h + WALL + TUBE - 6), at(ST1, h + WALL + TUBE - 6), at(ST1, h + WALL + TUBE + 6),
            at(ST0, h + WALL + TUBE + 6)], stroke=GREY, width=1.8, fill="#f2f2f2")
    # tank over the neck's lower end
    f.poly([(-260, 0), (390, 0), (390, -60), (-260, -60)], stroke=GREY, width=LINE, fill="#f2f2f2")

    # 1. inclination: the angle between the vertical through the pivot and the neck's centre line
    f.line(pivot, polar(pivot, R + 18, 90), stroke=INK, width=1.0, dash="6 4")
    f.line(at(-10, 0), polar(pivot, R + 18, 90 - TILT), stroke=INK, width=1.0, dash="16 5 3 5")
    f.angle(pivot, R, 90 - TILT, 90, f"{MAX_TILT}° max.", color=REQ, label_r=R + f.mm(22))

    # 2. bore: a diameter across the neck, arrows from outside, the value on the tail to the left
    a, b = at(BORE_AT, -h), at(BORE_AT, h)
    (ax, ay), (bx, by) = f.px(a), f.px(b)
    L_px = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L_px, (by - ay) / L_px
    tail = f.unpx((ax - ux * TAIL_PX, ay - uy * TAIL_PX))
    end = f.unpx((bx + ux * 24, by + uy * 24))
    f.line(tail, end, stroke=REQ, width=THIN)
    f.arrowhead(a, tail, color=REQ)
    f.arrowhead(b, end, color=REQ)
    mid = f.unpx((ax - ux * (TAIL_PX + 30) / 2, ay - uy * (TAIL_PX + 30) / 2))
    f.text(mid, f"⌀{BORE} mm min.", size=SMALL, color=REQ, rotate=-TILT, dy=-13)

    # 3. sight tube: vertical length between its ends
    x = high[0] + 105
    for p in (low, high):
        f.line((p[0] + 10, p[1]), (x + 10, p[1]), stroke=REQ, width=THIN)
    f.dim((x, low[1]), (x, high[1]), f"{SIGHT} mm min.", offset=0, ext=False, color=REQ, text_side=-1)

    # part names
    top = at(ST1, h + WALL + TUBE + 6)
    f.leader(top, "사이트 튜브", (top[0] + 46, top[1] + 44), anchor="start", size=SMALL)
    f.leader((-150, 0), "연료 탱크 상단", (-196, 44), anchor="end", size=SMALL, arrow=True)
    return f
