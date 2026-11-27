"""
=============================================================================
 LÁMINA VIVA · «El océano»: pez y tortuga con esqueleto
-----------------------------------------------------------------------------
 Esta lámina no tiene SVG: las medidas están tomadas en píxeles de
 docs/ejemplo-ilustracion/lamina-oceano.png (1240×1754, mismo sistema que los
 SVG, así que lv.Sheet('el-oceano') funciona con sus valores por defecto).

   Pez      mira a la izquierda (−X), nada: el cuerpo ondula hasta la aleta.
   Tortuga  mira a la derecha (+X), camina despacio; su gesto es esconder la
            cabeza en el caparazón y volver a sacarla.

 Uso:  blender --background --factory-startup --python tools/blender/oceano_modelos.py
 Sale: assets/models/oceano/{pez,tortuga}.glb + oceano.blend (editable)
=============================================================================
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import lv_blender as lv  # noqa: E402
from lv_blender import blink, ellipsoid, lift, limb, smoothstep, surface_d, wave  # noqa: E402

OUT = os.path.join(lv.ROOT, 'assets', 'models', 'oceano')


def materials():
    lv.material('Ojo', (0.02, 0.015, 0.015, 1), 0.08)
    lv.material('Brillo', (1, 1, 1, 1), 0.1)
    lv.material('Blanco', (0.96, 0.96, 0.94, 1), 0.25)
    lv.material('Boca', (0.3, 0.06, 0.08, 1), 0.5)
    lv.material('Linea', (0.03, 0.03, 0.03, 1), 0.6)


# =============================================================================
#  AYUDAS LOCALES
# =============================================================================
def aplanar(obj, sh, seeds_for, oscuras=False):
    """Tras lv.paint: si el triángulo UV de una cara atraviesa OTRA zona de color (una burbuja
    dibujada encima del pez, una pata sobre el caparazón…), la cara entera toma el color de
    una de sus esquinas. oscuras=True: también si cruza una línea negra."""
    me = obj.data
    uvl = me.uv_layers.active.data
    vseeds = [tuple(seeds_for(i) if callable(seeds_for) else seeds_for) for i in range(len(me.vertices))]
    L, R, n = sh.light, sh.R, 0
    bary = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1 / 3, 1 / 3, 1 / 3)]
    for poly in me.polygons:
        vs = [vseeds[v] for v in poly.vertices]
        mask = sh.region(list(max(set(vs), key=vs.count)))[0]
        uvs = [uvl[li].uv.copy() for li in poly.loop_indices]
        bad = False
        for a, b, c in bary:
            u = a * uvs[0][0] + b * uvs[1][0] + c * uvs[2][0]
            v = a * uvs[0][1] + b * uvs[1][1] + c * uvs[2][1]
            r = min(sh.H - 1, max(0, int((1 - v) * lv.ASPECT * R)))
            q = min(sh.Wd - 1, max(0, int(u * R)))
            if not mask[r, q] and (L[r, q] or oscuras):
                bad = True
                break
        if bad:
            n += 1
            for li in poly.loop_indices:
                uvl[li].uv = uvs[0]
    print(f'  {obj.name}: {n} caras aplanadas')


def plate(sh, coll, name, pts, d=0, thick=8, bevel=3, mat=lv.COLORABLE):
    """Lámina con volumen (aletas): contorno (x, y) del dibujo, grosor `thick` en px, bordes redondeados."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = sh.px(thick) / 2
    cu.bevel_depth = sh.px(bevel)
    cu.bevel_resolution = 2
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts):
        w = sh.W(x, y)
        sp.points[i].co = (w.x, w.z, 0, 1)
    sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu)
    coll.objects.link(o)
    o.rotation_euler = (math.radians(90), 0, 0)               # plano XY de la curva → plano XZ (la hoja)
    o.location = (0, sh.px(d), 0)
    lv.only(o)
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[mat])
    return o


def dome(sh, coll, name, x, y, rx, ry, rd, flat=0.12, seg=40):
    """Caparazón: elipsoide con la mitad de abajo aplastada (panza plana)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=(0, 0, 0))
    o = bpy.context.active_object
    for v in o.data.vertices:
        if v.co.z < 0:
            v.co.z *= flat
    o.scale = (sh.px(rx), sh.px(rd), sh.px(ry))
    o.location = sh.W(x, y)
    o.name = name
    lv.move_to(o, coll)
    lv.only(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[lv.COLORABLE])
    return o


def zona_caja(sh, seed):
    """Caja (x0, x1, y0, y1) en px del SVG de la zona blanca de una semilla."""
    rr, cc = np.nonzero(sh.region([seed])[0])
    x, y = (cc / sh.R - sh.OX) / sh.S, (rr / sh.R - sh.OY) / sh.S
    return x.min(), x.max(), y.min(), y.max()


def placa_curva(sh, coll, name, pts2d, depth, mat=lv.COLORABLE):
    """Abanico de triángulos (centro + anillos) pegado a una superficie: depth(x, y) → d."""
    import bmesh
    cx = sum(p[0] for p in pts2d) / len(pts2d)
    cy = sum(p[1] for p in pts2d) / len(pts2d)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = [[bm.verts.new(sh.W(cx, cy, depth(cx, cy)))]]
    for k in (0.5, 1.0):
        ring = []
        for x, y in pts2d:
            px, py = cx + (x - cx) * k, cy + (y - cy) * k
            ring.append(bm.verts.new(sh.W(px, py, depth(px, py))))
        rings.append(ring)
    n = len(pts2d)
    for j in range(n):
        bm.faces.new((rings[0][0], rings[1][j], rings[1][(j + 1) % n]))
        bm.faces.new((rings[1][j], rings[2][j], rings[2][(j + 1) % n], rings[1][(j + 1) % n]))
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    for poly in o.data.polygons:
        poly.use_smooth = True
    o.data.materials.append(bpy.data.materials[mat])
    return o


# =============================================================================
#  PEZ (mira a la izquierda; nada)
# =============================================================================
def pez(sh):
    c = lv.collection('Pez')
    BODY = [(400, 700), (640, 600)]                             # cuerpo (las rayas no cierran zonas) + franja junto a la cola
    FIN = [(760, 640)]                                          # aleta de la cola: también colorea las demás aletas
    BX, BY, BRX, BRY, BRD = 440, 640, 230, 132, 66
    parts = [
        ellipsoid(sh, 'cuerpo', BX, BY, BRX, BRY, BRD),
        limb(sh, 'cola', (585, 640, 0), (668, 640, 0), 70, 26),
    ]
    body = lv.organic('Pez.cuerpo', parts, c, tris=7000)

    def piel(x, y, side=-1):
        """Profundidad de la superficie del pez en (x, y): elipsoide ∪ pedúnculo."""
        q = 1 - ((x - BX) / BRX) ** 2 - ((y - BY) / BRY) ** 2
        e = BRD * math.sqrt(max(q, 0))
        t = max(0.0, min(1.0, (x - 585) / 83))
        r = 70 - 44 * t
        k = math.sqrt(max(r * r - (x - (585 + 83 * t)) ** 2 - (y - 640) ** 2, 0))
        return side * max(e, k)
    EX, EY = 330, 615
    ed = piel(EX, EY) + 2
    bones = [('cuerpo', (440, 640, 0), (250, 640, 0), None),
             ('cola1', (440, 640, 0), (565, 640, 0), 'cuerpo'),
             ('cola2', (565, 640, 0), (655, 640, 0), 'cola1'),
             ('aleta', (655, 640, 0), (800, 640, 0), 'cola2'),
             ('boca', (212, 655, 0), (195, 655, 0), 'cuerpo'),
             ('aleta0', (440, 686, -58), (410, 716, -64), 'cuerpo'),
             ('aleta1', (440, 686, 58), (410, 716, 64), 'cuerpo'),
             ('ojo0', (EX, EY, ed), (EX, EY, ed - 20), 'cuerpo'),
             ('ojo1', (EX, EY, -ed), (EX, EY, -ed + 20), 'cuerpo')]
    arm = lv.armature(sh, c, 'Pez', bones)

    def wb(x, y, d):
        k1, k2 = smoothstep(430, 510, x), smoothstep(555, 625, x)
        return {'cuerpo': 1 - k1, 'cola1': k1 * (1 - k2), 'cola2': k1 * k2}
    lv.skin(body, arm, lv.tag_weights(sh, body, {'cuerpo': wb, 'cola': wb}))
    table = {'cuerpo': BODY, 'cola': BODY}
    lv.paint(body, sh, lv.seeds_by_tag(body, table))
    aplanar(body, sh, lv.seeds_by_tag(body, table), oscuras=True)

    # Rayas del dibujo: surcos oscuros en 3D (a los dos lados), se doblan con el cuerpo
    for j, (a, ctl, b) in enumerate((((470, 540), (493, 640), (468, 742)), ((545, 537), (568, 640), (545, 742)), ((612, 550), (634, 640), (612, 732)))):
        for i, s in enumerate((-1, 1)):
            st = lv.solid(sh, c, f'Pez.raya{j}{i}', 'tube', 'Linea', pts=[(x, y, piel(x, y, s) - s * 0.5) for x, y in lv.qbez(a, ctl, b, 12)], r=3.5)
            lv.skin(st, arm, lambda v, st=st: wb(*sh.svg(st.data.vertices[v].co)), 1)

    tail = plate(sh, c, 'Pez.aleta', [(648, 640), (690, 604), (812, 505), (802, 575), (794, 640), (802, 705), (812, 768), (690, 676)], thick=12, bevel=4)
    lv.paint(tail, sh, FIN)
    aplanar(tail, sh, FIN, oscuras=True)
    lv.attach(tail, arm, 'aleta')
    dorsal = plate(sh, c, 'Pez.dorsal', [(370, 535), (380, 500), (420, 462), (470, 448), (515, 456), (540, 483), (545, 528), (460, 522)], thick=10, bevel=3)
    lv.paint(dorsal, sh, FIN)
    aplanar(dorsal, sh, FIN, oscuras=True)
    lv.skin(dorsal, arm, lambda i: lv.split(sh.svg(dorsal.data.vertices[i].co)[0], 440, 520, 'cuerpo', 'cola1'), 1)
    for i, s in enumerate((-1, 1)):
        f = lv.solid(sh, c, f'Pez.aleta{i}', 'ellipsoid', x=422, y=704, rx=36, ry=14, rd=4, d=piel(422, 704, s) + s * 4, rot=-35, seg=16)
        lv.paint(f, sh, FIN)
        lv.attach(f, arm, f'aleta{i}')
        d0 = s * abs(ed)
        w = lv.solid(sh, c, f'Pez.ojo{i}', 'ellipsoid', 'Blanco', x=EX, y=EY, rx=27, ry=27, rd=10, d=d0, seg=20)
        p = lv.solid(sh, c, f'Pez.pupila{i}', 'ellipsoid', 'Ojo', x=EX - 2, y=EY, rx=12, ry=12, rd=5, d=d0 + s * 8, seg=16)
        b = lv.solid(sh, c, f'Pez.brillo{i}', 'ellipsoid', 'Brillo', x=EX + 2, y=EY - 5, rx=4, ry=4, rd=2, d=d0 + s * 12, seg=8)
        lv.attach(w, arm, 'cuerpo')
        for o in (p, b):
            lv.attach(o, arm, f'ojo{i}')
    mouth = lv.solid(sh, c, 'Pez.boca', 'ellipsoid', 'Boca', x=210, y=656, rx=7, ry=6, rd=16, seg=16)
    lv.attach(mouth, arm, 'boca')

    # ---------------- animaciones ----------------
    def undula(clip, amp, cycles, lag=0.12, body=0.35):
        clip.rotate('cuerpo', lambda t: [('Z', wave(t, -amp * body, cycles))])
        clip.rotate('cola1', lambda t: [('Z', wave(t, amp, cycles, -lag))])
        clip.rotate('cola2', lambda t: [('Z', wave(t, amp * 1.5, cycles, -2 * lag))])
        clip.rotate('aleta', lambda t: [('Z', wave(t, amp * 2, cycles, -3 * lag))])

    look = lambda t: 6 * lift(t, 0.2, 0.25, 0.45, 0.5) - 6 * lift(t, 0.6, 0.65, 0.85, 0.9)
    idle = lv.Clip(arm, 'Idle', 72)
    undula(idle, 5, 2)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 5, 1)))
    idle.rotate('aleta0', lambda t: [('X', -20 + wave(t, 18, 4))]).rotate('aleta1', lambda t: [('X', 20 - wave(t, 18, 4))])
    idle.scale('boca', lambda t: (1, 1, 1 + 1.2 * max(0.0, math.sin(6 * math.pi * t))))            # boquea
    idle.move('ojo0', lambda t: (look(t), 0, 0)).move('ojo1', lambda t: (look(t), 0, 0))
    idle.bake(sh)

    swim = lv.Clip(arm, 'Caminar', 24)
    undula(swim, 11, 1)
    swim.move('cuerpo', lambda t: (0, 0, wave(t, 3, 2)))
    swim.rotate('aleta0', lambda t: [('X', -10 + wave(t, 25, 2))]).rotate('aleta1', lambda t: [('X', 10 - wave(t, 25, 2))])
    swim.scale('boca', lambda t: (1, 1, 1 + 0.6 * max(0.0, math.sin(4 * math.pi * t))))
    swim.bake(sh)

    act = lv.Clip(arm, 'Accion', 66)                            # salta fuera del agua, da una voltereta y chapotea
    p = lambda t: smoothstep(0.12, 0.62, t)
    air = lambda t: lift(t, 0.12, 0.13, 0.61, 0.62)
    splash = lambda t: lift(t, 0.62, 0.66, 0.9, 1.0)
    act.move('cuerpo', lambda t: (0, 0, 110 * math.sin(math.pi * p(t))))
    act.rotate('cuerpo', lambda t: [('Y', 35 * math.cos(math.pi * p(t)) * air(t)), ('X', 360 * p(t))])
    act.rotate('cola1', lambda t: [('Z', wave(t, 14, 6) * (1 - air(t)) + wave(t, 22, 9) * splash(t))])
    act.rotate('cola2', lambda t: [('Z', wave(t, 20, 6, -0.1) * (1 - air(t)) + wave(t, 30, 9, -0.1) * splash(t))])
    act.rotate('aleta', lambda t: [('Z', wave(t, 26, 6, -0.2) * (1 - air(t)) + wave(t, 40, 9, -0.2) * splash(t))])
    act.rotate('aleta0', lambda t: [('X', -45 * air(t))]).rotate('aleta1', lambda t: [('X', 45 * air(t))])
    act.scale('boca', lambda t: (1, 1, 1 + 2.5 * air(t)))
    act.bake(sh)
    return c, arm


# =============================================================================
#  TORTUGA (mira a la derecha, +X; camina despacio)
# =============================================================================
def tortuga(sh):
    c = lv.collection('Tortuga')
    SHELL = [(560, 1150)]                                       # caparazón (los hexágonos son escudos en 3D)
    HEXES = [(641, 1100), (765, 1070), (887, 1100), (705, 1150), (825, 1150)]
    HEAD = [(1040, 1080)]
    HX, HY, HR, HRD = 1065, 1110, 54, 48
    LEGS = [(895, -105), (895, 105), (600, -105), (600, 105)]   # delanteras cerca/lejos, traseras cerca/lejos
    LEG_SEEDS = [(895, 1230), (895, 1230), (600, 1230), (600, 1230)]
    parts = [
        ellipsoid(sh, 'vientre', 760, 1186, 212, 22, 150),
        limb(sh, 'cuello', (925, 1176, 0), (1022, 1134, 0), 34, 29),
        ellipsoid(sh, 'cabeza', HX, HY, HR, HR - 2, HRD),
    ]
    for i, (x, d) in enumerate(LEGS):
        parts += [limb(sh, f'pata{i}', (x, 1180, d), (x + 6, 1222, d), 30, 27),
                  ellipsoid(sh, f'pata{i}', x + 6, 1232, 48, 24, 36, d)]
    body = lv.organic('Tortuga.cuerpo', parts, c, tris=7000)

    bones = [('cuerpo', (600, 1180, 0), (960, 1180, 0), None),
             ('cuello', (925, 1176, 0), (1018, 1136, 0), 'cuerpo'),
             ('cabeza', (1018, 1136, 0), (1105, 1105, 0), 'cuello'),
             ('cola', (528, 1176, 0), (455, 1172, 0), 'cuerpo')]
    for i, (x, d) in enumerate(LEGS):
        bones += [(f'pata{i}.sup', (x, 1180, d), (x + 4, 1215, d), 'cuerpo'),
                  (f'pata{i}.inf', (x + 4, 1215, d), (x + 8, 1255, d), f'pata{i}.sup')]
    for i, s in enumerate((-1, 1)):
        dz = surface_d(HX, HY, HR, HR - 2, HRD, 0, 1077, 1095, s)
        bones.append((f'ojo{i}', (1077, 1095, dz), (1077, 1095, dz + s * 15), 'cabeza'))
    arm = lv.armature(sh, c, 'Tortuga', bones)

    rules = {'vientre': lambda *a: {'cuerpo': 1},
             'cuello': lambda x, y, d: {'cuello': smoothstep(935, 985, x), 'cuerpo': 1 - smoothstep(935, 985, x)},
             'cabeza': lambda *a: {'cabeza': 1}}
    for i in range(4):
        rules[f'pata{i}'] = lv.leg_rule(1192, 1215, 'cuerpo', f'pata{i}.sup', f'pata{i}.inf')
    lv.skin(body, arm, lv.tag_weights(sh, body, rules))
    table = {'vientre': HEAD, 'cuello': HEAD, 'cabeza': HEAD}
    table.update({f'pata{i}': [s] for i, s in enumerate(LEG_SEEDS)})
    lv.paint(body, sh, lv.seeds_by_tag(body, table))
    aplanar(body, sh, lv.seeds_by_tag(body, table))

    SX, SY, SRX, SRY, SRD = 758, 1182, 242, 160, 172
    shell = dome(sh, c, 'Tortuga.caparazon', SX, SY, SRX, SRY, SRD)
    lv.paint(shell, sh, SHELL)
    aplanar(shell, sh, SHELL, oscuras=True)
    lv.attach(shell, arm, 'cuerpo')

    def sobre(extra, side):
        """Profundidad de la superficie del caparazón inflado `extra` px (para pegar los escudos)."""
        return lambda x, y: side * (SRD + extra) * math.sqrt(max(0.0, 1 - ((x - SX) / (SRX + extra)) ** 2 - ((y - SY) / (SRY + extra)) ** 2))
    for k, seed in enumerate(HEXES):                            # escudos hexagonales: borde negro + zona coloreable
        x0, x1, y0, y1 = zona_caja(sh, seed)
        cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 2, (y1 - y0) / 2 + 2
        for i, s in enumerate((-1, 1)):
            for name, m, grow, lift_px in (('borde', 'Linea', 6, 2.0), ('escudo', lv.COLORABLE, 0, 4.0)):
                w, h = hw + grow, hh + grow
                hexa = [(cx + w, cy), (cx + w * 0.5, cy + h), (cx - w * 0.5, cy + h), (cx - w, cy), (cx - w * 0.5, cy - h), (cx + w * 0.5, cy - h)]
                hexa = [p for j in range(6) for p in (hexa[j], ((hexa[j][0] + hexa[(j + 1) % 6][0]) / 2, (hexa[j][1] + hexa[(j + 1) % 6][1]) / 2))]
                o = placa_curva(sh, c, f'Tortuga.{name}{k}{i}', hexa, sobre(lift_px, s), m)
                if m == lv.COLORABLE:
                    lv.paint(o, sh, [seed])
                lv.attach(o, arm, 'cuerpo')
    tail = lv.solid(sh, c, 'Tortuga.cola', 'cone', a=(535, 1176, 0), b=(452, 1170, 0), r=20, r2=4, flat=0.7)
    lv.paint(tail, sh, [(480, 1170)])
    lv.attach(tail, arm, 'cola')
    for i, s in enumerate((-1, 1)):
        for o in lv.eye(sh, c, f'Tortuga.ojo{i}', 1077, 1095, 9, surface_d(HX, HY, HR, HR - 2, HRD, 0, 1077, 1095, s), side=s):
            lv.attach(o, arm, f'ojo{i}')

    # ---------------- animaciones (mira a la derecha: signos espejados) ----------------
    gait = {0: 0.0, 3: 0.0, 1: 0.5, 2: 0.5}
    idle = lv.Clip(arm, 'Idle', 96)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 1.2, 2)))
    look = lambda t: 22 * lift(t, 0.12, 0.2, 0.36, 0.44) - 22 * lift(t, 0.56, 0.64, 0.78, 0.86)
    idle.rotate('cuello', lambda t: [('Z', look(t) * 0.4), ('Y', wave(t, 4, 2))])
    idle.rotate('cabeza', lambda t: [('Z', look(t) * 0.6), ('Y', -6 * lift(t, 0.44, 0.48, 0.52, 0.56))])
    idle.rotate('cola', lambda t: [('Z', wave(t, 12, 3))])
    idle.rotate('pata0.sup', lambda t: [('Y', -8 * lift(t, 0.3, 0.36, 0.42, 0.48))])            # mueve una aleta
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.5) * blink(t, 0.9))).scale('ojo1', lambda t: (1, 1, blink(t, 0.5) * blink(t, 0.9)))
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 32)
    for i in range(4):
        ph = gait[i]
        walk.rotate(f'pata{i}.sup', lambda t, ph=ph: [('Y', -wave(t, 18, 1, ph))])
        walk.rotate(f'pata{i}.inf', lambda t, ph=ph: [('Y', 34 * max(0.0, math.cos(2 * math.pi * (t + ph))))])
    walk.move('cuerpo', lambda t: (0, 0, 2 * math.cos(4 * math.pi * t)))
    walk.rotate('cuerpo', lambda t: [('Z', wave(t, 3, 1)), ('X', wave(t, 1.5, 1))])
    walk.move('cuello', lambda t: (wave(t, 5, 2), 0, 0))
    walk.rotate('cabeza', lambda t: [('Y', wave(t, 3, 2, 0.2))])
    walk.rotate('cola', lambda t: [('Z', wave(t, 10, 1))])
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 72)                            # esconde la cabeza en el caparazón y vuelve a salir
    hide = lambda t: lift(t, 0.08, 0.2, 0.5, 0.62)
    peek = lambda t: lift(t, 0.62, 0.7, 0.82, 0.92)
    act.move('cuello', lambda t: (-118 * hide(t) + 14 * peek(t), 0, 8 * hide(t)))
    act.rotate('cabeza', lambda t: [('Y', -16 * peek(t)), ('Z', wave(t, 14, 2) * peek(t))])
    for i in range(4):
        act.move(f'pata{i}.sup', lambda t: (0, 0, 26 * hide(t)))
    act.move('cuerpo', lambda t: (0, 0, -10 * hide(t)))
    act.scale('ojo0', lambda t: (1, 1, 1 - 0.88 * lift(t, 0.08, 0.14, 0.56, 0.64)))
    act.scale('ojo1', lambda t: (1, 1, 1 - 0.88 * lift(t, 0.08, 0.14, 0.56, 0.64)))
    act.rotate('cola', lambda t: [('Z', wave(t, 25, 4) * peek(t))])
    act.bake(sh)
    return c, arm


def main():
    lv.reset_scene()
    materials()
    sh = lv.Sheet('el-oceano')
    built = {name: fn(sh) for name, fn in (('pez', pez), ('tortuga', tortuga))}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'oceano.blend'))
    for name, (coll, arm) in built.items():
        lv.export(coll, arm, os.path.join(OUT, f'{name}.glb'))


main()
