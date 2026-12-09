import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig  # noqa: E402
from _intake import box, box_width, link, setup  # noqa: E402

ID = "intake-na"
CAPTION = "자연흡기 엔진의 흡기 구성"
CLAUSE = "CF 1.7.1"

# 흡기 시스템 리스트릭터: 자연흡기 엔진의 리스트릭터는 스로틀 바디 또는 기화기 이후
THROTTLE = "스로틀 바디"            # the box names the throttle body only
RESTRICTOR = "리스트릭터"
ENGINE = "엔진"

GAP = 50            # between boxes (as intake-turbo)
X_IN = 16
START = 48          # connector before the first box


def build() -> Fig:
    names = [(THROTTLE, "part"), (RESTRICTOR, "restrictor"), (ENGINE, "part")]
    xs, x = [], X_IN + START
    for s, _ in names:
        w = box_width(s)
        xs.append(x + w / 2)
        x += w + GAP
    W, H = x - GAP + 16, 80
    f = setup(W, H)
    y = 40
    edges = [(xc - box_width(s) / 2, xc + box_width(s) / 2) for xc, (s, _) in zip(xs, names)]
    link(f, [(X_IN, y), (edges[0][0], y)])
    for (a0, a1), (b0, b1) in zip(edges, edges[1:]):
        link(f, [(a1, y), (b0, y)])
    for xc, (s, kind) in zip(xs, names):
        box(f, (xc, y), s, kind)
    return f
