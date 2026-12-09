from kit import (Fig, GREY, INK, NG, REQ, SMALL, ZONE, pill, polar)

ID = "front-hoop-laminate"
CAPTION = "전방 롤 후프 적층 요구사항"
CLAUSE = "T 3.10.4"

OVERLAP = 25          # the wrapping laminate overlaps 25 mm or more on each side (T 3.10.4)
TUBE_OD = 25          # front hoop tube 25 mm x 1.8 mm (최소 재료 요구사항 표)
TUBE_WALL = 1.8
# schematic build-up (mm): plies thickened so that they can be seen
PLY = 0.9             # one ply
PLIES = 3             # the wrap has the same plies as the wall laminate it joins
CORE = 8              # wall core
MARGIN = 14           # wall beyond the end of the overlap
GAP = 12              # between the two sections (mm at drawing scale)

S = 4.4               # px per mm, both sections (same scale, so tube and panel match)

R = TUBE_OD / 2
T = PLY * PLIES       # laminate thickness


PLY_SEP = 0.9         # white line between plies of the wrap (canvas px)


def plies(f: Fig, x0: float, x1: float, y0: float, color: str) -> None:
    """A flat laminate of PLIES plies from y0 upwards, plies separated by thin white lines."""
    f.rect(x0, y0, x1, y0 + T, stroke="none", width=0, fill=color)
    for i in range(1, PLIES):
        f.line((x0, y0 + i * PLY), (x1, y0 + i * PLY), stroke="white", width=PLY_SEP, cap="butt")


def wall(f: Fig, x0: float, x1: float) -> None:
    """Monocoque wall as context: grey, with thin lines at the ply boundaries of the inner and outer laminate."""
    f.rect(x0, -2 * T - CORE, x1, 0, stroke="none", width=0, fill=ZONE)
    for base in (-T, -2 * T - CORE):
        for i in range(PLIES + 1):
            y = base + i * PLY
            if base + i * PLY not in (0, -2 * T - CORE):
                f.line((x0, y), (x1, y), stroke=GREY, width=0.8, cap="butt")
    f.rect(x0, -2 * T - CORE, x1, 0, stroke=GREY, width=1.4, fill="none")


def annulus(f: Fig, c, r0: float, r1: float, fill: str) -> None:
    """A filled ring between radii r0 and r1 (drawn as an area, so its width is exact)."""
    def loop(r):
        pts = [f.px(polar(c, r, a)) for a in range(0, 360, 4)]
        return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"
    f.items.append(f'<path d="{loop(r1)} {loop(r0)}" fill="{fill}" fill-rule="evenodd" stroke="none"/>')


def tube(f: Fig, c, width=3.0) -> None:
    """Hoop tube section as a grey ring kept inside R, since the kit thickens structure strokes."""
    drawn = max(width * 1.6, 4.6)
    f.circle(c, R - f.mm(drawn / 2), stroke=GREY, width=width, fill="white")


def build() -> Fig:
    f = Fig(1000, 300)

    # main section: the wrap goes all the way round
    f.scale(S, (358, 200))
    reach = R + T + OVERLAP                   # end of each tail
    xe = reach + MARGIN
    xe2 = R + T + 16                          # half width of the wrong example's panel
    wall(f, -xe, xe)
    c = (0, R + T)                            # tube centre: the ring's outside touches the wall
    # tails: plies continuous with the ring's plies (inner ply of the ring = top ply of the tail)
    plies(f, -reach, reach, 0, REQ)
    # ring: the same plies all the way round
    annulus(f, c, R, R + T, REQ)
    for i in range(1, PLIES):
        f.circle(c, R + i * PLY, stroke="white", width=PLY_SEP)
    tube(f, c)
    # 25 mm or more on each side, from the side of the ring to the end of the tail
    for s in (-1, 1):
        a, b = (s * (R + T), c[1]), (s * reach, c[1])
        f.line((s * reach, T + f.mm(4)), (s * reach, c[1] + f.mm(6)), stroke=INK, width=1.0)
        f.dim(a, b, f"{OVERLAP} mm min.", offset=0, ext=False, color=INK, text_side=s, size=SMALL)
    mx, my = f.px((0, 2 * (R + T)))
    pill(f, mx, my - 24, kind="ok")

    # wrong example, same scale: the wrap stops short of the full circumference
    cx = 358 + (xe + GAP + xe2) * S
    f.scale(S, (cx, 200))
    wall(f, -xe2, xe2)
    c2 = (0, R)                               # tube sits on the wall, nothing under it
    tail = xe2 - 4
    arc_out = [polar(c2, R + T, a) for a in range(180, -1, -6)]
    arc_in = [polar(c2, R, a) for a in range(0, 181, 6)]
    omega = ([(-tail, T), (-(R + T), T)] + arc_out + [(R + T, T), (tail, T), (tail, 0), (R, 0)]
             + arc_in + [(-R, 0), (-tail, 0)])
    f.poly(omega, stroke="none", width=0, fill=NG)
    tube(f, c2)
    f.arc(c2, R + f.mm(5), 205, 335, stroke=NG, width=2.0, dash="2 5")
    mx, my = f.px((0, 2 * R + T))
    pill(f, mx, my - 24, kind="ng")
    return f
