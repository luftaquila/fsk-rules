import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kit import AREA, GREY, INK, REQ, SMALL  # noqa: E402
from _sdc import (COIL_L, COIL_W, CR, DARK, GAP, SDC_SYM, SDC_W, SYM, TS_W, WIRE, bracket, canvas, cell,  # noqa: E402
                  chain, coil, contact, dot, fuse, ground, jack, link, resistor, rrect, wire)

ID = "ef-sdc"
CAPTION = "SDC의 예시 회로도"
CLAUSE = "EF 6.1.1, EF 6.1.2"

# SDC series elements in order (EF 6.1.2 to EF 6.1.4): TSMS last before the AIR, then the interlocks; "plug" = interlock
SERIES = [("LVMS", "no"), ("BSPD", "no"), ("IMD", "no"), ("BMS", "no"),
          ("운전석", "nc"), ("왼쪽", "nc"), ("오른쪽", "nc"), ("BOTS", "nc"),
          ("TSMS", "no"), ("HVD", "plug"), ("TS 커넥터", "plug")]
BUTTONS = "보조 비상 정지 스위치"

# Layout in print px, y up: element pitch at least 80 px, labels at least 16 px from their neighbours.
W, H = 1000, 800
YN = 80                      # TS rail HV-
YA2 = YN + 72                # AIR coil on HV-, fed straight from the drop
YA1 = YA2 + 58               # AIR coil on HV+, its feed passes over the other coil
YP = YA1 + 72                # TS rail HV+
YBY = YP + 72                # 초기 충전 회로 path
YPC = YBY + 60               # its relay coil
YR = YPC + 54                # SDC rail inside the TSAC
TSAC = (446, YN - 58, 986, YR + 34)   # x0, y0, x1, y1
YB = TSAC[3] + 36            # SDC bracket under the chain, its label clear of the TSAC
YC = YB + 42                 # the SDC chain
X0 = 92
PITCHES = [82] * 9 + [88]    # HVD to TS 커넥터 wider for the longer label
XL = 36                      # LV battery branch below the start of the row
YF, YBAT = YC - 92, YC - 160
XD = 962                     # drop into the TSAC
XB = 951                     # TS 축전지
XF = 846                     # 메인 퓨즈
XH = 914                     # SDC drop into the TS loop (hops over HV+)
XP_, XQ = 765, 625           # 초기 충전 회로 joins HV+
XAP = 695                    # AIR on HV+
XPR, XPK = 725, 660          # 초기 충전 회로 resistor and relay
XAN = 811                    # AIR on HV-
XTN, XTP = 262, 372          # TSMP jacks on HV- and HV+, on one line
YT = (YP + YN) / 2
INV = (96, YN - 22, 186, YP + 22)    # inverter box beside the LV branch


def build():
    f = canvas(W, H)
    X = [X0]
    for d in PITCHES:
        X.append(X[-1] + d)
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

    # the SDC: one series row, then one drop into the TSAC
    chain(f, YC, X[0] - GAP - CR, XD, [(x, k) for x, (_, k) in zip(X, SERIES)])
    for x, (name, _) in zip(X, SERIES):
        f.text((x, YC + 42), name)
    bracket(f, X[4] - 40, X[6] + 40, YC + 70, BUTTONS)
    # the SDC bracket under the row, its label centred in the line
    f.text(((X[0] + X[-1]) / 2, YB), "SDC", weight="bold")
    wire(f, [(XD, YC), (XD, YR), (XPK - 46, YR), (XPK - 46, YPC), (XPK - COIL_L / 2, YPC)], color=REQ,
         width=SDC_W)

    # TSAC
    rrect(f, *TSAC, r=12, color=GREY, dash="9 6", width=1.4)
    f.text((TSAC[0] + 14, YN - 32), "TSAC", anchor="start", color=DARK)

    # TS loop: TS 축전지, 메인 퓨즈, AIR on both rails, inverter
    cn1, cp1 = cell(f, (XB, YN + 38), "u", color=INK)
    cn2, cp2 = cell(f, (XB, YP - 38), "u", color=INK)
    f.line(cp1, cn2, stroke=INK, width=SYM, dash="2 5", cap="butt")
    f.text((XB - 26, YN - 32), "TS 축전지")
    wire(f, [cp2, (XB, YP), (XF + 17, YP)], width=TS_W, hops=((XH, YP),))
    fuse(f, (XF, YP), "r")
    f.text((XF, YP + 26), "메인 퓨즈")
    wire(f, [(XF - 17, YP), (XAP + GAP + CR, YP)], width=TS_W)
    blade_p = contact(f, (XAP, YP), "no", "l", side=1)
    wire(f, [(XAP - GAP - CR, YP), (INV[2], YP)], width=TS_W)
    f.text((XAP + 46, YA1 + 34), "AIR", anchor="start")
    wire(f, [cn1, (XB, YN), (XAN + GAP + CR, YN)], width=TS_W)
    blade_n = contact(f, (XAN, YN), "no", "l", side=-1)
    wire(f, [(XAN - GAP - CR, YN), (INV[2], YN)], width=TS_W)
    f.text((XAN, YN - 38), "AIR")
    for p in ((XP_, YP), (XQ, YP)):
        dot(f, p)

    # 초기 충전 회로: resistor and relay in parallel with the AIR on HV+
    wire(f, [(XP_, YP), (XP_, YBY), (XPR + 20, YBY)], width=TS_W)
    resistor(f, (XPR, YBY), "l")
    wire(f, [(XPR - 20, YBY), (XPK + GAP + CR, YBY)], width=TS_W)
    blade_k = contact(f, (XPK, YBY), "no", "l", side=-1)
    wire(f, [(XPK - GAP - CR, YBY), (XQ, YBY), (XQ, YP)], width=TS_W)
    coil(f, (XPK, YPC), "r", color=REQ, width=SDC_SYM)
    link(f, (XPK, YPC - COIL_W / 2), blade_k)
    wire(f, [(XPK + COIL_L / 2, YPC), (XPK + 44, YPC)], color=GREY)
    ground(f, (XPK + 44, YPC))
    rrect(f, XQ - 24, YBY - 12, XP_ + 18, YPC + 25, r=8, color=GREY, dash="5 4")
    f.text((XQ - 40, (YBY + YPC) / 2), "초기 충전\n회로", anchor="end")

    # SDC into the TS loop: the AIR coils
    wire(f, [(XH, YR), (XH, YA2), (XAN + COIL_L / 2, YA2)], color=REQ, width=SDC_W)
    dot(f, (XH, YR), color=REQ)
    wire(f, [(XH, YA1), (XAP + COIL_L / 2, YA1)], color=REQ, width=SDC_W)
    dot(f, (XH, YA1), color=REQ)
    coil(f, (XAP, YA1), "r", color=REQ, width=SDC_SYM)
    link(f, (XAP, YA1 + COIL_W / 2), blade_p)
    coil(f, (XAN, YA2), "r", color=REQ, width=SDC_SYM)
    link(f, (XAN, YA2 - COIL_W / 2), blade_n)
    wire(f, [(XAN - COIL_L / 2, YA2), (XAN - 60, YA2)], color=GREY)
    ground(f, (XAN - 60, YA2))
    wire(f, [(XAP - COIL_L / 2, YA1), (XAP - 60, YA1)], color=GREY)
    ground(f, (XAP - 60, YA1))
    # each AIR (coil and contact) in a dashed frame, like the pre-charge circuit
    rrect(f, XAP - 36, YA1 - COIL_W / 2 - 10, XAP + 36, YP + 22, r=8, color=GREY, dash="5 4")
    rrect(f, XAN - 36, YN - 20, XAN + 36, YA2 + COIL_W / 2 + 10, r=8, color=GREY, dash="5 4")

    # inverter and TSMP: both jacks on one line inside the loop
    rrect(f, *INV, r=8, color=INK, width=WIRE)
    f.text(((INV[0] + INV[2]) / 2, (INV[1] + INV[3]) / 2), "인버터")
    for x, y, sgn in ((XTP, YP, -1), (XTN, YN, 1)):
        dot(f, (x, y))
        ym = (y + YT) / 2                    # the resistor half way between the rail and its measuring point
        wire(f, [(x, y), (x, ym - sgn * 16)])
        resistor(f, (x, ym), "u" if sgn > 0 else "d", length=32)
        wire(f, [(x, ym + sgn * 16), (x, YT - sgn * 7.5)])
        jack(f, (x, YT))
    f.text((XTN - 24, YT), "HV-", size=SMALL, anchor="end")
    f.text((XTP + 24, YT), "HV+", size=SMALL, anchor="start")
    f.text(((XTN + XTP) / 2, YT), "TSMP")

    return f
