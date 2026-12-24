"""Sister Agnes, before the glitch: face, hair and shoulders, built with MPFB (MakeHuman).

As a module:   import agnes_human as A;  parts = A.build(A.DESIGN)
               parts = {'body','eyes','brows','lashes','hair'} -> plain meshes, no modifiers, metres, facing -Y.
               Objects are named Agnes_Body, Agnes_Eyes, Agnes_Brows, Agnes_Lashes, Agnes_Hair.
As a command:  blender -b -P agnes_human.py -- [--view front|three|profile] [--mood studio|landing]
               [--size 900] [--out file.png] [--variants file.json]
"""
import bpy, bmesh, sys, os, glob, json, math, copy
import numpy as np
from mathutils import Vector, Matrix
from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
from bl_ext.user_default.mpfb.services.targetservice import TargetService as TS
from bl_ext.user_default.mpfb.services.locationservice import LocationService as LS

USER, TARGETS = LS.get_user_data(), LS.get_mpfb_data('targets')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work')
NAMES = {'body': 'Agnes_Body', 'eyes': 'Agnes_Eyes', 'brows': 'Agnes_Brows', 'lashes': 'Agnes_Lashes', 'hair': 'Agnes_Hair'}

# A target name with '*' is applied to both sides (l-/r-, left/right), so the face stays even.
DESIGN = {
    'macros': {'gender': 0.0, 'age': .45, 'muscle': .45, 'weight': .42, 'proportions': .9, 'height': .55,
               'race': {'african': .05, 'asian': .15, 'caucasian': .8}},
    'targets': {                       # small steps away from the average woman
        'head/head-scale-horiz-decr': .5, 'head/head-oval': .15, 'head/head-scale-vert-decr': .12, 'head/head-age-decr': .12, 'head/head-fat-decr': .22,
        'cheek/*-cheek-bones-incr': .25, 'cheek/*-cheek-trans-up': .15,
        'chin/chin-width-decr': .2, 'chin/chin-bones-decr': .15, 'chin/chin-height-decr': .22, 'chin/chin-triangle': .08,
        'eyes/*-eye-scale-incr': .62, 'eyes/*-eye-trans-in': .3, 'eyes/*-eye-corner2-up': .15, 'eyes/*-eye-bag-decr': .3,
        'eyebrows/eyebrows-angle-up': .3,
        'nose/nose-scale-horiz-decr': .38, 'nose/nose-scale-vert-decr': .22, 'nose/nose-point-width-decr': .2, 'nose/nose-flaring-decr': .2,
        'nose/nose-scale-depth-decr': .15, 'nose/nose-point-up': .1,
        'mouth/mouth-cupidsbow-incr': .3, 'mouth/mouth-scale-horiz-decr': .35, 'mouth/mouth-lowerlip-volume-incr': .1, 'mouth/mouth-upperlip-volume-incr': .15,
        'expression/units/caucasian/eye-*-slit': .12,
        'expression/units/caucasian/mouth-corner-puller': .42,
        'ears/*-ear-wing-decr': .3, 'ears/*-ear-scale-decr': .45,
        'neck/measure-neck-circ-decr': .55, 'neck/neck-scale-horiz-decr': .35,
    },
    'skin': 'young_caucasian_female',
    'brows': 'mindfront_eyebrows_01',
    'lashes': 'mindfront_eyelashes_04',
    'hair': 'elvs_50s_updo',
    'hair_shape': {'crown': .012, 'squash': .5, 'lift': .003, 'tuck': .3, 'volume': .78, 'wisps': False, 'smooth': 1, 'baby_hairs': 1300, 'tendrils': 0, 'flyaways': 260},   # room for the cap; brow kept clear
    'eyes': 'brownlight',
    'colours': {                       # sRGB 0-1
        'skin': (.935, .742, .645), 'even': .7,
        'lips': (.74, .41, .42), 'lip_strength': .75,
        'contour': (.70, .46, .37), 'contour_strength': .08,
        'blush': (.86, .47, .44), 'blush_strength': .36,
        'concealer': .8, 'lid': (.62, .40, .34), 'lid_strength': .22, 'liner': (.10, .06, .05), 'liner_strength': .75,
        'hair': (.17, .095, .065), 'hair_contrast': 1.4,
        'brows': (.10, .065, .05), 'brow_alpha': .95, 'brow_powder': .25,
        'iris': (.43, .335, .235), 'iris_gain': 1.25, 'iris_size': 1.1, 'sclera': (.74, .715, .695),
    },
    'pose': {'head_tilt': 1.5, 'head_turn': 0, 'head_nod': 0, 'gaze_in': 1.5, 'arms_down': 25, 'shoulders_down': 5},
}

FINAL = True


# ---------------------------------------------------------------- build
def _asset(kind, name):
    f = glob.glob(f'{USER}/{kind}/{name}/*.mhclo')
    if not f:
        raise FileNotFoundError(f'{kind}/{name}')
    return f[0]


def _sides(name):
    if '*' not in name:
        return [name]
    pair = ('left', 'right') if 'expression' in name else ('l', 'r')
    return [name.replace('*', s) for s in pair]


def _apply_targets(body, targets):
    for name, w in targets.items():
        for n in _sides(name):
            if w:
                TS.load_target(body, os.path.join(TARGETS, n + '.target.gz'), weight=w)


def _pose(rig, p):
    """World-axis rotations (degrees) on the pose bones."""
    def turn(bone, axis, deg):
        if not deg:
            return
        pb = rig.pose.bones[bone]
        bpy.context.view_layer.update()
        m = pb.matrix.copy()
        r = Matrix.Rotation(math.radians(deg), 4, axis)
        t = Matrix.Translation(m.translation)
        pb.matrix = t @ r @ t.inverted() @ m
        bpy.context.view_layer.update()
    for side, s in (('L', 1), ('R', -1)):
        turn('clavicle.' + side, 'Y', s * p.get('shoulders_down', 0))
        turn('upperarm01.' + side, 'Y', s * p.get('arms_down', 0))
    for bone, k in (('neck02', .4), ('head', .6)):
        turn(bone, 'Z', k * p.get('head_turn', 0))
        turn(bone, 'Y', k * p.get('head_tilt', 0))
        turn(bone, 'X', k * p.get('head_nod', 0))
    for side in 'LR':       # the gaze stays on the camera
        turn('eye.' + side, 'X', -p.get('head_nod', 0) + p.get('gaze_up', 0))
        turn('eye.' + side, 'Z', -p.get('head_turn', 0) + (-1 if side == 'L' else 1) * p.get('gaze_in', 0))


def _finish(obj, name):
    """Freeze shape keys, mask and pose into a plain mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(obj.matrix_world)
    me.name = name
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for g in obj.vertex_groups:
        o.vertex_groups.new(name=g.name)
    me.shade_smooth()
    return o


def _shape_hair(obj, eyes, body, p):
    """Lower the bun so a cap can sit on the crown, clear the brow, drop the side wisps, round it off."""
    me, bm = obj.data, bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.active
    if not p['wisps']:              # the 50s updo keeps its wisps in their own strip of the texture
        gone = [f for f in bm.faces if all(l[uv].uv.x > .835 and l[uv].uv.y > .54 for l in f.loops)]
        # and a loose flat lining at the temples
        gone += [f for f in bm.faces if f.calc_center_median().y < -.02 and all(l[uv].uv.x < .3 and l[uv].uv.y > .56 for l in f.loops)]
        bmesh.ops.delete(bm, geom=gone, context='FACES')
    top = max(v.co.z for v in body.data.vertices)
    ez = sum(v.co.z for v in eyes.data.vertices) / len(eyes.data.vertices)
    z0 = top - p['crown']
    for v in bm.verts:
        c = v.co
        c.x *= 1 - .16 * max(0, min(1, (ez - .02 - c.z) / .03))      # nape: nothing sticks out behind the jaw
        if c.z > z0:
            c.z = z0 + (c.z - z0) * (p['squash'] + (1 - p['squash']) * math.exp(-(c.z - z0) / .012))
        c.x *= 1 - .22 * (1 - math.exp(-max(0, c.z - z0 + .01) / .02))
        f = max(0, min(1, (-c.y - .045) / .06)) * max(0, min(1, (ez + .085 - c.z) / .05))
        c.z += p['lift'] * f
    if p['tuck'] < 1:               # bring the front edge down to the skin, so the hair does not sit on her like a helmet
        ec = sum((v.co for v in eyes.data.vertices), Vector()) / len(eyes.data.vertices)
        mid, skin = Vector((0, ec.y + .085, ec.z + .02)), _bvh(body.data)
        info, bins = [], np.full(41, 9.)
        for v in bm.verts:
            d = (v.co - mid).normalized()
            az, el = math.atan2(d.x, -d.y), math.asin(d.z)
            i = int(round((az + 2) * 10))
            if 0 <= i <= 40:
                bins[i] = min(bins[i], el)
            info.append((v, d, az, el))
        bins = np.minimum(np.minimum(bins, np.roll(bins, 1)), np.roll(bins, -1))
        bins = np.convolve(np.pad(bins, 1, mode='edge'), (.25, .5, .25), 'valid')
        for v, d, az, el in info:
            hit = skin.ray_cast(mid + d * .3, -d)[0]
            if hit:
                t = max(0, min(1, (el - np.interp(az, np.linspace(-2, 2, 41), bins)) / .42))
                k = p['tuck'] + (p['volume'] - p['tuck']) * t * t * (3 - 2 * t)
                k += (p['volume'] - k) * max(0, min(1, (abs(az) - 1.4) / .35))
                low = max(0, min(1, (.30 - el) / .25)) * max(0, min(1, (abs(az) - 1.2) / .3))      # the nape keeps its shape
                k += (1 - k) * low
                r = (hit - mid).length
                v.co = mid + d * (r + .001 * (1 - low) + ((v.co - mid).length - r) * k)
    bm.to_mesh(me)
    bm.free()
    if p['smooth']:
        m = obj.modifiers.new('s', 'SUBSURF')
        m.levels = p['smooth']
        obj.data = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        obj.modifiers.clear()
        obj.data.name = obj.name
        obj.data.shade_smooth()


def _baby_hairs(hair, body, eyes, count, curls, loose):
    """Fine tapered strands from the skin into the hair, all along the edge, so that it does not look cut out."""
    if not count:
        return
    rng = np.random.default_rng(3)
    e = np.array([v.co for v in eyes.data.vertices])
    ec = (e.max(0) + e.min(0)) / 2
    ec[0] = 0
    skin, tree = _bvh(body.data), _bvh(hair.data)
    mid = Vector((0, ec[1] + .085, ec[2] + .02))

    def on_skin(az, el):
        d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        hit = skin.ray_cast(mid + d * .2, -d)[0]
        return hit, d

    # the hairline: for each heading, the height at which hair starts to cover the skin
    azs = np.linspace(-1.6, 1.6, 161)
    line = np.full(len(azs), np.nan)
    for i, az in enumerate(azs):
        for el in np.arange(-.1, 1.2, .01):
            p, d = on_skin(az, el)
            if p and tree.ray_cast(p - d * .003, d, .02)[0]:
                line[i] = el
                break
    good = ~np.isnan(line)
    line = np.interp(azs, azs[good], line[good])
    line = np.convolve(np.pad(line, 3, mode='edge'), np.ones(7) / 7, 'valid')
    part = azs[np.argmax(line)]
    verts, faces, N = [], [], 7
    for i in range(count):                          # each strand follows the comb: away from the parting, along the edge
        az = rng.uniform(-1.45, 1.45)
        s = 1 if az > part else -1
        near = min(1, abs(az - part) / .35)
        run, drop = rng.uniform(.12, .30) * (.25 + .75 * near), abs(rng.normal(0, .016)) + .002 + .03 * (1 - near)
        pts = []
        for k in range(N):
            t = k / (N - 1)
            a = az + s * run * t
            p, d = on_skin(a, np.interp(a, azs, line) - drop * (1 - t * t) + .02 * t)
            if p:
                pts.append((p + d * (.0003 + .0016 * math.sin(math.pi * .7 * t)), d))
        if len(pts) < N:
            continue
        wd, n = rng.uniform(.00010, .00022), len(verts)
        for k, (q, d) in enumerate(pts):
            side = (pts[min(k + 1, N - 1)][0] - pts[max(k - 1, 0)][0]).cross(d).normalized() * wd * math.sin(math.pi * (.1 + .7 * k / (N - 1)))
            verts += [q - side, q + side]
        faces += [(n + 2 * k, n + 2 * k + 1, n + 2 * k + 3, n + 2 * k + 2) for k in range(N - 1)]
    for i in range(curls * 2):                      # a soft tendril in front of each ear
        s = 1 if i % 2 else -1
        spread, wave = rng.normal(0, .5), rng.normal(0, .3)
        a0, e0, pts = s * (1.10 + .06 * spread), np.interp(s * 1.10, azs, line) + .04, []
        length = rng.uniform(.42, .62)
        for k in range(N):
            t = k / (N - 1)
            p, d = on_skin(a0 + s * (-.10 * math.sin(math.pi * t * 1.1) + .20 * t * t + .03 * spread * (t - .6) + .02 * wave * math.sin(5 * t)), e0 - length * t)
            if p:
                pts.append((p + d * (.0012 + .003 * math.sin(math.pi * t) + .0008 * wave), d))
        if len(pts) < N:
            continue
        wd, n = rng.uniform(.00012, .00026), len(verts)
        for k, (q, d) in enumerate(pts):
            side = (pts[min(k + 1, N - 1)][0] - pts[max(k - 1, 0)][0]).cross(d).normalized() * wd * (1.02 - k / (N - 1)) ** .5
            verts += [q - side, q + side]
        faces += [(n + 2 * k, n + 2 * k + 1, n + 2 * k + 3, n + 2 * k + 2) for k in range(N - 1)]
    for i in range(loose):                          # loose strands lying over the hair, some lifting off it
        a0, e0 = rng.uniform(-2.2, 2.2), rng.uniform(.35, 1.25)
        s, run, rise, lift, pts = 1 if a0 > part else -1, rng.uniform(.25, .7), rng.normal(-.12, .10), abs(rng.normal(0, .0016)), []
        for k in range(N):
            t = k / (N - 1)
            a, e = a0 + s * run * t, e0 + rise * t - .10 * t * t
            d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            q = tree.ray_cast(mid + d * .3, -d)[0]
            if q:
                pts.append((q + d * (.0002 + lift * math.sin(math.pi * t)), d))
        if len(pts) < N or max((pts[k + 1][0] - pts[k][0]).length for k in range(N - 1)) > .03:
            continue
        wd, n = rng.uniform(.00007, .00014), len(verts)
        for k, (q, d) in enumerate(pts):
            side = (pts[min(k + 1, N - 1)][0] - pts[max(k - 1, 0)][0]).cross(d).normalized() * wd * math.sin(math.pi * (.08 + .84 * k / (N - 1)))
            verts += [q - side, q + side]
        faces += [(n + 2 * k, n + 2 * k + 1, n + 2 * k + 3, n + 2 * k + 2) for k in range(N - 1)]
    me = hair.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.active
    vs = [bm.verts.new(v) for v in verts]
    for j, f in enumerate(faces):
        nf = bm.faces.new([vs[i] for i in f])
        nf.smooth = True
        u = .1 + .8 * ((j // (N - 1)) * .137 % 1)
        for l, (a, b) in zip(nf.loops, ((0, 0), (.004, 0), (.004, .05), (0, .05))):
            l[uv].uv = (u + a, .12 + .05 * (j % (N - 1)) + b)
    bm.to_mesh(me)
    bm.free()


def build(design=None):
    d = design or DESIGN
    body = H.create_human(macro_detail_dict=copy.deepcopy(d['macros']))
    _apply_targets(body, d['targets'])
    H.set_character_skin(glob.glob(f"{USER}/skins/{d['skin']}/*.mhmat")[0], body, skin_type='MAKESKIN')
    rig = H.add_builtin_rig(body, 'default')
    raw = {'body': body}
    for part, kind, folder, name in (('eyes', 'Eyes', 'eyes', 'high-poly'), ('brows', 'Eyebrows', 'eyebrows', d['brows']),
                                     ('lashes', 'Eyelashes', 'eyelashes', d['lashes']), ('hair', 'Hair', 'hair', d['hair'])):
        raw[part] = H.add_mhclo_asset(_asset(folder, name), body, asset_type=kind, subdiv_levels=0, material_type='MAKESKIN')
    # makeup is painted on the unposed, symmetrical head
    rest = {k: _finish(o, '_rest_' + k) for k, o in raw.items()}
    _shape_hair(rest['hair'], rest['eyes'], rest['body'], d['hair_shape'])
    skin = _paint_skin(d, *(rest[k].data for k in ('body', 'eyes', 'hair', 'lashes', 'brows')))
    for o in rest.values():
        bpy.data.objects.remove(o)
    _pose(rig, d['pose'])
    parts = {k: _finish(o, NAMES[k]) for k, o in raw.items()}
    for o in list(raw.values()) + [rig]:
        bpy.data.objects.remove(o)
    _shape_hair(parts['hair'], parts['eyes'], parts['body'], d['hair_shape'])
    parts['lashes'].visible_shadow = False
    _dress_up(d, parts, skin)
    _baby_hairs(parts['hair'], parts['body'], parts['eyes'], d['hair_shape']['baby_hairs'], d['hair_shape']['tendrils'], d['hair_shape']['flyaways'])
    return parts


# ---------------------------------------------------------------- textures and materials
HEAD_UV = (.62, 1.0, .14, .84)          # the head's island in the skin texture


def _px(path, size=None):
    """Image as float sRGB array, row 0 at v = 0."""
    im = bpy.data.images.load(path, check_existing=False)
    if size and im.size[0] != size:
        im.scale(size, size)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)
    bpy.data.images.remove(im)
    return a


def _image(name, a, data=False):
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    im = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True, is_data=data)
    im.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
    im.update()
    im.pack()
    return im


def _blur(a, r):
    """Three box passes, close to a gaussian of about r pixels."""
    r = max(1, int(r))
    for _ in range(3):
        for ax in (0, 1):
            pad = [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)]
            c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax, dtype=np.float64)
            n = a.shape[ax]
            hi = np.take(c, range(2 * r + 1, n + 2 * r + 1), ax)
            a = ((hi - np.take(c, range(0, n), ax)) / (2 * r + 1)).astype(np.float32)
    return a


def _resize(a, h, w):
    y = np.clip((np.arange(h) + .5) * a.shape[0] / h - .5, 0, a.shape[0] - 1)
    x = np.clip((np.arange(w) + .5) * a.shape[1] / w - .5, 0, a.shape[1] - 1)
    y0, x0 = y.astype(int), x.astype(int)
    y1, x1 = np.minimum(y0 + 1, a.shape[0] - 1), np.minimum(x0 + 1, a.shape[1] - 1)
    ex = (None,) * (a.ndim - 2)
    fy, fx = (y - y0)[(slice(None), None) + ex], (x - x0)[(None, slice(None)) + ex]
    return ((a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx) * (1 - fy) + (a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx) * fy).astype(np.float32)


def _step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _position_map(me, res=1024):
    """Where each texel of the head island sits in space (metres), and which texels are covered."""
    me.calc_loop_triangles()
    u0, u1, v0, v1 = HEAD_UV
    x0, y0, w, h = int(u0 * res), int(v0 * res), int((u1 - u0) * res), int((v1 - v0) * res)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2) * res - (x0, y0) - .5
    P, ok = np.zeros((h, w, 3), np.float32), np.zeros((h, w), bool)
    for t in me.loop_triangles:
        q = uv[list(t.loops)]
        lo, hi = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int)
        if lo[0] < 0 or lo[1] < 0 or hi[0] >= w or hi[1] >= h:
            continue
        a, b, c = q
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        s = ((gx - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (gy - a[1])) / det
        r = ((b[0] - a[0]) * (gy - a[1]) - (gx - a[0]) * (b[1] - a[1])) / det
        m = (s >= -.02) & (r >= -.02) & (s + r <= 1.02)
        v = co[list(t.vertices)]
        P[gy[m], gx[m]] = v[0] + s[m][:, None] * (v[1] - v[0]) + r[m][:, None] * (v[2] - v[0])
        ok[gy[m], gx[m]] = True
    full = ok.copy()
    for _ in range(4):                  # bleed past the island's edge
        for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
            r, rp = np.roll(full, sh, ax), np.roll(P, sh, ax)
            m = r & ~full
            P[m] = rp[m]
            full |= m
    return P, full


def _bvh(me):
    from mathutils.bvhtree import BVHTree
    me.calc_loop_triangles()
    return BVHTree.FromPolygons([v.co for v in me.vertices], [t.vertices for t in me.loop_triangles])


def _covered(pts, hair, ec):
    """1 where hair lies over the skin, looking out from the middle of the head."""
    tree, mid = _bvh(hair), Vector((0, ec[1] + .085, ec[2] + .02))
    flat = pts.reshape(-1, 3)
    out = np.zeros(len(flat), np.float32)
    for i, p in enumerate(flat):
        if p[2] > ec[2] - .06:
            p = Vector(p)
            n = (p - mid).normalized()
            out[i] = tree.ray_cast(p - n * .003, n, .02)[0] is not None
    return out.reshape(pts.shape[:-1])


def _paint_skin(d, me, eyes, hair, lashes, brows):
    """Even skin, then light makeup painted by position on the face. Returns (colour, detail) images."""
    c = d['colours']
    R = 4096
    tex = _px(glob.glob(f"{USER}/skins/{d['skin']}/*.png")[0], 2048)[:, :, :3]
    u0, u1, v0, v1 = HEAD_UV
    P, ok = _position_map(me)
    y, x = int(v0 * 1024) * 4, int(u0 * 1024) * 4
    h, w = P.shape[0] * 4, P.shape[1] * 4
    P = _resize(P, h, w)
    ok = _resize(ok.astype(np.float32), h, w)
    X, Y, Z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    # eyes: centre and radius of the left eyeball
    e = np.array([v.co for v in eyes.vertices])
    e = e[e[:, 0] > 0]
    ec, er = (e.max(0) + e.min(0)) / 2, (e[:, 2].max() - e[:, 2].min()) / 2
    dx, dy, dz = X - ec[0], Y - ec[1], Z - ec[2]
    # distance from the lash line: the lash roots are the lash points that lie on the eyeball
    from mathutils.kdtree import KDTree
    lv = np.array([v.co for v in lashes.vertices])
    lv = lv[lv[:, 0] > 0]
    near = np.linalg.norm(lv - ec, axis=1)
    roots = lv[near < np.percentile(near, 14)]
    kd = KDTree(len(roots))
    for i, v in enumerate(roots):
        kd.insert(v, i)
    kd.balance()
    q = P[2::4, 2::4]
    lid = np.full(q.shape[:2], .05, np.float32)
    for i, j in np.argwhere(np.hypot(np.abs(q[..., 0]) - ec[0], q[..., 2] - ec[2]) < .035):
        lid[i, j] = kd.find((abs(q[i, j, 0]), q[i, j, 1], q[i, j, 2]))[2]
    lid = _resize(lid, h, w)
    front = _step(.2, -.2, dy / er)
    lips = _px(LS.get_mpfb_data('textures') + '/mpfb_lips.jpg', R)[y:y + h, x:x + w, 0]
    lz, ly = [(q * lips * ok).sum() / (lips * ok).sum() for q in (Z, Y)]
    # even out the low frequencies towards one skin tone
    keep = np.zeros((2048, 2048), np.float32)
    k = np.maximum(_blur(lips, 6), _step(.002, .0006, lid) * front)
    keep[y // 2:(y + h) // 2, x // 2:(x + w) // 2] = _resize(k, h // 2, w // 2)
    small, wt = _resize(tex, 512, 512), 1.02 - _resize(keep, 512, 512)[..., None]
    low = _resize(_blur(small * wt, 4) / _blur(wt, 4), 2048, 2048)
    tight = np.zeros_like(keep)
    tight[y // 2:(y + h) // 2, x // 2:(x + w) // 2] = _resize(np.maximum(_blur(lips, 1), _step(.0012, .0003, lid) * front), h // 2, w // 2)
    ev = c['even'] * (1 - tight)[..., None]
    tone = np.array(c['skin'], np.float32)
    flat = tex * (1 - ev + ev * tone / np.maximum(low, .12))
    out = np.ones((R, R, 4), np.float32)
    out[..., :3] = _resize(flat, R, R)
    head = out[y:y + h, x:x + w, :3]

    def lay(mask, col, strength, luminance=None):
        m = (np.clip(mask, 0, 1) * strength * (ok > .5))[..., None]
        col = np.array(col, np.float32)
        head[...] = head * (1 - m) + (col if luminance is None else col * luminance[..., None]) * m

    # living skin: soft mottling, a little red around the nose and the lids
    rng = np.random.default_rng(5)
    for size, amp in ((14, .5), (44, 1.6)):
        noise = _resize(_blur(rng.standard_normal((h // 4, w // 4)).astype(np.float32), size // 4) * size / 4 * amp, h, w)[..., None]
        head[...] *= 1 + noise * np.array([.010, .022, .022], np.float32)
    nose = np.exp(-((X - .011) / .010) ** 2 - ((Z - (lz + .024)) / .012) ** 2) * _step(ec[1] + .01, ec[1] - .01, Y)
    lay(nose + .7 * np.exp(-(lid / .004) ** 2) * front, (.80, .47, .41), .16)
    # blush: apples of the cheeks, drawn up towards the temple
    bx, bz = X - (ec[0] + .010), Z - (ec[2] - .036)
    a, b = bx * .8 + bz * .6, -bx * .6 + bz * .8
    lay(np.exp(-(a / .026) ** 2 - (b / .014) ** 2) * _step(ec[1] + .07, ec[1] + .02, Y), c['blush'], c['blush_strength'])
    lay(np.exp(-(X / .008) ** 2 - ((Z - (lz + .037)) / .010) ** 2) * _step(ec[1] + .0, ec[1] - .02, Y), c['blush'], c['blush_strength'] * .3)
    # soft contour: below the cheekbone and along the jaw, and a lift on top of the cheekbone
    side = _step(.030, .058, X) * _step(ec[1] + .11, ec[1] + .05, Y)
    a2 = (Z - (ec[2] - .052)) - (X - .045) * .8
    lay(side * np.exp(-(a2 / .013) ** 2), c['contour'], c['contour_strength'])
    lay(_step(.030, .055, X) * _step(ec[2] - .070, ec[2] - .095, Z) * _step(ec[1] + .10, ec[1] + .04, Y), c['contour'], c['contour_strength'] * .8)
    lay(np.exp(-((X - ec[0] - .016) / .014) ** 2 - ((Z - ec[2] + .021) / .006) ** 2) * _step(ec[1] + .05, ec[1] + .01, Y), (1, .88, .80), .3)
    # under the eyes: light concealer
    lay(np.exp(-((dx - .001) / .017) ** 2 - ((dz + .0125) / .0065) ** 2) * front * _step(.0006, .0022, lid), np.minimum(tone * 1.03, 1), c['concealer'])
    # a little brow powder under the hairs, so the arch reads from afar
    bv = np.array([v.co for v in brows.vertices])
    bv = bv[bv[:, 0] > 0][::4]
    kb = KDTree(len(bv))
    for i, v in enumerate(bv):
        kb.insert(v, i)
    kb.balance()
    lo, hi = bv.min(0) - .004, bv.max(0) + .004
    db = np.full(q.shape[:2], .05, np.float32)
    ax = np.abs(q[..., 0])
    for i, j in np.argwhere((ax > lo[0]) & (ax < hi[0]) & (q[..., 2] > lo[2]) & (q[..., 2] < hi[2])):
        db[i, j] = kb.find((ax[i, j], q[i, j, 1], q[i, j, 2]))[2]
    lay(_step(.0019, .0003, _resize(db, h, w)), np.array(c['brows']) * 2.4, c['brow_powder'])
    # lids: soft shadow up to the fold, and a fine line at the lashes
    up = _step(-.15 * er, .35 * er, dz)
    outer = .65 + .35 * _step(-er, er, dx)
    lay(np.exp(-(lid / .0062) ** 2) * up * outer * front, c['lid'], c['lid_strength'])
    lay(_step(.0019, .0005, lid) * front * (up + .2 * (1 - up)) * outer, c['liner'], c['liner_strength'])
    # lips keep the texture's own fine lines
    lum = head @ np.array([.3, .59, .11], np.float32)
    lines = np.clip(lum / np.maximum(_blur(lum, 12), .05), .8, 1.2)
    lay(_blur(lips, 5), c['lips'], c['lip_strength'], lines)
    # scalp shadow under the hair, bleeding a little past its edge, so that the hairline is soft
    if hair:
        q = P[2::8, 2::8]
        cov = _covered(q, hair, ec)
        lay(np.clip(_resize(_blur(cov, 1), h, w), 0, 1) * _step(ec[2] - .012, ec[2] + .02, Z), np.array(c['hair']) * .5, .97)
    # detail: G = height (pores), R = roughness
    rng = np.random.default_rng(7)
    n = rng.standard_normal((h, w)).astype(np.float32)
    pores = _blur(n, 1) * 2 - _blur(n, 3) * 3 + (_blur(n, 2) - _blur(n, 7)) * 5
    det = np.full((R, R, 4), .5, np.float32)
    det[..., 3] = 1
    det[..., 0] = .52
    det[y:y + h, x:x + w, 1] = .5 + .20 * pores * (1 - .6 * lips)
    oily = np.exp(-(X / .018) ** 2) * front * .06
    det[y:y + h, x:x + w, 0] = np.clip(.50 - oily - .14 * _blur(lips, 5) + .05 * pores, .2, .9)
    return _image('Agnes_Skin_Color', out), _image('Agnes_Skin_Detail', det, True)


def _tree(name):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    return m, t, t.nodes['Principled BSDF']


def _tex(t, im, socket=None, out='Color'):
    n = t.nodes.new('ShaderNodeTexImage')
    n.image = im
    if socket:
        t.links.new(n.outputs[out], socket)
    return n


def _skin_material(col, det):
    m, t, b = _tree('Agnes_Skin')
    _tex(t, col, b.inputs['Base Color'])
    sep = t.nodes.new('ShaderNodeSeparateColor')
    t.links.new(_tex(t, det).outputs['Color'], sep.inputs[0])
    t.links.new(sep.outputs[0], b.inputs['Roughness'])
    bump = t.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .12
    bump.inputs['Distance'].default_value = .0006
    t.links.new(sep.outputs[1], bump.inputs['Height'])
    t.links.new(bump.outputs[0], b.inputs['Normal'])
    b.inputs['Subsurface Weight'].default_value = .22
    b.inputs['Subsurface Radius'].default_value = (1, .35, .2)
    b.inputs['Subsurface Scale'].default_value = .006
    b.inputs['Specular IOR Level'].default_value = .4
    b.inputs['Sheen Weight'].default_value = .05
    return m


def _hair_material(d):
    c, folder = d['colours'], f"{USER}/hair/{d['hair']}"
    mats = {}
    for line in open(glob.glob(folder + '/*.mhmat')[0]):
        w = line.split()
        if len(w) > 1 and w[0] in ('diffuseTexture', 'normalmapTexture'):
            mats[w[0]] = f'{folder}/{w[1]}'
    a = _px(mats['diffuseTexture'])
    lum = a[..., :3] @ np.array([.3, .59, .11], np.float32)
    mean = np.average(lum, weights=a[..., 3] + 1e-6)
    k = np.clip(lum / mean, .15, 2.6) ** c['hair_contrast']
    a[..., :3] = np.array(c['hair'], np.float32) * k[..., None]
    m, t, b = _tree('Agnes_Hair')
    n = _tex(t, _image('Agnes_Hair_Color', a), b.inputs['Base Color'])
    t.links.new(n.outputs['Alpha'], b.inputs['Alpha'])
    if 'normalmapTexture' in mats:
        im = bpy.data.images.load(mats['normalmapTexture'])
        im.name = 'Agnes_Hair_Normal'
        im.colorspace_settings.name = 'Non-Color'
        nm = t.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = 1.3
        _tex(t, im, nm.inputs['Color'])
        t.links.new(nm.outputs[0], b.inputs['Normal'])
    rough = t.nodes.new('ShaderNodeMapRange')       # strands differ in gloss, which breaks the highlight up
    rough.inputs['From Min'].default_value, rough.inputs['From Max'].default_value = .0, .06
    rough.inputs['To Min'].default_value, rough.inputs['To Max'].default_value = .54, .33
    t.links.new(n.outputs['Color'], rough.inputs['Value'])
    t.links.new(rough.outputs[0], b.inputs['Roughness'])
    b.inputs['Anisotropic'].default_value = .7
    b.inputs['Specular IOR Level'].default_value = .45
    return m


def _strand_material(name, src, colour, alpha):
    """Brows and lashes: one colour, cut out by the asset's own texture or mesh."""
    m, t, b = _tree(name)
    lin = [(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in colour]
    b.inputs['Base Color'].default_value = (*lin, 1)
    b.inputs['Roughness'].default_value = .6
    b.inputs['Specular IOR Level'].default_value = .2
    b.inputs['Alpha'].default_value = alpha
    return m


def _eye_materials(d):
    c = d['colours']
    a = _px(f"{USER}/eyes/materials/{d['eyes']}_eye.png")
    n = a.shape[0]
    v, u = np.mgrid[0:n, 0:n] / n
    lum = a[..., :3] @ np.array([.3, .59, .11], np.float32)
    white, src = np.array(c['sclera'], np.float32), a[..., :3].copy()
    for cu, cv in ((.29, .295), (.7075, .705)):               # the two eyeballs in the texture
        r = np.hypot(u - cu, v - cv) / (.1155 * c['iris_size'])                  # 1 at the rim of the iris
        ball = _step(2.9, 2.4, r)[..., None]
        iris = _step(1.03, .97, r)[..., None]
        near = np.clip(np.stack([cv + (v - cv) / c['iris_size'], cu + (u - cu) / c['iris_size']]) * n, 0, n - 1).astype(int)
        fibres = (lum[near[0], near[1]] / .42)[..., None]
        col = np.array(c['iris'], np.float32) * c['iris_gain'] * (.45 + .75 * fibres)
        col = col * (1 + .35 * _step(.75, .35, r)[..., None] * np.array([1.0, .75, .4], np.float32))
        col = col * (1 - .28 * _step(.02, .11, v - cv)[..., None])                      # shade of the upper lid
        col = col * (1 - .8 * _step(.74, 1.0, r)[..., None])                       # dark ring
        col = col * (1 - _step(.345, .30, r)[..., None]) + .012 * _step(.345, .30, r)[..., None]
        sclera = src * .3 + white * .7
        sclera = sclera * (1 - .30 * _step(.06, .19, v - cv)[..., None]) * (1 - .22 * _step(.12, .24, abs(u - cu))[..., None])
        sclera = sclera * (1 - .28 * _step(1.35, .98, r)[..., None])
        a[..., :3] = a[..., :3] * (1 - ball) + (sclera * (1 - iris) + col * iris) * ball
    m, t, b = _tree('Agnes_Eyes')
    _tex(t, _image('Agnes_Eyes_Color', a), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .5
    b.inputs['Specular IOR Level'].default_value = .1      # the shine comes from the cornea alone
    b.inputs['Subsurface Weight'].default_value = .05
    b.inputs['Subsurface Scale'].default_value = .003
    # the clear cornea: only its reflection shows
    g, t, b = _tree('Agnes_Cornea')
    mix, clear, gloss, fr = [t.nodes.new('ShaderNode' + k) for k in ('MixShader', 'BsdfTransparent', 'BsdfGlossy', 'Fresnel')]
    gloss.inputs['Roughness'].default_value = .045
    fr.inputs['IOR'].default_value = 1.55
    t.links.new(fr.outputs[0], mix.inputs[0])
    t.links.new(clear.outputs[0], mix.inputs[1])
    t.links.new(gloss.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], t.nodes['Material Output'].inputs['Surface'])
    return m, g


def _set_material(me, *mats):
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', [0] * len(me.polygons))


def _dress_up(d, parts, skin):
    c = d['colours']
    me = {k: o.data for k, o in parts.items()}
    _set_material(me['body'], _skin_material(*skin))
    _set_material(me['hair'], _hair_material(d))
    _set_material(me['brows'], _strand_material('Agnes_Brows', d['brows'], c['brows'], c['brow_alpha']))
    _set_material(me['lashes'], _strand_material('Agnes_Lashes', d['lashes'], (.02, .015, .015), 1))
    _set_material(me['eyes'], *_eye_materials(d))
    uv = me['eyes'].uv_layers[0].data
    for p in me['eyes'].polygons:
        if all(uv[i].uv[0] > .86 and uv[i].uv[1] < .14 for i in p.loop_indices):
            p.material_index = 1


# ---------------------------------------------------------------- portrait
def _aim(o, target):
    o.rotation_euler = (target - o.location).to_track_quat('-Z', 'Y').to_euler()


def portrait(parts, view='front', mood='studio', size=900, out=None, close=1.0, samples=64):
    sc = bpy.context.scene
    if not parts['body'].modifiers:
        parts['body'].modifiers.new('render only', 'SUBSURF').render_levels = 2
    for o in list(sc.objects):
        if o.name.startswith('_p'):
            bpy.data.objects.remove(o)
    eyes = np.array([v.co for v in parts['eyes'].data.vertices])
    lo, hi = eyes.min(0), eyes.max(0)
    t = Vector((0, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2 - .008))
    a = math.radians({'front': 0, 'three': -35, 'profile': -65, 'other': 35}[view])
    cam = bpy.data.objects.new('_pcam', bpy.data.cameras.new('_pcam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 110
    dist = .95 * close
    cam.location = t + Vector((math.sin(a) * dist, -math.cos(a) * dist, .008))
    _aim(cam, t)
    if mood == 'landing':
        world, lights = (.004, .008, .007), (((-.6, -1.1, .55), 24, .55, (1, .87, .75)), ((.7, .55, .45), 9, .4, (.62, .82, 1)),
                                             ((.8, -.9, 0), 2, 1, (.6, .8, .85)))
    else:
        world, lights = (.10, .10, .105), (((-.8, -1.2, .6), 27, .8, (1, .93, .86)), ((1.1, -.9, .1), 8, 1.2, (.9, .95, 1)),
                                           ((.6, .9, .6), 12, .5, (1, .97, .92)))
    for p, e, s, col in lights:
        l = bpy.data.lights.new('_pl', 'AREA')
        l.energy, l.size, l.color = e, s, col
        l.shape = 'DISK'
        l.specular_factor = 1 if p[0] < 0 else (.35 if p[1] > 0 else 0)      # one catchlight, from the key
        o = bpy.data.objects.new('_pl', l)
        sc.collection.objects.link(o)
        o.location = t + Vector(p)
        _aim(o, t)
    w = sc.world or bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*world, 1)
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for dev in p.devices:
        dev.use = True
    sc.cycles.device = 'GPU'
    sc.render.resolution_x, sc.render.resolution_y = int(size * .8), size
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if mood == 'studio' else 'None'
    sc.render.filepath = out or f'{OUT}/agnes_{view}_{mood}.png'
    bpy.ops.render.render(write_still=True)
    return sc.render.filepath


def _merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            _merge(a[k], v)
        else:
            a[k] = v
    return a


def main(argv):
    o = dict(zip([a[2:] for a in argv[::2]], argv[1::2]))
    views = o.get('view', 'front').split(',')
    moods = o.get('mood', 'studio').split(',')
    variants = json.load(open(o['variants'])) if 'variants' in o else {'': {}}
    for name, over in variants.items():
        for x in list(bpy.data.objects):
            bpy.data.objects.remove(x)
        base = copy.deepcopy(DESIGN)
        if over.pop('_t', 0):       # a variant that starts from the average face
            base['targets'] = {}
        parts = build(_merge(base, over))
        for v in views:
            for m in moods:
                out = o.get('out') if len(variants) * len(views) * len(moods) == 1 else f"{o.get('out', OUT + '/agnes')}_{name}_{v}_{m}.png"
                portrait(parts, v, m, int(o.get('size', 900)), out, float(o.get('close', 1)), int(o.get('samples', 64)))


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
