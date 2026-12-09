import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _car as C  # noqa: E402
import _geom as G  # noqa: E402
from kit import AREA, Fig, GREY, REQ, THIN  # noqa: E402

ID = "rollover-envelope"
CAPTION = "전복 보호 영역"
CLAUSE = "T 1.1.16"

SCALE = 0.226                  # px per mm, both views
GROUND_PX = 310
SIDE_X0 = 16 - (C.IA[1][0] - 30) * SCALE                                 # canvas x of the front axle (side view)
FRONT_X0 = SIDE_X0 + (C.X_REAR_TYRE_END + 250 + C.Y_OUT) * SCALE         # canvas x of the centre line (front view)
PRIMARY = "#5a5a5a"            # primary structure: dark and thick
W_PRIMARY = 3.0
DOTTED = dict(stroke=REQ, width=2.0, dash="2 5", cap="round")
GAP_PX = 7                     # the envelope is drawn this far outside the structure, clear of the members


def envelope(f: Fig, poly) -> None:
    """The envelope as a light blue area (drawn under the structure)."""
    f.poly(G.offset(G.dedupe(poly), f.mm(GAP_PX)), stroke="none", width=0, fill=AREA)


def outline(f: Fig, poly) -> None:
    """Its boundary as a dotted line (drawn over the structure)."""
    f.path(G.offset(G.dedupe(poly), f.mm(GAP_PX)), closed=True, fill="none", **DOTTED)


def views(f: Fig):
    side = C.view(f, SCALE, (SIDE_X0, GROUND_PX))
    front = C.view(f, SCALE, (FRONT_X0, GROUND_PX))
    side.line((C.IA[1][0] - 30, 0), (C.X_REAR_TYRE_END + 30, 0), stroke=GREY, width=THIN)
    front.line((-C.Y_OUT - 40, 0), (C.Y_OUT + 40, 0), stroke=GREY, width=THIN)
    return side, front


def build() -> Fig:
    f = Fig(1000, 340)
    side, front = views(f)
    envelope(side, C.rollover_side())
    C.tyres_side(side)
    C.frame_side(side, PRIMARY, W_PRIMARY)
    outline(side, C.rollover_side())
    # front view: the main hoop closed along the chassis floor
    envelope(front, C.hoop_front())
    C.hoop_front_view(front, PRIMARY, W_PRIMARY)
    outline(front, C.hoop_front())
    return f
