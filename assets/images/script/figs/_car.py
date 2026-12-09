from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import Fig, GREY, INK, _f  # noqa: E402
import _geom as G  # noqa: E402

Point = tuple[float, float]

# wheels
TYRE_D = 510
TYRE_R = TYRE_D / 2
TYRE_W = 200
RIM_D = 330
WHEELBASE = 1650
TRACK = 1200                       # front = rear
FRONT_AXLE, REAR_AXLE = 0, WHEELBASE
Y_IN = TRACK / 2 - TYRE_W / 2      # inner face of the tyres
Y_OUT = TRACK / 2 + TYRE_W / 2     # outer face
X_FRONT_TYRE_END = -TYRE_R         # front end of the front tyres
X_REAR_TYRE_END = WHEELBASE + TYRE_R
TYRE_FILL = "#cfcfcf"
RIM_FILL = "#f4f4f4"

# frame, side view
FLOOR_Z = 45
FB_BOTTOM, FB_TOP = (-350, 105), (-350, 322)        # front bulkhead, its top at the upper side impact member's height
FH_BASE, FH_TOP = (430, FLOOR_Z), (366, 588)        # front hoop, leaning forward
FH_NODE_Z = 530                                     # the rails join the front hoop here, below its top
MH_BASE, MH_TOP = (1190, FLOOR_Z), (1222, 1180)     # main hoop
SIS_Z = 322                                         # upper side impact member, centre line at the front hoop
NODE_Z = 328                                        # the one node on the main hoop where the cockpit members (rail, upper
                                                    # side impact member, diagonal) and the rear frame meet
RAIL_Z = (460, NODE_Z)                              # frame rail above the upper member, at the front hoop and at the main hoop
BRACE_Z = 1030                                      # the main hoop bracing leaves the hoop here
REAR_RAIL_Z = 425                                   # the upper rear rail rises from the node to the bracing's foot and
                                                    # runs level from there to the rear end
RT, RB = (1840, REAR_RAIL_Z), (1840, 125)           # rearmost structure: top and bottom node
IA = [FB_TOP, (-570, 295), (-545, 125), FB_BOTTOM]  # impact attenuator


def fh(z: float) -> Point:
    return G.at_y(FH_BASE, FH_TOP, z)


def mh(z: float) -> Point:
    return G.at_y(MH_BASE, MH_TOP, z)


BF = (1560, REAR_RAIL_Z)                            # the main hoop bracing lands here, on the upper rear rail
BV = (BF[0], 120)                                   # foot of the vertical under it; the lower rear rail rises to here
FH_NODE = fh(FH_NODE_Z)                             # the front hoop's top stands a little above this node
MEMBERS = dict(
    front_bulkhead=[FB_BOTTOM, FB_TOP],
    front_upper=[FB_TOP, FH_NODE],
    front_lower=[FB_BOTTOM, FH_BASE],
    front_horizontal=[FB_TOP, fh(SIS_Z)],
    front_diagonal=[FB_TOP, FH_BASE],
    front_hoop=[FH_BASE, FH_TOP],
    cockpit_rail=[fh(RAIL_Z[0]), mh(RAIL_Z[1])],            # joins the front hoop below the front rails' node, ends in the node
    sis_upper=[fh(SIS_Z), mh(NODE_Z)],
    sis_lower=[FH_BASE, MH_BASE],
    sis_diagonal=[FH_BASE, mh(NODE_Z)],
    main_hoop=[MH_BASE, MH_TOP],
    brace=[mh(BRACE_Z), BF],
    rear_upper=[mh(NODE_Z), BF, RT],
    rear_lower=[MH_BASE, BV, RB],
    rear_vertical=[BF, BV],
    rear_diagonals=[mh(NODE_Z), BV, RT],
    rear=[RB, RT],
)
PRIMARY = list(MEMBERS.values())
SIDE_IMPACT = [MEMBERS[k] for k in ("sis_upper", "sis_lower", "sis_diagonal")]
HEAD = (1005, 735)                                  # where the driver's helmet sits (centre), and its tilt
HEAD_TILT = 4

# frame, front view
HOOP_HALF = [(-270, FLOOR_Z), (-330, SIS_Z), (-165, MH_TOP[1])]   # main hoop, left half from the floor: straight legs up to the arch


def arch_bend(leg_from: Point, corner: Point) -> float:
    """Bend radius that turns the hoop's two top corners into one continuous arch without a flat top."""
    lean = math.atan2(corner[0] - leg_from[0], corner[1] - leg_from[1])     # leg from the vertical, inwards
    return abs(corner[0]) * math.tan((math.pi / 2 + lean) / 2) * 0.995


HOOP_BEND = arch_bend(HOOP_HALF[-2], HOOP_HALF[-1])


def hoop_front() -> list[Point]:
    """Main hoop outline in front view, from the left foot over the top to the right foot."""
    raw = HOOP_HALF + [(-x, y) for x, y in reversed(HOOP_HALF)]
    pts = []
    for i, p in enumerate(raw):
        if p[1] == MH_TOP[1]:
            pts += G.fillet(raw[i - 1], p, raw[(i + 1) % len(raw)], HOOP_BEND)
        else:
            pts.append(p)
    return pts


def hoop_half_width(z: float) -> float:
    """Half width of the main hoop's centre line at height z (straight parts)."""
    for a, b in zip(HOOP_HALF, HOOP_HALF[1:]):
        if a[1] <= z <= b[1]:
            return -G.at_y(a, b, z)[0]
    raise ValueError(z)


def tyre_front(sgn: int) -> list[Point]:
    x0, x1 = sorted((sgn * Y_IN, sgn * Y_OUT))
    return G.rounded([(x0, 0), (x1, 0), (x1, TYRE_D), (x0, TYRE_D)], 40)


# envelopes (T 1.1.16, T 1.1.18)
def rollover_side() -> list[Point]:
    """Rollover protection envelope in side view, including the planes over the concave sections."""
    return [FB_BOTTOM, FB_TOP, FH_TOP, MH_TOP, RT, RB, MH_BASE, FH_BASE]


def lower_boundary() -> list[Point]:
    """Lower boundary of the rollover envelope in side view, extended level beyond its ends."""
    return [(-3000, FB_BOTTOM[1]), FB_BOTTOM, FH_BASE, MH_BASE, RB, (5000, RB[1])]


def surface_side() -> list[Point]:
    """Surface envelope in side view: the rollover envelope plus the volume spanned by the main hoop top, tyres, front bulkhead top and rearmost structure."""
    pts = rollover_side() + G.circle_pts((FRONT_AXLE, TYRE_R), TYRE_R) + G.circle_pts((REAR_AXLE, TYRE_R), TYRE_R)
    above = lower_boundary() + [(5000, 4000), (-3000, 4000)]
    return G.clip(list(reversed(above)), G.hull(pts))


def surface_front() -> list[Point]:
    pts = hoop_front() + tyre_front(-1) + tyre_front(1)
    window = [(-3000, FLOOR_Z), (3000, FLOOR_Z), (3000, 4000), (-3000, 4000)]
    return G.clip(G.hull(pts), window)


# head restraint on the main hoop (side view): padding, then its support plate
HR_Z = (640, 850)
HR_PAD = (68, 28)                                    # padding: front and rear face, mm ahead of the hoop's centre line
HR_PLATE = (28, 16)                                  # support plate


def hr_support_ref() -> Point:
    """Rearmost point of the front face of the head restraint support (no padding)."""
    return (mh(HR_Z[1])[0] - HR_PLATE[0], HR_Z[1])


def hr_rearmost() -> float:
    """Rearmost face of the head restraint without its padding."""
    return mh(HR_Z[1])[0] - HR_PLATE[1]


# bodywork, side view
NOSE = (-640, 235)
COWL = (420, 594)                                    # top of the cowl ahead of the cockpit
FAIRING = (mh(665)[0], 665)                          # body top at the main hoop
BODY_Z = 45                                          # underside
_TOP_FRONT = G.bezier(NOSE, [((-640, 300), (-590, 372), (-470, 400)), ((-330, 432), (-150, 468), (0, 487)),
                             ((150, 506), (290, 580), COWL)])
_RIM = G.bezier(COWL, [((468, 599), (500, 520), (560, 468)), ((640, 404), (800, 400), (930, 400)),
                       ((1040, 400), (1110, 520), (1182, 640)), (FAIRING,)])
_REAR = G.bezier(FAIRING, [((1285, 700), (1390, 668), (1500, 615)), ((1680, 530), (1840, 478), (1960, 440)),
                           ((2012, 424), (2022, 330), (1992, 268)), ((1962, 206), (1860, 112), (1760, 82)),
                           ((1700, 64), (1620, BODY_Z), (1500, BODY_Z)), ((-250, BODY_Z),),
                           ((-430, BODY_Z), (-640, 120), NOSE)])
PROFILE = _TOP_FRONT + _RIM[1:] + _REAR[1:-1]
TAIL_X = 2012
BODY_BRACE_FOOT = (BF[0], G.y_at(_REAR[:41], BF[0]))   # where the main hoop bracing meets the bodywork

# bodywork, plan view (left half, nose to tail)
_PLAN = G.bezier((NOSE[0], 0), [((-640, 92), (-560, 168), (-420, 188)), ((-200, 218), (150, 252), (420, 292)),
                                ((560, 314), (700, 345), (860, 345)), ((1215, 345),),
                                ((1400, 345), (1620, 292), (1800, 250)), ((1930, 220), (2015, 170), (2015, 0))])
_OPENING = G.bezier((440, 0), [((440, 150), (485, 218), (600, 228)), ((800, 244), (1000, 258), (1100, 258)),
                               ((1166, 258), (1188, 200), (1188, 0))])
# arm pick-ups on the body (x): to each wheel one arm runs almost straight across and one is swept towards the cockpit
ARMS = {FRONT_AXLE: (-40, 215), REAR_AXLE: (REAR_AXLE - 235, REAR_AXLE)}
W_ARM = 2.0             # arms in plan view

# bodywork, rear view (left half from the centre of the floor)
BODY_REAR_TOP = 676
_REAR_HALF = G.bezier((0, BODY_Z), [((240, BODY_Z),), ((312, BODY_Z), (345, 160), (345, 300)),
                                    ((345, 430), (312, 560), (245, 638)), ((205, 668), (100, BODY_REAR_TOP), (0, BODY_REAR_TOP))])
ARMS_REAR = [(110, 128), (392, 410)]   # lower and upper wishbone: height at the body, height at the upright


def rear_body_edge(z: float) -> float:
    """Half width of the rear bodywork at height z (rear view): where a wishbone leaves it."""
    xs = [a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1])
          for a, b in zip(_REAR_HALF, _REAR_HALF[1:]) if a[1] != b[1] and min(a[1], b[1]) <= z <= max(a[1], b[1])]
    return max(xs)

W_MEMBER = 3.0          # frame members as lines (kit scales to the structure weight)
W_BODY = 1.3            # bodywork outline
W_TYRE = 2.2            # tyre outline


def sym(half: list[Point]) -> list[Point]:
    """Closed outline from a half given for y >= 0, ends on the centre line."""
    return half + [(x, -y) for x, y in reversed(half[1:-1])]


def view(f: Fig, s: float, origin_px: Point, origin_mm: Point = (0, 0), mirror: bool = False) -> Fig:
    """A second transform drawing into the same canvas as `f`; `mirror` shows the car facing right."""
    g = Fig(f.width, f.height, items=f.items, defs=f.defs, mirror=mirror)
    g.scale(s, origin_px, origin_mm)
    return g


def clipped(f: Fig, region: list[Point], draw) -> None:
    """Run draw() and show only what falls inside the polygon `region` (drawing mm)."""
    i0 = len(f.items)
    draw()
    inner = "\n".join(f.items[i0:])
    del f.items[i0:]
    key = f"clip{len(f.defs)}"
    d = " ".join(("M" if i == 0 else "L") + f"{_f(x)},{_f(y)}" for i, (x, y) in enumerate(map(f.px, region))) + " Z"
    f.defs[key] = f'<clipPath id="{key}"><path d="{d}"/></clipPath>'
    f.items.append(f'<g clip-path="url(#{key})">\n{inner}\n</g>')


# drawing: frame
def tyres_side(f: Fig, color=GREY, width=1.4, fill="none", solid=False) -> None:
    """Tyres as plain thin circles, or with `solid` as the wheels of the whole-car figures."""
    for cx in (FRONT_AXLE, REAR_AXLE):
        if solid:
            wheel_side(f, cx)
        else:
            f.circle((cx, TYRE_R), TYRE_R, stroke=color, width=width, fill=fill)


def frame_side(f: Fig, color=GREY, width=W_MEMBER, members=None, attenuator=True) -> None:
    """The frame as lines; the impact attenuator ahead of it as a thin outline."""
    if attenuator:
        f.path(IA, stroke=GREY, width=1.4)
    for m in PRIMARY if members is None else members:
        f.path(m, stroke=color, width=width)


def hoop_front_view(f: Fig, color=GREY, width=W_MEMBER, tyres=True, solid=False) -> None:
    """Main hoop closed along the chassis floor, between the tyres (front view); `solid` draws solid tyres."""
    if tyres:
        for sgn in (-1, 1):
            if solid:
                f.path(tyre_front(sgn), closed=True, stroke=INK, width=W_TYRE, fill=TYRE_FILL)
            else:
                f.path(tyre_front(sgn), closed=True, stroke=GREY, width=1.4)
    f.path(hoop_front(), closed=True, stroke=color, width=width)


# drawing: car
def wheel_side(f: Fig, cx: float, color=GREY, tyre_color=INK, tyre_lw=W_TYRE) -> None:
    c = (cx, TYRE_R)
    f.circle(c, TYRE_R, stroke=tyre_color, width=tyre_lw, fill=TYRE_FILL)
    f.circle(c, RIM_D / 2, stroke=color, width=1.2, fill=RIM_FILL)
    f.circle(c, 28, stroke="none", fill=color)


def head_restraint(f: Fig, color=GREY, lw=W_BODY) -> None:
    z0, z1 = HR_Z
    for (a, b), fill in ((HR_PAD, "#e9e9e9"), (HR_PLATE, color)):
        f.poly([(mh(z0)[0] - a, z0), (mh(z1)[0] - a, z1), (mh(z1)[0] - b, z1), (mh(z0)[0] - b, z0)],
               stroke=color, width=lw, fill=fill)


def car_side(f: Fig, color=GREY, lw=W_BODY, member=W_MEMBER, restraint=False, tyre_color=INK) -> None:
    """The car in side view; `restraint` adds the head restraint."""
    if restraint:
        head_restraint(f, color, lw)
    f.path(PROFILE, closed=True, stroke=color, width=lw)
    f.line(FAIRING, MH_TOP, stroke=color, width=member)
    f.line(mh(BRACE_Z), BODY_BRACE_FOOT, stroke=color, width=member)
    for cx in (FRONT_AXLE, REAR_AXLE):
        wheel_side(f, cx, color, tyre_color)


def body_half_width(x: float) -> float:
    return G.y_at(_PLAN, x)


def tyre_plan(f: Fig, xc: float, sgn: int, tyre_color=INK, lw=W_TYRE) -> None:
    yc = sgn * TRACK / 2
    f.poly(G.rounded([(xc - TYRE_R, yc - TYRE_W / 2), (xc + TYRE_R, yc - TYRE_W / 2),
                      (xc + TYRE_R, yc + TYRE_W / 2), (xc - TYRE_R, yc + TYRE_W / 2)], 40),
           stroke=tyre_color, width=lw, fill=TYRE_FILL)


def car_plan(f: Fig, color=GREY, lw=W_BODY, member=W_MEMBER, restraint=False, tyre_color=INK) -> None:
    """The car in plan view; `restraint` adds the head restraint."""
    for sg in (1, -1):
        for xw, picks in ARMS.items():
            for xb in picks:
                f.line((xw, sg * (Y_IN + 20)), (xb, sg * (body_half_width(xb) - 6)), stroke=color, width=W_ARM)
    f.path(sym(_PLAN), closed=True, stroke=color, width=lw, fill="none")
    f.path(sym(_OPENING), closed=True, stroke=color, width=lw, fill="none")
    xh = mh(750)[0]
    if restraint:
        f.rect(xh - HR_PAD[0], -95, xh - HR_PLATE[1], 95, stroke=color, width=lw, fill="#e9e9e9")
    for sg in (1, -1):
        f.line((mh(BRACE_Z)[0], sg * 170), (BF[0], sg * 205), stroke=color, width=member)
    f.line((xh, -hoop_half_width(SIS_Z)), (xh, hoop_half_width(SIS_Z)), stroke=color, width=member)
    for sg in (1, -1):
        for xw in (FRONT_AXLE, REAR_AXLE):
            tyre_plan(f, xw, sg, tyre_color)


def car_rear(f: Fig, color=GREY, lw=W_BODY, member=W_MEMBER, tyre_color=INK) -> None:
    """The car seen from behind: bodywork, main hoop, wishbones and rear wheels."""
    body = _REAR_HALF + [(-x, z) for x, z in reversed(_REAR_HALF[1:-1])]
    f.path(body, closed=True, stroke=color, width=lw, fill="white")
    z0 = 640                                              # the hoop leaves the bodywork here
    arch = [p for p in hoop_front() if p[1] > z0]
    f.path([(-hoop_half_width(z0), z0)] + arch + [(hoop_half_width(z0), z0)], stroke=color, width=member)
    for sg in (1, -1):
        for za, zb in ARMS_REAR:                           # from the body's outer face to the wheel
            f.line((sg * rear_body_edge(za), za), (sg * (Y_IN + 10), zb), stroke=color, width=2.0)
        f.path(tyre_front(sg), closed=True, stroke=tyre_color, width=W_TYRE, fill=TYRE_FILL)
