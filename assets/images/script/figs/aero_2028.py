import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import AREA, Fig, GREY, INK, REQ, REQ_FILL, SMALL, TEXT, THIN  # noqa: E402
from _car import (FRONT_AXLE, REAR_AXLE, TYRE_D, TYRE_R, X_FRONT_TYRE_END, X_REAR_TYRE_END, Y_IN, Y_OUT,  # noqa: E402
                  car_plan, car_side, hr_support_ref, view)

ID = "aero-2028"
CAPTION = "공력 장치의 최대 치수 및 배치"
CLAUSE = "T 8.2.1~T 8.2.3 (2028년 도입)"

FRONT_H = 350        # 높이: 전륜 타이어 앞끝의 수직 평면보다 앞은 지면에서 350 mm보다 낮게
REAR_H = 1100        # 높이: 헤드레스트 지지부 전면의 최후방 지점의 수직 평면보다 뒤는 1,100 mm보다 낮게
                     # 높이: 그 밖의 모든 공력 장치는 타이어 최상단점의 수평 평면보다 낮게
BAND_H = 700         # 폭: 후륜 타이어 최상단점~700 mm / 700~1,100 mm
INBOARD = 150        # 폭: 최상단점~700 mm는 후륜 타이어 최내측점에서 안쪽으로 150 mm 떨어진 경계 사이
REAR_LEN = 250       # 길이: 후륜 타이어 뒤끝에서 250 mm
FRONT_LEN = 700      # 길이: 전륜 타이어 앞끝에서 700 mm
# Ahead of the front tyre plane the text sets no width limit, so that area is drawn open; front and rear track are equal, so the width plane is the tyre outer faces.

TT = TYRE_D                              # tyre-top plane
XFT = X_FRONT_TYRE_END                   # front tyre front plane
XF = XFT - FRONT_LEN                     # front limit
XR = X_REAR_TYRE_END + REAR_LEN          # rear limit
HX = hr_support_ref()[0]                 # head restraint support plane
Y_BAND = Y_IN - INBOARD                  # tyre top~700 mm width
Y_OPEN = Y_OUT + 70                      # the open front area is drawn up to here
Y_LOW = Y_OUT + 30                       # lower edge of the plan view's lower half

W, H = 1000, 640
S = 0.168                                # px per mm, both views (the plan view lies under the side view)
OX = 70 - XF * S                         # px of x = 0, both views
YG = 22 + (REAR_H + 40) * S              # side view: ground, px
YC = YG + 86 + Y_OPEN * S                # plan view: centre line, px
CAR = GREY                               # context
ZONE_W = 1.4                             # outline of the allowed areas
LIMIT = dict(stroke=REQ, width=1.6, dash="2 5")   # reference planes, dotted
DOT = 4                                  # reference point marks, px


def band_hatch(g: Fig, pts):
    """The tyre-top~700 mm band: the one hatched zone, thin blue outline."""
    g.poly(pts, stroke=REQ, width=1.2, fill=REQ_FILL)


def build() -> Fig:
    f = Fig(W, H)
    sv = view(f, S, (OX, YG))
    pv = view(f, S, (OX, YC))

    # side view: three zones
    zones = [(XF, XFT, FRONT_H), (XFT, HX, TT), (HX, XR, REAR_H)]
    for x0, x1, h in zones:                  # zones under the car
        sv.rect(x0, 0, x1, h, stroke="none", width=0, fill=AREA)
    band_hatch(sv, [(HX, TT), (XR, TT), (XR, BAND_H), (HX, BAND_H)])
    for x0, x1, h in zones:
        sv.rect(x0, 0, x1, h, stroke=REQ, width=ZONE_W, fill="none", join="miter")
    car_side(sv, lw=1.2, member=2.8, color=CAR, restraint=True)
    sv.ground(XF - sv.mm(40), XR + sv.mm(60))
    for p_ in (hr_support_ref(), (XFT, TYRE_R), (FRONT_AXLE, TT), (REAR_AXLE, TT)):
        sv.circle(p_, sv.mm(DOT), stroke="white", width=1.2, fill=REQ)
    sv.line((XF, TT), (XFT, TT), **LIMIT)    # the tyre-top plane, named over the front zone
    sv.text(((XFT + XF) / 2, TT), "타이어\n최상단점", size=TEXT, baseline="auto", dy=-6)
    sv.dim((XR, 0), (XR, REAR_H), f"{REAR_H:,} mm", offset=-70)
    sv.dim((XR, 0), (XR, BAND_H), f"{BAND_H} mm", offset=-26)
    sv.dim((XF, 0), (XF, FRONT_H), f"{FRONT_H} mm", offset=22, along=0.62)   # its value clear of the ground line
    zd = -sv.mm(24)
    for xa, xb, s_, za in ((XF, XFT, f"{FRONT_LEN} mm", (0, TYRE_R)),
                           (X_REAR_TYRE_END, XR, f"{REAR_LEN} mm", (TYRE_R, 0))):
        sv.line((xa, za[0]), (xa, zd - sv.mm(5)), stroke=INK, width=THIN)
        sv.line((xb, za[1]), (xb, zd - sv.mm(5)), stroke=INK, width=THIN)
        sv.dim((xa, zd), (xb, zd), s_, offset=0, ext=False, text_side=-1)

    # plan view under it: upper half below the tyre tops, lower half above them
    pv.poly([(XFT, 0), (XFT, Y_OUT), (XR, Y_OUT), (XR, 0)], stroke="none", width=0, fill=AREA)
    pv.poly([(XF, 0), (XFT, 0), (XFT, Y_OPEN), (XF, Y_OPEN)], stroke="none", width=0, fill=AREA)
    pv.poly([(HX, 0), (HX, -Y_OUT), (XR, -Y_OUT), (XR, 0)], stroke="none", width=0, fill=AREA)
    band_hatch(pv, [(HX, 0), (HX, -Y_BAND), (XR, -Y_BAND), (XR, 0)])
    car_plan(pv, lw=1.2, member=2.8, color=CAR, restraint=True)
    # the limits over the car; the front area has no width limit and ends open
    pv.path([(XR, 0), (XR, Y_OUT), (XFT, Y_OUT), (XFT, Y_OPEN)], stroke=REQ, width=ZONE_W, join="miter")
    pv.line((XF, 0), (XF, Y_OPEN), stroke=REQ, width=ZONE_W)
    pv.path([(XR, 0), (XR, -Y_OUT), (HX, -Y_OUT), (HX, 0)], stroke=REQ, width=ZONE_W, join="miter")
    pv.line((XF - pv.mm(16), 0), (XR + pv.mm(16), 0), stroke=INK, width=1.0, dash="14 4 3 4")
    # 150 mm inboard of the rear tyre's innermost point, dimensioned just ahead of the plane
    xg = HX - pv.mm(14)
    pv.line((REAR_AXLE - TYRE_R, -Y_IN), (xg - pv.mm(5), -Y_IN), stroke=INK, width=THIN)
    pv.line((HX - pv.mm(3), -Y_BAND), (xg - pv.mm(5), -Y_BAND), stroke=INK, width=THIN)
    for ya, yb in ((-Y_BAND, -Y_IN), (-Y_IN, -Y_BAND)):   # arrows from outside onto both lines
        pv.line((xg, ya), (xg, ya + (ya - yb) / abs(ya - yb) * pv.mm(20)), stroke=INK, width=THIN)
        pv.arrowhead((xg, ya), (xg, ya + (ya - yb)), color=INK)
    pv.line((xg, -Y_BAND), (xg, -Y_IN), stroke=INK, width=THIN)
    pv.text((xg, -(Y_IN + Y_BAND) / 2), f"{INBOARD} mm", size=SMALL, anchor="end", dx=-9, halo=True)
    # the two reference planes, through both views
    for x in (HX, XFT):
        top, bottom = sv.px((x, REAR_H + 40)), pv.px((x, -Y_LOW))
        f.line((top[0], -top[1]), (bottom[0], -bottom[1]), **LIMIT)
    # the two halves named beside them
    xn = pv.px((XR, 0))[0] + 22
    f.text((xn, -pv.px((0, Y_OUT / 2))[1]), "타이어 최상단점\n아래", size=TEXT, anchor="start")
    f.text((xn, -pv.px((0, -Y_OUT / 2))[1]), "타이어 최상단점\n위", size=TEXT, anchor="start")
    # legend beside the side view
    kx, ky = sv.px((XR, 0))[0] + 130, 56
    band_hatch(f, [(kx, -ky + 9), (kx + 34, -ky + 9), (kx + 34, -ky - 9), (kx, -ky - 9)])
    f.text((kx + 44, -ky), f"최상단점~{BAND_H} mm", size=SMALL, anchor="start")
    ky += 34
    f.rect(kx, -ky + 9, kx + 34, -ky - 9, stroke=REQ, width=ZONE_W, fill=AREA)
    f.text((kx + 44, -ky), f"{BAND_H}~{REAR_H:,} mm", size=SMALL, anchor="start")
    ky += 34
    f.items.append(f'<circle cx="{kx + 17:.1f}" cy="{ky:.1f}" r="{DOT}" fill="{REQ}"/>')
    f.text((kx + 44, -ky), "기준점", size=SMALL, anchor="start")
    return f
