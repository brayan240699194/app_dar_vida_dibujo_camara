"""
=============================================================================
 LÁMINA VIVA · «El abecedario: A, B, C»: abeja, ballena y casa con esqueleto
-----------------------------------------------------------------------------
 Medidas tomadas de assets/ilustraciones/abecedario.svg (px del SVG). Cada
 personaje tiene volumen de verdad, huesos y tres animaciones:
   Idle     respira, parpadea, zumba… (bucle)
   Caminar  su forma de moverse (vuela, nada, da saltitos) en el sitio (bucle)
   Accion   su gesto propio (voltereta, chorro de agua, abrir la puerta), una vez

 Uso:  blender --background --factory-startup --python tools/blender/abecedario_modelos.py
 Sale: assets/models/abecedario/{abeja,ballena,casa}.glb + abecedario.blend (editable)
=============================================================================
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
import lv_blender as lv  # noqa: E402
from lv_blender import blink, ellipsoid, lift, limb, smoothstep, surface_d, wave  # noqa: E402

OUT = os.path.join(lv.ROOT, 'assets', 'models', 'abecedario')


def materials():
    lv.material('Ojo', (0.02, 0.015, 0.015, 1), 0.08)
    lv.material('Brillo', (1, 1, 1, 1), 0.1)
    lv.material('Antena', (0.04, 0.04, 0.045, 1), 0.4)
    lv.material('Agua', (0.55, 0.82, 1.0, 1), 0.15)            # chorro de la ballena
    lv.material('Marco', (0.06, 0.05, 0.05, 1), 0.5)           # marcos y pomo de la casa
    lv.material('Humo', (0.93, 0.93, 0.96, 1), 0.9)


# =============================================================================
#  AYUDAS LOCALES (formas de objetos: cajas y prismas blandos)
# =============================================================================
def malla(sh, c, name, verts, faces):
    """Malla cerrada a partir de puntos (x, y, d) del SVG."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([sh.W(*v) for v in verts], [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    c.objects.link(o)
    lv.only(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return o


def caja(sh, c, name, x0, y0, x1, y1, d0, d1):
    v = [(x, y, d) for d in (d0, d1) for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return malla(sh, c, name, v, f)


def prisma(sh, c, name, pts, d0, d1):
    n = len(pts)
    v = [(x, y, d0) for x, y in pts] + [(x, y, d1) for x, y in pts]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return malla(sh, c, name, v, f)


def blando(o, voxel_px, sh, smooth=4, tris=2500, mat=lv.COLORABLE):
    """Remallado por vóxeles + suavizado: bordes redondeados y vértices densos (para pintar bien)."""
    lv.only(o)
    o.data.remesh_voxel_size = sh.px(voxel_px)
    o.data.remesh_voxel_adaptivity = 0
    bpy.ops.object.voxel_remesh()
    lap = o.modifiers.new('lap', 'SMOOTH')
    lap.factor, lap.iterations = 0.5, smooth
    bpy.ops.object.modifier_apply(modifier=lap.name)
    ntri = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if ntri > tris:
        dec = o.modifiers.new('dec', 'DECIMATE')
        dec.ratio = tris / ntri
        bpy.ops.object.modifier_apply(modifier=dec.name)
    bpy.ops.object.shade_smooth()
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[mat])
    return o


def tabla(o, sh, bevel_px, mat=lv.COLORABLE, segs=2):
    """Pieza fina (puerta, ventana) con cantos biselados."""
    lv.only(o)
    bv = o.modifiers.new('bisel', 'BEVEL')
    bv.width, bv.segments = sh.px(bevel_px), segs
    bpy.ops.object.modifier_apply(modifier=bv.name)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[mat])
    return o


def lineas(obj, sh, seeds_for, reach=14, extra=None):
    """Tras lv.paint: los vértices que caen sobre una línea negra INTERIOR del dibujo
    (boca, ojos, rayas…) recuperan su proyección directa, así la línea se ve nítida.
    Una línea es interior si hay zona del personaje a ambos lados (a ≤ reach px);
    el contorno exterior no lo cumple y sigue «pegado» a su zona (sin manchas negras).
    extra(x, y) → True fuerza la proyección directa (zonas negras rellenas del dibujo)."""
    import numpy as np
    me, mw = obj.data, obj.matrix_world
    ks = [k for k in (3, 5, 8, 12, 16, 22, 28, 36, 44, 52) if k <= reach]
    byseed = {}
    for i in range(len(me.vertices)):
        s = seeds_for(i) if callable(seeds_for) else seeds_for
        byseed.setdefault(tuple(s), []).append(i)
    direct = {}
    for seeds, idx in byseed.items():
        mask = sh.region(list(seeds))[0]
        P = np.array([mw @ me.vertices[i].co for i in idx])
        R = np.clip(np.round(-P[:, 2] * sh.R).astype(int), 0, sh.H - 1)
        C = np.clip(np.round(P[:, 0] * sh.R).astype(int), 0, sh.Wd - 1)

        def near(dr, dc):
            hit = np.zeros(len(idx), bool)
            for k in ks:
                hit |= mask[np.clip(R + dr * k, 0, sh.H - 1), np.clip(C + dc * k, 0, sh.Wd - 1)]
            return hit
        out = sh.light & ~mask                                # papel fuera de la zona (fondo, brillos, mejillas)

        def touches_out():
            hit = np.zeros(len(idx), bool)
            for k in (2, 4, 6):
                for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    hit |= out[np.clip(R + dr * k, 0, sh.H - 1), np.clip(C + dc * k, 0, sh.Wd - 1)]
            return hit
        inner = ~sh.light[R, C] & ((near(0, -1) & near(0, 1)) | (near(-1, 0) & near(1, 0))) & ~touches_out()
        if extra:
            inner |= np.array([extra(*sh.svg(mw @ me.vertices[i].co)[:2]) for i in idx], bool)
        for j in np.where(inner)[0]:
            direct[idx[j]] = sh.uv_rc(R[j], C[j])
    uvl = me.uv_layers.active.data
    for li, loop in enumerate(me.loops):
        if loop.vertex_index in direct:
            uvl[li].uv = direct[loop.vertex_index]
    return len(direct)


# =============================================================================
#  ABEJA (mira a la izquierda)
# =============================================================================
def abeja(sh):
    c = lv.collection('Abeja')
    parts = [
        ellipsoid(sh, 'torso', 985, 480, 132, 90, 84),
        ellipsoid(sh, 'torso', 1058, 486, 60, 62, 58),         # punta del abdomen más fina
        ellipsoid(sh, 'cabeza', 845, 475, 64, 64, 58),
    ]
    body = lv.organic('Abeja.cuerpo', parts, c, tris=8000)

    HEAD = (845, 475, 64, 64, 58, 0)
    eyes = [(x, surface_d(*HEAD, x, 458)) for x in (826, 868)]
    bones = [('cuerpo', (960, 480, 0), (860, 480, 0), None),
             ('cabeza', (900, 478, 0), (790, 478, 0), 'cuerpo'),
             ('cola', (1040, 482, 0), (1120, 482, 0), 'cuerpo'),
             ('ala0', (950, 408, -18), (915, 352, -18), 'cuerpo'),
             ('ala1', (1005, 408, 18), (1040, 345, 18), 'cuerpo'),
             ('antena0', (838, 418, -12), (770, 340, -12), 'cabeza'),
             ('antena1', (868, 414, 12), (928, 314, 12), 'cabeza')]
    for i, (x, dz) in enumerate(eyes):
        bones.append((f'ojo{i}', (x, 458, dz), (x, 458, dz - 18), 'cabeza'))
    arm = lv.armature(sh, c, 'Abeja', bones)

    rules = {'torso': lambda x, y, d: lv.split(x, 1030, 1085, 'cuerpo', 'cola'),
             'cabeza': lambda *a: {'cabeza': 1}}
    lv.skin(body, arm, lv.tag_weights(sh, body, rules))
    torso = [(900, 540), (990, 480), (1085, 480)]               # las tres franjas blancas del cuerpo
    lv.paint(body, sh, lv.seeds_by_tag(body, {'torso': torso, 'cabeza': [(845, 430)]}))

    # Rayas negras y boca: se toman tal cual del dibujo (líneas interiores)
    def franja(x, y):
        t = max(0.0, min(1.0, (y - 392) / 176))
        a1, a2 = 935 - 56 * t * (1 - t), 1025 - 48 * t * (1 - t)
        return a1 - 1 <= x <= a1 + 45 or a2 - 1 <= x <= a2 + 41
    lineas(body, sh, lv.seeds_by_tag(body, {'torso': torso, 'cabeza': [(845, 430)]}), reach=16,
           extra=lambda x, y: x > 912 and franja(x, y))

    # Piezas rígidas
    for i, (x, y, rot, d, seed) in enumerate(((935, 380, -28, -18, (920, 365)), (1020, 372, 22, 18, (1030, 355)))):
        w = lv.solid(sh, c, f'Abeja.ala{i}', 'ellipsoid', x=x, y=y, rx=62, ry=40, rd=4, d=d, rot=rot, seg=28)
        lv.paint(w, sh, [seed])
        lv.attach(w, arm, f'ala{i}')
    for i, (x, dz) in enumerate(eyes):
        for o in lv.eye(sh, c, f'Abeja.ojo{i}', x, 458, 14, dz + 2):
            lv.attach(o, arm, f'ojo{i}')
    for i, (p0, ctl, p1, d) in enumerate((((840, 414), (810, 340), (772, 341), -12), ((868, 410), (878, 330), (925, 316), 12))):
        a = lv.solid(sh, c, f'Abeja.antena{i}', 'tube', 'Antena', pts=[(x, y, d) for x, y in lv.qbez(p0, ctl, p1, 8)], r=4)
        b = lv.solid(sh, c, f'Abeja.bolita{i}', 'ellipsoid', 'Antena', x=p1[0] - 2 * (1 - 2 * i), y=p1[1] - 1, rx=13, ry=13, rd=13, d=d, seg=16)
        lv.attach(a, arm, f'antena{i}')
        lv.attach(b, arm, f'antena{i}')
    sting = lv.solid(sh, c, 'Abeja.aguijon', 'cone', a=(1100, 486, 0), b=(1162, 477, 0), r=16, r2=1.5, seg=16)
    lv.paint(sting, sh, [(1125, 482)])
    lv.attach(sting, arm, 'cola')
    for i, (x, d) in enumerate(((930, -34), (990, -40), (950, 34), (1010, 40))):   # patitas colgando
        leg = lv.solid(sh, c, f'Abeja.pata{i}', 'tube', 'Antena', pts=[(x, 552, d), (x - 6, 585, d * 1.1), (x - 16, 600, d * 1.1)], r=4)
        lv.attach(leg, arm, 'cuerpo')

    # ---------------- animaciones ----------------
    def buzz(clip, cycles):                                     # alas: aleteo rapidísimo (4 fotogramas por aleteo)
        clip.rotate('ala0', lambda t: [('X', 20 + wave(t, 38, cycles))])
        clip.rotate('ala1', lambda t: [('X', -20 - wave(t, 38, cycles))])

    idle = lv.Clip(arm, 'Idle', 48, step=1)
    buzz(idle, 12)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 7, 1)))
    idle.rotate('cuerpo', lambda t: [('Y', wave(t, 3, 1, 0.2))])
    idle.rotate('cabeza', lambda t: [('Z', wave(t, 8, 1)), ('Y', wave(t, 3, 2))])
    idle.rotate('cola', lambda t: [('Y', wave(t, 5, 1, 0.3))])
    idle.rotate('antena0', lambda t: [('Y', wave(t, 10, 2)), ('X', wave(t, 6, 1))])
    idle.rotate('antena1', lambda t: [('Y', wave(t, 10, 2, 0.25)), ('X', wave(t, -6, 1))])
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.6, 0.08))).scale('ojo1', lambda t: (1, 1, blink(t, 0.6, 0.08)))
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 24, step=1)                 # vuela hacia delante
    buzz(walk, 6)
    walk.move('cuerpo', lambda t: (0, 0, wave(t, 6, 2)))
    walk.rotate('cuerpo', lambda t: [('Y', -9 + wave(t, 3, 1))])
    walk.rotate('cola', lambda t: [('Y', wave(t, 7, 1, 0.25)), ('Z', wave(t, 5, 1))])
    walk.rotate('antena0', lambda t: [('Y', -12 + wave(t, 6, 2))]).rotate('antena1', lambda t: [('Y', -12 + wave(t, 6, 2, 0.2))])
    walk.rotate('cabeza', lambda t: [('Y', 6)])
    walk.bake(sh)

    loop = lv.Clip(arm, 'Accion', 72, step=1)                  # voltereta en el aire + baile feliz
    R = 110
    th = lambda t: 2 * math.pi * smoothstep(0.03, 0.58, t)
    buzz(loop, 18)
    loop.move('cuerpo', lambda t: (-R * math.sin(th(t)), 0, R * (1 - math.cos(th(t))) + 8 * wave(t, 1, 4) * lift(t, 0.6, 0.66, 0.94, 1.0)))
    loop.rotate('cuerpo', lambda t: [('Y', math.degrees(th(t))), ('Z', wave(t, 22, 5) * lift(t, 0.6, 0.66, 0.92, 1.0))])
    loop.rotate('cola', lambda t: [('Z', wave(t, 18, 8) * lift(t, 0.6, 0.66, 0.92, 1.0))])
    loop.rotate('antena0', lambda t: [('Y', -20 * lift(t, 0.05, 0.15, 0.5, 0.6) + wave(t, 10, 6))])
    loop.rotate('antena1', lambda t: [('Y', -20 * lift(t, 0.05, 0.15, 0.5, 0.6) + wave(t, 10, 6, 0.2))])
    happy = lambda t: 1 - 0.6 * lift(t, 0.6, 0.66, 0.92, 0.98)
    loop.scale('ojo0', lambda t: (1, 1, happy(t))).scale('ojo1', lambda t: (1, 1, happy(t)))
    loop.bake(sh)
    return c, arm


# =============================================================================
#  BALLENA (mira a la izquierda)
# =============================================================================
def ballena(sh):
    c = lv.collection('Ballena')
    parts = [
        ellipsoid(sh, 'cuerpo', 955, 886, 175, 125, 118),
        ellipsoid(sh, 'cuerpo', 848, 908, 76, 96, 108),
        ellipsoid(sh, 'cuerpo', 960, 962, 150, 60, 100),
        limb(sh, 'cola', (1060, 915, 0), (1150, 900, 0), 72, 24),
        ellipsoid(sh, 'aleta', 1183, 832, 22, 66, 14, rot=23),
        ellipsoid(sh, 'aleta', 1176, 948, 20, 52, 14, rot=-40),
    ]
    body = lv.organic('Ballena.cuerpo', parts, c, tris=9000)

    bones = [('cuerpo', (960, 890, 0), (840, 890, 0), None),
             ('cola1', (1060, 912, 0), (1140, 902, 0), 'cuerpo'),
             ('cola2', (1140, 902, 0), (1200, 880, 0), 'cola1'),
             ('chorro', (918, 768, 0), (918, 700, 0), 'cuerpo'),
             ('aleta0', (905, 980, -80), (850, 1005, -105), 'cuerpo'),
             ('aleta1', (905, 980, 80), (850, 1005, 105), 'cuerpo'),
             ('ojo0', (860, 880, -100), (860, 880, -120), 'cuerpo'),
             ('ojo1', (860, 880, 100), (860, 880, 120), 'cuerpo')]
    arm = lv.armature(sh, c, 'Ballena', bones)

    rules = {'cuerpo': lambda x, y, d: lv.split(x, 1030, 1095, 'cuerpo', 'cola1'),
             'cola': lambda x, y, d: lv.split(x, 1100, 1145, 'cola1', 'cola2'),
             'aleta': lambda *a: {'cola2': 1}}
    lv.skin(body, arm, lv.tag_weights(sh, body, rules))
    whale = [(950, 830), (1180, 880), (900, 990)]
    lv.paint(body, sh, whale)
    lineas(body, sh, whale, reach=16)                           # boca, pliegues de la panza y ojo

    for i, s in enumerate((-1, 1)):
        for o in lv.eye(sh, c, f'Ballena.ojo{i}', 860, 880, 14, s * 99, side=s):
            lv.attach(o, arm, f'ojo{i}')
        fin = lv.solid(sh, c, f'Ballena.aleta{i}', 'ellipsoid', x=872, y=992, rx=48, ry=17, rd=9, d=s * 88, rot=30, yaw=-s * 28, seg=24)
        lv.paint(fin, sh, whale)
        lv.attach(fin, arm, f'aleta{i}')
    # Chorro de agua: las tres líneas del dibujo con gotitas en la punta
    spout = []
    for i, (p0, ctl, p1, d) in enumerate((((905, 762), (895, 700), (855, 680), -6), ((920, 760), (925, 690), (960, 662), 0),
                                          ((935, 762), (955, 707), (1005, 700), 6))):
        spout.append(lv.solid(sh, c, f'Ballena.chorro{i}', 'tube', 'Agua', pts=[(x, y, d) for x, y in lv.qbez(p0, ctl, p1, 8)], r=6))
        for j, (dx, dy, r) in enumerate(((0, 0, 11), (-12, 6, 7), (8, 10, 6))):
            spout.append(lv.solid(sh, c, f'Ballena.gota{i}{j}', 'ellipsoid', 'Agua', x=p1[0] + dx, y=p1[1] + dy, rx=r, ry=r, rd=r, d=d, seg=12))
    for o in spout:
        lv.attach(o, arm, 'chorro')

    # ---------------- animaciones ----------------
    idle = lv.Clip(arm, 'Idle', 72)
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 4, 1)))
    idle.rotate('cuerpo', lambda t: [('Y', wave(t, 2, 1, 0.25))])
    idle.rotate('cola1', lambda t: [('Y', wave(t, 9, 1))]).rotate('cola2', lambda t: [('Y', wave(t, 14, 1, -0.15))])
    idle.rotate('aleta0', lambda t: [('X', wave(t, 14, 1))]).rotate('aleta1', lambda t: [('X', -wave(t, 14, 1))])
    idle.scale('chorro', lambda t: (0.7 + 0.06 * wave(t, 1, 3), 1, 0.6 + 0.1 * wave(t, 1, 2)))
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.7))).scale('ojo1', lambda t: (1, 1, blink(t, 0.7)))
    idle.bake(sh)

    swim = lv.Clip(arm, 'Caminar', 36)                         # nada: la cola sube y baja
    swim.rotate('cola1', lambda t: [('Y', wave(t, 18, 1))]).rotate('cola2', lambda t: [('Y', wave(t, 30, 1, -0.2))])
    swim.rotate('cuerpo', lambda t: [('Y', wave(t, 4, 1, 0.5))])
    swim.move('cuerpo', lambda t: (0, 0, wave(t, 6, 1, 0.25)))
    swim.rotate('aleta0', lambda t: [('X', wave(t, 26, 1)), ('Z', wave(t, 10, 1, 0.25))])
    swim.rotate('aleta1', lambda t: [('X', -wave(t, 26, 1)), ('Z', -wave(t, 10, 1, 0.25))])
    swim.scale('chorro', lambda t: (0.6, 1, 0.45))
    swim.bake(sh)

    act = lv.Clip(arm, 'Accion', 72)                           # ¡chorro de agua! y golpe de cola
    up = lambda t: lift(t, 0.04, 0.2, 0.5, 0.62)
    act.scale('chorro', lambda t: (0.6 + 0.9 * up(t) + 0.06 * wave(t, 1, 8) * up(t), 1 + 0.4 * up(t), 0.5 + 1.3 * up(t) + 0.1 * wave(t, 1, 6) * up(t)))
    act.move('cuerpo', lambda t: (0, 0, 14 * up(t) + 10 * lift(t, 0.62, 0.72, 0.8, 0.95)))
    slap = lambda t: -38 * lift(t, 0.58, 0.7, 0.72, 0.78) + 40 * lift(t, 0.72, 0.78, 0.84, 0.98)
    act.rotate('cola1', lambda t: [('Y', slap(t) + wave(t, 5, 3) * up(t))])
    act.rotate('cola2', lambda t: [('Y', 0.8 * slap(t))])
    act.rotate('cuerpo', lambda t: [('Y', 6 * up(t) - 0.15 * slap(t))])
    act.rotate('aleta0', lambda t: [('X', 30 * up(t) + wave(t, 10, 6) * up(t))]).rotate('aleta1', lambda t: [('X', -30 * up(t) - wave(t, 10, 6) * up(t))])
    act.scale('ojo0', lambda t: (1, 1, 1 - 0.6 * up(t))).scale('ojo1', lambda t: (1, 1, 1 - 0.6 * up(t)))
    act.bake(sh)
    return c, arm


# =============================================================================
#  CASA (se queda en su sitio: respira, echa humo, guiña las ventanas)
# =============================================================================
def casa(sh):
    c = lv.collection('Casa')
    FR = -105                                                   # fachada (profundidad del frente)
    walls = blando(caja(sh, c, 'Casa.muros', 842, 1296, 1078, 1490, FR, -FR), 7, sh, tris=3000)
    lv.paint(walls, sh, [(880, 1450), (1040, 1450), (960, 1320)])
    roof = blando(prisma(sh, c, 'Casa.techo', [(800, 1314), (960, 1182), (1120, 1314)], -124, 124), 7, sh, tris=2600)
    lv.paint(roof, sh, [(900, 1290), (1020, 1290), (960, 1225)])
    chim = blando(caja(sh, c, 'Casa.chimenea', 1020, 1178, 1064, 1300, 8, 52), 5, sh, tris=700)
    lv.paint(chim, sh, [(1042, 1210)])

    door = tabla(caja(sh, c, 'Casa.puerta', 927, 1387, 993, 1490, FR - 9, FR + 2), sh, 3)
    lv.paint(door, sh, [(950, 1420)])
    knob = lv.solid(sh, c, 'Casa.pomo', 'ellipsoid', 'Marco', x=980, y=1440, rx=7, ry=7, rd=6, d=FR - 12, seg=12)
    wins, glass = [], []
    for i, x0 in enumerate((860, 1008)):
        w = tabla(caja(sh, c, f'Casa.ventana{i}', x0 + 2, 1332, x0 + 50, 1376, FR - 7, FR + 2), sh, 2)
        lv.paint(w, sh, [(x0 + 13, 1342), (x0 + 39, 1342), (x0 + 13, 1366), (x0 + 39, 1366)])
        bars = [tabla(caja(sh, c, f'Casa.marco{i}v', x0 + 23, 1330, x0 + 29, 1378, FR - 11, FR - 5), sh, 1, 'Marco'),
                tabla(caja(sh, c, f'Casa.marco{i}h', x0, 1351, x0 + 52, 1357, FR - 11, FR - 5), sh, 1, 'Marco')]
        wins.append([w] + bars)
    rnd = lv.solid(sh, c, 'Casa.claraboya', 'cylinder', a=(960, 1262, -133), b=(960, 1262, -118), r=19, seg=24)
    lv.paint(rnd, sh, [(960, 1262)])
    puffs = [lv.solid(sh, c, f'Casa.humo{i}', 'ellipsoid', 'Humo', x=1042, y=1200, rx=15, ry=13, rd=15, d=30, seg=14) for i in range(3)]

    bones = [('casa', (960, 1490, 0), (960, 1400, 0), None),
             ('techo', (960, 1300, 0), (960, 1185, 0), 'casa'),
             ('chimenea', (1042, 1272, 30), (1042, 1180, 30), 'techo'),
             ('puerta', (927, 1490, FR - 4), (927, 1387, FR - 4), 'casa'),
             ('ventana0', (886, 1354, FR - 6), (886, 1330, FR - 6), 'casa'),
             ('ventana1', (1034, 1354, FR - 6), (1034, 1330, FR - 6), 'casa'),
             ('claraboya', (960, 1262, -126), (960, 1242, -126), 'techo')]
    bones += [(f'humo{i}', (1042, 1200, 30), (1042, 1160, 30), 'chimenea') for i in range(3)]
    arm = lv.armature(sh, c, 'Casa', bones)
    lv.attach(walls, arm, 'casa')
    lv.attach(roof, arm, 'techo')
    lv.attach(chim, arm, 'chimenea')
    lv.attach(door, arm, 'puerta')
    lv.attach(knob, arm, 'puerta')
    lv.attach(rnd, arm, 'claraboya')
    for i, parts in enumerate(wins):
        for o in parts:
            lv.attach(o, arm, f'ventana{i}')
    for i, p in enumerate(puffs):
        lv.attach(p, arm, f'humo{i}')

    # ---------------- animaciones ----------------
    def smoke(clip, speed=1.0, big=1.0):
        """Bocanadas de humo que suben, crecen y se deshacen (desfasadas)."""
        for i in range(3):
            ph = lambda t, i=i: (t * speed + i / 3) % 1.0
            clip.move(f'humo{i}', lambda t, ph=ph: (18 * math.sin(math.pi * ph(t)) + 10 * ph(t), 0, 25 + 150 * ph(t)))
            clip.scale(f'humo{i}', lambda t, ph=ph: (lambda s: (s, s, s))(max(0.02, big * (0.4 + 1.4 * ph(t)) * math.sin(math.pi * min(1.0, ph(t) * 1.15)))))

    idle = lv.Clip(arm, 'Idle', 96)                            # respira y echa humo
    breath = lambda t: wave(t, 1, 2)
    idle.scale('casa', lambda t: (1 - 0.012 * breath(t), 1 - 0.012 * breath(t), 1 + 0.025 * breath(t)))
    idle.move('techo', lambda t: (0, 0, 2 * wave(t, 1, 2, -0.1)))
    idle.rotate('techo', lambda t: [('Y', wave(t, 1.5, 1))])
    idle.rotate('chimenea', lambda t: [('Y', wave(t, 3, 2, 0.15))])
    idle.scale('ventana0', lambda t: (1, 1, blink(t, 0.78, 0.04))).scale('ventana1', lambda t: (1, 1, blink(t, 0.78, 0.04)))
    idle.scale('claraboya', lambda t: (1, 1, blink(t, 0.3, 0.04)))
    smoke(idle, 1)
    idle.bake(sh)

    hop = lv.Clip(arm, 'Caminar', 24)                          # da saltitos balanceándose
    h = lambda t: abs(math.sin(2 * math.pi * t))
    hop.move('casa', lambda t: (0, 0, 16 * h(t)))
    hop.rotate('casa', lambda t: [('Y', wave(t, 6, 1))])
    hop.scale('casa', lambda t: (1 + 0.05 * (1 - h(t)) ** 4, 1 + 0.05 * (1 - h(t)) ** 4, 1 - 0.08 * (1 - h(t)) ** 4 + 0.03 * h(t)))
    hop.rotate('techo', lambda t: [('Y', wave(t, -3, 1, 0.1))])
    hop.rotate('puerta', lambda t: [('Z', -8 * h(t))])
    smoke(hop, 2)
    hop.bake(sh)

    act = lv.Clip(arm, 'Accion', 72)                           # guiña, abre la puerta y salta de alegría
    blinks = lambda t: blink(t, 0.1, 0.05) * blink(t, 0.22, 0.05)
    act.scale('ventana0', lambda t: (1, 1, blinks(t))).scale('ventana1', lambda t: (1, 1, blinks(t)))
    act.scale('claraboya', lambda t: (1, 1, blink(t, 0.16, 0.05)))
    act.rotate('puerta', lambda t: [('Z', -105 * lift(t, 0.28, 0.42, 0.74, 0.88))])
    squash = lambda t: lift(t, 0.4, 0.46, 0.48, 0.52) + lift(t, 0.62, 0.66, 0.68, 0.74)
    jump = lambda t: math.sin(math.pi * smoothstep(0.0, 1.0, (t - 0.5) / 0.13)) if 0.5 < t < 0.63 else 0.0
    act.move('casa', lambda t: (0, 0, 40 * jump(t)))
    act.scale('casa', lambda t: (1 + 0.06 * squash(t), 1 + 0.06 * squash(t), 1 - 0.12 * squash(t) + 0.06 * jump(t)))
    act.move('techo', lambda t: (0, 0, 10 * jump(t)))
    act.rotate('chimenea', lambda t: [('Y', wave(t, 6, 4) * lift(t, 0.5, 0.55, 0.8, 0.9))])
    smoke(act, 2, 1.3)
    act.bake(sh)
    return c, arm


def main():
    lv.reset_scene()
    materials()
    sh = lv.Sheet('abecedario')
    built = {name: fn(sh) for name, fn in (('abeja', abeja), ('ballena', ballena), ('casa', casa))}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'abecedario.blend'))
    for name, (coll, arm) in built.items():
        lv.export(coll, arm, os.path.join(OUT, f'{name}.glb'))


main()
