import math

from kit import (Fig, GREY, INK, NG, REQ, ZONE, pill, polar)

ID = "bolted-bracing-support"
CAPTION = "볼트 체결식 롤 후프 지지대 지지부"
CLAUSE = "T 3.16.4"

BOLT, GRADE = "M10", "8.8"   # one bolt is enough when it is on the tube centre line (T 3.16.4)
BOLT_D = 10                  # M10 shank
TUBE_OD = 25                 # roll hoop bracing 25 mm x 1.6 mm (최소 재료 요구사항 표)
# Illustrative geometry (mm): x along the panel, y out of the panel from the joint face between fitting and panel,
# z across the tube. The side view looks along z, the top view along the bolt from its head
ANGLE = 40                   # tube to the panel
FIT_R, FIT_H = 28, 43        # radius and height of the round end fitting, which the bolt passes through
PANEL_T, SKIN = 20, 1.6      # sandwich panel
PANEL_X = (-46, 76)
HEAD_W, HEAD_H = 16, 6.5     # hex head across its flats, and its height
NUT_W, NUT_H = 16, 8
WASH_W, WASH_T = 20, 2
TUBE_LEN = 74                # drawn tube length from the joint face along the axis, up to the break line
OFFSET = 15                  # the contrast: the tube centre line beside the bolt in the top view

R = TUBE_OD / 2
U = (math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE)))    # along the tube, away from the joint
N = (-U[1], U[0])                                                     # across the tube, upwards
SHANK_BOT = -PANEL_T - WASH_T - NUT_H - 3                             # thread end below the nut
S = 2.5                      # canvas px per mm
VIEW_GAP = 46                # canvas px between the top view and the side view


def on_axis(s, w=0.0):
    return (U[0] * s + N[0] * w, U[1] * s + N[1] * w)


def wall_at_face(w):
    """Point where the tube wall line at offset w meets the fitting's right face."""
    s = (FIT_R - N[0] * w) / U[0]
    return on_axis(s, w)


FAR = on_axis(TUBE_LEN + 14)       # where the drawn tube centre line starts, beyond the break line
CONTEXT_FILL = ZONE
EDGE = dict(stroke=GREY, width=1.4)
CENTRE = dict(width=1.6, dash="18 6 4 6", cap="butt")       # the tube centre line and the bolt axis on it
MARK = dict(stroke=INK, width=1.0, dash="16 5 3 5", cap="butt")   # a centre line that is not the subject


def broken(o, u, n, s):
    """The tube's break line: points from wall to wall, across the tube from `o` along `u`, `s` away."""
    k = 16
    return [(o[0] + u[0] * d + n[0] * w, o[1] + u[1] * d + n[1] * w)
            for d, w in ((s + 2 * math.sin(2 * math.pi * i / k), -R + 2 * R * i / k) for i in range(k + 1))]


def side(f: Fig) -> None:
    """Panel, fitting, tube and the bolt; the tube centre line meets the bolt axis on the joint face at x = 0."""
    x0, x1 = PANEL_X
    f.rect(x0, -PANEL_T, x1, 0, fill=CONTEXT_FILL, **EDGE)
    f.rect(-FIT_R, 0, FIT_R, FIT_H, fill=CONTEXT_FILL, **EDGE)
    f.poly([wall_at_face(-R)] + broken((0, 0), U, N, TUBE_LEN) + [wall_at_face(R)], fill=CONTEXT_FILL, **EDGE)
    # bolt: washer, head, shank through fitting and panel, washer and nut
    f.rect(-BOLT_D / 2, SHANK_BOT, BOLT_D / 2, FIT_H, fill="white", **EDGE)
    f.rect(-WASH_W / 2, FIT_H, WASH_W / 2, FIT_H + WASH_T, fill="white", **EDGE)
    f.rect(-HEAD_W / 2, FIT_H + WASH_T, HEAD_W / 2, FIT_H + WASH_T + HEAD_H, fill="white", **EDGE)
    f.rect(-WASH_W / 2, -PANEL_T - WASH_T, WASH_W / 2, -PANEL_T, fill="white", **EDGE)
    f.rect(-NUT_W / 2, -PANEL_T - WASH_T - NUT_H, NUT_W / 2, -PANEL_T - WASH_T, fill="white", **EDGE)


def top(f: Fig, tube_z: float) -> None:
    """Fitting, tube and bolt head seen along the bolt (drawing y is z); the bolt is at the origin, in the middle of the fitting, and the tube centre line is z = tube_z."""
    f.poly([(0, tube_z - R)] + broken((0, tube_z), (1, 0), (0, 1), FAR[0] - 14 * U[0]) + [(0, tube_z + R)],
           fill=CONTEXT_FILL, **EDGE)
    f.circle((0, 0), FIT_R, fill=CONTEXT_FILL, **EDGE)
    # bolt: washer and hex head
    f.circle((0, 0), WASH_W / 2, fill="white", **EDGE)
    f.poly([polar((0, 0), HEAD_W / math.sqrt(3), 90 + 60 * i) for i in range(6)], fill="white", **EDGE)


def on_line(f: Fig) -> None:
    """The bolt axis on the tube centre line."""
    f.circle((0, 0), f.mm(5.5), stroke=REQ, width=1.6, fill="white")
    f.circle((0, 0), f.mm(2.6), stroke="none", fill=REQ)


def build() -> Fig:
    f = Fig(720, 520)
    marks = 30                                       # canvas y of the verdict marks
    top_y = 132                                      # canvas y of the bolt in the top views
    side_y = top_y + FIT_R * S + VIEW_GAP + max(FAR[1], FIT_H + WASH_T + HEAD_H) * S   # canvas y of the joint face
    ok_x = 150                                       # canvas x of the bolt in the correct joint
    ng_x = ok_x + 350
    mid = (PANEL_X[0] + PANEL_X[1]) / 2

    # the bolt on the tube centre line: top view over the side view, the bolt axis through both
    f.scale(S, (ok_x, top_y))
    top(f, 0)
    pill(f, f.px((mid, 0))[0], marks, kind="ok")
    axis = f.px((0, WASH_W / 2 + 6))
    f.scale(S, (ok_x, side_y))
    side(f)
    f.line(f.unpx(axis), (0, SHANK_BOT - 6), stroke=REQ, **CENTRE)
    f.line(FAR, (0, 0), stroke=REQ, **CENTRE)
    on_line(f)
    f.scale(S, (ok_x, top_y))
    f.line((FAR[0], 0), (0, 0), stroke=REQ, **CENTRE)
    on_line(f)
    f.leader(polar((0, 0), HEAD_W / 2 - 1, 135), "볼트", (-30, 27), anchor="end", arrow=True)
    f.leader((46, 0), "튜브 중심선", (38, 27), arrow=True)

    # contrast: the tube centre line beside the bolt, by the distance between the arrows
    f.scale(S, (ng_x, top_y))
    top(f, -OFFSET)
    pill(f, f.px((mid, 0))[0], marks, kind="ng")
    arm = WASH_W / 2 + 2.5                           # centre mark of the bolt
    left = -(FIT_R + 12)
    f.line((left, 0), (arm, 0), **MARK)
    f.line((0, -arm), (0, arm), **MARK)
    f.line((FAR[0], -OFFSET), (left, -OFFSET), stroke=NG, **CENTRE)
    f.arrow((left + 5, 0), (left + 5, -OFFSET), color=NG, both=True)
    return f
