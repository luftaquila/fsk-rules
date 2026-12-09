from __future__ import annotations

from xml.sax.saxutils import escape

from kit import Fig, GREY, INK, REQ, SMALL, TEXT, THIN, label_svg, polar

Point = tuple[float, float]

WIRE = 1.4       # ordinary wires
TS_W = 1.4       # TS high-current path
SDC_W = 3.0      # the SDC path
SYM = 1.6        # symbol strokes
SDC_SYM = 2.0    # strokes of the elements in the SDC
GAP = 16         # half the distance between a contact's terminals
CR = 4.5         # terminal circle radius
DOT = 4.2        # junction dot radius
HOP = 6          # radius of the hop where a wire crosses another
DARK = "#555555"  # context labels
COIL_L, COIL_W = 22, 42   # relay coil: along the current, across it
FUSE_L, FUSE_W = 34, 13
RES_L = 40

DIRS = {"r": (1, 0), "l": (-1, 0), "u": (0, 1), "d": (0, -1)}


def canvas(width: float, height: float) -> Fig:
    """A figure drawn in print pixels, origin at the bottom left, y up."""
    f = Fig(width, height)
    f.scale(1.0, (0, height))
    return f


def frame(c: Point, d: str = "r", side: int = 1):
    ux, uy = DIRS[d]
    vx, vy = -uy * side, ux * side
    return lambda lx, ly: (c[0] + lx * ux + ly * vx, c[1] + lx * uy + ly * vy)


# wires
def _on(h: Point, a: Point, b: Point) -> bool:
    if abs(a[1] - b[1]) < 0.01 and abs(h[1] - a[1]) < 0.01:
        return min(a[0], b[0]) < h[0] < max(a[0], b[0])
    return False


def wire(f: Fig, pts: list[Point], color=INK, width=WIRE, hops: tuple[Point, ...] = ()) -> None:
    """Polyline of horizontal and vertical segments; a horizontal segment hops over each point in `hops`."""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        hs = [h for h in hops if _on(h, a, b)]
        if hs:
            sgn = 1 if b[0] > a[0] else -1
            for h in sorted(hs, key=lambda h: h[0] * sgn):
                angs = [180 - i * 15 for i in range(13)] if sgn > 0 else [i * 15 for i in range(13)]
                out += [polar(h, HOP, t) for t in angs]
        out.append(b)
    f.path(out, stroke=color, width=width)


def dot(f: Fig, p: Point, color=INK) -> None:
    f.circle(p, DOT, stroke="none", fill=color)


def arrow_out(f: Fig, a: Point, b: Point, color=INK, width=WIRE) -> None:
    """A wire from a to b ending in an arrowhead (power leaving to a load)."""
    f.line(a, b, stroke=color, width=width)
    f.arrowhead(b, a, color=color, size=10)


# symbols
def contact(f: Fig, c: Point, kind: str, d: str = "r", side: int = 1, color=INK, width=SYM) -> Point:
    """Contact with terminals at local x = -GAP and +GAP, `kind` "no" or "nc"; returns the point at local x = 0 where an actuator link meets it."""
    T = frame(c, d, side)
    if kind == "no":
        tip = (GAP + 4, 15)
        f.line(T(-GAP, 0), T(*tip), stroke=color, width=width)
        point = T(0, tip[1] * GAP / (GAP + tip[0]))
    else:
        yb = -(CR + width / 2)                 # the bar closes the terminals from below
        f.line(T(-GAP - CR, yb), T(GAP + CR, yb), stroke=color, width=width, cap="butt")
        f.line(T(0, yb), T(0, CR + 13), stroke=color, width=width, cap="butt")
        point = T(0, yb)
    for lx in (-GAP, GAP):
        f.circle(T(lx, 0), CR, stroke=color, width=width, fill="white")
    return point


def plug(f: Fig, c: Point, d: str = "r", color=INK, width=SYM) -> None:
    """Interlock: a socket with its plug, leads to local x = -(GAP + CR) and +(GAP + CR)."""
    T = frame(c, d)
    rot = {"r": 0, "u": 90, "l": 180, "d": 270}[d]
    f.line(T(-GAP - CR, 0), T(-13, 0), stroke=color, width=width)
    f.arc(T(-2, 0), 11, 90 + rot, 270 + rot, stroke=color, width=width)
    f.line(T(-6, 0), T(10, 0), stroke=color, width=4, cap="butt")
    f.line(T(10, 0), T(GAP + CR, 0), stroke=color, width=width)


def coil(f: Fig, c: Point, d: str = "r", color=INK, fill="white", width=SYM) -> tuple[Point, Point]:
    """Relay coil (rectangle with a diagonal). Returns its two terminals."""
    T = frame(c, d)
    a, b = COIL_L / 2, COIL_W / 2
    corners = [T(-a, -b), T(a, -b), T(a, b), T(-a, b)]
    f.poly(corners, stroke=color, width=width, fill=fill)
    f.line(min(corners), max(corners), stroke=color, width=width)   # bottom left to top right
    return T(-a, 0), T(a, 0)


def link(f: Fig, a: Point, b: Point, color=INK) -> None:
    """Mechanical link between a relay coil and its contact."""
    f.line(a, b, stroke=color, width=THIN, dash="4 3", cap="butt")


def fuse(f: Fig, c: Point, d: str = "r", color=INK) -> tuple[Point, Point]:
    T = frame(c, d)
    a, b = FUSE_L / 2, FUSE_W / 2
    f.poly([T(-a, -b), T(a, -b), T(a, b), T(-a, b)], stroke=color, width=SYM, fill="white")
    f.line(T(-a, 0), T(a, 0), stroke=color, width=SYM)
    return T(-a, 0), T(a, 0)


def cell(f: Fig, c: Point, d: str = "r", color=INK, plus: tuple[float, float] | None = (17, 13)) -> tuple[Point, Point]:
    """One battery cell along `d` from the negative to the positive plate; returns both terminals. `plus` is the local position of the "+" mark, None for no mark."""
    T = frame(c, d)
    f.line(T(-4, -8), T(-4, 8), stroke=color, width=4, cap="butt")
    f.line(T(4, -17), T(4, 17), stroke=color, width=SYM, cap="butt")
    if plus:
        f.text(T(*plus), "+", size=SMALL, color=color)
    return T(-4, 0), T(4, 0)


def resistor(f: Fig, c: Point, d: str = "r", color=INK, length: float = RES_L) -> tuple[Point, Point]:
    T = frame(c, d)
    a = length / 2
    xs = [-a] + [-a + 3 + (2 * a - 6) * i / 5 for i in range(6)] + [a]
    ys = [0, 6, -6, 6, -6, 6, -6, 0]
    f.path([T(x, y) for x, y in zip(xs, ys)], stroke=color, width=SYM)
    return T(-a, 0), T(a, 0)


def ground(f: Fig, p: Point, color=GREY, stub: float = 10) -> None:
    """Ground symbol hanging below the wire end p."""
    x, y = p
    f.line((x, y), (x, y - stub), stroke=color, width=WIRE)
    for i, w in enumerate((26, 18, 10)):
        f.line((x - w / 2, y - stub - 5 * i), (x + w / 2, y - stub - 5 * i), stroke=color, width=SYM, cap="butt")


def jack(f: Fig, p: Point, color=INK) -> None:
    """Measuring point (banana jack)."""
    f.circle(p, 7.5, stroke=color, width=1.8, fill="white")


def port(f: Fig, p: Point, color=GREY) -> None:
    """Supply terminal: a small open circle at a wire end."""
    f.circle(p, 5, stroke=color, width=SYM, fill="white")


def rrect(f: Fig, x0, y0, x1, y1, r=8, color=INK, dash=None, width=THIN, fill="none") -> None:
    """Rounded rectangle outline."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts += [polar((cx, cy), r, a0 + i * 15) for i in range(7)]
    f.path(pts, closed=True, stroke=color, width=width, dash=dash, fill=fill)


def bracket(f: Fig, x0: float, x1: float, y: float, label: str, color=INK, down=False, size=TEXT,
            text_color=INK, inline=False, at: float | None = None, width: float = THIN,
            tick: float = 8, bold: bool = False, arrows: bool = False) -> None:
    """Bracket over or, with `down`, under a group; `inline` writes the label in a gap of the line, `arrows` makes it an extent mark that cannot be read as a wire."""
    sg = -1 if down else 1
    if arrows:
        for xa, xb in ((x0, x1), (x1, x0)):
            f.line((xa, y - tick), (xa, y + tick), stroke=color, width=width, cap="butt")
            f.arrowhead((xa, y), (xb, y), color)
    if inline:
        half = len(label) * size * 0.45 + 12            # half the gap left for the label
        xm = (x0 + x1) / 2 if at is None else at
        if arrows:
            f.line((x0, y), (xm - half, y), stroke=color, width=width, cap="butt")
            f.line((xm + half, y), (x1, y), stroke=color, width=width, cap="butt")
        else:
            f.path([(x0, y - tick * sg), (x0, y), (xm - half, y)], stroke=color, width=width, cap="butt")
            f.path([(xm + half, y), (x1, y), (x1, y - tick * sg)], stroke=color, width=width, cap="butt")
        lx, ly = f.px((xm, y))
        f.items.append(label_svg(lx, ly, label, size, "middle", "middle", text_color, bold=bold))
        return
    f.path([(x0, y - tick * sg), (x0, y), (x1, y), (x1, y - tick * sg)], stroke=color, width=width)
    f.text(((x0 + x1) / 2, y + 19 * sg), label, size=size, color=text_color)


def box(f: Fig, x0: float, y: float, w: float, label: str, h: float = 38, color=INK) -> None:
    """A load drawn as a box with its name inside, left edge at x0, centred on y."""
    rrect(f, x0, y - h / 2, x0 + w, y + h / 2, r=5, color=color, width=WIRE)
    f.text((x0 + w / 2, y), label, color=color)


# chain
def element(f: Fig, c: Point, kind: str, d: str = "r", side: int = 1, color=INK, width=SYM) -> Point | None:
    """A contact ("no", "nc") or an interlock ("plug") at c along d."""
    if kind == "plug":
        plug(f, c, d, color=color, width=width)
        return None
    return contact(f, c, kind, d, side, color=color, width=width)


def chain(f: Fig, y: float, x0: float, x1: float, items: list[tuple[float, str]], color=REQ,
          width=SDC_W) -> None:
    """Horizontal series path from x0 to x1 with an element at each (x, kind)."""
    xs = [x0]
    for x, _ in items:
        xs += [x - GAP - CR, x + GAP + CR]
    xs.append(x1)
    for a, b in zip(xs[::2], xs[1::2]):
        if b > a:
            f.line((a, y), (b, y), stroke=color, width=width)
    for x, kind in items:
        element(f, (x, y), kind, "r", color=color, width=SDC_SYM)


# legend
def legend(f: Fig, y: float, entries: list[tuple[str, float, str]]) -> None:
    """Symbol legend in one row at height y; `entries` are (symbol, symbol centre x, text)."""
    for sym, cx, s in entries:
        if sym in ("no", "nc", "plug"):
            f.line((cx - 30, y), (cx - GAP - CR, y), stroke=INK, width=WIRE)
            f.line((cx + GAP + CR, y), (cx + 30, y), stroke=INK, width=WIRE)
            element(f, (cx, y), sym, "r")
        elif sym == "coil":
            f.line((cx - 30, y), (cx - COIL_L / 2, y), stroke=INK, width=WIRE)
            coil(f, (cx, y), "r")
            f.line((cx + COIL_L / 2, y), (cx + 30, y), stroke=INK, width=WIRE)
        f.text((cx + 40, y), s, anchor="start")
