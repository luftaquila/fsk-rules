import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig, GREY, INK, REQ, SMALL, TEXT, THIN, label_svg, polar  # noqa: E402
import _driver as D  # noqa: E402

ID = "belt-mounting"
CAPTION = "허리벨트 및 어깨벨트 장착"
CLAUSE = "T 5.1.3, T 5.1.4, T 5.4.4~T 5.4.6, T 5.5.5"

UPRIGHT_MAX = 30           # T 5.1.3/T 5.1.4: upright = seat back at most 30° from the vertical, reclined = more
LAP_UPRIGHT = (45, 65)     # 허리벨트 장착: upright, lap belt to the horizontal
LAP_RECLINED = (60, 80)    # 허리벨트 장착: reclined, lap belt to the horizontal
LAP_FORWARD = (0, 76)      # 허리벨트 장착: upright, recommended lap belt centre line ahead of the junction
SHOULDER_UP = 10           # 어깨벨트: at most 10° above the horizontal behind the shoulders
SHOULDER_DOWN = 20         # 어깨벨트: 20° below the horizontal

# Illustrative pose of each panel, inside the ranges above; the seat bottom rises more in the reclined position.
POSES = {
    "upright": dict(title="직립 운전 자세", back=20, seat=7, neck=4, head=2, lap=55, lap_x=40, shoulder=-5),
    "reclined": dict(title="리클라인 운전 자세", back=52, seat=25, neck=6, head=4, lap=70, lap_x=30, shoulder=-5),
}
SEAT_W = 3.0               # seat back and bottom (grey structure)
SEAT_BOTTOM_L = 430
SEAT_BACK_L = 590
SEAT_GAP = 9               # body clear of the seat's drawn stroke, mm
BELT_W = 3.5               # belts (blue)
RAY_W = 1.2                # limit rays (blue, thin)
KNEE_CLEAR = 45            # the inner lap belt arc passes this far beyond the knee, mm
ARC_STEP = 120             # the outer arc is this much larger, mm: room for the inner arc's value
RAY_OVER = 45              # rays and the horizontal run this far beyond the outer arc, mm
LABEL_AT = 0.62            # each value sits at this fraction of its angle, outside its arc
SHOULDER_RAY = 340
SHOULDER_ARC = 305
BAR_AT = 200               # shoulder belt bar behind the shoulders
CHEST_RUN = 150            # the shoulder belt is drawn this far down the chest, mm
BACK_Q = 0.5               # seat back angle measured at this fraction of the seat back
BACK_ARC = 175
GAP = 8                    # canvas px between a value and the ray or arc it names
S = 0.275                  # px per mm, both panels


def end_label(f: Fig, c, r_end, a, s) -> None:
    """A label just past the end of a ray, GAP px away."""
    f.text(polar(c, r_end, a), s, size=SMALL, color=REQ, anchor="start", dx=GAP, halo=True)


def panel(f: Fig, pose: dict, lap_range, upright: bool) -> float:
    J = (0.0, 0.0)                                   # seat back meets seat bottom
    d = D.unit(90 - pose["back"])                    # up the seat back (towards the rear)
    b = D.unit(180 - pose["seat"])                   # forward along the seat bottom

    # the driver, resting in the corner of the seat
    rest = D.R_HIP + SEAT_GAP
    half = (180 - pose["seat"] - (90 - pose["back"])) / 2
    hip = polar(J, rest / math.sin(math.radians(half)), 90 - pose["back"] + half)
    lean = -(D.R_CHEST - D.R_HIP)                    # shoulders resting on the seat back too
    # the thigh lies on the seat bottom: its underside, not its axis, runs along the seat
    thigh_r = (D.R_HIP, D.R_THIGH[1])
    taper = math.degrees(math.asin((thigh_r[0] - thigh_r[1]) / D.THIGH))
    body = D.seated(f, hip, pose["back"], pose["seat"] - taper, 0, neck=pose["neck"], head=pose["head"], lean=lean,
                    legs="thigh", thigh_r=thigh_r)
    inside, Sc = body["inside"], body["shoulder"]

    # seat
    f.path([D.add(J, b, SEAT_BOTTOM_L), J, D.add(J, d, SEAT_BACK_L)], stroke=GREY, width=SEAT_W)
    at = D.add(J, d, SEAT_BACK_L * 0.8)
    f.leader(at, "시트 등받이", (at[0] + 120, at[1] - 50), anchor="start", size=SMALL)

    # seat back angle, behind the seat back against a vertical
    Q = D.add(J, d, SEAT_BACK_L * BACK_Q)
    f.line(Q, (Q[0], Q[1] - BACK_ARC - 60), stroke=INK, width=THIN, dash="7 4")
    f.angle(Q, BACK_ARC, 270 - pose["back"], 270, "", color=INK)
    lab = f"{UPRIGHT_MAX}° max." if upright else f"> {UPRIGHT_MAX}°"
    f.text((Q[0], Q[1] - BACK_ARC), lab, size=SMALL, color=INK, anchor="start", dx=GAP + 4, halo=True)

    # lap belt: from the seat bottom up over the pelvis
    P = D.add(J, b, pose["lap_x"])                   # belt centre line at the seat bottom
    u = D.unit(180 - pose["lap"])                    # up and forward along the belt
    t = 0.0
    while not inside(D.add(P, u, t)):                # into the body ...
        t += 2
    while inside(D.add(P, u, t)):                    # ... and out over the pelvis
        t += 2
    # lap belt angle: two limit rays with an arc to each from the horizontal, beyond the knee
    knee = body["knee"]
    r1 = math.hypot(knee[0] - P[0], knee[1] - P[1]) + D.R_THIGH[1] + KNEE_CLEAR
    r2 = r1 + ARC_STEP
    reach = r2 + RAY_OVER
    f.line(P, D.add(P, (-1, 0), reach), stroke=INK, width=THIN, dash="7 4")
    for a in lap_range:
        f.line(P, polar(P, reach, 180 - a), stroke=REQ, width=RAY_W)
    for r, a, word in ((r1, lap_range[0], "min."), (r2, lap_range[1], "max.")):
        f.angle(P, r, 180 - a, 180, "", color=REQ)
        at = 180 - a * LABEL_AT
        f.text(polar(P, r + f.mm(SMALL * 0.75), at), f"{a}° {word}", size=SMALL, color=REQ, rotate=at - 90, halo=True)
    f.line(P, D.add(P, u, t), stroke=REQ, width=BELT_W, cap="butt")
    if upright:                                      # recommended belt position, under the seat bottom
        f.dim(D.add(J, b, LAP_FORWARD[1]), J, f"{LAP_FORWARD[0]}~{LAP_FORWARD[1]} mm", offset=-30, color=REQ,
              size=SMALL, outside=True, along=2.9)
    extent = reach + pose["lap_x"] + f.mm(8)         # how far the panel reaches ahead of the seat junction

    # shoulder belt: over the shoulder to the bar behind
    s = pose["shoulder"]
    n = (-math.sin(math.radians(s)), math.cos(math.radians(s)))
    V = D.add(Sc, n, D.R_CHEST)                      # where the belt leaves the shoulder, rearwards
    a0 = math.degrees(math.atan2(n[1], n[0]))
    # the belt lies on the body's surface: round the shoulder, then straight down the chest
    hipc = body["hip"]
    axis = math.atan2(Sc[1] - hipc[1], Sc[0] - hipc[0])
    taper = math.asin((D.R_CHEST - D.R_HIP) / math.hypot(Sc[0] - hipc[0], Sc[1] - hipc[1]))
    front = math.degrees(axis + taper) + 90          # where the shoulder's round meets the chest surface
    f.arc(Sc, D.R_CHEST, a0, front, stroke=REQ, width=BELT_W)
    on_chest = polar(Sc, D.R_CHEST, front)
    f.line(on_chest, polar(on_chest, CHEST_RUN, front + 90), stroke=REQ, width=BELT_W, cap="butt")
    bar = D.add(V, D.unit(s), BAR_AT)
    f.line(V, bar, stroke=REQ, width=BELT_W, cap="butt")
    f.circle(bar, 14, stroke=GREY, width=1.4, fill="white")
    f.line(V, D.add(V, (1, 0), SHOULDER_RAY), stroke=INK, width=THIN, dash="7 4")
    for a in (SHOULDER_UP, -SHOULDER_DOWN):
        f.line(V, polar(V, SHOULDER_RAY, a), stroke=REQ, width=RAY_W)
    f.angle(V, SHOULDER_ARC, 0, SHOULDER_UP, "", color=REQ)
    f.angle(V, SHOULDER_ARC, -SHOULDER_DOWN, 0, "", color=REQ)
    end_label(f, V, SHOULDER_RAY, SHOULDER_UP, f"{SHOULDER_UP}° max.")
    end_label(f, V, SHOULDER_RAY, -SHOULDER_DOWN, f"{SHOULDER_DOWN}° max.")
    return extent


# how far each panel reaches behind its seat junction (mm), labels included, and the common top
BEHIND = {"upright": 690, "reclined": 1010}
TOP = 1010
TITLE_PX = 26              # panel titles above the drawings


def build() -> Fig:
    """Both panels at the same scale, tops aligned; each is drawn once to measure its extent, then placed."""
    f = Fig(1000, 500)
    x = 6
    for key, rng, up in (("upright", LAP_UPRIGHT, True), ("reclined", LAP_RECLINED, False)):
        probe = Fig(10, 10)
        probe.scale(S, (0, 0))
        ahead = panel(probe, POSES[key], rng, up)
        f.scale(S, (x, 10 + TITLE_PX), (-ahead, TOP))
        panel(f, POSES[key], rng, up)
        f.items.append(label_svg(x + 4, 10 + TITLE_PX / 2, POSES[key]["title"], TEXT, "start", "middle", INK))
        x += (ahead + BEHIND[key]) * S + 16
    return f
