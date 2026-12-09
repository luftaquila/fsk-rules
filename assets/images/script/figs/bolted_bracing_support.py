import math

from kit import (Fig, GREY, NG, REQ, ZONE, pill)

ID = "bolted-bracing-support"
CAPTION = "볼트 체결식 롤 후프 지지대 지지부"
CLAUSE = "T 3.16.4"

BOLT, GRADE = "M10", "8.8"   # one bolt is enough when it is on the tube centre line (T 3.16.4)
BOLT_D = 10                  # M10 shank
TUBE_OD = 25                 # roll hoop bracing 25 mm x 1.6 mm (최소 재료 요구사항 표)
# Illustrative geometry (mm); y = 0 is the joint face between fitting and panel
ANGLE = 40                   # tube to the panel
FIT_W, FIT_H = 22, 37        # half width and height of the end fitting
PANEL_T, SKIN = 20, 1.6      # sandwich panel
PANEL_X = (-64, 46)
HEAD_W, HEAD_H = 16, 6.5     # hex head, side view
NUT_W, NUT_H = 16, 8
WASH_W, WASH_T = 20, 2
TUBE_LEN = 74                # drawn tube length from the joint face along the axis
OFFSET = 13                  # the contrast: bolt beside the centre line's point on the joint face

R = TUBE_OD / 2
U = (-math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE)))   # along the tube, away from the joint
N = (U[1], -U[0])                                                     # across the tube, upwards


def on_axis(s, w=0.0):
    return (U[0] * s + N[0] * w, U[1] * s + N[1] * w)


def wall_at_face(w):
    """Point where the tube wall line at offset w meets the fitting's left face."""
    s = (-FIT_W - N[0] * w) / U[0]
    return on_axis(s, w)


CONTEXT_FILL = ZONE


def joint(f: Fig, bolt_x: float, axis_color: str, axis_w: float) -> None:
    """Panel, fitting, tube and one bolt at bolt_x; the tube centre line meets the joint face at x = 0."""
    x0, x1 = PANEL_X
    f.rect(x0, -PANEL_T, x1, 0, stroke=GREY, width=1.4, fill=CONTEXT_FILL)
    fit = [(-FIT_W, 0), (FIT_W, 0), (FIT_W, FIT_H), (-FIT_W, FIT_H)]
    f.poly(fit, stroke=GREY, width=1.4, fill=CONTEXT_FILL)
    # tube: outer walls from the fitting face, cut square at the far end
    lo, hi = wall_at_face(-R), wall_at_face(R)
    far_lo, far_hi = on_axis(TUBE_LEN, -R), on_axis(TUBE_LEN, R)
    f.poly([lo, far_lo, far_hi, hi], stroke=GREY, width=1.4, fill=CONTEXT_FILL)
    # bolt: washer, head, shank through fitting and panel, washer and nut
    bx = bolt_x
    o = dict(stroke=GREY, width=1.4)
    shank_bot = -PANEL_T - WASH_T - NUT_H - 3
    f.rect(bx - BOLT_D / 2, shank_bot, bx + BOLT_D / 2, FIT_H, fill="white", **o)
    f.rect(bx - WASH_W / 2, FIT_H, bx + WASH_W / 2, FIT_H + WASH_T, fill="white", **o)
    f.rect(bx - HEAD_W / 2, FIT_H + WASH_T, bx + HEAD_W / 2, FIT_H + WASH_T + HEAD_H, fill="white", **o)
    f.rect(bx - WASH_W / 2, -PANEL_T - WASH_T, bx + WASH_W / 2, -PANEL_T, fill="white", **o)
    f.rect(bx - NUT_W / 2, -PANEL_T - WASH_T - NUT_H, bx + NUT_W / 2, -PANEL_T - WASH_T, fill="white", **o)
    # bolt axis
    f.line((bx, FIT_H + WASH_T + HEAD_H + 7), (bx, shank_bot - 6), stroke=axis_color, width=axis_w,
           dash="14 4 3 4")


def centre_line(f: Fig, color: str, width=3.5) -> None:
    f.line(on_axis(TUBE_LEN + 14), (0, 0), stroke=color, width=width, dash="22 5 4 5")


def build() -> Fig:
    f = Fig(900, 440)
    top = 70                                   # canvas y of the verdict marks

    # main view: the bolt on the tube centre line
    x0, y0 = 240, 262
    f.scale(3.0, (x0, y0))
    joint(f, 0, REQ, 2.4)
    centre_line(f, REQ)
    f.circle((0, 0), f.mm(6.5), stroke=REQ, width=2.2, fill="white")
    f.circle((0, 0), f.mm(3), stroke="none", fill=REQ)
    pill(f, f.px(((PANEL_X[0] + PANEL_X[1]) / 2, 0))[0], top, kind="ok")

    # contrast: the bolt beside the centre line
    cx = 600
    f.scale(2.4, (cx, y0))
    joint(f, OFFSET, GREY, 1.1)
    centre_line(f, NG, 3.0)
    f.circle((0, 0), f.mm(3.5), stroke="none", fill=NG)
    pill(f, f.px(((PANEL_X[0] + PANEL_X[1]) / 2, 0))[0], top, kind="ng")
    return f
