#!/usr/bin/env python3
"""Shorts 3D, Blender path: MPFB2 (MakeHuman, CC0) people, Poly Haven (CC0) materials and sky, Rhubarb visemes, Cycles CPU.

  python bl_shorts.py FILM_DIR OUT_DIR --pack SERIES.json [--ids S01a,S01b | --stills 1.0,5.5] [--w 720 --h 1280 --spp 16]

FILM_DIR holds timeline.json and segments.json from prep_shorts.py and visemes.json from rhubarb_visemes.py.
Each segment is rendered at --w×--h, scaled to 1080×1920 (Lanczos, light sharpening) and written as OUT_DIR/<id>.mp4
with the segment's exact frame count, so finish_shorts.py joins them as it joins the browser renders.
Text (title, subtitles, end card) is not drawn here: ass_overlay.py burns it in at encode time.
Needs bpy 5.3 with the MPFB extension and the MakeHuman asset packs installed (setup_blender.sh).
"""
import argparse, json, math, os, subprocess, sys, time, importlib, hashlib
import bpy, bmesh, addon_utils
from mathutils import Vector, Matrix, Euler, Quaternion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ph  # noqa: E402

# ————————————————————————————————————————— MPFB —————————————————————————————————————————
if not any(m.endswith("mpfb.services.humanservice") for m in sys.modules):
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)


def _imp(pkg, key):
    for m in list(sys.modules):
        if m.endswith(pkg):
            return getattr(importlib.import_module(m), key)
    raise ImportError(pkg)


HumanService = _imp("mpfb.services.humanservice", "HumanService")
TargetService = _imp("mpfb.services.targetservice", "TargetService")
AssetService = _imp("mpfb.services.assetservice", "AssetService")
HOP = _imp("mpfb.entities.objectproperties", "HumanObjectProperties")
FaceService = _imp("mpfb.services.faceservice", "FaceService")


def asset(fname, sub):
    p = AssetService.find_asset_absolute_path(fname, asset_subdir=sub)
    if not p:
        raise FileNotFoundError(f"MakeHuman asset {sub}/{fname} (run setup_blender.sh)")
    return p


def lin(hexcol, k=1.0):
    h = hexcol.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(min(1.0, (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) * k) for x in c)


def stable(*a):
    return int(hashlib.md5("|".join(map(str, a)).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


# ————————————————————————————————————————— materials —————————————————————————————————————————
_MATS = {}


def fabric(name, color, asset_name="cotton_jersey", scale=6.0, sheen=.12, normal=.6):
    key = (name, color, asset_name)
    if key in _MATS: return _MATS[key]
    t = ph.texture(asset_name); m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; P = nt.nodes["Principled BSDF"]; L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    L.new(tc.outputs["UV"], mp.inputs["Vector"])
    d = nt.nodes.new("ShaderNodeTexImage"); d.image = bpy.data.images.load(t["diff"], check_existing=True); L.new(mp.outputs[0], d.inputs[0])
    bw = nt.nodes.new("ShaderNodeRGBToBW"); L.new(d.outputs[0], bw.inputs[0])            # keep the weave, take the colour from the costume
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
    gain = nt.nodes.new("ShaderNodeMath"); gain.operation = "MULTIPLY_ADD"; gain.inputs[1].default_value = .8; gain.inputs[2].default_value = .35
    L.new(bw.outputs[0], gain.inputs[0])
    mix.inputs[7].default_value = (*lin(color), 1); L.new(gain.outputs[0], mix.inputs[6]); L.new(mix.outputs[2], P.inputs["Base Color"])
    if "rough" in t:
        r = nt.nodes.new("ShaderNodeTexImage"); r.image = bpy.data.images.load(t["rough"], check_existing=True); r.image.colorspace_settings.name = "Non-Color"
        L.new(mp.outputs[0], r.inputs[0]); L.new(r.outputs[0], P.inputs["Roughness"])
    if "nor" in t:
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(t["nor"], check_existing=True); n.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = normal
        L.new(mp.outputs[0], n.inputs[0]); L.new(n.outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], P.inputs["Normal"])
    P.inputs["Sheen Weight"].default_value = sheen; P.inputs["Sheen Tint"].default_value = (*lin(color, 1.6), 1)
    _MATS[key] = m
    return m


def surface(name, asset_name, scale=1.0, tint=None, normal=1.0, rough=None):
    key = (name, asset_name, tint)
    if key in _MATS: return _MATS[key]
    t = ph.texture(asset_name); m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; P = nt.nodes["Principled BSDF"]; L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    L.new(tc.outputs["UV"], mp.inputs["Vector"])
    d = nt.nodes.new("ShaderNodeTexImage"); d.image = bpy.data.images.load(t["diff"], check_existing=True); L.new(mp.outputs[0], d.inputs[0])
    if tint:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1); L.new(d.outputs[0], mix.inputs[6]); L.new(mix.outputs[2], P.inputs["Base Color"])
    else:
        L.new(d.outputs[0], P.inputs["Base Color"])
    if rough is not None:
        P.inputs["Roughness"].default_value = rough
    elif "rough" in t:
        r = nt.nodes.new("ShaderNodeTexImage"); r.image = bpy.data.images.load(t["rough"], check_existing=True); r.image.colorspace_settings.name = "Non-Color"
        L.new(mp.outputs[0], r.inputs[0]); L.new(r.outputs[0], P.inputs["Roughness"])
    if "nor" in t:
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(t["nor"], check_existing=True); n.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = normal
        L.new(mp.outputs[0], n.inputs[0]); L.new(n.outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], P.inputs["Normal"])
    _MATS[key] = m
    return m


def flat(name, color, rough=.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; P = m.node_tree.nodes["Principled BSDF"]
    P.inputs["Base Color"].default_value = (*lin(color), 1); P.inputs["Roughness"].default_value = rough; P.inputs["Metallic"].default_value = metal
    return m


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o


def mesh_obj(name, bm, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new(name, me))
    if mat: me.materials.append(mat)
    return o


# ————————————————————————————————————————— people —————————————————————————————————————————
ROLE_DEFAULT = {  # robe colour, under-garment, hat by role (the 3D kit's roles)
    "quynh": ("#3b4a6b", "#e8dfc8", "khan"), "chua": ("#7a1f1f", "#e8d9b0", "khanvan"), "vuaLe": ("#b8862a", "#efe0b0", "crown"),
    "quanVan": ("#283a5a", "#e6dcc4", "khanvan"), "coDiem": ("#7a4a3a", "#efe4cc", "none"), "linh": ("#5a3a26", "#d8c8a6", "nondau"),
    "dan": ("#6a4a2e", "#d8c4a0", "khan"),
}


def build_person(key, c, home, yaw):
    col = c.get("colors", {}) or {}
    female = c.get("role") == "coDiem" or bool(col.get("female"))
    age_k = float(col.get("age", 0) or 0)                       # kit: 0 young adult … 1 old
    b = HumanService.create_human()
    b.name = key
    macros = dict(gender=0.0 if not female else 1.0, age=(.52 if female else .56) + .38 * min(1, age_k), african=0.0, caucasian=.08, asian=.92,
                  muscle=.58 if not female else .5, weight=.5 + .25 * (float(col.get("heavy", 1) or 1) - 1) * 4,
                  height=.5 + (float(col.get("height", 1) or 1) - 1) * 2 - (.08 if female else 0), proportions=.8 if (c.get("hero") or c.get("pretty")) else .5)
    for k, v in macros.items():
        HOP.set_value(k, max(0.0, min(1.0, v)), entity_reference=b)
    TargetService.reapply_macro_details(b)
    face_variety(b, key, age_k)                                  # before any proxy is fitted to the face
    rig = HumanService.add_builtin_rig(b, "default")
    band = "young" if age_k < .3 else "middleage" if age_k < .7 else "old"
    skin = f"{band}_asian_{'female' if female else 'male'}"
    HumanService.set_character_skin(asset(f"{skin}/{skin}.mhmat", "skins"), b, skin_type="ENHANCED_SSS")
    hair = "rehmanpolanski_hair_bun_brown/rehmanpolanski_hair_bun_brown.mhclo" if female else "short02/short02.mhclo"
    parts = [("eyes", "high-poly.mhclo", "Eyes"), ("eyebrows", "eyebrow001.mhclo" if not female else "eyebrow010.mhclo", "Eyebrows"),
             ("eyelashes", "eyelashes01.mhclo" if not female else "eyelashes02.mhclo", "Eyelashes"),
             ("teeth", "teeth_base.mhclo", "Teeth"), ("tongue", "tongue01.mhclo", "Tongue"), ("hair", hair, "Hair")]
    kids = []
    for sub, f, t in parts:
        try:
            kids.append(HumanService.add_mhclo_asset(asset(f, sub), b, asset_type=t, subdiv_levels=1))
        except FileNotFoundError as e:
            print("asset missing:", e)
    for o in kids:                                               # Vietnamese hair and brows are black
        if o and o.name.split(".")[-1] in ("short02", "rehmanpolanski_hair_bun_brown", "eyebrow001", "eyebrow010"): darken(o)
    darken(b, value=.97 if female else .87, sat=1.0)                       # a little sun: value only, saturation as scanned
    FaceService.load_targets(b, load_microsoft_visemes=True, load_arkit_faceunits=True)
    FaceService.interpolate_targets(b)                           # eyebrows, lashes, teeth follow the face keys
    robe, inner, hat = ROLE_DEFAULT.get(c.get("role"), ROLE_DEFAULT["dan"])
    robe = col.get("robe", robe); hat = col.get("hat", hat if not female else "none")
    g = garment(b, f"{key}.ao", fabric(f"{key}.ao", robe))
    if not female or col.get("sashCol"):
        sash(b, rig, f"{key}.sash", col.get("sashCol", "#2a221a"))
    collar(rig, f"{key}.co", col.get("inner", inner))
    if not female and (c.get("role") in ("quanVan", "vuaLe", "chua", "linh") or age_k >= .4 or col.get("beard")):
        mustache(rig, f"{key}.ria", droop=.012 + .01 * age_k)
    if hat in ("khan", "khanvan"):
        headwrap(rig, f"{key}.khan", col.get("hatCol", "#1a1614"), tall=1.55 if hat == "khanvan" else 1.25)
    elif hat == "nondau":
        conical(rig, f"{key}.non")
    elif hat in ("osa", "xungthien", "binhthien", "crown"):
        mandarin(rig, f"{key}.mu", col.get("hatCol", "#141212"), crown=hat == "crown")
    rig.location = home; rig.rotation_euler.z = yaw
    bpy.context.view_layer.update()
    head = rig.matrix_world @ rig.pose.bones["head"].head
    shape = b.data.shape_keys.key_blocks
    faces = [o for o in [b, *kids] if o and o.data and getattr(o.data, "shape_keys", None)]
    return {"key": key, "c": c, "female": female, "rig": rig, "body": b, "faces": faces, "home": Vector(home), "yaw": yaw,
            "head": Vector((home[0], home[1], head.z + .06)), "keys": shape}


def garment(body, name, mat):
    """A tunic and trousers made from MakeHuman's tights and skirt helper geometry: it follows the rig and the body shape."""
    g = body.copy(); g.data = body.data.copy(); g.name = name; body.users_collection[0].objects.link(g)
    if g.data.shape_keys:                                        # the face keys are not needed on cloth
        for kb in list(g.data.shape_keys.key_blocks)[1:]:
            if not kb.name.startswith("$md"): g.shape_key_remove(kb)
    for md in list(g.modifiers):
        if md.type == "MASK": g.modifiers.remove(md)
    keep = {g.vertex_groups[n].index for n in ("helper-tights", "helper-skirt") if n in g.vertex_groups}
    bm = bmesh.new(); bm.from_mesh(g.data); dl = bm.verts.layers.deform.active
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not any(i in keep for i in v[dl].keys())], context="VERTS")
    bm.to_mesh(g.data); bm.free()
    g.data.materials.clear(); g.data.materials.append(mat)
    for p in g.data.polygons: p.use_smooth = True
    sm = g.modifiers.new("soft", "SMOOTH"); sm.factor = .9; sm.iterations = 6          # cloth, not anatomy
    dp = g.modifiers.new("loose", "DISPLACE"); dp.strength = .016; dp.mid_level = 0
    so = g.modifiers.new("thick", "SOLIDIFY"); so.thickness = .005; so.offset = 1
    sd = g.modifiers.new("sub", "SUBSURF"); sd.levels = sd.render_levels = 1
    return g


def _bone_obj(o, rig, bone, m_world):
    o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone; o.matrix_world = m_world


def torus_bm(bm, R, r, z=0.0, segs=48, rsegs=12, wob=0.0, seed=0):
    """Ring of radius R and tube r around Z at height z; wob adds small pleat waves."""
    rows = []
    for i in range(segs):
        u = 2 * math.pi * i / segs; w = 1 + wob * math.sin(7 * u + seed) * .5 + wob * math.sin(13 * u + 2 * seed) * .3
        row = []
        for j in range(rsegs):
            v = 2 * math.pi * j / rsegs; rr = r * w
            row.append(bm.verts.new(((R + rr * math.cos(v)) * math.cos(u), (R + rr * math.cos(v)) * math.sin(u), z + rr * math.sin(v))))
        rows.append(row)
    for i in range(segs):
        for j in range(rsegs):
            a, b2 = rows[i], rows[(i + 1) % segs]
            bm.faces.new((a[j], b2[j], b2[(j + 1) % rsegs], a[(j + 1) % rsegs]))


def headwrap(rig, name, color, tall=1.3):
    """Khăn xếp / khăn vấn: wraps of cloth around the skull, resting on the forehead, top of the head left open."""
    bm = bmesh.new(); n = 3 if tall < 1.4 else 4                  # flat pleats: tube .0085, one ring every 11.5 mm
    for k in range(n):
        torus_bm(bm, .081 + .0015 * k, .0085, z=.0115 * k, wob=.05, seed=k * 1.7)
    zt = .0115 * (n - 1) + .008                                  # cloth crown over the top ring: no hair shows through
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=16, radius=1.0,
                              matrix=Matrix.Translation((0, 0, zt)) @ Matrix.Diagonal((.08, .08, .03, 1)))
    o = mesh_obj(name, bm, fabric(name, color, scale=4, sheen=.06, normal=1.2))
    sd = o.modifiers.new("s", "SUBSURF"); sd.levels = sd.render_levels = 1
    hb = rig.pose.bones["head"]; top = rig.matrix_world @ hb.tail
    # lowest ring on the hairline, well above the brows; a slight back tilt shows the forehead
    m = Matrix.Translation(top + Vector((0, -.002, -.052))) @ Euler((math.radians(4), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((1.0, 1.16, 1.0, 1))
    _bone_obj(o, rig, "head", m)
    return o


def collar(rig, name, color):
    """The light standing collar of the inner shirt, as on every áo of the period."""
    bm = bmesh.new(); torus_bm(bm, .058, .0075, segs=40, rsegs=10)
    o = mesh_obj(name, bm, fabric(name, color, scale=8, sheen=.1, normal=.4))
    nb = rig.pose.bones["neck01"]; p = rig.matrix_world @ (nb.tail + (nb.tail - nb.head) * .25)
    _bone_obj(o, rig, "neck01", Matrix.Translation(p + Vector((0, -.008, 0))) @ Euler((math.radians(14), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((1.0, 1.12, 1.0, 1)))
    return o


def mustache(rig, name, droop=.015):
    """A thin drooping ria (moustache) under the nose, two tapered strands from the philtrum."""
    bm = bmesh.new()
    lip = rig.pose.bones["oris04.L"]; base = rig.matrix_world @ lip.head
    fwd = (rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    for sx in (-1, 1):
        pts = []
        for i in range(9):
            u = i / 8
            # from under the nose, out over the lip corners, following the face back so it never sticks out in profile
            pts.append(base + Vector((sx * (.003 + .024 * u), 0, .009 - droop * u * u)) + fwd * (.005 - .02 * u * u))
        prev = None
        for i, pt in enumerate(pts):
            r = .0034 * (1 - .7 * i / 8); ring = []
            for j in range(6):
                a = 2 * math.pi * j / 6; ring.append(bm.verts.new(pt + Vector((0, math.cos(a) * r, math.sin(a) * r))))
            if prev:
                for j in range(6): bm.faces.new((prev[j], ring[j], ring[(j + 1) % 6], prev[(j + 1) % 6]))
            prev = ring
    o = mesh_obj(name, bm, flat(name, "#0e0c0b", rough=.55))
    _bone_obj(o, rig, "head", o.matrix_world.copy())
    return o


FACE_POOL = [("head", "head-oval"), ("head", "head-square"), ("head", "head-round"), ("head", "head-rectangular"), ("head", "head-diamond"),
             ("head", "head-fat-incr"), ("nose", "nose-hump-incr"), ("nose", "nose-flaring-incr"), ("nose", "nose-greek-incr"),
             ("chin", "chin-prognathism-incr"), ("chin", "chin-height-incr"), ("chin", "chin-bones-incr"), ("cheek", "l-cheek-bones-incr"),
             ("forehead", "forehead-scale-vert-incr"), ("mouth", "mouth-scale-horiz-incr"), ("eyebrows", "eyebrows-angle-down")]


def face_variety(b, key, age_k=0.0):
    """Three or four face targets picked and weighted from the character's name, so no two people share a face."""
    import random
    rnd = random.Random(int(hashlib.md5(key.encode()).hexdigest()[:8], 16))
    root = os.path.join(os.path.dirname(TargetService.__module__ and sys.modules[TargetService.__module__].__file__), "..", "data", "targets")
    picks = rnd.sample(FACE_POOL, 4); done = []
    for sub, t in picks:
        f = os.path.join(root, sub, t + ".target.gz")
        if os.path.exists(f):
            w = round(rnd.uniform(.25, .7), 2); TargetService.load_target(b, f, weight=w); done.append(f"{t}={w}")
    if age_k > 0:                                                # lines and hollows that come with age
        f = os.path.join(root, "head", "head-age-incr.target.gz")
        if os.path.exists(f): TargetService.load_target(b, f, weight=min(1.0, .3 + age_k)); done.append(f"head-age-incr={min(1.0, .3 + age_k):.2f}")
    print(f"{key}: face {', '.join(done)}", flush=True)


def darken(o, value=.16, sat=.55):
    """Hue/saturation step after the diffuse texture: brown MakeHuman hair becomes near-black."""
    trees = []
    for m in o.data.materials:
        if m and m.node_tree:
            trees.append(m.node_tree); trees += [n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree]
    for nt in trees:
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and "diffuse" in n.name.lower()), None)
        if not tex: continue
        hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Value"].default_value = value; hs.inputs["Saturation"].default_value = sat
        for l in [l for l in nt.links if l.from_node == tex and l.from_socket.name == "Color"]:
            to = l.to_socket; nt.links.remove(l); nt.links.new(hs.outputs["Color"], to)
        nt.links.new(tex.outputs["Color"], hs.inputs["Color"])


def conical(rig, name):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=.26, radius2=.004, depth=.16)
    o = mesh_obj(name, bm, surface(name, "bamboo_wall", scale=2, tint=(.9, .8, .55), normal=.4))
    hb = rig.pose.bones["head"]; top = rig.matrix_world @ hb.tail
    _bone_obj(o, rig, "head", Matrix.Translation(top + Vector((0, 0, .06))))
    return o


def mandarin(rig, name, color, crown=False):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=.1, radius2=.095, depth=.13)
    mat = flat(name, color, rough=.45) if not crown else flat(name, "#b8862a", rough=.3, metal=.8)
    o = mesh_obj(name, bm, mat)
    for s in (-1, 1):                                            # the two wings of the court hat
        w = bmesh.new(); bmesh.ops.create_cube(w, size=1)
        bmesh.ops.scale(w, vec=(.16, .01, .045), verts=w.verts); bmesh.ops.translate(w, vec=(s * .17, .05, .03), verts=w.verts)
        wo = mesh_obj(name + f".wing{s}", w, mat); wo.parent = o
    hb = rig.pose.bones["head"]; top = rig.matrix_world @ hb.tail
    _bone_obj(o, rig, "head", Matrix.Translation(top + Vector((0, .01, .02))))
    return o


def sash(body, rig, name, color):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=.165, radius2=.16, depth=.05)
    o = mesh_obj(name, bm, fabric(name, color, scale=4))
    so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .01
    sp = rig.pose.bones["spine05"]; at = rig.matrix_world @ sp.head
    m = Matrix.Translation(at + Vector((0, 0, .04))) @ Matrix.Diagonal((1.0, .82, 1.0, 1))
    _bone_obj(o, rig, "spine05", m)
    return o


# ————————————————————————————————————————— sets —————————————————————————————————————————
def place_model(asset_name, loc, rot=0.0, scale=1.0):
    path = ph.model(asset_name)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in objs if o.parent is None]
    for r in roots:
        r.location = Vector(loc) + r.location; r.rotation_euler.z += rot; r.scale = [x * scale for x in r.scale]
    return objs


def box(name, size, loc, mat, rot=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    o = mesh_obj(name, bm, mat, smooth=False); o.location = loc; o.rotation_euler.z = rot
    bpy.context.view_layer.objects.active = o
    o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=1.0); bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False)
    return o


def build_village(C):
    """Thanh Hóa village yard: packed earth, a clay-walled house with a tiled roof, bamboo fence, trees, baskets."""
    gm = surface("dat", "brown_mud_dry", scale=10, normal=1.0)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(C.x, C.y, 0)); g = bpy.context.object; g.data.materials.append(gm)
    wall = surface("tuong", "clay_plaster", scale=2.5, tint=(.95, .86, .7)); roof = surface("ngoi", "clay_roof_tiles", scale=1.5, normal=1.2)
    tre = surface("tre", "bamboo_wall", scale=1.5, tint=(.9, .85, .7)); go = surface("go", "dark_wooden_planks", scale=2)
    hx, hy = C.x - 1.2, C.y + 4.2                               # house behind the actors, slightly left
    box("nha", (6.5, 3.2, 2.6), (hx, hy, 1.3), wall)
    box("cua", (1.1, .06, 2.0), (hx + .4, hy - 1.61, 1.0), go)
    for s in (-1, 1):
        r = box(f"mai{s}", (7.2, 2.3, .14), (hx, hy + s * .95, 3.05), roof); r.rotation_euler.x = s * math.radians(-32)
    box("hien", (7.0, .25, .25), (hx, hy - 1.9, 2.45), go)
    for i in range(9):                                           # bamboo fence on the right
        box(f"rao{i}", (.07, .07, 1.5), (C.x + 2.6 + i * .35, C.y + 1.6 + i * .12, .75), tre)
    box("raoN1", (3.2, .05, .06), (C.x + 4.0, C.y + 2.1, 1.2), tre, rot=.33); box("raoN2", (3.2, .05, .06), (C.x + 4.0, C.y + 2.1, .55), tre, rot=.33)
    for name, loc, rot, sc in (("island_tree_01", (C.x + 4.5, C.y + 6.0, 0), .4, 1.0), ("island_tree_02", (C.x - 5.5, C.y + 6.5, 0), 1.3, 1.0),
                               ("wicker_basket_01", (C.x - 2.2, C.y + 2.3, 0), .3, 1.0), ("wooden_bucket_01", (C.x - 1.7, C.y + 2.5, 0), 0, 1.0),
                               ("chinese_stool", (C.x + 1.6, C.y + 2.6, 0), .5, 1.0), ("ceramic_pot", (C.x - 2.6, C.y + 2.8, 0), 0, 1.0),
                               ("grass_medium_01", (C.x + 2.2, C.y + .8, 0), 0, 1.0), ("grass_medium_02", (C.x - 2.4, C.y + 1.0, 0), 1.0, 1.0)):
        try:
            place_model(name, loc, rot, sc)
        except Exception as e:
            print("model skipped", name, e)
    hay = bmesh.new(); bmesh.ops.create_cone(hay, cap_ends=True, segments=32, radius1=1.0, radius2=.15, depth=1.9)
    h = mesh_obj("rom", hay, surface("rom", "brown_mud_dry", scale=3, tint=(1.0, .82, .45), normal=2.0)); h.location = (C.x + 3.4, C.y + 4.2, .95)


SKY = {"noon": ("kloofendal_48d_partly_cloudy_puresky", 1.0, 62, 3.2), "golden": ("kloofendal_48d_partly_cloudy_puresky", .8, 18, 2.6),
       "morning": ("kloofendal_48d_partly_cloudy_puresky", .9, 35, 2.8), "afternoon": ("kloofendal_48d_partly_cloudy_puresky", .9, 40, 3.0)}


def lights(time_of_day, C):
    sky, strength, elev, sun_e = SKY.get(time_of_day, SKY["noon"])
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(ph.hdri(sky, "2k"))
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = strength; nt.links.new(e.outputs[0], bg.inputs[0])
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = sun_e; sun.angle = math.radians(2.5); sun.color = (1.0, .95, .86)
    so = link(bpy.data.objects.new("sun", sun)); so.rotation_euler = (math.radians(90 - elev), 0, math.radians(-40))
    fill = bpy.data.lights.new("fill", "AREA"); fill.energy = 90; fill.size = 2.5; fill.color = (.85, .9, 1.0)
    fo = link(bpy.data.objects.new("fill", fill)); fo.location = (C.x - 2.2, C.y - 2.6, 2.2)
    fo.rotation_euler = (Vector((C.x, C.y, 1.3)) - fo.location).to_track_quat("-Z", "Y").to_euler()
    rim = bpy.data.lights.new("rim", "AREA"); rim.energy = 140; rim.size = 1.2; rim.color = (1.0, .9, .78)
    ro = link(bpy.data.objects.new("rim", rim)); ro.location = (C.x + 1.5, C.y + 2.5, 2.6)
    ro.rotation_euler = (Vector((C.x, C.y, 1.4)) - ro.location).to_track_quat("-Z", "Y").to_euler()


# ————————————————————————————————————————— acting —————————————————————————————————————————
def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def set_bone_dir(rig, name, d_arm):
    """Point a bone along a direction in armature space, from its current (posed) head."""
    b = rig.data.bones[name]; pb = rig.pose.bones[name]
    d = Vector(d_arm).normalized(); rest_dir = (b.tail_local - b.head_local).normalized()
    q = rest_dir.rotation_difference(d) @ b.matrix_local.to_quaternion()
    m = q.to_matrix().to_4x4(); m.translation = pb.matrix.translation.copy()
    pb.matrix = m


def rot_bone(rig, name, axis_arm, angle):
    pb = rig.pose.bones[name]; M = pb.matrix.copy(); piv = M.translation.copy()
    pb.matrix = Matrix.Translation(piv) @ Matrix.Rotation(angle, 4, Vector(axis_arm)) @ Matrix.Translation(-piv) @ M


def arm(side, out, fwd, up):
    return Vector((side * out, -fwd, up))


# arm targets in the character's own space: (upper arm dir, forearm dir) per side, L = +1, R = -1
REST = {"u": (.22, .06, -1), "l": (.12, .3, -1)}
GEST = {
    "stand": {}, "talk": {"R": ((.35, .5, -.75), (.15, 1, .35))},
    "point": {"R": ((.2, 1, -.12), (.08, 1, .05))},
    "offer": {"R": ((.12, .75, -.65), (.02, 1, .08)), "L": ((.12, .6, -.75), (.05, 1, .05))},
    "take": {"R": ((.14, .7, -.7), (.02, 1, .12)), "L": ((.14, .7, -.7), (.02, 1, .12))},
    "shocked": {"R": ((.45, .35, -.75), (.25, .35, .95)), "L": ((.45, .35, -.75), (.25, .35, .95))},
    "think": {"R": ((.15, .55, -.8), (-.35, .3, .95))},
    "angry": {"R": ((.25, .25, -.95), (.1, 1, -.05)), "L": ((.25, .25, -.95), (.1, 1, -.05))},
    "shrug": {"R": ((.45, .12, -.88), (.85, .5, .25)), "L": ((.45, .12, -.88), (.85, .5, .25))},
    "wave": {"R": ((.7, .2, .3), (.2, 0, 1))},
    "proud": {"R": ((.75, -.15, -.65), (-.7, -.1, -.45)), "L": ((.75, -.15, -.65), (-.7, -.1, -.45))},
    "whisper": {"R": ((.1, .55, -.8), (-.3, .2, 1))},
    "bow": {"R": ((.12, .45, -.88), (-.6, .75, .1)), "L": ((.12, .45, -.88), (-.6, .75, .1))},
    "laugh": {"R": ((.18, .25, -.95), (-.5, .8, .1)), "L": ((.18, .25, -.95), (-.5, .8, .1))},
}
BODY = {"bow": (.32, -.18), "angry": (.12, .02), "laugh": (-.12, -.15), "whisper": (.14, .05), "shocked": (-.1, -.12), "proud": (-.06, -.08),
        "offer": (.08, 0), "take": (.06, 0), "think": (.04, .1)}
FACE = {"neutral": {}, "impatient": {"browDownLeft": .55, "browDownRight": .55, "mouthPressLeft": .35, "mouthPressRight": .35},
        "hungry": {"mouthSmileLeft": .25, "mouthSmileRight": .25, "eyeWideLeft": .25, "eyeWideRight": .25},
        "humble": {"browInnerUp": .55, "mouthSmileLeft": .2, "mouthSmileRight": .2, "eyeLookDownLeft": .25, "eyeLookDownRight": .25},
        "sly": {"mouthSmileLeft": .65, "mouthSmileRight": .25, "eyeSquintLeft": .45, "eyeSquintRight": .3, "browDownRight": .35, "browOuterUpLeft": .25},
        "savor": {"mouthSmileLeft": .8, "mouthSmileRight": .8, "eyeSquintLeft": .5, "eyeSquintRight": .5, "cheekSquintLeft": .45, "cheekSquintRight": .45},
        "curious": {"browOuterUpLeft": .5, "browOuterUpRight": .5, "browInnerUp": .35, "eyeWideLeft": .2, "eyeWideRight": .2},
        "stunned": {"eyeWideLeft": .85, "eyeWideRight": .85, "browInnerUp": .65, "browOuterUpLeft": .6, "browOuterUpRight": .6, "jawOpen": .28},
        "sheepish": {"mouthSmileLeft": .35, "mouthSmileRight": .3, "browInnerUp": .45, "eyeLookDownLeft": .3, "eyeLookDownRight": .3, "mouthPressLeft": .2}}
VIS = {"A": {"p_b_m_21": 1.0}, "B": {"k_g_ng_20": .55, "d_t_n_19": .45}, "C": {"ey_eh_uh_04": .85}, "D": {"aa_02": 1.0},
       "E": {"er_05": .5, "ao_03": .5}, "F": {"w_uw_07": 1.0}, "G": {"f_v_18": 1.0}, "H": {"l_14": 1.0}, "X": {}}
FACE_KEYS = sorted({k for d in list(FACE.values()) + list(VIS.values()) for k in d} | {"eyeBlinkLeft", "eyeBlinkRight", "jawOpen"})


class Director:
    def __init__(self, tl, vis, people, props):
        self.tl, self.vis, self.P, self.props = tl, vis, people, props
        self.lines = tl["lines"]

    def line_at(self, T):
        return next((L for L in self.lines if L["t0"] <= T <= L["t1"]), None)

    def last_line(self, T):
        prev = [L for L in self.lines if L["t0"] <= T]
        return prev[-1] if prev else self.lines[0]

    def last_by(self, T, k):
        prev = [L for L in self.lines if L["t0"] <= T and L["speaker"] == k]
        return prev[-1] if prev else None

    def visemes(self, k, T):
        L = self.line_at(T)
        if not L or L["speaker"] != k: return {}
        cues = self.vis.get(L["id"], []); t = T - L["t0"]; out = {}
        for c in cues:                                            # 60 ms cross-fade between mouth shapes (coarticulation)
            w = ease((t - c["start"] + .03) / .06) * (1 - ease((t - c["end"] + .03) / .06))
            for n, v in VIS.get(c["value"], {}).items(): out[n] = max(out.get(n, 0), v * w)
        env = L.get("lip", {}).get("env") or []
        if env:
            i = min(len(env) - 1, int(t * L["lip"]["fps"])); amp = .55 + .6 * env[i]
            out = {n: min(1.0, v * amp) for n, v in out.items()}
        return out

    def pose(self, T):
        P = self.last_line(T); punch = self.tl.get("punch")
        for k, X in self.P.items():
            rig = X["rig"]
            for pb in rig.pose.bones:
                pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)
            bpy.context.view_layer.update()
            my = self.last_by(T, k); act, face, k1 = "stand", "sly" if X["c"].get("hero") else "neutral", 1.0
            if my and T <= my["t1"] + .7:
                act, face = my.get("action", "stand"), my.get("face", "neutral")
                k1 = ease((T - my["t0"] + .2) / .45) * (1 - ease((T - my["t1"] - .25) / .45))
            elif P["speaker"] != k and P["speaker"] != "narrator":
                face = "curious"
                if P["id"] == punch and T > P["t1"] - .2:
                    act, face, k1 = "shocked", "stunned", ease((T - P["t1"] + .2) / .4)
            # body lean, then the head toward whoever speaks
            lean, back = BODY.get(act, (0, 0))
            breath = .012 * math.sin(T * 1.7 + stable(k) * 6)
            rot_bone(rig, "spine03", (1, 0, 0), (lean * .5 + breath) * k1 if act != "stand" else breath)
            bpy.context.view_layer.update()
            rot_bone(rig, "spine01", (1, 0, 0), lean * .5 * k1)
            bpy.context.view_layer.update()
            tgt = None
            if P["speaker"] == k: tgt = P.get("listener") if P.get("listener") in self.P else None
            elif P["speaker"] in self.P: tgt = P["speaker"]
            turn = 0.0
            if tgt:
                d = self.P[tgt]["home"] - X["home"]; want = math.atan2(d.x, -d.y)
                turn = math.atan2(math.sin(want - X["yaw"]), math.cos(want - X["yaw"]))
                turn = max(-.8, min(.8, turn))
            nod = back * k1 + .025 * math.sin(T * 2.1 + stable(k, "n") * 5) * (1 if P["speaker"] == k else .4)
            rot_bone(rig, "neck02", (0, 0, 1), turn * .45); bpy.context.view_layer.update()
            rot_bone(rig, "head", (0, 0, 1), turn * .45); bpy.context.view_layer.update()
            rot_bone(rig, "head", (1, 0, 0), nod); bpy.context.view_layer.update()
            # arms: upper arm then forearm, blended from rest to the gesture
            g = GEST.get(act, {})
            for side, s in (("L", 1), ("R", -1)):
                u0, l0 = REST["u"], REST["l"]; u1, l1 = g.get(side, (u0, l0))
                wob = (.05 * math.sin(T * 5.3 + s) if act == "talk" and side == "R" else 0) + (.12 * math.sin(T * 9) if act == "wave" and side == "R" else 0)
                u = [lerp(a, b, k1) for a, b in zip(u0, u1)]; l = [lerp(a, b, k1) for a, b in zip(l0, l1)]
                set_bone_dir(rig, f"upperarm01.{side}", arm(s, u[0], u[1], u[2])); bpy.context.view_layer.update()
                set_bone_dir(rig, f"lowerarm01.{side}", arm(s, l[0] + wob, l[1], l[2] + wob)); bpy.context.view_layer.update()
            curl = .35 + (.55 if act in ("angry", "proud") else 0) * k1
            for side in ("L", "R"):
                for f in range(2, 6):
                    for j in (1, 2, 3):
                        n = f"finger{f}-{j}.{side}"
                        if n in rig.pose.bones:
                            pb = rig.pose.bones[n]; pb.rotation_mode = "XYZ"; pb.rotation_euler = (curl * (.5 if j == 1 else .8), 0, 0)
            # face: expression + visemes + blinks
            want = {n: 0.0 for n in FACE_KEYS}
            for n, v in FACE.get(face, {}).items(): want[n] = v * (k1 if face != "neutral" else 1)
            for n, v in self.visemes(k, T).items(): want[n] = max(want.get(n, 0), v)
            ph_ = (T + stable(k, "b") * 4) % (3.1 + stable(k, "p") * 1.6)
            blink = 1 - abs(ph_ - .08) / .08 if ph_ < .16 else 0
            want["eyeBlinkLeft"] = max(want["eyeBlinkLeft"], blink); want["eyeBlinkRight"] = max(want["eyeBlinkRight"], blink)
            for o in X["faces"]:
                kb = o.data.shape_keys.key_blocks
                for n, v in want.items():
                    if n in kb: kb[n].value = v
        bpy.context.view_layer.update()


# ————————————————————————————————————————— cameras —————————————————————————————————————————
class Cams:
    def __init__(self, tl, people, center, d):
        self.tl, self.P, self.center, self.D = tl, people, center, d
        cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.dof.use_dof = True
        self.o = link(bpy.data.objects.new("cam", cam)); bpy.context.scene.camera = self.o

    def shot(self, T):
        return next((s for s in self.tl["shots"] if s["t0"] <= T < s["t1"]), self.tl["shots"][-1])

    def partner(self, k, T):
        P = self.D.last_line(T)
        if P["speaker"] == k and P.get("listener") in self.P: return P["listener"]
        others = [x for x in self.P if x != k]
        return min(others, key=lambda x: (self.P[x]["home"] - self.P[k]["home"]).length) if others else None

    def blocked(self, k, pos):
        X = self.P[k]["home"]
        for o, Y in self.P.items():
            if o == k: continue
            a = Vector((pos.x - X.x, pos.y - X.y)); q = Vector((Y["home"].x - X.x, Y["home"].y - X.y)); L2 = a.length_squared
            t = max(0.0, min(1.0, q.dot(a) / L2)) if L2 else 0
            if t * math.sqrt(L2) < .3: continue
            if (q - a * t).length < .5: return True
        return False

    def mcu(self, k, T, dist, low=0.0, up=0.0):
        X = self.P[k]; head = X["head"]; p = self.partner(k, T)
        if p:
            d = (self.P[p]["home"] - X["home"]); d.z = 0; d.normalize()
        else:
            d = Vector((math.sin(X["yaw"]), -math.cos(X["yaw"]), 0))
        pos = None
        for a in (.5, .7, .9, 1.1, 1.3, 1.5):                     # swing off the partner line, toward the audience (−y), until clear
            cands = sorted((Matrix.Rotation(sgn * a, 3, "Z") @ d for sgn in (1, -1)), key=lambda v: v.y)
            for dd in cands:
                if dd.y > .25: continue                           # never from behind the set
                cand = X["home"] + dd * dist; cand.z = head.z - .03 - low
                if not self.blocked(k, cand): pos = cand; break
            if pos: break
        if pos is None:
            pos = X["home"] + Vector((0, -dist, 0)); pos.z = head.z - .03 - low
        tgt = head + Vector((0, 0, -.09 + up))
        return pos, tgt, 60, dist, 2.2

    def at(self, T):
        sh = self.shot(T); u = ease((T - sh["t0"]) / max(.6, sh["t1"] - sh["t0"])); kind, _, who = sh["cam"].partition(":")
        if kind in ("hook", "mcu", "push") and who in self.P:
            if kind == "hook":
                k = 1 - (1 - min(1.0, (T - sh["t0"]) / 2.4)) ** 3
                pos, tgt, lens, f, fs = self.mcu(who, T, lerp(3.4, 1.25, k), lerp(.25, .05, k), lerp(.25, .1, k))
            elif kind == "push":
                pos, tgt, lens, f, fs = self.mcu(who, T, lerp(1.35, .95, u))
            else:
                pos, tgt, lens, f, fs = self.mcu(who, T, lerp(1.3, 1.2, u))
        elif kind == "two" and len(self.P) > 1:
            P = self.D.last_line(T); a = P["speaker"] if P["speaker"] in self.P else list(self.P)[0]; b = self.partner(a, T)
            A, B = self.P[a]["home"], self.P[b]["home"]; mid = (A + B) / 2; ax = B - A; sep = ax.length
            n = Vector((-ax.y, ax.x, 0)).normalized()
            if n.y > 0: n = -n
            n = Matrix.Rotation((-1 if ax.x > 0 else 1) * .65, 3, "Z") @ n
            dist = 2.0 + .9 * sep - .2 * u
            pos = mid + n * dist + Vector((0, 0, 1.45)); tgt = mid + Vector((0, 0, 1.2)); lens, f, fs = 42, dist, 2.8
        else:
            end = kind == "end"; dist = (4.3 if end else 3.6) + (.4 * u if end else 0)
            pos = self.center + Vector((0 if end else lerp(-.35, .35, u), -dist, 1.95 if end else 1.6)); tgt = self.center + Vector((0, .2, 1.05))
            lens, f, fs = 30, dist, 4.0
        c = self.o; c.location = pos; c.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        c.data.lens = lens; c.data.dof.focus_distance = max(.3, (tgt - pos).length - (.085 if lens >= 45 else 0)); c.data.dof.aperture_fstop = max(fs, 2.8)


# ————————————————————————————————————————— render —————————————————————————————————————————
def cycles(scene, w, h, spp):
    scene.render.engine = "CYCLES"; c = scene.cycles; c.device = "CPU"
    c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .05
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"
    c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 2; c.transparent_max_bounces = 8
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.use_light_tree = True
    c.seed = 7; c.use_animated_seed = False                     # fixed noise pattern: less shimmer after the denoiser
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
    scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_depth = "8"


def build(film, pack):
    tl = json.load(open(os.path.join(film, "timeline.json"), encoding="utf-8"))
    vis = json.load(open(os.path.join(film, "visemes.json"))) if os.path.exists(os.path.join(film, "visemes.json")) else {}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C = Vector((0, 0, 0))
    people = {}
    for k, c in tl["cast"].items():                              # three.js (x, y-up, z-to-camera) → Blender (x, −z, y)
        home = (c["p"][0] * 1.05, -c["p"][2] * 1.05, 0.0)
        people[k] = build_person(k, c, home, c["yaw"])
    center = sum((X["home"] for X in people.values()), Vector()) / max(1, len(people))
    {"village": build_village}.get(tl.get("set"), build_village)(center)
    lights(tl.get("time", "noon"), center)
    D = Director(tl, vis, people, {})
    return tl, people, D, Cams(tl, people, center, D)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film"); ap.add_argument("out"); ap.add_argument("--pack", default="")
    ap.add_argument("--ids", default=""); ap.add_argument("--stills", default="")
    ap.add_argument("--w", type=int, default=720); ap.add_argument("--h", type=int, default=1280); ap.add_argument("--spp", type=int, default=16)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    t0 = time.time(); tl, people, D, cams = build(a.film, a.pack); sc = bpy.context.scene
    cycles(sc, a.w, a.h, a.spp); fps = tl["fps"]
    print(f"bl_shorts: scene built in {time.time() - t0:.1f} s, {len(people)} people", flush=True)

    def frame(T, path):
        D.pose(T); cams.at(T); sc.render.filepath = path; bpy.ops.render.render(write_still=True)

    if a.stills:
        for T in [float(x) for x in a.stills.split(",")]:
            s = time.time(); frame(T, os.path.join(a.out, f"still_{T:06.2f}.png")); print(f"still {T}: {time.time() - s:.1f} s", flush=True)
        return
    seg = {s["id"]: s for s in json.load(open(os.path.join(a.film, "segments.json")))}
    for sid in [x for x in a.ids.replace(" ", ",").split(",") if x]:
        s = seg[sid]; f0, f1 = round(s["t0"] * fps), round(s["t1"] * fps); tmp = os.path.join(a.out, f".{sid}")
        os.makedirs(tmp, exist_ok=True); st = time.time()
        for i, f in enumerate(range(f0, f1)):
            p = os.path.join(tmp, f"{i:05d}.png")
            if not os.path.exists(p): frame(f / fps, p)
        vf = "scale=1080:1920:flags=lanczos,unsharp=5:5:0.45:5:5:0.0,format=yuv420p"
        ass = os.path.join(a.film, "overlay.ass")
        if os.path.exists(ass):                                   # titles and subtitles on film time
            vf = f"setpts=PTS+{s['t0']}/TB,ass={ass}:fontsdir={os.environ.get('FONTS_DIR', '/usr/share/fonts')},setpts=PTS-STARTPTS," + vf
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(tmp, "%05d.png"), "-vf", vf,
                        "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-r", str(fps), "-frames:v", str(f1 - f0),
                        os.path.join(a.out, f"{sid}.mp4")], check=True)
        n = f1 - f0; el = time.time() - st
        print(f"{sid}: {n} khung, {el:.0f} s ({el / max(1, n):.1f} s/khung)", flush=True)


if __name__ == "__main__":
    main()
