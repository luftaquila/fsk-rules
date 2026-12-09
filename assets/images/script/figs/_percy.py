import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import (Fig, GREY, INK, REQ, REQ_FILL, SMALL, TEXT, THIN, _f, _weight, polar)  # noqa: E402

TORSO_UP = 37          # 490 mm line, degrees above the horizontal towards the rear
SEAT_BACK = 45         # seat back, degrees from the vertical
SEAT_BOTTOM = 15       # seat bottom, rising towards the front
PEDAL_DIR = 5          # lower circle centre to the pedal face, degrees above the horizontal
PAD_T, PAD_H = 40, 220  # head restraint pad thickness and height
FLOOR = -330           # low enough for the 490 mm dimension to sit under the seat
PEDAL_PAD = (40, 170)  # pedal pad thickness and height
STRUCT_W = 3.0         # seat, pedal arm and floor: grey structure weight
TEMPLATE_W = 2.5       # template circles and lines (REQ)
SEAT_SHELL = 28        # thickness of the seat shell drawn behind its surface (illustrative)
PART_FILL = "#ececec"  # light grey fill of context parts (head restraint, pedal pad)
GAP_DRAWN = 75         # head restraint gap as drawn: exaggerated so the 25 mm reads at print size
PEDAL_PIVOT_DX = -60   # pedal arm foot, relative to the pad face


def geometry(hip_d, head_d, torso, neck, pedal, gap):
    """Key points in mm; lower circle centre at the origin, front towards -x."""
    H = (0.0, 0.0)
    S = polar(H, torso, TORSO_UP)
    U = (S[0], S[1] + neck)
    r1, r3 = hip_d / 2, head_d / 2
    a = math.radians(SEAT_BACK)
    nb = (-math.sin(a), math.cos(a))                 # seat back normal, towards the driver
    eb = (math.sin(a), math.cos(a))                  # up the seat back
    tb = (S[0] - r1 * nb[0], S[1] - r1 * nb[1])      # middle circle touches the seat back
    b = math.radians(SEAT_BOTTOM)
    nu = (math.sin(b), math.cos(b))                  # seat bottom normal, up
    du = (-math.cos(b), math.sin(b))                 # forward along the seat bottom
    tu = (H[0] - r1 * nu[0], H[1] - r1 * nu[1])      # lower circle touches the seat bottom
    # seat back meets seat bottom
    det = eb[0] * du[1] - eb[1] * du[0]
    t = ((tu[0] - tb[0]) * du[1] - (tu[1] - tb[1]) * du[0]) / det
    J = (tb[0] + eb[0] * t, tb[1] + eb[1] * t)
    pad_face = U[0] + r3 + gap
    post_x = pad_face + PAD_T
    k = (post_x - tb[0]) / eb[0]
    K = (post_x, tb[1] + eb[1] * k)                  # seat back meets the head restraint post
    F = polar(H, pedal, 180 - PEDAL_DIR)             # rearmost point of the pedal face
    return dict(H=H, S=S, U=U, r1=r1, r3=r3, tb=tb, tu=tu, du=du, J=J, K=K, pad_face=pad_face,
                post_x=post_x, F=F)


def template(f: Fig, H, S, U, r1, r3, width=None) -> None:
    """The template in the requirement colour."""
    width = TEMPLATE_W if width is None else width
    for c, r in ((H, r1), (S, r1), (U, r3)):
        f.circle(c, r, stroke=REQ, width=width, fill="white")
    f.path([H, S, U], stroke=REQ, width=width)
    for c in (H, S, U):
        f.circle(c, f.mm(2.6), stroke="none", fill=REQ)


def _meet(p, n, q, m, dp, dq):
    """Intersection of the lines {x: (x - p)·n = dp} and {x: (x - q)·m = dq}."""
    c1 = p[0] * n[0] + p[1] * n[1] + dp
    c2 = q[0] * m[0] + q[1] * m[1] + dq
    det = n[0] * m[1] - n[1] * m[0]
    return ((c1 * m[1] - c2 * n[1]) / det, (n[0] * c2 - m[0] * c1) / det)


def seat(f: Fig, g, top) -> None:
    """The seat: a shell behind a surface line offset so that the template circles touch its edge without crossing it."""
    a, b = math.radians(SEAT_BACK), math.radians(SEAT_BOTTOM)
    nb = (-math.sin(a), math.cos(a))                 # seat back normal, towards the driver
    nu = (math.sin(b), math.cos(b))                  # seat bottom normal, up
    d = f.mm((_weight(STRUCT_W) + _weight(TEMPLATE_W)) / 2)
    T = SEAT_SHELL
    tb, tu, du = g["tb"], g["tu"], g["du"]
    # the surface: tangent lines moved by -d along their normals
    J1 = _meet(tu, nu, tb, nb, -d, -d)
    front1 = (tu[0] + du[0] * 190 - nu[0] * d, tu[1] + du[1] * 190 - nu[1] * d)
    eb = (math.sin(a), math.cos(a))
    k = (g["post_x"] - J1[0]) / eb[0]
    K1 = (g["post_x"], J1[1] + eb[1] * k)
    # the shell's back face, T further out
    J2 = _meet(tu, nu, tb, nb, -d - T, -d - T)
    front2 = (front1[0] - nu[0] * T, front1[1] - nu[1] * T)
    k2 = (g["post_x"] - J2[0]) / eb[0]
    K2 = (g["post_x"], J2[1] + eb[1] * k2)           # the shell ends at the head restraint post
    f.poly([front1, J1, K1, K2, J2, front2], stroke="none", width=0, fill=PART_FILL)
    f.path([front1, J1, K1, (K1[0], top)], stroke=GREY, width=STRUCT_W)


def adjust_arrow(f: Fig, at, to) -> None:
    """Arrow for the seat moved fully back or the pedals fully forward."""
    f.arrow(at, to, color=INK, width=1.4)


def draw(f: Fig, *, hip_d, head_d, torso, neck, pedal, gap, year) -> None:
    """`year` 2027: upper circle up to `gap` from the head restraint; 2028: circles on the seat in the driving posture, upper circle exactly `gap` away, distance to the pedal's rearmost actuation face."""
    g = geometry(hip_d, head_d, torso, neck, pedal, GAP_DRAWN)
    H, S, U, F, J, K = g["H"], g["S"], g["U"], g["F"], g["J"], g["K"]
    r1, r3 = g["r1"], g["r3"]
    f.view(-1085, FLOOR - 12, 760, 790, box=(6, 6, f.width - 6, f.height - 6))

    # seat, head restraint, pedal, floor (context)
    pt, ph = PEDAL_PAD
    f.line((F[0] - 170, FLOOR), (g["post_x"] + 30, FLOOR), stroke=GREY, width=STRUCT_W)
    seat(f, g, top=U[1] + PAD_H / 2 + 40)
    pad_y0, pad_y1 = U[1] - PAD_H / 2, U[1] + PAD_H / 2
    f.poly([(g["pad_face"], pad_y0), (g["post_x"], pad_y0), (g["post_x"], pad_y1), (g["pad_face"], pad_y1)],
           stroke=GREY, width=1.4, fill=PART_FILL)
    f.line((F[0] + PEDAL_PIVOT_DX, FLOOR), (F[0] - pt / 2, F[1] - ph / 2 + 10), stroke=GREY, width=STRUCT_W)
    pad = [(F[0] - pt, F[1] - ph / 2), (F[0], F[1] - ph / 2), (F[0], F[1] + ph / 2), (F[0] - pt, F[1] + ph / 2)]
    if year == 2027:
        # the reference is the pedal: the whole pad outlined black
        f.poly(pad, stroke=REQ, width=2.4, fill=PART_FILL)
    else:
        # the reference is the rearmost actuation face: only the face drawn black
        f.poly(pad, stroke=GREY, width=1.4, fill=PART_FILL)
        f.line((F[0], F[1] - ph / 2), (F[0], F[1] + ph / 2), stroke=REQ, width=4, cap="butt")

    # head restraint gap
    xr = U[0] + r3                                   # rearmost point of the upper circle
    if year == 2027:
        # a range: the circle's rear may lie anywhere in the shaded band
        f.poly([(xr, pad_y0), (g["pad_face"], pad_y0), (g["pad_face"], pad_y1), (xr, pad_y1)],
               stroke=REQ, width=1.2, fill=REQ_FILL)
        f.line((xr, pad_y1 + 8), (xr, pad_y1 + 95), stroke=INK, width=THIN)
        f.line((g["pad_face"], pad_y1 + 8), (g["pad_face"], pad_y1 + 95), stroke=INK, width=THIN)
        yd = pad_y1 + 80
        f.dim((xr, yd), (g["pad_face"], yd), "", offset=0, ext=False, outside=True, color=REQ)
        f.text((xr - 60, yd), f"{gap} mm max.", size=SMALL, color=REQ, anchor="end", dx=-6, halo=True)
    else:
        # exact: one dimension across the gap at the circle's rearmost point
        a, b = (xr, U[1]), (g["pad_face"], U[1])
        f.line(a, b, stroke=REQ, width=1.4)
        f.arrowhead(a, b, color=REQ)
        f.arrowhead(b, a, color=REQ)
        f.text((g["post_x"], pad_y0), f"{gap} mm", size=SMALL, color=REQ, anchor="end", dx=-26, dy=20, halo=True)

    # the template, placed
    template(f, H, S, U, r1, r3)

    # distance to the pedal as a radius about the lower circle's centre, dimensioned on its arc
    up = 180 - PEDAL_DIR - 11
    f.arc(H, pedal, 180 - PEDAL_DIR + 9, up - 2.5, stroke=INK, width=1.6, dash="2 5")
    f.line(H, F, stroke=REQ, width=TEMPLATE_W)        # part of the template, same weight as its other lines
    f.arrow(H, polar(H, pedal, up), color=REQ)
    f.text(polar(H, pedal * 0.6, up), f"R{pedal} mm min.", size=SMALL, color=REQ, rotate=up - 180, dy=-13, halo=True)

    # part names
    f.leader((g["post_x"] - PAD_T / 2, U[1] - PAD_H / 2), "헤드레스트", (g["post_x"] - 20, U[1] - PAD_H / 2 - 95),
             anchor="start", size=SMALL)
    back = (J[0] + (K[0] - J[0]) * 0.82 + 30, J[1] + (K[1] - J[1]) * 0.82 - 30)   # above the 490 mm dimension
    f.leader(back, "시트 등받이", (back[0] + 80, back[1] - 60), anchor="start", size=SMALL)
    f.leader((g["tu"][0] - 150, g["tu"][1] + 28), "시트 바닥", (g["tu"][0] - 330, FLOOR + 70), anchor="end", size=SMALL)
    f.text((F[0] - pt / 2 - 55, F[1] + ph / 2 + 45), "페달", size=SMALL)       # above the pad, clear of the arc

    # circles on the seat
    f.circle(g["tb"], f.mm(3.5), stroke="white", width=1.2, fill=REQ)
    if year == 2028:
        f.circle(g["tu"], f.mm(3.5), stroke="white", width=1.2, fill=REQ)

    # the template's own values: centre distances clear of the seat's shell and in front of the neck
    f.dim(H, S, f"{torso:,} mm", offset=-f.s * 250, size=SMALL)
    f.dim(S, U, f"{neck:,} mm", offset=f.s * (r3 + 60), size=SMALL)
    # diameters: a leader in line with the centre, its arrow on the circle
    for c, r, d, ang in ((H, r1, hip_d, 105), (S, r1, hip_d, 198), (U, r3, head_d, 140)):
        f.leader(polar(c, r, ang), f"⌀{d:,} mm", polar(c, r + f.mm(52), ang), anchor="end", size=SMALL, arrow=True)
