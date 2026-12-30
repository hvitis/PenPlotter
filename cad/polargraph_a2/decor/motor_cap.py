"""Decorative motor cap for the Polargraph A2 (two needed, same part left and right). Looks only.

It slides over the back of the motor and rests on the bracket plate, so it never reaches the belt side.
The rosette and the arches are cut right through: they let the warm air out. Print it face down, PETG, no supports.
Local frame: Z = 0 on the bracket plate, motor axis at the origin, cable notch towards +X.
"""
import math
from pathlib import Path

import cadquery as cq

MOTOR, MOTOR_L = 42.3, 40.0        # NEMA 17 body of the 17HM15-0904S
BORE, WALL_R, FOOT_R = 30.2, 32.6, 34.0
TOP, ROOF = 47.0, 3.4              # leaves 3.6 mm of air above the motor
FIT = 0.10                         # rib to motor, per side
NOTCH = 15.0                       # for the motor plug and its four leads
ARCHES = 16


def cutter(points, depth):
    return cq.Workplane("XY").polyline(points).close().extrude(depth)


def cap():
    # Turned profile: foot bead, plain wall, cornice, bevelled crown. All overhangs are 45 deg or less, printed face down.
    body = cq.Workplane("XZ").polyline([
        (0, 0), (FOOT_R, 0), (FOOT_R, 2.4), (WALL_R - .6, 3.8), (WALL_R - .6, 37.6), (FOOT_R, 39.6), (FOOT_R, 42.4),
        (WALL_R - 1.0, 44.4), (WALL_R - 1.0, 45.0), (WALL_R - 3.0, TOP), (0, TOP)]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    body = body.cut(cq.Workplane("XY").circle(BORE).extrude(TOP - ROOF))
    # Three ribs guide the cap on the motor flats; the cable side stays open.
    for a in (90, 180, 270):
        x0 = MOTOR / 2 + FIT
        rib = cq.Workplane("XZ").polyline([(x0 + 1.2, 0), (BORE + .8, 0), (BORE + .8, TOP - ROOF + .1), (x0, TOP - ROOF + .1), (x0, 3)]
                                          ).close().extrude(2.0, both=True)
        body = body.union(rib.rotate((0, 0, 0), (0, 0, 1), a))
    # Arcade: pointed arches through the wall, on both ends so that they print without supports.
    arch = cq.Workplane("YZ", origin=(BORE - 2, 0, 0)).polyline(
        [(-2.7, 10.5), (0, 7.0), (2.7, 10.5), (2.7, 29.5), (0, 34.5), (-2.7, 29.5)]).close().extrude(8)
    for k in range(ARCHES):
        a = (k + .5) * 360 / ARCHES
        if min(a, 360 - a) > 30:
            body = body.cut(arch.rotate((0, 0, 0), (0, 0, 1), a))
    # Dentils around the cornice.
    for k in range(32):
        a = math.radians((k + .5) * 360 / 32)
        body = body.cut(cq.Workplane("XY", origin=((FOOT_R + .5) * math.cos(a), (FOOT_R + .5) * math.sin(a), 37)).circle(1.35).extrude(7))
    # Rosette: eight petals and eight pearls pierced, rings and leaf veins engraved.
    petal = cq.Workplane("XY", origin=(0, 0, TOP - ROOF - 1)).moveTo(7.6, 0).threePointArc((14.5, 3.5), (21.6, 0)).threePointArc(
        (14.5, -3.5), (7.6, 0)).close().extrude(ROOF + 2)
    halo = cq.Workplane("XY", origin=(0, 0, TOP - .7)).moveTo(6.2, 0).threePointArc((14.5, 4.75), (24.2, 0)).threePointArc(
        (14.5, -4.75), (6.2, 0)).close().extrude(2)
    core = cq.Workplane("XY", origin=(0, 0, TOP - .7)).moveTo(6.9, 0).threePointArc((14.5, 4.1), (22.9, 0)).threePointArc(
        (14.5, -4.1), (6.9, 0)).close().extrude(2)
    pearl = cq.Workplane("XY", origin=(23.2, 0, TOP - ROOF - 1)).circle(1.5).extrude(ROOF + 2)
    for k in range(8):
        a = k * 45
        body = body.cut(halo.cut(core).rotate((0, 0, 0), (0, 0, 1), a)).cut(petal.rotate((0, 0, 0), (0, 0, 1), a))
        body = body.cut(pearl.rotate((0, 0, 0), (0, 0, 1), a + 22.5))
    for r0, r1 in ((26.4, 27.4), (3.6, 4.5)):
        body = body.cut(cq.Workplane("XY", origin=(0, 0, TOP - .7)).circle(r1).circle(r0).extrude(2))
    body = body.cut(cq.Workplane("XY", origin=(0, 0, TOP - ROOF - 1)).circle(1.6).extrude(ROOF + 2))
    # Cable notch, open at the foot so the cap goes on with the motor connected.
    h = 34.8
    notch = cq.Workplane("YZ", origin=(BORE - 8, 0, 0)).moveTo(-NOTCH / 2, -1).lineTo(NOTCH / 2, -1).lineTo(NOTCH / 2, h).threePointArc(
        (0, h + NOTCH / 2), (-NOTCH / 2, h)).close().extrude(20)
    return body.cut(notch)


if __name__ == "__main__":
    model = cap()
    assert len(model.solids().vals()) == 1 and model.val().isValid()
    out = Path(__file__).with_name("motor_cap.stl")
    printable = model.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, TOP))  # rosette on the bed
    cq.exporters.export(printable, str(out), tolerance=0.01, angularTolerance=0.1)
    box = model.val().BoundingBox()
    print(f"{out.name}  {box.xlen:.1f} x {box.ylen:.1f} x {box.zlen:.1f} mm  {model.val().Volume() / 1000:.1f} cm3  {model.val().Volume() / 1000 * 1.27:.0f} g PETG solid")
