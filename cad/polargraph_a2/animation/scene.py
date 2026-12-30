"""Build, render and export the Polargraph A2 scene (Blender 5.x, headless).

blender -b -P scene.py -- --still 7.0 out.png          one frame at film time 7.0 s
blender -b -P scene.py -- --frames 0 500 outdir        PNG frames + label positions (JSON lines)
blender -b -P scene.py -- --export ../../../assets/polargraph3d
"""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig  # noqa: E402

FPS = 24
U = 0.01  # Blender units per mm
LIGHT = 9.5  # key light, W per squared unit of distance
STL = HERE.parent / "stl"

# name: (sRGB hex, roughness, metallic)
MATS = {
    "mdf": ("#d9ba8e", .60, 0), "mdf_edge": ("#a67c4e", .66, 0), "pine": ("#c99c67", .58, 0),
    "frame_wood_h": ("#b07f4b", .46, 0), "frame_wood_v": ("#b07f4b", .46, 0),
    "wall": ("#f2ece1", .94, 0), "tape": ("#f3ecde", .84, 0), "brass": ("#b89558", .36, .65),
    "petg_blue": ("#9c8469", .48, 0), "petg_teal": ("#6b5745", .46, 0), "petg_gold": ("#b89262", .40, 0), "petg_white": ("#efe9de", .46, 0),
    "petg_ink": ("#2e2620", .48, 0), "cap": ("#7a4a26", .42, 0), "steel": ("#c4c8cb", .36, .75), "alu": ("#d3d5d7", .38, .7), "dark": ("#221d1a", .48, 0),
    "black": ("#171412", .52, 0), "rubber": ("#2b2420", .65, 0), "ptfe": ("#f5f1e9", .52, 0), "pcb_uno": ("#1b5c63", .42, 0),
    "pcb_red": ("#962d2f", .42, 0), "pcb_black": ("#221f22", .38, 0), "pcb_blue": ("#243d6e", .42, 0), "gold": ("#cfa149", .32, 1),
    "chip": ("#1c1918", .52, 0), "usb": ("#c1c4c7", .32, 1), "term_blue": ("#2a5896", .42, 0), "term_green": ("#2d7a4c", .42, 0),
    "wago": ("#cfc9c0", .34, 0), "wago_lever": ("#d96e28", .42, 0), "servo_blue": ("#335475", .38, 0), "horn": ("#f2ede4", .46, 0),
    "paper": ("#fdfaf4", .88, 0), "surround": ("#ebe3d4", .92, 0), "ink": ("#191512", .55, 0), "pvc": ("#a88d6e", .48, 0),
    "silk": ("#f4efe6", .62, 0), "jumper": ("#d9ae38", .46, 0), "digit": ("#f05a28", .4, 0), "foam": ("#3e3127", .9, 0),
    "ink2": ("#a15b2d", .55, 0), "pen2": ("#b06b39", .36, 0), "pen": ("#efeae0", .32, 0), "pen_tip": ("#a8a49e", .32, 1),
}
_mats = {}


def lin(hexcol):
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


def _wood_nodes(nt, bsdf, c_light, c_mid, c_dark, scale, wave_scale, rough, bump_strength, direction="X", distortion=2.6):
    """Build fine, realistic birch/oak wood grain shader."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.52
    noise.inputs["Distortion"].default_value = 0.35
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = direction
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = wave_scale
    wave.inputs["Distortion"].default_value = distortion
    wave.inputs["Detail"].default_value = 4.0
    wave.inputs["Detail Scale"].default_value = 1.6
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs["Factor"].default_value = 0.72 if "frame" not in c_dark else 0.55
    nt.links.new(wave.outputs["Fac"], mix_f.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix_f.inputs["B"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position = 0.14
    els[0].color = (*lin(c_dark), 1)
    e_mid = ramp.color_ramp.elements.new(0.50)
    e_mid.color = (*lin(c_mid), 1)
    els[-1].position = 0.90
    els[-1].color = (*lin(c_light), 1)
    nt.links.new(mix_f.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = max(0.32, rough - 0.08)
    mr.inputs["To Max"].default_value = min(0.92, rough + 0.08)
    nt.links.new(mix_f.outputs["Result"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(mix_f.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def mat(name):
    if name not in _mats:
        col, rough, metal = MATS.get(name, (name, .45, 0))
        m = bpy.data.materials.new(name.strip("#"))
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*lin(col), 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if name == "mdf":
            _wood_nodes(nt, b, "#e2c79f", "#d7b689", "#c29b6c", (0.0022, 0.00042, 0.002), 1.15, 0.60, 0.025, "X", 8.5)
        elif name == "frame_wood_h":
            _wood_nodes(nt, b, "#c79964", "#b2804a", "#926539", (0.0006, 0.0055, 0.004), 2.1, 0.45, 0.045, "Y", 4.5)
        elif name == "frame_wood_v":
            _wood_nodes(nt, b, "#c79964", "#b2804a", "#926539", (0.0055, 0.0006, 0.004), 2.1, 0.45, 0.045, "X", 4.5)
        elif name == "pine":
            _wood_nodes(nt, b, "#d6b07f", "#c29864", "#9d7344", (0.0022, 0.0045, 0.0025), 3.2, 0.56, 0.04, "Y", 2.2)
        elif name == "wall":
            tc = nt.nodes.new("ShaderNodeTexCoord")
            ns = nt.nodes.new("ShaderNodeTexNoise")
            ns.inputs["Scale"].default_value = 0.004
            ns.inputs["Detail"].default_value = 5.0
            nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
            rp = nt.nodes.new("ShaderNodeValToRGB")
            rp.color_ramp.elements[0].color = (*lin("#f0e9dd"), 1)
            rp.color_ramp.elements[1].color = (*lin("#f8f3eb"), 1)
            nt.links.new(ns.outputs["Fac"], rp.inputs["Fac"])
            nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.022
            bump.inputs["Distance"].default_value = 0.003
            nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        elif name == "digit":
            b.inputs["Emission Color"].default_value = (*lin(col), 1)
            b.inputs["Emission Strength"].default_value = 3
        _mats[name] = m
    return _mats[name]


class Part:
    """Mesh builder in mm; each primitive gets a material and a small bevel."""

    def __init__(self, name):
        self.name, self.bm, self.slots = name, bmesh.new(), []
        self.frame = Matrix.Identity(4)

    def _slot(self, m):
        if m not in self.slots:
            self.slots.append(m)
        return self.slots.index(m)

    def _finish(self, geom_verts, m, xf, bevel, smooth=False):
        bm = self.bm
        faces = {f for v in geom_verts for f in v.link_faces}
        for f in faces:
            f.material_index = self._slot(m)
            f.smooth = smooth and len(f.verts) == 4
        if bevel:
            edges = [e for e in {e for v in geom_verts for e in v.link_edges} if e.calc_face_angle(0) > 0.9]
            res = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", profile=.5, material=-1)
            geom_verts = list({v for v in geom_verts if v.is_valid} | set(res["verts"]))
        bmesh.ops.transform(bm, matrix=self.frame @ xf, verts=geom_verts)

    def box(self, size, at, m, bevel=.3, rot=None):
        """at = centre in X/Y, bottom in Z."""
        r = bmesh.ops.create_cube(self.bm, size=1)
        bmesh.ops.scale(self.bm, vec=size, verts=r["verts"])
        xf = Matrix.Translation((at[0], at[1], at[2] + size[2] / 2)) @ (rot or Matrix.Identity(4))
        self._finish(r["verts"], m, xf, min(bevel, min(size) * .3))
        return self

    def cyl(self, d, h, at, m, d2=None, axis="Z", seg=32, bevel=0):
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=d / 2, radius2=(d if d2 is None else d2) / 2, depth=h)
        rot = {"Z": Matrix.Identity(4), "X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(-math.pi / 2, 4, "X")}[axis]
        self._finish(r["verts"], m, Matrix.Translation(at) @ rot @ Matrix.Translation((0, 0, h / 2)), bevel, smooth=True)
        return self

    def ring(self, od, bore, h, at, m, seg=48):
        bm, vs = self.bm, []
        for i in range(seg):
            a = math.tau * i / seg
            vs.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in ((bore / 2, 0), (od / 2, 0), (od / 2, h), (bore / 2, h))])
        for i in range(seg):
            p, q = vs[i], vs[(i + 1) % seg]
            for k in range(4):
                bm.faces.new((p[k], q[k], q[(k + 1) % 4], p[(k + 1) % 4]))
        self._finish([v for c in vs for v in c], m, Matrix.Translation(at), 0)
        return self

    def prism(self, outline, h, at, m, rot=None):
        bm = self.bm
        lo, hi = [[bm.verts.new((x, y, z)) for x, y in outline] for z in (0, h)]
        bm.faces.new(lo[::-1])
        bm.faces.new(hi)
        n = len(outline)
        for i in range(n):
            bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
        self._finish(lo + hi, m, Matrix.Translation(at) @ (rot or Matrix.Identity(4)), 0)
        return self

    def _merge(self, me):
        """Append a mesh and return its new vertices (bmesh reuses freed slots, so index order lies)."""
        old = set(self.bm.verts)
        self.bm.from_mesh(me)
        return [v for v in self.bm.verts if v not in old]

    def stl(self, name, m, xf=Matrix.Identity(4)):
        bpy.ops.wm.stl_import(filepath=str(STL / f"{name}.stl"))
        ob = bpy.context.selected_objects[0]
        tmp = bmesh.new()
        tmp.from_mesh(ob.data)
        bmesh.ops.remove_doubles(tmp, verts=tmp.verts, dist=1e-4)
        bmesh.ops.dissolve_limit(tmp, angle_limit=math.radians(.5), verts=tmp.verts, edges=tmp.edges)
        me = bpy.data.meshes.new("t")
        tmp.to_mesh(me)
        vs = self._merge(me)
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = self._slot(m)
        bmesh.ops.transform(self.bm, matrix=self.frame @ xf, verts=vs)
        bpy.data.objects.remove(ob)
        return self

    def text(self, body, size, at, m="silk", rot=0.0, flip=False):
        cu = bpy.data.curves.new("txt", "FONT")
        cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y, cu.resolution_u = body, size, .06, "CENTER", "CENTER", 2
        ob = bpy.data.objects.new("txt", cu)
        me = bpy.data.meshes.new_from_object(ob)
        vs = self._merge(me)
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = self._slot(m)
        bmesh.ops.transform(self.bm, matrix=self.frame @ Matrix.Translation(at) @ Matrix.Rotation(rot, 4, "Z"), verts=vs)
        bpy.data.objects.remove(ob)
        return self

    def done(self, smooth_angle=30):
        me = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        for f in self.bm.faces:
            f.smooth = True
        self.bm.to_mesh(me)
        self.bm.free()
        for s in self.slots:
            me.materials.append(mat(s))
        me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = ROOT
        return ob


T = lambda x, y, z=0: Matrix.Translation((x, y, z))  # noqa: E731
RX, RY, RZ = (lambda d, ax=ax: Matrix.Rotation(math.radians(d), 4, ax) for ax in "XYZ")
TRAY = T(rig.TRAY_X, rig.TRAY_Y)
OB = {}


def add(name, build, frame=None):
    p = Part(name)
    if frame is not None:
        p.frame = frame
    build(p)
    OB[name] = p.done()


def screw(p, x, y, z, d=3.0, head=5.8, length=8.0):
    """Countersunk screw, head top at z, pointing down -Z."""
    p.cyl(head, (head - d) / 2, (x, y, z - (head - d) / 2), "steel", d2=head, seg=24)
    p.cyl(d, length, (x, y, z - length), "steel", seg=16)
    p.cyl(d * .62, .12, (x, y, z), "dark", seg=6)


def build_static():
    add("board", lambda p: p.box((rig.BOARD_W, rig.BOARD_H, rig.BOARD_T), (0, 0, -rig.BOARD_T), "mdf", .6))

    # Decorative frame, separate from the plotter: four mitred slats around the board, see rig.TRIM.
    def b_frame(p):
        k, z0 = rig.TRIM, -rig.BOARD_T
        w, z1 = k["w"], z0 + k["t"]
        iw, ih = rig.BOARD_W / 2 + k["gap"], rig.BOARD_H / 2 + k["gap"]
        # Slat section: distance outward from the opening, height. The front edges are eased.
        section = [(0, z0), (0, z1 - 2), (2, z1), (w - 4, z1), (w, z1 - 4), (w, z0)]
        corners = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        n = len(section)
        rings = [[p.bm.verts.new((sx * (iw + u), sy * (ih + u), z)) for u, z in section] for sx, sy in corners]
        for i, a in enumerate(rings):
            b = rings[(i + 1) % 4]
            for j in range(n):
                f = p.bm.faces.new((a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]))
                f.material_index = p._slot("frame_wood_v" if i % 2 else "frame_wood_h")
        bmesh.ops.recalc_face_normals(p.bm, faces=p.bm.faces)
    add("frame", b_frame)

    def b_slot(p):
        x0, x1 = rig.TRIM["slot"]
        y0, d = rig.BOARD_H / 2 + rig.TRIM["gap"], rig.TRIM["slot_d"]
        r = 5.0
        arc = [(r * math.sin(t * math.pi / 12), r * math.cos(t * math.pi / 12)) for t in range(7)]
        top = y0 + d
        p.prism([(x0, y0 - 5), (x1, y0 - 5)] + [(x1 - r + u, top - r + v) for u, v in arc[::-1]]
                + [(x0 + r - u, top - r + v) for u, v in arc], 60, (0, 0, -40), "frame_wood_h")
    add("slot", b_slot)
    ob, cutter = OB["frame"], OB.pop("slot")
    mod = ob.modifiers.new("slot", "BOOLEAN")
    mod.operation, mod.object, mod.solver = "DIFFERENCE", cutter, "EXACT"
    bpy.context.view_layer.update()
    cut = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = cut
    bpy.data.objects.remove(cutter)

    # Flat steel plates behind the slats: one screw in the slat, one short screw in the back of the board.
    def b_plates(p):
        for a, b, upright in rig.TRIM["plates"]:
            x, y = (a * (rig.BOARD_W / 2 + 10), b) if upright else (a, b * (rig.BOARD_H / 2 + 10))
            p.box((60, 16, 2) if upright else (16, 60, 2), (x, y, -rig.BOARD_T - 2), "steel", 0)
    add("frame_plates", b_plates)

    for side, s in (("l", -1), ("r", 1)):
        x, y = s * rig.MOTOR_X, rig.MOTOR_Y
        # The bracket is printed face down and turned over about its diagonal; the left one is turned 90 deg more.
        over = RZ(0 if s > 0 else 90) @ Matrix.Rotation(math.pi, 4, Vector((1, 1, 0)).normalized())
        face = T(x, y, rig.MOTOR_FACE) @ RY(180)  # motor frame: shaft along +Z of this frame, toward the board
        add(f"mount_{side}", lambda p: p.stl("mount", "petg_blue"), T(x, y, rig.MOTOR_FACE) @ over)

        def b_motor(p, s=s):
            p.box((42.3, 42.3, 8), (0, 0, -8), "alu", 3)
            p.box((41.6, 41.6, 24), (0, 0, -32), "dark", 3.2)
            p.box((42.3, 42.3, 8), (0, 0, -40), "alu", 3)
            p.cyl(22, 2, (0, 0, 0), "alu", bevel=.3)
            p.cyl(5, 22, (0, 0, 0), "steel", bevel=.3)
            p.box((5, 12, 5), (s * 22, 0, -38.5), "black", .4)
            p.box((26, .2, 13), (0, -21.0, -27), "silk", 0)
        add(f"motor_{side}", b_motor, face)

        # Ornamented cap, looks only: rests on the bracket plate, cable notch toward the board centre.
        flip = Matrix.Rotation(math.pi, 4, "X") @ T(0, 0, -47)  # the STL lies face down as printed
        add(f"cap_{side}", lambda p: p.stl("../decor/motor_cap", "cap"), T(x, y, rig.MOTOR_FACE) @ RZ(0 if s < 0 else 180) @ flip)

        def b_mscrews(p):
            for i in (-1, 1):
                for j in (-1, 1):
                    screw(p, i * 15.5, j * 15.5, 4, 3, 5.8, 8)
        add(f"motor_screws_{side}", b_mscrews, face)

        def b_pulley(p):
            z0 = 6.5
            p.cyl(16, 6.0, (0, 0, z0), "alu", seg=40, bevel=.3)
            p.cyl(3, 1.0, (7.4, 0, z0 + 3), "dark", axis="X", seg=12)
            teeth = []
            for i in range(20):
                for da, r in ((0, 6.1), (.28, 6.1), (.36, 5.35), (.86, 5.35), (.94, 6.1)):
                    a = math.tau * (i + da) / 20
                    teeth.append((r * math.cos(a), r * math.sin(a)))
            p.prism(teeth, 8.0, (0, 0, z0 + 6), "alu")
            p.cyl(17.6, .9, (0, 0, z0 + 5.6), "alu", seg=40)
            p.cyl(17.6, 1.1, (0, 0, z0 + 13.6), "alu", seg=40)
        add(f"pulley_{side}", b_pulley, face)

        def b_duct(p):
            p.box((40, rig.DUCT_L, 1.8), (0, 0, 0), "pvc")
            for e in (-1, 1):
                p.box((1.8, rig.DUCT_L, 37), (e * 19.1, 0, 0), "pvc")
            p.box((36, 8, 34), (0, 4 - rig.DUCT_L / 2, 2), "foam", 1)
        add(f"duct_{side}", b_duct, T(s * rig.LANE_X, rig.DUCT_Y))

        def b_lid(p):
            p.box((41.5, rig.DUCT_L, 1.6), (0, 0, 37.2), "pvc")
            for e in (-1, 1):
                p.box((1.2, rig.DUCT_L, 6), (e * 20.3, 0, 32), "pvc", .2)
        add(f"lid_{side}", b_lid, T(s * rig.LANE_X, rig.DUCT_Y))

        def b_sled(p):
            p.stl("sled", "petg_gold")
            for k in range(9):
                p.ring(30, 10.5, 2.4, (0, -8, 5 + k * 2.5), "steel", 40)
            p.cyl(6, 34, (0, -8, .5), "steel", seg=16)
            p.ring(16, 6.4, 1.2, (0, -8, 27.5), "steel", 28)
            p.cyl(10, 5, (0, -8, 28.7), "steel", seg=6)
            p.ring(12, 4.4, 1, (0, 15, 23.5), "steel", 24)
            p.cyl(4, 27, (0, 15, .5), "steel", seg=16)
        add(f"sled_{side}", b_sled)

    def b_wscrews(p):
        # 4 mm wood screws at the bottom of the screwdriver wells
        for s in (-1, 1):
            for i, j in ((1, 1), (-1, 1), (1, -1)):
                screw(p, s * (500 + i * 31), rig.MOTOR_Y + j * 31, 8, 4, 8, 18)
    add("mount_screws", b_wscrews)

    def b_surround(p):
        c = rig.paper(297, 210)
        for sz, at in (((754, 80, .3), (0, 250)), ((754, 80, .3), (0, -250)), ((80, 420, .3), (-337, 0)), ((80, 420, .3), (337, 0))):
            p.box(sz, (c[0] + at[0], c[1] + at[1], 0), "surround", 0)
    add("surround", b_surround)
    c = rig.paper(297, 210)
    add("sheet", lambda p: p.box((594, 420, .3), (c[0], c[1], 0), "paper", 0))

    # Subtle cream masking tape tabs holding the art paper at its four corners (inspired by gallery mount)
    def b_tape(p):
        tabs = [
            ((c[0] - 294, c[1] + 207, 0.32), (50, 12, 0.14), RZ(-42)),
            ((c[0] + 294, c[1] + 207, 0.32), (50, 12, 0.14), RZ(42)),
            ((c[0] - 294, c[1] - 207, 0.32), (50, 12, 0.14), RZ(42)),
            ((c[0] + 294, c[1] - 207, 0.32), (50, 12, 0.14), RZ(-42)),
        ]
        for at, sz, rot in tabs:
            p.box(sz, at, "tape", 0.04, rot=rot)
    add("tape", b_tape)

    def b_dock(p):
        p.stl("dock", "petg_gold")
        for d in (-28, 0, 28):
            a = math.radians(d)
            screw(p, 68 * math.sin(a), -68 * math.cos(a), 8, 4, 8, 16)
    dx, dy, _ = rig.paper(*rig.DOCK)
    add("dock", b_dock, T(dx, dy))
    add("catch", lambda p: [p.box((360, 12, 15), (s * 270, -427, 0), "foam", 2) for s in (-1, 1)])

    # mast: profile X runs to the right along the board, profile Y points out of the board
    mx, my = rig.MAST
    m = Matrix(((1, 0, 0, mx), (0, 0, -1, my + 8), (0, 1, 0, 0), (0, 0, 0, 1)))

    def b_mast(p):
        p.stl("mast", "petg_teal", m)
        for d in (8, 24):
            screw(p, mx + 60 - d, my, 7.6, 4, 8, 18)
    add("mast", b_mast)

    def b_ties(p):
        for z in (160, 150, 110, 70):
            p.box((10.5, 12, 2.6), (mx + 4.5, my - 5, z - 1.3), "black", .5)
    add("mast_ties", b_ties)

    def b_cleats(p):
        lean = math.radians(rig.LEAN)
        for t in (80, 840):
            y = rig.BOARD_H / 2 - t
            # The gap leaves room for the USB and 12 V leads behind the board.
            for x0, x1 in ((-400, 10), (90, 400)):
                far = [-(rig.BOARD_T + rig.GAP_TOP + (t + d) * math.tan(lean)) for d in (-22.5, 22.5)]
                pts = [(y + 22.5, -12), (y - 22.5, -12), (y - 22.5, far[1]), (y + 22.5, far[0])]
                rot = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
                p.prism(pts, x1 - x0, (x0, 0, 0), "pine", rot)
    add("cleats", b_cleats)

    def b_wall(p):
        p.box((4200, 3200, 20), (0, 0, -20), "wall", 0)
    top = rig.BOARD_H / 2
    add("wall", b_wall, T(0, top, -rig.BOARD_T - rig.GAP_TOP) @ RX(rig.LEAN) @ T(0, -top, 0))


def build_electronics():
    SX = lambda sx, sy, z: rig.shield(sx, sy, z)  # noqa: E731

    def b_tray(p):
        p.stl("uno_tray", "petg_teal")
        for i in (-1, 1):
            for j in (-1, 1):
                p.cyl(7.5, 2.2, (i * 74, j * 39, 3), "steel", seg=24, bevel=.4)
    add("tray", b_tray, TRAY)

    def b_uno(p):
        c = SX(34.3, 26.65, 7)
        p.box((68.6, 53.3, 1.6), c, "pcb_uno", .2)
        p.box((16.2, 12, 10.9), SX(1.9, 38.1, 8.6), "usb", .4)
        p.box((.4, 8.6, 7.4), SX(-6.3, 38.1, 10.4), "black", 0)
        p.box((14, 9, 11), SX(5, 7.6, 8.6), "black", .6)
        p.cyl(6.2, .4, SX(-2.4, 7.6, 14.2), "dark", axis="X", seg=20)
        p.box((35.5, 7.6, 4), SX(45, 16, 9.5), "chip", .3)
        for i in range(14):
            for e in (-1, 1):
                p.box((1, .5, 2.4), SX(30 + i * 2.35, 16 + e * 4.1, 8.4), "steel", 0)
        p.box((9, 9, 2), SX(21, 38, 8.6), "chip", .2)
        for x0, n, y in ((28, 8, 2.5), (50, 6, 2.5), (18.8, 10, 50.8), (45.7, 8, 50.8)):
            p.box((n * 2.54, 2.5, 8.5), SX(x0 + n * 1.27 - 1.27, y, 8.6), "black", .2)
        for x, y in ((13.97, 2.54), (66.04, 7.62), (66.04, 35.56), (15.24, 50.8)):
            p.cyl(5.5, 1.6, SX(x, y, 8.6), "steel", seg=20)
    add("uno", b_uno, TRAY)

    zt = 21.2

    def b_shield(p):
        p.box((68.6, 53.3, 1.6), SX(34.3, 26.65, 19.6), "pcb_red", .2)
        for n, y in ((8, 2.5), (6, 2.5), (10, 50.8), (8, 50.8)):
            pass
        for x0, n, y in ((28, 8, 2.5), (50, 6, 2.5), (18.8, 10, 50.8), (45.7, 8, 50.8)):
            p.box((n * 2.54, 2.5, 2.5), SX(x0 + n * 1.27 - 1.27, y, 17.1), "black", .1)
        for (cx, cy), nm in zip(((26, 38), (48, 38), (26, 14.5), (48, 14.5)), "XYZA"):
            for e in (-1, 1):
                p.box((2.5, 20.3, 8.5), SX(cx + e * 6.35, cy, zt), "black", .2)
            for k in range(3):
                for e in (-1, 1):
                    p.box((.64, .64, 5.5), SX(cx + (k - 1) * 2.9 + 0, cy + 4 + e * 1.27, zt), "gold", 0)
            p.box((2.5, 10.2, 2.5), SX(cx - 10.5, cy + 1, zt), "black", .1)
            for k in range(4):
                p.box((.64, .64, 8.5), SX(cx - 10.5, cy + 1 + 3.81 - 2.54 * k, zt), "gold", 0)
            p.text(nm, 4.2, SX(cx - 10.5, cy + 9.2, zt + .05))
        # 12-36 V screw terminal, ports facing down (-Y)
        p.box((10.2, 8.2, 10), SX(11, 6, zt), "term_blue", .4)
        for e, nm in ((-1, "+"), (1, "−")):
            p.cyl(3.6, .3, SX(11 + e * 2.5, 7, zt + 10), "steel", seg=18)
            p.box((2.6, .3, 3), SX(11 + e * 2.5, 1.85, zt + 2.2), "black", 0)
            p.text(nm, 5, SX(11 + e * 2.5, 12.6, zt + .05))
        for k, nm in enumerate(("X+", "X−", "Y+", "Y−", "Z+", "Z−")):
            y = 44 - 2.54 * k
            p.box((5.1, 2.5, 2.5), SX(62, y, zt), "black", .1)
            for e in (-1, 1):
                p.box((.64, .64, 8.5), SX(62 + e * 1.27, y, zt), "gold", 0)
            p.text(nm, 1.9, SX(66.6, y, zt + .05))
        for x, y in ((38, 26.5), (16.5, 26.5)):
            p.cyl(6.3, 7.5, SX(x, y, zt), "alu", seg=24, bevel=.3)
        p.box((6, 6, 3.4), SX(7, 49, zt), "alu", .2)
        p.cyl(3.2, 1.4, SX(7, 49, zt + 3.4), "jumper", seg=16)
    add("shield", b_shield, TRAY)

    def b_jump(p):
        for cx in (26, 48):
            for k in range(2):
                p.box((2.4, 5, 6), SX(cx + (k - 1) * 2.9, 42, zt + .6), "jumper", .3)
    add("jumpers", b_jump, TRAY)

    def b_driver(p, cx):
        z = zt + 8.5
        p.box((15.3, 20.3, 1.6), SX(cx, 38, z + 2.5), "pcb_black", .15)
        for e in (-1, 1):
            p.box((2.5, 20.3, 2.5), SX(cx + e * 6.35, 38, z), "black", .1)
        p.box((9, 9, 1.4), SX(cx, 36.5, z + 4.1), "alu", .1)
        for k in range(5):
            p.box((.9, 9, 9), SX(cx - 4 + 2 * k, 36.5, z + 5.5), "alu", .1)
        p.cyl(3, 1.4, SX(cx - 5, 46, z + 4.1), "gold", seg=20)
        p.box((2.2, .5, .2), SX(cx - 5, 46, z + 5.5), "dark", 0)
        p.text("EN", 2.0, SX(cx + 5, 46.6, z + 4.15))
    add("driver_x", lambda p: b_driver(p, 26), TRAY)
    add("driver_y", lambda p: b_driver(p, 48), TRAY)

    bx, by = 48, 8

    def b_buck(p):
        p.box((36, 66, 1.6), (bx, by, 6), "pcb_blue", .2)
        for e in (-1, 1):
            p.cyl(5, 3, (bx + e * 14, by - 24, 3), "ptfe", seg=16)
            p.cyl(5, 3, (bx + e * 14, by + 24, 3), "ptfe", seg=16)
            p.box((10.2, 8, 9), (bx, by + e * 28.5, 7.6), "term_blue", .4)
            for f in (-1, 1):
                p.cyl(3.6, .3, (bx + f * 2.5, by + e * 28.5, 16.6), "steel", seg=18)
        p.cyl(10, 12, (bx - 12, by - 14, 7.6), "alu", seg=28, bevel=.4)
        p.cyl(10, 12, (bx - 12, by + 25, 7.6), "alu", seg=28, bevel=.4)
        p.box((12, 12, 7), (bx + 9, by - 13, 7.6), "dark", 1)
        p.box((23, 14, 7), (bx + 2, by + 6, 7.6), "dark", .3)
        p.box((4.8, 9.5, 9), (bx - 15, by + 6, 7.6), "term_blue", .2)
        p.cyl(2.2, 1.4, (bx - 15, by + 8.5, 16.6), "gold", seg=14)
        p.text("IN+   IN−", 3, (bx, by - 21.5, 7.7))
        p.text("OUT+   OUT−", 3, (bx + 2, by + 19.5, 7.7))
        p.box((40, 3.4, 1), (bx, by - 20, 3.05), "black", .2)
        for e in (-1, 1):
            p.box((1.2, 3.4, 5.6), (bx + e * 18.8, by - 20, 3), "black", .2)
            p.box((1.2, 3.4, 5.6), (bx + e * 18.8, by + 20, 3), "black", .2)
    add("buck", b_buck, TRAY)

    def b_digits(p):
        # 5.00 as seven-segment bars
        seg = {"a": (0, 4, 3, .8), "b": (1.9, 2, .8, 3), "c": (1.9, -2, .8, 3), "d": (0, -4, 3, .8), "e": (-1.9, -2, .8, 3), "f": (-1.9, 2, .8, 3), "g": (0, 0, 3, .8)}
        for i, on in enumerate(("afgcd", "abcdef", "abcdef")):
            for k in on:
                x, y, w, h = seg[k]
                p.box((w, h, .25), (bx - 5 + i * 7.2 + x, by + 6 + y, 14.6), "digit", 0)
        p.box((1, 1, .25), (bx - 1.4, by + 2, 14.6), "digit", 0)
    add("digits", b_digits, TRAY)

    def b_wago(p, cx, sym):
        y = -32.0
        p.box((18.6, 18.6, 8.3), (cx, y, 3), "wago", .8)
        for k in (-1, 0, 1):
            p.box((4.9, 11.5, 1.8), (cx + k * 5.8, y + 2.0, 11.2), "wago_lever", .4)
            p.cyl(3.4, .3, (cx + k * 5.8, y - 9.45, 7), "black", axis="Y", seg=16)
        p.box((21, 3, 1), (cx, y + 9.9, 7), "black", .2)
        p.text(sym, 6.5, (cx, y + 2, 13.05), "black")
    add("wago_p", lambda p: b_wago(p, -52, "+"), TRAY)
    add("wago_n", lambda p: b_wago(p, -20, "−"), TRAY)

    def b_jack(p):
        p.box((13, 14, 12), (-99.5, -56, 0), "term_green", .5)
        for e in (-1, 1):
            p.cyl(3.6, .3, (-97, -56 + e * 3, 12), "steel", seg=18)
        p.text("+", 4.5, (-102.5, -52.8, 12.05))
        p.text("−", 4.5, (-102.5, -59.2, 12.05))
        p.cyl(11, 15, (-121, -56, 6.4), "black", axis="X", seg=28, bevel=.5)
    add("jack", b_jack, TRAY)

    def b_plug(p):
        p.cyl(10, 24, (-146, -56, 6.4), "black", axis="X", seg=28, bevel=1)
        p.cyl(5.5, 9, (-122, -56, 6.4), "steel", axis="X", seg=20)
    add("psu_plug", b_plug, TRAY)

    def b_brick(p):
        p.box((46, 76, 32), (-165, -920, -60), "black", 3)
        p.box((30, 30, .2), (-165, -920, -28), "silk", 0)
        p.text("12 V  2.5 A", 5, (-165, -920, -27.7), "black")
    add("psu_brick", b_brick, TRAY)

    def b_hdr(p, sx, n=4, ys=39):
        for k in range(n):
            y = ys + 3.81 - 2.54 * k if n == 4 else ys
            p.box((2.5, 2.5, 14), SX(sx, y, zt + 2.6), "black", .2)
            p.box((.2, 1.1, 4), SX(sx - 1.3, y, zt + 10), "gold", 0)
    add("plug_x", lambda p: b_hdr(p, 15.5), TRAY)
    add("plug_y", lambda p: b_hdr(p, 37.5), TRAY)
    add("plug_s", lambda p: b_hdr(p, 60.7, 1, 33.8), TRAY)

    def b_clips(p):
        for x in (-620, -520, -415, -310, -210, 120, 230):  # tray coordinates
            p.box((9, 21, 1.4), (x, 54, 0), "ptfe", .3)
            for e in (-1, 1):
                p.box((9, 1.6, 9), (x, 54 + e * 9.5, 0), "ptfe", .4)
            p.box((9, 20.6, 1.4), (x, 54, 9), "ptfe", .4)
    add("clips", b_clips, TRAY)

    def b_splice(p, side):
        for i in range(4):
            off = (i - 1.5) * 2.3
            p.cyl(2.7, 22, (side * 290 - 11 - rig.TRAY_X, 54 + off, 5), "black", axis="X", seg=14, bevel=.4)
    add("splice_l", lambda p: b_splice(p, -1), TRAY)
    add("splice_r", lambda p: b_splice(p, 1), TRAY)

    def b_usb(p):
        p.box((9, 11.5, 10.4), (-82, 23.4, 8.9), "usb", .4)
        p.box((26, 15, 13), (-97, 23.4, 7.6), "dark", 1.6)
    add("usb_plug", b_usb, TRAY)


def bearing(p, z):
    p.ring(52, 48.4, 7, (0, 0, z), "steel", 72)
    p.ring(43.6, 40, 7, (0, 0, z), "steel", 72)
    p.ring(48.2, 43.8, 5.8, (0, 0, z + .6), "alu", 72)


def ears(side):
    """Sleeve screws of one pen in its own frame, the same formula as parts.ears()."""
    a = math.asin(4.0 / 12.5)
    return [(k * 12.5 * math.sin(a) * side, k * 12.5 * math.cos(a)) for k in (1, -1)]


def build_carriage():
    """Everything in carriage coordinates; both pens cross at the origin, on the paper."""
    add("chassis", lambda p: p.stl("chassis", "petg_blue", T(0, 0, 1)))
    add("ptfe", lambda p: [p.cyl(10, 1, (x, y, 0), "ptfe", seg=28) for x, y in ((16, 43), (32, -40), (-32, -40))])

    def b_ballast(p):
        for x, y in ((-42.4, -3.3), (42.4, -3.3), (-29.5, -30.6), (29.5, -30.6)):
            for k in range(3):
                p.ring(30, 10.5, 2.4, (x, y, 2.5 + k * 2.5), "steel", 40)
            p.cyl(12, .8, (x, y, 10), "steel", seg=28)
            p.cyl(5.8, 2.2, (x, y, 10.8), "steel", seg=24, bevel=.3)
            p.cyl(2.8, .1, (x, y, 13), "dark", seg=6)
    add("ballast", b_ballast)

    def arm(p, col):
        p.stl("swivel", col)
        bearing(p, 0)
    add("swivel_low", lambda p: arm(p, "petg_teal"))
    add("spacer", lambda p: p.stl("spacer", "petg_ink", T(0, 0, 19.5)))
    add("swivel_up", lambda p: arm(p, "petg_gold"))

    def b_belt_screws(p):
        """Pinch bolts live in arm coordinates; placed per frame with the arms."""
        p.cyl(3, 18, (49.5, -8.6, 3), "steel", axis="Y", seg=14)
        p.cyl(5.5, 3, (49.5, 7.5, 3), "steel", axis="Y", seg=20, bevel=.3)
    add("belt_screw_l", b_belt_screws)
    add("belt_screw_r", b_belt_screws)

    top = 30.75
    add("vholder", lambda p: p.stl("vholder", "petg_white", T(0, 0, top)))

    def b_hs(p):
        for y in (-14, 14):
            p.cyl(5.5, 3, (0, y, top + 4), "steel", seg=24, bevel=.4)
            p.cyl(2.8, .1, (0, y, top + 7), "dark", seg=6)
    add("holder_screws", b_hs)

    sides = ((1, -1, "pen"), (2, 1, "pen2"))
    lean = {s: RY(s * rig.TILT) for s in (-1, 1)}
    turn = {s: 90 - s * math.degrees(math.asin(4.0 / 12.5)) for s in (-1, 1)}

    def b_sleeves(p):
        for _, s, _ in sides:
            p.stl("sleeve", "petg_white", lean[s] @ RZ(turn[s]) @ T(0, 0, 50) @ RX(180))
    add("sleeves", b_sleeves)

    def b_ss(p):
        for _, s, _ in sides:
            p.frame = lean[s]
            for x, y in ears(s):
                p.cyl(5.5, 2.8, (x, y, 50), "steel", seg=24, bevel=.4)
                p.cyl(2.8, .1, (x, y, 52.8), "dark", seg=6)
    add("sleeve_screws", b_ss)

    z = rig.ROCKER["z"]

    def b_servo(p):
        p.box((22.8, 22.7, 12.2), (5.5, -42.35, z - 6.1), "servo_blue", .5)
        p.box((32.2, 2.5, 12.2), (5.5, -36.5, z - 6.1), "servo_blue", .3)
        p.cyl(11.8, 4, (0, -31, z), "servo_blue", axis="Y", seg=28)
        p.cyl(4.8, 3.4, (0, -27, z), "horn", axis="Y", seg=20)
        p.box((13, 9, .15), (5.5, -46, z + 6.1), "silk", 0)
    add("servo", b_servo)

    def b_tie(p):
        for y in (-48.5, -39.5):
            p.box((25, 2.6, 1), (5.5, y, z + 6.1), "black", .2)
            for e in (-1, 1):
                p.box((1, 2.6, 19), (5.5 + e * 12, y, z - 12), "black", .2)
    add("servo_tie", b_tie)

    def b_rocker(p):
        """In its own frame: turns about Y through the servo shaft."""
        p.stl("rocker", "petg_gold", RX(-90))
        p.box((32, 1.6, 5.6), (0, .8, -2.8), "horn", .5)
        p.cyl(5, 1.2, (0, 2.4, 0), "steel", axis="Y", seg=18)
    add("rocker", b_rocker)

    for n, s, col in sides:
        def b_pen(p, col=col):
            p.cyl(.7, 2, (0, 0, 0), "pen_tip", d2=2.2, seg=16)
            p.cyl(2.4, 9, (0, 0, 2), "pen_tip", d2=8.6, seg=24)
            p.cyl(10, 104, (0, 0, 11), "pen", seg=36, bevel=.4)
            p.cyl(10.15, 24, (0, 0, 82), "paper" if col == "pen" else col, seg=36)
            p.cyl(9.4, 9, (0, 0, 115), "petg_ink" if col == "pen" else col, seg=36, bevel=1)
        add(f"pen{n}", b_pen)

        def b_collar(p, s=s):
            p.frame = RZ(turn[s] + (180 if s > 0 else 0))
            p.stl("collar", "petg_gold", T(0, 0, 60))
            p.cyl(5.5, 3, (7, 11, 63.5), "steel", axis="X", seg=20, bevel=.3)
            p.cyl(3, 16, (-8, 11, 63.5), "steel", axis="X", seg=14)
        add(f"collar{n}", b_collar)

        def b_elastic(p, s=s):
            for x, y in ears(s):
                p.cyl(1.4, 30, (x, y, 38), "dark", seg=10)
                p.cyl(3.4, 2.4, (x, y, 67), "dark", seg=14)
        add(f"elastic{n}", b_elastic)


def ribbon_mesh(ob, pts, reveal=1.0):
    """GT2 belt: 6 mm wide, 1.4 mm thick, 2 mm tooth pitch, rebuilt from its centreline."""
    dense, acc = [], 0.0
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        n = max(1, int(d))
        for i in range(n):
            dense.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, acc + d * i / n))
        acc += d
    dense.append((*pts[-1], acc))
    keep = acc * reveal
    dense = [p for p in dense if p[2] <= keep]
    bm = bmesh.new()
    prev = None
    if len(dense) > 2:
        for i, (x, y, s) in enumerate(dense):
            a, b = dense[max(i - 1, 0)], dense[min(i + 1, len(dense) - 1)]
            tx, ty = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(tx, ty) or 1
            nx, ny = -ty / ln * ob["side"], tx / ln * ob["side"]
            tooth = 1.05 if (s % 2.0) < 1.0 else .25
            ring = [bm.verts.new((x + nx * o, y + ny * o, z)) for o, z in ((.55, 18.5), (.55, 24.5), (-tooth, 24.5), (-tooth, 18.5))]
            if prev:
                for k in range(4):
                    bm.faces.new((prev[k], prev[(k + 1) % 4], ring[(k + 1) % 4], ring[k]))
            prev = ring
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def curve(name, colour, r):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, 3, True
    cu.materials.append(mat(colour))
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = ROOT
    OB[name] = ob
    return ob


def set_curve(ob, pts):
    cu = ob.data
    if not cu.splines or len(cu.splines[0].points) != len(pts):
        cu.splines.clear()
        cu.splines.new("POLY").points.add(len(pts) - 1)
        cu.splines[0].use_smooth = True
    cu.splines[0].points.foreach_set("co", [v for p in pts for v in (*p, 1)])


# ------------------------------------------------------------------ drawing on the sheet
def _point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _dist_to_seg(x, y, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = x - ax, y - ay
    l2 = vx * vx + vy * vy
    t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, (wx * vx + wy * vy) / l2))
    return math.hypot(x - (ax + t * vx), y - (ay + t * vy))


def drawing():
    """Artistic two-pen gallery drawing inspired by the reference photo (paper mm, Y down).

    Pen 1 (charcoal black): stippled perched bird + branch + delicate contour.
    Pen 2 (warm terracotta/sepia): botanical leaves, minimal gallery ticks & caption.
    """
    from targets import text_strokes
    rng = random.Random(42)

    # Scale bird gracefully up ~32% around sheet center (297, 210) so it fills the frame like gallery art
    def sc(pt):
        return (297 + (pt[0] - 292) * 1.30, 210 + (pt[1] - 224) * 1.28)

    # Bird silhouette facing left, perched gracefully on a diagonal branch
    bird = [sc(p) for p in [
        (246, 98), (235, 102), (226, 112), (222, 122), (213, 128), (222, 134),
        (228, 144), (236, 155), (242, 174), (244, 198), (252, 222), (267, 240),
        (285, 250), (305, 257), (322, 274), (344, 304), (368, 342), (382, 355),
        (376, 357), (360, 346), (345, 326), (336, 336), (330, 333), (334, 316),
        (316, 286), (298, 259), (288, 240), (295, 220), (299, 192), (294, 162),
        (281, 132), (268, 110), (258, 101),
    ]]
    wing = [sc(p) for p in [
        (260, 148), (274, 162), (286, 190), (290, 222), (285, 240),
        (272, 226), (258, 200), (253, 172),
    ]]
    branch_main = [sc(p) for p in [(152, 208), (206, 232), (252, 251), (304, 272), (362, 297)]]
    branch_twig = [sc(p) for p in [(202, 230), (182, 260)]]
    eye_pt = sc((237, 117))

    one = [
        branch_main,
        branch_twig,
        [sc((266, 242)), sc((264, 258))], [sc((272, 244)), sc((270, 260))],
        [sc((290, 251)), sc((288, 267))], [sc((296, 253)), sc((294, 269))],
    ]

    # Rich organic stipple halftone inside the bird (denser on wing, crown, back and tail)
    dots = []
    step = 4.6
    y = 40.0
    while y <= 386.0:
        x = 185.0
        while x <= 425.0:
            jx = x + rng.uniform(-1.6, 1.6)
            jy = y + rng.uniform(-1.6, 1.6)
            if _point_in_poly(jx, jy, bird):
                in_wing = _point_in_poly(jx, jy, wing)
                d_edge = min(_dist_to_seg(jx, jy, *bird[i], *bird[(i + 1) % len(bird)]) for i in range(len(bird)))
                eye = math.hypot(jx - eye_pt[0], jy - eye_pt[1])
                if 2.6 < eye < 6.2:
                    dots.append((jx, jy, 1.8))
                elif eye > 6.2:
                    shade = 0.42 + 0.50 * ((jx - 210) / 185.0)
                    if in_wing:
                        shade += 0.42
                    if d_edge < 11.0:
                        shade += 0.36
                    if jy > 275:
                        shade += 0.40
                    if rng.random() < min(0.96, shade):
                        length = 2.0 if (in_wing or d_edge < 9.0) else 1.5
                        ang = rng.uniform(0, math.pi)
                        dots.append((jx, jy, length, ang))
            x += step
        y += step

    # Extra crisp branch bark stipples
    for p in ((165, 216), (185, 224), (218, 239), (233, 245), (247, 252), (318, 281), (332, 286), (347, 293)):
        bx, by = sc(p)
        dots.append((bx, by + rng.uniform(-1.6, 1.6), 1.8, rng.uniform(0, math.pi)))

    for d in dots:
        dx, dy, ln = d[0], d[1], d[2]
        ang = d[3] if len(d) > 3 else 0.7
        one.append([(dx - math.cos(ang) * ln * 0.5, dy - math.sin(ang) * ln * 0.5),
                    (dx + math.cos(ang) * ln * 0.5, dy + math.sin(ang) * ln * 0.5)])

    # Crisp stipple-only organic bird (no clunky polygon outlines — pure gallery stipple art!)
    one += []

    # Pen 2 (warm terracotta / sepia): delicate botanical leaves, gallery hairline border & studio signature
    def leaf(lx, ly, ang, sz):
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for k in range(13):
            t = k / 12.0
            u = sz * t
            v = sz * 0.28 * math.sin(t * math.pi)
            pts.append((lx + u * ca - v * sa, ly + u * sa + v * ca))
        for k in range(11, -1, -1):
            t = k / 12.0
            u = sz * t
            v = -sz * 0.24 * math.sin(t * math.pi)
            pts.append((lx + u * ca - v * sa, ly + u * sa + v * ca))
        return pts

    two = [
        [(24, 24), (570, 24), (570, 396), (24, 396), (24, 24)],
        [(16, 24), (24, 24)], [(24, 16), (24, 24)],
        [(570, 24), (578, 24)], [(570, 16), (570, 24)],
        [(16, 396), (24, 396)], [(24, 396), (24, 404)],
        [(570, 396), (578, 396)], [(570, 396), (570, 404)],
        leaf(*sc((192, 224)), -2.15, 40),
        leaf(*sc((174, 217)), -2.75, 29),
        leaf(*sc((184, 259)), 2.35, 30),
        leaf(*sc((336, 286)), -0.78, 36),
        leaf(*sc((352, 293)), 0.35, 32),
    ]
    two += list(text_strokes(406, 366, 9.5, "ATELIER A2 · 01"))
    two += list(text_strokes(46, 366, 9.5, "594 × 420"))

    out, pos = [], (297.0, 420.0)
    for pen, group in ((1, one), (2, two)):
        row = lambda k: int(min(p[1] for p in k) // 42)  # noqa: E731
        for k in sorted(group, key=lambda k: (row(k), (1 if row(k) % 2 == 0 else -1) * k[0][0])):
            out.append((0, pos, k[0]))
            for a, b in zip(k, k[1:]):
                n = max(1, round(math.dist(a, b) / 14))
                f = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)  # noqa: E731
                out += [(pen, f(i / n), f((i + 1) / n)) for i in range(n)]
            pos = k[-1]
    return out


class Ink:
    """Draw moves with a time base: writing at one speed, travel five times faster."""

    def __init__(self):
        self.moves, t = [], 0.0
        for pen, a, b in drawing():
            d = math.dist(a, b) * (1 if pen else .18)
            self.moves.append((t, t + max(d, 1e-6), pen, a, b))
            t += max(d, 1e-6)
        self.total = t
        self.obs = [curve("ink", "ink", 1.72), curve("ink2", "ink2", .96)]
        for ob in self.obs:
            ob.data.bevel_resolution = 1

    def show(self, on):
        for ob in self.obs:
            ob.hide_render = ob.hide_viewport = not on

    def at(self, f):
        """Pen position and the pen on paper (0 = none) at fraction f; also rebuilds the visible ink."""
        t = f * self.total
        pos, pen, polys = rig.DOCK, 0, ([], [])
        for a0, a1, now, a, b in self.moves:
            if t < a0:
                break
            k = min(1, (t - a0) / (a1 - a0))
            end = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            pos, pen = end, now
            if now:
                mine = polys[now - 1]
                if mine and mine[-1][-1] == a:
                    mine[-1].append(end)
                else:
                    mine.append([a, end])
        for ob, own in zip(self.obs, polys):
            cu = ob.data
            cu.splines.clear()
            for poly in own:
                sp = cu.splines.new("POLY")
                sp.points.add(len(poly) - 1)
                sp.points.foreach_set("co", [v for x, y in poly for v in (*rig.paper(x, y, .35), 1)])
        return pos, pen


# ------------------------------------------------------------------ state at film time t
def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def out_cubic(x):
    x = min(1, max(0, x))
    return 1 - (1 - x) ** 3


def spherical(c):
    p, q = Vector(c["pos"]), Vector(c["target"])
    d = p - q
    return q, d.length, math.atan2(d.x, d.z), math.asin(max(-1, min(1, d.y / d.length))), c["lens"]


def mix_cam(a, b, k):
    (qa, ra, aa, ea, la), (qb, rb, ab, eb, lb) = a, b
    da = (ab - aa + math.pi) % math.tau - math.pi
    return qa.lerp(qb, k), ra * (rb / ra) ** k, aa + da * k, ea + (eb - ea) * k, la + (lb - la) * k


def camera_at(i, t):
    """Orbit between keys; the first 1.3 s of a step blends from the end of the previous one."""
    def inside(step, s):
        keys = step["cams"]
        if s <= keys[0]["t"]:
            return spherical(keys[0])
        for a, b in zip(keys, keys[1:]):
            if s <= b["t"]:
                return mix_cam(spherical(a), spherical(b), ease((s - a["t"]) / (b["t"] - a["t"])))
        return spherical(keys[-1])
    now = inside(rig.STEPS[i], t)
    if i and t < 1.3:
        prev = rig.STEPS[i - 1]
        now = mix_cam(inside(prev, prev["dur"]), now, ease(t / 1.3))
    q, r, az, el, lens = now
    return q + r * Vector((math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))), q, lens


def look_at(pos, target):
    """Camera or light matrix with world +Y as up."""
    z = (pos - target).normalized()
    x = Vector((0, 1, 0)).cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = pos
    return m


def progress(entry, i, t, final):
    step, t0, t1 = entry[:3]
    if final or i > step:
        return 1.0
    return -1.0 if i < step or t < t0 else (t - t0) / (t1 - t0)


def set_state(film_t):
    i = max(k for k, s in enumerate(rig.starts()) if s <= film_t)
    t = film_t - rig.starts()[i]
    step = rig.STEPS[i]
    final = step["id"] == "intro"
    # Where the carriage is, and which pen is down.
    point, pen = rig.CENTRE, 0
    if final:
        point, pen = INK.at(.8)
    elif step["id"] == "wall":
        k = ease((t - 3.0) / 1.4)
        point = (297, 210 + (rig.DOCK[1] - 210) * k)
    elif step["id"] == "plot":
        if t < 1.0:
            point = (297, rig.DOCK[1] + (420 - rig.DOCK[1]) * ease(t))
            INK.at(0)
        else:
            point, pen = INK.at(min(1, (t - 1.0) / 12.2))
    INK.show(step["id"] in ("intro", "plot"))
    deg = rig.demo_deg(t) if step["id"] == "carriage" else rig.rocker_deg(pen)
    up = rig.lifts(deg)
    px, py, _ = rig.paper(*point)
    al, ar = rig.arms(point)
    base = T(px, py, .3)

    turn = 1 - ease((t - rig.BENCH["t0"]) / (rig.BENCH["t1"] - rig.BENCH["t0"])) if i == rig.BENCH["step"] else 0

    def place(name, world, prog, off):
        ob = OB[name]
        vis = prog >= 0
        ob.hide_render = ob.hide_viewport = not vis
        k = 1 - out_cubic(prog) if vis else 0
        m = T(*(o * k for o in off)) @ world
        if turn and name in rig.BENCH["parts"]:
            x, z = rig.BENCH["parts"][name], rig.BENCH["z"]
            m = T(x, 0, z + rig.BENCH["lift"] * turn) @ RY(180 * turn) @ T(-x, 0, -z) @ m
        ob.matrix_local = m

    for name, entry in rig.PARTS.items():
        if name == "belt_screws":
            continue
        prog = progress(entry, i, t, final)
        world = Matrix.Identity(4)
        if name in rig.CARRIAGE:
            world = base
            if name == "swivel_low":
                world = base @ T(0, 0, rig.LOW_Z) @ Matrix.Rotation(math.pi - al, 4, "Z")
            elif name == "swivel_up":
                world = base @ T(0, 0, rig.UP_Z) @ Matrix.Rotation(ar, 4, "Z") @ RX(180)
            elif name == "rocker":
                world = base @ T(0, rig.ROCKER["y"], rig.ROCKER["z"]) @ RY(-deg)
            elif name[-1] in "12":
                n = int(name[-1])
                world = base @ RY((-1, 1)[n - 1] * rig.TILT) @ T(0, 0, up[n - 1])
        elif name.startswith("sled_"):
            s = 0 if name.endswith("l") else 1
            world = T((-1, 1)[s] * rig.LANE_X, rig.MOTOR_Y - rig.tails(point)[s] - 15, 2)
        place(name, world, prog, entry[3])
    bs = progress(rig.PARTS["belt_screws"], i, t, final)
    place("belt_screw_l", base @ T(0, 0, rig.LOW_Z) @ Matrix.Rotation(math.pi - al, 4, "Z"), bs, (0, 0, 0))
    place("belt_screw_r", base @ T(0, 0, rig.UP_Z) @ Matrix.Rotation(ar, 4, "Z") @ RX(180), bs, (0, 0, 0))

    k = progress((*rig.BELT_TIME, None), i, t, final)
    for s, name in enumerate(("belt_l", "belt_r")):
        OB[name].hide_render = OB[name].hide_viewport = k <= .01
        if k > .01:
            ribbon_mesh(OB[name], rig.belt_path(s, point)[::-1], ease(k))
    loop = rig.servo_loop(point)
    for name, entry in rig.WIRE_TIMES.items():
        prog = progress(entry, i, t, final)
        for ob in ([OB["w_" + name]] if name != "loop" else [OB[f"w_loop{j}"] for j in range(3)]):
            ob.hide_render = ob.hide_viewport = prog <= 0
            ob.data.bevel_factor_end = ease(prog) if prog > 0 else 0
    for j in range(3):
        o = (j - 1) * 1.4
        set_curve(OB[f"w_loop{j}"], [(px + x, py + y, z + o) for x, y, z in rig.LEAD_START] + [(x + o, y, z) for x, y, z in loop])
    OB["board"].hide_render = False
    pos, target, lens = camera_at(i, t)
    CAM.data.lens = lens
    CAM.matrix_world = look_at(pos * U, target * U)
    # Soft warm daylight key from the upper left + gentle warm bounce fill to prevent cool shadows.
    reach = max(2.5, (pos - target).length * U)
    view = CAM.matrix_world.to_3x3()
    away = (view @ Vector((-.80, .78, .88))).normalized()
    KEY.matrix_world = look_at(target * U + away * reach, target * U)
    KEY.data.energy, KEY.data.size = LIGHT * 1.24 * reach ** 2, reach * .90
    KEY.data.color = (1.0, 0.95, 0.87)
    fill_away = (view @ Vector((.92, -.25, .85))).normalized()
    FILL.matrix_world = look_at(target * U + fill_away * reach, target * U)
    FILL.data.energy, FILL.data.size = LIGHT * 0.40 * reach ** 2, reach * 1.3
    FILL.data.color = (1.0, 0.93, 0.83)
    return i, t


def labels_at(i, t):
    out = []
    bpy.context.view_layer.update()
    for t0, t1, anchor, en, pl in rig.STEPS[i]["labels"]:
        a = min(ease((t - t0) / .35), ease((t1 - t) / .3) if t1 < rig.STEPS[i]["dur"] - .01 else 1)
        if a > 0.01:
            c = world_to_camera_view(bpy.context.scene, CAM, Vector(anchor) * U)
            out.append([round(c.x, 5), round(1 - c.y, 5), round(a, 3), en, pl])
    return out


def setup(width, height, samples):
    global ROOT, CAM, KEY, FILL, INK
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    ROOT = bpy.data.objects.new("root", None)
    sc.collection.objects.link(ROOT)
    build_static()
    build_electronics()
    build_carriage()
    for key, w in rig.WIRES.items():
        set_curve(curve("w_" + key, w["color"], w["r"]), w["pts"])
    for j, col in enumerate((rig.ORANGE, rig.RED, rig.BROWN)):
        curve(f"w_loop{j}", col, .7)
    for s, name in enumerate(("belt_l", "belt_r")):
        me = bpy.data.meshes.new(name)
        me.materials.append(mat("rubber"))
        ob = bpy.data.objects.new(name, me)
        ob["side"] = (1, -1)[s]
        sc.collection.objects.link(ob)
        ob.parent = ROOT
        OB[name] = ob
    INK = Ink()
    ROOT.scale = (U, U, U)
    CAM = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    CAM.data.clip_start, CAM.data.clip_end = .05, 200
    sc.collection.objects.link(CAM)
    sc.camera = CAM
    ld = bpy.data.lights.new("key", "AREA")
    KEY = bpy.data.objects.new("key", ld)
    sc.collection.objects.link(KEY)
    fd = bpy.data.lights.new("fill", "AREA")
    fd.use_shadow = False
    FILL = bpy.data.objects.new("fill", fd)
    sc.collection.objects.link(FILL)
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    hdr = Path(bpy.utils.system_resource("DATAFILES")) / "studiolights/world/studio.exr"
    if hdr.is_file():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdr))
        # The HDR assumes Z up; this scene is Y up.
        coord, turn = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        turn.inputs["Rotation"].default_value = (math.radians(90), 0, 0)
        nt.links.new(coord.outputs["Generated"], turn.inputs["Vector"])
        nt.links.new(turn.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.92
    # warm gallery cream behind everything, HDR only for soft reflections & bounce
    lp, mix, flat = (nt.nodes.new(n) for n in ("ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeBackground"))
    flat.inputs["Color"].default_value = (*lin("#efe7da"), 1)
    out = nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg.outputs[0], mix.inputs[1])
    nt.links.new(flat.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    r = sc.render
    engines = [e.identifier for e in r.bl_rna.properties["engine"].enum_items]
    r.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines or not engines else engines[0]
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 15
    sc.eevee.taa_render_samples = samples
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    if sc.view_settings.view_transform == "AgX":
        sc.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items] else "None"
        sc.view_settings.exposure = -0.05
    for attr, val in (("use_raytracing", False), ("use_shadows", True), ("use_fast_gi", True), ("shadow_ray_count", 1)):
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, val)


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def export(folder):
    """scene.glb (one node per part, mm, at its own origin) + scene.json (routes, order, cameras)."""
    folder.mkdir(parents=True, exist_ok=True)
    keep = [n for n in OB if not n.startswith(("w_", "belt_l", "belt_r", "ink"))]
    ROOT.scale = (1, 1, 1)
    bpy.ops.object.select_all(action="DESELECT")
    for n in keep:
        ob = OB[n]
        ob.hide_viewport = ob.hide_render = False
        ob.parent, ob.matrix_world = None, Matrix.Identity(4)
        ob.select_set(True)
    # glTF knows no procedural wood: export the plain base colour instead of white.
    for name, m in _mats.items():
        links = m.node_tree.links
        for sock in ("Base Color", "Roughness", "Normal"):
            for link in list(m.node_tree.nodes["Principled BSDF"].inputs[sock].links):
                links.remove(link)
    bpy.ops.export_scene.gltf(filepath=str(folder / "scene.glb"), export_format="GLB", use_selection=True,
                              export_yup=False, export_apply=True, export_texcoords=False, export_animations=False)
    r2 = lambda pts: [[round(v, 2) for v in p] for p in pts]  # noqa: E731
    data = dict(
        const=dict(board=rig.BOARD_T, boardW=rig.BOARD_W, boardH=rig.BOARD_H, paper=rig.paper(0, 0), homeTail=rig.HOME_TAIL,
                   beltZ=rig.BELT_Z, lowZ=rig.LOW_Z, upZ=rig.UP_Z, tilt=rig.TILT, rocker=rig.ROCKER, demo=rig.DEMO, bench=rig.BENCH, leadStart=rig.LEAD_START, motorX=rig.MOTOR_X, motorY=rig.MOTOR_Y, laneX=rig.LANE_X, radius=rig.RADIUS,
                   lean=rig.LEAN, loop=rig.LOOP_LEN, tower=rig.TOWER, mast=rig.MAST_TIP, dock=rig.DOCK,
                   kg=rig.NOMINAL.carriage_kg, beltKg=rig.NOMINAL.belt_kg_m, ea=rig.NOMINAL.belt_ea, clamp=rig.NOMINAL.clamp),
        parts=rig.PARTS, carriage=sorted(rig.CARRIAGE), beltTime=rig.BELT_TIME,
        wires={k: dict(color=w["color"], r=w["r"], t=rig.WIRE_TIMES[k], pts=r2(w["pts"])) for k, w in rig.WIRES.items()},
        loop=dict(t=rig.WIRE_TIMES["loop"], colors=[rig.ORANGE, rig.RED, rig.BROWN]),
        steps=rig.STEPS, cables=rig.CABLES, bytes=(folder / "scene.glb").stat().st_size, ink=[[d, *(round(v, 2) for v in (*a, *b))] for d, a, b in drawing()])
    (folder / "scene.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    mode = args[0]
    if mode == "--hero":
        # Render a sleek looping hero video sequence (finished wooden plotter drawing the bird artwork)
        n_frames, folder = int(args[1]), Path(args[2])
        folder.mkdir(parents=True, exist_ok=True)
        setup(1280, 720, 20)
        keys = [
            (0.0, (-640, 110, 2720), (0, -10, 0), 46),
            (0.38, (-280, -10, 1680), (0, -10, 10), 48),
            (0.72, (340, 0, 1820), (10, -10, 10), 46),
            (1.0, (440, 95, 2740), (0, -10, 0), 46),
        ]
        for k in range(n_frames):
            out_path = folder / f"{k:05d}.png"
            if out_path.is_file():
                continue
            u = k / max(1, n_frames - 1)
            set_state(0.0)
            ink_f = 0.25 + 0.74 * ease(u)
            point, pen = INK.at(ink_f)
            INK.show(True)
            deg = rig.rocker_deg(pen)
            up = rig.lifts(deg)
            px, py, _ = rig.paper(*point)
            al, ar = rig.arms(point)
            base = T(px, py, .3)
            for name in rig.CARRIAGE:
                world = base
                if name == "swivel_low":
                    world = base @ T(0, 0, rig.LOW_Z) @ Matrix.Rotation(math.pi - al, 4, "Z")
                elif name == "swivel_up":
                    world = base @ T(0, 0, rig.UP_Z) @ Matrix.Rotation(ar, 4, "Z") @ RX(180)
                elif name == "rocker":
                    world = base @ T(0, rig.ROCKER["y"], rig.ROCKER["z"]) @ RY(-deg)
                elif name[-1] in "12":
                    n = int(name[-1])
                    world = base @ RY((-1, 1)[n - 1] * rig.TILT) @ T(0, 0, up[n - 1])
                OB[name].matrix_local = world
                OB[name].hide_render = OB[name].hide_viewport = False
            OB["belt_screw_l"].matrix_local = base @ T(0, 0, rig.LOW_Z) @ Matrix.Rotation(math.pi - al, 4, "Z")
            OB["belt_screw_r"].matrix_local = base @ T(0, 0, rig.UP_Z) @ Matrix.Rotation(ar, 4, "Z") @ RX(180)
            for s in (0, 1):
                OB[f"sled_{'lr'[s]}"].matrix_local = T((-1, 1)[s] * rig.LANE_X, rig.MOTOR_Y - rig.tails(point)[s] - 15, 2)
                ribbon_mesh(OB[f"belt_{'lr'[s]}"], rig.belt_path(s, point)[::-1], 1.0)
            loop = rig.servo_loop(point)
            for j in range(3):
                o = (j - 1) * 1.4
                set_curve(OB[f"w_loop{j}"], [(px + x, py + y, z + o) for x, y, z in rig.LEAD_START] + [(x + o, y, z) for x, y, z in loop])
            for (u0, p0, t0, l0), (u1, p1, t1, l1) in zip(keys, keys[1:]):
                if u <= u1:
                    s_t = ease((u - u0) / (u1 - u0))
                    q, r, az, el, lens = mix_cam(
                        spherical(dict(pos=p0, target=t0, lens=l0)),
                        spherical(dict(pos=p1, target=t1, lens=l1)),
                        s_t,
                    )
                    break
            pos = q + r * Vector((math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)))
            CAM.data.lens = lens
            CAM.matrix_world = look_at(pos * U, q * U)
            reach = max(2.5, (pos - q).length * U)
            view = CAM.matrix_world.to_3x3()
            away = (view @ Vector((-.80, .78, .88))).normalized()
            KEY.matrix_world = look_at(q * U + away * reach, q * U)
            KEY.data.energy, KEY.data.size = LIGHT * 1.24 * reach ** 2, reach * .90
            KEY.data.color = (1.0, 0.95, 0.87)
            fill_away = (view @ Vector((.92, -.25, .85))).normalized()
            FILL.matrix_world = look_at(q * U + fill_away * reach, q * U)
            FILL.data.energy, FILL.data.size = LIGHT * 0.40 * reach ** 2, reach * 1.3
            FILL.data.color = (1.0, 0.93, 0.83)
            render(out_path)
        return
    setup(1600, 760, 16 if mode == "--frames" else 32)
    if mode == "--export":
        export(Path(args[1]).resolve())
    elif mode == "--still":
        for spec in args[1:]:
            t, path = spec.split(":")
            i, local = set_state(float(t))
            render(path)
            Path(path).with_suffix(".json").write_text(json.dumps(dict(step=i, t=local, labels=labels_at(i, local))))
    elif mode == "--frames":
        a, b, folder = int(args[1]), int(args[2]), Path(args[3])
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / f"labels_{a:05d}.jsonl").open("w") as log:
            for n in range(a, b):
                i, local = set_state(n / FPS)
                if not (folder / f"{n:05d}.png").is_file():
                    render(folder / f"{n:05d}.png")
                log.write(json.dumps(dict(n=n, step=i, t=round(local, 4), labels=labels_at(i, local))) + "\n")
                log.flush()


if __name__ == "__main__":
    main()
