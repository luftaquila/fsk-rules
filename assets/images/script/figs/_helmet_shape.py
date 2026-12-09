import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import Fig, INK, LINE  # noqa: E402

LENGTH, HEIGHT, WIDTH = 330, 300, 250
ORIGIN = (170, 145)        # head centre, placed at the drawing point
SHIELD_GREY = "#d2d2d2"


def _bez(p0, p1, p2, p3, n=20):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _chain(start, segs):
    pts, cur = [start], start
    for s in segs:
        pts += [s[0]] if len(s) == 1 else _bez(cur, *s)[1:]
        cur = s[-1]
    return pts


# side view, drawn level so that the helmet looks straight ahead
DOME_C, DOME_R = (180, 150), 150
_T_FRONT, _T_BROW, _T_BACK = 165.0, 162.0, -25.0   # dome angles: where the front joins, the brow, the lower back


def _dome(t):
    a = math.radians(t)
    return (DOME_C[0] + DOME_R * math.cos(a), DOME_C[1] + DOME_R * math.sin(a))


_NOSE_LOW, NOSE = (3.5, 76), (3, 88)               # the nose: below it the chin bar, above it the shield
BROW = _dome(_T_BROW)                              # top of the shield at the front
REAR_CORNER = (284, 48)                            # the lower edge ends here, below the back of the head
CHIN_CORNER = (56, 8)                              # and starts here, behind the chin bar
_FACE = (NOSE, (10, 122), (24, 158), _dome(_T_FRONT))          # front of the shield, rising steeply
_CHIN_FRONT = [((44, 6), (37, 9), (33, 18)),                   # corner of the chin bar
               ((22, 40), (10, 60), _NOSE_LOW),                # chin bar front, cut back towards the neck
               ((1, 80), (1, 84), NOSE)]                       # the nose
_SHELL = (_bez(*_FACE)
          + [_dome(_T_FRONT + (_T_BACK - _T_FRONT) * i / 72) for i in range(1, 73)]
          + _chain(_dome(_T_BACK), [((307, 68), (298, 52), REAR_CORNER)])[1:]
          + _chain(CHIN_CORNER, _CHIN_FRONT)[:-1])             # straight lower edge, then the chin bar
# shield: straight top edge from the brow back to the temple, round lower edge sweeping to the nose
_EYE_REAR = (168, 198)
_EYE_LOW = ((176, 190), (176, 132), (104, 92), NOSE)           # down behind the eyes and forward to the nose
_front = _bez(*_FACE)[:-1] + [_dome(_T_FRONT + (_T_BROW - _T_FRONT) * i / 4) for i in range(5)]
_EYE = _front + [_EYE_REAR] + _chain(_EYE_REAR, [((173, 198), (176, 195), (176, 190)), _EYE_LOW[1:]])[1:-1]
_TRIM = _chain((48, 20), [((120, 31), (200, 45), (272, 60))])
# chin guard: the fixed front below the shield, back to about the jaw joint
_CHIN_BACK = 122
_low = _bez(*_EYE_LOW)[::-1]                                   # shield's lower edge, nose rearwards
_edge = [p for p in _low if p[0] <= _CHIN_BACK]
_foot_x = _CHIN_BACK + 4
_foot = (_foot_x, CHIN_CORNER[1] + (REAR_CORNER[1] - CHIN_CORNER[1]) * (_foot_x - CHIN_CORNER[0]) / (REAR_CORNER[0] - CHIN_CORNER[0]))
_CHIN = _edge + [_foot] + _chain(CHIN_CORNER, _CHIN_FRONT)[:-1]

# front view (x from the centre line)
_F_HALF = _chain((0, 300), [((69, 300), (125, 244), (125, 175)), ((125, 90), (95, 20), (48, 5)),
                            ((30, 1), (15, 0), (0, 0))])   # round all the way down to the chin
_F_SHELL = _F_HALF + [(-x, y) for x, y in reversed(_F_HALF[1:-1])]
_F_EYE_HALF = _chain((0, 198), [((96, 198),), ((112, 198), (118, 186), (116, 170)),
                                ((112, 120), (60, 90), (0, 90))])
_F_EYE = _F_EYE_HALF + [(-x, y) for x, y in reversed(_F_EYE_HALF[1:-1])]
_F_TRIM = _chain((-66, 24), [((-38, 9), (38, 9), (66, 24))])
_F_ORIGIN = (0, ORIGIN[1])


def _local(pts, origin=ORIGIN):
    return [(x - origin[0], y - origin[1]) for x, y in pts]


def _place(p, c, scale, rot):
    a = math.radians(rot)
    x, y = p[0] * scale, p[1] * scale
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


def point(p, c=(0, 0), scale=1.0, rot=0.0):
    """A helmet point given in helmet millimetres (x from the front, y from the lower edge)."""
    return _place((p[0] - ORIGIN[0], p[1] - ORIGIN[1]), c, scale, rot)


def outline(c=(0, 0), scale=1.0, rot=0.0):
    return [_place(p, c, scale, rot) for p in _local(_SHELL)]


def chin(c=(0, 0), scale=1.0, rot=0.0):
    """Outline of the chin guard (the fixed front below the shield)."""
    return [_place(p, c, scale, rot) for p in _local(_CHIN)]


def draw(f: Fig, c=(0, 0), scale=1.0, rot=0.0, stroke=INK, width=LINE, fill="white",
         shield_fill=SHIELD_GREY, chin_fill=None, chin_stroke=None, detail=True) -> None:
    """Helmet with its head centre at `c`, facing -x, rotated `rot` degrees counter-clockwise; `detail` adds the pivot and the trim."""
    P = lambda pts: [_place(p, c, scale, rot) for p in _local(pts)]
    f.path(P(_SHELL), closed=True, stroke="none", width=0, fill=fill)
    if chin_fill:
        f.path(P(_CHIN), closed=True, stroke="none", width=0, fill=chin_fill)
    if chin_stroke:
        f.path(P(_CHIN), closed=True, stroke=chin_stroke, width=width * 0.55, fill="none")
    if detail:
        f.path(P(_TRIM), stroke=stroke, width=width * 0.5, fill="none")
    f.path(P(_EYE), closed=True, stroke=stroke, width=width * 0.7, fill=shield_fill)
    f.path(P(_SHELL), closed=True, stroke=stroke, width=width, fill="none")


def draw_front(f: Fig, c=(0, 0), scale=1.0, stroke=INK, width=LINE, fill="white",
               shield_fill=SHIELD_GREY) -> None:
    """Helmet seen from the front (or, without meaning, from behind), head centre at `c`."""
    P = lambda pts: [_place(p, c, scale, 0) for p in _local(pts, _F_ORIGIN)]
    f.path(P(_F_SHELL), closed=True, stroke="none", width=0, fill=fill)
    f.path(P(_F_TRIM), stroke=stroke, width=width * 0.5, fill="none")
    f.path(P(_F_EYE), closed=True, stroke=stroke, width=width * 0.7, fill=shield_fill)
    f.path(P(_F_SHELL), closed=True, stroke=stroke, width=width, fill="none")


def draw_rear(f: Fig, c=(0, 0), scale=1.0, stroke=INK, width=LINE, fill="white") -> None:
    """Helmet seen from behind: the plain shell."""
    P = lambda pts: [_place(p, c, scale, 0) for p in _local(pts, _F_ORIGIN)]
    f.path(P(_F_SHELL), closed=True, stroke=stroke, width=width, fill=fill)
    f.path(P(_F_TRIM), stroke=stroke, width=width * 0.5, fill="none")
