import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig, GREY, INK, REQ, REQ_FILL, SMALL, THIN, _f  # noqa: E402
import _car as C  # noqa: E402
import _geom as G  # noqa: E402
import _helmet_shape as HS  # noqa: E402

ID = "side-impact"
CAPTION = "측면 충격 구조"
CLAUSE = "T 3.15.1"

BAND_2027 = (300, 350)        # T 3.15.1: upper member centre line above the ground, driver seated
BAND_2028 = (240, 320)        # T 3.15.1 (2028): above the lowest point inside the chassis
LOWEST = C.FLOOR_Z + 13       # lowest point inside the chassis between the hoops: top of the lower member
# Drawn thicker than the ranges to read in print (mm above the ground); edges are offset so that the lowest point inside the chassis does not look fixed.
DRAWN_2027 = (295, 385)
DRAWN_2028 = (275, 415)

SCALE = 0.30
X_2027 = (-680, -820)         # dimension lines in front of the car: 300 mm, 350 mm
X_2028 = (1960, 2105)         # dimension lines behind the car: 240 mm, 320 mm
ALT = "#d9730d"                # the second range (2028): orange, hatched the other way


def build() -> Fig:
    f = Fig(1000, 460)
    f.scale(SCALE, (20 + (-X_2027[1] + 70) * SCALE, 392))
    lo, hi = DRAWN_2027
    a, b = DRAWN_2028
    f.line((X_2027[1] - 40, 0), (X_2028[1] + 40, 0), stroke=GREY, width=THIN)
    HS.draw(f, C.HEAD, rot=C.HEAD_TILT, stroke=GREY, width=1.5)
    C.tyres_side(f)
    # each range as a band running to its own dimensions: 2028 behind the car, 2027 in front
    xr, xl = X_2028[1] + 15, X_2027[1] - 15
    f.hatch([(C.fh(a)[0], a), (xr, a), (xr, b), (C.fh(b)[0], b)], spacing=8, angle=-45, color=ALT, width=1.1)
    for z in (a, b):
        f.line((C.fh(z)[0], z), (xr, z), stroke=ALT, width=1.1)
    band = [(xl, lo), (C.mh(lo)[0], lo), (C.mh(hi)[0], hi), (xl, hi)]
    f.hatch(band, spacing=8, angle=45, color=REQ, width=1.1)
    for z in (lo, hi):
        f.line((xl, z), (C.mh(z)[0], z), stroke=REQ, width=1.1)
    C.frame_side(f, members=[m for m in C.PRIMARY if m not in C.SIDE_IMPACT])
    C.frame_side(f, REQ, members=C.SIDE_IMPACT, attenuator=False)
    # member names
    f.leader((600, G.y_at(C.MEMBERS["sis_upper"], 600)), "상부 부재", (540, 510), anchor="start", color=REQ)
    xd = 800
    zd = C.FLOOR_Z + (C.NODE_Z - C.FLOOR_Z) * (xd - C.FH_BASE[0]) / (C.mh(C.NODE_Z)[0] - C.FH_BASE[0])
    f.leader((xd, zd), "대각 부재", (860, 118), anchor="start", color=REQ)
    f.leader((1060, C.FLOOR_Z), "하부 부재", (1250, -92), anchor="start", color=REQ)
    f.leader((C.FH_BASE[0] + 30, LOWEST), "섀시 내부 최저점", (C.FH_BASE[0] + 60, -92), anchor="start", dot=True)
    # 2027: from the ground, in front of the car
    for z, x, v in ((lo, X_2027[0], BAND_2027[0]), (hi, X_2027[1], BAND_2027[1])):
        f.dim((x, 0), (x, z), f"{v} mm", offset=0, ext=False, text_side=1)
    # 2028: from the lowest point inside the chassis, behind the car
    f.line((C.MH_BASE[0], LOWEST), (xr, LOWEST), stroke=INK, width=1.0, dash="5 4")
    for z, x, v in ((a, X_2028[0], BAND_2028[0]), (b, X_2028[1], BAND_2028[1])):
        f.dim((x, LOWEST), (x, z), f"{v} mm", offset=0, ext=False, text_side=-1)
    return f
