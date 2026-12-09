import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig, GREY, INK, REQ, REQ_FILL, SMALL, TEXT, THIN, ZONE  # noqa: E402
import _car as C  # noqa: E402
import _geom as G  # noqa: E402
import _helmet_shape as HS  # noqa: E402

ID = "side-impact-monocoque"
CAPTION = "모노코크의 측면 충격 구조"
CLAUSE = "T 3.15.4"

SIS_H = 320            # structure from the lowest point inside the chassis up to 320 mm (T 3.15.4)

# Illustrative section (mm): x from the centre line, z up from the lowest point inside the chassis
TH = 26                # panel thickness
FLAT = 205             # half width of the flat floor
TOP = C.MH_TOP[1] - C.FLOOR_Z                       # top of the section: the main hoop height of the shared car
# inner face, right half, from the floor centre over to the top centre: a U that turns inwards to a narrow top
INNER = G.bezier((0, 0), [((FLAT, 0),), ((236, 0), (252, 14), (260, 46)), ((276, 120), (300, 230), (318, 330)),
                          ((330, 399), (329, 451), (300, 520)), ((70, TOP - 65),),
                          ((52, TOP - 22), (30, TOP), (0, TOP))], n=32)
GROUND_Z = -TH - 45
HEAD_Z = C.HEAD[1] - C.FLOOR_Z                     # where the driver's helmet sits in the shared car
SCALE = 0.33
X_DIM = -(330 + TH + 62)                           # 320 mm dimension, left of the tub
X_NOTE = 330 + TH + 22                             # lowest point note, right of the tub


def offset(line, d):
    """Offset a polyline by d to the right of its direction of travel."""
    out = []
    for i, p in enumerate(line):
        a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty) or 1
        out.append((p[0] + ty / L * d, p[1] - tx / L * d))
    return out


def mirror(pts, s):
    return [(s * x, y) for x, y in pts]


def tub(f: Fig) -> None:
    outer = offset(INNER, TH)
    i_floor = max(i for i, p in enumerate(INNER) if p[0] <= FLAT and p[1] == 0)   # end of the flat floor
    i_top = next(i for i, p in enumerate(INNER) if p[1] >= SIS_H)
    band = lambda i0, i1: INNER[i0:i1 + 1] + outer[i0:i1 + 1][::-1]
    for s in (-1, 1):
        f.poly(mirror(band(i_top, len(INNER) - 1), s), stroke="none", width=0, fill=ZONE)     # above 320 mm
        f.path(mirror(INNER[i_top:], s), stroke=GREY, width=1.3)
        f.path(mirror(outer[i_top:], s), stroke=GREY, width=1.3)
        f.poly(mirror(band(0, i_floor), s), stroke=REQ, width=1.2, fill=REQ_FILL)             # floor half
        f.poly(mirror(band(i_floor, i_top), s), stroke=REQ, width=1.2, fill=REQ)              # wall up to 320 mm


def build() -> Fig:
    f = Fig(760, 470)
    f.scale(SCALE, (330, 430), (0, GROUND_Z))
    f.ground(X_DIM - 150, X_NOTE + 470, y=GROUND_Z)
    # the helmet inside, then the section
    HS.draw_front(f, (0, HEAD_Z), stroke=GREY, width=1.5)
    tub(f)
    # name: a stem down from the text, then an arrow to each wall
    f.text((0, 292), "측면 충격 구조", size=TEXT)
    f.line((0, 246), (0, 172), stroke=INK, width=THIN)
    for s in (-1, 1):
        f.arrow((0, 172), (s * 276, 118), color=INK)
    # 320 mm above the lowest point inside the chassis
    for z, x_out in ((0, FLAT + TH + 48), (SIS_H, 318 + TH)):          # the tub's outer face at each height
        f.line((X_DIM - f.mm(8), z), (-x_out - f.mm(5), z), stroke=INK, width=THIN)
    f.dim((X_DIM, 0), (X_DIM, SIS_H), f"{SIS_H} mm", ext=False, color=INK, size=SMALL)
    f.line((FLAT + TH + 48 + f.mm(5), 0), (X_NOTE + 440, 0), stroke=INK, width=THIN)
    f.text((X_NOTE, 0), "섀시 내부 최저점", size=TEXT, anchor="start", baseline="auto", dy=-7)
    return f
