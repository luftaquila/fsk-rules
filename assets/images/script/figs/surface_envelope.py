import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _car as C  # noqa: E402
import rollover_envelope as R  # noqa: E402
from kit import Fig  # noqa: E402

ID = "surface-envelope"
CAPTION = "표면 영역"
CLAUSE = "T 1.1.18"


def build() -> Fig:
    f = Fig(1000, 340)
    side, front = R.views(f)
    R.envelope(side, C.surface_side())
    C.tyres_side(side)
    C.frame_side(side, R.PRIMARY, R.W_PRIMARY)
    R.outline(side, C.surface_side())
    R.envelope(front, C.surface_front())
    C.hoop_front_view(front, R.PRIMARY, R.W_PRIMARY)
    R.outline(front, C.surface_front())
    return f
