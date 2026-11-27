"""
=============================================================================
 LÁMINA VIVA · «Animales de la granja»: vaca, gallina y cerdo con esqueleto
-----------------------------------------------------------------------------
 Medidas tomadas de assets/ilustraciones/granja.svg (px del SVG). Cada animal
 tiene cuerpo orgánico de una pieza, huesos (patas con rodilla, cuello, cabeza,
 cola, orejas, ojos) y tres animaciones: Idle, Caminar y Accion.

 Uso:  blender --background --factory-startup --python tools/blender/granja_modelos.py
 Sale: assets/models/granja/{vaca,gallina,cerdo}.glb + granja.blend (editable)
=============================================================================
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
import lv_blender as lv  # noqa: E402
from lv_blender import blink, ellipsoid, lift, limb, smoothstep, surface_d, wave  # noqa: E402

OUT = os.path.join(lv.ROOT, 'assets', 'models', 'granja')


def materials():
    lv.material('Ojo', (0.02, 0.015, 0.015, 1), 0.08)
    lv.material('Brillo', (1, 1, 1, 1), 0.1)
    lv.material('Pezuna', (0.06, 0.05, 0.05, 1), 0.45)
    lv.material('Cuerno', (0.93, 0.88, 0.74, 1), 0.4)
    lv.material('Mechon', (0.12, 0.08, 0.06, 1), 0.9)
    lv.material('Nariz', (0.08, 0.04, 0.05, 1), 0.3)


# =============================================================================
#  VACA
# =============================================================================
def vaca(sh):
    c = lv.collection('Vaca')
    HD = -70
    LEGS = [(300, -52), (385, 52), (535, -52), (615, 52)]      # (x, profundidad): delanteras cerca/lejos, traseras cerca/lejos
    LEG_SEEDS = [(300, 1210), (390, 1210), (530, 1210), (620, 1210)]
    parts = [
        ellipsoid(sh, 'torso', 465, 1012, 225, 112, 98),
        ellipsoid(sh, 'torso', 330, 1002, 92, 108, 94),
        ellipsoid(sh, 'torso', 600, 995, 92, 112, 96),
        ellipsoid(sh, 'torso', 470, 1075, 170, 70, 88),
        ellipsoid(sh, 'ubre', 560, 1165, 34, 24, 30),
        limb(sh, 'cuello', (345, 985, -15), (270, 955, -50), 72, 62),
        ellipsoid(sh, 'cabeza', 230, 930, 100, 94, 78, HD),
        ellipsoid(sh, 'hocico', 230, 998, 80, 50, 50, -112),
    ]
    for i, (x, d) in enumerate(LEGS):
        parts += [limb(sh, f'pata{i}', (x, 1110, d), (x, 1200, d), 34, 26),
                  limb(sh, f'pata{i}', (x, 1200, d), (x, 1262, d), 24, 21)]
    body = lv.organic('Vaca.cuerpo', parts, c, tris=10000)

    bones = [('cuerpo', (610, 1010, 0), (330, 1000, 0), None),
             ('cuello', (340, 988, -15), (275, 955, -50), 'cuerpo'),
             ('cabeza', (275, 955, -50), (215, 975, -100), 'cuello'),
             ('cola1', (672, 965, 30), (708, 1025, 30), 'cuerpo'),
             ('cola2', (708, 1025, 30), (706, 1100, 30), 'cola1')]
    for i, (x, d) in enumerate(LEGS):
        bones += [(f'pata{i}.sup', (x, 1110, d), (x, 1200, d), 'cuerpo'),
                  (f'pata{i}.inf', (x, 1200, d), (x, 1262, d), f'pata{i}.sup')]
    eyes = []
    for i, x in enumerate((192, 268)):
        dz = surface_d(230, 930, 100, 94, 78, HD, x, 905)
        bones.append((f'ojo{i}', (x, 905, dz), (x, 905, dz - 20), 'cabeza'))
        eyes.append((x, dz))
    bones += [('oreja0', (165, 900, -62), (95, 880, -62), 'cabeza'), ('oreja1', (295, 900, -62), (365, 880, -62), 'cabeza')]
    arm = lv.armature(sh, c, 'Vaca', bones)

    rules = {'torso': lambda *a: {'cuerpo': 1}, 'ubre': lambda *a: {'cuerpo': 1},
             'cuello': lambda x, y, d: {'cuello': smoothstep(330, 290, x), 'cuerpo': 1 - smoothstep(330, 290, x)},
             'cabeza': lambda *a: {'cabeza': 1}, 'hocico': lambda *a: {'cabeza': 1}}
    for i in range(4):
        rules[f'pata{i}'] = lv.leg_rule(1140, 1200, 'cuerpo', f'pata{i}.sup', f'pata{i}.inf')
    lv.skin(body, arm, lv.tag_weights(sh, body, rules))
    torso = [(335, 1062), (470, 965), (600, 1075)]
    table = {'torso': torso, 'cuello': torso, 'ubre': [(560, 1176)], 'cabeza': [(230, 868)], 'hocico': [(230, 1025)]}
    table.update({f'pata{i}': [s] for i, s in enumerate(LEG_SEEDS)})
    lv.paint(body, sh, lv.seeds_by_tag(body, table))

    # Piezas rígidas
    for i, (x, d) in enumerate(LEGS):
        h = lv.solid(sh, c, f'Vaca.pezuna{i}', 'cylinder', 'Pezuna', a=(x, 1258, d), b=(x, 1292, d), r=23)
        lv.attach(h, arm, f'pata{i}.inf')
    for i, (x, dz) in enumerate(eyes):
        for o in lv.eye(sh, c, f'Vaca.ojo{i}', x, 905, 15, dz):
            lv.attach(o, arm, f'ojo{i}')
    for i, x in enumerate((200, 260)):
        n = lv.solid(sh, c, f'Vaca.nariz{i}', 'ellipsoid', 'Nariz', x=x, y=995, rx=10, ry=14, rd=6, d=surface_d(230, 998, 80, 50, 50, -112, x, 995))
        lv.attach(n, arm, 'cabeza')
    for i, (x, rot) in enumerate(((120, -20), (340, 20))):
        e = lv.solid(sh, c, f'Vaca.oreja{i}', 'ellipsoid', x=x, y=890, rx=46, ry=20, rd=10, d=HD + 8, rot=rot)
        lv.paint(e, sh, [(x, 890)])
        lv.attach(e, arm, f'oreja{i}')
    for i, (base, tip) in enumerate((((185, 852), (170, 782)), ((275, 852), (290, 782)))):
        h = lv.solid(sh, c, f'Vaca.cuerno{i}', 'cone', 'Cuerno', a=(*base, HD + 5), b=(*tip, HD + 5), r=15)
        lv.attach(h, arm, 'cabeza')
    tail = lv.solid(sh, c, 'Vaca.cola', 'tube', pts=[(x, y, 30) for x, y in lv.qbez((672, 962), (742, 1000), (706, 1100))], r=7)
    lv.paint(tail, sh, torso)
    lv.skin(tail, arm, lambda i: lv.split(sh.svg(tail.data.vertices[i].co)[1], 1010, 1040, 'cola1', 'cola2'), 2)
    tuft = lv.solid(sh, c, 'Vaca.mechon', 'ellipsoid', 'Mechon', x=706, y=1112, rx=15, ry=24, rd=15, d=30)
    lv.attach(tuft, arm, 'cola2')

    # ---------------- animaciones ----------------
    gait = {0: 0.0, 3: 0.0, 1: 0.5, 2: 0.5}                     # trote: diagonales a la vez
    idle = lv.Clip(arm, 'Idle', 96)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 1.6, 2)))
    idle.rotate('cuello', lambda t: [('Z', wave(t, 7, 1)), ('Y', wave(t, 3, 1, 0.25))])
    idle.rotate('cabeza', lambda t: [('Z', wave(t, 6, 1, 0.1)), ('X', wave(t, 3, 2))])
    idle.rotate('oreja0', lambda t: [('Y', -18 * lift(t, 0.3, 0.34, 0.38, 0.45))])
    idle.rotate('oreja1', lambda t: [('Y', 18 * lift(t, 0.62, 0.66, 0.7, 0.77))])
    idle.rotate('cola1', lambda t: [('X', wave(t, 22, 2)), ('Z', wave(t, 8, 1))])
    idle.rotate('cola2', lambda t: [('X', wave(t, 18, 2, 0.12))])
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.72))).scale('ojo1', lambda t: (1, 1, blink(t, 0.72)))
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 24)
    for i in range(4):
        ph = gait[i]
        walk.rotate(f'pata{i}.sup', lambda t, ph=ph: [('Y', wave(t, 22, 1, ph))])
        walk.rotate(f'pata{i}.inf', lambda t, ph=ph: [('Y', -42 * max(0.0, math.cos(2 * math.pi * (t + ph))))])
    walk.move('cuerpo', lambda t: (0, 0, 3 * math.cos(4 * math.pi * t)))
    walk.rotate('cuerpo', lambda t: [('X', wave(t, 2, 1))])
    walk.rotate('cuello', lambda t: [('Y', wave(t, 4, 2, 0.1))])
    walk.rotate('cola1', lambda t: [('X', wave(t, 14, 1)), ('Y', -10)])
    walk.rotate('oreja0', lambda t: [('Y', wave(t, 5, 2))]).rotate('oreja1', lambda t: [('Y', wave(t, -5, 2))])
    walk.bake(sh)

    moo = lv.Clip(arm, 'Accion', 84)                            # «¡Muuu!»: levanta la cabeza y muge
    up = lambda t: lift(t, 0.08, 0.28, 0.72, 0.92)
    moo.rotate('cuello', lambda t: [('Y', 16 * up(t))])
    moo.rotate('cabeza', lambda t: [('Y', 22 * up(t)), ('Z', wave(t, 4, 5) * up(t))])
    moo.move('cuerpo', lambda t: (0, 0, 2 * up(t)))
    moo.rotate('oreja0', lambda t: [('Y', -22 * up(t))]).rotate('oreja1', lambda t: [('Y', 22 * up(t))])
    moo.rotate('cola1', lambda t: [('X', wave(t, 30, 3))])
    moo.scale('ojo0', lambda t: (1, 1, 1 - 0.55 * up(t))).scale('ojo1', lambda t: (1, 1, 1 - 0.55 * up(t)))
    moo.bake(sh)
    return c, arm


# =============================================================================
#  GALLINA
# =============================================================================
def gallina(sh):
    c = lv.collection('Gallina')
    LEGS = [(905, -22), (962, 22)]
    parts = [
        ellipsoid(sh, 'cuerpo', 940, 880, 126, 96, 76),
        ellipsoid(sh, 'cuerpo', 872, 892, 78, 82, 72),
        ellipsoid(sh, 'cuerpo', 1040, 852, 48, 44, 44, rot=-30),
        limb(sh, 'cuello', (878, 832, 0), (848, 782, 0), 44, 36),
        ellipsoid(sh, 'cabeza', 840, 760, 58, 58, 50),
    ]
    body = lv.organic('Gallina.cuerpo', parts, c, tris=8000)
    bones = [('cuerpo', (1010, 885, 0), (880, 880, 0), None),
             ('cuello', (880, 835, 0), (850, 790, 0), 'cuerpo'),
             ('cabeza', (850, 790, 0), (790, 765, 0), 'cuello'),
             ('cola', (1030, 855, 0), (1110, 815, 0), 'cuerpo'),
             ('ala0', (900, 865, -70), (985, 890, -70), 'cuerpo'),
             ('ala1', (900, 865, 70), (985, 890, 70), 'cuerpo')]
    for i, (x, d) in enumerate(LEGS):
        bones += [(f'pierna{i}', (x, 930, d), (x, 1000, d), 'cuerpo'), (f'tarso{i}', (x, 1000, d), (x, 1042, d), f'pierna{i}')]
    for i, s in enumerate((-1, 1)):
        dz = surface_d(840, 760, 58, 58, 50, 0, 828, 748, s)
        bones.append((f'ojo{i}', (828, 748, dz), (828, 748, dz + s * 15), 'cabeza'))
    arm = lv.armature(sh, c, 'Gallina', bones)

    def neck_w(x, y, d):
        k, h = smoothstep(880, 860, x), smoothstep(800, 785, y)
        return {'cuerpo': 1 - k, 'cuello': k * (1 - h), 'cabeza': k * h}
    lv.skin(body, arm, lv.tag_weights(sh, body, {'cuerpo': lambda *a: {'cuerpo': 1}, 'cuello': neck_w, 'cabeza': lambda *a: {'cabeza': 1}}))
    lv.paint(body, sh, lv.seeds_by_tag(body, {'cuerpo': [(1012, 932)], 'cuello': [(1012, 932)], 'cabeza': [(862, 778)]}))

    for i, s in enumerate((-1, 1)):
        w = lv.solid(sh, c, f'Gallina.ala{i}', 'ellipsoid', x=934, y=882, rx=62, ry=36, rd=13, d=s * 66, rot=-10)
        lv.paint(w, sh, [(930, 885)])
        lv.attach(w, arm, f'ala{i}')
        for o in lv.eye(sh, c, f'Gallina.ojo{i}', 828, 748, 11, surface_d(840, 760, 58, 58, 50, 0, 828, 748, s), side=s):
            lv.attach(o, arm, f'ojo{i}')
    for i, (x, y, rot, rx) in enumerate(((1088, 800, -55, 58), (1108, 832, -28, 60), (1110, 866, -2, 56), (1090, 885, 18, 46))):
        f = lv.solid(sh, c, f'Gallina.pluma{i}', 'ellipsoid', x=x, y=y, rx=rx, ry=17, rd=9, d=(i - 1.5) * 9, rot=rot)
        lv.paint(f, sh, [(1075, 845)])
        lv.attach(f, arm, 'cola')
    for i, (x, y, r) in enumerate(((818, 704, 17), (856, 692, 21), (893, 704, 17))):
        k = lv.solid(sh, c, f'Gallina.cresta{i}', 'ellipsoid', x=x, y=y, rx=r, ry=r, rd=11)
        lv.paint(k, sh, [(857, 688)])
        lv.attach(k, arm, 'cabeza')
    wat = lv.solid(sh, c, 'Gallina.barbilla', 'ellipsoid', x=807, y=822, rx=11, ry=20, rd=8)
    lv.paint(wat, sh, [(808, 824)])
    beak = lv.solid(sh, c, 'Gallina.pico', 'cone', a=(790, 784, 0), b=(733, 786, 0), r=18, flat=0.75)
    lv.paint(beak, sh, [(766, 784)])
    for o in (wat, beak):
        lv.attach(o, arm, 'cabeza')
    for i, (x, d) in enumerate(LEGS):
        up = lv.solid(sh, c, f'Gallina.pierna{i}', 'cylinder', a=(x, 950, d), b=(x, 1002, d), r=8)
        low = [lv.solid(sh, c, f'Gallina.tarso{i}', 'cylinder', a=(x, 1000, d), b=(x, 1042, d), r=6)]
        for j, (tx, td) in enumerate(((x - 30, d), (x + 22, d), (x - 8, d - 28))):
            low.append(lv.solid(sh, c, f'Gallina.dedo{i}{j}', 'cone', a=(x, 1040, d), b=(tx, 1062, td), r=5, r2=2))
        for o in [up, *low]:
            lv.paint(o, sh, [(766, 784)])                       # patas del color del pico
        lv.attach(up, arm, f'pierna{i}')
        for o in low:
            lv.attach(o, arm, f'tarso{i}')

    look = lambda t: 26 * lift(t, 0.2, 0.24, 0.45, 0.49) - 18 * lift(t, 0.55, 0.59, 0.8, 0.84)
    idle = lv.Clip(arm, 'Idle', 72)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 1.2, 2)))
    idle.rotate('cabeza', lambda t: [('Z', look(t)), ('X', 6 * lift(t, 0.62, 0.66, 0.78, 0.82))])
    idle.rotate('cuello', lambda t: [('Y', wave(t, 3, 2))])
    idle.rotate('cola', lambda t: [('X', wave(t, 6, 2)), ('Y', wave(t, 4, 1))])
    idle.rotate('ala0', lambda t: [('X', 10 * lift(t, 0.86, 0.9, 0.92, 0.96))]).rotate('ala1', lambda t: [('X', -10 * lift(t, 0.86, 0.9, 0.92, 0.96))])
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.5))).scale('ojo1', lambda t: (1, 1, blink(t, 0.5)))
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 18)
    for i in range(2):
        ph = i * 0.5
        walk.rotate(f'pierna{i}', lambda t, ph=ph: [('Y', wave(t, 28, 1, ph))])
        walk.rotate(f'tarso{i}', lambda t, ph=ph: [('Y', -40 * max(0.0, math.cos(2 * math.pi * (t + ph))))])
    walk.move('cuerpo', lambda t: (0, 0, 3 * abs(math.cos(2 * math.pi * t))))
    walk.rotate('cuerpo', lambda t: [('X', wave(t, 5, 1))])
    walk.move('cabeza', lambda t: (wave(t, 9, 2), 0, 0))
    walk.rotate('cola', lambda t: [('Z', wave(t, 8, 1))])
    walk.bake(sh)

    peck = lv.Clip(arm, 'Accion', 54)                           # picotea el suelo dos veces
    pk = lambda t: lift(t, 0.12, 0.22, 0.3, 0.38) + lift(t, 0.45, 0.55, 0.63, 0.71)
    peck.rotate('cuello', lambda t: [('Y', -38 * pk(t))])
    peck.rotate('cabeza', lambda t: [('Y', -25 * pk(t))])
    peck.rotate('cuerpo', lambda t: [('Y', -10 * lift(t, 0.08, 0.2, 0.72, 0.85))])
    peck.rotate('cola', lambda t: [('Y', 12 * lift(t, 0.08, 0.2, 0.72, 0.85))])
    flap = lambda t: wave(t, 28, 6) * lift(t, 0.8, 0.84, 0.96, 1.0)
    peck.rotate('ala0', lambda t: [('X', flap(t))]).rotate('ala1', lambda t: [('X', -flap(t))])
    peck.bake(sh)
    return c, arm


# =============================================================================
#  CERDO (el SVG lo traslada 50, 20: aquí ya van sumados)
# =============================================================================
def cerdo(sh):
    c = lv.collection('Cerdo')
    HD = -55
    LEGS = [(873, -50), (933, 50), (1033, -50), (1093, 50)]
    LEG_SEEDS = [(873, 1380), (933, 1388), (1033, 1388), (1093, 1380)]
    parts = [
        ellipsoid(sh, 'torso', 985, 1268, 165, 100, 90),
        ellipsoid(sh, 'torso', 995, 1300, 128, 72, 84),
        ellipsoid(sh, 'torso', 1085, 1258, 70, 86, 86),
        limb(sh, 'cuello', (905, 1262, -15), (858, 1252, -40), 84, 80),
        ellipsoid(sh, 'cabeza', 820, 1240, 86, 86, 76, HD),
        ellipsoid(sh, 'trompa', 770, 1272, 46, 36, 26, -128),
    ]
    for i, (x, d) in enumerate(LEGS):
        parts += [limb(sh, f'pata{i}', (x, 1300, d), (x, 1352, d), 25, 20), limb(sh, f'pata{i}', (x, 1352, d), (x, 1392, d), 19, 17)]
    body = lv.organic('Cerdo.cuerpo', parts, c, tris=9000)

    bones = [('cuerpo', (1100, 1265, 0), (905, 1260, 0), None),
             ('cuello', (905, 1262, -15), (860, 1255, -45), 'cuerpo'),
             ('cabeza', (860, 1255, -45), (775, 1272, -120), 'cuello'),
             ('cola', (1140, 1247, 0), (1185, 1268, 0), 'cuerpo'),
             ('oreja0', (790, 1160, HD - 12), (750, 1108, HD - 12), 'cabeza'),
             ('oreja1', (884, 1162, HD + 4), (880, 1095, HD + 4), 'cabeza')]
    for i, (x, d) in enumerate(LEGS):
        bones += [(f'pata{i}.sup', (x, 1300, d), (x, 1352, d), 'cuerpo'), (f'pata{i}.inf', (x, 1352, d), (x, 1392, d), f'pata{i}.sup')]
    eyes = []
    for i, x in enumerate((795, 855)):
        dz = surface_d(820, 1240, 86, 86, 76, HD, x, 1212)
        bones.append((f'ojo{i}', (x, 1212, dz), (x, 1212, dz - 18), 'cabeza'))
        eyes.append((x, dz))
    arm = lv.armature(sh, c, 'Cerdo', bones)

    rules = {'torso': lambda *a: {'cuerpo': 1},
             'cuello': lambda x, y, d: {'cuello': smoothstep(905, 870, x), 'cuerpo': 1 - smoothstep(905, 870, x)},
             'cabeza': lambda *a: {'cabeza': 1}, 'trompa': lambda *a: {'cabeza': 1}}
    for i in range(4):
        rules[f'pata{i}'] = lv.leg_rule(1325, 1352, 'cuerpo', f'pata{i}.sup', f'pata{i}.inf')
    lv.skin(body, arm, lv.tag_weights(sh, body, rules))
    torso = [(1060, 1262)]
    table = {'torso': torso, 'cuello': torso, 'cabeza': [(835, 1180)], 'trompa': [(770, 1293)]}
    table.update({f'pata{i}': [s] for i, s in enumerate(LEG_SEEDS)})
    lv.paint(body, sh, lv.seeds_by_tag(body, table))

    for i, (x, d) in enumerate(LEGS):
        h = lv.solid(sh, c, f'Cerdo.pezuna{i}', 'cylinder', 'Pezuna', a=(x, 1388, d), b=(x, 1404, d), r=17)
        lv.attach(h, arm, f'pata{i}.inf')
    for i, (x, dz) in enumerate(eyes):
        for o in lv.eye(sh, c, f'Cerdo.ojo{i}', x, 1212, 12, dz):
            lv.attach(o, arm, f'ojo{i}')
    for i, x in enumerate((757, 783)):
        n = lv.solid(sh, c, f'Cerdo.nariz{i}', 'ellipsoid', 'Nariz', x=x, y=1272, rx=7, ry=12, rd=4, d=surface_d(770, 1272, 46, 36, 26, -128, x, 1272))
        lv.attach(n, arm, 'cabeza')
    for i, (base, tip, r, d, seed) in enumerate((((790, 1160), (746, 1103), 24, HD - 12, (774, 1141)), ((884, 1162), (880, 1090), 26, HD + 4, (883, 1138)))):
        e = lv.solid(sh, c, f'Cerdo.oreja{i}', 'cone', a=(*base, d), b=(*tip, d), r=r, flat=0.35)
        lv.paint(e, sh, [seed])
        lv.attach(e, arm, f'oreja{i}')
    curl = (lv.qbez((1135, 1245), (1177, 1223), (1167, 1265), 8) + lv.qbez((1167, 1265), (1147, 1287), (1167, 1297), 8)[1:]
            + lv.qbez((1167, 1297), (1199, 1307), (1197, 1275), 8)[1:])
    tail = lv.solid(sh, c, 'Cerdo.cola', 'tube', pts=[(x, y, 22 * math.sin(i / 3)) for i, (x, y) in enumerate(curl)], r=6)
    lv.paint(tail, sh, torso)
    lv.attach(tail, arm, 'cola')

    gait = {0: 0.0, 3: 0.0, 1: 0.5, 2: 0.5}
    idle = lv.Clip(arm, 'Idle', 72)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 1.5, 2)))
    idle.rotate('cabeza', lambda t: [('Z', wave(t, 5, 1)), ('Y', wave(t, 2.5, 4))])      # olisquea
    idle.rotate('oreja0', lambda t: [('Y', -16 * lift(t, 0.25, 0.3, 0.34, 0.4))])
    idle.rotate('oreja1', lambda t: [('Y', 16 * lift(t, 0.55, 0.6, 0.64, 0.7))])
    idle.rotate('cola', lambda t: [('X', 360 * t)])
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.8))).scale('ojo1', lambda t: (1, 1, blink(t, 0.8)))
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 18)
    for i in range(4):
        ph = gait[i]
        walk.rotate(f'pata{i}.sup', lambda t, ph=ph: [('Y', wave(t, 26, 1, ph))])
        walk.rotate(f'pata{i}.inf', lambda t, ph=ph: [('Y', -38 * max(0.0, math.cos(2 * math.pi * (t + ph))))])
    walk.move('cuerpo', lambda t: (0, 0, 2.5 * math.cos(4 * math.pi * t)))
    walk.rotate('cabeza', lambda t: [('Y', wave(t, 3, 2))])
    walk.rotate('oreja0', lambda t: [('Y', wave(t, 8, 2))]).rotate('oreja1', lambda t: [('Y', wave(t, -8, 2))])
    walk.rotate('cola', lambda t: [('X', 720 * t)])
    walk.bake(sh)

    sniff = lv.Clip(arm, 'Accion', 72)                          # olfatea el suelo moviendo la trompa
    dn = lambda t: lift(t, 0.08, 0.25, 0.75, 0.92)
    sniff.rotate('cuello', lambda t: [('Y', -10 * dn(t))])
    sniff.rotate('cabeza', lambda t: [('Y', -16 * dn(t)), ('Z', wave(t, 9, 5) * dn(t))])
    sniff.rotate('oreja0', lambda t: [('Y', wave(t, 10, 4))]).rotate('oreja1', lambda t: [('Y', wave(t, -10, 4))])
    sniff.rotate('cola', lambda t: [('X', 1080 * t)])
    sniff.move('cuerpo', lambda t: (0, 0, wave(t, 2, 4) * dn(t)))
    sniff.bake(sh)
    return c, arm


def main():
    lv.reset_scene()
    materials()
    sh = lv.Sheet('granja')
    built = {name: fn(sh) for name, fn in (('vaca', vaca), ('gallina', gallina), ('cerdo', cerdo))}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'granja.blend'))
    for name, (coll, arm) in built.items():
        lv.export(coll, arm, os.path.join(OUT, f'{name}.glb'))


main()
