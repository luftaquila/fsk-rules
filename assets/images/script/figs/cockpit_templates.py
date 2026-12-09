import math

from kit import (AREA, Fig, GREY, INK, REQ, REQ_FILL2, SMALL, TEXT, THIN)

ID = "cockpit-templates"
CAPTION = "운전석 개구부 측정도구와 운전석 내부 단면 측정도구"
CLAUSE = "T 4.1.1, T 4.2.1"

# Cockpit opening template, plan view, front to the left
OPEN_LENGTH = 600        # overall length
OPEN_FRONT = 400         # front edge
OPEN_FRONT_STEP = 75     # front edge inset from the widest point, each side
OPEN_REAR = 350          # straight part of the rear edge
OPEN_CHAMFER = 100       # rear corner chamfers, 100 x 100
STEER_LEN, STEER_W = 100, 50   # area steering parts may pass, front edge, on the centre line

# Cockpit internal cross section template, seen along the car
SEC = 350                # width and height
SEC_CHAMFER = 50         # corner chamfers, 50 x 50
NOTCH_R = 50             # semicircular notch, top and bottom centre
BAND = 50                # width of the area steering parts may pass
THICKNESS = 7            # maximum template thickness

PLATE_W = 1.4            # template outline (REQ)
PLATE_FILL = AREA        # template area: light blue; the steering areas are cross hatched
PLATE_SCALE = 0.5        # px per mm, both plates


def hdim(f, x0, x1, y, label, y0=None, y1=None, color=INK, **kw):
    """Horizontal dimension at height y between x0 and x1, extension lines from heights y0 and y1."""
    for x, yy in ((x0, y0), (x1, y1)):
        if yy is not None:
            s = 1 if y > yy else -1
            f.line((x, yy + s * f.mm(5)), (x, y + s * f.mm(5)), stroke=color, width=THIN)
    f.dim((x0, y), (x1, y), label, offset=0, ext=False, color=color, **kw)


def vdim(f, y0, y1, x, label, x0=None, x1=None, color=INK, **kw):
    """Vertical dimension at x between y0 and y1, extension lines from x0 / x1."""
    for y, xx in ((y0, x0), (y1, x1)):
        if xx is not None:
            s = 1 if x > xx else -1
            f.line((xx + s * f.mm(5), y), (x + s * f.mm(5), y), stroke=color, width=THIN)
    f.dim((x, y0), (x, y1), label, offset=0, ext=False, color=color, **kw)


def steering_area(f, pts):
    f.poly(pts, stroke=REQ, width=1.2, fill=REQ_FILL2)


def opening_plate(f: Fig) -> None:
    H = OPEN_FRONT + 2 * OPEN_FRONT_STEP
    L = OPEN_LENGTH
    cy = H / 2
    f.poly([(0, OPEN_FRONT_STEP), (0, OPEN_FRONT_STEP + OPEN_FRONT), (L - OPEN_CHAMFER, H),
            (L, H - OPEN_CHAMFER), (L, OPEN_CHAMFER), (L - OPEN_CHAMFER, 0)],
           stroke=REQ, width=PLATE_W, fill=PLATE_FILL)
    steer = [(0, cy - STEER_W / 2), (STEER_LEN, cy - STEER_W / 2), (STEER_LEN, cy + STEER_W / 2), (0, cy + STEER_W / 2)]
    steering_area(f, steer)
    f.line((-20, cy), (L + 20, cy), stroke=INK, width=0.8, dash="16 5 3 5")
    # dimensions: overall length on top, chamfer and steps at the bottom
    hdim(f, 0, L, H + f.mm(28), f"{L} mm", y0=OPEN_FRONT_STEP + OPEN_FRONT, y1=H - OPEN_CHAMFER)
    hdim(f, L - OPEN_CHAMFER, L, -f.mm(28), f"{OPEN_CHAMFER} mm", y0=0, y1=OPEN_CHAMFER, text_side=-1)
    x = -f.mm(30)
    f.line((L - OPEN_CHAMFER - f.mm(5), 0), (x - f.mm(5), 0), stroke=INK, width=THIN)
    vdim(f, 0, OPEN_FRONT_STEP, x, f"{OPEN_FRONT_STEP} mm", x0=None, x1=0)
    vdim(f, OPEN_FRONT_STEP, OPEN_FRONT_STEP + OPEN_FRONT, x, f"{OPEN_FRONT} mm", x1=0)
    x = L + f.mm(30)
    vdim(f, 0, OPEN_CHAMFER, x, f"{OPEN_CHAMFER} mm", x0=L - OPEN_CHAMFER, x1=L, text_side=-1)
    vdim(f, OPEN_CHAMFER, OPEN_CHAMFER + OPEN_REAR, x, f"{OPEN_REAR} mm", x1=L, text_side=-1, along=0.62)
    hdim(f, 0, STEER_LEN, cy + STEER_W / 2 + f.mm(18), f"{STEER_LEN} mm", y0=cy + STEER_W / 2, y1=cy + STEER_W / 2)
    vdim(f, cy - STEER_W / 2, cy + STEER_W / 2, STEER_LEN + f.mm(18), f"{STEER_W} mm", x0=STEER_LEN, x1=STEER_LEN,
         outside=True, text_side=-1)
    f.leader((STEER_LEN * 0.5, cy - STEER_W / 2), "조향장치 영역", (150, 105), anchor="start", size=TEXT)
    # which way the template faces in the car
    f.arrow((330, cy + 105), (230, cy + 105), color=INK, width=1.4)
    f.text((330, cy + 105), "앞", size=TEXT, anchor="start", dx=8)


def section_plate(f: Fig) -> None:
    c, k, r = SEC / 2, SEC_CHAMFER, NOTCH_R
    pts = [(0, SEC - k), (k, SEC), (c - r, SEC)]
    pts += [(c + r * math.cos(math.radians(a)), SEC + r * math.sin(math.radians(a))) for a in range(180, 361, 6)]
    pts += [(SEC - k, SEC), (SEC, SEC - k), (SEC, k), (SEC - k, 0), (c + r, 0)]
    pts += [(c + r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(0, 181, 6)]
    pts += [(k, 0), (0, k)]
    f.poly(pts, stroke=REQ, width=PLATE_W, fill=PLATE_FILL)
    steering_area(f, [(c - BAND / 2, r), (c + BAND / 2, r), (c + BAND / 2, SEC - r), (c - BAND / 2, SEC - r)])
    f.line((-20, c), (SEC + 20, c), stroke=INK, width=0.8, dash="16 5 3 5")
    f.line((c, -20), (c, SEC + 20), stroke=INK, width=0.8, dash="16 5 3 5")
    hdim(f, 0, SEC, SEC + f.mm(64), f"{SEC} mm", y0=SEC - k, y1=SEC - k)
    vdim(f, 0, SEC, -f.mm(70), f"{SEC} mm", x0=k, x1=k)
    hdim(f, 0, k, SEC + f.mm(26), f"{k} mm", y0=SEC - k, y1=SEC, outside=True, along=-2.0)
    vdim(f, SEC - k, SEC, -f.mm(26), f"{k} mm", x0=0, x1=k, outside=True, along=-1.5)
    # which way is up in the car
    f.arrow((SEC - 60, 70), (SEC - 60, 150), color=INK, width=1.4)
    f.text((SEC - 60, 70), "위", size=TEXT, baseline="hanging", dy=6)
    f.leader((c + r * math.cos(math.radians(-25)), SEC + r * math.sin(math.radians(-25))), f"R{r}",
             (SEC + 18, SEC - 60), anchor="start", size=SMALL, arrow=True)
    f.dim((c - BAND / 2, 275), (c + BAND / 2, 275), f"{BAND} mm", offset=0, ext=False, outside=True,
          text_side=-1, along=-1.45)
    # labels below the plate: the leader runs down through the bottom notch
    ly = -f.mm(30)
    f.leader((c, r + 10), "조향장치 영역", (c, ly), anchor="middle", size=TEXT)
    f.text((c, ly), f"두께 {THICKNESS} mm max.", size=SMALL, color=INK, dy=30)


def build() -> Fig:
    """The two templates side by side, bottoms aligned to their centres."""
    f = Fig(1000, 440)
    H = OPEN_FRONT + 2 * OPEN_FRONT_STEP
    base = 330                                     # canvas y of the opening plate's bottom edge
    f.scale(PLATE_SCALE, (80, base))
    opening_plate(f)
    f.scale(PLATE_SCALE, (560, base - (H - SEC) * PLATE_SCALE / 2 + 5))
    section_plate(f)
    return f
