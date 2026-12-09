import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig, INK, REQ_FILL  # noqa: E402
import _helmet_shape as H  # noqa: E402

ID = "helmet"
CAPTION = "풀 페이스 헬멧"
CLAUSE = "T 13.3.2"


def build() -> Fig:
    f = Fig(400, 360)
    f.scale(1.0, (20 + H.ORIGIN[0], 20 + H.HEIGHT - H.ORIGIN[1]))
    H.draw(f, width=2.6, chin_fill=REQ_FILL, chin_stroke=INK)
    return f
