import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig, GREY, INK, NG, NG_FILL, SMALL, TEXT, THIN, label_svg  # noqa: E402
import _car as C  # noqa: E402

ID = "open-wheel-keepout"
CAPTION = "오픈 휠 차량의 금지 영역"
CLAUSE = "T 2.1.3"

# Rule values (T 2.1.3)
GAP = 75                  # the zone starts 75 mm ahead of and ends 75 mm behind each tyre
REAR_LIMIT = 700          # the rear zone, and the additional zone, end 700 mm above the ground
INBOARD = 150             # additional zone, inboard of the rear tyre's inner plane

FRONT_CUT = 1250          # the front zone has no upper limit: the drawing stops here, open
OUT_CUT = 890             # the zones run outboard without limit: the drawing stops here, open
SCALE = 0.198             # px per mm, both views
GROUND_PX = 290
SIDE_X0 = 12 + 640 * SCALE                         # canvas x of the front axle in the side view
REAR_X0 = SIDE_X0 + (C.TAIL_X + 30) * SCALE + 70 + OUT_CUT * SCALE   # canvas x of the centre line in the rear view

W_ZONE = 1.2              # zone outlines, red
EXTRA_FILL = "url(#ow-extra)"   # the additional zone: denser red cross hatch
EXTRA_DEF = ('<pattern id="ow-extra" patternUnits="userSpaceOnUse" width="6" height="6" '
             'patternTransform="rotate(45)"><rect width="6" height="6" fill="#f9d4d4"/>'
             '<line x1="0" y1="0" x2="0" y2="6" stroke="#c62828" stroke-width="1"/>'
             '<line x1="0" y1="0" x2="6" y2="0" stroke="#c62828" stroke-width="1"/></pattern>')


def zone(f: Fig, pts, fill, open_edge: int | None = None) -> None:
    """Hatched zone with a thin red outline; the edge starting at index `open_edge` is left open."""
    f.poly(pts, stroke="none", width=0, fill=fill)
    n = len(pts)
    if open_edge is None:
        f.path(pts, closed=True, stroke=NG, width=W_ZONE, fill="none")
    else:
        f.path([pts[(open_edge + 1 + k) % n] for k in range(n)], stroke=NG, width=W_ZONE)


def gap_dim(f: Fig, tyre_x: float, zone_x: float) -> None:
    """75 mm below the ground between a tyre end and the zone end, label outside."""
    y = -f.mm(30)
    for x in (tyre_x, zone_x):
        f.line((x, C.TYRE_R if x == tyre_x else 0), (x, y - f.mm(7)), stroke=INK, width=THIN)
    a, b = sorted((tyre_x, zone_x), key=lambda x: f.px((x, 0))[0])      # left to right on the canvas
    k = f.mm(30) / GAP
    f.dim((a, y), (b, y), f"{GAP} mm", ext=False, outside=True, text_side=-1,
          along=1 + k if b == zone_x else -k, size=SMALL)


def side(f: Fig) -> None:
    xf = (C.FRONT_AXLE - C.TYRE_R - GAP, C.FRONT_AXLE + C.TYRE_R + GAP)
    xr = (C.REAR_AXLE - C.TYRE_R - GAP, C.REAR_AXLE + C.TYRE_R + GAP)
    top = C.TYRE_D
    # zones under the car: front open at the top, rear up to 700 mm with the additional zone cross hatched
    zone(f, [(xf[0], 0), (xf[1], 0), (xf[1], FRONT_CUT), (xf[0], FRONT_CUT)], NG_FILL, open_edge=2)
    zone(f, [(xr[0], 0), (xr[1], 0), (xr[1], top), (xr[0], top)], NG_FILL)
    zone(f, [(xr[0], top), (xr[1], top), (xr[1], REAR_LIMIT), (xr[0], REAR_LIMIT)], EXTRA_FILL)
    f.line((C.NOSE[0] - 30, 0), (C.TAIL_X + 30, 0), stroke=GREY, width=THIN)
    C.car_side(f)
    gap_dim(f, -C.TYRE_R, xf[0])
    gap_dim(f, C.TYRE_R, xf[1])
    gap_dim(f, C.REAR_AXLE - C.TYRE_R, xr[0])
    gap_dim(f, C.REAR_AXLE + C.TYRE_R, xr[1])
    f.dim((xr[1], 0), (xr[1], REAR_LIMIT), f"{REAR_LIMIT} mm", offset=-34, size=SMALL)


def rear_view(f: Fig) -> None:
    zx, z_in = C.Y_IN - INBOARD, C.Y_IN
    for s in (-1, 1):
        # outboard of the tyre's inner plane up to 700 mm, then the additional zone from the tyre top to 700 mm
        zone(f, [(s * OUT_CUT, 0), (s * OUT_CUT, REAR_LIMIT), (s * z_in, REAR_LIMIT), (s * z_in, 0)], NG_FILL, open_edge=3)
        zone(f, [(s * zx, C.TYRE_D), (s * z_in, C.TYRE_D), (s * z_in, REAR_LIMIT), (s * zx, REAR_LIMIT)], EXTRA_FILL)
    f.line((-OUT_CUT, 0), (OUT_CUT, 0), stroke=GREY, width=THIN)
    C.car_rear(f)
    f.dim((zx, REAR_LIMIT), (z_in, REAR_LIMIT), f"{INBOARD} mm", offset=22, size=SMALL, along=1.25)


def legend(f: Fig, x_px: float, y_px: float) -> None:
    """The two hatches named (canvas coordinates)."""
    for label, fill in (("금지 영역", NG_FILL), ("추가 금지 영역", EXTRA_FILL)):
        f.items.append(f'<rect x="{x_px:.1f}" y="{y_px - 10:.1f}" width="34" height="20" fill="{fill}" '
                       f'stroke="{NG}" stroke-width="{W_ZONE}"/>')
        f.items.append(label_svg(x_px + 44, y_px, label, TEXT, "start", "middle", INK))
        y_px += 30


def build() -> Fig:
    f = Fig(1000, 400)
    f.defs["ow-extra"] = EXTRA_DEF
    side(C.view(f, SCALE, (SIDE_X0, GROUND_PX)))
    rear_view(C.view(f, SCALE, (REAR_X0, GROUND_PX)))
    legend(f, REAR_X0 - OUT_CUT * SCALE + 2, GROUND_PX + 34)
    return f
