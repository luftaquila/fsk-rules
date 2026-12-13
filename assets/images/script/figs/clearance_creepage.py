import math

from kit import Fig, GREY, INK, REQ, SMALL, TEXT, THIN, label_svg

ID = "clearance-creepage"
CAPTION = "공간거리와 연면거리"
CLAUSE = "EF 4.3.6"

WIDTH = 1.5            # EF 4.3.6: minimum width of a structure or gap that the creepage distance relies on (mm)

# Schematic board in oblique projection (drawing units, not to scale):
# x across the conductors, y into the board from its front edge, z up from its top face
KX, KZ = 0.50, 0.42    # a unit of depth on the drawing
S = 4.4                # canvas px per unit
BOARD_T = 6            # board thickness
PAD_W, PAD_D, PAD_H = 18, 12, 4       # a conductor
LENGTH = 60            # the structure and the gap run this far in from the front edge
BOARD_D = LENGTH + 9
C1 = 10                # left edge of each conductor, of the structure and of the gap
BAR, BAR_T, BAR_H = 48, 7, 16
C2 = 75
GAP, GAP_W = 107, 16
C3 = 137
DIM_BAR = BAR_H * KX / KZ - 5.5       # the structure's dimension line, level with its top face and clear of the board's left edge
DIM_GAP = C3 + PAD_W + 11             # the gap's dimension line, on the board
BOARD_W = DIM_GAP + 5

ALT = "#d9730d"        # the second distance: orange, dotted
EDGE = dict(stroke=GREY, width=1.3)
BOARD_FILL = ("#f6f6f6", "#e6e6e6", "#d6d6d6")     # top, front, side
PAD_EDGE = "#6e6e6e"
PAD_FILL = ("#c6c6c6", "#b0b0b0", "#9c9c9c")
CREEPAGE = dict(stroke=REQ, width=2.4, dash="9 5", cap="butt")
CLEARANCE = dict(stroke=ALT, width=2.4, dash="0.1 7.5", cap="round")
HEAD = 13              # arrowhead of a distance (canvas px)
OFF = 7                # the creepage distance is drawn this far off the surface (canvas px)
OVER = (10, 19)        # the clearance passes the structure's top corners this far out and up (canvas px)
ROUND = 3              # the creepage distance passes the end of the gap this far out (units)
NAMES = -17            # height of the names under the board (units)


def P(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
    return (x + KX * y, z + KZ * y)


def box(f: Fig, x0, x1, y1, h, fills, edge) -> None:
    """A block standing on the board at its front edge: top, front and right faces."""
    top, front, side = fills
    f.poly([P(x1, 0, 0), P(x1, y1, 0), P(x1, y1, h), P(x1, 0, h)], fill=side, **edge)
    f.poly([P(x0, 0, h), P(x1, 0, h), P(x1, y1, h), P(x0, y1, h)], fill=top, **edge)
    f.poly([P(x0, 0, 0), P(x1, 0, 0), P(x1, 0, h), P(x0, 0, h)], fill=front, **edge)


def board(f: Fig) -> None:
    top, front, side = BOARD_FILL
    g0, g1 = GAP, GAP + GAP_W
    f.poly([P(BOARD_W, 0, 0), P(BOARD_W, BOARD_D, 0), P(BOARD_W, BOARD_D, -BOARD_T), P(BOARD_W, 0, -BOARD_T)], fill=side, **EDGE)
    # inside the gap: its left wall and its closed end
    f.poly([P(g0, 0, 0), P(g0, LENGTH, 0), P(g0, LENGTH, -BOARD_T), P(g0, 0, -BOARD_T)], fill=side, **EDGE)
    f.poly([P(g0, LENGTH, 0), P(g1, LENGTH, 0), P(g1, LENGTH, -BOARD_T), P(g0, LENGTH, -BOARD_T)], fill=front, **EDGE)
    f.poly([P(0, 0), P(g0, 0), P(g0, LENGTH), P(g1, LENGTH), P(g1, 0), P(BOARD_W, 0), P(BOARD_W, BOARD_D), P(0, BOARD_D)],
           fill=top, **EDGE)
    # the structure: one piece with the board
    b0, b1 = BAR, BAR + BAR_T
    f.poly([P(b1, 0, 0), P(b1, LENGTH, 0), P(b1, LENGTH, BAR_H), P(b1, 0, BAR_H)], fill=side, **EDGE)
    f.poly([P(b0, 0, BAR_H), P(b1, 0, BAR_H), P(b1, LENGTH, BAR_H), P(b0, LENGTH, BAR_H)], fill=top, **EDGE)
    f.poly([(0, -BOARD_T), (g0, -BOARD_T), (g0, 0), (b1, 0), (b1, BAR_H), (b0, BAR_H), (b0, 0), (0, 0)], fill=front, **EDGE)
    f.poly([(g1, -BOARD_T), (BOARD_W, -BOARD_T), (BOARD_W, 0), (g1, 0)], fill=front, **EDGE)
    for x in (C1, C2, C3):
        box(f, x, x + PAD_W, PAD_D, PAD_H, PAD_FILL, dict(stroke=PAD_EDGE, width=1.3))


def shift(f: Fig, p, dx: float, dy: float):
    """A drawing point moved by canvas px (dy up)."""
    x, y = f.px(p)
    return f.unpx((x + dx, y - dy))


def distance(f: Fig, pts, style) -> None:
    """A distance between two conductors: a line through the points with an arrowhead at each end."""
    q = [f.px(p) for p in pts]
    for i, j in ((0, 1), (-1, -2)):
        L = math.hypot(q[j][0] - q[i][0], q[j][1] - q[i][1])
        k = (HEAD - 3) / L
        q[i] = (q[i][0] + (q[j][0] - q[i][0]) * k, q[i][1] + (q[j][1] - q[i][1]) * k)
    f.path([f.unpx(p) for p in q], **style)
    f.arrowhead(pts[0], pts[1], color=style["stroke"], size=HEAD)
    f.arrowhead(pts[-1], pts[-2], color=style["stroke"], size=HEAD)


def distances(f: Fig) -> None:
    b0, b1 = BAR, BAR + BAR_T
    g0, g1 = GAP, GAP + GAP_W
    c1, c2 = C1 + PAD_W, C2 + PAD_W
    # over the structure, in the plane of the front edge
    distance(f, [shift(f, P(c1, 0), 0, OFF), shift(f, P(b0, 0), -OFF, OFF), shift(f, P(b0, 0, BAR_H), -OFF, OFF),
                 shift(f, P(b1, 0, BAR_H), OFF, OFF), shift(f, P(b1, 0), OFF, OFF), shift(f, P(C2, 0), 0, OFF)], CREEPAGE)
    distance(f, [P(c1, 0, PAD_H), shift(f, P(b0, 0, BAR_H), -OVER[0], OVER[1]),
                 shift(f, P(b1, 0, BAR_H), OVER[0], OVER[1]), P(C2, 0, PAD_H)], CLEARANCE)
    # at the gap: straight across it, and on the board around its closed end
    distance(f, [P(c2, 0, PAD_H), P(C3, 0, PAD_H)], CLEARANCE)
    turn, foot = P(g1 + ROUND, LENGTH + ROUND), P(C3, PAD_D)
    edge = PAD_H + KZ * PAD_D                         # the conductor's top rear edge hides the end of the path
    t = (turn[1] - edge) / (turn[1] - foot[1])
    end = (turn[0] + (foot[0] - turn[0]) * t, edge)
    assert end[0] >= P(C3, PAD_D)[0]
    distance(f, [P(c2, PAD_D), P(g0 - ROUND, LENGTH + ROUND), turn, end], CREEPAGE)


def widths(f: Fig) -> None:
    """How far the structure and the gap run, each dimensioned on its outer side with extension lines along x."""
    label = f"{WIDTH} mm min."
    # the structure: level with its top face; the front extension line starts beyond the clearance, which rises to that corner
    c1 = C1 + PAD_W
    rise = (BAR_H - PAD_H) / (BAR_H + f.mm(OVER[1]) - PAD_H)
    clear = c1 + (BAR - f.mm(OVER[0]) - c1) * rise - f.mm(8)
    for y, x in ((0, clear), (LENGTH, BAR - f.mm(6))):
        f.line(P(x, y, BAR_H), P(DIM_BAR - f.mm(5), y, BAR_H), stroke=INK, width=THIN)
    f.dim(P(DIM_BAR, 0, BAR_H), P(DIM_BAR, LENGTH, BAR_H), label, ext=False, size=SMALL)
    # the gap: on the board, from the front edge to an extension line from the gap's closed end
    f.line(P(GAP + GAP_W + f.mm(6), LENGTH), P(DIM_GAP + f.mm(5), LENGTH), stroke=INK, width=THIN)
    f.dim(P(DIM_GAP, 0), P(DIM_GAP, LENGTH), label, ext=False, size=SMALL, along=0.41, halo=False)


def names(f: Fig) -> None:
    b1 = BAR + BAR_T
    f.leader(P(b1, LENGTH - 10, 9), "구조물", (b1 + 37, 38), arrow=True)
    f.leader((C1 + PAD_W, 1 - BOARD_T), "PCB 기판", (C1 + PAD_W - 2, NAMES), anchor="end", arrow=True)
    f.leader((GAP + 10, -2.5), "공극", (GAP + 6, NAMES), anchor="end", arrow=True)
    # one name for the conductors, a line to two of them
    x = (C1 + PAD_W + C2) / 2
    f.text((x, NAMES), "도체")
    for dx, tip in ((-3, C1 + PAD_W - 6), (3, C2 + 6)):
        f.arrow((x + dx, NAMES + f.mm(16)), (tip, PAD_H / 2), color=INK)


def key(f: Fig) -> None:
    """The two distances named, in one row with the names under the board."""
    x, y = f.px((GAP + 30, NAMES))
    for label, style in (("공간거리", CLEARANCE), ("연면거리", CREEPAGE)):
        f.line(f.unpx((x, y)), f.unpx((x + 46, y)), **style)
        f.items.append(label_svg(x + 56, y, label, TEXT, "start", "middle", INK))
        x += 176


def build() -> Fig:
    f = Fig(1000, 380)
    f.scale(S, (34, 240))
    board(f)
    widths(f)
    distances(f)
    names(f)
    key(f)
    return f
