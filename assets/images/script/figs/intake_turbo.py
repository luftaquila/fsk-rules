import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig  # noqa: E402
from _intake import BOX_H, box, box_width, junction, link, setup  # noqa: E402

ID = "intake-turbo"
CAPTION = "터보차저 또는 슈퍼차저 엔진의 흡기 구성"
CLAUSE = "CF 1.7.1, CF 1.8.2"

# 흡기 시스템 리스트릭터: 터보차저 또는 슈퍼차저 엔진의 리스트릭터는 컴프레서 앞
RESTRICTOR, COMPRESSOR, THROTTLE, ENGINE = "리스트릭터", "컴프레서", "스로틀 바디", "엔진"
# 터보차저 및 슈퍼차저: 팝오프 밸브, 재순환 밸브, 열교환기(인터쿨러)는 사용하는 경우 그림의 위치에만
POPOFF, RECIRC, COOLER = "팝오프 밸브", "재순환 밸브", "인터쿨러"

GAP = 50            # between boxes on the main line
X_IN = 16
START = 48          # connector before the first box


def build() -> Fig:
    main = [(RESTRICTOR, "restrictor"), (COMPRESSOR, "part"), (THROTTLE, "part"), (COOLER, "optional"),
            (ENGINE, "part")]
    gaps = [GAP + 16, GAP + 96, GAP, GAP]       # room for the junctions around the compressor
    xs, x = [], X_IN + START
    for i, (s, _) in enumerate(main):
        w = box_width(s)
        xs.append(x + w / 2)
        x += w + (gaps[i] if i < len(gaps) else 0)
    W, H = x + 16, 244
    f = setup(W, H)
    y = 120
    edges = [(xc - box_width(s) / 2, xc + box_width(s) / 2) for xc, (s, _) in zip(xs, main)]

    # junctions: recirculation valve bridging the compressor, pop-off valve after it
    ja = edges[0][1] + 26
    jb = edges[1][1] + 30
    jp = edges[1][1] + 92
    yr = y + 88                  # recirculation valve above the compressor
    ypop = y - 82                # pop-off valve below the path
    xr = (ja + jb) / 2
    hr = box_width(RECIRC) / 2
    link(f, [(X_IN, y), (edges[0][0], y)])
    for (a0, a1), (b0, b1) in zip(edges, edges[1:]):
        link(f, [(a1, y), (b0, y)])
    link(f, [(ja, y), (ja, yr), (xr - hr, yr)], head=False)
    link(f, [(xr + hr, yr), (jb, yr), (jb, y)], head=False)
    link(f, [(jp, y), (jp, ypop + BOX_H / 2)])
    for xj in (ja, jb, jp):
        junction(f, xj, y)
    for xc, (s, kind) in zip(xs, main):
        box(f, (xc, y), s, kind)
    box(f, (xr, yr), RECIRC, "optional")
    box(f, (jp, ypop), POPOFF, "optional")
    return f
