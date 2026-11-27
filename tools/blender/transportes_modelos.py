"""
=============================================================================
 LÁMINA VIVA · «Medios de transporte»: avión, bus y barco con esqueleto
-----------------------------------------------------------------------------
 Medidas tomadas de assets/ilustraciones/transportes.svg (px del SVG; el barco
 lleva translate(0 110), aquí ya sumado). Los tres están dibujados mirando a la
 DERECHA (frente = +X): en la lámina llevan "facing": "right".

 Cada vehículo tiene piezas rígidas colgadas de huesos (ruedas, puertas,
 limpiaparabrisas, turbinas, velas, bandera, humo) y tres animaciones:
   Idle     motor encendido (vibra, humito, turbinas lentas, oleaje suave)
   Caminar  en marcha (ruedas que giran, turbinas rápidas, cabeceo, olas)
   Accion   su gesto: el avión da una voltereta, el bus pita y abre puertas,
            el barco toca la bocina y se balancea fuerte

 Uso:  blender --background --factory-startup --python tools/blender/transportes_modelos.py
 Sale: assets/models/transportes/{avion,bus,barco}.glb + transportes.blend (editable)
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

OUT = os.path.join(lv.ROOT, 'assets', 'models', 'transportes')


def materials():
    lv.material('Caucho', (0.035, 0.035, 0.04, 1), 0.85)
    lv.material('Metal', (0.62, 0.64, 0.68, 1), 0.3, 0.85)
    lv.material('Aspas', (0.25, 0.26, 0.3, 1), 0.35, 0.8)
    lv.material('Vidrio', (0.12, 0.2, 0.3, 1), 0.06)
    lv.material('Humo', (0.9, 0.9, 0.93, 1), 0.95)
    lv.material('Luz', (1.0, 0.96, 0.75, 1), 0.15)
    lv.material('LuzRoja', (0.85, 0.06, 0.05, 1), 0.2)
    lv.material('Madera', (0.42, 0.26, 0.13, 1), 0.7)


def puff(t, i, n=3, cycles=1, dx=-50.0, dz=35.0, big=1.3):
    """Bocanada de humo i de n: sale pequeña, crece mientras se aleja y desaparece."""
    u = (t * cycles + i / n) % 1.0
    s = max(0.01, big * math.sin(math.pi * u) ** 0.8)
    return (dx * u, 0, dz * u + 0.4 * dz * u * u), (s, s, s)


def puffs(clip, names, **k):
    for i, b in enumerate(names):
        clip.move(b, lambda t, i=i: puff(t, i, len(names), **k)[0])
        clip.scale(b, lambda t, i=i: puff(t, i, len(names), **k)[1])


# =============================================================================
#  AVIÓN (mira a la derecha: morro en x = 940)
# =============================================================================
def fus_h(x):
    """Media altura del fuselaje según el contorno del dibujo (curvas q del path)."""
    if x <= 300 or x >= 940:
        return 0.0
    if x < 385:                                    # cola redondeada: q0-55 85-55
        t = math.sqrt((x - 300) / 85)
        return 110 * t - 55 * t * t
    if x <= 815:
        return 55.0
    lo, hi = 0.0, 1.0                              # morro: q95 0 125 55 → x(t) = 815 + 190t − 65t²
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if 815 + 190 * m - 65 * m * m < x else (lo, m)
    return 55 * (1 - lo * lo)


def avion(sh):
    c = lv.collection('Avion')
    YC = 420
    SEED_F = [(500, 392), (500, 462)]                       # fuselaje (la raya no cierra la zona)
    SEED_FIN = [(345, 300)]
    SEED_ALA = {0: [(600, 540)], 1: [(640, 330)]}           # ala de abajo (cerca) y de arriba (lejos)
    N = 28

    def ring(x):
        h = fus_h(x)
        return [(YC + dy, dd) for dd, dy in (vh.rr_point(0.92 * h, h, 0.92 * h, k / N) for k in range(N))]
    xs = [300 + 85 * (i / 7) ** 2 for i in range(7)] + list(range(385, 815, 16))
    xs += [815 + 190 * t - 65 * t * t for t in (i / 10 for i in range(11))]
    body = vh.loft(sh, c, 'Avion.fuselaje', xs, ring)
    # color de la franja limpia bajo la raya (sin ventanas ni el ala de arriba que tapa el fuselaje)
    vh.paint_at(body, sh, SEED_F, lambda x, y, d: (min(max(x, 330), 900), 462))

    canopy = vh.ball(sh, c, 'Avion.cabina', 884, 398, 0, 36, 20, 0.92 * fus_h(884) + 3, rot=22)
    lv.paint(canopy, sh, [(900, 405)])
    parts_body = [body, canopy]
    for x in (520, 590, 660, 730):
        hd = 0.92 * 55
        for s in (-1, 1):
            w = vh.cyl(sh, c, f'Avion.ventana{x}{s}', (x, 415, s * (hd + 3)), (x, 415, s * (hd - 6)), 14, seg=16)
            lv.paint(w, sh, [(x, 415)])
            parts_body.append(w)
    fin = vh.slab(sh, c, 'Avion.aleta', [(338, 400), (290, 255), (354, 255), (448, 400)], -7, 7, bevel=3)
    lv.paint(fin, sh, SEED_FIN)
    parts_body.append(fin)
    for s, pts in ((-1, [(316, 412), (392, 412), (350, 478), (308, 478)]), (1, [(316, 418), (392, 418), (350, 352), (308, 352)])):
        st = vh.slab(sh, c, f'Avion.estabilizador{s}', pts, -4, 4, bevel=2)
        lv.paint(st, sh, SEED_FIN)
        vh.rot_about(sh, st, 0, 415, 0, 'X', -90)
        parts_body.append(st)

    # Alas: se pintan tal como están dibujadas (planas, de frente) y luego se giran a horizontal
    wings, engines, fans = {}, {}, {}
    # (más largas que en el dibujo, donde se ven en perspectiva: envergadura de avión de verdad)
    for i, (s, pts, deg) in enumerate(((-1, [(563, 430), (696, 430), (612, 690), (548, 690)], -95),
                                       (1, [(563, 430), (696, 430), (612, 170), (548, 170)], -85))):
        w = vh.slab(sh, c, f'Avion.ala{i}', pts, -6, 6, bevel=2)
        lv.paint(w, sh, SEED_ALA[i])
        vh.rot_about(sh, w, 0, 430, 0, 'X', deg)
        wings[i] = w
        D = s * 88
        prof = {575: 8, 590: 13, 615: 16, 680: 16, 690: 15}
        e = vh.loft(sh, c, f'Avion.motor{i}', list(prof), lambda x, prof=prof, D=D: [
            (444 + dy, D + dd) for dd, dy in (vh.rr_point(prof[x], prof[x], prof[x], k / 16) for k in range(16))])
        lv.paint(e, sh, SEED_ALA[i])
        engines[i] = e
        hole = vh.cyl(sh, c, f'Avion.toma{i}', (686, 444, D), (691, 444, D), 13.5, 'Caucho', seg=16)
        spin = vh.cyl(sh, c, f'Avion.cono{i}', (688, 444, D), (704, 444, D), 6, 'Metal', seg=12, r2=1)
        blades = vh.spokes(sh, c, f'Avion.aspas{i}', 690, 444, D, 3, 13, n=5, w=5, t=2, mat='Aspas')
        vh.rot_about(sh, blades, 690, 444, D, 'Z', 90)          # del plano XZ al disco de la turbina (YZ)
        fans[i] = [spin, blades]
        engines[i] = [e, hole]

    bones = [('raiz', (620, 475, 0), (620, 420, 0), None),
             ('cuerpo', (620, 420, 0), (880, 420, 0), 'raiz'),
             ('ala0', (630, 430, -20), (600, 430, -180), 'cuerpo'),
             ('ala1', (630, 430, 20), (600, 430, 180), 'cuerpo'),
             ('turbina0', (690, 444, -88), (720, 444, -88), 'ala0'),
             ('turbina1', (690, 444, 88), (720, 444, 88), 'ala1')]
    arm = lv.armature(sh, c, 'Avion', bones)
    vh.hang(arm, {'cuerpo': parts_body, 'ala0': [wings[0], *engines[0]], 'ala1': [wings[1], *engines[1]],
                  'turbina0': fans[0], 'turbina1': fans[1]}, 'Avion')

    # ---------------- animaciones (frente = +X) ----------------
    idle = lv.Clip(arm, 'Idle', 48)                            # planea suave, turbinas al ralentí
    idle.move('raiz', lambda t: (0, 0, wave(t, 4, 1)))
    idle.rotate('cuerpo', lambda t: [('X', wave(t, 3, 1, 0.2)), ('Y', wave(t, 1.5, 1, 0.45))])
    idle.rotate('ala0', lambda t: [('X', wave(t, 1.5, 2))]).rotate('ala1', lambda t: [('X', wave(t, -1.5, 2))])
    for i in (0, 1):
        idle.rotate(f'turbina{i}', lambda t: [('X', 360 * t)])
    idle.bake(sh)

    fly = lv.Clip(arm, 'Caminar', 24)                          # vuela: turbinas a tope, alabeo y cabeceo
    fly.move('raiz', lambda t: (0, 0, wave(t, 3, 2)))
    fly.rotate('cuerpo', lambda t: [('X', wave(t, 5, 1)), ('Y', -4 + wave(t, 1.5, 2, 0.25))])
    fly.rotate('ala0', lambda t: [('X', wave(t, 2.5, 2))]).rotate('ala1', lambda t: [('X', wave(t, -2.5, 2))])
    for i in (0, 1):
        fly.rotate(f'turbina{i}', lambda t: [('X', 720 * t)])
    fly.bake(sh)

    roll = lv.Clip(arm, 'Accion', 66)                          # ¡voltereta! y saluda moviendo las alas
    up = lambda t: lift(t, 0.05, 0.3, 0.7, 0.95)
    roll.move('raiz', lambda t: (0, 0, 28 * up(t)))
    roll.rotate('cuerpo', lambda t: [('X', 360 * smoothstep(0.15, 0.7, t)), ('Y', -10 * up(t))])
    flap = lambda t: wave(t, 14, 5) * lift(t, 0.72, 0.78, 0.94, 1.0)
    roll.rotate('ala0', lambda t: [('X', flap(t))]).rotate('ala1', lambda t: [('X', flap(t))])
    for i in (0, 1):
        roll.rotate(f'turbina{i}', lambda t: [('X', 1080 * t)])
    roll.bake(sh)
    return c, arm


# =============================================================================
#  BUS (mira a la derecha: frente en x = 940)
# =============================================================================
def bus(sh):
    c = lv.collection('Bus')
    HD = 100
    BODY = [(600, 945), (600, 1030)]
    WHEELS = (420, 800)
    rigid = {'cuerpo': [], 'raiz': [], 'eje0': [], 'eje1': [], 'puerta0': [], 'puerta1': [],
             'limpia0': [], 'limpia1': [], 'humo0': [], 'humo1': [], 'humo2': []}

    body = vh.rbox(sh, c, 'Bus.carroceria', 300, 940, 820, 1050, HD, r=16, re=40, step=16)
    # color de la franja de arriba (sobre las ventanas): sin contornos de ventanas, raya, puerta ni ruedas
    vh.paint_at(body, sh, BODY, lambda x, y, d: (min(max(x, 322), 918), 835))
    roof = vh.rbox(sh, c, 'Bus.techo', 560, 720, 806, 826, 55, r=6, re=8, step=20)
    lv.paint(roof, sh, BODY)
    rigid['cuerpo'] += [body, roof]
    for s in (-1, 1):                                          # ventanas a los dos lados
        for x0 in (340, 450, 560, 670):
            w = vh.rbox(sh, c, f'Bus.ventana{x0}{s}', x0 + 4, x0 + 91, 854, 926, 4, r=3, re=8, step=40, dc=s * (HD - 1), n_end=2)
            lv.paint(w, sh, [(x0 + 47, 890)])
            rigid['cuerpo'].append(w)
        for k, (x0, x1, seed) in enumerate(((794, 848, (820, 930)), (852, 906, (880, 930)))):
            dp = vh.rbox(sh, c, f'Bus.puerta{k}{s}', x0, x1, 854, 1006, 4, r=3, re=6, step=40, dc=s * (HD - 1), n_end=2)
            lv.paint(dp, sh, [seed])
            rigid[f'puerta{k}' if s < 0 else 'cuerpo'].append(dp)       # la puerta de este lado se abre
        for y in (1018,):
            hl = vh.cyl(sh, c, f'Bus.faro{s}', (934, y, s * 68), (947, y, s * 68), 13, seg=16)
            lv.paint(hl, sh, [(920, 1020)])
            lens = vh.cyl(sh, c, f'Bus.foco{s}', (946, y, s * 68), (949, y, s * 68), 9, 'Luz', seg=16)
            tl = vh.cyl(sh, c, f'Bus.piloto{s}', (306, y, s * 70), (293, y, s * 70), 11, 'LuzRoja', seg=16)
            rigid['cuerpo'] += [hl, lens, tl]
        arm_m = vh.cyl(sh, c, f'Bus.brazo{s}', (928, 870, s * 96), (950, 872, s * 118), 3, 'Caucho', seg=8)
        mirror = vh.ball(sh, c, f'Bus.espejo{s}', 952, 888, s * 120, 6, 14, 5, 'Caucho', seg=12)
        rigid['cuerpo'] += [arm_m, mirror]
    rigid['cuerpo'].append(vh.rbox(sh, c, 'Bus.parabrisas', 933, 946, 862, 950, 64, r=4, re=4, step=20, mat='Vidrio'))
    rigid['cuerpo'].append(vh.rbox(sh, c, 'Bus.luneta', 294, 307, 866, 936, 60, r=4, re=4, step=20, mat='Vidrio'))
    rigid['cuerpo'].append(vh.rbox(sh, c, 'Bus.parachoques', 936, 953, 1026, 1052, 96, r=5, re=5, step=20, mat='Caucho'))
    rigid['cuerpo'].append(vh.rbox(sh, c, 'Bus.parachoques.atras', 287, 304, 1026, 1052, 96, r=5, re=5, step=20, mat='Caucho'))
    for k, s in enumerate((-1, 1)):
        rigid[f'limpia{k}'].append(vh.cyl(sh, c, f'Bus.limpia{k}', (948, 946, s * 30), (948, 874, s * 30 - 18), 2.5, 'Caucho', seg=6))
    rigid['raiz'].append(vh.cyl(sh, c, 'Bus.escape', (312, 1050, -60), (290, 1050, -60), 7, 'Metal', seg=12))
    for k in range(3):
        rigid[f'humo{k}'].append(vh.ball(sh, c, f'Bus.humo{k}', 282, 1048, -60, 12, mat='Humo', seg=12))

    # Ruedas: llanta de goma, cara pintada por el niño, buje y tuercas (se ven girar)
    for k, x in enumerate(WHEELS):
        for s in (-1, 1):
            d0, d1 = s * 84, s * 112
            tire = vh.cyl(sh, c, f'Bus.llanta{k}{s}', (x, 1060, d0), (x, 1060, d1), 56, 'Caucho', seg=28)
            face = vh.cyl(sh, c, f'Bus.rueda{k}{s}', (x, 1060, d0 - s * 2), (x, 1060, d1 + s * 2), 44, seg=28)
            lv.paint(face, sh, [(x, 1100)])
            hub = vh.cyl(sh, c, f'Bus.buje{k}{s}', (x, 1060, d0), (x, 1060, d1 + s * 6), 17, 'Metal', seg=16)
            rigid[f'eje{k}'] += [tire, face, hub]
            for j in range(5):
                a = 2 * math.pi * j / 5
                bx, by = x + 27 * math.cos(a), 1060 + 27 * math.sin(a)
                rigid[f'eje{k}'].append(vh.cyl(sh, c, f'Bus.tuerca{k}{s}{j}', (bx, by, d1), (bx, by, d1 + s * 5), 4, 'Metal', seg=6))

    bones = [('raiz', (620, 1116, 0), (620, 1080, 0), None),
             ('cuerpo', (620, 1050, 0), (620, 900, 0), 'raiz'),
             ('eje0', (420, 1060, 0), (420, 1060, -60), 'raiz'),
             ('eje1', (800, 1060, 0), (800, 1060, -60), 'raiz'),
             ('puerta0', (794, 1006, -HD), (794, 854, -HD), 'cuerpo'),
             ('puerta1', (906, 1006, -HD), (906, 854, -HD), 'cuerpo'),
             ('limpia0', (948, 946, -30), (948, 874, -48), 'cuerpo'),
             ('limpia1', (948, 946, 30), (948, 874, 12), 'cuerpo')]
    bones += [(f'humo{k}', (282, 1048, -60), (262, 1048, -60), 'raiz') for k in range(3)]
    arm = lv.armature(sh, c, 'Bus', bones)
    vh.hang(arm, rigid, 'Bus')
    HUMO = ['humo0', 'humo1', 'humo2']

    idle = lv.Clip(arm, 'Idle', 48)                            # motor en marcha: tiembla y echa humito
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 0.9, 8)))
    idle.rotate('cuerpo', lambda t: [('X', wave(t, 0.5, 4))])
    puffs(idle, HUMO, cycles=2, dx=-35, dz=28, big=1.0)
    idle.bake(sh)

    drive = lv.Clip(arm, 'Caminar', 48)                        # rueda: una vuelta cada 2 s (≈ 0.1 hoja/s)
    for k in (0, 1):
        drive.rotate(f'eje{k}', lambda t: [('Y', 360 * t)])
    drive.move('cuerpo', lambda t: (0, 0, 1.6 * abs(math.sin(4 * math.pi * t))))
    drive.rotate('cuerpo', lambda t: [('Y', wave(t, 0.9, 2)), ('X', wave(t, 0.6, 4))])
    puffs(drive, HUMO, cycles=3, dx=-80, dz=25, big=1.2)
    drive.bake(sh)

    honk = lv.Clip(arm, 'Accion', 72)                          # ¡pi-pííí!: se encoge, salta, abre puertas, limpia
    sq = lambda t: lift(t, 0.04, 0.1, 0.14, 0.2) + lift(t, 0.24, 0.3, 0.42, 0.5)
    honk.scale('cuerpo', lambda t: (1 + 0.04 * sq(t), 1 + 0.04 * sq(t), 1 - 0.09 * sq(t)))
    honk.move('cuerpo', lambda t: (0, 0, 7 * lift(t, 0.5, 0.56, 0.6, 0.68)))
    door = lambda t: lift(t, 0.3, 0.42, 0.78, 0.9)
    honk.rotate('puerta0', lambda t: [('Z', -75 * door(t))]).rotate('puerta1', lambda t: [('Z', 75 * door(t))])
    wipe = lambda t: 38 * (0.5 - 0.5 * math.cos(2 * math.pi * 3 * t)) * lift(t, 0.05, 0.1, 0.9, 0.98)
    honk.rotate('limpia0', lambda t: [('X', -wipe(t))]).rotate('limpia1', lambda t: [('X', -wipe(t))])
    puffs(honk, HUMO, cycles=4, dx=-60, dz=40, big=1.5)
    honk.bake(sh)
    return c, arm


# =============================================================================
#  BARCO (mira a la derecha: proa en x = 920; translate(0 110) ya sumado)
# =============================================================================
def hull_top(x):
    return 1510 - 12 * smoothstep(760, 920, x)                # la proa se levanta un poco


def hull_bot(x):
    if x < 405:
        return 1510 + 125 * (x - 320) / 85
    if x > 835:
        return 1510 + 125 * (920 - x) / 85
    return 1635


def hull_hd(x):
    if x < 600:                                                # popa ancha (espejo)
        return 72 + 36 * (1 - ((600 - x) / 280) ** 2)
    return 108 * math.sqrt(max(0.0, 1 - ((x - 600) / 320) ** 2))   # proa afilada


def hull_ring(x):
    T, H, hd = hull_top(x), max(0.0, hull_bot(x) - hull_top(x)), hull_hd(x)
    pts = []
    for k in range(17):                                        # costado cerca → quilla → costado lejos
        f = math.pi * k / 16
        pts.append((T + H * math.sin(f) ** 0.55, -hd * math.cos(f)))
    pts += [(T, hd - 2 * hd * k / 8) for k in range(1, 8)]     # cubierta
    return pts


def hull_side_d(x, y):
    """Profundidad del costado del casco en (x, y): para pegar los ojos de buey."""
    T, H, hd = hull_top(x), hull_bot(x) - hull_top(x), hull_hd(x)
    s = min(1.0, max(0.0, (y - T) / H)) ** (1 / 0.55)
    return hd * math.cos(math.asin(min(1.0, s)))


def barco(sh):
    c = lv.collection('Barco')
    HULL = [(620, 1530), (620, 1610)]
    rigid = {k: [] for k in ('casco', 'cabina', 'mastil', 'vela0', 'vela1', 'bandera')}

    xs = [320 + 600 * (i / 44) for i in range(45)]
    hull = vh.loft(sh, c, 'Barco.casco', xs, hull_ring, ang=50)
    lv.paint(hull, sh, HULL)
    rigid['casco'].append(hull)
    for x in (440, 520, 600, 680, 760):
        d = hull_side_d(x, 1565)
        for s in (-1, 1):
            p = vh.cyl(sh, c, f'Barco.ojo{x}{s}', (x, 1565, s * (d + 4)), (x, 1565, s * (d - 6)), 11, seg=16)
            lv.paint(p, sh, [(x, 1565)])
            rigid['casco'].append(p)
    cab = vh.rbox(sh, c, 'Barco.cabina', 460, 610, 1440, 1516, 56, r=10, re=12, step=12)
    lv.paint(cab, sh, [(535, 1455), (590, 1495)])
    rigid['cabina'].append(cab)
    for x in (500, 570):
        for s in (-1, 1):
            w = vh.cyl(sh, c, f'Barco.ventana{x}{s}', (x, 1475, s * 59), (x, 1475, s * 50), 13, seg=16)
            lv.paint(w, sh, [(x, 1475)])
            rigid['cabina'].append(w)
    rigid['mastil'].append(vh.cyl(sh, c, 'Barco.mastil', (640, 1512, 0), (640, 1203, 0), 6, 'Madera', seg=12))
    rigid['mastil'].append(vh.cyl(sh, c, 'Barco.botavara', (512, 1410, 0), (802, 1410, 0), 4, 'Madera', seg=8))
    v0 = vh.sail(sh, c, 'Barco.vela0', [(648, 1232), (798, 1404), (648, 1404)], billow=16)
    lv.paint(v0, sh, [(690, 1380)])
    v1 = vh.sail(sh, c, 'Barco.vela1', [(632, 1242), (512, 1404), (632, 1404)], billow=14)
    lv.paint(v1, sh, [(600, 1380)])
    rigid['vela0'].append(v0)
    rigid['vela1'].append(v1)
    flag = vh.sail(sh, c, 'Barco.bandera', [(644, 1211), (702, 1228), (644, 1245)], billow=5, thick=2, n=5)
    lv.paint(flag, sh, [(655, 1228)])
    rigid['bandera'].append(flag)

    bones = [('raiz', (620, 1635, 0), (620, 1600, 0), None),
             ('casco', (620, 1560, 0), (800, 1560, 0), 'raiz'),
             ('cabina', (535, 1514, 0), (535, 1440, 0), 'casco'),
             ('mastil', (640, 1510, 0), (640, 1240, 0), 'casco'),
             ('vela0', (640, 1404, 0), (640, 1250, 0), 'mastil'),
             ('vela1', (640, 1404, 0), (640, 1250, 0), 'mastil'),
             ('bandera', (642, 1228, 0), (700, 1228, 0), 'mastil')]
    arm = lv.armature(sh, c, 'Barco', bones)
    vh.hang(arm, rigid, 'Barco')

    idle = lv.Clip(arm, 'Idle', 72)                            # se mece en el agua
    idle.move('raiz', lambda t: (0, 0, wave(t, 2.5, 2)))
    idle.rotate('casco', lambda t: [('X', wave(t, 3.5, 1)), ('Y', wave(t, 1.8, 1, 0.25))])
    idle.rotate('bandera', lambda t: [('Z', wave(t, 16, 3))])
    idle.rotate('vela0', lambda t: [('Z', wave(t, 4, 1, 0.1))]).rotate('vela1', lambda t: [('Z', wave(t, 4, 1, 0.1))])
    idle.bake(sh)

    sailc = lv.Clip(arm, 'Caminar', 48)                        # navega: cabecea sobre las olas, la bandera ondea
    sailc.move('raiz', lambda t: (0, 0, 4 * math.cos(4 * math.pi * t)))
    sailc.rotate('casco', lambda t: [('Y', wave(t, 5, 2, 0.25)), ('X', wave(t, 3, 1))])
    sailc.rotate('bandera', lambda t: [('Z', wave(t, 24, 6))])
    sailc.rotate('vela0', lambda t: [('Z', 10 + wave(t, 3, 2))]).rotate('vela1', lambda t: [('Z', 10 + wave(t, 3, 2))])
    sailc.bake(sh)

    horn = lv.Clip(arm, 'Accion', 72)                          # ¡Tuuu tuuu!: bocina y gran balanceo
    toot = lambda t: lift(t, 0.03, 0.1, 0.18, 0.24) + lift(t, 0.3, 0.37, 0.48, 0.55)
    horn.scale('cabina', lambda t: (1 - 0.05 * toot(t), 1 - 0.05 * toot(t), 1 + 0.14 * toot(t)))
    rock = lambda t: 15 * math.sin(2 * math.pi * 2 * t) * (1 - smoothstep(0.5, 1.0, t)) * smoothstep(0.0, 0.1, t)
    horn.rotate('casco', lambda t: [('X', rock(t)), ('Y', 0.3 * rock(t + 0.1))])
    horn.move('raiz', lambda t: (0, 0, 6 * lift(t, 0.1, 0.25, 0.4, 0.6)))
    horn.rotate('bandera', lambda t: [('Z', wave(t, 30, 8))])
    horn.rotate('mastil', lambda t: [('X', -0.3 * rock(t - 0.06))])
    horn.bake(sh)
    return c, arm


def main():
    lv.reset_scene()
    materials()
    sh = lv.Sheet('transportes')
    built = {name: fn(sh) for name, fn in (('avion', avion), ('bus', bus), ('barco', barco))}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'transportes.blend'))
    for name, (coll, arm) in built.items():
        lv.export(coll, arm, os.path.join(OUT, f'{name}.glb'))


main()
