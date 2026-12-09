import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig, GREY, NG, REQ, mark  # noqa: E402
import _car as C  # noqa: E402
import _geom as G  # noqa: E402

ID = "node-triangulation"
CAPTION = "섀시 부재의 노드 간 삼각구조의 올바른 예와 잘못된 예"
CLAUSE = "T 1.1.11"

MISS = 150                   # wrong example: the diagonal ends this far from the node, along the lower rail
STUB = 240                   # cockpit members are cut this far behind the front hoop
NODE_R = 27                  # node marks (mm)
SCALE = 0.42
PANEL = 500                  # canvas px from one panel to the next


def cut(a, b, length=STUB):
    """The start of member a-b, `length` long."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    return [a, (a[0] + (b[0] - a[0]) * length / d, a[1] + (b[1] - a[1]) * length / d)]


def panel(f: Fig, ok: bool) -> None:
    m = C.MEMBERS
    stubs = [cut(*m["cockpit_rail"]), cut(*m["sis_upper"]), cut(*m["sis_diagonal"]), cut(*m["sis_lower"])]
    miss = cut(C.FH_BASE, C.FB_BOTTOM, MISS)[1]                # on the lower rail, beside the node
    diagonal = m["front_diagonal"] if ok else [C.FB_TOP, miss]
    for line in stubs + [m["front_bulkhead"], m["front_upper"], m["front_lower"], m["front_horizontal"],
                         m["front_hoop"], diagonal]:
        f.path(line, stroke=GREY, width=C.W_MEMBER)
    for n in (C.FB_BOTTOM, C.FB_TOP):
        f.circle(n, NODE_R, stroke=REQ, width=2.4)
    for n in ([C.FH_BASE] if ok else [C.FH_BASE, miss]):
        f.circle(n, NODE_R, stroke=REQ if ok else NG, width=2.4)
    x, y = f.px((C.FH_TOP[0] + STUB - 40, C.FH_TOP[1] + 20))
    mark(f, x, y, ok)


def build() -> Fig:
    f = Fig(1000, 340)
    for i, ok in enumerate((True, False)):
        f.scale(SCALE, (40 + i * PANEL - (C.FB_BOTTOM[0] - 60) * SCALE, 290))
        panel(f, ok)
    return f
