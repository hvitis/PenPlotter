"""Polargraph A2 • print all parts flat on the bed (0 supports, Bambu Lab A1 PETG)."""
import argparse
import math
from pathlib import Path

import cadquery as cq
import trimesh

# PARAMETERS (mm). World heights are measured from the board face (Z = 0).
# Two pens lean +/-18 deg in one plane and their tips meet on the pivot axis, so both write at the
# same machine point. "s" below is the distance from the tip along a pen.
pen_tilt = 18.0

# 6808 ZZ (61808-2Z), 40 x 52 x 7 mm: wide enough for both pens to pass through the pivot.
bearing_id, bearing_od, race = 40.0, 52.0, 7.0
journal, seat = bearing_id - 0.10, bearing_od + 0.05
shoulder_d, shoulder_h, gap, end_float = 43.5, 7.0, 4.0, 0.25
deck_d, deck_t, skid = 116.0, 4.5, 1.0
post_h = shoulder_h + 2 * race + gap + end_float
# Belt centre above the board: 1.0 + 4.5 + 7.0 + 7.0 + 2.0 = 21.5 mm. It sits at the height of the
# carriage's centre of gravity, so the weight does not tip the carriage off the board.
belt_z = skid + deck_t + shoulder_h + race + gap / 2
post_top = skid + deck_t + post_h
pen_channel = 14.6  # two tilted channels through deck and post

# Motor bracket: NEMA 17 in front of the board, shaft toward the board, 31 mm M3 square, 22 mm pilot.
# Motor drawing 17HM15-0904S: face 42.3 max, holes 31 +/-0.1 (M3, 4.5 deep min), boss 22 0/-0.05 x 2 high.
motor_pitch, motor_boss, motor_bolt = 31.0, 22.0, 3.4
pilot, pilot_rib = motor_boss + 0.3, motor_boss - 0.1  # six ribs give way by up to 0.05 mm and centre the boss
hole_comp = 0.0             # added to pilot, ribs and bolt holes; set it with motor_fit_gauge.stl
plate_t, bolt_seat = 5.0, 4.0  # screw heads sit 1 mm deep, so M3 x 8 goes 4 mm into the motor
motor_face = belt_z + 16.5  # leaves 1.5 mm between plate and pulley hub
mount_leg, mount_col, mount_wall = 31.0, 14.0, 6.0
mount_rim, mount_cham = 10.0, 4.0  # closed rim around the plate, 3.5 mm above the belt edge
wing = 13.0                 # half walls start here: 6 mm beside the hanging belt end, on both sides of the mirrored part

# SG90 / MG90S on its side, shaft pointing at the pens (+Y), axis at Z = rocker_z.
rocker_z, servo_front = 60.5, -31.0
pedestal_xy, pedestal_size = (5.5, -44.0), (19.0, 17.0)
seat_h = rocker_z - 12.2 / 2 - deck_t - skid
strap_w, strap_h, strap_spacing = 3.6, 2.4, 9.0

# Ballast: 4 stacks of 3 M10 wide washers (30 x 2.5 mm, 12.2 g each) sunk 3 mm into the deck, as low as
# possible, because the pens and the servo sit high. 3-point PTFE skids stay off X=0 and Y=0, so long
# horizontal and vertical white lines never get smudged by a trailing foot.
ballast_xy = [(-42.4, -3.3), (42.4, -3.3), (-29.5, -30.6), (29.5, -30.6)]
washer_od, washer_id, washer_t, washer_n, ballast_sink = 30.0, 10.5, 2.5, 3, 3.0
ptfe_pads = [(16.0, 43.0), (32.0, -40.0), (-32.0, -40.0)]
m6, csink = 6.6, 13.0

# Belt arms with positive U-turn + transverse M3 pinch clamp (zero belt slip)
arm_od, jaw_end, jaw_w = 61.0, 60.0, 15.0
jaw_h, slit, loop_x, loop_d = race + gap / 2 + 5.0, 2.1, 37.5, 5.6
pinch_x, pinch_z, pinch_d = 49.5, 3.0, 3.4

# Pen sleeve without play: two V-lands and one sprung tongue touch the barrel on three lines.
barrel, liner_od, socket = 10.0, 14.0, 14.20
bore_relief, land_w, land_off, tongue_bite = 0.90, 1.6, 0.02, 0.35
tongue_w, tongue_l, tongue_r, tongue_gap, nub_end = 6.0, 18.0, 6.60, 0.8, 7.0
flange, liner_l, collar_h, collar_d = 4.0, 22.0, 7.0, 32.0
return_pitch, cord_d = 25.0, 2.2
sleeve_low = 24.0                              # s of the liner end
sleeve_seat = sleeve_low + liner_l             # s of the holder's top face, flange sits on it
sleeve_top = sleeve_seat + flange
ear_turn = math.degrees(math.asin(4.0 / 12.5))  # sleeve screws turned away from the holder screws
collar_low = 60.0                              # s of the collar underside with the pen on paper
collar_slit, collar_bolt_y = 1.6, 11.0

# V holder on top of the bearing post
holder_t, tube_od, boss_od, holder_screw_y = 4.0, 19.0, 8.5, 14.0

# Rocker on the servo horn: level = both pens up, tilted = one pen down.
rocker_r, rocker_t, rocker_pin_d, rocker_pin_l, rocker_y = 26.0, 5.0, 5.0, 12.0, -23.5
rocker_swing = 24.3  # deg each way, 4 steps of the GRBL servo timer

# Servo-lead post on the lower left rim: the lead leaves sideways, away from both pens, and low, so its
# weight hardly tips the carriage.
tower_xy, tower_base, tower_top, tower_h = (-48.2, -22.8), 9.0, 7.0, 58.0

# Index dock below the sheet: the round deck rests on two bumps at +/-45 deg, so the pivot axis
# always returns to the same point, whatever the deck rotation.
dock_r_in, dock_r_out, dock_t, bump_r, dock_half = 61.0, 74.0, 8.0, 5.0, 50.0

# Servo-lead mast screwed to the board face beside the left motor.
mast_reach, mast_w, mast_foot, mast_bar = 166.0, 16.0, 60.0, 9.0

# Counterweight sled for 40 x 40 mm PVC cable trunking (36 x 36 mm interior), M10 wide washers
pvc_wall = 2.0
sled_w, sled_h, sled_t, sled_bolt_y = 30.0, 46.0, 5.0, -8.0

# Controller tray: Arduino Uno R3 (68.6 x 53.3 mm) + CNC Shield V3 + converter bay
uno_w, uno_h = 68.6, 53.3
uno_holes = [(13.97, 2.54), (66.04, 7.62), (66.04, 35.56), (15.24, 50.80)]
# Bay for an LM2596S module WITH display (about 66 x 36 mm) + two 3-way WAGO 221 lever connectors.
tray_w, tray_h, tray_t, standoff_h = 160.0, 90.0, 3.0, 4.0
uno_dy, buck_xy, buck_size = 12.0, (48.0, 8.0), (36.0, 66.0)
wago_x, wago_y = (-52.0, -20.0), -32.0

eps = 0.05
OUT = Path(__file__).parent / "stl"
GAUGE = Path(__file__).parent / "gauge"


# HELPERS
def disk(d, h, z=0.0):
    return cq.Workplane("XY", origin=(0, 0, z)).circle(d / 2).extrude(h)


def pad(w, h, t, radius=0.0, xy=(0.0, 0.0), z=0.0):
    base = cq.Workplane("XY", origin=(*xy, z)).box(w, h, t, centered=(True, True, False))
    return base.edges("|Z").fillet(radius) if radius else base


def holes(part, points, diameter, height, z0=0.0):
    tool = cq.Workplane("XY", origin=(0, 0, z0 - eps)).pushPoints(points).circle(diameter / 2)
    return part.cut(tool.extrude(height + 2 * eps))


def countersink_bottom(part, points, hole_d, head_d, height):
    part = holes(part, points, hole_d, height)
    for x, y in points:
        cutter = cq.Solid.makeCone(head_d / 2 + eps, hole_d / 2, (head_d - hole_d) / 2 + eps, (x, y, -eps))
        part = part.cut(cutter)
    return part


def countersink_top(part, points, hole_d, head_d, height):
    part = holes(part, points, hole_d, height)
    depth = (head_d - hole_d) / 2
    for x, y in points:
        cutter = cq.Solid.makeCone(hole_d / 2, head_d / 2 + eps, depth + eps, (x, y, height - depth))
        part = part.cut(cutter)
    return part


def along_pen(solid, side, z0=0.0):
    """Tip-frame solid (Z = along the pen) -> leaning pen of one side, part origin at world height z0."""
    return solid.rotate((0, 0, 0), (0, 1, 0), side * pen_tilt).translate((0, 0, -z0))


def ears(side):
    """The two sleeve screws of one pen in its tip frame: opposite each other, mirrored left/right."""
    r, a = return_pitch / 2, math.radians(ear_turn)
    return [(k * r * math.sin(a) * side, k * r * math.cos(a)) for k in (1, -1)]


# PARTS
def motor_seat(part, height):
    """Everything that touches the motor: centring bore with six crush ribs, four bolt holes, bed-side chamfer."""
    bore, tip = (pilot + hole_comp) / 2, (pilot_rib + hole_comp) / 2
    part = holes(part, [(0, 0)], 2 * bore, height)
    part = part.cut(cq.Workplane(cq.Solid.makeCone(bore + 0.5 + eps, bore, 0.5 + eps, cq.Vector(0, 0, -eps))))
    for k in range(6):
        rib = cq.Workplane("XZ").polyline([(bore + 1.0, 0.6), (bore, 0.6), (tip, 1.0), (tip, height), (bore + 1.0, height)]
                                          ).close().extrude(0.6, both=True)
        part = part.union(rib.rotate((0, 0, 0), (0, 0, 1), 60 * k + 30))
    m_pts = [(i * motor_pitch / 2, j * motor_pitch / 2) for i in (-1, 1) for j in (-1, 1)]
    return part, m_pts


def mount():
    """Front motor bracket, used left and right (turn it 90 deg). Printed with the motor face on the bed."""
    h, c = motor_face, mount_leg
    edge, inner = c + mount_col / 2, c - mount_wall / 2
    cols = [(c, c), (-c, c), (c, -c)]  # the belt leaves through the fourth corner
    part = pad(2 * edge, 2 * edge, mount_rim, mount_col / 2 - 0.01).cut(pad(2 * inner, 2 * inner, h, z=plate_t))
    for x, y in cols:
        part = part.union(disk(mount_col, h).translate((x, y, 0)))
    part = part.union(pad(2 * c, mount_wall, h, xy=(0, c))).union(pad(mount_wall, 2 * c, h, xy=(c, 0)))
    part = part.union(pad(mount_wall, c - wing, h, xy=(-c, (c + wing) / 2)))
    part = part.union(pad(c - wing, mount_wall, h, xy=((c + wing) / 2, -c)))
    # 45 deg strip where the plate meets the walls
    base = cq.Workplane("XY", origin=(0, 0, plate_t))
    part = part.union(base.rect(2 * inner, 2 * inner).extrude(mount_cham).cut(
        base.rect(2 * (inner - mount_cham), 2 * (inner - mount_cham)).workplane(offset=mount_cham).rect(2 * inner, 2 * inner).loft()))
    part, m_pts = motor_seat(part, plate_t)
    part = countersink_top(part, m_pts, motor_bolt + hole_comp, 6.4, bolt_seat)
    part = part.cut(cq.Workplane("XY", origin=(0, 0, bolt_seat)).pushPoints(m_pts).circle(3.3).extrude(plate_t))
    # Slot for the 1.5 mm hex key: the pulley grub screw sits 9.5 mm from the motor face.
    part = part.cut(pad(20.0, 6.0, mount_rim, xy=(edge * math.sqrt(2) - 10.0, 0), z=6.5).rotate((0, 0, 0), (0, 0, 1), 225))
    # Screwdriver wells: 4 mm wood screws sit 6 mm above the board, reached from the front.
    for x, y in cols:
        well = disk(8.6, h - 8.0).union(cq.Workplane(cq.Solid.makeCone(4.3, 2.2, 2.1, (x * 0, 0, h - 8.0))))
        part = part.cut(well.translate((x, y, -eps))).cut(disk(4.4, h + 1).translate((x, y, 0)))
    return part


def motor_fit_gauge():
    """The motor seat of the bracket as a 3 mm plate with the outline of the motor. Print it first."""
    part = pad(42.3, 42.3, 3.0, 3.0)
    part, m_pts = motor_seat(part, 3.0)
    return holes(part, m_pts, motor_bolt + hole_comp, 3.0)


def chassis():
    """Carriage deck: bearing post with two pen channels, PTFE dimples, ballast, servo cradle, lead tower."""
    body = disk(deck_d, deck_t).edges("<Z").chamfer(0.7)
    dimples = cq.Workplane("XY", origin=(0, 0, -eps)).pushPoints(ptfe_pads).circle(1.0).extrude(0.5 + eps)
    body = body.cut(dimples)
    floor, stack = deck_t - ballast_sink, washer_n * washer_t
    for x, y in ballast_xy:
        body = body.cut(disk(washer_od + 0.6, ballast_sink + 1, floor).translate((x, y, 0)))
    for x, y in ballast_xy:  # centring pin, M3 x 8 with a wide washer on top
        body = body.union(disk(washer_id - 0.4, stack - 0.2, floor).translate((x, y, 0)))
    body = holes(body, ballast_xy, 2.7, stack - 1.0, floor + 0.8)
    body = body.union(disk(shoulder_d, shoulder_h + ballast_sink, floor)).union(disk(journal, post_h, deck_t))
    top = deck_t + post_h
    body = holes(body, [(0, holder_screw_y), (0, -holder_screw_y)], 2.7, 14.0, top - 14.0)
    for side in (-1, 1):
        body = body.cut(along_pen(disk(pen_channel, 60.0, -10.0), side, skid))
    x, y = pedestal_xy
    w, d = pedestal_size
    cradle = pad(w, d, seat_h, 2.0, pedestal_xy, deck_t)
    # Light window with a 45 deg roof, then zip-tie channels under the servo body.
    z0, z1, half = deck_t + 6.0, deck_t + seat_h - 20.0, 7.0
    window = cq.Workplane("XZ", origin=(x, y + d, 0)).polyline(
        [(-half, z0), (half, z0), (half, z1), (0, z1 + half), (-half, z1)]).close().extrude(2 * d)
    cradle = cradle.cut(window)
    for sign in (-1, 1):
        cradle = cradle.cut(pad(w + 2, strap_w, strap_h, xy=(x, y + sign * strap_spacing / 2), z=deck_t + seat_h - 6.0))
    x, y = tower_xy
    tower = cq.Workplane("XY", origin=(x, y, deck_t)).circle(tower_base / 2).workplane(
        offset=tower_h - deck_t).circle(tower_top / 2).loft()
    for z in (tower_h - 5.0, tower_h - 12.0, 26.0):  # zip-tie slots for the lead
        tower = tower.cut(pad(tower_base + 2, 3.2, 2.2, xy=(x, y), z=z - 1.1))
    return body.union(cradle).union(tower)


def swivel():
    """Coaxial bearing arm with U-turn loop cavity + transverse M3 pinch bolt (zero belt slip).
    Flip the upper copy so both GT2 belt centerlines sit strictly coplanar at Z = belt_z.
    """
    ring = disk(arm_od, race)
    neck = pad(jaw_end - 27.0, jaw_w, race, 2.0, ((jaw_end + 27.0) / 2, 0.0))
    jaws = pad(jaw_end - 31.0, jaw_w, jaw_h, 2.0, ((jaw_end + 31.0) / 2, 0.0))
    part = holes(ring.union(neck).union(jaws), [(0, 0)], seat, race)
    # Live belt pitch line runs along Y=0; return meshed tail sits on +Y side inside 2.1 mm slot.
    slot_y = 0.35
    part = part.cut(pad(jaw_end, slit, jaw_h + 2, xy=(loop_x + jaw_end / 2, slot_y), z=-1.0))
    # Rounded Ø5.6 mm U-turn cavity lets GT2 belt fold 180° onto itself with meshed teeth.
    part = holes(part, [(loop_x, slot_y)], loop_d, jaw_h)
    # Transverse M3 pinch hole below belt zone (Z_local=3.0 mm) + hex nut pocket on -Y face.
    # Note: Workplane("XZ") normal points along -Y, so negative extrude travels in +Y.
    pinch = (
        cq.Workplane("XZ", origin=(pinch_x, 0.0, pinch_z))
        .circle(pinch_d / 2)
        .extrude(jaw_w / 2 + 1.0, both=True)
    )
    nut_trap = (
        cq.Workplane("XZ", origin=(pinch_x, -jaw_w / 2 - eps, pinch_z))
        .polygon(6, 6.4)
        .extrude(-(2.6 + eps))
    )
    return part.cut(pinch).cut(nut_trap)


def spacer():
    return holes(disk(shoulder_d, gap), [(0, 0)], bearing_id + 0.25, gap)


def vholder():
    """V-shaped pen holder, two M3 screws into the bearing post. Origin = top of the post."""
    base = cq.Workplane(cq.Solid.makeCone(shoulder_d / 2, shoulder_d / 2 + 2.0, 2.0)).union(
        disk(shoulder_d + 4.0, holder_t - 2.0, 2.0))
    start, big = 26.0, pad(120.0, 120.0, 60.0)
    for side in (-1, 1):
        tube = disk(tube_od, sleeve_seat - start, start)
        for x, y in ears(side):
            web = pad(6.0, 25.0, sleeve_seat - start, z=start).rotate((0, 0, 0), (0, 0, 1), -side * ear_turn)
            tube = tube.union(disk(boss_od, sleeve_seat - start, start).translate((x, y, 0))).union(web)
        base = base.union(along_pen(tube, side, post_top).intersect(big))
    for side in (-1, 1):
        cut = disk(socket, 60.0)
        for x, y in ears(side):
            cut = cut.union(disk(2.7, 11.0, sleeve_seat - 10.5).translate((x, y, 0)))
        base = base.cut(along_pen(cut, side, post_top))
    pts = [(0, holder_screw_y), (0, -holder_screw_y)]
    base = holes(base, pts, 3.4, 40.0)
    return holes(base, pts, 7.0, 40.0, holder_t)  # screwdriver room


def sleeve(barrel_d=barrel):
    """Zero-play pen guide: V-lands (+Y in print pose) and a sprung tongue (-Y). Flange on the bed."""
    top = flange + liner_l
    part = disk(tube_od, flange).union(pad(return_pitch + 7.5, 9.0, flange, 3.0)).union(disk(liner_od, liner_l, flange))
    part = holes(part, [(-return_pitch / 2, 0.0), (return_pitch / 2, 0.0)], 3.4, flange)
    bore_r = (barrel_d + bore_relief) / 2
    part = holes(part, [(0, 0)], 2 * bore_r, top)
    for deg in (45, 135):
        r0 = barrel_d / 2 + land_off
        land = cq.Workplane("XY").box(bore_r + 0.6 - r0, land_w, top, centered=(False, True, False))
        part = part.union(land.translate((r0, 0, 0)).rotate((0, 0, 0), (0, 0, 1), deg))
    z0 = top - tongue_l
    for sign in (-1, 1):
        slit_x = sign * (tongue_w + tongue_gap) / 2
        part = part.cut(pad(tongue_gap, 5.0, tongue_l + 1, xy=(slit_x, -6.2), z=z0))
    shave = disk(2 * liner_od, tongue_l + 1, z0).cut(disk(2 * tongue_r, tongue_l + 3, z0 - 1))
    part = part.cut(shave.intersect(pad(tongue_w + 0.2, 6.0, tongue_l + 2, xy=(0, -8.0), z=z0)))
    bite_r = barrel_d / 2 - tongue_bite
    nub = pad(3.0, bore_r + 0.4 - bite_r, 5.0, xy=(0, -(bore_r + 0.4 + bite_r) / 2), z=top - nub_end - 2.5)
    return part.union(nub.edges("|X and >Y").chamfer(0.5))


def collar(barrel_d=barrel):
    """Split pen collar: the M3x16 pinch bolt grips the barrel, the rocker pin lifts the rim."""
    part = holes(disk(collar_d, collar_h), [(0, 0)], barrel_d + 0.20, collar_h)
    part = part.cut(pad(collar_slit, collar_d, collar_h + 2, xy=(0, collar_d / 2), z=-1))
    z = collar_h / 2
    # XZ workplanes face -Y; YZ workplanes face +X.
    bolt = cq.Workplane("YZ", origin=(-20, collar_bolt_y, z)).circle(1.7).extrude(40)
    head = cq.Workplane("YZ", origin=(7.0, collar_bolt_y, z)).circle(3.2).extrude(12)
    nut = cq.Workplane("YZ", origin=(-19.0, collar_bolt_y, z)).polygon(6, 6.5).extrude(12.5)
    part = part.cut(bolt).cut(head).cut(nut)
    return holes(part, [(-return_pitch / 2, 0.0), (return_pitch / 2, 0.0)], cord_d, collar_h)


def rocker():
    """Two-ended lifter for the double servo horn. Pins (+Z here) reach under the pen collars."""
    part = pad(2 * rocker_r + 10.0, 10.0, rocker_t, 3.0).union(disk(18.0, rocker_t))
    part = part.cut(pad(35.0, 6.4, 1.8, 2.0, z=-eps)).cut(disk(7.4, 3.2, -eps)).cut(disk(5.6, rocker_t + 1, -eps))
    for sign in (-1, 1):  # two small screws from the servo bag hold the horn
        part = part.cut(pad(7.0, 1.5, rocker_t + 1, xy=(sign * 11.5, 0), z=-eps))
        pin = disk(rocker_pin_d, rocker_pin_l, rocker_t).union(
            cq.Workplane(cq.Solid.makeCone(4.5, rocker_pin_d / 2, 2.0, (0, 0, rocker_t))))
        part = part.union(pin.translate((sign * rocker_r, 0, 0)))
    return part


def dock():
    """Index dock. Origin = pen axis when the deck is seated; bumps touch the Ø116 rim at +/-45 deg."""
    ring = disk(2 * dock_r_out, dock_t).cut(disk(2 * dock_r_in, dock_t + 2, -1))
    a = math.radians(dock_half)
    far = 200.0
    wedge = cq.Workplane("XY").polyline([(0, 0), (-far * math.sin(a), -far * math.cos(a)),
                                         (far * math.sin(a), -far * math.cos(a))]).close().extrude(dock_t)
    part = ring.intersect(wedge)
    r = deck_d / 2 + bump_r
    for sign in (-1, 1):
        x = sign * r * math.sin(math.pi / 4)
        part = part.union(disk(2 * bump_r, dock_t).translate((x, -r * math.cos(math.pi / 4), 0)))
    mid = (dock_r_in + dock_r_out) / 2 + 0.5
    pts = [(mid * math.sin(math.radians(d)), -mid * math.cos(math.radians(d))) for d in (-28, 0, 28)]
    return countersink_top(part, pts, 4.4, 8.6, dock_t)


def mast():
    """Servo-lead mast. Printed on its side; the foot screws flat to the board face."""
    t = 5.0
    prof = [(0, 0), (mast_foot, 0), (mast_foot, t), (mast_bar + 20, t), (mast_bar, 48.0),
            (mast_bar, mast_reach), (0, mast_reach)]
    part = cq.Workplane("XY").polyline(prof).close().extrude(mast_w)
    part = part.cut(cq.Workplane("XY").polyline([(mast_bar, t), (mast_bar + 13, t), (mast_bar, 36.0)]).close().extrude(mast_w))
    for x in (mast_foot - 8.0, mast_foot - 24.0):
        part = part.cut(cq.Workplane("XZ", origin=(x, -1, mast_w / 2)).circle(2.2).extrude(-(t + 2)))
    for y in (mast_reach - 6.0, mast_reach - 16.0, 110.0, 70.0):
        part = part.cut(pad(mast_bar + 2, 3.6, 2.4, xy=(mast_bar / 2, y), z=mast_w / 2 - 1.2))
    return part


def sled():
    """Counterweight carrier for 40 × 40 mm PVC cable trunking (36 × 36 mm clear interior)."""
    body = countersink_bottom(pad(sled_w, sled_h, sled_t, 4.0), [(0.0, sled_bolt_y)], m6, csink, sled_t)
    land = belt_z - 3.5 - pvc_wall - sled_t
    boss = disk(15.0, land, sled_t).union(disk(9.0, land + 7.5, sled_t))
    body = body.union(boss.translate((0.0, 15.0, 0.0)))
    body = countersink_bottom(body, [(0.0, 15.0)], 4.5, 9.0, sled_t + land + 7.5)
    return body


def uno_tray():
    """Tray for Arduino Uno R3 + CNC Shield V3 + 5 V converter, on the board front at the upper right."""
    base = pad(tray_w, tray_h, tray_t, 4.0)
    # Four corner wood screws.
    mount_ears = [(-tray_w / 2 + 6, -tray_h / 2 + 6), (tray_w / 2 - 6, -tray_h / 2 + 6),
                  (-tray_w / 2 + 6, tray_h / 2 - 6), (tray_w / 2 - 6, tray_h / 2 - 6)]
    base = holes(base, mount_ears, 4.2, tray_t)
    # Uno in the upper-left bay with its USB socket facing the tray edge.
    ox, oy = -tray_w / 2 + 8.0, -uno_h / 2 + uno_dy
    pts = [(ox + x, oy + y) for x, y in uno_holes]
    for x, y in pts:
        base = base.union(disk(7.0, standoff_h, tray_t).translate((x, y, 0.0)))
    base = holes(base, pts, 2.8, tray_t + standoff_h)  # M3 self-tap / screw-through standoffs
    # Right bay: zip-tie slots either side of the LM2596S + display module.
    bx, by = buck_xy
    for x in (bx - buck_size[0] / 2 - 2.5, bx + buck_size[0] / 2 + 2.5):
        for y in (by - 20.0, by + 20.0):
            base = base.cut(pad(2.6, 4.5, tray_t + 2.0, xy=(x, y), z=-1.0))
    # Lower strip: zip-tie slots for two WAGO 221-413 (12 V + and GND splitters).
    for cx in wago_x:
        for x in (cx - 11.5, cx + 11.5):
            base = base.cut(pad(2.6, 4.5, tray_t + 2.0, xy=(x, wago_y), z=-1.0))
    return base


# EXPORT
def export_all(barrel_d=barrel):
    OUT.mkdir(exist_ok=True)
    builders = [
        ("mount", mount),
        ("chassis", chassis),
        ("swivel", swivel),
        ("spacer", spacer),
        ("vholder", vholder),
        ("rocker", rocker),
        ("sleeve", lambda: sleeve(barrel_d)),
        ("collar", lambda: collar(barrel_d)),
        ("sled", sled),
        ("uno_tray", uno_tray),
        ("dock", dock),
        ("mast", mast),
    ]
    GAUGE.mkdir(exist_ok=True)
    for name, fn in [*builders, ("motor_fit_gauge", motor_fit_gauge)]:
        model = fn()
        assert len(model.solids().vals()) == 1 and model.val().isValid(), name
        target = (GAUGE if name == "motor_fit_gauge" else OUT) / (name + ".stl")
        cq.exporters.export(model, str(target), tolerance=0.01, angularTolerance=0.1)
        mesh = trimesh.load(str(target), force="mesh")
        assert mesh.is_volume and mesh.body_count == 1 and abs(mesh.bounds[0, 2]) < 0.01, target
        print(f"{target.name:14s} {mesh.extents.round(2)}  {mesh.volume / 1000:.2f} cm³")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--barrel", type=float, default=barrel, help="Pen barrel OD in mm (default 10.0)")
    ap.add_argument("--hole-comp", type=float, default=hole_comp, help="mm added to the motor seat holes, found with motor_fit_gauge.stl")
    args = ap.parse_args()
    hole_comp = args.hole_comp
    export_all(args.barrel)
