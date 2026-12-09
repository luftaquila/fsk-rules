from __future__ import annotations

import math

Point = tuple[float, float]


def bezier(start: Point, segs, n: int = 20) -> list[Point]:
    """Polyline through cubic Bezier segments (c1, c2, p) and straight segments (p,)."""
    pts, p0 = [start], start
    for seg in segs:
        if len(seg) == 1:
            pts.append(seg[0])
            p0 = seg[0]
            continue
        c1, c2, p3 = seg
        for i in range(1, n + 1):
            t = i / n
            u = 1 - t
            pts.append((u ** 3 * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * p3[0],
                        u ** 3 * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * p3[1]))
        p0 = p3
    return pts


def at_y(a: Point, b: Point, y: float) -> Point:
    """Point of the line a-b at height y."""
    t = (y - a[1]) / (b[1] - a[1])
    return (a[0] + (b[0] - a[0]) * t, y)


def y_at(pts: list[Point], x: float) -> float:
    """Height of a polyline (x increasing) at x."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1 and x1 > x0:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    raise ValueError(f"x={x} outside the polyline")


def fillet(a: Point, p: Point, b: Point, r: float, n: int = 10) -> list[Point]:
    ua = (a[0] - p[0], a[1] - p[1])
    ub = (b[0] - p[0], b[1] - p[1])
    la, lb = math.hypot(*ua), math.hypot(*ub)
    ua, ub = (ua[0] / la, ua[1] / la), (ub[0] / lb, ub[1] / lb)
    th = math.acos(max(-1, min(1, ua[0] * ub[0] + ua[1] * ub[1])))
    t = r / math.tan(th / 2)
    p1 = (p[0] + ua[0] * t, p[1] + ua[1] * t)
    p2 = (p[0] + ub[0] * t, p[1] + ub[1] * t)
    bis = (ua[0] + ub[0], ua[1] + ub[1])
    lbis = math.hypot(*bis)
    c = (p[0] + bis[0] / lbis * r / math.sin(th / 2), p[1] + bis[1] / lbis * r / math.sin(th / 2))
    a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
    a2 = math.atan2(p2[1] - c[1], p2[0] - c[0])
    d = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    return [(c[0] + r * math.cos(a1 + d * i / n), c[1] + r * math.sin(a1 + d * i / n)) for i in range(n + 1)]


def rounded(corners: list[Point], r: float, n: int = 6) -> list[Point]:
    pts = []
    for i, p in enumerate(corners):
        pts += fillet(corners[i - 1], p, corners[(i + 1) % len(corners)], r, n)
    return pts


def circle_pts(c: Point, r: float, n: int = 180) -> list[Point]:
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def hull(pts: list[Point]) -> list[Point]:
    """Convex hull, counter-clockwise."""
    P = sorted(set((round(x, 4), round(y, 4)) for x, y in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def clip(subject: list[Point], window: list[Point]) -> list[Point]:
    """Sutherland-Hodgman: subject polygon clipped by a convex, counter-clockwise window."""
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9

    def cut(p, q, a, b):
        x1, y1, x2, y2 = p[0], p[1], q[0], q[1]
        x3, y3, x4, y4 = a[0], a[1], b[0], b[1]
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

    out = subject
    for i in range(len(window)):
        a, b = window[i], window[(i + 1) % len(window)]
        src, out = out, []
        for j in range(len(src)):
            p, q = src[j - 1], src[j]
            if inside(q, a, b):
                if not inside(p, a, b):
                    out.append(cut(p, q, a, b))
                out.append(q)
            elif inside(p, a, b):
                out.append(cut(p, q, a, b))
    return out


def offset(pts: list[Point], d: float) -> list[Point]:
    """Closed polygon moved outwards by d (mitred corners)."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1 if area > 0 else -1          # counter-clockwise: the outward normal is to the right
    lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        nx, ny = sgn * (b[1] - a[1]) / L, -sgn * (b[0] - a[0]) / L
        lines.append(((a[0] + nx * d, a[1] + ny * d), (b[0] + nx * d, b[1] + ny * d)))
    out = []
    for i in range(n):
        (p1, p2), (p3, p4) = lines[i - 1], lines[i]
        den = (p1[0] - p2[0]) * (p3[1] - p4[1]) - (p1[1] - p2[1]) * (p3[0] - p4[0])
        if abs(den) < 1e-9:
            out.append(p3)
            continue
        t = ((p1[0] - p3[0]) * (p3[1] - p4[1]) - (p1[1] - p3[1]) * (p3[0] - p4[0])) / den
        out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
    return out


def dedupe(pts: list[Point], tol: float = 0.5) -> list[Point]:
    """Drop consecutive points closer than tol (offset needs distinct vertices)."""
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= tol:
        out.pop()
    return out


def arc_on_boundary(poly: list[Point], c: Point, r: float, tol: float = 0.5) -> list[Point]:
    """The longest run of polygon vertices lying on the circle (c, r)."""
    on = [abs(math.hypot(p[0] - c[0], p[1] - c[1]) - r) < tol for p in poly]
    best, run = [], []
    for p, k in zip(poly + poly, on + on):
        if k:
            run.append(p)
            if len(run) > len(best):
                best = list(run)
        else:
            run = []
    return best[:len(poly)]


