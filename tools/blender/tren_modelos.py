"""
=============================================================================
 LÁMINA VIVA · «El tren de los números»: locomotora, vagón 2, vagón 3 y globos
-----------------------------------------------------------------------------
 Medidas tomadas de assets/ilustraciones/tren-numeros.svg (px del SVG).
 La locomotora está dibujada mirando a la IZQUIERDA (quitapiedras delante,
 cabina detrás): frente = −X, como el resto de la app por defecto.

 Piezas rígidas colgadas de huesos (ruedas con radios, bielas, humo, carga,
 globos que cuelgan de sus hilos) y tres animaciones:
   Idle     el tren resopla en su sitio: ruedas lentas, bielas, humo, carga que
            se mece; los globos se balancean
   Caminar  en marcha: ruedas y bielas rápidas, más humo, traqueteo
   Accion   la locomotora pita con un chorro de vapor; la carga salta una tras
            otra; los globos rebotan uno detrás de otro

 Los tres vagones NO se separan: en la lámina van con motion 'stay' (el motor
 de la app mueve cada personaje por su cuenta y el tren se desarmaría).

 Uso:  blender --background --factory-startup --python tools/blender/tren_modelos.py
 Sale: assets/models/tren/{locomotora,vagon2,vagon3,globos}.glb + tren.blend (editable)
=============================================================================
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
import lv_blender as lv  # noqa: E402
import lv_vehiculos as vh  # noqa: E402
from lv_blender import lift, smoothstep, wave  # noqa: E402

OUT = os.path.join(lv.ROOT, 'assets', 'models', 'tren')
WY, WR = 1240, 45                       # eje y radio de todas las ruedas del tren
RC = 22                                 # radio de la manivela de las bielas
HD = 80                                 # media anchura de los vagones


def materials():
    lv.material('Caucho', (0.035, 0.035, 0.04, 1), 0.85)
    lv.material('Metal', (0.55, 0.57, 0.62, 1), 0.3, 0.85)
    lv.material('Hollin', (0.05, 0.045, 0.045, 1), 0.95)
    lv.material('Humo', (0.92, 0.93, 0.96, 1), 0.95)
    lv.material('Luz', (1.0, 0.96, 0.75, 1), 0.15)
    lv.material('Madera', (0.36, 0.22, 0.11, 1), 0.75)
    lv.material('Interior', (0.16, 0.1, 0.06, 1), 0.9)
    lv.material('Cuerda', (0.85, 0.85, 0.85, 1), 0.8)


# Las ruedas giran hacia el frente (−X): ángulo negativo alrededor de Y
def wheel_ang(t, revs):
    return -360.0 * revs * t


def chug(t, n=4, amp=1.4, ph=0.0):
    """Traqueteo: saltitos regulares (n por ciclo)."""
    return amp * abs(math.sin(math.pi * (n * t + ph)))


def wheels(sh, c, rigid, prefix, xs, seeds, pins=False):
    """Ruedas a los dos lados: pestaña de goma, cara pintada, radios y buje (y manivela si hay bielas)."""
    for k, x in enumerate(xs):
        for s in (-1, 1):
            d0, d1 = s * 70, s * 90
            parts = [vh.cyl(sh, c, f'{prefix}.llanta{k}{s}', (x, WY, d0), (x, WY, d1), WR, 'Caucho', seg=26)]
            face = vh.cyl(sh, c, f'{prefix}.rueda{k}{s}', (x, WY, d0 - s * 2), (x, WY, d1 + s * 2), 36, seg=26)
            lv.paint(face, sh, [seeds[k]])
            parts += [face,
                      vh.spokes(sh, c, f'{prefix}.radios{k}{s}', x, WY, d1 + s * 3, 11, 34, n=6, w=5, t=3),
                      vh.cyl(sh, c, f'{prefix}.buje{k}{s}', (x, WY, d0), (x, WY, d1 + s * 6), 12, 'Metal', seg=14)]
            if pins:
                parts.append(vh.cyl(sh, c, f'{prefix}.manivela{k}{s}', (x, WY - RC, d1), (x, WY - RC, d1 + s * 8), 4, 'Metal', seg=8))
            rigid[f'eje{k}'] += parts


def wheel_clip(clip, n_axles, revs):
    for k in range(n_axles):
        clip.rotate(f'eje{k}', lambda t: [('Y', wheel_ang(t, revs))])


def wagon_body(sh, c, prefix, x0, x1, seed_body, seed_digit, digit):
    """Caja del vagón (color de la franja de arriba, sin el número ni las ruedas), interior,
    bastidor y el número en relieve a los dos lados."""
    body = vh.rbox(sh, c, f'{prefix}.caja', x0, x1, 1060, 1210, HD, r=10, re=16, step=14)
    vh.paint_at(body, sh, seed_body, lambda x, y, d: (min(max(x, x0 + 10), x1 - 10), 1080))
    inside = vh.rbox(sh, c, f'{prefix}.interior', x0 + 12, x1 - 12, 1054, 1062, HD - 12, r=3, re=3, step=60, mat='Interior', n_end=2)
    frame = vh.rbox(sh, c, f'{prefix}.bastidor', x0 + 10, x1 - 10, 1205, 1222, HD - 12, r=4, re=4, step=60, mat='Caucho', n_end=2)
    bx0, by0, bx1, by1 = vh.region_box(sh, seed_digit)
    num = vh.glyph(sh, c, f'{prefix}.numero', digit, (bx0 - 3, by0 - 3, bx1 + 3, by1 + 3), -(HD + 6), -(HD - 1))
    lv.paint(num, sh, seed_digit)
    back = vh.mirror_far(sh, num, (bx0 + bx1) / 2)
    return [body, inside, frame, num, back]


# =============================================================================
#  LOCOMOTORA (mira a la izquierda)
# =============================================================================
TRAIL = [(0.0, (883, 935)), (0.25, (875, 880)), (0.5, (925, 825)), (0.75, (990, 790)), (1.0, (1062, 760))]
PUFFS = [(875, 880, 34), (925, 825, 44), (990, 790, 34)]


def trail(s):
    for (s0, p0), (s1, p1) in zip(TRAIL, TRAIL[1:]):
        if s <= s1:
            k = (s - s0) / (s1 - s0)
            return p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k
    return TRAIL[-1][1]


def smoke(clip, cycles, grow=1.0):
    """Las tres nubes del dibujo suben por la estela de la chimenea y se renuevan."""
    for i, (x, y, r) in enumerate(PUFFS):
        def at(t, i=i, x=x, y=y):
            s = (0.25 * (i + 1) + cycles * t) % 1.0
            tx, ty = trail(s)
            k = max(0.01, smoothstep(0.0, 0.22, s) * (1 - smoothstep(0.8, 1.0, s)) * (1 + (grow - 1) * s))
            return (tx - x, 0, -(ty - y)), (k, k, k)
        clip.move(f'humo{i}', lambda t, at=at: at(t)[0])
        clip.scale(f'humo{i}', lambda t, at=at: at(t)[1])


def locomotora(sh):
    c = lv.collection('Locomotora')
    XS = (870, 1000, 1120)
    CAB = [(1145, 1100), (1070, 975)]
    BOILER = [(900, 1100)]
    WIN = [(1070, 1030)]
    rigid = {k: [] for k in ('cuerpo', 'chimenea', 'eje0', 'eje1', 'eje2', 'biela0', 'biela1', 'humo0', 'humo1', 'humo2', 'vapor')}

    chassis = vh.rbox(sh, c, 'Loco.chasis', 810, 1170, 1160, 1210, HD, r=8, re=10, step=16)
    vh.paint_at(chassis, sh, [(990, 1185)], lambda x, y, d: (min(max(x, 822), 1158), 1178))
    boiler = vh.rbox(sh, c, 'Loco.caldera', 820, 1000, 1042, 1158, 58, r=58, re=25, step=14)
    vh.paint_at(boiler, sh, BOILER, lambda x, y, d: (min(max(x, 862), 985), min(max(y, 1052), 1150)))
    dome = vh.ball(sh, c, 'Loco.domo', 925, 1040, 0, 20, 18, 20, seg=16)
    vh.paint_at(dome, sh, BOILER, lambda x, y, d: (925, 1075))
    cab = vh.rbox(sh, c, 'Loco.cabina', 980, 1160, 960, 1160, 85, r=10, re=14, step=14)
    vh.paint_at(cab, sh, CAB, lambda x, y, d: (1145, min(max(y, 972), 1148)))
    roof = vh.rbox(sh, c, 'Loco.techo', 968, 1172, 944, 964, 96, r=5, re=6, step=20)
    vh.paint_at(roof, sh, CAB, lambda x, y, d: (1145, 975))
    rigid['cuerpo'] += [chassis, boiler, dome, cab, roof]
    for s in (-1, 1):
        w = vh.rbox(sh, c, f'Loco.ventana{s}', 1014, 1126, 994, 1066, 4, r=3, re=6, step=60, dc=s * 84, n_end=2)
        lv.paint(w, sh, WIN)
        rigid['cuerpo'].append(w)
        for x0 in (975, 1157):                                  # ventanitas delante y detrás de la cabina
            f = vh.rbox(sh, c, f'Loco.ventanita{x0}{s}', x0, x0 + 8, 975, 1030, 20, r=3, re=3, step=60, dc=s * 50, n_end=2)
            lv.paint(f, sh, WIN)
            rigid['cuerpo'].append(f)
    for x in (878, 950):
        rigid['cuerpo'].append(vh.cyl(sh, c, f'Loco.aro{x}', (x, 1100, 0), (x + 6, 1100, 0), 60, 'Metal', seg=28))
    lamp = vh.cyl(sh, c, 'Loco.farol', (808, 1095, 0), (828, 1095, 0), 16, seg=16)
    lv.paint(lamp, sh, [(840, 1095)])
    rigid['cuerpo'] += [lamp, vh.cyl(sh, c, 'Loco.foco', (804, 1095, 0), (809, 1095, 0), 11, 'Luz', seg=16)]
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Loco.silbato', (965, 1045, 0), (965, 1012, 0), 5, 'Metal', seg=10))
    bx0, by0, bx1, by1 = vh.region_box(sh, [(1070, 1140)])
    num = vh.glyph(sh, c, 'Loco.numero', '1', (bx0 - 4, by0 - 3, bx1 + 4, by1 + 3), -91, -84)
    lv.paint(num, sh, [(1070, 1140)])
    rigid['cuerpo'] += [num, vh.mirror_far(sh, num, (bx0 + bx1) / 2)]
    # quitapiedras: cuña en V delante (el triángulo del dibujo visto de lado)
    cow = vh.mesh(sh, c, 'Loco.quitapiedras', [(812, 1168, -70), (812, 1168, 70), (812, 1212, 70), (812, 1212, -70), (758, 1212, 0)],
                  [(0, 1, 2, 3), (3, 2, 4), (0, 3, 4), (1, 4, 2), (0, 4, 1)], ang=0)
    lv.paint(cow, sh, [(798, 1203)])
    rigid['cuerpo'].append(cow)

    chim = vh.lathe(sh, c, 'Loco.chimenea', 883, 0, [(30, 937), (41, 933), (55, 975), (33, 975), (33, 1046)], seg=24)
    lv.paint(chim, sh, [(883, 1000)])
    rigid['chimenea'] += [chim, vh.cyl(sh, c, 'Loco.hollin', (883, 937, 0), (883, 933, 0), 31, 'Hollin', seg=24)]
    for i, (x, y, r) in enumerate(PUFFS):
        p = vh.ball(sh, c, f'Loco.humo{i}', x, y, 0, r, r, r * 0.85, seg=18)
        lv.paint(p, sh, [(x, y)])
        rigid[f'humo{i}'].append(p)
    rigid['vapor'].append(vh.ball(sh, c, 'Loco.vapor', 965, 990, 0, 20, 24, 18, 'Humo', seg=14))

    wheels(sh, c, rigid, 'Loco', XS, [(x, 1270) for x in XS], pins=True)
    for k, s in enumerate((-1, 1)):
        rigid[f'biela{k}'].append(vh.rbox(sh, c, f'Loco.biela{k}', 864, 1126, WY - RC - 4, WY - RC + 4, 2.5, r=2, re=4,
                                          step=80, dc=s * 96, mat='Metal', n_end=2))

    bones = [('raiz', (990, 1285, 0), (990, 1250, 0), None),
             ('cuerpo', (990, 1210, 0), (990, 1100, 0), 'raiz'),
             ('chimenea', (883, 1046, 0), (883, 933, 0), 'cuerpo'),
             ('vapor', (965, 1012, 0), (965, 970, 0), 'cuerpo')]
    bones += [(f'eje{k}', (x, WY, 0), (x, WY, -40), 'raiz') for k, x in enumerate(XS)]
    bones += [(f'biela{k}', (995, WY - RC, s * 96), (1050, WY - RC, s * 96), 'raiz') for k, s in enumerate((-1, 1))]
    bones += [(f'humo{i}', (x, y, 0), (x, y - 30, 0), 'cuerpo') for i, (x, y, r) in enumerate(PUFFS)]
    arm = lv.armature(sh, c, 'Locomotora', bones)
    vh.hang(arm, rigid, 'Loco')

    def rods(clip, revs):
        for k in (0, 1):
            clip.move(f'biela{k}', lambda t: (RC * math.sin(math.radians(wheel_ang(t, revs))), 0,
                                              RC * math.cos(math.radians(wheel_ang(t, revs))) - RC))

    idle = lv.Clip(arm, 'Idle', 48)                            # resopla en su sitio: chucu… chucu…
    wheel_clip(idle, 3, 1)
    rods(idle, 1)
    idle.move('cuerpo', lambda t: (0, 0, chug(t, 4, 1.4)))
    idle.scale('chimenea', lambda t: (1, 1, 1 + 0.04 * abs(math.sin(4 * math.pi * t))))
    idle.scale('vapor', lambda t: (0.01, 0.01, 0.01))
    smoke(idle, 1)
    idle.bake(sh)

    run = lv.Clip(arm, 'Caminar', 24)                          # en marcha: una vuelta de rueda por segundo
    wheel_clip(run, 3, 1)
    rods(run, 1)
    run.move('cuerpo', lambda t: (0, 0, chug(t, 4, 2.2)))
    run.rotate('cuerpo', lambda t: [('Y', wave(t, 0.8, 2))])
    run.scale('chimenea', lambda t: (1, 1, 1 + 0.07 * abs(math.sin(4 * math.pi * t))))
    run.scale('vapor', lambda t: (0.01, 0.01, 0.01))
    smoke(run, 1, 1.2)
    run.bake(sh)

    toot = lv.Clip(arm, 'Accion', 72)                          # ¡Piiii!: chorro de vapor del silbato
    jet = lambda t: lift(t, 0.04, 0.16, 0.55, 0.75)
    toot.scale('vapor', lambda t: (max(0.01, 1.6 * jet(t)), max(0.01, 1.6 * jet(t)), max(0.01, 2.2 * jet(t))))
    toot.move('vapor', lambda t: (8 * jet(t), 0, 45 * jet(t) + 25 * smoothstep(0.5, 0.75, t) * jet(t)))
    toot.scale('chimenea', lambda t: (1 - 0.06 * jet(t), 1 - 0.06 * jet(t), 1 + 0.18 * jet(t) + 0.06 * math.sin(12 * math.pi * t) * jet(t)))
    toot.move('cuerpo', lambda t: (0, 0, 8 * lift(t, 0.02, 0.1, 0.16, 0.26) + chug(t, 8, 1.4)))
    toot.rotate('cuerpo', lambda t: [('Y', -3 * lift(t, 0.02, 0.1, 0.2, 0.3))])
    wheel_clip(toot, 3, 2)
    rods(toot, 2)
    smoke(toot, 3, 1.3)
    toot.bake(sh)
    return c, arm


# =============================================================================
#  VAGÓN 2 (dos pelotas de dos colores)
# =============================================================================
def vagon2(sh):
    c = lv.collection('Vagon2')
    XS = (540, 710)
    rigid = {k: [] for k in ('cuerpo', 'eje0', 'eje1', 'carga0', 'carga1')}
    rigid['cuerpo'] += wagon_body(sh, c, 'Vagon2', 470, 780, [(500, 1090), (750, 1090)], [(625, 1150)], '2')
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Vagon2.enganche', (772, 1180, 0), (818, 1180, 0), 6, 'Metal', seg=10))
    # pelota 1: la costura curva separa arriba / abajo; pelota 2: la raya vertical separa izq. / der.
    b1 = vh.ball(sh, c, 'Vagon2.pelota0', 560, 1008, 0, 52, seg=28)
    seam = lambda x: 990 + 60 * ((x - 512) / 96) * (1 - (x - 512) / 96) if 512 <= x <= 608 else 990

    def s1(i):
        x, y, d = sh.svg(b1.data.vertices[i].co)
        return [(560, 980)] if y < seam(x) else [(560, 1035)]
    lv.paint(b1, sh, s1)
    b2 = vh.ball(sh, c, 'Vagon2.pelota1', 690, 1008, 0, 52, seg=28)
    lv.paint(b2, sh, lambda i: [(665, 1008)] if sh.svg(b2.data.vertices[i].co)[0] < 690 else [(715, 1008)])
    for b in (b1, b2):
        vh.shift(sh, b, dy=26)                                 # medio hundidas dentro del vagón
    rigid['carga0'].append(b1)
    rigid['carga1'].append(b2)
    wheels(sh, c, rigid, 'Vagon2', XS, [(x, 1270) for x in XS])

    bones = [('raiz', (625, 1285, 0), (625, 1250, 0), None),
             ('cuerpo', (625, 1210, 0), (625, 1080, 0), 'raiz'),
             ('carga0', (560, 1034, 0), (560, 982, 0), 'cuerpo'),
             ('carga1', (690, 1034, 0), (690, 982, 0), 'cuerpo')]
    bones += [(f'eje{k}', (x, WY, 0), (x, WY, -40), 'raiz') for k, x in enumerate(XS)]
    arm = lv.armature(sh, c, 'Vagon2', bones)
    vh.hang(arm, rigid, 'Vagon2')
    cargo_clips(arm, sh, 2, 2, ph=0.12, rolls=True)
    return c, arm


# =============================================================================
#  VAGÓN 3 (tres cajas de cuatro colores)
# =============================================================================
def vagon3(sh):
    c = lv.collection('Vagon3')
    XS = (170, 360)
    rigid = {k: [] for k in ('cuerpo', 'eje0', 'eje1', 'carga0', 'carga1', 'carga2')}
    rigid['cuerpo'] += wagon_body(sh, c, 'Vagon3', 100, 430, [(130, 1090), (400, 1090)], [(250, 1170)], '3')
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Vagon3.enganche', (422, 1180, 0), (476, 1180, 0), 6, 'Metal', seg=10))
    for k in range(3):
        x0 = 112 + 102 * k
        cx = x0 + 46
        box = vh.rbox(sh, c, f'Vagon3.caja{k}', x0, x0 + 92, 950, 1060, 42, r=6, re=6, step=10)
        quad = lambda i, box=box, cx=cx: [(cx - 23 if sh.svg(box.data.vertices[i].co)[0] < cx else cx + 23,
                                           977 if sh.svg(box.data.vertices[i].co)[1] < 1005 else 1032)]
        lv.paint(box, sh, quad)
        parts = [box]
        for s in (-1, 1):                                      # listones de madera donde el dibujo tiene la cruz
            parts.append(vh.rbox(sh, c, f'Vagon3.liston{k}v{s}', cx - 3, cx + 3, 952, 1058, 1.5, r=1, re=1, step=60, dc=s * 43, mat='Madera', n_end=2))
            parts.append(vh.rbox(sh, c, f'Vagon3.liston{k}h{s}', x0 + 2, x0 + 90, 1002, 1008, 1.5, r=1, re=1, step=60, dc=s * 43, mat='Madera', n_end=2))
        for o in parts:
            vh.shift(sh, o, dy=22)
        rigid[f'carga{k}'] += parts
    wheels(sh, c, rigid, 'Vagon3', XS, [(x, 1270) for x in XS])

    bones = [('raiz', (265, 1285, 0), (265, 1250, 0), None),
             ('cuerpo', (265, 1210, 0), (265, 1080, 0), 'raiz')]
    bones += [(f'carga{k}', (158 + 102 * k, 1082, 0), (158 + 102 * k, 1000, 0), 'cuerpo') for k in range(3)]
    bones += [(f'eje{k}', (x, WY, 0), (x, WY, -40), 'raiz') for k, x in enumerate(XS)]
    arm = lv.armature(sh, c, 'Vagon3', bones)
    vh.hang(arm, rigid, 'Vagon3')
    cargo_clips(arm, sh, 3, 2, ph=0.24, rolls=False)
    return c, arm


def cargo_clips(arm, sh, n_cargo, n_axles, ph, rolls):
    """Animaciones comunes de los vagones; ph desfasa el traqueteo respecto de la locomotora."""
    idle = lv.Clip(arm, 'Idle', 48)                            # traquetea en su sitio con la locomotora
    wheel_clip(idle, n_axles, 1)
    idle.move('cuerpo', lambda t: (0, 0, chug(t, 4, 1.4, ph)))
    for k in range(n_cargo):
        idle.move(f'carga{k}', lambda t, k=k: (0, 0, chug(t, 4, 2.0, ph + 0.3 + 0.2 * k)))
        idle.rotate(f'carga{k}', lambda t, k=k: [('Y', wave(t, 6 if rolls else 2.5, 2, 0.3 * k))])
    idle.bake(sh)

    run = lv.Clip(arm, 'Caminar', 24)
    wheel_clip(run, n_axles, 1)
    run.move('cuerpo', lambda t: (0, 0, chug(t, 4, 2.2, ph)))
    run.rotate('cuerpo', lambda t: [('Y', wave(t, 0.8, 2, ph))])
    for k in range(n_cargo):
        run.move(f'carga{k}', lambda t, k=k: (0, 0, chug(t, 4, 3.5, ph + 0.3 + 0.2 * k)))
        run.rotate(f'carga{k}', lambda t, k=k: [('Y', (-360 * t) if rolls else wave(t, 4, 4, 0.3 * k))])
    run.bake(sh)

    hop = lv.Clip(arm, 'Accion', 72)                           # la carga salta una tras otra: ¡uno, dos, (tres)!
    starts = [0.08 + 0.22 * k for k in range(n_cargo)]
    for k, a in enumerate(starts):
        h = lambda t, a=a: math.sin(math.pi * min(1.0, max(0.0, (t - a) / 0.24)))
        hop.move(f'carga{k}', lambda t, h=h: (0, 0, 70 * h(t)))
        hop.rotate(f'carga{k}', lambda t, a=a: [('Y', -360 * smoothstep(a, a + 0.24, t))])
        land = lambda t, a=a: lift(t, a + 0.22, a + 0.25, a + 0.27, a + 0.33)
        hop.scale(f'carga{k}', lambda t, land=land: (1 + 0.12 * land(t), 1 + 0.12 * land(t), 1 - 0.2 * land(t)))
    squash = lambda t: sum(lift(t, a + 0.22, a + 0.25, a + 0.27, a + 0.33) for a in starts)
    hop.scale('cuerpo', lambda t: (1 + 0.03 * squash(t), 1 + 0.03 * squash(t), 1 - 0.06 * squash(t)))
    wheel_clip(hop, n_axles, 1)
    hop.bake(sh)


# =============================================================================
#  GLOBOS (cuatro globos atados con un lazo)
# =============================================================================
BALLOONS = [  # (cx, cy, rx, ry, d, semilla, inicio del hilo, control del hilo)
    (180, 420, 70, 85, 35, (180, 440), (180, 512), (230, 620)),
    (300, 370, 70, 85, 50, (320, 400), (300, 462), (300, 600)),
    (420, 430, 70, 85, 25, (420, 450), (420, 522), (380, 620)),
    (290, 530, 62, 74, -55, (290, 540), (290, 610), (300, 660)),
]
TIE = (300, 720)


def globos(sh):
    c = lv.collection('Globos')
    rigid = {'raiz': []}
    for k, (cx, cy, rx, ry, d, seed, s0, ctrl) in enumerate(BALLOONS):
        prof = []
        for i in range(15):
            f = math.pi * i / 14
            prof.append((rx * math.sin(f) * (1 - 0.16 * max(0.0, -math.cos(f))), cy - ry * math.cos(f)))
        b = vh.lathe(sh, c, f'Globos.globo{k}', cx, d, prof, seg=28)
        # el brillo dibujado (arco negro arriba a la izquierda) no se copia: el color se lee
        # en la mitad de abajo a la derecha del globo, encogida
        vh.paint_at(b, sh, [seed], lambda x, y, dd, cx=cx, cy=cy, rx=rx, ry=ry: (
            cx + 0.2 * rx + 0.45 * (x - cx), cy + 0.2 * ry + 0.45 * (y - cy)))
        knot = vh.cyl(sh, c, f'Globos.nudo{k}', (cx, cy + ry - 3, d), (cx, cy + ry + 13, d), 4, seg=12, r2=8)
        lv.paint(knot, sh, [seed])
        pts = lv.qbez(s0, ctrl, TIE, 10)
        string = lv.solid(sh, c, f'Globos.hilo{k}', 'tube', 'Cuerda',
                          pts=[(x, y, d * (1 - i / (len(pts) - 1))) for i, (x, y) in enumerate(pts)], r=2)
        rigid[f'globo{k}'] = [b, knot, string]
    bow = vh.slab(sh, c, 'Globos.lazo', [(300, 718), (268, 741), (300, 747), (332, 741)], -7, 7, bevel=2)
    lv.paint(bow, sh, [(300, 733)])
    tie = vh.ball(sh, c, 'Globos.atadura', 300, 724, 0, 7, seg=12)
    lv.paint(tie, sh, [(300, 733)])
    rigid['raiz'] += [bow, tie]

    bones = [('raiz', (300, 747, 0), (300, 720, 0), None)]
    bones += [(f'globo{k}', (*TIE, 0), (cx, cy, d), 'raiz') for k, (cx, cy, rx, ry, d, *_) in enumerate(BALLOONS)]
    arm = lv.armature(sh, c, 'Globos', bones)
    vh.hang(arm, rigid, 'Globos')

    idle = lv.Clip(arm, 'Idle', 96)                            # se mecen con la brisa, cada uno a su ritmo
    idle.move('raiz', lambda t: (0, 0, wave(t, 3, 1)))
    for k in range(4):
        idle.rotate(f'globo{k}', lambda t, k=k: [('Y', wave(t, 4, 1, 0.23 * k)), ('X', wave(t, 3, 2, 0.17 * k))])
    idle.bake(sh)

    fly = lv.Clip(arm, 'Caminar', 48)                          # al volar se inclinan hacia atrás (frente = −X)
    fly.move('raiz', lambda t: (0, 0, wave(t, 4, 2)))
    for k in range(4):
        fly.rotate(f'globo{k}', lambda t, k=k: [('Y', 7 + wave(t, 4, 2, 0.2 * k)), ('X', wave(t, 4, 1, 0.25 * k))])
    fly.bake(sh)

    bounce = lv.Clip(arm, 'Accion', 72)                        # rebotan uno detrás de otro: ¡uno, dos, tres, cuatro!
    for k in range(4):
        a = 0.06 + 0.18 * k
        h = lambda t, a=a: math.sin(math.pi * min(1.0, max(0.0, (t - a) / 0.22)))
        bounce.scale(f'globo{k}', lambda t, h=h: (1 - 0.05 * h(t), 1 - 0.05 * h(t), 1 + 0.16 * h(t)))
        bounce.rotate(f'globo{k}', lambda t, h=h, k=k: [('Y', (8 if k % 2 else -8) * h(t)), ('X', wave(t, 3, 2, 0.2 * k))])
    bounce.move('raiz', lambda t: (0, 0, 6 * lift(t, 0.0, 0.1, 0.8, 1.0)))
    bounce.bake(sh)
    return c, arm


def main():
    lv.reset_scene()
    materials()
    sh = lv.Sheet('tren-numeros')
    built = {name: fn(sh) for name, fn in (('locomotora', locomotora), ('vagon2', vagon2), ('vagon3', vagon3), ('globos', globos))}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'tren.blend'))
    for name, (coll, arm) in built.items():
        lv.export(coll, arm, os.path.join(OUT, f'{name}.glb'))


main()
