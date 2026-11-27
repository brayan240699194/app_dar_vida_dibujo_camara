"""
=============================================================================
 LÁMINA VIVA · Biblioteca para crear personajes 3D en Blender
-----------------------------------------------------------------------------
 Cada personaje se construye con las medidas del dibujo de su lámina (SVG de
 assets/ilustraciones/) y se exporta a .glb con esqueleto y animaciones:
   Idle     respira, parpadea y mira (bucle)
   Caminar  ciclo de paso en el sitio (bucle; la app lo desplaza)
   Accion   su gesto propio (mugir, picotear, olfatear…), una vez

 Coordenadas: el modelo se guarda en unidades de HOJA (ancho = 1).
   Blender X = x de la hoja · Blender Z = −y de la hoja · Blender −Y = hacia el alumno
 Color: cada vértice toma el color de la ZONA del dibujo que le corresponde.
   Se proyecta de frente sobre la lámina y, si cae en una línea negra o fuera de
   su zona, se «pega» al punto más cercano de su zona (relleno por inundación
   sobre assets/targets/<id>-impresion.png). Así la forma 3D puede ser más
   natural que el dibujo y el color sigue cayendo en su sitio.
=============================================================================
"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ASPECT = 1.414
COLORABLE = 'Colorable'
TAGS = {}                              # malla orgánica → etiqueta (parte) de cada vértice


# =============================================================================
#  ESCENA Y MATERIALES
# =============================================================================
def reset_scene(fps=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.render.fps = fps
    material(COLORABLE, (1, 1, 1, 1), 0.8)


def material(name, rgba, rough=0.6, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if bpy.app.version < (5, 0):
        m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = rgba
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    return m


def only(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def move_to(o, coll):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    return o


# =============================================================================
#  LÁMINA: coordenadas del SVG ↔ hoja ↔ píxeles, y zonas de color
# =============================================================================
class Sheet:
    """Lámina ilustrada: el SVG (svg_w×svg_h) se encaja en la hoja como en crear-lamina.html."""

    BOX = (0.11, 0.232, 0.89, 1.31)

    def __init__(self, sheet_id, svg_w=1240, svg_h=1754, res=1240):
        x0, y0, x1, y1 = self.BOX
        bw, bh = x1 - x0, y1 - y0
        self.S = min(bw / svg_w, bh / svg_h)
        self.OX = x0 + (bw - svg_w * self.S) / 2
        self.OY = y0 + (bh - svg_h * self.S) / 2
        self.R = res                                   # píxeles por unidad de hoja
        img = bpy.data.images.load(os.path.join(ROOT, 'assets', 'targets', f'{sheet_id}-impresion.png'))
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        gray = px.reshape(h, w, 4)[::-1, :, :3].mean(axis=2)
        step = max(1, round(w / res))
        self.light = gray[::step, ::step] > 0.55
        self.H, self.Wd = self.light.shape
        bpy.data.images.remove(img)
        self._regions = {}

    # --- conversiones ---
    def W(self, x, y, d=0.0):
        """Punto del SVG (x, y) con profundidad d (px del SVG; negativo = hacia el alumno)."""
        return Vector((self.OX + x * self.S, d * self.S, -(self.OY + y * self.S)))

    def svg(self, p):
        """Punto de Blender → (x, y, d) del SVG."""
        return ((p.x - self.OX) / self.S, (-p.z - self.OY) / self.S, p.y / self.S)

    def px(self, n):
        return n * self.S

    def rc(self, x, y):
        return (int(round((self.OY + y * self.S) * self.R)), int(round((self.OX + x * self.S) * self.R)))

    def uv_rc(self, r, c):
        return (c / self.R, 1 - (r / self.R) / ASPECT)

    # --- zonas (relleno por inundación) ---
    def _flood(self, r0, c0, win=520):
        L = self.light
        if not L[r0, c0]:                              # semilla sobre línea: busca el blanco más cercano
            pts = np.argwhere(L[max(0, r0 - 12):r0 + 13, max(0, c0 - 12):c0 + 13])
            if not len(pts):
                raise ValueError(f'semilla ({r0},{c0}) sobre una zona negra')
            d = ((pts - [min(12, r0), min(12, c0)]) ** 2).sum(1)
            r0, c0 = pts[d.argmin()] + [max(0, r0 - 12), max(0, c0 - 12)]
        r1, r2, c1, c2 = max(0, r0 - win), min(self.H, r0 + win), max(0, c0 - win), min(self.Wd, c0 + win)
        Lw = L[r1:r2, c1:c2]
        m = np.zeros_like(Lw)
        m[r0 - r1, c0 - c1] = True
        for i in range(4000):
            n = m.copy()
            n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
            n &= Lw
            if i % 16 == 15 and np.array_equal(n, m):
                break
            m = n
        if m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any():
            print(f'  ⚠ la zona de ({r0},{c0}) toca el borde de la ventana: ¿semilla fuera del personaje?')
        full = np.zeros_like(L)
        full[r1:r2, c1:c2] = m
        return full

    def region(self, seeds, erode=3):
        """Unión de las zonas blancas que contienen las semillas (x, y del SVG), un poco erosionada."""
        key = (tuple(seeds), erode)
        if key not in self._regions:
            m = np.zeros_like(self.light)
            for x, y in seeds:
                m |= self._flood(*self.rc(x, y))
            for _ in range(erode):
                e = m.copy()
                e[1:] &= m[:-1]; e[:-1] &= m[1:]; e[:, 1:] &= m[:, :-1]; e[:, :-1] &= m[:, 1:]
                m = e if e.any() else m
            self._regions[key] = (m, np.argwhere(m)[::2])
        return self._regions[key]


def paint(obj, sheet, seeds_for, default=None):
    """UV de cada vértice = su punto en la lámina, pegado a la zona de su etiqueta.
    seeds_for: función (índice de vértice) → lista de semillas, o una lista fija.
    Cada cara usa la zona de la mayoría de sus vértices: así una cara entre dos zonas
    no interpola el color a través de la línea negra que las separa."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    mw = obj.matrix_world
    vseeds = [tuple(seeds_for(i) if callable(seeds_for) else seeds_for) for i in range(len(me.vertices))]
    corner = {}                                            # (vértice, semillas) → [índices de esquina]
    for poly in me.polygons:
        vs = [vseeds[v] for v in poly.vertices]
        fs = max(set(vs), key=vs.count)
        for li, v in zip(poly.loop_indices, poly.vertices):
            corner.setdefault((v, fs), []).append(li)
    groups = {}
    for (v, fs) in corner:
        groups.setdefault(fs, []).append(v)
    uvl = me.uv_layers.active.data
    for seeds, idx in groups.items():
        mask, coords = sheet.region(list(seeds))
        P = np.array([mw @ me.vertices[i].co for i in idx])
        R = np.clip(np.round(-P[:, 2] * sheet.R).astype(int), 0, sheet.H - 1)
        C = np.clip(np.round(P[:, 0] * sheet.R).astype(int), 0, sheet.Wd - 1)
        bad = np.where(~mask[R, C])[0]
        for s in range(0, len(bad), 256):
            b = bad[s:s + 256]
            d = (R[b, None] - coords[None, :, 0]) ** 2 + (C[b, None] - coords[None, :, 1]) ** 2
            k = d.argmin(1)
            R[b], C[b] = coords[k, 0], coords[k, 1]
        for j, v in enumerate(idx):
            uv = sheet.uv_rc(R[j], C[j])
            for li in corner[(v, seeds)]:
                uvl[li].uv = uv


# =============================================================================
#  FORMAS
# =============================================================================
class Part:
    """Primitiva de un cuerpo orgánico (se funden todas en una sola malla)."""

    def __init__(self, tag, kind, a, b=None, radii=(1, 1, 1), rot=0.0):
        self.tag, self.kind, self.a, self.b, self.radii, self.rot = tag, kind, a, b, radii, rot

    def dist(self, p):
        """Distancia normalizada (1 = superficie) para decidir a qué parte pertenece un vértice."""
        if self.kind == 'ellipsoid':
            q = Matrix.Rotation(-self.rot, 3, 'Y') @ (p - self.a)
            return math.sqrt(sum((q[i] / self.radii[i]) ** 2 for i in range(3)))
        ab = self.b - self.a
        t = max(0.0, min(1.0, (p - self.a).dot(ab) / ab.length_squared))
        r = self.radii[0] + (self.radii[1] - self.radii[0]) * t
        return (p - (self.a + ab * t)).length / r


def ellipsoid(sh, tag, x, y, rx, ry, rd, d=0, rot=0):
    """Elipsoide: centro (x, y), radios en px del SVG; rd = media profundidad; rot en grados (como el SVG)."""
    return Part(tag, 'ellipsoid', sh.W(x, y, d), radii=(sh.px(rx), sh.px(rd), sh.px(ry)), rot=math.radians(rot))


def limb(sh, tag, a, b, r1, r2=None):
    """Cápsula cónica entre a=(x, y, d) y b=(x, y, d), radios r1 → r2."""
    return Part(tag, 'capsule', sh.W(*a), sh.W(*b), radii=(sh.px(r1), sh.px(r2 if r2 is not None else r1)))


def _make_part_mesh(p, coll):
    if p.kind == 'ellipsoid':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1, location=p.a)
        o = bpy.context.active_object
        o.scale = p.radii
        o.rotation_euler = (0, p.rot, 0)
    else:
        ab = p.b - p.a
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=p.radii[0], radius2=p.radii[1], depth=ab.length)
        o = bpy.context.active_object
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = ab.normalized().to_track_quat('Z', 'Y')
        o.location = (p.a + p.b) / 2
        objs = [o]
        for c, r in ((p.a, p.radii[0]), (p.b, p.radii[1])):          # extremos redondeados
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=c)
            objs.append(bpy.context.active_object)
        bpy.ops.object.select_all(action='DESELECT')
        for x in objs:
            x.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.join()
    move_to(o, coll)
    only(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def organic(name, parts, coll, voxel=0.0028, smooth=6, tris=9000):
    """Funde las primitivas en un cuerpo continuo (remallado por vóxeles + suavizado)."""
    objs = [_make_part_mesh(p, coll) for p in parts]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    o.data.remesh_voxel_size = voxel
    o.data.remesh_voxel_adaptivity = 0
    bpy.ops.object.voxel_remesh()
    sm = o.modifiers.new('suave', 'CORRECTIVE_SMOOTH')
    sm.factor, sm.iterations, sm.use_only_smooth = 0.7, smooth, True
    sm.rest_source = 'ORCO'
    bpy.ops.object.modifier_apply(modifier=sm.name)
    lap = o.modifiers.new('lap', 'SMOOTH')
    lap.factor, lap.iterations = 0.6, smooth
    bpy.ops.object.modifier_apply(modifier=lap.name)
    ntri = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if ntri > tris:
        dec = o.modifiers.new('dec', 'DECIMATE')
        dec.ratio = tris / ntri
        bpy.ops.object.modifier_apply(modifier=dec.name)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(bpy.data.materials[COLORABLE])
    # etiqueta de cada vértice: la primitiva más cercana
    TAGS[o.name] = [min(parts, key=lambda p: p.dist(v.co)).tag for v in o.data.vertices]
    return o


def solid(sh, coll, name, kind, mat=COLORABLE, **k):
    """Pieza rígida suelta (ojos, cuernos, pezuñas, plumas…)."""
    if kind == 'ellipsoid':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=k.get('seg', 24), ring_count=k.get('seg', 24) // 2, radius=1,
                                             location=sh.W(k['x'], k['y'], k.get('d', 0)))
        o = bpy.context.active_object
        o.scale = (sh.px(k['rx']), sh.px(k['rd']), sh.px(k['ry']))
        o.rotation_euler = (math.radians(k.get('tilt', 0)), math.radians(k.get('rot', 0)), math.radians(k.get('yaw', 0)))
    elif kind in ('cone', 'cylinder'):
        a, b = sh.W(*k['a']), sh.W(*k['b'])
        ab = b - a
        if kind == 'cone':
            bpy.ops.mesh.primitive_cone_add(vertices=k.get('seg', 20), radius1=sh.px(k['r']), radius2=sh.px(k.get('r2', k['r'] * 0.15)), depth=ab.length)
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=k.get('seg', 16), radius=sh.px(k['r']), depth=ab.length)
        o = bpy.context.active_object
        z = ab.normalized()
        y = Vector((0, 1, 0)) if abs(z.y) < 0.9 else Vector((1, 0, 0))
        x = y.cross(z).normalized()
        y = z.cross(x)
        o.matrix_world = Matrix.Translation((a + b) / 2) @ Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Diagonal((1, k.get('flat', 1), 1, 1))
    elif kind == 'tube':
        cu = bpy.data.curves.new(name, 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = sh.px(k['r'])
        cu.bevel_resolution = 4
        cu.use_fill_caps = True
        sp = cu.splines.new('POLY')
        sp.points.add(len(k['pts']) - 1)
        for i, p in enumerate(k['pts']):
            sp.points[i].co = (*sh.W(*p), 1)
        o = bpy.data.objects.new(name, cu)
        coll.objects.link(o)
        only(o)
        bpy.ops.object.convert(target='MESH')
        o = bpy.context.active_object
    o.name = name
    move_to(o, coll)
    only(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[mat])
    return o


def qbez(p0, c, p1, n=10):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]) for t in (i / n for i in range(n + 1))]


def surface_d(cx, cy, rx, ry, rd, d0, x, y, side=-1):
    """Profundidad de la superficie de un elipsoide en (x, y): para pegar ojos y narices."""
    q = 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
    return d0 + side * rd * math.sqrt(max(q, 0))


def eye(sh, coll, name, x, y, r, d, side=-1, mats=('Ojo', 'Brillo')):
    """Ojo brillante (globo oscuro + reflejo) mirando al alumno (side −1) o hacia atrás (+1)."""
    o = solid(sh, coll, name, 'ellipsoid', mats[0], x=x, y=y, rx=r, ry=r, rd=r * 0.6, d=d, seg=20)
    s = solid(sh, coll, name + '.brillo', 'ellipsoid', mats[1], x=x + r * 0.35, y=y - r * 0.4, rx=r * 0.32, ry=r * 0.32, rd=r * 0.2, d=d + side * r * 0.5, seg=12)
    return [o, s]


# =============================================================================
#  ESQUELETO, PESOS Y ANIMACIÓN
# =============================================================================
def armature(sh, coll, name, bones):
    """bones: [(nombre, cabeza(x, y, d), cola(x, y, d), padre)] en px del SVG."""
    data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, data)
    coll.objects.link(arm)
    only(arm)
    bpy.ops.object.mode_set(mode='EDIT')
    for bn, h, t, par in bones:
        eb = data.edit_bones.new(bn)
        eb.head, eb.tail = sh.W(*h), sh.W(*t)
        eb.roll = 0
        if par:
            eb.parent = data.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'STICK'
    return arm


def skin(obj, arm, weights_for, smooth_iters=8):
    """Pesos por vértice (función índice → {hueso: peso}) suavizados sobre la malla."""
    me = obj.data
    names = [b.name for b in arm.data.bones]
    n = len(me.vertices)
    Wt = np.zeros((n, len(names)), dtype=np.float32)
    for i in range(n):
        for b, w in weights_for(i).items():
            Wt[i, names.index(b)] = w
    if smooth_iters:
        e = np.array([ed.vertices[:] for ed in me.edges])
        deg = np.bincount(e.ravel(), minlength=n).astype(np.float32)[:, None] + 1
        for _ in range(smooth_iters):
            acc = Wt.copy()
            np.add.at(acc, e[:, 0], Wt[e[:, 1]])
            np.add.at(acc, e[:, 1], Wt[e[:, 0]])
            Wt = acc / deg
    Wt /= np.maximum(Wt.sum(1, keepdims=True), 1e-6)
    for j, bn in enumerate(names):
        vg = obj.vertex_groups.new(name=bn)
        for i in np.where(Wt[:, j] > 0.01)[0]:
            vg.add([int(i)], float(Wt[i, j]), 'REPLACE')
    attach(obj, arm)


def attach(obj, arm, bone=None):
    """Malla deformada por el esqueleto (bone=None) o pieza rígida colgada de un hueso."""
    mw = obj.matrix_world.copy()
    obj.parent = arm
    if bone:
        obj.parent_type = 'BONE'
        obj.parent_bone = bone
        bpy.context.view_layer.update()
        obj.matrix_world = mw
    else:
        obj.matrix_parent_inverse = arm.matrix_world.inverted()
        mod = obj.modifiers.new('Esqueleto', 'ARMATURE')
        mod.object = arm


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lift(t, a, b, c, d):
    """Sube de 0 a 1 entre a y b, se mantiene, y baja entre c y d."""
    return smoothstep(a, b, t) * (1 - smoothstep(c, d, t))


def split(v, a, b, first, second):
    """Reparte el peso entre dos huesos según v (transición suave entre a y b)."""
    k = smoothstep(a, b, v)
    return {first: 1 - k, second: k}


def leg_rule(top, knee, body_bone, sup, inf):
    """Pata: cuerpo → muslo cerca de la cadera (top), muslo → caña en la rodilla (knee)."""
    def r(x, y, d):
        k = smoothstep(top - 25, top + 15, y)
        j = smoothstep(knee - 18, knee + 18, y)
        return {body_bone: 1 - k, sup: k * (1 - j), inf: k * j}
    return r


def tag_weights(sh, body, rules):
    """Pesos de una malla orgánica: rules[etiqueta](x, y, d) → {hueso: peso}."""
    tags = TAGS[body.name]
    mw = body.matrix_world

    def fn(i):
        x, y, d = sh.svg(mw @ body.data.vertices[i].co)
        return rules[tags[i]](x, y, d)
    return fn


def seeds_by_tag(body, table):
    """Semillas de color de cada vértice según su etiqueta."""
    tags = TAGS[body.name]
    return lambda i: table[tags[i]]


class Clip:
    """Una animación del esqueleto. Las rotaciones se dan en ejes del MUNDO
    (X = hacia la izquierda/derecha de la hoja, Y = hacia el alumno, Z = arriba)."""

    AX = {'X': Vector((1, 0, 0)), 'Y': Vector((0, 1, 0)), 'Z': Vector((0, 0, 1))}

    def __init__(self, arm, name, frames, step=2):
        self.arm, self.name, self.frames, self.step = arm, name, frames, step
        arm.animation_data_create()
        self.action = bpy.data.actions.new(f'{arm.name}.{name}')
        self.action.use_fake_user = True
        arm.animation_data.action = self.action
        rest_pose(arm)
        self.rot, self.loc, self.scl = {}, {}, {}

    def rotate(self, bone, fn):
        """fn(t) → [(eje, grados), …] con t ∈ [0, 1]."""
        self.rot[bone] = fn
        return self

    def move(self, bone, fn):
        """fn(t) → (dx, dy, dz) en px del SVG (dy = hacia el alumno, dz = arriba)."""
        self.loc[bone] = fn
        return self

    def scale(self, bone, fn):
        """fn(t) → (sx, sy, sz) en ejes del mundo."""
        self.scl[bone] = fn
        return self

    def bake(self, sh):
        arm = self.arm
        for f in range(0, self.frames + 1, self.step):
            t = f / self.frames
            for pb in arm.pose.bones:
                rest = arm.data.bones[pb.name].matrix_local.to_3x3()
                inv = rest.inverted()
                q = Quaternion()
                for ax, deg in (self.rot[pb.name](t) if pb.name in self.rot else []):
                    q = Quaternion(inv @ self.AX[ax], math.radians(deg)) @ q
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = q
                dx, dy, dz = self.loc[pb.name](t) if pb.name in self.loc else (0, 0, 0)
                pb.location = inv @ Vector((sh.px(dx), sh.px(dy), sh.px(dz)))
                sx, sy, sz = self.scl[pb.name](t) if pb.name in self.scl else (1, 1, 1)
                ls = [[c * c for c in inv @ self.AX[k]] for k in 'XYZ']        # reparto ortonormal: suma 1
                pb.scale = Vector([sx * ls[0][i] + sy * ls[1][i] + sz * ls[2][i] for i in range(3)])
                pb.keyframe_insert('rotation_quaternion', frame=f)
                pb.keyframe_insert('location', frame=f)
                pb.keyframe_insert('scale', frame=f)
        # Pista NLA con el nombre limpio (Idle, Caminar, Accion): así cada .glb lleva SOLO
        # las animaciones de su animal, aunque otros esqueletos tengan huesos con el mismo nombre.
        ad = arm.animation_data
        track = ad.nla_tracks.new()
        track.name = self.name
        track.strips.new(self.name, 0, self.action)
        ad.action = None
        rest_pose(arm)
        return self


def rest_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_quaternion = Quaternion()
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def wave(t, amp, cycles=1, phase=0.0):
    return amp * math.sin(2 * math.pi * (t * cycles + phase))


def blink(t, at=0.72, width=0.05):
    """Escala vertical del ojo: 1 abierto, casi 0 a mitad del parpadeo."""
    k = abs(t - at) / width
    return 1 if k >= 1 else 0.12 + 0.88 * k * k


def export(coll, arm, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll.all_objects:
        o.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
        export_texcoords=True, export_normals=True, export_materials='EXPORT', export_skins=True,
        export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_def_bones=False, export_optimize_animation_size=True,
    )
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.all_objects if o.type == 'MESH')
    print(f'[lv] {os.path.relpath(path, ROOT)} · {tris} triángulos · {os.path.getsize(path) // 1024} KB')
