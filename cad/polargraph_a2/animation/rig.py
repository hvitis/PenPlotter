"""Shared description of the Polargraph A2 build film and the interactive 3D guide.

Pure Python (no Blender): positions, cable routes, build order, cameras and PL/EN captions.
scene.py renders it in Blender and exports the same data for the web viewer.

World frame, mm: X right, Y up, Z out of the board front. Origin = board centre, front face Z = 0.
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "firmware/polargraph_a2"))
from plot import CENTRE, DOCK, HOME_TAIL, NOMINAL, RADIUS  # noqa: E402

BOARD_W, BOARD_H, BOARD_T, LEAN = 1080.0, 890.0, 12.0, 8.0
BELT_Z, MOTOR_FACE = 21.5, 38.0       # heights above the board front (parts.py: belt_z, motor_face)
MOTOR_X, MOTOR_Y = 500.0, 400.0
LANE_X = MOTOR_X + RADIUS + 5.0
LOW_Z, UP_Z = 12.5, 30.5              # lower arm underside, upper arm top (the upper arm is turned over)
TRAY_X, TRAY_Y = 200.0, 380.0         # upper right; further right the right belt would sweep across the tray
GAP_TOP = 20.0                        # board back to wall at the top edge
LOOP_LEN = 1060.0                     # free servo lead between carriage post and mast tip
DUCT_Y, DUCT_L = -41.0, 800.0
# Two pens, tips on the pivot axis; one rocker (parts.py: pen_tilt, rocker_*, collar_low)
TILT = 18.0
# Decorative frame: looks only. Nothing in plot.py, parts.py or the BOM depends on it, and it touches no working part.
# Four 60 x 18 mm slats around the board with an open gap; back flush with the board back, slot in the top slat for USB and 12 V.
TRIM = dict(gap=6.0, w=60.0, t=18.0, slot=(23.0, 82.0), slot_d=12.0,
            plates=((-330, 1, 0), (330, 1, 0), (-330, -1, 0), (330, -1, 0), (-1, 250, 1), (-1, -250, 1), (1, 250, 1), (1, -250, 1)))
ROCKER = dict(y=-23.5, z=60.5, r=26.0, pin=2.5, collar=60.0, swing=24.3)


def board(bx, by, z=0.0):
    """Drawing datums (from the top-left board corner, Y down) -> world."""
    return (bx - BOARD_W / 2, BOARD_H / 2 - by, z)


def paper(x, y, z=0.0):
    return board(243.0 + x, 345.0 + y, z)


def tray(x, y, z=0.0):
    """Tray coordinates (tray centre, front of the board) -> world."""
    return (TRAY_X + x, TRAY_Y + y, z)


def shield(sx, sy, z):
    return (-72.0 + sx, -14.65 + sy, z)


def lifts(deg):
    """Lift of pen 1 (left) and pen 2 (right) along their axes; + turns the right end up."""
    a, tilt, out = math.radians(deg), math.radians(TILT), []
    for s in (-1, 1):
        x, z = ROCKER["r"] * math.cos(a), ROCKER["z"] + s * ROCKER["r"] * math.sin(a)
        out.append(max(0.0, x * math.sin(tilt) + z * math.cos(tilt) + ROCKER["pin"] - ROCKER["collar"]))
    return out


def rocker_deg(pen):
    return {0: 0.0, 1: ROCKER["swing"], 2: -ROCKER["swing"]}[pen]


# ---------------------------------------------------------------- kinematics
def arms(point):
    """Belt angles (left, right) above horizontal, in radians."""
    return NOMINAL.lengths(*NOMINAL.wall(point))[1]


def tails(point):
    """Distance from motor shaft down to each counterweight belt post."""
    now = NOMINAL.payout(point)
    ref = NOMINAL.payout(CENTRE)
    return tuple(HOME_TAIL - (n - r) for n, r in zip(now, ref))


def belt_path(side, point, n=14):
    """Belt centreline in the Z = BELT_Z plane: counterweight, pulley wrap, tangent, swivel clamp."""
    s = -1 if side == 0 else 1
    a = arms(point)[side]
    px, py, _ = paper(*point)
    cx, cy = s * MOTOR_X, MOTOR_Y
    pts = [(cx + s * RADIUS, cy - tails(point)[side] + 8.0)]
    for i in range(n + 1):
        t = (math.pi / 2 + a) * i / n
        pts.append((cx + s * RADIUS * math.cos(t), cy + RADIUS * math.sin(t)))
    d = (-s * math.cos(a), -math.sin(a))
    ex, ey = pts[-1]
    run = (px - ex) * d[0] + (py - ey) * d[1]
    pts.append((ex + d[0] * (run - 40.0), ey + d[1] * (run - 40.0)))
    return pts


def catenary(a, b, length, n=96):
    """Hanging cable in board coordinates; gravity leans 8 deg into the board."""
    lean = math.radians(LEAN)
    g = (0.0, -math.cos(lean), -math.sin(lean))
    d = [q - p for p, q in zip(a, b)]
    v = sum(p * q for p, q in zip(d, g))
    side = [p - v * q for p, q in zip(d, g)]
    h = math.sqrt(sum(p * p for p in side))
    u = [p / h for p in side]
    k = math.sqrt(length**2 - v**2) / h
    lo, hi = 1e-6, 60.0
    for _ in range(80):
        t = (lo + hi) / 2
        lo, hi = (t, hi) if math.sinh(t) / t < k else (lo, t)
    c = h / (2 * lo)
    x0 = h / 2 - c * math.asinh(-v / (2 * c * math.sinh(lo)))
    s0 = c * math.sinh(-x0 / c)
    out = []
    for i in range(n + 1):
        x = x0 + c * math.asinh((s0 + length * i / n) / c)
        drop = c * math.cosh((x - x0) / c) - c * math.cosh(x0 / c)
        out.append(tuple(p + x * q - drop * r for p, q, r in zip(a, u, g)))
    return out


TOWER = (-51.0, -27.5, 54.0)      # lead tie point on the carriage, relative to the pivot axis
LEAD_START = [(-6.0, -48.0, 60.0), (-22.0, -46.0, 52.0), (-42.0, -29.0, 46.0), (-49.0, -27.5, 48.0)]  # servo to post
MAST = (-434.0, 396.0)            # outer side of the mast bar, middle of its width
MAST_TIP = (-430.0, 386.0, 158.0)


def servo_loop(point):
    px, py, _ = paper(*point)
    return catenary((px + TOWER[0], py + TOWER[1], TOWER[2]), MAST_TIP, LOOP_LEN)


# ---------------------------------------------------------------- cable routes
def rounded(points, radius=9.0, n=6):
    """Polyline -> smooth route with rounded corners."""
    out = [tuple(points[0])]
    for p, q, r in zip(points, points[1:], points[2:]):
        a, b = math.dist(p, q), math.dist(q, r)
        if a < 1e-6 or b < 1e-6:
            continue
        k = min(radius, a * 0.48, b * 0.48)
        s = [u + (v - u) * k / a for u, v in zip(q, p)]
        e = [u + (v - u) * k / b for u, v in zip(q, r)]
        for i in range(n + 1):
            t = i / n
            out.append(tuple((1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * w for u, v, w in zip(s, q, e)))
    out.append(tuple(points[-1]))
    return out


RED, BLACK, GREEN, BLUE = "#d3261f", "#17191c", "#138a4b", "#1f5fd0"
ORANGE, BROWN, GREY = "#f07f13", "#6b3f22", "#3a3f46"
HDR_Z = 38.0


def _tray_wire(points, radius=8.0):
    return rounded([tray(*p) for p in points], radius)


def build_wires():
    w = {}

    def add(key, colour, points, r=1.1, radius=8.0):
        w[key] = dict(color=colour, r=r, pts=_tray_wire(points, radius))

    # 12 V: jack -> WAGO splitters -> shield and buck converter
    add("p1", RED, [(-93, -53, 8), (-52, -53, 8), (-52, -38, 7)])
    add("p2", BLACK, [(-93, -59, 8), (-20, -59, 8), (-20, -38, 7)])
    add("p3", RED, [(-57.8, -38, 7), (-57.8, -50, 12), (-67, -50, 15), (-67, -26, 30), (-63.5, -24, 26), (-63.5, -11, 25)])
    add("p4", BLACK, [(-25.8, -38, 7), (-25.8, -47, 13), (-36, -47, 15), (-36, -23, 30), (-58.5, -23, 30), (-58.5, -11, 25)])
    add("p5", RED, [(-46.2, -38, 7), (-46.2, -52, 14), (45.5, -52, 14), (45.5, -21, 11)])
    add("p6", BLACK, [(-14.2, -38, 7), (-14.2, -57, 6), (50.5, -57, 8), (50.5, -21, 11)])
    # motors: 4 separate leads, two coils, along the top edge of the board
    for i, colour in enumerate((BLACK, GREEN, RED, BLUE)):
        off = (i - 1.5) * 2.3
        y = shield(0, 39 + 3.81 - 2.54 * i, 0)[1]
        for key, side, sx in (("l", -1, 15.5), ("r", 1, 37.5)):
            hx, x = shield(sx, 0, 0)[0], side * (455 + off) - TRAY_X
            add(f"{key}{i + 1}", colour, [(side * 477 - TRAY_X, 20 + off, 73), (x, 20 + off, 73), (x, 32, 5), (x, 54 + off, 5), (hx - off, 54 + off, 5),
                                          (hx - off, 51, 50), (hx - off * 0.6, y + 7, 54), (hx, y, 54), (hx, y, HDR_Z - 3)], 0.95)
    # USB and 12 V supply lead: over the top edge, then down behind the board
    add("usb", GREY, [(-96, 23, 14), (-130, 23, 14), (-130, 48, 17), (-130, 72, 13), (-130, 72, -21), (-130, 40, -22),
                      (-130, -840, -22), (-130, -905, -60)], 2.3, 14)
    add("psu", BLACK, [(-138, -56, 6.4), (-165, -56, 6.4), (-165, 48, 16), (-165, 72, 13), (-165, 72, -21), (-165, 40, -22),
                       (-165, -840, -22), (-165, -881, -44)], 1.9, 14)
    # servo lead: fixed run down the mast and along the top edge to the electronics
    ends = (
        ("s1", ORANGE, [(-11.3, 0, 5), (-11.3, 50, 26), (-11.3, 34, 52), (-11.3, 19.15, 52), (-11.3, 19.15, HDR_Z - 3)]),
        ("s2", RED, [(45.5, 0, 5), (45.5, 51, 14), (45.5, 38, 11)]),
        ("s3", BROWN, [(50.5, 0, 5), (50.5, 51, 14), (50.5, 38, 11)]),
    )
    for i, (key, colour, end) in enumerate(ends):
        o = (i - 1) * 1.4
        x, y, z = MAST_TIP
        up = 60.0 - o
        end[0] = (end[0][0], up, 5)  # tray coordinates, like the rest of this end
        w[key] = dict(color=colour, r=0.7, pts=rounded(
            [(x + o, y, z), (x + o, y, 12), (-440 + o, y, 5), (-440 + o, TRAY_Y + up, 5)] + [tray(*p) for p in end], 7.0))
    return w


WIRES = build_wires()

# ---------------------------------------------------------------- build order
# part: (step, start s, end s, fly-in offset mm)
F = (0, 0, 130)
# Motor, bracket, screws and pulley are joined on the bench with the shaft up, then turned over onto the board.
BENCH = dict(step=1, t0=7.0, t1=8.5, lift=150.0, z=58.0,
             parts={k + s: side * MOTOR_X for side, s in ((-1, "_l"), (1, "_r")) for k in ("mount", "motor", "pulley", "motor_screws")})
PARTS = {
    "motor_l": (1, 0.0, 0.8, (0, 0, 60)), "motor_r": (1, 0.0, 0.8, (0, 0, 60)),
    "mount_l": (1, 1.2, 2.3, (0, 0, -110)), "mount_r": (1, 1.2, 2.3, (0, 0, -110)),
    "motor_screws_l": (1, 2.5, 3.4, (0, 0, -80)), "motor_screws_r": (1, 2.5, 3.4, (0, 0, -80)),
    "pulley_l": (1, 3.9, 5.0, (0, 0, -90)), "pulley_r": (1, 3.9, 5.0, (0, 0, -90)),
    "mount_screws": (1, 8.9, 9.9, (0, 0, 110)),
    "duct_l": (2, 0.8, 1.8, (-160, 0, 0)), "duct_r": (2, 0.8, 1.8, (160, 0, 0)),
    "surround": (2, 1.8, 2.8, (0, 0, 160)), "sheet": (2, 2.6, 3.6, (0, 0, 160)),
    "dock": (2, 3.8, 4.7, (0, 0, 120)), "catch": (2, 4.4, 5.2, (0, 0, 90)),
    "mast": (2, 5.6, 6.6, (0, 0, 140)),
    "tray": (3, 1.2, 2.1, F), "uno": (3, 2.1, 3.0, (0, 0, 90)), "shield": (3, 3.1, 4.0, (0, 0, 90)),
    "jumpers": (3, 4.2, 5.0, (0, 0, 40)), "driver_x": (3, 5.8, 6.7, (0, 0, 50)), "driver_y": (3, 6.2, 7.1, (0, 0, 50)),
    "buck": (3, 7.2, 8.0, (0, 0, 80)), "wago_p": (3, 7.9, 8.6, (0, 0, 60)), "wago_n": (3, 8.1, 8.8, (0, 0, 60)),
    "jack": (3, 8.5, 9.3, (-60, 0, 40)), "clips": (3, 8.8, 9.6, (0, 0, 50)),
    "psu_plug": (5, 0.8, 1.6, (-70, 0, 0)), "psu_brick": (5, 0.8, 1.6, (0, -70, 0)), "digits": (5, 2.6, 2.7, (0, 0, 0)),
    "plug_x": (6, 3.6, 4.4, (0, 0, 40)), "splice_l": (6, 1.4, 2.0, (0, 0, 30)),
    "plug_y": (7, 2.8, 3.6, (0, 0, 40)), "splice_r": (7, 1.2, 1.8, (0, 0, 30)),
    "chassis": (8, 0.0, 0.8, (0, 0, 120)), "ptfe": (8, 0.9, 1.6, (0, 0, -40)), "ballast": (8, 1.6, 2.6, (0, 0, 90)),
    "swivel_low": (8, 2.8, 3.8, (0, 0, 100)), "spacer": (8, 3.8, 4.4, (0, 0, 100)), "swivel_up": (8, 4.4, 5.4, (0, 0, 100)),
    "vholder": (8, 5.7, 6.7, (0, 0, 100)), "holder_screws": (8, 6.7, 7.3, (0, 0, 80)),
    "sleeves": (8, 7.5, 8.4, (0, 0, 90)), "sleeve_screws": (8, 8.4, 9.0, (0, 0, 60)),
    "servo": (8, 9.2, 10.2, (0, -70, 50)), "servo_tie": (8, 10.2, 10.6, (0, 0, 40)), "rocker": (8, 10.7, 11.6, (0, 50, 60)),
    "pen1": (8, 11.8, 12.8, (-45, 0, 130)), "collar1": (8, 11.8, 12.8, (-45, 0, 130)), "elastic1": (8, 13.0, 13.3, (0, 0, 0)),
    "pen2": (8, 12.1, 13.1, (45, 0, 130)), "collar2": (8, 12.1, 13.1, (45, 0, 130)), "elastic2": (8, 13.2, 13.5, (0, 0, 0)),
    "sled_l": (9, 2.4, 3.4, (0, -160, 40)), "sled_r": (9, 2.4, 3.4, (0, -160, 40)),
    "belt_screws": (9, 3.6, 4.3, (0, 0, 50)), "lid_l": (9, 4.6, 5.6, (0, 0, 120)), "lid_r": (9, 4.6, 5.6, (0, 0, 120)),
    "plug_s": (10, 7.0, 7.8, (0, 0, 40)), "mast_ties": (10, 3.2, 3.7, (0, 0, 0)),
    "usb_plug": (11, 0.8, 1.7, (-55, 0, 0)),
    "frame": (12, 0.9, 2.3, (0, 0, 320)), "frame_plates": (12, 2.4, 3.2, (0, 0, -90)),
    "cap_l": (12, 6.4, 7.5, (0, 0, 120)), "cap_r": (12, 6.4, 7.5, (0, 0, 120)),
    "cleats": (13, 0.6, 1.8, (0, 0, -160)), "wall": (13, 0.9, 2.2, (0, 0, -260)),
}
# wire: (step, start s, end s)
WIRE_TIMES = {
    "p1": (4, 1.0, 2.0), "p2": (4, 1.8, 2.8), "p3": (4, 3.2, 4.6), "p4": (4, 4.4, 5.8), "p5": (4, 6.4, 7.8), "p6": (4, 7.6, 9.0),
    "psu": (5, 0.9, 1.9),
    "l1": (6, 1.4, 3.6), "l2": (6, 1.6, 3.8), "l3": (6, 1.8, 4.0), "l4": (6, 2.0, 4.2),
    "r1": (7, 1.0, 2.8), "r2": (7, 1.2, 3.0), "r3": (7, 1.4, 3.2), "r4": (7, 1.6, 3.4),
    "loop": (10, 0.9, 2.7), "s1": (10, 2.7, 7.4), "s2": (10, 2.7, 6.8), "s3": (10, 2.7, 7.1),
    "usb": (11, 1.4, 2.8),
}
BELT_TIME = (9, 0.8, 2.6)
CARRIAGE = {"chassis", "ptfe", "ballast", "swivel_low", "spacer", "swivel_up", "vholder", "holder_screws", "sleeves", "sleeve_screws",
            "servo", "servo_tie", "rocker", "pen1", "pen2", "collar1", "collar2", "elastic1", "elastic2"}
# Rocker angle keys (s, deg) at the end of the carriage step: pen 1 down, then pen 2.
DEMO = [(13.8, 0.0), (14.2, 24.3), (15.2, 24.3), (15.7, -24.3), (16.7, -24.3), (17.1, 0.0)]


def demo_deg(t):
    for (a, p), (b, q) in zip(DEMO, DEMO[1:]):
        if a <= t <= b:
            return p + (q - p) * (t - a) / (b - a)
    return 0.0


def cam(t, pos, target, lens=50, up=(0, 1, 0)):
    return dict(t=t, pos=pos, target=target, lens=lens, up=up)


ZP = tray(-11.3, 19.15, 34)

# label: (t0, t1, 3D anchor, en, pl)
STEPS = [
    dict(id="intro", dur=5.0, title=("Polargraph A2, 594 × 420 mm, two pens", "Polargraf A2, 594 × 420 mm, dwa pisaki"),
         note=("Everything sits on the front of a 1080 × 890 mm board. The plotter changes between two pens by itself.",
               "Wszystko jest z przodu płyty 1080 × 890 mm. Ploter sam przełącza dwa pisaki."),
         cams=[cam(0, (-1220, 210, 2860), (0, -15, 0), 45), cam(5, (720, 120, 2940), (0, -15, 0), 45)], labels=[]),
    dict(id="motors", dur=12.0, title=("Motors, pulleys and brackets", "Silniki, koła pasowe i uchwyty"),
         note=("Join them on the bench first. The pulley groove centre sits 16.5 mm from the motor face, grub screw on the shaft flat.",
               "Najpierw złóż je na stole. Środek rowka koła jest 16,5 mm od czoła silnika, robaczek na ścięciu wału."),
         cams=[cam(0, (-395, 300, 520), (-500, 398, 205), 50), cam(3.5, (-400, 305, 500), (-500, 398, 215), 50),
               cam(4.6, (-420, 330, 440), (-500, 400, 228), 50), cam(6.8, (-420, 330, 440), (-500, 400, 228), 50),
               cam(8.6, (-340, 260, 360), (-498, 395, 30), 45), cam(12, (-330, 250, 330), (-498, 395, 30), 45)],
         labels=[(0.4, 1.6, (-500, 400, 228), "17HM15-0904S", "17HM15-0904S"), (2.6, 3.8, (-484.5, 415.5, 225), "4 × M3×8 countersunk (ISO 10642)", "4 × M3×8 stożkowa (ISO 10642)"),
                 (5.0, 6.9, (-500, 406, 228), "GT2 20T, hub toward the motor", "GT2 20T, piasta do silnika"),
                 (9.6, 12.0, (-469, 431, 38), "3 × wood screw 4×16, through the wells", "3 × wkręt 4×16, przez otwory"),
                 (10.2, 12.0, (-500, 400, 78), "Shafts exactly 1000 mm apart", "Wały dokładnie co 1000 mm")]),
    dict(id="front", dur=8.0, title=("Channels, sheet, dock and mast", "Kanały, arkusz, dok i maszt"),
         note=("The dock gives the same start point every time. The mast at the upper left keeps the servo lead away from the pens.",
               "Dok daje zawsze ten sam punkt startu. Maszt w lewym górnym rogu trzyma przewód serwa z dala od pisaków."),
         cams=[cam(0, (-560, 90, 2300), (0, 0, 0), 45), cam(3.4, (150, -10, 2500), (0, -10, 0), 45),
               cam(4.4, (160, -580, 420), (0, -380, 0), 45), cam(5.4, (150, -570, 430), (0, -380, 0), 45),
               cam(6.6, (-150, 130, 520), (-430, 370, 50), 45), cam(8, (-160, 140, 510), (-430, 370, 50), 45)],
         labels=[(4.4, 5.8, (0, -429, 8), "Index dock", "Dok bazowania"),
                 (6.8, 8.0, (-430, 396, 160), "Servo lead mast, 166 mm", "Maszt przewodu serwa, 166 mm")]),
    dict(id="electronics", dur=11.0, title=("Electronics at the upper right", "Elektronika w prawym górnym rogu"),
         note=("The belts pass just below and never reach this area. Jumpers M0 and M1 on, M2 off (1/16 step). Driver EN pin matches EN on the shield.",
               "Paski przechodzą tuż pod spodem i nigdy tu nie sięgają. Zworki M0 i M1 założone, M2 pusta (1/16 kroku). Pin EN sterownika przy EN na shieldzie."),
         cams=[cam(0, (-220, 480, 900), (200, 360, 0), 50), cam(1.4, tray(-70, -85, 370), tray(0, -3, 8), 45),
               cam(3.8, tray(-60, -75, 350), tray(-10, 0, 8), 45), cam(4.6, tray(-62, -40, 180), tray(-34, 13, 24), 50),
               cam(7.0, tray(-52, -45, 190), tray(-34, 13, 24), 50), cam(8.2, tray(-30, -150, 390), tray(-10, -12, 3), 45), cam(11, tray(-20, -150, 390), tray(-10, -12, 3), 45)],
         labels=[(4.6, 5.8, tray(*shield(26, 39, 24)), "M0 + M1 on, M2 empty", "M0 + M1 założone, M2 pusta"),
                 (6.8, 8.0, tray(*shield(26, 48, 34)), "TMC2209, check EN", "TMC2209, sprawdź EN"),
                 (8.6, 11.0, tray(48, 12, 18), "LM2596S, 12 V to 5 V", "LM2596S, 12 V na 5 V"),
                 (9.4, 11.0, tray(-52, -30, 12), "WAGO +12 V", "WAGO +12 V"),
                 (9.4, 11.0, tray(-20, -30, 12), "WAGO GND", "WAGO GND")]),
    dict(id="power", dur=11.0, title=("Cable 1: 12 V to shield and converter", "Kabel 1: 12 V do shielda i przetwornicy"),
         note=("Supply unplugged. Red is +12 V, black is GND. Each WAGO splits one wire into two.",
               "Zasilacz odłączony. Czerwony to +12 V, czarny to GND. Każda WAGO rozdziela jeden przewód na dwa."),
         cams=[cam(0, tray(-65, -145, 330), tray(-55, -35, 0), 45), cam(3.0, tray(-60, -130, 260), tray(-50, -36, 0), 45),
               cam(5.8, tray(-75, -115, 230), tray(-46, -32, 8), 45), cam(6.8, tray(-5, -135, 310), tray(0, -35, 0), 45), cam(11, tray(10, -135, 300), tray(4, -35, 0), 45)],
         labels=[(1.0, 3.2, tray(-99, -56, 12), "DC jack 5.5/2.1", "Gniazdo DC 5,5/2,1"),
                 (3.8, 6.2, tray(-63.5, -8, 32), "Shield 12–36 V +", "Shield 12–36 V +"),
                 (5.0, 6.2, tray(-58.5, -12, 32), "Shield GND −", "Shield GND −"),
                 (7.6, 11.0, tray(45.5, -20, 16), "Converter IN+", "Przetwornica IN+"),
                 (8.8, 11.0, tray(50.5, -24, 16), "Converter IN−", "Przetwornica IN−")]),
    dict(id="setup", dur=7.0, title=("Set the voltages before plugging anything in", "Ustaw napięcia, zanim coś podłączysz"),
         note=("12 V on, motors and servo still unplugged: converter to 5.00 V, Vref to 1.05 V. Then 12 V off again.",
               "Włącz 12 V bez silników i serwa: przetwornica 5,00 V, Vref 1,05 V. Potem znów wyłącz 12 V."),
         cams=[cam(0, tray(-190, -230, 560), tray(-60, -20, 0), 45), cam(1.8, tray(0, -75, 290), tray(5, -5, 8), 45),
               cam(3.0, tray(20, -40, 230), tray(6, 7, 13), 45), cam(7, tray(5, -40, 230), tray(2, 7, 13), 45)],
         labels=[(2.7, 7.0, tray(48, 14, 18), "5.00 V", "5,00 V"),
                 (3.4, 7.0, tray(*shield(21, 47, 36)), "Vref 1.05 V = 0.75 A", "Vref 1,05 V = 0,75 A")]),
    dict(id="motor_x", dur=9.0, title=("Cable 2: left motor to X", "Kabel 2: lewy silnik do X"),
         note=("One coil on pins 1–2, the other on 3–4. Find a pair: touch two wires together and the shaft turns hard.",
               "Jedna cewka na pinach 1–2, druga na 3–4. Pary znajdziesz tak: zewrzyj dwa przewody, wał stawia opór."),
         cams=[cam(0, (-280, 290, 440), (-450, 405, 20), 45), cam(1.6, (-250, 300, 450), (-420, 410, 10), 45),
               cam(3.4, tray(-110, -40, 220), tray(-56, 21, 24), 45), cam(4.4, tray(-92, -13, 180), tray(-50, 23, 28), 45), cam(9, tray(-80, -13, 180), tray(-48, 23, 28), 45)],
         labels=[(0.8, 2.8, (-480, 400, 74), "LEFT motor", "LEWY silnik"),
                 (4.8, 9.0, tray(*shield(15.5, 42.81, 46)), "1 black  A+", "1 czarny  A+"),
                 (5.1, 9.0, tray(*shield(15.5, 40.27, 46)), "2 green  A−", "2 zielony  A−"),
                 (5.4, 9.0, tray(*shield(15.5, 37.73, 46)), "3 red  B+", "3 czerwony  B+"),
                 (5.7, 9.0, tray(*shield(15.5, 35.19, 46)), "4 blue  B−", "4 niebieski  B−")]),
    dict(id="motor_y", dur=7.5, title=("Cable 3: right motor to Y", "Kabel 3: prawy silnik do Y"),
         note=("Same colour order. Never plug or unplug a motor while 12 V is on: it kills the driver.",
               "Ta sama kolejność kolorów. Nigdy nie odpinaj silnika pod napięciem 12 V: to niszczy sterownik."),
         cams=[cam(0, (310, 290, 440), (450, 405, 20), 45), cam(1.2, (290, 300, 450), (410, 410, 10), 45),
               cam(2.8, tray(-30, -13, 160), tray(-36, 23, 28), 45), cam(7.5, tray(-24, -9, 150), tray(-36, 23, 28), 45)],
         labels=[(0.6, 2.2, (480, 400, 74), "RIGHT motor", "PRAWY silnik"),
                 (4.0, 7.5, tray(*shield(37.5, 42.81, 52)), "1 black", "1 czarny"),
                 (4.2, 7.5, tray(*shield(37.5, 40.27, 52)), "2 green", "2 zielony"),
                 (4.4, 7.5, tray(*shield(37.5, 37.73, 52)), "3 red", "3 czerwony"),
                 (4.6, 7.5, tray(*shield(37.5, 35.19, 52)), "4 blue", "4 niebieski")]),
    dict(id="carriage", dur=17.5, title=("Carriage with two pens", "Wózek z dwoma pisakami"),
         note=("Both tips meet on the axis the arms turn on, so both pens write at the same point. One servo tilts the rocker.",
               "Obie końcówki schodzą się w osi obrotu ramion, więc oba pisaki piszą w tym samym punkcie. Jedno serwo przechyla kołyskę."),
         cams=[cam(0, (180, -300, 260), (0, -110, 20), 45), cam(5.6, (170, -330, 250), (0, -110, 28), 45),
               cam(9.0, (150, -360, 260), (0, -112, 40), 45), cam(13.2, (40, -430, 290), (0, -100, 64), 45), cam(17.5, (20, -435, 270), (0, -100, 62), 45)],
         labels=[(1.9, 2.8, (-42, -113, 11), "4 × 3 M10 wide washers", "4 × 3 podkładki M10 szerokie"),
                 (3.0, 4.2, (-24, -110, 18), "6808 ZZ + left arm", "6808 ZZ + lewe ramię"),
                 (4.6, 5.6, (24, -110, 28), "6808 ZZ + right arm", "6808 ZZ + prawe ramię"),
                 (6.0, 7.3, (18, -104, 45), "V holder, 2 × M3", "Uchwyt V, 2 × M3"),
                 (9.6, 10.8, (6, -160, 60), "SG90 / MG90S", "SG90 / MG90S"),
                 (11.0, 12.0, (0, -133, 61), "Rocker on the servo horn", "Kołyska na ramieniu serwa"),
                 (14.2, 15.3, (-37, -110, 115), "Pen 1 writes, pen 2 up", "Pisze pisak 1, 2 w górze"),
                 (15.7, 16.8, (37, -110, 115), "Pen 2 writes, pen 1 up", "Pisze pisak 2, 1 w górze")]),
    dict(id="belts", dur=7.5, title=("Belts and counterweights", "Paski i przeciwwagi"),
         note=("2 × 1.5 m of GT2, folded back in the arm and clamped. About 135 g in each channel, 375 g on the carriage.",
               "2 × 1,5 m GT2, zawinięte w ramieniu i zaciśnięte. Około 135 g w każdym kanale, 375 g na wózku."),
         cams=[cam(0, (-200, -60, 1800), (0, 60, 0), 45), cam(2.6, (-420, 60, 1700), (-60, 60, 0), 45),
               cam(3.4, (-435, -170, 340), (-500, -50, 15), 45), cam(4.6, (-440, -160, 350), (-500, -50, 15), 45), cam(7.5, (-300, 50, 2550), (0, -15, 0), 45)],
         labels=[(3.3, 4.7, (-511, -48, 28), "9 M10 wide washers per side", "9 podkładek M10 szerokich na stronę")]),
    dict(id="servo", dur=12.0, title=("Cable 4: servo lead", "Kabel 4: przewód serwa"),
         note=("Red and brown go to the converter OUT (5 V). Only orange goes to the shield, to the Z+ signal pin (D11).",
               "Czerwony i brązowy do OUT przetwornicy (5 V). Tylko pomarańczowy do shielda, na pin sygnału Z+ (D11)."),
         cams=[cam(0, (-230, -300, 420), (-20, -110, 40), 45), cam(2.8, (-560, 40, 1250), (-190, 90, 40), 45),
               cam(4.4, (-190, 190, 480), (-400, 390, 60), 45), cam(6.4, tray(10, -40, 300), tray(5, 18, 10), 45),
               cam(8.4, tray(2, 14, 180), tray(9, 25, 20), 45), cam(12.0, tray(6, 14, 180), tray(11, 25, 20), 45)],
         labels=[(1.0, 3.0, (-51, -137, 54), "1060 mm free loop, thin silicone wire", "1060 mm swobodnej pętli, cienki przewód silikonowy"),
                 (7.8, 12.0, ZP, "ORANGE  Z+ signal (D11)", "POMARAŃCZOWY  Z+ sygnał (D11)"),
                 (8.3, 12.0, tray(45.5, 38, 16), "RED  OUT+ 5 V", "CZERWONY  OUT+ 5 V"),
                 (8.8, 12.0, tray(50.5, 34, 16), "BROWN  OUT−", "BRĄZOWY  OUT−")]),
    dict(id="usb", dur=5.5, title=("Cable 5: USB", "Kabel 5: USB"),
         note=("USB powers the Uno and carries the G-code. Keep it connected while plotting.",
               "USB zasila Uno i przesyła G-code. Musi być podłączony podczas rysowania."),
         cams=[cam(0, tray(-190, -75, 290), tray(-70, 10, 3), 45), cam(3.0, tray(-230, -105, 410), tray(-80, -5, 0), 45), cam(5.5, tray(-140, -135, 610), tray(-30, -15, 0), 45)],
         labels=[(1.8, 5.5, tray(-95, 23, 18), "USB-B to the computer", "USB-B do komputera")]),
    dict(id="frame", dur=10.0, title=("Optional: frame and motor caps", "Opcjonalnie: ramka i osłony silników"),
         note=("For looks only. The frame keeps a 6 mm gap, the caps slide over the motors. Nothing touches a moving part.",
               "Tylko dla wyglądu. Ramka ma 6 mm luzu, osłony nasuwa się na silniki. Nic nie dotyka ruchomych części."),
         cams=[cam(0, (-520, 160, 2650), (0, -10, 0), 45), cam(2.5, (-420, 200, 2550), (0, -10, 0), 45),
               cam(3.9, (-60, 760, 520), (100, 425, 0), 45), cam(5.6, (-50, 750, 530), (110, 425, 0), 45),
               cam(6.9, (300, 270, 400), (478, 398, 55), 45), cam(10, (330, 290, 370), (480, 400, 60), 45)],
         labels=[(3.7, 5.7, (52.5, 458, 6), "Slot for USB and 12 V", "Wycięcie na USB i 12 V"),
                 (4.0, 5.7, (-40, 448, 0), "6 mm open gap", "6 mm luzu"),
                 (7.7, 10.0, (490, 392, 85), "Printed cap, openings let heat out", "Drukowana osłona, otwory odprowadzają ciepło")]),
    dict(id="wall", dur=6.5, title=("Hang it and seat the carriage", "Zawieś i posadź wózek w doku"),
         note=("8° lean keeps the pens on the paper. Seat the carriage, 12 V on, reset the Uno: that point is X0 Y0.",
               "Pochylenie 8° dociska pisaki do papieru. Posadź wózek, włącz 12 V, zresetuj Uno: to punkt X0 Y0."),
         cams=[cam(0, (2150, 380, 1250), (0, -10, -40), 45), cam(2.4, (1400, 240, 2150), (0, -25, 0), 45),
               cam(4.0, (250, -530, 520), (0, -360, 25), 45), cam(6.5, (210, -540, 510), (0, -360, 25), 45)],
         labels=[(4.2, 6.5, (0, -420, 7), "Rim rests on two bumps", "Krawędź opiera się na dwóch noskach")]),
    dict(id="plot", dur=14.0, title=("Two pens in one plot", "Dwa pisaki na jednym rysunku"),
         note=("Pen 1 draws everything white, then pen 2 takes over. Calibrate the wall with 02_grid and the pens with 05_pens.",
               "Pisak 1 rysuje wszystko na biało, potem zaczyna pisak 2. Ścianę skalibruj arkuszem 02_grid, a pisaki arkuszem 05_pens."),
         cams=[cam(0, (260, -500, 800), (0, -290, 0), 45), cam(2.6, (240, -230, 1050), (0, -70, 0), 45), cam(7, (-260, -290, 1080), (0, -110, 0), 45),
               cam(10.5, (-200, -260, 1100), (0, -110, 0), 45), cam(14, (-440, 60, 2960), (0, -15, 0), 45)], labels=[]),
]
# ---------------------------------------------------------------- every connection, one row per wire
# (wire, colour en/pl, from en/pl, to en/pl). Order = the order to connect them in.
_COL = {"red": "czerwony", "black": "czarny", "green": "zielony", "blue": "niebieski", "orange": "pomarańczowy", "brown": "brązowy", "grey": "szary"}


def _row(wire, colour, a, b):
    return dict(wire=wire, colour=(colour, _COL[colour]), start=a, end=b)


CABLES = [
    dict(id="power", step="power", title=("12 V to shield and converter", "12 V do shielda i przetwornicy"),
         note=("Do this with the supply unplugged. Use 0.5–0.75 mm² wire and check + and − twice: the shield has no reverse protection you can count on.",
               "Rób to przy odłączonym zasilaczu. Użyj przewodu 0,5–0,75 mm² i dwa razy sprawdź + i −: nie licz na zabezpieczenie shielda przed odwróceniem."),
         rows=[_row("p1", "red", ("DC jack +", "Gniazdo DC +"), ("WAGO +12 V", "WAGO +12 V")),
               _row("p2", "black", ("DC jack −", "Gniazdo DC −"), ("WAGO GND", "WAGO GND")),
               _row("p3", "red", ("WAGO +12 V", "WAGO +12 V"), ("Shield 12–36 V, +", "Shield 12–36 V, +")),
               _row("p4", "black", ("WAGO GND", "WAGO GND"), ("Shield 12–36 V, −", "Shield 12–36 V, −")),
               _row("p5", "red", ("WAGO +12 V", "WAGO +12 V"), ("LM2596S IN+", "LM2596S IN+")),
               _row("p6", "black", ("WAGO GND", "WAGO GND"), ("LM2596S IN−", "LM2596S IN−"))]),
    dict(id="motor_x", step="motor_x", title=("Left motor to X", "Lewy silnik do X"),
         note=("The colours are the usual StepperOnline order. Confirm the pairs on your motor: with two wires of one coil touching, the shaft turns hard.",
               "Kolory to typowa kolejność StepperOnline. Sprawdź pary na swoim silniku: po zwarciu dwóch przewodów jednej cewki wał stawia opór."),
         rows=[_row(f"l{n}", c, (f"Left motor {m}", f"Lewy silnik {m}"), (f"X header, pin {n}", f"Złącze X, pin {n}"))
               for n, c, m in ((1, "black", "A+"), (2, "green", "A−"), (3, "red", "B+"), (4, "blue", "B−"))]),
    dict(id="motor_y", step="motor_y", title=("Right motor to Y", "Prawy silnik do Y"),
         note=("Same order as X. If a motor runs the wrong way, change $3 in GRBL. Do not swap wires with 12 V on.",
               "Ta sama kolejność co X. Jeśli silnik kręci się w złą stronę, zmień $3 w GRBL. Nie przekładaj przewodów pod napięciem 12 V."),
         rows=[_row(f"r{n}", c, (f"Right motor {m}", f"Prawy silnik {m}"), (f"Y header, pin {n}", f"Złącze Y, pin {n}"))
               for n, c, m in ((1, "black", "A+"), (2, "green", "A−"), (3, "red", "B+"), (4, "blue", "B−"))]),
    dict(id="servo", step="servo", title=("Servo lead", "Przewód serwa"),
         note=("Set the converter to 5.00 V first. Only the signal goes to the shield. Before connecting, check with a multimeter that the pin you use beeps to Uno D11.",
               "Najpierw ustaw przetwornicę na 5,00 V. Do shielda idzie tylko sygnał. Przed podłączeniem sprawdź miernikiem, że wybrany pin ma przejście do D11 w Uno."),
         rows=[_row("s2", "red", ("Servo +", "Serwo +"), ("LM2596S OUT+ (5 V)", "LM2596S OUT+ (5 V)")),
               _row("s3", "brown", ("Servo −", "Serwo −"), ("LM2596S OUT−", "LM2596S OUT−")),
               _row("s1", "orange", ("Servo signal", "Sygnał serwa"), ("Shield Z+ signal (Uno D11)", "Shield Z+ sygnał (D11 w Uno)"))]),
    dict(id="usb", step="usb", title=("USB, then the 12 V plug", "USB, potem wtyk 12 V"),
         note=("USB first, 12 V last. When you stop, take 12 V off first.",
               "Najpierw USB, na końcu 12 V. Przy wyłączaniu najpierw odłącz 12 V."),
         rows=[_row("usb", "grey", ("Computer", "Komputer"), ("Uno USB-B", "Uno USB-B")),
               _row("psu", "black", ("12 V 2.5 A supply", "Zasilacz 12 V 2,5 A"), ("DC jack 5.5/2.1", "Gniazdo DC 5,5/2,1"))]),
]
assert sorted(r["wire"] for c in CABLES for r in c["rows"]) == sorted(WIRES)

TOTAL = sum(s["dur"] for s in STEPS)


def starts():
    t, out = 0.0, []
    for s in STEPS:
        out.append(t)
        t += s["dur"]
    return out
