import html
import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent
IMAGES = SCRIPT.parent
PREVIEW = SCRIPT.parents[2] / ".build/figures"
sys.path.insert(0, str(SCRIPT))


def load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main(names):
    mods = []
    for p in sorted((SCRIPT / "figs").glob("*.py")):
        if p.stem.startswith("_") or (names and p.stem not in names):
            continue
        m = load(p)
        f = m.build()
        f.save(PREVIEW / f"{m.ID}.svg", IMAGES / f"{m.ID}.png")
        mods.append((m, f))
        print(f"{m.ID}: {f.width:.0f}x{f.height:.0f} px -> width={f.width / 10:.0f}%")
    if names:
        return
    cards = "\n".join(
        f'<figure><img src="../../assets/images/{m.ID}.png" style="width:{f.width / 10:.1f}%">'
        f'<figcaption><b>{html.escape(m.ID)}</b> · {html.escape(m.CAPTION)}<br>'
        f'<small>{html.escape(m.CLAUSE)}</small></figcaption></figure>'
        for m, f in mods)
    (PREVIEW / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>그림 미리보기</title>'
        '<style>body{font-family:sans-serif;max-width:900px;margin:2em auto}'
        'figure{margin:2em 0;border-bottom:1px solid #ddd;padding-bottom:1em}'
        'img{display:block;margin:auto}figcaption{text-align:center;margin-top:.5em}</style>'
        + cards, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
