from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import Fig, GREY  # noqa: E402
import _helmet_shape as HS  # noqa: E402

Point = tuple[float, float]

BODY_FILL = "#f0f0f0"
OUTLINE_W = 1.5

# segment lengths (mm)
TORSO = 470          # hip joint to the shoulders (centre of the upper chest)
HEAD = 270           # shoulders to the head centre
THIGH, SHIN, FOOT = 430, 415, 185
UPPER_ARM, FOREARM = 290, 250
# radii (mm)
R_HIP, R_CHEST, R_NECK = 106, 114, 56
R_THIGH = (96, 66)
R_SHIN = (64, 44)
R_FOOT = (44, 30)
R_UPPER = (48, 40)
R_FORE = (40, 32)
R_HAND = 36


def unit(deg: float) -> Point:
    return (math.cos(math.radians(deg)), math.sin(math.radians(deg)))


def add(p: Point, v: Point, k: float = 1.0) -> Point:
    return (p[0] + v[0] * k, p[1] + v[1] * k)


def tapered(a: Point, ra: float, b: Point, rb: float, n: int = 16) -> list[Point]:
    """Outline of the convex hull of two circles (a limb that tapers from ra to rb)."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    th = math.atan2(b[1] - a[1], b[0] - a[0])
    al = math.acos(max(-1.0, min(1.0, (ra - rb) / d))) if d > abs(ra - rb) else math.pi / 2
    arc = lambda c, r, t0, t1: [(c[0] + r * math.cos(t0 + (t1 - t0) * i / n), c[1] + r * math.sin(t0 + (t1 - t0) * i / n))
                                for i in range(n + 1)]
    return arc(a, ra, th + al, th + 2 * math.pi - al) + arc(b, rb, th - al, th + al)


def _elbow(shoulder: Point, hand: Point) -> Point:
    """Elbow of an arm with fixed segment lengths, the lower of the two solutions."""
    dx, dy = hand[0] - shoulder[0], hand[1] - shoulder[1]
    d = min(math.hypot(dx, dy), UPPER_ARM + FOREARM - 1)
    a = (UPPER_ARM ** 2 - FOREARM ** 2 + d * d) / (2 * d)
    h = math.sqrt(max(UPPER_ARM ** 2 - a * a, 0.0))
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    m = (shoulder[0] + ux * a, shoulder[1] + uy * a)
    e1, e2 = (m[0] - uy * h, m[1] + ux * h), (m[0] + uy * h, m[1] - ux * h)
    return e1 if e1[1] < e2[1] else e2


def _union(f: Fig, shapes, stroke, width, fill) -> None:
    """Several overlapping shapes as one silhouette: outlines first, fills on top."""
    for s in shapes:
        f.path(s, closed=True, stroke=stroke, width=2 * width, fill=fill)
    for s in shapes:
        f.path(s, closed=True, stroke="none", width=0, fill=fill)


def seated(f: Fig, hip: Point, back: float, thigh: float, shin: float, foot: float = 75,
           neck: float = 10, head: float = 0, hands: Point | None = None, lean: float = 0.0,
           stroke=GREY, fill=BODY_FILL, width=OUTLINE_W, helmet_stroke=None, helmet_width=None,
           helmet_fill="white", shield_fill=HS.SHIELD_GREY, legs=True, draw=True, thigh_r=None) -> dict:
    """Driver seated with the hip joint at `hip`; angles in degrees, `back` and `neck` back from the vertical, `thigh` and `foot` above and `shin` below the horizontal, `head` negative lifts the chin; returns the joints and `inside(p)`."""
    d = unit(90 - back)                                   # up the torso
    n = unit(180 - back)                                  # forward, normal to the torso
    shoulder = add(add(hip, d, TORSO), n, -lean)
    chest = shoulder
    nd = unit(90 - neck)
    headc = add(shoulder, nd, HEAD)
    knee = add(hip, (-math.cos(math.radians(thigh)), math.sin(math.radians(thigh))), THIGH)
    ankle = add(knee, (-math.cos(math.radians(shin)), -math.sin(math.radians(shin))), SHIN)
    toe = add(ankle, (-math.cos(math.radians(foot)), math.sin(math.radians(foot))), FOOT)
    caps = [(hip, R_HIP, chest, R_CHEST), (add(shoulder, nd, 60), R_NECK, add(headc, nd, -95), R_NECK)]
    if legs:
        ra, rb = thigh_r or R_THIGH                       # thigh radii at the hip and at the knee
        caps.append((hip, ra, knee, rb))
    if legs is True:                                      # legs="thigh" stops at the knee
        caps += [(knee, R_SHIN[0], ankle, R_SHIN[1]), (ankle, R_FOOT[0], toe, R_FOOT[1])]
    arm = []
    joint = add(add(shoulder, d, -45), n, 15)             # shoulder joint of the near arm
    if hands is not None:
        elbow = _elbow(joint, hands)
        arm = [(joint, R_UPPER[0], elbow, R_UPPER[1]), (elbow, R_FORE[0], hands, R_FORE[1])]
    if draw:
        _union(f, [tapered(*c) for c in caps], stroke, width, fill)
        HS.draw(f, headc, rot=head, stroke=helmet_stroke or stroke, width=helmet_width or width,
                fill=helmet_fill, shield_fill=shield_fill)
        if arm:
            _union(f, [tapered(*c) for c in arm] + [tapered(hands, R_HAND, add(hands, (0, 1), 1), R_HAND)],
                   stroke, width, fill)

    def inside(p: Point) -> bool:
        for a, ra, b, rb in caps:
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
            if math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy) <= ra + (rb - ra) * t:
                return True
        return False

    return dict(hip=hip, chest=chest, shoulder=shoulder, head=headc, knee=knee, ankle=ankle, toe=toe,
                up=d, forward=n, inside=inside)
