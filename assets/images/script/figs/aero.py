import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import AREA, Fig, GREY, INK, NG, NG_FILL, REQ, REQ_FILL2, SMALL, TEXT, THIN  # noqa: E402
from _car import (REAR_AXLE, X_FRONT_TYRE_END, X_REAR_TYRE_END, Y_IN, Y_OUT,  # noqa: E402
                  car_plan, car_side, hr_rearmost, view)

ID = "aero"
CAPTION = "공력 장치의 최대 치수 및 배치"
CLAUSE = "T 8.2.1~T 8.2.3"

FRONT_HIDE_H = 250     # 전면부: 250 mm 초과 높이에서 전륜 휠과 타이어를 가려서는 안 된다
BETWEEN_H = 500        # 바퀴 사이: 전륜과 후륜 중심선 사이 500 mm 초과 불가
MAX_H = 1200           # 후면부: 높이 1.2 m 초과 불가 (모든 공력 장치에 적용)
MAX_H_LABEL = "1,200 mm"     # the text says 1.2 m; figures write lengths in mm
BODY_HALF = 400        # 바퀴 사이: 차량 중심선에서 좌우 400 mm 이내의 차체는 제외
FRONT_LEN = 700        # 길이: 전륜 타이어 앞끝에서 700 mm
REAR_LEN = 250         # 길이: 후륜 타이어 뒤끝에서 250 mm
# Where the text is silent: above 250 mm the front area narrows to the front tyres' inner faces, 전면부 and 후면부 end at the wheel centre lines, and above 500 mm the rear area reaches the head restraint.

XF = X_FRONT_TYRE_END - FRONT_LEN        # front limit
XR = X_REAR_TYRE_END + REAR_LEN          # rear limit
XH = hr_rearmost()
FA, RA = 0, REAR_AXLE                    # wheel centre lines
X0, X1 = XF - 30, XR + 30                # drawn length range

W, H = 1000, 640
GAP = 34                                 # between the two columns, px
S = (W - 2 * 14 - GAP) / 2 / (X1 - X0)   # px per mm, plan views
COL_W = (X1 - X0) * S
COL_X = [14, 14 + COL_W + GAP]           # px of X0 in each column
HALF = (Y_OUT + 45) * S                  # half height of a plan view, px
TITLE = 30                               # a title line above each view, px
ROW_Y = [TITLE + HALF + 4, TITLE + 2 * HALF + 40 + TITLE + HALF + 4]   # centre line of the plans in each row, px
SS = 0.097                               # px per mm, side view (smaller: its heights are named beside it)
TOP_Z = 1340                             # drawn height of the side view
CAR = GREY                               # context
ZONE_W = 1.4                             # outline of the allowed areas


def sym(half):
    """Mirror a left-half outline (x, y >= 0) about the centre line."""
    return half + [(x, -y) for x, y in reversed(half)]


BANDS = [
    # key, low, high, label
    ("low", 0, FRONT_HIDE_H, f"{FRONT_HIDE_H} mm max."),
    ("mid", FRONT_HIDE_H, BETWEEN_H, f"{FRONT_HIDE_H}~{BETWEEN_H} mm"),
    ("high", BETWEEN_H, MAX_H, f"{BETWEEN_H}~{MAX_H_LABEL}"),
]


def plan_zones(band):
    """(allowed areas, bodywork-only areas) of a band in plan view."""
    if band == "low":
        return [sym([(XF, 0), (XF, Y_OUT), (RA, Y_OUT), (RA, Y_IN), (XR, Y_IN), (XR, 0)])], []
    if band == "mid":
        return [sym([(XF, 0), (XF, Y_IN), (FA, Y_IN), (FA, Y_OUT), (RA, Y_OUT), (RA, Y_IN),
                     (XR, Y_IN), (XR, 0)])], []
    front = sym([(XF, 0), (XF, Y_IN), (FA, Y_IN), (FA, 0)])
    rear = sym([(XH, 0), (XH, Y_IN), (XR, Y_IN), (XR, 0)])
    body = sym([(FA, 0), (FA, BODY_HALF), (XH, BODY_HALF), (XH, 0)])
    return [front, rear], [body]


def side_zones(band):
    """(allowed, bodywork-only) side extents of a band."""
    if band == "high":
        return [(XF, FA), (XH, XR)], [(FA, XH)]
    return [(XF, XR)], []


def body_zone(g: Fig, pts):
    """The bodywork-only zone: blue cross hatch, blue outline."""
    g.poly(pts, stroke=REQ, width=1.2, fill=REQ_FILL2)


def title(f: Fig, x_px: float, y_px: float, s: str) -> None:
    f.text((x_px, -y_px), s, size=TEXT)


def plan(f: Fig, x_px: float, y_px: float, band, label) -> Fig:
    """One height band in plan view: allowed area, car, vehicle centre line."""
    title(f, x_px + ((FA + RA) / 2 - X0) * S, y_px - HALF - TITLE / 2, label)   # centred between the axles
    p = view(f, S, (x_px, y_px), (X0, 0))
    allowed, body = plan_zones(band)
    for pts in allowed:
        p.poly(pts, stroke="none", width=0, fill=AREA)
    for pts in body:
        body_zone(p, pts)
    car_plan(p, lw=1.1, member=2.6, color=CAR, restraint=True)
    for pts in allowed:
        p.poly(pts, stroke=REQ, width=ZONE_W, fill="none", join="miter")
    p.line((X0, 0), (X1, 0), stroke=INK, width=1.0, dash="16 5 3 5")
    return p


def side_key(f: Fig, x_px: float, ground_px: float) -> None:
    """The three bands on the car in side view, with their heights and the parts along the car."""
    g = view(f, SS, (x_px, ground_px), (XF, 0))
    g.rect(XF, MAX_H, XR, TOP_Z, stroke="none", width=0, fill=NG_FILL)      # above 1,200 mm: none
    g.line((XF, MAX_H), (XR, MAX_H), stroke=NG, width=1.2)
    for band, lo, hi, _ in BANDS:                                          # zones under the car
        allowed, body = side_zones(band)
        for x0, x1 in allowed:
            g.rect(x0, lo, x1, hi, stroke=REQ, width=ZONE_W, fill=AREA, join="miter")
        for x0, x1 in body:
            body_zone(g, [(x0, lo), (x1, lo), (x1, hi), (x0, hi)])
    car_side(g, lw=1.1, member=2.6, color=CAR, restraint=True)
    g.ground(XF - g.mm(20), XR + g.mm(20), depth_px=6)
    # the three heights as dimensions from the ground, side by side in front of the car
    for k, (z, s) in enumerate(((FRONT_HIDE_H, f"{FRONT_HIDE_H} mm"), (BETWEEN_H, f"{BETWEEN_H} mm"),
                                (MAX_H, MAX_H_LABEL))):
        x = XF - g.mm(22 + 44 * k)
        g.line((x - g.mm(6), z), (XF, z), stroke=INK, width=THIN)
        # a value longer than its dimension stands clear of the ground line instead of centred on it
        g.dim((x, 0), (x, z), s, offset=0, ext=False, text_side=1,
              along=max(0.5, (len(s) * SMALL * 0.27 + 6) / (z * SS)))
    # under the ground: first the two length limits, then, clear of their lines, the parts along the car
    yd = -g.mm(30)
    for xa, xb, s in ((XF, X_FRONT_TYRE_END, f"{FRONT_LEN} mm"), (X_REAR_TYRE_END, XR, f"{REAR_LEN} mm")):
        for xx in (xa, xb):
            g.line((xx, -g.mm(8)), (xx, yd - g.mm(6)), stroke=INK, width=THIN)
        g.dim((xa, yd), (xb, yd), s, offset=0, ext=False, text_side=-1, outside=xb - xa < 400,
              along=0.5 if xb - xa >= 400 else -0.9)
    yb = yd - g.mm(58)
    g.line((XF, yb), (XR, yb), stroke=INK, width=THIN)
    for xx in (XF, FA, RA, XR):
        g.line((xx, yb - g.mm(6)), (xx, yb + g.mm(6)), stroke=INK, width=THIN)
    for xa, xb, s in ((XF, FA, "전면부"), (FA, RA, "바퀴 사이"), (RA, XR, "후면부")):
        g.text(((xa + xb) / 2, yb), s, size=TEXT, baseline="hanging", dy=9)


def build() -> Fig:
    f = Fig(W, H)
    plan(f, COL_X[0], ROW_Y[0], "low", BANDS[0][3])
    plan(f, COL_X[1], ROW_Y[0], "mid", BANDS[1][3])
    p = plan(f, COL_X[0], ROW_Y[1], "high", BANDS[2][3])
    # 400 mm to each side of the vehicle centre line
    xd = FA + 300
    for sg in (1, -1):
        p.line((xd, 0), (xd, sg * BODY_HALF), stroke=INK, width=THIN)
        p.arrowhead((xd, sg * BODY_HALF), (xd, 0), color=INK)
        p.arrowhead((xd, 0), (xd, sg * BODY_HALF), color=INK)
        p.text((xd, sg * BODY_HALF / 2), f"{BODY_HALF} mm", size=SMALL, anchor="start", dx=9, halo=True)
    # legend for the cross hatch, under that plan
    yy = ROW_Y[1] + HALF + 18
    body_zone(f, [(COL_X[0] + 4, -yy + 10), (COL_X[0] + 40, -yy + 10), (COL_X[0] + 40, -yy - 10), (COL_X[0] + 4, -yy - 10)])
    f.text((COL_X[0] + 50, -yy), "차체만 허용", anchor="start")
    # the side view in the fourth place
    side_key(f, COL_X[1] + 140, ROW_Y[1] + HALF - 72)
    return f
