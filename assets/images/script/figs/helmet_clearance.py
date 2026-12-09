import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig, GREY, INK, NG, NG_FILL, SMALL, THIN, _weight  # noqa: E402
import _car as C  # noqa: E402
import _geom as G  # noqa: E402
import _helmet_shape as HS  # noqa: E402

ID = "helmet-clearance"
CAPTION = "최소 헬멧 간격"
CLAUSE = "T 4.3.1"

CLEARANCE = 50                 # T 4.3.1: helmet at least 50 mm from each line
DRAWN = 75                     # the bands are drawn this wide so that they read at print size; the dimension says 50 mm
HEAD = (C.HEAD[0], C.HEAD[1] - 30)   # the helmet sits a little lower than in the other figures, clear of the wider band

# extent of the car shown in each panel (mm)
WINDOW = (C.FH_TOP[0] - 215, 268, 1705, 1275)
GAP_PX = 30                    # between the panels
SCALE = (1000 - 2 * 18 - GAP_PX) / 2 / (WINDOW[2] - WINDOW[0])
TOP_PX = 12
EXT = (150, 90)                # the lines run on beyond the front hoop top and the bracing's lower end
DIM_AT = (640, 400)            # where each band is dimensioned, mm from the main hoop top along its line
REF_W = 1.5                    # the lines the clause measures from (black)
FWD_FOOT = (790, G.y_at(C.MEMBERS["sis_upper"], 790))   # lower end of a bracing to the front
STRIP = 95                     # width of the hatched side behind the main hoop's rear face
SHOWN = ("front_hoop", "front_upper", "front_horizontal", "cockpit_rail", "sis_upper", "main_hoop",
         "rear_upper", "rear_vertical")


def unit(a, b):
    d = (b[0] - a[0], b[1] - a[1])
    L = math.hypot(*d)
    return (d[0] / L, d[1] / L)


def add(p, v, k=1.0):
    return (p[0] + v[0] * k, p[1] + v[1] * k)


def towards(a, b, q):
    """Unit normal of the line a-b on the side of q."""
    u = unit(a, b)
    n = (-u[1], u[0])
    return n if (q[0] - a[0]) * n[0] + (q[1] - a[1]) * n[1] > 0 else (-n[0], -n[1])


def meet(p, u, q, v):
    det = u[0] * v[1] - u[1] * v[0]
    s = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / det
    return add(p, u, s)


def car(f: Fig, under, bracing) -> None:
    """The cut-out of the frame with the helmet; `under()` draws below the frame, `bracing` is this panel's main hoop bracing."""
    x0, z0, x1, z1 = WINDOW

    def content():
        under()
        f.line(*bracing, stroke=GREY, width=C.W_MEMBER)
        HS.draw(f, HEAD, rot=C.HEAD_TILT, stroke=INK, width=1.8)
        C.frame_side(f, members=[C.MEMBERS[k] for k in SHOWN], attenuator=False)

    C.clipped(f, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], content)
    # break line where the frame below is cut away
    n = 8
    f.curve([(x0 + (x1 - x0) * i / n, z0 + (22 if i % 2 else -22)) for i in range(n + 1)], stroke=GREY, width=1.1)


def band_dim(f: Fig, p, n, anchor) -> None:
    """The band's width, from its line (through p) to its inner edge, arrows from outside, labelled CLEARANCE."""
    q = add(p, n, DRAWN)
    tail, tip = add(p, n, -f.mm(20)), add(q, n, f.mm(20))
    f.line(tail, tip, stroke=INK, width=THIN)
    f.arrowhead(p, tail, color=INK)
    f.arrowhead(q, tip, color=INK)
    f.text(tail, f"{CLEARANCE} mm", size=SMALL, anchor=anchor, dx=-5 if anchor == "end" else 5, dy=-4, halo=True)


def rearward(f: Fig) -> None:
    """Bracing to the rear: two lines, two bands."""
    top, foot = C.MH_TOP, C.BF
    u1, u2 = unit(top, C.FH_TOP), unit(top, foot)
    n1, n2 = towards(top, C.FH_TOP, HEAD), towards(top, foot, HEAD)
    e1, e2 = add(C.FH_TOP, u1, EXT[0]), add(foot, u2, EXT[1])
    x = meet(add(top, n1, DRAWN), u1, add(top, n2, DRAWN), u2)
    i1, i2 = add(e1, n1, DRAWN), add(e2, n2, DRAWN)

    def bands():
        f.poly([top, e1, i1, x], stroke="none", width=0, fill=NG_FILL)
        f.poly([top, x, i2, e2], stroke="none", width=0, fill=NG_FILL)
        f.path([i1, x, i2], stroke=NG, width=1.1)

    car(f, bands, C.MEMBERS["brace"])
    f.path([e1, top, e2], stroke=INK, width=REF_W, join="miter")
    band_dim(f, add(top, u1, DIM_AT[0]), n1, "end")
    band_dim(f, add(top, u2, DIM_AT[1]), n2, "start")


def forward(f: Fig) -> None:
    """Bracing to the front: the main hoop's rear face."""
    z0, z1 = WINDOW[1], WINDOW[3]
    w = unit(C.MH_BASE, C.MH_TOP)                          # up the main hoop
    rear = (w[1], -w[0])                                   # rearwards, normal to the hoop
    face = add(C.MH_BASE, rear, f.mm(_weight(C.W_MEMBER) / 2))   # the rear face as drawn
    a, b = G.at_y(face, add(face, w, 1), z0), G.at_y(face, add(face, w, 1), z1 - 20)

    def strip():
        f.poly([a, b, add(b, rear, STRIP), add(a, rear, STRIP)], stroke="none", width=0, fill=NG_FILL)

    car(f, strip, [C.mh(C.BRACE_Z), FWD_FOOT])
    f.line(a, b, stroke=NG, width=1.8)
    # the note, clear of the lines, with an arrow to the red line
    tip = G.at_y(face, add(face, w, 1), 1090)
    note = (tip[0] - 190, tip[1] + 60)
    f.arrow(note, tip, color=INK)
    f.text(note, "헬멧은 이 선보다\n앞에 있어야 함", size=SMALL, anchor="end", dx=-8)


def build() -> Fig:
    f = Fig(1000, 440)
    x = 12
    for draw in (rearward, forward):
        draw(C.view(f, SCALE, (x, TOP_PX), (WINDOW[0], WINDOW[3])))
        x += (WINDOW[2] - WINDOW[0]) * SCALE + GAP_PX
    return f
