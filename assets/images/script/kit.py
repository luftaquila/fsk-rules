from __future__ import annotations

import math
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

TEXT = 22          # label size, about 10 pt in print (body text size)
SMALL = 20         # dimensions, about 9 pt in print
INK = "#111111"
GREY = "#9a9a9a"    # structure that is not the subject of the figure
LIGHT = "#d9d9d9"
ZONE = "#ececec"    # filled zones
ACCENT = "#b3261e"  # limit lines and prohibited areas, used sparingly
# The requirement a figure is about is drawn in these colours; context stays grey.
REQ = "#1565c0"               # subject members, limit lines, required dimensions
REQ_FILL = "url(#kit-zone)"   # required/allowed zone: blue hatch on light blue
REQ_FILL2 = "url(#kit-zone2)" # a second allowed kind: blue cross hatch
AREA = "#dbe8fb"              # large allowed area: light blue fill (with REQ outline)
NG = "#c62828"                # prohibited area, wrong example, cross mark
NG_FILL = "url(#kit-nozone)"
OK = "#2e7d32"                # check mark
OK_FILL = "none"
THIN = 1.1          # dimension, leader and extension lines
LINE = 1.8          # outlines
STRUCT = 3.2        # tubes and members drawn as lines
HEAVY = 4.6         # the members a rule is about
ARROW = 9           # arrowhead length

Point = tuple[float, float]


# Module strokes are scaled to print weights at 1000 px = 160 mm: members about 0.85 mm, structure 0.7 mm, outlines 0.3 mm.
def _weight(w: float) -> float:
    if w <= 1.25:          # dimensions, leaders, hatch
        return w
    if w < 2.5:            # outlines
        return round(w * 1.45, 2)
    return round(max(w * 1.6, 4.6), 2)   # structure and subject members


def _weigh(item: str) -> str:
    import re as _re
    if item.startswith("<text"):
        # thin spaces around range tildes ("45° ~ 65°") so the glyphs do not touch
        return _re.sub(r"(?<=\S)~(?=\S)", "\u2009~\u2009", item)
    return _re.sub(r'stroke-width="([\d.]+)"', lambda m: f'stroke-width="{_weight(float(m.group(1)))}"', item)


def _f(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


# Text is drawn as outlines from the files in fonts/, so a figure does not depend on installed fonts.
LATIN_FONT = "osifont-lgpl3fe.ttf"
KR_FONT = os.environ.get("KIT_KR_FONT", "NanumSquareRoundB.ttf")   # rounded single-weight strokes, like the lettering
DRAFT_CAP = 0.74          # cap height of the lettering as a fraction of the text size (as the text font's digits)
DRAFT_BOLDEN = 0.8        # canvas px added to the lettering's stroke: osifont alone prints too thin to read
BOLD_EXTRA = 0.9          # canvas px added to every stroke of a bold label
_FONTS: dict = {}


def _face(name: str) -> dict:
    """Glyph set, character map, advances and em size of a font file in fonts/."""
    if name not in _FONTS:
        from fontTools.pens.boundsPen import BoundsPen
        from fontTools.ttLib import TTFont
        font = TTFont(Path(__file__).resolve().parent / "fonts" / name)
        gs, cmap = font.getGlyphSet(), font.getBestCmap()
        bp = BoundsPen(gs)
        gs[cmap[ord("H")]].draw(bp)
        _FONTS[name] = dict(gs=gs, cmap=cmap, hmtx=font["hmtx"], cap=bp.bounds[3], em=font["head"].unitsPerEm)
    return _FONTS[name]


def _runs(s: str) -> list[list]:
    """Split a line into runs: [True, text] for the lettering font, [False, text] for the Hangul font."""
    latin = _face(LATIN_FONT)["cmap"]
    runs: list[list] = []
    for ch in s:
        if ch == " ":
            lettering = runs[-1][0] if runs else True
        else:
            lettering = ord(ch) in latin and not ("가" <= ch <= "힣" or "ㄱ" <= ch <= "ㅣ")
        if runs and runs[-1][0] == lettering:
            runs[-1][1] += ch
        else:
            runs.append([lettering, ch])
    return runs


def _line_svg(x: float, y: float, s: str, size: float, anchor: str, color: str, halo: bool, bold: bool) -> str:
    """One line of text with its baseline at canvas (x, y), as outlines."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    parts, cursor = [], 0.0
    for lettering, text in _runs(s):
        d = _face(LATIN_FONT if lettering else KR_FONT)
        k = size * DRAFT_CAP / d["cap"] if lettering else size / d["em"]
        pen = SVGPathPen(d["gs"])
        adv = 0.0
        for i, ch in enumerate(text):
            tilde = lettering and ch == "~"                                  # air around a range tilde
            if tilde:
                adv += 0.2 * d["cap"]
            name = d["cmap"].get(ord(ch)) or d["cmap"].get(ord(" "))
            d["gs"][name].draw(TransformPen(pen, (1, 0, 0, 1, adv, 0)))
            adv += d["hmtx"][name][0] * (0.6 if lettering and ch == " " else 1)   # a narrower word space
            if tilde:
                adv += 0.2 * d["cap"]
        extra = (DRAFT_BOLDEN if lettering else 0.0) + (BOLD_EXTRA if bold else 0.0)
        parts.append((pen.getCommands(), cursor, k, extra))
        cursor += adv * k
    x0 = x - {"start": 0, "middle": cursor / 2, "end": cursor}[anchor]
    out = []
    for layer in (("halo",) if halo else ()) + ("ink",):
        for data, dx, k, extra in parts:
            if layer == "halo":
                style = f'fill="white" style="stroke:white;stroke-width:{_f((4 + extra) / k)}px;stroke-linejoin:round"'
            elif extra:
                style = f'fill="{color}" style="stroke:{color};stroke-width:{_f(extra / k)}px;stroke-linejoin:round"'
            else:
                style = f'fill="{color}"'
            out.append(f'<path d="{data}" transform="translate({_f(x0 + dx)} {_f(y)}) scale({k:.5f} {-k:.5f})" {style}/>')
    return "".join(out)


def label_svg(x: float, y: float, s: str, size: float = 22, anchor: str = "middle", baseline: str = "middle",
              color: str = "#111111", rotate: float = 0.0, halo: bool = False, bold: bool = False,
              leading: float = 1.25) -> str:
    """A label at canvas (x, y) as outlines; `baseline` "middle" centres the block on y, "hanging" hangs it below, "auto" sets it on y."""
    lines = s.split("\n")
    shift = {"middle": -(len(lines) - 1) / 2, "hanging": 0, "auto": -(len(lines) - 1)}[baseline]
    drop = {"middle": DRAFT_CAP / 2, "hanging": DRAFT_CAP + 0.12, "auto": 0.0}[baseline] * size
    body = "".join(_line_svg(x, y + (shift + i) * size * leading + drop, t, size, anchor, color, halo, bold)
                   for i, t in enumerate(lines))
    tr = f' transform="rotate({_f(-rotate)} {_f(x)} {_f(y)})"' if rotate else ""
    return f'<g{tr}>{body}</g>'


def polar(c: Point, r: float, deg: float) -> Point:
    a = math.radians(deg)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


def lerp(a: Point, b: Point, t: float) -> Point:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


@dataclass
class Fig:
    """A canvas `width` x `height` print pixels."""

    width: float
    height: float
    items: list[str] = field(default_factory=list)
    defs: dict[str, str] = field(default_factory=dict)
    # drawing (mm) -> canvas transform
    s: float = 1.0
    ox: float = 0.0
    oy: float = 0.0
    mirror: bool = False     # drawing x runs to the left (a view from the other side)

    # coordinates
    def view(self, x0: float, y0: float, x1: float, y1: float,
             box: tuple[float, float, float, float] | None = None) -> "Fig":
        """Fit the drawing rectangle into `box` (left, top, right, bottom canvas px; default the canvas less a 40 px margin), keeping the aspect ratio."""
        l, t, r, b = box or (40, 40, self.width - 40, self.height - 40)
        self.s = min((r - l) / (x1 - x0), (b - t) / (y1 - y0))
        w, h = (x1 - x0) * self.s, (y1 - y0) * self.s
        self.ox = l + ((r - l) - w) / 2 + (x1 if self.mirror else -x0) * self.s
        self.oy = t + ((b - t) - h) / 2 + y1 * self.s
        return self

    def scale(self, s: float, origin_px: Point, origin_mm: Point = (0, 0)) -> "Fig":
        """Fix the scale (px per mm) and put `origin_mm` at `origin_px`."""
        self.s = s
        self.ox = origin_px[0] + origin_mm[0] * s * (1 if self.mirror else -1)
        self.oy = origin_px[1] + origin_mm[1] * s
        return self

    def px(self, p: Point) -> Point:
        return (self.ox + p[0] * self.s * (-1 if self.mirror else 1), self.oy - p[1] * self.s)

    def unpx(self, q: Point) -> Point:
        """Canvas point back to drawing coordinates."""
        return ((q[0] - self.ox) / self.s * (-1 if self.mirror else 1), (self.oy - q[1]) / self.s)

    def mm(self, length_px: float) -> float:
        """A canvas length expressed in drawing millimetres."""
        return length_px / self.s

    # primitives (drawing coordinates)
    def _style(self, stroke=INK, width=LINE, fill="none", dash=None, cap="round",
               join="round", opacity=None) -> str:
        st = f'stroke="{stroke}" stroke-width="{_f(width)}" fill="{fill}" stroke-linecap="{cap}" stroke-linejoin="{join}"'
        if dash:
            st += f' stroke-dasharray="{dash}"'
        if opacity is not None:
            st += f' opacity="{_f(opacity)}"'
        return st

    def line(self, a: Point, b: Point, **kw) -> None:
        (x1, y1), (x2, y2) = self.px(a), self.px(b)
        self.items.append(f'<line x1="{_f(x1)}" y1="{_f(y1)}" x2="{_f(x2)}" y2="{_f(y2)}" {self._style(**kw)}/>')

    def path(self, pts: list[Point], closed=False, **kw) -> None:
        d = " ".join(("M" if i == 0 else "L") + f"{_f(x)},{_f(y)}" for i, (x, y) in enumerate(map(self.px, pts)))
        if closed:
            d += " Z"
        self.items.append(f'<path d="{d}" {self._style(**kw)}/>')

    def poly(self, pts: list[Point], stroke=INK, width=LINE, fill=ZONE, **kw) -> None:
        self.path(pts, closed=True, stroke=stroke, width=width, fill=fill, **kw)

    def rect(self, x0, y0, x1, y1, **kw) -> None:
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], **kw)

    def circle(self, c: Point, r: float, stroke=INK, width=LINE, fill="none", **kw) -> None:
        x, y = self.px(c)
        self.items.append(f'<circle cx="{_f(x)}" cy="{_f(y)}" r="{_f(r * self.s)}" {self._style(stroke=stroke, width=width, fill=fill, **kw)}/>')

    def arc(self, c: Point, r: float, a0: float, a1: float, **kw) -> None:
        """Counter-clockwise arc from a0 to a1 degrees (drawing frame)."""
        n = max(8, int(abs(a1 - a0) / 3))
        self.path([polar(c, r, a0 + (a1 - a0) * i / n) for i in range(n + 1)], **kw)

    def curve(self, pts: list[Point], closed=False, **kw) -> None:
        """Smooth Catmull-Rom curve through the points."""
        P = [self.px(p) for p in pts]
        if closed:
            P = [P[-1]] + P + [P[0], P[1]]
        else:
            P = [P[0]] + P + [P[-1]]
        d = f"M{_f(P[1][0])},{_f(P[1][1])}"
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            d += f" C{_f(c1[0])},{_f(c1[1])} {_f(c2[0])},{_f(c2[1])} {_f(p2[0])},{_f(p2[1])}"
        if closed:
            d += " Z"
        self.items.append(f'<path d="{d}" {self._style(**kw)}/>')

    def hatch(self, pts: list[Point], spacing=9, angle=45, color=GREY, width=1.2, outline=None) -> None:
        """Fill a polygon with parallel lines (`spacing` in canvas px)."""
        key = f"h{_f(spacing)}-{_f(angle)}-{color[1:]}-{_f(width)}"
        if key not in self.defs:
            self.defs[key] = (
                f'<pattern id="{key}" patternUnits="userSpaceOnUse" width="{_f(spacing)}" height="{_f(spacing)}" '
                f'patternTransform="rotate({_f(-angle)})"><line x1="0" y1="0" x2="0" y2="{_f(spacing)}" '
                f'stroke="{color}" stroke-width="{_f(width)}"/></pattern>')
        d = " ".join(("M" if i == 0 else "L") + f"{_f(x)},{_f(y)}" for i, (x, y) in enumerate(map(self.px, pts))) + " Z"
        stroke = f'stroke="{outline}" stroke-width="{_f(THIN)}"' if outline else 'stroke="none"'
        self.items.append(f'<path d="{d}" fill="url(#{key})" {stroke}/>')

    # text
    def text(self, p: Point, s: str, size=TEXT, anchor="middle", baseline="middle", color=INK,
             weight="normal", rotate=0.0, dx=0.0, dy=0.0, halo=False) -> None:
        """Text at a drawing point, offset (dx, dy) canvas px with dy down; `rotate` in degrees counter-clockwise; lines split at newlines."""
        x, y = self.px(p)
        self.items.append(label_svg(x + dx, y + dy, s, size, anchor, baseline, color, rotate, halo, weight == "bold"))

    # annotation
    def arrowhead(self, tip: Point, frm: Point, color=INK, size=ARROW) -> None:
        """Filled arrowhead at `tip` pointing away from `frm` (drawing points)."""
        (tx, ty), (fx, fy) = self.px(tip), self.px(frm)
        a = math.atan2(ty - fy, tx - fx)
        w = size * 0.38
        p1 = (tx - size * math.cos(a) + w * math.sin(a), ty - size * math.sin(a) - w * math.cos(a))
        p2 = (tx - size * math.cos(a) - w * math.sin(a), ty - size * math.sin(a) + w * math.cos(a))
        self.items.append(
            f'<path d="M{_f(tx)},{_f(ty)} L{_f(p1[0])},{_f(p1[1])} L{_f(p2[0])},{_f(p2[1])} Z" fill="{color}" stroke="none"/>')

    def arrow(self, a: Point, b: Point, color=INK, width=THIN, both=False) -> None:
        self.line(a, b, stroke=color, width=width)
        self.arrowhead(b, a, color)
        if both:
            self.arrowhead(a, b, color)

    def dim(self, a: Point, b: Point, label: str, offset=0.0, ext=True, color=INK,
            text_side=1, size=SMALL, gap=6, along=0.5, outside=False, halo=True) -> None:
        """Aligned dimension a-b; `offset` canvas px moves the line to the left of a->b, `text_side` 1 left or -1 right, `outside` puts the arrows outside, `halo` False leaves the value without its white edge when it lies on a filled face."""
        (ax, ay), (bx, by) = self.px(a), self.px(b)
        L = math.hypot(bx - ax, by - ay) or 1
        ux, uy = (bx - ax) / L, (by - ay) / L
        nx, ny = uy, -ux                    # left normal on screen (y down)
        A = (ax + nx * offset, ay + ny * offset)
        B = (bx + nx * offset, by + ny * offset)
        inv = self.unpx
        if ext and abs(offset) > 1:
            sgn = 1 if offset > 0 else -1
            for (px_, py_), (qx, qy) in ((self.px(a), A), (self.px(b), B)):
                self.items.append(
                    f'<line x1="{_f(px_ + nx * sgn * gap)}" y1="{_f(py_ + ny * sgn * gap)}" '
                    f'x2="{_f(qx + nx * sgn * 5)}" y2="{_f(qy + ny * sgn * 5)}" {self._style(stroke=color, width=THIN)}/>')
        if outside:
            ea = (A[0] - ux * 22, A[1] - uy * 22)
            eb = (B[0] + ux * 22, B[1] + uy * 22)
            self.line(inv(ea), inv(eb), stroke=color, width=THIN)
            self.arrowhead(inv(A), inv(ea), color)
            self.arrowhead(inv(B), inv(eb), color)
        else:
            self.line(inv(A), inv(B), stroke=color, width=THIN)
            self.arrowhead(inv(A), inv(B), color)
            self.arrowhead(inv(B), inv(A), color)
        m = (A[0] + (B[0] - A[0]) * along, A[1] + (B[1] - A[1]) * along)
        ang = math.degrees(math.atan2(-(by - ay), bx - ax))
        if ang > 90:
            ang -= 180
        if ang <= -90:
            ang += 180
        # The label sits on the far side of the dimension line; text_side=-1 puts it on the near side.
        side = text_side * (1 if offset >= 0 else -1)
        x, y = m[0] + nx * side * (size * 0.85 + 3), m[1] + ny * side * (size * 0.85 + 3)
        self.items.append(label_svg(x, y, label, size, "middle", "middle", color, ang, halo))

    def angle(self, c: Point, r: float, a0: float, a1: float, label: str, color=INK, size=SMALL,
              label_r: float | None = None, arrows=True) -> None:
        """Angle mark: arc of radius r (drawing mm) from a0 to a1 degrees."""
        lo, hi = min(a0, a1), max(a0, a1)
        self.arc(c, r, lo, hi, stroke=color, width=THIN)
        if arrows:
            self.arrowhead(polar(c, r, lo), polar(c, r, lo + 4), color, size=7)
            self.arrowhead(polar(c, r, hi), polar(c, r, hi - 4), color, size=7)
        p = polar(c, label_r if label_r is not None else r + self.mm(size * 1.1), (lo + hi) / 2)
        self.text(p, label, size=size, color=color, halo=True)

    def leader(self, at: Point, label: str, to: Point, anchor="start", size=TEXT, color=INK, dot=False,
               arrow=False) -> None:
        """A label at `to` with a thin line to the feature at `at`; `arrow` ends the line on the feature with an arrowhead."""
        self.line(at, to, stroke=color, width=THIN)
        if dot:
            self.circle(at, self.mm(3), stroke="none", fill=color)
        if arrow:
            self.arrowhead(at, to, color)
        pad = 6 if anchor == "start" else -6 if anchor == "end" else 0
        self.text(to, label, size=size, anchor=anchor, color=color, dx=pad, halo=True)

    def ground(self, x0: float, x1: float, y=0.0, depth_px=12) -> None:
        self.line((x0, y), (x1, y), stroke=INK, width=LINE)
        d = self.mm(depth_px)
        self.hatch([(x0, y), (x1, y), (x1, y - d), (x0, y - d)], spacing=8, angle=45, color=GREY, width=1.1)

    # output
    def svg(self) -> str:
        base = ('<pattern id="kit-zone" patternUnits="userSpaceOnUse" width="8" height="8" patternTransform="rotate(-45)">'
                '<rect width="8" height="8" fill="#e8f1fc"/><line x1="0" y1="0" x2="0" y2="8" stroke="#1565c0" stroke-width="1.1"/></pattern>'
                '<pattern id="kit-zone2" patternUnits="userSpaceOnUse" width="8" height="8" patternTransform="rotate(45)">'
                '<rect width="8" height="8" fill="#e8f1fc"/><line x1="0" y1="0" x2="0" y2="8" stroke="#1565c0" stroke-width="1"/>'
                '<line x1="0" y1="0" x2="8" y2="0" stroke="#1565c0" stroke-width="1"/></pattern>'
                '<pattern id="kit-nozone" patternUnits="userSpaceOnUse" width="8" height="8" patternTransform="rotate(45)">'
                '<rect width="8" height="8" fill="#fdecec"/><line x1="0" y1="0" x2="0" y2="8" stroke="#c62828" stroke-width="1.1"/></pattern>')
        defs = base + "".join(self.defs.values())
        body = "\n".join(_weigh(i) for i in self.items)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{_f(self.width)}" height="{_f(self.height)}" '
                f'viewBox="0 0 {_f(self.width)} {_f(self.height)}">'
                f'<rect width="100%" height="100%" fill="white"/>'
                f'<defs>{defs}</defs>\n{body}\n</svg>\n')

    def save(self, svg_path: Path, png_path: Path, zoom=4.0, margin=14) -> None:
        """Write the SVG and PNG, cropped to the drawn content plus `margin` canvas px."""
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        png_path.parent.mkdir(parents=True, exist_ok=True)
        svg_path.write_text(self.svg(), encoding="utf-8")
        probe = svg_path.with_suffix(".probe.png")
        subprocess.run(["rsvg-convert", "-z", "1", "-b", "white", "-o", str(probe), str(svg_path)], check=True)
        from PIL import Image, ImageChops
        im = Image.open(probe).convert("RGB")
        box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).point(lambda v: 255 if v > 8 else 0).getbbox()
        probe.unlink()
        if box:
            x0, y0, x1, y1 = box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin
            body = self.svg()
            head, rest = body.split(">", 1)
            w, h = x1 - x0, y1 - y0
            head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{_f(w)}" height="{_f(h)}" '
                    f'viewBox="{_f(x0)} {_f(y0)} {_f(w)} {_f(h)}"')
            rest = rest.replace('<rect width="100%" height="100%" fill="white"/>',
                                f'<rect x="{_f(x0)}" y="{_f(y0)}" width="{_f(w)}" height="{_f(h)}" fill="white"/>', 1)
            svg_path.write_text(head + ">" + rest, encoding="utf-8")
            self.width, self.height = w, h
        subprocess.run(["rsvg-convert", "-z", str(zoom), "-b", "white", "-o", str(png_path), str(svg_path)], check=True)


def pill(f: Fig, x_px: float, y_px: float, s: str = "", kind: str = "ok", size=SMALL) -> None:
    """A check (ok) or a cross (ng) centred at canvas coordinates; `s` is ignored."""
    mark(f, x_px, y_px, kind == "ok")


def mark(f: Fig, x_px: float, y_px: float, ok: bool, size: float = 26) -> None:
    """A plain check mark (green) or cross (red), `size` canvas px tall."""
    h = size / 2
    if ok:
        d = f"M{_f(x_px - h * 0.9)},{_f(y_px + h * 0.05)} L{_f(x_px - h * 0.25)},{_f(y_px + h * 0.7)} L{_f(x_px + h)},{_f(y_px - h * 0.75)}"
        color = OK
    else:
        d = (f"M{_f(x_px - h * 0.75)},{_f(y_px - h * 0.75)} L{_f(x_px + h * 0.75)},{_f(y_px + h * 0.75)} "
             f"M{_f(x_px + h * 0.75)},{_f(y_px - h * 0.75)} L{_f(x_px - h * 0.75)},{_f(y_px + h * 0.75)}")
        color = NG
    f.items.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')


def callout(f: Fig, x_px: float, y_px: float, s: str, color: str = REQ, size=SMALL, anchor="start",
            to: Point | None = None) -> None:
    """A requirement label in the requirement colour, optionally with a leader to a drawing point."""
    if to is not None:
        tx, ty = f.px(to)
        f.items.append(f'<line x1="{_f(x_px)}" y1="{_f(y_px)}" x2="{_f(tx)}" y2="{_f(ty)}" stroke="{color}" '
                       f'stroke-width="{_f(THIN)}"/>')
        f.items.append(f'<circle cx="{_f(tx)}" cy="{_f(ty)}" r="3" fill="{color}"/>')
    dx = 6 if anchor == "start" else -6 if anchor == "end" else 0
    f.items.append(label_svg(x_px + dx, y_px, s, size, anchor, "middle", color, halo=True, leading=1.3))


def panel_title(f: Fig, x_px: float, y_px: float, s: str, size=TEXT) -> None:
    """A sub-figure title at canvas coordinates."""
    f.items.append(label_svg(x_px, y_px, s, size, "middle", "middle", INK))
