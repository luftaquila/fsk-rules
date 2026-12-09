import math

from kit import Fig, GREY, NG, REQ, pill, polar

ID = "drive-guard-ends"
CAPTION = "구동 장치 보호판의 끝부분"
CLAUSE = "T 7.3.3"

# illustrative drive: large driven sprocket left, small driving sprocket right, bottoms level
R_LARGE, R_SMALL = 100, 40     # pitch radii (mm)
TEETH_LARGE, TEETH_SMALL = 36, 14
CENTRES = 290                  # horizontal centre distance
CHAIN = 7                      # half height of the chain
GAP = 16                       # chain to guard
BELOW = 8                      # correct example: ends this far below the line (text: 아래까지)
NG_ANGLES = (200, -15)         # wrong example: where the guard stops (degrees on each guard arc)

CL = (0.0, R_LARGE + CHAIN)            # the lowest horizontal line is z = 0
CS = (float(CENTRES), R_SMALL + CHAIN)
S = 0.915
W, H = 1000, 300
Z0 = 262                               # px of z = 0
LINE_X = (-138, CENTRES + 82)          # drawn extent of the lowest horizontal line
GUARD_W = 3.5                          # the guard, the member the rule is about
TEETH = GREY


def top_normal(ra: float, rb: float) -> float:
    """Angle of the common normal of the upper outer tangent of circles (CL, ra), (CS, rb)."""
    dx, dz = CS[0] - CL[0], CS[1] - CL[1]
    d = math.hypot(dx, dz)
    alpha = math.degrees(math.atan2(-dz, dx))
    return math.degrees(math.acos((ra - rb) / d)) - alpha


def loop(off: float) -> list:
    """Closed path around both sprockets at `off` from the pitch circles."""
    ra, rb = R_LARGE + off, R_SMALL + off
    phi = top_normal(ra, rb)
    pts = [polar(CS, rb, phi - (phi + 90) * i / 30) for i in range(31)]
    pts += [polar(CL, ra, 270 - (270 - phi) * i / 60) for i in range(61)]
    return pts


def sprocket(f: Fig, c, r, n, hub):
    d = 360 / n
    pts = []
    for i in range(n):
        a = i * d
        pts += [polar(c, r - 5, a - 0.18 * d), polar(c, r + 5, a - 0.1 * d), polar(c, r + 5, a + 0.1 * d),
                polar(c, r - 5, a + 0.18 * d)]
    f.poly(pts, stroke=TEETH, width=1.0, fill="#f2f2f2")
    f.circle(c, r * 0.55, stroke=TEETH, width=0.9, fill="none")
    f.circle(c, hub, stroke=GREY, width=1.2, fill="white")


def guard_points(end_l: float, end_s: float) -> list:
    """Guard: from end_l on the large arc, over the top, to end_s on the small arc."""
    ra, rb = R_LARGE + CHAIN + GAP, R_SMALL + CHAIN + GAP
    phi = top_normal(ra, rb)
    pts = [polar(CL, ra, end_l - (end_l - phi) * i / 60) for i in range(61)]
    pts += [polar(CS, rb, phi - (phi - end_s) * i / 40) for i in range(41)]
    return pts


def end_angle(c, r, side):
    """Angle on a guard arc where it reaches BELOW under the line (left or right side)."""
    a = math.degrees(math.asin((-BELOW - c[1]) / r))
    return 180 - a if side < 0 else a


def drive(f: Fig, ok: bool):
    ra, rb = R_LARGE + CHAIN + GAP, R_SMALL + CHAIN + GAP
    sprocket(f, CL, R_LARGE, TEETH_LARGE, 24)
    sprocket(f, CS, R_SMALL, TEETH_SMALL, 10)
    f.path(loop(0), closed=True, stroke="white", width=2 * CHAIN * S)
    for off in (CHAIN, -CHAIN):
        f.path(loop(off), closed=True, stroke=GREY, width=1.4)
    # the lowest horizontal line of the drive
    f.line((LINE_X[0], 0), (LINE_X[1], 0), stroke=REQ, width=1.2, dash="8 5")
    if ok:
        el, es = end_angle(CL, ra, -1), end_angle(CS, rb, 1)
        color = REQ                      # correct ends: the guard itself
    else:
        el, es = NG_ANGLES
        color = NG
    pts = guard_points(el, es)
    f.path(pts, stroke=REQ, width=GUARD_W, cap="butt")
    # guard ends coloured over their last part
    f.path(pts[:14], stroke=color, width=GUARD_W, cap="butt")
    f.path(pts[-11:], stroke=color, width=GUARD_W, cap="butt")
    if not ok:
        # the missing part down to the line
        for c, r, a0, side in ((CL, ra, el, -1), (CS, rb, es, 1)):
            a1 = end_angle(c, r, side)
            lo, hi = sorted((a0, a1))
            f.arc(c, r, lo, hi, stroke=NG, width=1.4, dash="5 4")
    return pts


def build() -> Fig:
    f = Fig(W, H)
    for i, ok in enumerate((True, False)):
        cx = 250 + 500 * i
        g = Fig(W, H, items=f.items, defs=f.defs)
        g.scale(S, (cx, Z0), (sum(LINE_X) / 2, 0))
        drive(g, ok)
        pill(f, cx, 26, kind="ok" if ok else "ng")
    return f
