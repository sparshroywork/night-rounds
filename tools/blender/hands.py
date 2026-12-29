"""The player's bare arm and hand, made with MPFB (MakeHuman, CC0) and detailed here. One right arm; the game mirrors it for the left.
   blender -b -P tools/blender/hands.py -- <out dir> [size]
   Writes hand.glb (skinned, 24 bones), hand_d.png, hand_n.png, hand_r.png. Metres; +Z up, facing -Y as built, turned to glTF axes on export."""
import bpy, bmesh, sys, os, glob, math
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
from bl_ext.user_default.mpfb.services.locationservice import LocationService as LS
A = sys.argv[sys.argv.index('--') + 1:]
OUT, SIZE = A[0], int(A[1]) if len(A) > 1 else 1024
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
body = H.create_human(macro_detail_dict={'gender': .72, 'age': .52, 'muscle': .62, 'weight': .40, 'proportions': .6, 'height': .5,
                                         'cupsize': .5, 'firmness': .5, 'race': {'african': .3, 'asian': .3, 'caucasian': .4}})
bpy.context.view_layer.update()
rig = H.add_builtin_rig(body, 'default')
bpy.context.view_layer.update()
RB = rig.data.bones
P = lambda n, t=False: np.array(RB[n + '.R'].tail_local if t else RB[n + '.R'].head_local)
MAP = {'upperarm01': 'upper', 'upperarm02': 'upper', 'lowerarm01': 'fore', 'lowerarm02': 'twist', 'wrist': 'hand'}
for i in range(1, 5): MAP[f'metacarpal{i}'] = f'm{i}'
for f in range(1, 6):
    for j in range(1, 4): MAP[f'finger{f}-{j}'] = f'f{f}{j}'

# ---- the arm, cut out of the body half way up the upper arm
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
me.transform(body.matrix_world)
names = [g.name for g in body.vertex_groups]
a, b = P('upperarm02'), P('upperarm02', True)
ax = (b - a) / np.linalg.norm(b - a)
want = set()
for v in me.vertices:
    w = sum(g.weight for g in v.groups if names[g.group][-2:] == '.R' and names[g.group][:-2] in MAP)
    if w > .6 and np.dot(np.array(v.co) - a, ax) > .01: want.add(v.index)
arm = bpy.data.objects.new('arm', me); sc.collection.objects.link(arm)
for n in names: arm.vertex_groups.new(name=n)
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in want], context='VERTS')
bm.to_mesh(me); bm.free()
# weights onto the game's bones
old = {i: MAP.get(n[:-2]) if n.endswith('.R') else None for i, n in enumerate(names)}
W = [{} for _ in me.vertices]
for v in me.vertices:
    for g in v.groups:
        k = old[g.group]
        if k: W[v.index][k] = W[v.index].get(k, 0) + g.weight
arm.vertex_groups.clear()
for k in dict.fromkeys(MAP.values()):
    g = arm.vertex_groups.new(name=k)
    for i, w in enumerate(W):
        if k in w: g.add([i], w[k] / sum(w.values()), 'REPLACE')
for o in (body,): bpy.data.objects.remove(o)

# ---- uv: the hand gets far more of the picture than the forearm
uv = me.uv_layers.active
uv.name = 'src'
new = me.uv_layers.new(name='UVMap'); me.uv_layers.active = new
wr, mid = P('wrist'), P('finger3-1')
along = (mid - wr) / np.linalg.norm(mid - wr)
hand_f = [np.dot(np.array(p.center) - wr, along) > -.012 for p in me.polygons]
for p, h in zip(me.polygons, hand_f):
    for l in p.loop_indices:
        u = me.uv_layers['src'].data[l].uv
        new.data[l].uv = (u.x * 2.5 + 3, u.y * 2.5) if h else (u.x, u.y)
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=.008)
bpy.ops.object.mode_set(mode='OBJECT'); me.shade_smooth()
print('arm verts', len(me.vertices))

def level(n, name):
    m = arm.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = n; m.boundary_smooth = 'PRESERVE_CORNERS'
    d = bpy.context.evaluated_depsgraph_get(); q = bpy.data.meshes.new_from_object(arm.evaluated_get(d), preserve_all_data_layers=True, depsgraph=d)
    arm.modifiers.remove(m); o = bpy.data.objects.new(name, q); sc.collection.objects.link(o)
    for g in arm.vertex_groups: o.vertex_groups.new(name=g.name)
    q.shade_smooth(); return o
low, high = level(1, 'hand'), level(5, 'high')
print('low', len(low.data.vertices), 'high', len(high.data.vertices))

# ---- sculpt the high one
hm = high.data; N = len(hm.vertices)
co = np.empty(N * 3); hm.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
no = np.empty(N * 3); hm.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
across = unit(P('finger2-1') - P('finger5-1'))
back = unit(np.cross(along, across))
if np.dot(P('finger3-3', True) - P('finger3-1'), back) > 0: back = -back
gau = lambda x, s: np.exp(-(x / s) ** 2)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def fbm(p, f, seed, octs=3):        # value noise, vectorised
    out, amp = np.zeros(len(p)), .5
    for o in range(octs):
        q = p * f + seed * 17.3 + o * 5.1; i = np.floor(q).astype(np.int64); t = q - i; t = t * t * (3 - 2 * t)
        def h(dx, dy, dz):
            n = (i[:, 0] + dx) * 73856093 ^ (i[:, 1] + dy) * 19349663 ^ (i[:, 2] + dz) * 83492791
            n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff; return (n % 65521) / 65521
        x0 = [h(0, y, z) * (1 - t[:, 0]) + h(1, y, z) * t[:, 0] for y, z in ((0, 0), (1, 0), (0, 1), (1, 1))]
        y0 = x0[0] * (1 - t[:, 1]) + x0[1] * t[:, 1]; y1 = x0[2] * (1 - t[:, 1]) + x0[3] * t[:, 1]
        out += amp * (y0 * (1 - t[:, 2]) + y1 * t[:, 2]); amp *= .5; f *= 2.03
    return out / (1 - .5 ** octs)
def seg(p, a, b):                   # distance to a line, and how far along
    d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1), t
wgt = {g.name: np.zeros(N) for g in high.vertex_groups}; gn = [g.name for g in high.vertex_groups]
for v in hm.vertices:
    for g in v.groups: wgt[gn[g.group]][v.index] = g.weight
disp, red, vein, crease = np.zeros(N), np.zeros(N), np.zeros(N), np.zeros(N)
wob = fbm(co, 260, 1) - .5
for f in range(1, 6):
    B = [P(f'finger{f}-{j}') for j in (1, 2, 3)] + [P(f'finger{f}-3', True)]
    bend = unit(np.cross(B[1] - B[0], B[3] - B[2])) if f > 1 else unit(np.cross(B[1] - B[0], B[3] - B[2]))
    own = sum(wgt[f'f{f}{j}'] for j in (1, 2, 3))
    fw = P(f'finger{f}-1') - (wr if f == 1 else P(f'metacarpal{f-1}'))
    for j, J in enumerate(B[:3]):
        d = unit(B[j + 1] - (B[j - 1] if j else J - unit(fw) * .02))
        dors = unit(back - d * (back @ d)) if f > 1 else unit(np.cross(d, bend)); 
        if f == 1 and dors @ (back + .6 * across) < 0: dors = -dors
        t = (co - J) @ d + wob * .0016; r = np.linalg.norm(co - J - ((co - J) @ d)[:, None] * d, axis=1)
        near = own * (r < .02) if j else (r < .020) * (own + sum(wgt.get(f'm{k}', 0) for k in (1, 2, 3, 4)) + wgt['hand']).clip(0, 1)
        top, bot = ss(.15, .75, no @ dors) * near, ss(.1, .7, -(no @ dors)) * near
        if f == 1 and j == 1: top = top * 0
        if j:                       # folded skin over the joint, a deep line under it
            k = 1 if j == 1 else .6
            lines = np.cos(t * 2 * math.pi / .0021 + 3 * wob) * .5 - .5
            disp += top * gau(t, .0062) * lines * .00034 * k; crease += top * gau(t, .0062) * -lines * .34 * k
            disp += top * gau(t, .009) * .0005 * k
            for o_, s_, h_ in ((0, .0009, .00036), (.0024, .0006, .00014)):
                disp -= bot * gau(t - o_, s_) * h_; crease += bot * gau(t - o_, s_) * (.5 if o_ == 0 else .2)
            red += top * gau(t, .010) * .5
        elif f > 1:                 # knuckles
            disp += top * gau(np.sqrt(t ** 2 + (r * .55) ** 2), .0085) * .0014; red += top * gau(t, .013) * gau(r, .02) * .55
            disp -= bot * gau(t - .021, .0009) * .0003; crease += bot * gau(t - .021, .0009) * .4
            disp += top * gau(t, .009) * (np.cos(t * 2 * math.pi / .0027 + 5 * wob) * .5 - .5) * .00016
    tip = own * ss(.35, 1.0, seg(co, B[2], B[3])[1]); red += tip * .55
    # tendon from the wrist to the knuckle
    if f > 1:
        a0 = wr + across * (.010 - .0055 * (f - 2)) * .8; dd, t = seg(co, a0, B[0])
        lat = np.abs((co - a0 - t[:, None] * (B[0] - a0)) @ unit(np.cross(B[0] - a0, back)))
        disp += ss(.2, .7, no @ back) * gau(lat, .0024) * ss(.02, .3, t) * (1 - ss(.86, .99, t)) * (dd < .03) * .00105
# nails: smooth and a little glossy
nail = np.zeros(N)
for f in range(1, 6):
    e0, e1 = P(f'finger{f}-3'), P(f'finger{f}-3', True); d = unit(e1 - e0); q = back + (.9 * across if f == 1 else 0); q = unit(q - d * (q @ d))
    r = co - (e1 - d * .0065); lat = r @ np.cross(d, q); nail = np.maximum(nail, wgt[f'f{f}3'] * ss(.25, .6, no @ q) * (1 - ss(.0052, .0066, np.abs(lat))) * (1 - ss(.0058, .0070, np.abs(r @ d))))
# veins: wandering lines laid over the back of the hand and the forearm
rng = np.random.default_rng(8)
el = P('lowerarm01'); fa = unit(wr - el)
def lay(pts, h, s, side=1):
    global disp, vein, crease
    pts = [np.array(p) for p in pts]; fine = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for t in np.linspace(0, 1, 7, endpoint=False): fine.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    fine.append(pts[-1]); best = np.full(N, 9.)
    for q0, q1 in zip(fine[:-1], fine[1:]):
        d = q1 - q0; n_ = back; rel = co - q0; t = np.clip((rel @ d) / (d @ d), 0, 1); e = rel - t[:, None] * d; hgt = e @ n_; lat = np.linalg.norm(e - hgt[:, None] * n_, axis=1)
        best = np.minimum(best, np.where(np.abs(hgt) < .045, lat, 9))
    k = gau(best * (1 + .35 * wob), s) * ss(.1, .6, side * (no @ back))
    if side < 0:
        k *= .35 + .65 * ss(.3, .62, fbm(co, 70, 31)); disp -= k * h * .7; crease += k * .26; return
    k *= .45 + .55 * ss(.35, .6, fbm(co, 55, 21)); disp += k * h; vein = np.maximum(vein, gau(best, s * 1.7) * ss(.1, .6, no @ back))
at = lambda t, x: wr + along * t + across * x
fo = lambda t, x: wr - fa * t + unit(np.cross(back, fa)) * x
lay([at(.078, .003), at(.062, .0065), at(.045, .003), at(.028, .009), at(.008, .013), fo(.02, -.012), fo(.06, -.008), fo(.11, -.014), fo(.17, -.004)], .00036, .0021)
lay([at(.074, -.021), at(.058, -.017), at(.044, -.018), at(.034, -.008), at(.028, .009)], .00030, .0019)
lay([at(.058, -.017), at(.040, -.024), at(.015, -.020), fo(.02, .014), fo(.07, .010), fo(.13, .017)], .00030, .0019)
lay([at(.082, .022), at(.060, .021), at(.045, .017), at(.028, .009)], .00024, .0017)
# the lines of the palm
lay([at(.066, .034), at(.058, .018), at(.040, .010), at(.020, .011), at(.004, .014)], .00050, .0011, -1)
lay([at(.066, .034), at(.057, .016), at(.046, -.004), at(.034, -.022)], .00042, .0010, -1)
lay([at(.080, .010), at(.066, .000), at(.058, -.014), at(.055, -.032)], .00046, .0010, -1)
lay([at(.052, .006), at(.030, -.002), at(.012, -.001)], .00016, .0008, -1)
for t_ in (-.004, .001, .0055): lay([at(t_, .022), at(t_ - .002, 0), at(t_, -.022)], .00030, .0008, -1)
# the grain of the skin
g1, g2 = fbm(co, 900, 3, 2) - .5, fbm(co, 2100, 4, 2) - .5
disp += (g1 * .00010 + g2 * .00012) * (1 - nail) + (fbm(co, 130, 5) - .5) * .0004
# lines already painted in the skin picture become real ones
img = bpy.data.images.load(glob.glob(LS.get_user_data() + '/skins/young_caucasian_male/*.png')[0])
iw, ih = img.size; px = np.empty(iw * ih * 4, 'f'); img.pixels.foreach_get(px); px = px.reshape(ih, iw, 4)
nl = len(hm.loops); lv = np.empty(nl, 'i'); hm.loops.foreach_get('vertex_index', lv)
su = np.empty(nl * 2, 'f'); hm.uv_layers['src'].data.foreach_get('uv', su); su = su.reshape(-1, 2)
vu = np.zeros((N, 2)); vu[lv] = su
def samp(im, u):
    x, y = u[:, 0] * iw - .5, u[:, 1] * ih - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - i)[:, None], (y - j)[:, None]
    c = lambda a, b: im[np.clip(b, 0, ih - 1), np.clip(a, 0, iw - 1), :3]
    return (c(i, j) * (1 - fx) + c(i + 1, j) * fx) * (1 - fy) + (c(i, j + 1) * (1 - fx) + c(i + 1, j + 1) * fx) * fy
base = samp(px, vu); lum = base.mean(1)
soft = np.mean([samp(px, vu + np.array([math.cos(k), math.sin(k)]) * 7 / iw) for k in np.arange(0, 6.28, .785)], 0).mean(1)
hp = np.clip(lum - soft, -.08, .04); ish = ss(-.02, .01, (co - wr) @ along)
disp += hp * ish * .0045
hm.vertices.foreach_set('co', (co + no * disp[:, None]).ravel()); hm.update()

# ---- colour
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
tone = np.array([.80, .63, .52])
c = base * 1.0; g = c.mean(1, keepdims=True); c = g + (c - g) * 1.02; c = c * tone / np.array([.80, .66, .57])
mot = (fbm(co, 75, 9) - .5)[:, None]; c *= 1 + mot * .14
c *= 1 + (fbm(co, 420, 10, 2) - .5)[:, None] * .12
c = c * (1 - red[:, None].clip(0, 1) * np.array([.02, .15, .15]))
c = c * (1 - vein[:, None] * ish[:, None].clip(.4, 1) * np.array([.075, .028, .010]))
c = c * (1 - crease[:, None].clip(0, 1) * np.array([.20, .30, .33]))
dirt = ss(.52, .78, fbm(co, 48, 12)) * .5 + ss(.6, .8, fbm(co, 210, 13)) * .35; c = c * (1 - dirt[:, None] * np.array([.20, .24, .28]))
ro = .50 + .10 * mot[:, 0] + .10 * dirt + .12 * crease.clip(0, 1) - .06 * red.clip(0, 1); ro = ro * (1 - nail) + .27 * nail
cl = hm.attributes.new('col', 'FLOAT_COLOR', 'POINT'); v4 = np.ones((N, 4), 'f'); v4[:, :3] = lin(np.clip(c, 0, 1)); cl.data.foreach_set('color', v4.ravel())
rl = hm.attributes.new('rgh', 'FLOAT_COLOR', 'POINT'); v4[:, :3] = ro[:, None]; rl.data.foreach_set('color', v4.ravel())

# ---- bake onto the light one
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
hmt = bpy.data.materials.new('h'); hmt.use_nodes = True; ht = hmt.node_tree; hm.materials.clear(); hm.materials.append(hmt)
at_ = ht.nodes.new('ShaderNodeAttribute'); em = ht.nodes.new('ShaderNodeEmission'); ht.links.new(at_.outputs['Color'], em.inputs[0]); mo = [n for n in ht.nodes if n.type == 'OUTPUT_MATERIAL'][0]
bs = [n for n in ht.nodes if n.type == 'BSDF_PRINCIPLED'][0]
lm = low.data; lm.uv_layers.remove(lm.uv_layers['src']); lmt = bpy.data.materials.new('hand'); lmt.use_nodes = True; lm.materials.clear(); lm.materials.append(lmt)
bpy.ops.object.select_all(action='DESELECT'); high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low; arm.hide_render = True
for k, kind in (('d', 'EMIT'), ('r', 'EMIT'), ('n', 'NORMAL')):
    im = bpy.data.images.new('hand_' + k, SIZE, SIZE, alpha=False, is_data=k != 'd'); tn = lmt.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = im; lmt.node_tree.nodes.active = tn
    ht.links.new((em if kind == 'EMIT' else bs).outputs[0], mo.inputs[0]); at_.attribute_name = 'col' if k == 'd' else 'rgh'
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.004, max_ray_distance=.012, margin=12)
    im.filepath_raw = f'{OUT}/hand_{k}.png'; im.file_format = 'PNG'; im.save()

# ---- skeleton and export
ad = bpy.data.armatures.new('arm'); ao = bpy.data.objects.new('armrig', ad); sc.collection.objects.link(ao)
bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
par = {'fore': 'upper', 'twist': 'fore', 'hand': 'twist', 'f11': 'hand', **{f'm{i}': 'hand' for i in range(1, 5)}, **{f'f{f}1': f'm{f-1}' for f in range(2, 6)}, **{f'f{f}{j}': f'f{f}{j-1}' for f in range(1, 6) for j in (2, 3)}}
src = {'upper': 'upperarm02', 'fore': 'lowerarm01', 'twist': 'lowerarm02', 'hand': 'wrist', **{f'm{i}': f'metacarpal{i}' for i in range(1, 5)}, **{f'f{f}{j}': f'finger{f}-{j}' for f in range(1, 6) for j in (1, 2, 3)}}
for k, s in src.items():
    e = ad.edit_bones.new(k); e.head = Vector(P('upperarm01' if k == 'upper' else s)); e.tail = Vector(P(s, True))
for i, f in enumerate(range(1, 6)):
    e = ad.edit_bones.new(f'e{f}'); e.head = Vector(P(f'finger{f}-3', True)); e.tail = e.head + Vector((0, 0, .01)); par[f'e{f}'] = f'f{f}3'
for k, p in par.items(): ad.edit_bones[k].parent = ad.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
low.modifiers.new('a', 'ARMATURE').object = ao; low.parent = ao
lmt.node_tree.nodes.clear(); lmt.node_tree.nodes.new('ShaderNodeOutputMaterial')
bpy.data.objects.remove(rig)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/hand.blend')
bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); ao.select_set(True)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/hand.glb', use_selection=True, export_materials='EXPORT', export_animations=False, export_yup=True, export_influence_nb=4, export_def_bones=False)
print('done', os.path.getsize(f'{OUT}/hand.glb'))
