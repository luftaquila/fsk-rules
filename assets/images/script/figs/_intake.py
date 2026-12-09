from __future__ import annotations

import math

from kit import AREA, Fig, GREY, INK, REQ, TEXT

BOX_H = 46
PAD = 30            # text to box edge, both sides together
LINK_W = 2.5        # connectors: solid, dark
HEAD = 16           # arrowhead length
END_GAP = 4         # arrow tip to box edge
RADIUS = 6


def setup(width: float, height: float) -> Fig:
    f = Fig(width, height)
    f.scale(1.0, (0, height))
    return f


def text_width(s: str, size=TEXT) -> float:
    """Rough width of the longest line (Hangul ~1 em, space ~0.3 em, others ~0.55 em)."""
    def w(ch):
        return size if ord(ch) > 0x3000 else size * 0.3 if ch == " " else size * 0.55
    return max(sum(w(ch) for ch in line) for line in s.split("\n"))


def box_width(s: str) -> float:
    return max(80, text_width(s) + PAD)


def box(f: Fig, c, s: str, kind="part") -> tuple[float, float]:
    """A labelled box centred at c; kind part / restrictor / optional. Returns its half size."""
    hw = box_width(s) / 2
    hh = (BOX_H + (len(s.split("\n")) - 1) * TEXT * 1.25) / 2
    x0, y0 = f.px((c[0] - hw, c[1] + hh))
    style = {
        "part": dict(fill="white", stroke=GREY, sw=2.0, dash=None),
        "restrictor": dict(fill=AREA, stroke=REQ, sw=2.4, dash=None),
        "optional": dict(fill="white", stroke=GREY, sw=2.0, dash="7 4"),
    }[kind]
    dash = f' stroke-dasharray="{style["dash"]}"' if style["dash"] else ""
    f.items.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{2 * hw:.1f}" height="{2 * hh:.1f}" rx="{RADIUS}" '
                   f'fill="{style["fill"]}" stroke="{style["stroke"]}" stroke-width="{style["sw"]}"{dash}/>')
    f.text(c, s, size=TEXT, color=INK)
    return hw, hh


def link(f: Fig, pts, head=True) -> None:
    """Connector through `pts`; with `head` the arrowhead stops END_GAP short of the last point."""
    pts = list(pts)
    if head:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        d = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        tip = (x1 - ux * END_GAP, y1 - uy * END_GAP)
        pts[-1] = (tip[0] - ux * HEAD * 0.8, tip[1] - uy * HEAD * 0.8)
        f.path(pts, stroke=INK, width=LINK_W, cap="butt", join="miter")
        f.arrowhead(tip, (tip[0] - ux, tip[1] - uy), color=INK, size=HEAD)
    else:
        f.path(pts, stroke=INK, width=LINK_W, cap="butt", join="miter")


def junction(f: Fig, x: float, y: float) -> None:
    f.circle((x, y), 4.5, stroke="none", fill=INK)
