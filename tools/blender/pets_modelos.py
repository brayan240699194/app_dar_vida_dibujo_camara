"""
=============================================================================
 LÁMINA VIVA · «My Pets»: perro, gato y pájaro con esqueleto
-----------------------------------------------------------------------------
 Medidas tomadas de assets/ilustraciones/pets.svg (px del SVG). Cada animal
 tiene cuerpo orgánico de una pieza, huesos (patas con rodilla, cuello, cabeza,
 cola, orejas, ojos, boca) y tres animaciones: Idle, Caminar y Accion.

   Perro  mira a la izquierda (−X), cabeza de frente al alumno, camina al trote.
   Gato   dibujado sentado de frente: aquí está DE PIE (cuerpo hacia −X) con la
          cara mirando al alumno; al caminar gira la cabeza hacia donde va.
   Pájaro mira a la derecha (+X), vuela: en Idle aletea suave y mira alrededor.

 Uso:  blender --background --factory-startup --python tools/blender/pets_modelos.py
 Sale: assets/models/pets/{dog,cat,bird}.glb + pets.blend (editable)
=============================================================================
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
import lv_blender as lv  # noqa: E402
from lv_blender import blink, ellipsoid, lift, limb, smoothstep, surface_d, wave  # noqa: E402

OUT = os.path.join(lv.ROOT, 'assets', 'models', 'pets')


def materials():
    lv.material('Ojo', (0.02, 0.015, 0.015, 1), 0.08)
    lv.material('Brillo', (1, 1, 1, 1), 0.1)
    lv.material('Nariz', (0.05, 0.03, 0.03, 1), 0.25)
    lv.material('Boca', (0.35, 0.05, 0.07, 1), 0.5)
    lv.material('Bigote', (0.12, 0.1, 0.1, 1), 0.6)


# =============================================================================
#  AYUDAS LOCALES (piezas que la biblioteca no trae)
# =============================================================================
def recortar(sh, seeds, keep):
    """Quita de la zona de color de `seeds` los píxeles donde keep(x, y) (px del SVG) es falso.
    Sirve para que los vértices no caigan junto a líneas interiores (bigotes) y las «arrastren»."""
    mask, _ = sh.region(list(seeds))
    rr, cc = np.nonzero(mask)
    x, y = (cc / sh.R - sh.OX) / sh.S, (rr / sh.R - sh.OY) / sh.S
    k = keep(x, y)
    m2 = mask.copy()
    m2[rr[~k], cc[~k]] = False
    sh._regions[(tuple(seeds), 3)] = (m2, np.argwhere(m2)[::2])


def aplanar(obj, sh, seeds_for, oscuras=False):
    """Tras lv.paint: si el triángulo UV de una cara atraviesa OTRA zona de color (p. ej. el ala
    dibujada encima del cuerpo), la cara entera toma el color de una de sus esquinas.
    Así no aparecen grietas de otro color ni de línea negra al deformarse el cuerpo.
    oscuras=True: también si cruza una línea negra (cuerpos sin dibujos interiores)."""
    me = obj.data
    uvl = me.uv_layers.active.data
    vseeds = [tuple(seeds_for(i) if callable(seeds_for) else seeds_for) for i in range(len(me.vertices))]
    L, R, n = sh.light, sh.R, 0
    bary = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1 / 3, 1 / 3, 1 / 3)]
    for poly in me.polygons:
        vs = [vseeds[v] for v in poly.vertices]
        mask = sh.region(list(max(set(vs), key=vs.count)))[0]
        uvs = [uvl[li].uv.copy() for li in poly.loop_indices]
        tri = uvs[:3]
        bad = False
        for a, b, c in bary:
            u = a * tri[0][0] + b * tri[1][0] + c * tri[2][0]
            v = a * tri[0][1] + b * tri[1][1] + c * tri[2][1]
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


def eye_oval(sh, coll, name, x, y, rx, ry, d, side=-1):
    """Ojo ovalado (como los del gato): globo oscuro alargado + reflejo."""
    o = lv.solid(sh, coll, name, 'ellipsoid', 'Ojo', x=x, y=y, rx=rx, ry=ry, rd=min(rx, ry) * 0.6, d=d, seg=20)
    s = lv.solid(sh, coll, name + '.brillo', 'ellipsoid', 'Brillo', x=x + rx * 0.35, y=y - ry * 0.35, rx=rx * 0.36, ry=rx * 0.36,
                 rd=rx * 0.2, d=d + side * rx * 0.55, seg=12)
    return [o, s]


def torus(sh, coll, name, center, axis_to, major, minor, mat=lv.COLORABLE):
    """Anillo (collar) centrado en center=(x, y, d) con su eje apuntando hacia axis_to."""
    a, b = sh.W(*center), sh.W(*axis_to)
    bpy.ops.mesh.primitive_torus_add(major_radius=sh.px(major), minor_radius=sh.px(minor), major_segments=32, minor_segments=10, location=a)
    o = bpy.context.active_object
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (b - a).normalized().to_track_quat('Z', 'Y')
    o.name = name
    lv.move_to(o, coll)
    lv.only(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[mat])
    return o


# =============================================================================
#  PERRO (mira a la izquierda; la cabeza mira al alumno)
# =============================================================================
def perro(sh):
    c = lv.collection('Perro')
    HD = -40                                                    # la cabeza sale un poco hacia el alumno
    HX, HY, HR, HRD = 235, 720, 100, 86
    LEGS = [(325, -42), (415, 42), (495, -42), (565, 42)]       # delanteras cerca/lejos, traseras cerca/lejos
    LEG_SEEDS = [(325, 1010), (415, 1010), (495, 1010), (565, 1010)]
    parts = [
        ellipsoid(sh, 'torso', 445, 885, 150, 84, 76),
        ellipsoid(sh, 'torso', 335, 880, 78, 86, 72),
        ellipsoid(sh, 'torso', 555, 872, 72, 84, 74),
        limb(sh, 'cuello', (330, 860, -10), (250, 800, -38), 56, 50),
        ellipsoid(sh, 'cabeza', HX, HY, HR, HR - 4, HRD, HD),
        ellipsoid(sh, 'cabeza', HX, HY - 30, 84, 70, 74, HD + 6),          # cráneo
        ellipsoid(sh, 'hocico', 225, 782, 56, 40, 46, -112),
    ]
    for i, (x, d) in enumerate(LEGS):
        parts += [limb(sh, f'pata{i}', (x, 920, d), (x, 992, d), 26, 21),
                  limb(sh, f'pata{i}', (x, 992, d), (x, 1030, d), 20, 18)]
    body = lv.organic('Perro.cuerpo', parts, c, tris=8000)

    bones = [('cuerpo', (585, 880, 0), (320, 875, 0), None),
             ('cuello', (330, 862, -10), (255, 805, -38), 'cuerpo'),
             ('cabeza', (255, 805, -38), (225, 760, -110), 'cuello'),
             ('boca', (230, 808, -140), (230, 808, -160), 'cabeza'),
             ('cola1', (590, 862, 0), (640, 822, 0), 'cuerpo'),
             ('cola2', (640, 822, 0), (652, 750, 0), 'cola1')]
    for i, (x, d) in enumerate(LEGS):
        bones += [(f'pata{i}.sup', (x, 920, d), (x, 992, d), 'cuerpo'),
                  (f'pata{i}.inf', (x, 992, d), (x, 1032, d), f'pata{i}.sup')]
    eyes = []
    for i, x in enumerate((200, 268)):
        dz = surface_d(HX, HY, HR, HR - 4, HRD, HD, x, 690)
        bones.append((f'ojo{i}', (x, 690, dz), (x, 690, dz - 20), 'cabeza'))
        eyes.append((x, dz))
    bones += [('oreja0', (160, 672, HD + 6), (118, 800, HD + 6), 'cabeza'),
              ('oreja1', (310, 672, HD + 6), (352, 800, HD + 6), 'cabeza')]
    arm = lv.armature(sh, c, 'Perro', bones)

    rules = {'torso': lambda *a: {'cuerpo': 1},
             'cuello': lambda x, y, d: {'cuello': smoothstep(320, 285, x), 'cuerpo': 1 - smoothstep(320, 285, x)},
             'cabeza': lambda *a: {'cabeza': 1}, 'hocico': lambda *a: {'cabeza': 1}}
    for i in range(4):
        rules[f'pata{i}'] = lv.leg_rule(950, 992, 'cuerpo', f'pata{i}.sup', f'pata{i}.inf')
    lv.skin(body, arm, lv.tag_weights(sh, body, rules))
    torso = [(440, 920), (500, 850)]                            # cuerpo + su mancha
    table = {'torso': torso, 'cuello': torso, 'cabeza': [(235, 640)], 'hocico': [(250, 775)]}
    table.update({f'pata{i}': [s] for i, s in enumerate(LEG_SEEDS)})
    lv.paint(body, sh, lv.seeds_by_tag(body, table))
    aplanar(body, sh, lv.seeds_by_tag(body, table))

    # Piezas rígidas
    for i, (x, d) in enumerate(LEGS):                           # almohadillas: del color de su pata
        p = lv.solid(sh, c, f'Perro.pie{i}', 'ellipsoid', x=x - 6, y=1030, rx=25, ry=13, rd=22, d=d, seg=16)
        lv.paint(p, sh, [LEG_SEEDS[i]])
        lv.attach(p, arm, f'pata{i}.inf')
    for i, (x, dz) in enumerate(eyes):
        for o in lv.eye(sh, c, f'Perro.ojo{i}', x, 690, 14, dz):
            lv.attach(o, arm, f'ojo{i}')
    nose = lv.solid(sh, c, 'Perro.nariz', 'ellipsoid', 'Nariz', x=203, y=764, rx=21, ry=15, rd=14, d=surface_d(225, 782, 56, 40, 46, -112, 203, 764) + 4)
    lv.attach(nose, arm, 'cabeza')
    mouth = lv.solid(sh, c, 'Perro.boca', 'ellipsoid', 'Boca', x=230, y=808, rx=22, ry=4, rd=10, d=-142)
    lv.attach(mouth, arm, 'boca')
    for i, (x, rot) in enumerate(((140, 18), (330, -18))):
        e = lv.solid(sh, c, f'Perro.oreja{i}', 'ellipsoid', x=x, y=742, rx=38, ry=80, rd=13, d=HD + 6, rot=rot)
        lv.paint(e, sh, [(120, 790)] if i == 0 else [(350, 790)])
        lv.attach(e, arm, f'oreja{i}')
    collar = torus(sh, c, 'Perro.collar', (268, 828, -30), (230, 790, -60), 50, 11)
    lv.paint(collar, sh, [(205, 852)])
    lv.attach(collar, arm, 'cuello')
    tag = lv.solid(sh, c, 'Perro.chapa', 'ellipsoid', x=240, y=876, rx=15, ry=15, rd=5, d=-80)
    lv.paint(tag, sh, [(240, 878)])
    lv.attach(tag, arm, 'cuello')
    tail = lv.solid(sh, c, 'Perro.cola', 'tube', pts=[(x, y, 0) for x, y in lv.qbez((585, 862), (665, 830), (650, 748))], r=9)
    lv.paint(tail, sh, torso)
    lv.skin(tail, arm, lambda i: lv.split(sh.svg(tail.data.vertices[i].co)[1], 830, 805, 'cola1', 'cola2'), 2)

    # ---------------- animaciones ----------------
    gait = {0: 0.0, 3: 0.0, 1: 0.5, 2: 0.5}                     # trote: diagonales a la vez
    blinks = lambda t: blink(t, 0.3, 0.04) * blink(t, 0.78, 0.04)
    idle = lv.Clip(arm, 'Idle', 96)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 1.5, 3)))
    idle.scale('cuerpo', lambda t: (1, 1 + 0.02 * math.sin(6 * math.pi * t), 1 + 0.015 * math.sin(6 * math.pi * t)))
    look = lambda t: 24 * lift(t, 0.15, 0.22, 0.38, 0.45) - 20 * lift(t, 0.55, 0.62, 0.75, 0.82)
    idle.rotate('cuello', lambda t: [('Z', look(t) * 0.4)])
    idle.rotate('cabeza', lambda t: [('Z', look(t) * 0.6), ('X', 12 * lift(t, 0.86, 0.9, 0.96, 1.0) + wave(t, 2, 2))])
    idle.rotate('oreja0', lambda t: [('Y', 14 * lift(t, 0.4, 0.44, 0.48, 0.54))])
    idle.rotate('oreja1', lambda t: [('Y', -14 * lift(t, 0.62, 0.66, 0.7, 0.76))])
    idle.rotate('cola1', lambda t: [('X', wave(t, 22, 6)), ('Y', -10)])
    idle.rotate('cola2', lambda t: [('X', wave(t, 16, 6, 0.1))])
    idle.scale('boca', lambda t: (1, 1, 1 + 1.6 * lift(t, 0.05, 0.08, 0.12, 0.15)))     # jadea un poco
    idle.scale('ojo0', lambda t: (1, 1, blinks(t))).scale('ojo1', lambda t: (1, 1, blinks(t)))
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 18)
    for i in range(4):
        ph = gait[i]
        walk.rotate(f'pata{i}.sup', lambda t, ph=ph: [('Y', wave(t, 24, 1, ph))])
        walk.rotate(f'pata{i}.inf', lambda t, ph=ph: [('Y', -44 * max(0.0, math.cos(2 * math.pi * (t + ph))))])
    walk.move('cuerpo', lambda t: (0, 0, 3 * math.cos(4 * math.pi * t)))
    walk.rotate('cuerpo', lambda t: [('X', wave(t, 2.5, 1))])
    walk.rotate('cuello', lambda t: [('Z', -14), ('Y', wave(t, 3, 2, 0.1))])           # mira hacia donde va
    walk.rotate('cabeza', lambda t: [('Z', -24)])
    walk.rotate('cola1', lambda t: [('X', wave(t, 26, 2)), ('Y', -14)])
    walk.rotate('cola2', lambda t: [('X', wave(t, 18, 2, 0.1))])
    walk.rotate('oreja0', lambda t: [('Y', wave(t, 10, 2))]).rotate('oreja1', lambda t: [('Y', wave(t, -10, 2))])
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 66)                            # «¡Guau, guau!»: ladra dos veces y da un salto
    bark = lambda t: lift(t, 0.08, 0.13, 0.18, 0.24) + lift(t, 0.3, 0.35, 0.4, 0.46)
    crouch = lambda t: lift(t, 0.5, 0.58, 0.6, 0.66)
    air = lambda t: lift(t, 0.62, 0.72, 0.8, 0.9)
    act.rotate('cuello', lambda t: [('Y', 12 * bark(t))])
    act.rotate('cabeza', lambda t: [('Y', 14 * bark(t) + 8 * air(t))])
    act.scale('boca', lambda t: (1, 1, 1 + 5 * bark(t)))
    act.rotate('oreja0', lambda t: [('Y', 25 * bark(t) + 45 * air(t))])               # las orejas vuelan al saltar
    act.rotate('oreja1', lambda t: [('Y', -25 * bark(t) - 45 * air(t))])
    act.move('cuerpo', lambda t: (0, 0, -14 * crouch(t) + 70 * air(t)))
    act.rotate('cuerpo', lambda t: [('Y', 8 * air(t) - 5 * crouch(t))])
    for i in range(4):
        front = i < 2
        act.rotate(f'pata{i}.sup', lambda t, f=front: [('Y', (30 if f else -30) * air(t) + (-10 if f else 12) * crouch(t))])
        act.rotate(f'pata{i}.inf', lambda t, f=front: [('Y', (-60 if f else 40) * air(t) + (20 if f else -24) * crouch(t))])
    act.rotate('cola1', lambda t: [('X', wave(t, 34, 9)), ('Y', -22)])
    act.rotate('cola2', lambda t: [('X', wave(t, 22, 9, 0.1))])
    act.bake(sh)
    return c, arm


# =============================================================================
#  GATO (en la lámina está sentado de frente; aquí de pie, cuerpo hacia −X)
# =============================================================================
def gato(sh):
    c = lv.collection('Gato')
    HD = -30
    HX, HY, HR, HRD = 930, 1002, 100, 80
    LEGS = [(870, -34), (900, 34), (990, -34), (1015, 34)]
    PAW_SEEDS = [(880, 1308), (880, 1308), (985, 1308), (985, 1308)]
    BODY = [(930, 1200)]
    parts = [
        ellipsoid(sh, 'torso', 940, 1200, 118, 60, 58),
        ellipsoid(sh, 'torso', 868, 1180, 58, 64, 54),
        ellipsoid(sh, 'torso', 1005, 1195, 58, 64, 56),
        limb(sh, 'cuello', (875, 1165, -10), (905, 1085, -28), 46, 42),
        ellipsoid(sh, 'cabeza', HX, HY, HR, HR - 6, HRD, HD),
        ellipsoid(sh, 'cabeza', HX, HY + 35, 62, 40, 50, HD - 46),           # mofletes
    ]
    for i, (x, d) in enumerate(LEGS):
        parts += [limb(sh, f'pata{i}', (x, 1205, d), (x, 1265, d), 22, 17),
                  limb(sh, f'pata{i}', (x, 1265, d), (x, 1300, d), 16, 15)]
    body = lv.organic('Gato.cuerpo', parts, c, tris=9000)

    bones = [('cuerpo', (1030, 1195, 0), (860, 1185, 0), None),
             ('cuello', (875, 1165, -10), (905, 1088, -28), 'cuerpo'),
             ('cabeza', (905, 1088, -28), (930, 1020, -110), 'cuello'),
             ('boca', (930, 1048, -122), (930, 1048, -140), 'cabeza'),
             ('cola1', (1045, 1215, 10), (1112, 1222, 10), 'cuerpo'),
             ('cola2', (1112, 1222, 10), (1140, 1140, 10), 'cola1'),
             ('cola3', (1140, 1140, 10), (1150, 1045, 10), 'cola2'),
             ('oreja0', (850, 925, HD - 6), (816, 855, HD - 6), 'cabeza'),
             ('oreja1', (1010, 925, HD - 6), (1045, 855, HD - 6), 'cabeza')]
    for i, (x, d) in enumerate(LEGS):
        bones += [(f'pata{i}.sup', (x, 1205, d), (x, 1265, d), 'cuerpo'),
                  (f'pata{i}.inf', (x, 1265, d), (x, 1305, d), f'pata{i}.sup')]
    eyes = []
    for i, x in enumerate((890, 970)):
        dz = surface_d(HX, HY, HR, HR - 6, HRD, HD, x, 985) - 2
        bones.append((f'ojo{i}', (x, 985, dz), (x, 985, dz - 20), 'cabeza'))
        eyes.append((x, dz))
    arm = lv.armature(sh, c, 'Gato', bones)

    rules = {'torso': lambda *a: {'cuerpo': 1},
             'cuello': lambda x, y, d: {'cuello': smoothstep(1150, 1105, y), 'cuerpo': 1 - smoothstep(1150, 1105, y)},
             'cabeza': lambda *a: {'cabeza': 1}}
    for i in range(4):
        rules[f'pata{i}'] = lv.leg_rule(1232, 1265, 'cuerpo', f'pata{i}.sup', f'pata{i}.inf')
    lv.skin(body, arm, lv.tag_weights(sh, body, rules))
    recortar(sh, [(930, 940)], lambda x, y: ~((y > 1020) & ((x < 874) | (x > 986))))      # sin bigotes
    table = {'torso': BODY, 'cuello': BODY, 'cabeza': [(930, 940)], **{f'pata{i}': BODY for i in range(4)}}
    lv.paint(body, sh, lv.seeds_by_tag(body, table))
    aplanar(body, sh, lv.seeds_by_tag(body, table), oscuras=True)

    for i, (x, d) in enumerate(LEGS):                           # patitas blancas del dibujo
        p = lv.solid(sh, c, f'Gato.pie{i}', 'ellipsoid', x=x - 8, y=1302, rx=27, ry=12, rd=20, d=d, seg=16)
        lv.paint(p, sh, [PAW_SEEDS[i]])
        lv.attach(p, arm, f'pata{i}.inf')
    for i, (x, dz) in enumerate(eyes):
        for o in eye_oval(sh, c, f'Gato.ojo{i}', x, 985, 14, 21, dz):
            lv.attach(o, arm, f'ojo{i}')
    dn = surface_d(HX, HY + 35, 62, 40, 50, HD - 46, 930, 1026)
    nose = lv.solid(sh, c, 'Gato.nariz', 'ellipsoid', 'Nariz', x=930, y=1026, rx=14, ry=9, rd=8, d=dn)
    mouth = lv.solid(sh, c, 'Gato.boca', 'ellipsoid', 'Boca', x=930, y=1048, rx=12, ry=3, rd=8, d=dn + 8)
    lv.attach(nose, arm, 'cabeza')
    lv.attach(mouth, arm, 'boca')
    for i, (a, b) in enumerate((((875, 1030), (790, 1026)), ((875, 1043), (795, 1062)), ((985, 1030), (1070, 1026)), ((985, 1043), (1065, 1062)))):
        w = lv.solid(sh, c, f'Gato.bigote{i}', 'cylinder', 'Bigote', a=(*a, dn + 22), b=(*b, dn + 30), r=2.2, seg=6)
        lv.attach(w, arm, 'cabeza')
    for i, (base, tip, seed) in enumerate((((852, 928), (820, 862), (844, 897)), ((1008, 928), (1040, 862), (1017, 897)))):
        e = lv.solid(sh, c, f'Gato.oreja{i}', 'cone', a=(*base, HD - 2), b=(*tip, HD - 2), r=28, r2=4, flat=0.35)
        lv.paint(e, sh, [seed])
        lv.attach(e, arm, f'oreja{i}')
    tail = lv.solid(sh, c, 'Gato.cola', 'tube', pts=[(x, y, 10) for x, y in lv.qbez((1035, 1212), (1135, 1230), (1140, 1140), 8) + lv.qbez((1140, 1140), (1145, 1080), (1150, 1045), 6)[1:]], r=13)
    lv.paint(tail, sh, [(1148, 1100)])

    def tail_w(i):
        x, y, _ = sh.svg(tail.data.vertices[i].co)
        a, b = smoothstep(1095, 1125, x) * (1 - smoothstep(1190, 1160, y)), smoothstep(1160, 1120, y)
        return {'cola1': 1 - a, 'cola2': a * (1 - b), 'cola3': a * b}
    lv.skin(tail, arm, tail_w, 3)

    # ---------------- animaciones ----------------
    gait = {0: 0.0, 3: 0.25, 1: 0.5, 2: 0.75}                   # paso lateral del gato: una pata cada vez
    blinks = lambda t: blink(t, 0.55, 0.07)                     # parpadeo lento de gato
    idle = lv.Clip(arm, 'Idle', 96)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 1.2, 3)))
    idle.scale('cuerpo', lambda t: (1, 1 + 0.025 * math.sin(6 * math.pi * t), 1 + 0.015 * math.sin(6 * math.pi * t)))
    tilt = lambda t: 14 * lift(t, 0.1, 0.18, 0.32, 0.4) - 10 * lift(t, 0.62, 0.7, 0.82, 0.9)
    idle.rotate('cabeza', lambda t: [('Y', tilt(t)), ('Z', 18 * lift(t, 0.42, 0.48, 0.56, 0.62))])
    idle.rotate('oreja0', lambda t: [('Y', -16 * lift(t, 0.25, 0.28, 0.31, 0.35))])
    idle.rotate('oreja1', lambda t: [('Y', 16 * lift(t, 0.75, 0.78, 0.81, 0.85))])
    idle.rotate('cola1', lambda t: [('X', wave(t, 10, 1))])
    idle.rotate('cola2', lambda t: [('X', wave(t, 16, 1, -0.12)), ('Y', wave(t, 8, 2))])
    idle.rotate('cola3', lambda t: [('X', wave(t, 22, 1, -0.24)), ('Y', wave(t, 12, 2, -0.1))])
    idle.scale('ojo0', lambda t: (1, 1, blinks(t))).scale('ojo1', lambda t: (1, 1, blinks(t)))
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 24)
    for i in range(4):
        ph = gait[i]
        walk.rotate(f'pata{i}.sup', lambda t, ph=ph: [('Y', wave(t, 22, 1, ph))])
        walk.rotate(f'pata{i}.inf', lambda t, ph=ph: [('Y', -40 * max(0.0, math.cos(2 * math.pi * (t + ph))))])
    walk.move('cuerpo', lambda t: (0, 0, 2 * math.cos(4 * math.pi * t)))
    walk.rotate('cuerpo', lambda t: [('X', wave(t, 2, 1))])
    walk.rotate('cuello', lambda t: [('Z', -15)])
    walk.rotate('cabeza', lambda t: [('Z', -30), ('Y', wave(t, 2, 2))])             # mira hacia donde camina
    walk.rotate('cola1', lambda t: [('Y', 6)])
    walk.rotate('cola2', lambda t: [('X', wave(t, 8, 1))])
    walk.rotate('cola3', lambda t: [('X', wave(t, 14, 1, -0.15)), ('Y', 12)])
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 78)                            # se estira bostezando y se lame la patita
    st = lambda t: lift(t, 0.04, 0.2, 0.36, 0.48)
    lk = lambda t: lift(t, 0.54, 0.62, 0.88, 0.96)
    act.rotate('cuerpo', lambda t: [('Y', -14 * st(t))])
    act.move('cuerpo', lambda t: (0, 0, -4 * st(t)))
    for i in range(4):
        if i < 2:
            act.rotate(f'pata{i}.sup', lambda t, i=i: [('Y', 64 * st(t) + (72 * lk(t) if i == 0 else 0))])
            act.rotate(f'pata{i}.inf', lambda t, i=i: [('Y', -8 * st(t) + (70 * lk(t) if i == 0 else 0))])
        else:
            act.rotate(f'pata{i}.sup', lambda t: [('Y', 14 * st(t))])
    act.rotate('cuello', lambda t: [('Y', 10 * st(t) - 10 * lk(t))])
    act.rotate('cabeza', lambda t: [('Y', 14 * st(t) - 14 * lk(t)), ('Z', -22 * lk(t)), ('X', wave(t, 6, 8) * lk(t))])
    act.scale('boca', lambda t: (1, 1, 1 + 6 * lift(t, 0.12, 0.22, 0.32, 0.42) + 2.5 * lk(t) * max(0.0, math.sin(16 * math.pi * t))))
    act.scale('ojo0', lambda t: (1, 1, 1 - 0.8 * lift(t, 0.12, 0.2, 0.34, 0.42) - 0.5 * lk(t)))
    act.scale('ojo1', lambda t: (1, 1, 1 - 0.8 * lift(t, 0.12, 0.2, 0.34, 0.42) - 0.5 * lk(t)))
    act.rotate('oreja0', lambda t: [('Y', 20 * st(t))]).rotate('oreja1', lambda t: [('Y', -20 * st(t))])
    act.rotate('cola1', lambda t: [('Y', 25 * st(t))])
    act.rotate('cola2', lambda t: [('X', wave(t, 14, 2))])
    act.rotate('cola3', lambda t: [('X', wave(t, 22, 2, -0.15)), ('Y', 20 * st(t))])
    act.bake(sh)
    return c, arm


# =============================================================================
#  PÁJARO (mira a la derecha, +X; vuela)
# =============================================================================
def pajaro(sh):
    c = lv.collection('Pajaro')
    HX, HY, HR = 985, 395, 56
    parts = [
        ellipsoid(sh, 'cuerpo', 898, 474, 100, 72, 66, rot=-8),
        ellipsoid(sh, 'cuerpo', 935, 455, 62, 58, 58),
        limb(sh, 'cuello', (945, 445, 0), (975, 412, 0), 44, 40),
        ellipsoid(sh, 'cabeza', HX, HY, HR, HR, 52),
    ]
    body = lv.organic('Pajaro.cuerpo', parts, c, voxel=0.0024, tris=7000)
    bones = [('cuerpo', (895, 472, 0), (955, 452, 0), None),
             ('cuello', (945, 448, 0), (972, 418, 0), 'cuerpo'),
             ('cabeza', (972, 418, 0), (1035, 398, 0), 'cuello'),
             ('pico', (1036, 410, 0), (1084, 406, 0), 'cabeza'),
             ('cola', (805, 480, 0), (690, 503, 0), 'cuerpo'),
             ('ala0', (900, 436, -58), (960, 470, -64), 'cuerpo'),
             ('ala1', (900, 436, 58), (960, 470, 64), 'cuerpo')]
    for i, (x, d) in enumerate(((882, -16), (918, 16))):
        bones.append((f'pata{i}', (x, 530, d), (x, 556, d), 'cuerpo'))
    for i, s in enumerate((-1, 1)):
        dz = surface_d(HX, HY, HR, HR, 52, 0, 998, 385, s)
        bones.append((f'ojo{i}', (998, 385, dz), (998, 385, dz + s * 15), 'cabeza'))
    arm = lv.armature(sh, c, 'Pajaro', bones)

    def neck_w(x, y, d):
        k, h = smoothstep(440, 425, y), smoothstep(425, 412, y)
        return {'cuerpo': 1 - k, 'cuello': k * (1 - h), 'cabeza': k * h}
    lv.skin(body, arm, lv.tag_weights(sh, body, {'cuerpo': lambda *a: {'cuerpo': 1}, 'cuello': neck_w, 'cabeza': lambda *a: {'cabeza': 1}}))
    table = {'cuerpo': [(900, 520)], 'cuello': [(965, 410)], 'cabeza': [(965, 410)]}
    lv.paint(body, sh, lv.seeds_by_tag(body, table))
    aplanar(body, sh, lv.seeds_by_tag(body, table), oscuras=True)

    BEAK = [(1052, 404)]
    for i, s in enumerate((-1, 1)):
        w = lv.solid(sh, c, f'Pajaro.ala{i}', 'ellipsoid', x=908, y=462, rx=56, ry=30, rd=8, d=s * 64, rot=6)
        lv.paint(w, sh, [(910, 460)])
        lv.attach(w, arm, f'ala{i}')
        for o in lv.eye(sh, c, f'Pajaro.ojo{i}', 998, 385, 11, surface_d(HX, HY, HR, HR, 52, 0, 998, 385, s), side=s):
            lv.attach(o, arm, f'ojo{i}')
    tail = lv.solid(sh, c, 'Pajaro.cola', 'ellipsoid', x=738, y=492, rx=60, ry=12, rd=28, rot=-11)
    lv.paint(tail, sh, [(740, 495)])
    lv.attach(tail, arm, 'cola')
    top = lv.solid(sh, c, 'Pajaro.pico', 'cone', a=(1032, 400, 0), b=(1088, 405, 0), r=12, r2=1.5)
    low = lv.solid(sh, c, 'Pajaro.pico.inf', 'cone', a=(1032, 410, 0), b=(1076, 408, 0), r=9, r2=1.5)
    for o, b in ((top, 'cabeza'), (low, 'pico')):
        lv.paint(o, sh, BEAK)
        lv.attach(o, arm, b)
    for i, (a, b) in enumerate((((978, 345), (990, 308)), ((992, 345), (1018, 306)))):           # copete
        f = lv.solid(sh, c, f'Pajaro.copete{i}', 'cone', a=(*a, 0), b=(*b, 0), r=8, r2=2)
        lv.paint(f, sh, [(965, 410)])
        lv.attach(f, arm, 'cabeza')
    for i, (x, d) in enumerate(((882, -16), (918, 16))):
        parts_leg = [lv.solid(sh, c, f'Pajaro.pata{i}', 'cylinder', a=(x, 528, d), b=(x, 556, d), r=4.5, seg=8)]
        for j, (tx, td) in enumerate(((x + 18, d), (x - 12, d), (x + 10, d - 12))):
            parts_leg.append(lv.solid(sh, c, f'Pajaro.dedo{i}{j}', 'cone', a=(x, 555, d), b=(tx, 562, td), r=3.5, r2=1.5, seg=8))
        for o in parts_leg:
            lv.paint(o, sh, BEAK)                               # patas del color del pico
            lv.attach(o, arm, f'pata{i}')

    # ---------------- animaciones (mira a la derecha: signos espejados) ----------------
    # ala0 (cerca del alumno) se abre con giro −X; ala1 con +X
    idle = lv.Clip(arm, 'Idle', 48)                             # flota: aletea suave, mira y mueve la cola
    flap_i = lambda t: 35 + wave(t, 35, 2)
    idle.rotate('ala0', lambda t: [('X', -flap_i(t))]).rotate('ala1', lambda t: [('X', flap_i(t))])
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 4, 2, 0.25)))
    idle.rotate('cuerpo', lambda t: [('Y', wave(t, 3, 1))])
    look = lambda t: 28 * lift(t, 0.15, 0.2, 0.4, 0.45) - 22 * lift(t, 0.6, 0.65, 0.82, 0.87)
    idle.rotate('cabeza', lambda t: [('Z', look(t)), ('X', 10 * lift(t, 0.45, 0.5, 0.56, 0.6))])
    idle.rotate('cola', lambda t: [('Y', wave(t, 8, 2))])
    idle.rotate('pata0', lambda t: [('Y', 30)]).rotate('pata1', lambda t: [('Y', 30)])          # patas recogidas hacia atrás
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.7, 0.06))).scale('ojo1', lambda t: (1, 1, blink(t, 0.7, 0.06)))
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 12)                          # vuelo: aleteo fuerte
    flap_w = lambda t: 45 + wave(t, 55, 1)
    walk.rotate('ala0', lambda t: [('X', -flap_w(t))]).rotate('ala1', lambda t: [('X', flap_w(t))])
    walk.move('cuerpo', lambda t: (0, 0, wave(t, 6, 1, 0.5)))
    walk.rotate('cuerpo', lambda t: [('Y', 8 + wave(t, 2, 1))])                     # se inclina hacia delante
    walk.rotate('cabeza', lambda t: [('Y', -8)])
    walk.rotate('cola', lambda t: [('Y', -6 + wave(t, 6, 1, 0.2))])
    walk.rotate('pata0', lambda t: [('Y', 60)]).rotate('pata1', lambda t: [('Y', 60)])
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 66)                            # canta «¡pío, pío!» y da una voltereta aleteando
    sing = lambda t: sum(lift(t, a, a + 0.03, a + 0.07, a + 0.1) for a in (0.06, 0.18, 0.3))
    head_up = lambda t: lift(t, 0.03, 0.08, 0.4, 0.46)
    roll = lambda t: smoothstep(0.5, 0.9, t)
    flap_a = lambda t: (40 + wave(t, 30, 4)) * (1 - lift(t, 0.45, 0.5, 0.92, 0.97)) + (45 + wave(t, 60, 12)) * lift(t, 0.45, 0.5, 0.92, 0.97)
    act.rotate('ala0', lambda t: [('X', -flap_a(t))]).rotate('ala1', lambda t: [('X', flap_a(t))])
    act.rotate('pico', lambda t: [('Y', 28 * sing(t))])
    act.rotate('cabeza', lambda t: [('Y', -18 * head_up(t)), ('X', wave(t, 8, 3) * head_up(t))])
    act.rotate('cuerpo', lambda t: [('Y', -360 * roll(t))])
    act.move('cuerpo', lambda t: (0, 0, 50 * math.sin(math.pi * roll(t))))
    act.rotate('cola', lambda t: [('Y', wave(t, 14, 3))])
    act.rotate('pata0', lambda t: [('Y', 40)]).rotate('pata1', lambda t: [('Y', 40)])
    act.bake(sh)
    return c, arm


def main():
    lv.reset_scene()
    materials()
    sh = lv.Sheet('pets')
    built = {name: fn(sh) for name, fn in (('dog', perro), ('cat', gato), ('bird', pajaro))}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'pets.blend'))
    for name, (coll, arm) in built.items():
        lv.export(coll, arm, os.path.join(OUT, f'{name}.glb'))


main()
