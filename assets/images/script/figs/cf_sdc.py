import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kit import AREA, GREY, REQ  # noqa: E402
from _sdc import (COIL_L, COIL_W, CR, DARK, GAP, SDC_SYM, SDC_W, arrow_out, box, bracket, canvas, cell,  # noqa: E402
                  chain, coil, contact, dot, fuse, ground, link, port, rrect, wire)

ID = "cf-sdc"
CAPTION = "SDC의 예시 회로도"
CLAUSE = "CF 4.1.1, CF 4.1.2"

# SDC series elements in order (CF 4.1.2); "no" normally open, "nc" normally closed
SERIES = [("LVMS", "no"), ("BSPD", "no"), ("운전석", "nc"), ("왼쪽", "nc"), ("오른쪽", "nc"), ("BOTS", "nc")]
BUTTONS = "보조 비상 정지 스위치"     # CF 4.1.2: three of them
# CF 4.1.1: one relay for the fuel pump and at least one for injection and ignition; CF 4.1.2: the BSPD only with ETC
LOADS = [["연료 펌프"], ["연료 인젝터", "점화장치"]]
SUPPLY = "LVS 전원"

# Layout in print px, y up: element pitch at least 80 px, labels at least 16 px from their neighbours.
W, H = 1000, 420
YC = 220                    # the SDC chain
XL = 36                     # LV battery branch below the start of the chain
YF, YBAT = YC - 72, YC - 128
X0 = 200
X = [X0, X0 + 80, X0 + 164, X0 + 244, X0 + 324, X0 + 408]   # series elements
XJ = X[-1] + 56             # fork to the relay coils
XK = XJ + 70                # relay coils and their contacts
XP = XK - 56                # LVS supply terminals of the load lines
XG = XK + 60                # coil ground
XS = XK + 44                # split to the second load
XBOX, BOX_W = XK + 72, 137  # loads
DY_COIL, DY_K = 58, 120     # coil and contact offsets from the chain
DY_LOAD = 52                # second load under the first


def build():
    f = canvas(W, H)
    # SDC extent as a pale band, not a line that could be read as a wire; drawn before the wires so that it covers none
    rrect(f, X[0] - 34, YC - 27, X[-1] + 34, YC + 27, r=12, color=AREA, width=1.0, fill=AREA)

    # LV battery and its overcurrent protection, grey context
    u1, u2 = fuse(f, (XL, YF), "d", color=GREY)
    c_n, c_p = cell(f, (XL, YBAT), "u", color=GREY)
    wire(f, [(X[0] - GAP - CR, YC), (XL, YC), u1], color=GREY)
    wire(f, [u2, c_p], color=GREY)
    wire(f, [c_n, (XL, YBAT - 22)], color=GREY)
    ground(f, (XL, YBAT - 22))
    f.text((XL + 24, YF), "과전류 보호장치", anchor="start", color=DARK)
    f.text((XL + 28, YBAT), "LV 배터리", anchor="start", color=DARK)

    # the SDC: one series chain, then the fork to both relay coils
    chain(f, YC, X[0] - GAP - CR, XJ, [(x, k) for x, (_, k) in zip(X, SERIES)])
    for x, (name, _) in zip(X, SERIES):
        f.text((x, YC + 42), name)
    bracket(f, X[2] - 40, X[4] + 40, YC + 70, BUTTONS)
    f.line((XJ, YC - DY_COIL), (XJ, YC + DY_COIL), stroke=REQ, width=SDC_W)
    dot(f, (XJ, YC), color=REQ)
    f.text(((X[0] + X[-1]) / 2, YC - 46), "SDC", weight="bold")

    for i, sgn in enumerate((1, -1)):
        yc, yk = YC + sgn * DY_COIL, YC + sgn * DY_K
        # coil on the SDC
        f.line((XJ, yc), (XK - COIL_L / 2, yc), stroke=REQ, width=SDC_W)
        coil(f, (XK, yc), "r", color=REQ, width=SDC_SYM)
        wire(f, [(XK + COIL_L / 2, yc), (XG, yc)], color=GREY)
        ground(f, (XG, yc))
        # its contact on the load line
        port(f, (XP, yk))
        f.text((XP - 21, yk), SUPPLY, anchor="end", color=DARK)
        wire(f, [(XP + 5, yk), (XK - GAP - CR, yk)])
        blade = contact(f, (XK, yk), "no", "r", side=sgn)
        link(f, (XK, yc + sgn * COIL_W / 2), blade)
        rrect(f, XK - 32, min(yc, yk) - 30, XK + 32, max(yc, yk) + 30, r=8, color=GREY, dash="5 4")
        xs = XK + GAP + CR
        for j, s in enumerate(LOADS[i]):
            y = yk - j * DY_LOAD
            if j:
                wire(f, [(XS, yk), (XS, y), (XBOX - 10, y)])
                dot(f, (XS, yk))
                arrow_out(f, (XBOX - 10, y), (XBOX, y))
            else:
                arrow_out(f, (xs, y), (XBOX, y))
            box(f, XBOX, y, BOX_W, s)

    return f
