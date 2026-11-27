"""
=============================================================================
 LÁMINA VIVA · «Mi comunidad»: casa, escuela, árbol, carro, semáforo,
               hospital y tienda con volumen, esqueleto y animaciones
-----------------------------------------------------------------------------
 La lámina se dibuja por código (js/experiences/comunidad/sheet.js): no hay
 SVG. Para usar las ayudas de lv_blender.py y lv_vehiculos.py se toma como
 "px del SVG" la coordenada de hoja × 1240 (S = 1/1240, sin desplazamiento):
   el vértice del techo de la casa [0.27, 0.355] → (334.8, 440.2).
 Blender X = x de la hoja · Blender Z = −y · −Y = hacia el alumno (la fachada
 dibujada es la cara de delante del modelo).

 Cada lugar tiene piezas rígidas colgadas de huesos y tres animaciones:
   Idle     vida tranquila (respira, humo, reloj, bandera, luces del semáforo…)
   Caminar  rebote suave (el carro: ruedas que giran)
   Accion   su gesto (puerta que se abre, campana, la cruz que late, toldo…)

 Uso:  blender --background --factory-startup --python tools/blender/comunidad_modelos.py
 Sale: assets/models/comunidad/{casa,escuela,arbol,carro,semaforo,hospital,tienda}.glb
       + comunidad.blend (editable)
=============================================================================
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import lv_blender as lv  # noqa: E402
import lv_vehiculos as vh  # noqa: E402
from lv_blender import lift, smoothstep, wave  # noqa: E402

OUT = os.path.join(lv.ROOT, 'assets', 'models', 'comunidad')
K = 1240                                     # px por unidad de hoja
CL = lv.COLORABLE
OFF = 0.01                                   # escala de una luz «apagada» (escondida)


def P(v):
    """Coordenada de hoja → px."""
    return v * K


# =============================================================================
#  MATERIALES
# =============================================================================
def glow(name, rgb, strength=2.5):
    """Material que brilla (luces de ventanas, lámparas del semáforo, faros)."""
    m = lv.material(name, (*rgb, 1), 0.35)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*rgb, 1)
    b.inputs['Emission Strength'].default_value = strength
    return m


def materials():
    lv.material('Caucho', (0.035, 0.035, 0.04, 1), 0.85)
    lv.material('Metal', (0.62, 0.64, 0.68, 1), 0.3, 0.85)
    lv.material('Oscuro', (0.09, 0.09, 0.1, 1), 0.5)                 # visera del semáforo, rejillas
    lv.material('Vidrio', (0.16, 0.24, 0.32, 1), 0.06)
    lv.material('Humo', (0.92, 0.92, 0.95, 1), 0.95)
    lv.material('Marco', (0.95, 0.94, 0.9, 1), 0.55)                # marcos blancos de puertas y ventanas
    lv.material('Piedra', (0.62, 0.6, 0.57, 1), 0.9)
    lv.material('Ladrillo', (0.56, 0.25, 0.17, 1), 0.85)
    lv.material('Interior', (0.07, 0.06, 0.055, 1), 0.9)
    lv.material('Letrero', (0.97, 0.95, 0.88, 1), 0.5)
    lv.material('Letras', (0.08, 0.1, 0.18, 1), 0.4)
    lv.material('Madera', (0.45, 0.28, 0.14, 1), 0.75)
    lv.material('Dorado', (0.85, 0.65, 0.22, 1), 0.3, 0.9)
    lv.material('Fruta', (0.8, 0.08, 0.06, 1), 0.35)
    lv.material('Naranja', (0.95, 0.5, 0.06, 1), 0.45)
    lv.material('Lima', (0.45, 0.75, 0.12, 1), 0.45)
    lv.material('Hoja', (0.18, 0.5, 0.15, 1), 0.6)
    lv.material('LuzRoja', (0.55, 0.04, 0.04, 1), 0.2)
    glow('LuzCalida', (1.0, 0.78, 0.36), 3.0)
    glow('Faro', (1.0, 0.97, 0.82), 2.0)
    glow('FaroOn', (1.0, 0.98, 0.85), 6.0)
    glow('PilotoOn', (1.0, 0.1, 0.05), 1.8)
    glow('LampRoja', (1.0, 0.08, 0.04), 1.8)
    glow('LampAmbar', (1.0, 0.62, 0.03), 1.8)
    glow('LampVerde', (0.1, 1.0, 0.3), 1.8)
    glow('Halo', (1.0, 0.96, 0.92), 4.0)


# =============================================================================
#  AYUDAS: bloques, pintura y piezas de fachada
# =============================================================================
def clampf(v, a, b):
    return min(max(v, a), b)


def bloque(sh, c, name, x0, x1, y0, y1, d0, d1, mat=CL, bev=1.2):
    """Caja recta (px del SVG) con cantos biselados: molduras, peldaños, marcos."""
    v = [(x, y, d) for x in (x0, x1) for y in (y0, y1) for d in (d0, d1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = vh.mesh(sh, c, name, v, f, mat, 0)
    if bev:
        bv = o.modifiers.new('bisel', 'BEVEL')
        bv.width, bv.segments, bv.limit_method = sh.px(bev), 2, 'ANGLE'
        lv.only(o)
        bpy.ops.object.modifier_apply(modifier=bv.name)
        vh.auto(o, 40)
    return o


def paint_box(o, sh, seeds, x0, y0, x1, y1, m=8):
    """Pinta leyendo el color DENTRO de la caja (x0, y0, x1, y1) menos un margen:
    las caras de los lados y de arriba toman el color de una franja limpia de su zona."""
    vh.paint_at(o, sh, seeds, lambda x, y, d: (clampf(x, x0 + m, x1 - m), clampf(y, y0 + m, y1 - m)))
    return o


def pared(sh, c, name, x0, x1, top, bot, hd, seeds, r=4, step=22, dc=0, m=8):
    """Muro de fachada con volumen (caja de aristas redondeadas, malla densa)."""
    o = vh.rbox(sh, c, name, x0, x1, top, bot, hd, r=r, re=r, step=step, dc=dc, n_end=3)
    return paint_box(o, sh, seeds, x0, top, x1, bot, m)


def ventana(sh, c, name, x0, y0, x1, y1, df, seed, cruz=True, sill=True, luz=False, flores=False):
    """Ventana sobre la fachada df (d negativo): vidrio coloreable, marco blanco,
    travesaños, alféizar y (opcional) panel de luz cálida y jardinera con flores.
    Devuelve (piezas fijas, panel de luz o None)."""
    parts = []
    pane = vh.rbox(sh, c, name + '.vidrio', x0 + 1, x1 - 1, y0 + 1, y1 - 1, 1.2, r=1, re=1, step=40, dc=df - 1.2, n_end=2)
    lv.paint(pane, sh, [seed])
    parts.append(pane)
    w, fd = 4.5, df - 5
    for nm, a, b, cc, e in (('arriba', x0 - w, x1 + w, y0 - w, y0 + 1.5), ('abajo', x0 - w, x1 + w, y1 - 1.5, y1 + w),
                            ('izq', x0 - w, x0 + 1.5, y0, y1), ('der', x1 - 1.5, x1 + w, y0, y1)):
        parts.append(bloque(sh, c, f'{name}.marco.{nm}', a, b, cc, e, fd, df + 0.5, 'Marco', 0.8))
    if cruz:
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        parts.append(bloque(sh, c, name + '.trav.v', xm - 1.4, xm + 1.4, y0, y1, df - 3.6, df, 'Marco', 0.5))
        parts.append(bloque(sh, c, name + '.trav.h', x0, x1, ym - 1.4, ym + 1.4, df - 3.6, df, 'Marco', 0.5))
    if sill:
        parts.append(bloque(sh, c, name + '.alfeizar', x0 - 8, x1 + 8, y1 + w - 1, y1 + w + 5, df - 11, df + 0.5, 'Marco', 1.2))
    if flores:
        yb = y1 + w + 5
        parts.append(bloque(sh, c, name + '.jardinera', x0 - 2, x1 + 2, yb, yb + 9, df - 12, df - 1, 'Madera', 1.5))
        tones = ('Fruta', 'Naranja', 'Marco', 'Fruta', 'Naranja')
        n = 6
        for k in range(n):
            x = x0 + 3 + (x1 - x0 - 6) * k / (n - 1)
            parts.append(vh.ball(sh, c, f'{name}.mata{k}', x, yb - 2, df - 7, 5, 4, 4, 'Hoja', seg=10))
            parts.append(vh.ball(sh, c, f'{name}.flor{k}', x + (1.5 if k % 2 else -1.5), yb - 6, df - 9, 2.6, mat=tones[k % 5], seg=8))
    lamp = None
    if luz:
        lamp = vh.rbox(sh, c, name + '.luz', x0 + 2, x1 - 2, y0 + 2, y1 - 2, 0.5, r=0.4, re=0.4, step=60, dc=df - 2.9, n_end=2, mat='LuzCalida')
    return parts, lamp


def puerta(sh, c, name, x0, y0, x1, y1, df, seed, tablas=True, pomo=True):
    """Puerta con marco, hueco oscuro detrás (se ve al abrirla), hoja coloreable con
    tableros y pomo. Devuelve (fijas, hoja móvil, bisagra (x, y, d))."""
    fixed = [bloque(sh, c, name + '.hueco', x0, x1, y0, y1, df - 0.7, df - 0.2, 'Interior', 0)]
    w = 4.5
    fixed.append(bloque(sh, c, name + '.marco.arriba', x0 - w, x1 + w, y0 - w, y0 + 1, df - 5, df + 0.5, 'Marco', 0.8))
    fixed.append(bloque(sh, c, name + '.marco.izq', x0 - w, x0 + 0.5, y0, y1, df - 5, df + 0.5, 'Marco', 0.8))
    fixed.append(bloque(sh, c, name + '.marco.der', x1 - 0.5, x1 + w, y0, y1, df - 5, df + 0.5, 'Marco', 0.8))
    leaf = bloque(sh, c, name + '.hoja', x0 + 0.8, x1 - 0.8, y0 + 0.8, y1, df - 4.2, df - 1, CL, 0.8)
    lv.paint(leaf, sh, [seed])
    moving = [leaf]
    if tablas:
        h = y1 - y0
        for k, (a, b) in enumerate(((0.1, 0.42), (0.55, 0.9))):
            p = bloque(sh, c, f'{name}.tablero{k}', x0 + 6, x1 - 6, y0 + a * h, y0 + b * h, df - 6, df - 3.5, CL, 1.2)
            lv.paint(p, sh, [seed])
            moving.append(p)
    if pomo:
        moving.append(vh.ball(sh, c, name + '.pomo', x1 - 7, y0 + 0.55 * (y1 - y0), df - 7.5, 3, mat='Dorado', seg=12))
    return fixed, moving, (x0 + 1, y1, df - 2.5)


def tejado(sh, c, name, L, A, R, hd, seeds, t=15, over=16, tiles=5):
    """Tejado a dos aguas de verdad: un prisma en «V» invertida (L = alero izquierdo,
    A = cumbrera, R = alero derecho, px del SVG) que sale `over` px por delante y por
    detrás, con hileras de tejas y caballete. Devuelve (piezas, A' = vértice interior)."""
    L, A, R = Vector(L), Vector(A), Vector(R)
    uL, uR = (A - L).normalized(), (R - A).normalized()
    nL, nR = Vector((-uL.y, uL.x)), Vector((-uR.y, uR.x))     # normales hacia dentro de la casa
    Ai = A + t * (nL + nR) / (1 + nL.dot(nR))
    pts = [tuple(L), tuple(A), tuple(R), tuple(R + t * nR), tuple(Ai), tuple(L + t * nL)]
    d0, d1 = -hd - over, hd + over
    slope = lambda x: A.y + abs(x - A.x) * (L.y - A.y) / (A.x - L.x)

    def inside(x, y, d):
        x = clampf(x, L.x + 16, R.x - 16)
        return x, min(max(y, slope(x) + 13), L.y - 4)
    roof = vh.slab(sh, c, name, pts, d0, d1, bevel=2.5)
    vh.paint_at(roof, sh, seeds, inside)
    parts = [roof]
    for side, (P0, n) in enumerate(((L, nL), (R, nR))):
        for k in range(tiles):
            s = 0.1 + 0.8 * k / max(1, tiles - 1)
            p = P0 + (A - P0) * s - n * 1.2
            tl = vh.cyl(sh, c, f'{name}.teja{side}{k}', (p.x, p.y, d0 + 1), (p.x, p.y, d1 - 1), 2.6, seg=8)
            vh.paint_at(tl, sh, seeds, inside)
            parts.append(tl)
    ridge = vh.cyl(sh, c, name + '.caballete', (A.x, A.y + 2, d0 - 1), (A.x, A.y + 2, d1 + 1), 6, seg=12)
    vh.paint_at(ridge, sh, seeds, inside)
    parts.append(ridge)
    return parts, Ai, inside


def hastial(sh, c, name, x0, x1, eave, apex_x, apex_y, hd, seeds, inside):
    """Triángulo de pared bajo el tejado (frontón), del mismo grosor que los muros."""
    o = vh.slab(sh, c, name, [(x0 + 1, eave + 1), (apex_x, apex_y), (x1 - 1, eave + 1)], -hd, hd)
    vh.paint_at(o, sh, seeds, inside)
    return o


def colgar(arm, rigid, prefix):
    """Como vh.hang, pero antes da capa UV a todas las piezas: al unirlas, Blender conserva
    solo las capas UV del primer objeto (si ese no tiene, las zonas pintadas pierden su color)."""
    for objs in rigid.values():
        for o in objs:
            if not o.data.uv_layers:                       # capa a cero: no parte los vértices
                o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', [0.0] * (2 * len(o.data.loops)))
    vh.hang(arm, rigid, prefix)


def puff(t, i, n=3, cycles=1, dx=-30.0, dz=60.0, big=1.3):
    """Bocanada de humo i de n: sale pequeña, crece mientras sube y desaparece."""
    u = (t * cycles + i / n) % 1.0
    s = max(OFF, big * math.sin(math.pi * u) ** 0.8)
    return (dx * u + 6 * math.sin(2 * math.pi * u), 0, dz * u + 0.3 * dz * u * u), (s, s, s)


def puffs(clip, names, **k):
    for i, b in enumerate(names):
        clip.move(b, lambda t, i=i: puff(t, i, len(names), **k)[0])
        clip.scale(b, lambda t, i=i: puff(t, i, len(names), **k)[1])


def hidden(clip, bones):
    """Luces apagadas / hojas escondidas durante todo el clip."""
    for b in bones:
        clip.scale(b, lambda t: (OFF, OFF, OFF))


def onoff(v):
    return OFF + (1 - OFF) * v


def breathe(clip, bone, amp=0.006, cycles=1):
    clip.scale(bone, lambda t: (1 + amp * wave(t, 1, cycles), 1 + amp * wave(t, 1, cycles), 1 + 2 * amp * wave(t, 1, cycles)))


def bounce(clip, bone, h=3.0, cycles=1):
    """Rebote suave de un edificio (la animación Caminar)."""
    b = lambda t: abs(math.sin(2 * math.pi * cycles * t))
    clip.move(bone, lambda t: (0, 0, h * b(t)))
    clip.scale(bone, lambda t: (1 + 0.012 * (1 - b(t)) ** 4, 1 + 0.012 * (1 - b(t)) ** 4, 1 - 0.025 * (1 - b(t)) ** 4 + 0.01 * b(t)))


# =============================================================================
#  CASA (fachada con el frontón hacia el alumno)
# =============================================================================
def casa(sh):
    c = lv.collection('Casa')
    X0, X1, EAVE, BOT, HD = P(0.17), P(0.37), P(0.47), P(0.62), 76
    DF = -HD
    WIN = [(P(0.19), P(0.5), P(0.23), P(0.54)), (P(0.31), P(0.5), P(0.35), P(0.54))]
    DOOR = (P(0.25), P(0.54), P(0.29), BOT)
    SEED = [(222, 735)]
    seeds_wall = SEED + [((a + b) / 2, (cc + e) / 2) for a, cc, b, e in WIN] + [(334.8, 720)]
    rigid = {k: [] for k in ('cuerpo', 'puerta', 'luz0', 'luz1', 'humo0', 'humo1', 'humo2')}

    roof, Ai, inside = tejado(sh, c, 'Casa.tejado', (P(0.15) - 2, EAVE), (P(0.27), P(0.355)), (P(0.39) + 2, EAVE), HD, SEED, t=15, over=16)
    walls = pared(sh, c, 'Casa.muros', X0, X1, EAVE - 2, BOT, HD, seeds_wall)
    gable = hastial(sh, c, 'Casa.fronton', X0, X1, EAVE - 2, P(0.27), Ai.y + 3, HD - 0.5, SEED, inside)
    rigid['cuerpo'] += roof + [walls, gable]
    # zócalo de piedra y peldaño
    rigid['cuerpo'].append(bloque(sh, c, 'Casa.zocalo', X0 - 3, X1 + 3, BOT - 9, BOT, DF - 3, HD + 3, 'Piedra', 1.5))
    rigid['cuerpo'].append(bloque(sh, c, 'Casa.peldano', DOOR[0] - 9, DOOR[2] + 9, BOT - 6, BOT, DF - 18, DF, 'Piedra', 1.5))
    # chimenea de ladrillo con su remate (en la mitad de atrás del tejado)
    rigid['cuerpo'].append(bloque(sh, c, 'Casa.chimenea', 392, 420, 452, 545, 8, 38, 'Ladrillo', 1.5))
    rigid['cuerpo'].append(bloque(sh, c, 'Casa.chimenea.remate', 387, 425, 445, 453, 3, 43, 'Piedra', 1.5))
    rigid['cuerpo'].append(bloque(sh, c, 'Casa.chimenea.boca', 396, 416, 443.5, 446, 12, 34, 'Interior', 0))
    # ventanas con jardinera y luz
    for i, (a, cc, b, e) in enumerate(WIN):
        parts, lamp = ventana(sh, c, f'Casa.ventana{i}', a, cc, b, e, DF, ((a + b) / 2, (cc + e) / 2), luz=True, flores=True)
        rigid['cuerpo'] += parts
        rigid[f'luz{i}'].append(lamp)
    fixed, leaf, hinge = puerta(sh, c, 'Casa.puerta', DOOR[0], DOOR[1], DOOR[2], BOT - 6, DF, (334.8, 720))
    rigid['cuerpo'] += fixed
    rigid['puerta'] += leaf
    # farolito junto a la puerta
    rigid['cuerpo'].append(bloque(sh, c, 'Casa.farol.base', 370, 376, 690, 694, DF - 8, DF, 'Caucho', 0.6))
    rigid['cuerpo'].append(vh.ball(sh, c, 'Casa.farol', 373, 699, DF - 6, 4.5, 6, 4.5, 'Faro', seg=12))
    for k in range(3):
        rigid[f'humo{k}'].append(vh.ball(sh, c, f'Casa.humo{k}', 406, 438, 23, 11, mat='Humo', seg=14))

    bones = [('raiz', (334.8, BOT, 0), (334.8, BOT - 30, 0), None),
             ('cuerpo', (334.8, BOT, 0), (334.8, 600, 0), 'raiz'),
             ('puerta', (hinge[0], BOT - 6, hinge[2]), (hinge[0], DOOR[1], hinge[2]), 'cuerpo')]
    for i, (a, cc, b, e) in enumerate(WIN):
        bones.append((f'luz{i}', ((a + b) / 2, (cc + e) / 2, DF - 3), ((a + b) / 2, cc, DF - 3), 'cuerpo'))
    bones += [(f'humo{k}', (406, 438, 23), (406, 416, 23), 'raiz') for k in range(3)]
    arm = lv.armature(sh, c, 'Casa', bones)
    colgar(arm, rigid, 'Casa')
    HUMO = ['humo0', 'humo1', 'humo2']

    idle = lv.Clip(arm, 'Idle', 72)                             # respira y echa humito
    breathe(idle, 'cuerpo')
    hidden(idle, ['luz0', 'luz1'])
    puffs(idle, HUMO, cycles=1, dx=-28, dz=70, big=1.3)
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 24)                          # rebote suave
    bounce(walk, 'cuerpo')
    hidden(walk, ['luz0', 'luz1'])
    puffs(walk, HUMO, cycles=1, dx=-28, dz=70, big=1.3)
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 72)                            # abre la puerta, enciende las luces y echa mucho humo
    act.rotate('puerta', lambda t: [('Z', -88 * lift(t, 0.08, 0.26, 0.74, 0.92))])
    on = lambda t: onoff(lift(t, 0.14, 0.2, 0.82, 0.88))
    act.scale('luz0', lambda t: (on(t),) * 3).scale('luz1', lambda t: (on(t),) * 3)
    sq = lambda t: lift(t, 0.0, 0.05, 0.06, 0.12)
    act.scale('cuerpo', lambda t: (1 + 0.025 * sq(t), 1 + 0.025 * sq(t), 1 - 0.05 * sq(t)))
    puffs(act, HUMO, cycles=3, dx=-40, dz=90, big=1.8)
    act.bake(sh)
    return c, arm


# =============================================================================
#  ESCUELA (frontón con reloj, bandera en la cumbrera, letrero y campana)
# =============================================================================
def escuela(sh):
    c = lv.collection('Escuela')
    X0, X1, EAVE, BOT, HD = P(0.56), P(0.84), P(0.45), P(0.62), 86
    DF = -HD
    WIN = [(P(0.59), P(0.49), P(0.63), P(0.53)), (P(0.77), P(0.49), P(0.81), P(0.53))]
    DOOR = (P(0.68), P(0.55), P(0.72), BOT)
    CX, CY, CR = 868, 527, 22.3                                  # reloj
    SEED = [(708, 740)]
    SEED_CLOCK = [(858, 538)]
    seeds_wall = SEED + [((a + b) / 2, (cc + e) / 2) for a, cc, b, e in WIN] + [(868, 725)] + SEED_CLOCK
    rigid = {k: [] for k in ('cuerpo', 'puerta', 'minutero', 'horario', 'campana', 'bandera0', 'bandera1', 'bandera2')}

    roof, Ai, inside = tejado(sh, c, 'Escuela.tejado', (P(0.55) - 2, EAVE), (868, 453), (P(0.85) + 2, EAVE), HD, SEED, t=15, over=16, tiles=6)
    walls = pared(sh, c, 'Escuela.muros', X0, X1, EAVE - 2, BOT, HD, seeds_wall)
    gable = hastial(sh, c, 'Escuela.fronton', X0, X1, EAVE - 2, 868, Ai.y + 3, HD - 0.5, SEED + SEED_CLOCK, inside)
    rigid['cuerpo'] += roof + [walls, gable]
    rigid['cuerpo'].append(bloque(sh, c, 'Escuela.zocalo', X0 - 3, X1 + 3, BOT - 10, BOT, DF - 3, HD + 3, 'Piedra', 1.5))
    rigid['cuerpo'].append(bloque(sh, c, 'Escuela.cornisa', X0 - 2, X1 + 2, EAVE + 2, EAVE + 7, DF - 4, HD + 4, 'Marco', 1.2))
    # escalinata
    rigid['cuerpo'].append(bloque(sh, c, 'Escuela.escalon0', DOOR[0] - 16, DOOR[2] + 16, BOT - 6, BOT, DF - 26, DF, 'Piedra', 1.5))
    rigid['cuerpo'].append(bloque(sh, c, 'Escuela.escalon1', DOOR[0] - 10, DOOR[2] + 10, BOT - 12, BOT - 6, DF - 14, DF, 'Piedra', 1.5))
    for i, (a, cc, b, e) in enumerate(WIN):
        parts, _ = ventana(sh, c, f'Escuela.ventana{i}', a, cc, b, e, DF, ((a + b) / 2, (cc + e) / 2))
        rigid['cuerpo'] += parts
    fixed, leaf, hinge = puerta(sh, c, 'Escuela.puerta', DOOR[0], DOOR[1], DOOR[2], BOT - 12, DF, (868, 725))
    rigid['cuerpo'] += fixed
    rigid['puerta'] += leaf
    # letrero «ESCUELA» en relieve
    rigid['cuerpo'].append(bloque(sh, c, 'Escuela.letrero', 816, 921, 628, 655, DF - 3, DF + 0.5, 'Letrero', 1.2))
    rigid['cuerpo'].append(vh.glyph(sh, c, 'Escuela.letras', 'ESCUELA', (824, 635, 913, 648), DF - 5.5, DF - 2.5, 'Letras'))
    # reloj: aro, esfera coloreable, marcas y manecillas
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Escuela.reloj.aro', (CX, CY, DF + 1), (CX, CY, DF - 4), CR + 3.5, 'Marco', seg=32))
    face = vh.cyl(sh, c, 'Escuela.reloj.esfera', (CX, CY, DF - 3), (CX, CY, DF - 5), CR - 1.5, seg=32)
    lv.paint(face, sh, SEED_CLOCK)
    rigid['cuerpo'].append(face)
    for k in range(12):
        a = 2 * math.pi * k / 12
        r0, r1 = (CR - 7, CR - 3) if k % 3 == 0 else (CR - 5, CR - 3)
        p0, p1 = (CX + r0 * math.sin(a), CY - r0 * math.cos(a)), (CX + r1 * math.sin(a), CY - r1 * math.cos(a))
        rigid['cuerpo'].append(vh.cyl(sh, c, f'Escuela.reloj.marca{k}', (*p0, DF - 5.4), (*p1, DF - 5.4), 0.9 if k % 3 else 1.3, 'Letras', seg=6))
    rigid['minutero'].append(vh.slab(sh, c, 'Escuela.minutero', [(CX - 1.5, CY + 3), (CX + 1.5, CY + 3), (CX + 0.6, CY - 17), (CX - 0.6, CY - 17)], DF - 6.4, DF - 5.6, 'Letras'))
    rigid['horario'].append(vh.slab(sh, c, 'Escuela.horario', [(CX - 3, CY - 1.8), (CX + 12, CY - 1), (CX + 12, CY + 1), (CX - 3, CY + 1.8)], DF - 7.4, DF - 6.6, 'Letras'))
    rigid['cuerpo'].append(vh.ball(sh, c, 'Escuela.reloj.eje', CX, CY, DF - 7.8, 2.2, mat='Dorado', seg=10))
    # campana colgada junto a la puerta
    BX, BY, BD = 921, 672, DF - 14
    rigid['cuerpo'].append(bloque(sh, c, 'Escuela.campana.brazo', BX - 2, BX + 2, BY - 5, BY - 1, BD - 2, DF, 'Caucho', 0.6))
    rigid['cuerpo'].append(bloque(sh, c, 'Escuela.campana.placa', BX - 5, BX + 5, BY - 9, BY + 3, DF - 1.5, DF + 0.5, 'Caucho', 0.6))
    rigid['campana'].append(vh.lathe(sh, c, 'Escuela.campana', BX, BD, [(1.5, BY), (5, BY + 1.5), (6.5, BY + 6), (7.5, BY + 13), (10.5, BY + 19), (11, BY + 21)], seg=20, mat='Dorado'))
    rigid['campana'].append(vh.ball(sh, c, 'Escuela.badajo', BX, BY + 21.5, BD, 2.6, mat='Metal', seg=10))
    # asta y bandera (en tres franjas para que ondee)
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Escuela.asta', (868, 470, 0), (868, 361, 0), 3.2, 'Metal', seg=12))
    rigid['cuerpo'].append(vh.ball(sh, c, 'Escuela.asta.bola', 868, 358, 0, 4.8, mat='Dorado', seg=12))
    FX0, FX1, FT, FB, FY = 871.7, 932.5, 365.8, 408.0, 386.9
    yt = lambda x: FT + (x - FX0) * (FY - FT) / (FX1 - FX0)
    yb = lambda x: FB - (x - FX0) * (FB - FY) / (FX1 - FX0)
    flag_in = lambda x, y, d: (clampf(x, FX0 + 4, FX1 - 10), clampf(y, yt(clampf(x, FX0 + 4, FX1 - 10)) + 4, yb(clampf(x, FX0 + 4, FX1 - 10)) - 4))
    cuts = [FX0 - 1, 892, 912, FX1]
    for k in range(3):
        a, b = cuts[k], cuts[k + 1]
        pts = [(a, yt(a)), (b, yt(b)), (b, yb(b)), (a, yb(a))] if k < 2 else [(a, yt(a)), (b, FY), (a, yb(a))]
        f = vh.slab(sh, c, f'Escuela.bandera{k}', pts, -1.4, 1.4)
        vh.paint_at(f, sh, SEED, flag_in)
        rigid[f'bandera{k}'].append(f)

    bones = [('raiz', (868, BOT, 0), (868, BOT - 30, 0), None),
             ('cuerpo', (868, BOT, 0), (868, 560, 0), 'raiz'),
             ('puerta', (hinge[0], BOT - 12, hinge[2]), (hinge[0], DOOR[1], hinge[2]), 'cuerpo'),
             ('minutero', (CX, CY, DF - 6), (CX, CY, DF - 20), 'cuerpo'),
             ('horario', (CX, CY, DF - 7), (CX, CY, DF - 20), 'cuerpo'),
             ('campana', (BX, BY, BD), (BX, BY - 14, BD), 'cuerpo'),
             ('bandera0', (FX0 - 1, FY, 0), (892, FY, 0), 'cuerpo'),
             ('bandera1', (892, FY, 0), (912, FY, 0), 'bandera0'),
             ('bandera2', (912, FY, 0), (FX1, FY, 0), 'bandera1')]
    arm = lv.armature(sh, c, 'Escuela', bones)
    colgar(arm, rigid, 'Escuela')

    def flag(clip, amp, cycles):
        for k in range(3):
            clip.rotate(f'bandera{k}', lambda t, k=k: [('Z', wave(t, amp * (0.6 + 0.3 * k), cycles, -0.12 * k))])

    idle = lv.Clip(arm, 'Idle', 144)                            # el reloj avanza y la bandera ondea
    breathe(idle, 'cuerpo', 0.004, 2)
    idle.rotate('minutero', lambda t: [('Y', 360 * t)])
    flag(idle, 16, 6)
    idle.rotate('campana', lambda t: [('Y', wave(t, 3, 3))])
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 48)
    bounce(walk, 'cuerpo', cycles=2)
    walk.rotate('minutero', lambda t: [('Y', 360 * t)])
    flag(walk, 22, 4)
    walk.rotate('campana', lambda t: [('Y', wave(t, 8, 2))])
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 96)                            # ¡din, don! suena la campana, el reloj da vueltas
    ring = lambda t: 38 * math.sin(2 * math.pi * 7 * t) * smoothstep(0.0, 0.06, t) * (1 - smoothstep(0.6, 0.95, t))
    act.rotate('campana', lambda t: [('Y', ring(t))])
    spin = lambda t: smoothstep(0.05, 0.85, t)
    act.rotate('minutero', lambda t: [('Y', 1080 * spin(t))])
    act.rotate('horario', lambda t: [('Y', 360 * spin(t))])
    act.rotate('puerta', lambda t: [('Z', -85 * lift(t, 0.2, 0.35, 0.75, 0.9))])
    flag(act, 30, 10)
    pulse = lambda t: abs(math.sin(2 * math.pi * 7 * t)) * (1 - smoothstep(0.6, 0.95, t))
    act.scale('cuerpo', lambda t: (1 + 0.008 * pulse(t), 1 + 0.008 * pulse(t), 1 - 0.012 * pulse(t)))
    act.bake(sh)
    return c, arm


# =============================================================================
#  ÁRBOL DEL PARQUE (copa de esferas fundidas, tronco con corteza, frutas)
# =============================================================================
def tronco(sh, c, name, cx, y0, y1, r0, seg=20, rings=22):
    """Tronco con raíces abiertas abajo y estrías de corteza."""
    verts, faces = [], []
    for j in range(rings + 1):
        y = y0 + (y1 - y0) * j / rings
        h = (y0 - y) / (y0 - y1)                                 # 0 abajo → 1 arriba
        base = r0 * (1 - 0.18 * h) + 11 * math.exp(-(y0 - y) / 9)
        for k in range(seg):
            a = 2 * math.pi * k / seg
            bark = 1 + 0.07 * math.sin(7 * a + 0.05 * y) + 0.035 * math.sin(13 * a - 0.09 * y)
            roots = 1 + 0.35 * math.exp(-(y0 - y) / 7) * max(0.0, math.cos(4 * a + 0.4))
            r = base * bark * roots
            verts.append((cx + r * math.cos(a), y, r * math.sin(a)))
    for j in range(rings):
        for k in range(seg):
            a, b = j * seg + k, j * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    verts.append((cx, y0, 0))
    faces += [(k, (k + 1) % seg, len(verts) - 1) for k in range(seg)]
    return vh.mesh(sh, c, name, verts, faces, CL, 60)


def surface_front(o, x, y, sh):
    """Profundidad (px) de la cara delantera de la malla o en el punto (x, y) del dibujo."""
    p = sh.W(x, y, -400)
    ok, loc, *_ = o.ray_cast(p, Vector((0, 1, 0)))
    return sh.svg(loc)[2] if ok else None


def arbol(sh):
    c = lv.collection('Arbol')
    CX, CY, CR = P(0.22), P(0.83), P(0.075)                     # copa
    BOT = P(1.0)
    SEED = [(CX, CY)]
    rigid = {k: [] for k in ('tronco', 'copa')}
    NLEAF = 10
    for k in range(NLEAF):
        rigid[f'hoja{k}'] = []

    parts = [lv.ellipsoid(sh, 'copa', CX, CY + 4, 64, 62, 62)]
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.3
        r = 37 + 5 * math.sin(3.1 * k)
        dist = CR - r - 2
        parts.append(lv.ellipsoid(sh, 'copa', CX + dist * math.cos(a), CY + dist * math.sin(a) * 0.97, r, r, r * 1.05, d=12 * math.sin(2 * k)))
    for k in range(5):
        a = 2 * math.pi * k / 5
        parts.append(lv.ellipsoid(sh, 'copa', CX + 28 * math.cos(a), CY + 24 * math.sin(a), 42, 40, 40, d=(-1) ** k * 40))
    NC = 30                                                     # racimos de hojas repartidos por la superficie
    for k in range(NC):
        z = 1 - 2 * (k + 0.5) / NC
        rr, phi = math.sqrt(1 - z * z), k * 2.39996
        r = 19 + 5 * math.sin(k * 1.7)
        parts.append(lv.ellipsoid(sh, 'copa', CX + rr * math.cos(phi) * (CR - r - 1), CY + rr * math.sin(phi) * (CR - r - 1), r, r, r, d=z * (70 - 0.4 * r)))
    crown = lv.organic('Arbol.copa', parts, c, voxel=0.0032, smooth=3, tris=7000)
    # textura de follaje: pequeños bultos (Voronoi) que rompen la superficie lisa
    tex = bpy.data.textures.new('Arbol.follaje', 'VORONOI')
    tex.noise_scale = 0.011
    dsp = crown.modifiers.new('follaje', 'DISPLACE')
    dsp.texture, dsp.strength, dsp.mid_level = tex, -0.0045, 0.0
    lv.only(crown)
    bpy.ops.object.modifier_apply(modifier=dsp.name)
    lap = crown.modifiers.new('lap', 'SMOOTH')
    lap.factor, lap.iterations = 0.5, 2
    bpy.ops.object.modifier_apply(modifier=lap.name)
    bpy.ops.object.shade_smooth()
    lv.paint(crown, sh, SEED)
    rigid['copa'].append(crown)

    trunk = tronco(sh, c, 'Arbol.tronco', CX, BOT, CY + 30, 15.5)
    vh.paint_at(trunk, sh, SEED, lambda x, y, d: (clampf(x, CX - 13, CX + 13), y if y < CY + 80 else min(y, BOT - 5)))
    rigid['tronco'].append(trunk)
    for k, (tx, ty, td) in enumerate(((CX - 40, CY + 10, -18), (CX + 42, CY + 18, 14), (CX + 6, CY - 10, 30))):
        br = vh.cyl(sh, c, f'Arbol.rama{k}', (CX, CY + 72, 0), (tx, ty, td), 8, seg=10, r2=3)
        lv.paint(br, sh, SEED)
        rigid['tronco'].append(br)

    # frutas sobre la cara delantera de la copa
    for k, (fx, fy) in enumerate(((CX - 45, CY - 20), (CX + 30, CY - 48), (CX + 55, CY + 18), (CX - 18, CY + 40), (CX + 12, CY + 4), (CX - 52, CY + 40), (CX - 10, CY - 60))):
        d = surface_front(crown, fx, fy, sh)
        if d is None:
            continue
        rigid['copa'].append(vh.ball(sh, c, f'Arbol.fruta{k}', fx, fy, d + 1, 7, 7, 6.5, 'Fruta', seg=14))
        rigid['copa'].append(vh.cyl(sh, c, f'Arbol.rabito{k}', (fx, fy - 6, d - 1), (fx + 1.5, fy - 11, d - 2), 0.9, 'Madera', seg=5))
        rigid['copa'].append(vh.slab(sh, c, f'Arbol.hojita{k}', [(fx + 1, fy - 10), (fx + 6, fy - 14), (fx + 9, fy - 11), (fx + 4, fy - 8)], d - 2.6, d - 1.6, 'Hoja'))
    # hojas que saltan en la Accion (escondidas dentro de la copa)
    LEAF = []
    for k in range(NLEAF):
        a = 2 * math.pi * k / NLEAF + 0.2
        lx, ly = CX + 60 * math.cos(a), CY + 55 * math.sin(a)
        d = surface_front(crown, lx, ly, sh) or -30
        lf = vh.slab(sh, c, f'Arbol.hoja{k}', [(lx - 7, ly), (lx, ly - 4), (lx + 7, ly), (lx, ly + 4)], d - 0.8, d + 0.8)
        lv.paint(lf, sh, SEED)
        rigid[f'hoja{k}'].append(lf)
        LEAF.append((lx, ly, d, a))

    bones = [('raiz', (CX, BOT, 0), (CX, BOT - 30, 0), None),
             ('tronco', (CX, BOT, 0), (CX, CY + 75, 0), 'raiz'),
             ('copa', (CX, CY + 75, 0), (CX, CY - 60, 0), 'tronco')]
    bones += [(f'hoja{k}', (lx, ly, d), (lx, ly - 15, d), 'raiz') for k, (lx, ly, d, a) in enumerate(LEAF)]
    arm = lv.armature(sh, c, 'Arbol', bones)
    colgar(arm, rigid, 'Arbol')
    HOJAS = [f'hoja{k}' for k in range(NLEAF)]

    idle = lv.Clip(arm, 'Idle', 96)                             # el viento lo mece
    idle.rotate('tronco', lambda t: [('Y', wave(t, 1.2, 1))])
    idle.rotate('copa', lambda t: [('Y', wave(t, 2.2, 1, -0.1) + wave(t, 0.6, 3)), ('X', wave(t, 1.2, 1, 0.25))])
    idle.scale('copa', lambda t: (1 + 0.01 * wave(t, 1, 2), 1 + 0.01 * wave(t, 1, 2), 1 + 0.015 * wave(t, 1, 2, 0.2)))
    hidden(idle, HOJAS)
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 48)                          # ráfaga de viento más fuerte
    walk.rotate('tronco', lambda t: [('Y', wave(t, 2.5, 2))])
    walk.rotate('copa', lambda t: [('Y', wave(t, 4, 2, -0.1)), ('X', wave(t, 2, 2, 0.25))])
    hidden(walk, HOJAS)
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 72)                            # se sacude y suelta hojas
    shake = lambda t: math.sin(2 * math.pi * 9 * t) * smoothstep(0, 0.05, t) * (1 - smoothstep(0.45, 0.8, t))
    act.rotate('tronco', lambda t: [('Y', 2.5 * shake(t))])
    act.rotate('copa', lambda t: [('Y', 7 * shake(t)), ('X', 3 * shake(t + 0.03))])
    act.scale('copa', lambda t: (1 + 0.04 * abs(shake(t)), 1 + 0.04 * abs(shake(t)), 1 - 0.03 * abs(shake(t))))
    for k, (lx, ly, d, a) in enumerate(LEAF):
        t0 = 0.08 + 0.03 * k

        def leaf_u(t, t0=t0):
            return max(0.0, min(1.0, (t - t0) / (0.85 - t0)))

        def leaf_move(t, a=a, ly=ly, k=k, leaf_u=leaf_u):
            u = leaf_u(t)
            out = 55 * math.sin(math.pi * min(1.0, u * 1.6) / 2)
            fall = -(BOT - ly - 10) * smoothstep(0.25, 1.0, u)
            return (math.cos(a) * out + 10 * math.sin(6 * u + k), -30 * u, 25 * math.sin(math.pi * min(1.0, u * 2.5)) * (1 - u) + fall)

        act.move(f'hoja{k}', leaf_move)
        act.scale(f'hoja{k}', lambda t, leaf_u=leaf_u, t0=t0: (onoff(smoothstep(t0, t0 + 0.06, t) * (1 - smoothstep(0.88, 0.98, t))),) * 3)
        act.rotate(f'hoja{k}', lambda t, leaf_u=leaf_u, k=k: [('Y', 540 * leaf_u(t) * (1 if k % 2 else -1)), ('X', 200 * leaf_u(t))])
    act.bake(sh)
    return c, arm


# =============================================================================
#  CARRO (mira a la DERECHA: el capó está en x = 0.68 → facing: 'right')
# =============================================================================
LIFT = 24                                                     # sube el carro para que las ruedas pisen la línea de la calle


def car_top(x):
    """Línea de arriba de la carrocería según el contorno del dibujo (px)."""
    pts = [(P(0.43), P(0.955)), (P(0.465), P(0.905)), (P(0.6), P(0.905)), (P(0.635), P(0.955)), (P(0.68), P(0.962))]
    if x <= pts[0][0]:
        return pts[0][1]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return pts[-1][1]


def rloft(sh, c, name, x0, x1, top, bot, hd, r, re, step=10, N=28, mat=CL):
    """Caja redondeada con la línea de arriba variable top(x) (carrocería, cabina)."""
    def ring(x):
        dist = min(x - x0, x1 - x)
        e = re - math.sqrt(max(0.0, re * re - (re - dist) ** 2)) if dist < re else 0.0
        T, Bt = top(x), bot(x) if callable(bot) else bot
        B = max(0.6, (Bt - T) / 2)
        yc = (T + Bt) / 2
        h = hd(x) if callable(hd) else hd
        return [(yc + dy, dd) for dd, dy in (vh.rr_point(h - e, B - e * 0.5, min(r, B) - e * 0.5, k / N) for k in range(N))]
    xs = vh.end_stations(x0, x1, re, step)
    return vh.loft(sh, c, name, xs, ring, mat, 45)


def carro(sh):
    c = lv.collection('Carro')
    XB, XF, BELT, BOTB = P(0.43), P(0.68), P(0.955), 1234
    HD, HDC = 66, 54
    WHEELS = (P(0.475), P(0.635))
    WY, WR = P(1.0), 24.2
    SEED = [(560, 1215), (700, 1200)]
    SEEDS_WIN = [(626, 1156), (704, 1156)]
    rigid = {k: [] for k in ('cuerpo', 'eje0', 'eje1', 'faro0', 'faro1', 'humo0', 'humo1', 'humo2')}

    # carrocería baja (capó incluido) y cabina en cuña: ambas siguen el contorno del dibujo
    body = rloft(sh, c, 'Carro.carroceria', XB, XF, lambda x: max(car_top(x), BELT) if x > P(0.635) else BELT, BOTB, HD, 14, 12, step=10)
    inb = lambda x, y, d: (clampf(x, XB + 9, XF - 9), clampf(y, max(BELT + 4, car_top(clampf(x, XB + 9, XF - 9)) + 9), 1212))
    vh.paint_at(body, sh, SEED, inb)
    cab = rloft(sh, c, 'Carro.cabina', XB + 1, P(0.635) + 2, car_top, BELT + 8, lambda x: HDC, 13, 4, step=8)
    inc = lambda x, y, d: (clampf(x, XB + 12, P(0.635) - 12), clampf(y, car_top(clampf(x, XB + 12, P(0.635) - 12)) + 9, 1210))
    vh.paint_at(cab, sh, SEED, inc)
    rigid['cuerpo'] += [body, cab]

    # vidrios: laterales coloreables (como en el dibujo) y parabrisas / luneta de cristal
    for s in (-1, 1):
        for k, (a, b) in enumerate(((P(0.48), P(0.53)), (P(0.545), P(0.59)))):
            w = vh.rbox(sh, c, f'Carro.ventana{k}{s}', a + 1, b - 1, P(0.915) + 1, P(0.95) - 1, 1.2, r=1, re=3, step=30, dc=s * (HDC + 0.4), n_end=2)
            lv.paint(w, sh, [SEEDS_WIN[k]])
            rigid['cuerpo'].append(w)
            for nm, (xa, xb, ya, yb2) in {'arriba': (a - 2, b + 2, P(0.915) - 3, P(0.915) + 0.5), 'abajo': (a - 2, b + 2, P(0.95) - 0.5, P(0.95) + 3),
                                         'izq': (a - 3, a + 0.5, P(0.915), P(0.95)), 'der': (b - 0.5, b + 3, P(0.915), P(0.95))}.items():
                d0 = s * (HDC - 0.5)
                rigid['cuerpo'].append(bloque(sh, c, f'Carro.burlete{k}{s}{nm}', xa, xb, ya, yb2, d0, d0 + s * 2.4, 'Caucho', 0.5))
        # manijas, espejo y pilotos
        for x in (640, 712):
            rigid['cuerpo'].append(bloque(sh, c, f'Carro.manija{x}{s}', x - 7, x + 7, 1196, 1199.5, s * HD, s * (HD + 2.4), 'Metal', 0.8))
        rigid['cuerpo'].append(vh.cyl(sh, c, f'Carro.espejo.brazo{s}', (P(0.6) + 18, 1180, s * (HDC - 2)), (P(0.6) + 20, 1176, s * (HDC + 9)), 1.6, 'Caucho', seg=6))
        rigid['cuerpo'].append(vh.ball(sh, c, f'Carro.espejo{s}', P(0.6) + 19, 1172, s * (HDC + 11), 6, 5, 3, 'Caucho', seg=12))
        rigid['cuerpo'].append(bloque(sh, c, f'Carro.piloto{s}', XB - 1.5, XB + 3, 1190, 1206, s * 40, s * 58, 'LuzRoja', 1))
        rigid['cuerpo'].append(vh.cyl(sh, c, f'Carro.faro{s}', (XF - 3, 1203, s * 44), (XF + 2, 1203, s * 44), 8, 'Faro', seg=16))
        rigid[f'faro{0 if s < 0 else 1}'].append(vh.cyl(sh, c, f'Carro.faro.luz{s}', (XF + 1.5, 1203, s * 44), (XF + 3.5, 1203, s * 44), 11, 'FaroOn', seg=16))
        # pasos de rueda: arcos oscuros sobre cada rueda
        for k, x in enumerate(WHEELS):
            rigid['cuerpo'].append(arco(sh, c, f'Carro.paso{k}{s}', x, WY, WR + 2, WR + 6, s * (HD - 6), s * (HD + 1.5)))
    # vidrios delantero y trasero (siguen la pendiente de la cabina)
    for nm, xa, xb in (('parabrisas', P(0.6) + 6, P(0.635) - 6), ('luneta', P(0.43) + 6, P(0.465) - 4)):
        v = []
        for x in (xa, xb):
            for d in (-HDC + 10, HDC - 10):
                v.append((x, car_top(x) - 1.6, d))
        rigid['cuerpo'].append(vh.mesh(sh, c, f'Carro.{nm}', v + [(x, y + 2.5, d) for x, y, d in v], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], 'Vidrio', 0))
    # parachoques, parrilla, matrícula y tubo de escape
    rigid['cuerpo'].append(vh.rbox(sh, c, 'Carro.parachoques', XF - 4, XF + 5, 1220, 1235, HD - 2, r=4, re=4, step=30, mat='Caucho'))
    rigid['cuerpo'].append(vh.rbox(sh, c, 'Carro.parachoques.atras', XB - 5, XB + 4, 1220, 1235, HD - 2, r=4, re=4, step=30, mat='Caucho'))
    rigid['cuerpo'].append(bloque(sh, c, 'Carro.parrilla', XF - 2, XF + 2.5, 1199, 1214, -24, 24, 'Oscuro', 1))
    rigid['cuerpo'].append(bloque(sh, c, 'Carro.matricula', XB - 3, XB + 1, 1205, 1216, -17, 17, 'Letrero', 0.8))
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Carro.escape', (XB + 10, 1233, -34), (XB - 7, 1233, -34), 3.5, 'Metal', seg=10))
    for k in range(3):
        rigid[f'humo{k}'].append(vh.ball(sh, c, f'Carro.humo{k}', XB - 9, 1232, -34, 7, mat='Humo', seg=12))
    # ruedas: neumático, tapacubos coloreable (el círculo del dibujo), buje y tuercas
    for k, x in enumerate(WHEELS):
        for s in (-1, 1):
            d0, d1 = s * (HD - 12), s * (HD + 6)
            rigid[f'eje{k}'].append(neumatico(sh, c, f'Carro.neumatico{k}{s}', x, WY, WR, d0, d1))
            face = vh.cyl(sh, c, f'Carro.rueda{k}{s}', (x, WY, d1 - s * 3), (x, WY, d1 + s * 1), WR - 7, seg=24)
            lv.paint(face, sh, [(x, WY + 8)])
            rigid[f'eje{k}'] += [face, vh.cyl(sh, c, f'Carro.buje{k}{s}', (x, WY, d1), (x, WY, d1 + s * 3.5), 6, 'Metal', seg=14)]
            for j in range(5):
                a = 2 * math.pi * j / 5
                bx, by = x + 10.5 * math.cos(a), WY + 10.5 * math.sin(a)
                rigid[f'eje{k}'].append(vh.cyl(sh, c, f'Carro.tuerca{k}{s}{j}', (bx, by, d1), (bx, by, d1 + s * 2.5), 1.8, 'Metal', seg=6))

    # el carro sube LIFT px: sus ruedas (dibujadas por debajo de la línea) pisan el suelo
    for objs in rigid.values():
        for o in objs:
            vh.shift(sh, o, dy=-LIFT)
    WYL = WY - LIFT
    bones = [('raiz', (688, P(1.0), 0), (688, P(1.0) - 30, 0), None),
             ('cuerpo', (688, WYL, 0), (688, 1120, 0), 'raiz'),
             ('eje0', (WHEELS[0], WYL, 0), (WHEELS[0], WYL, -40), 'raiz'),
             ('eje1', (WHEELS[1], WYL, 0), (WHEELS[1], WYL, -40), 'raiz'),
             ('faro0', (XF + 2.5, 1203 - LIFT, -44), (XF + 20, 1203 - LIFT, -44), 'cuerpo'),
             ('faro1', (XF + 2.5, 1203 - LIFT, 44), (XF + 20, 1203 - LIFT, 44), 'cuerpo')]
    bones += [(f'humo{k}', (XB - 9, 1232 - LIFT, -34), (XB - 29, 1232 - LIFT, -34), 'raiz') for k in range(3)]
    arm = lv.armature(sh, c, 'Carro', bones)
    colgar(arm, rigid, 'Carro')
    HUMO, FAROS = ['humo0', 'humo1', 'humo2'], ['faro0', 'faro1']

    idle = lv.Clip(arm, 'Idle', 48)                             # motor encendido: tiembla y echa humito
    idle.move('cuerpo', lambda t: (0, 0, wave(t, 0.7, 8)))
    idle.rotate('cuerpo', lambda t: [('Y', wave(t, 0.35, 4))])
    puffs(idle, HUMO, cycles=2, dx=-30, dz=14, big=0.9)
    hidden(idle, FAROS)
    idle.bake(sh)

    drive = lv.Clip(arm, 'Caminar', 48)                         # rueda: una vuelta cada 2 s (≈ 0.06 hoja/s)
    for k in (0, 1):
        drive.rotate(f'eje{k}', lambda t: [('Y', 360 * t)])
    drive.move('cuerpo', lambda t: (0, 0, 1.3 * abs(math.sin(4 * math.pi * t))))
    drive.rotate('cuerpo', lambda t: [('Y', wave(t, 0.8, 2))])
    puffs(drive, HUMO, cycles=3, dx=-55, dz=16, big=1.1)
    hidden(drive, FAROS)
    drive.bake(sh)

    honk = lv.Clip(arm, 'Accion', 72)                           # ¡pi-pííí!: guiña los faros, se encoge y salta
    sq = lambda t: lift(t, 0.04, 0.1, 0.14, 0.2) + lift(t, 0.26, 0.32, 0.4, 0.46)
    honk.scale('cuerpo', lambda t: (1 + 0.03 * sq(t), 1 + 0.03 * sq(t), 1 - 0.07 * sq(t)))
    jump = lambda t: math.sin(math.pi * (t - 0.5) / 0.16) if 0.5 < t < 0.66 else 0.0
    honk.move('cuerpo', lambda t: (0, 0, 14 * jump(t)))
    honk.rotate('cuerpo', lambda t: [('Y', -5 * jump(t))])
    flash = lambda t: onoff(1.0 if (0.05 < t < 0.2 or 0.26 < t < 0.42 or 0.7 < t < 0.95) else 0.0)
    honk.scale('faro0', lambda t: (flash(t),) * 3).scale('faro1', lambda t: (flash(t),) * 3)
    puffs(honk, HUMO, cycles=4, dx=-45, dz=22, big=1.3)
    honk.bake(sh)
    return c, arm


def arco(sh, c, name, cx, cy, r0, r1, d0, d1, n=14):
    """Media corona (paso de rueda) sobre el centro (cx, cy), de d0 a d1."""
    verts, faces = [], []
    for k in range(n + 1):
        a = math.pi + math.pi * k / n                            # de izquierda a derecha por arriba
        for r in (r0, r1):
            for d in (d0, d1):
                verts.append((cx + r * math.cos(a), cy + r * math.sin(a), d))
    for k in range(n):
        b, e = 4 * k, 4 * (k + 1)
        faces += [(b, b + 1, e + 1, e), (b + 2, e + 2, e + 3, b + 3), (b, e, e + 2, b + 2), (b + 1, b + 3, e + 3, e + 1)]
    faces += [(0, 2, 3, 1), (4 * n, 4 * n + 1, 4 * n + 3, 4 * n + 2)]
    return vh.mesh(sh, c, name, verts, faces, 'Caucho', 40)


def neumatico(sh, c, name, cx, cy, r, d0, d1, seg=28):
    """Neumático con flancos redondeados (perfil de revolución alrededor del eje Y)."""
    prof = [(r - 7, 0.0), (r - 2.5, 0.04), (r - 0.4, 0.2), (r, 0.5), (r - 0.4, 0.8), (r - 2.5, 0.96), (r - 7, 1.0)]
    verts, faces = [], []
    for rr, u in prof:
        d = d0 + (d1 - d0) * u
        verts += [(cx + rr * math.cos(2 * math.pi * k / seg), cy + rr * math.sin(2 * math.pi * k / seg), d) for k in range(seg)]
    for s in range(len(prof) - 1):
        for k in range(seg):
            a, b = s * seg + k, s * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    for s in (0, len(prof) - 1):
        verts.append((cx, cy, d0 + (d1 - d0) * prof[s][1]))
        faces += [(s * seg + k, s * seg + (k + 1) % seg, len(verts) - 1) for k in range(seg)]
    return vh.mesh(sh, c, name, verts, faces, 'Caucho', 50)


# =============================================================================
#  SEMÁFORO (caja con tres lámparas, viseras y poste)
# =============================================================================
def visera(sh, c, name, cx, cy, r0, r1, d0, d1, n=12):
    """Visera semicircular sobre una lámpara (abierta por abajo)."""
    verts, faces = [], []
    for k in range(n + 1):
        a = math.pi * 1.05 + math.pi * 0.9 * k / n
        for r in (r0, r1):
            for d in (d0, d1):
                verts.append((cx + r * math.cos(a), cy + r * math.sin(a), d))
    for k in range(n):
        b, e = 4 * k, 4 * (k + 1)
        faces += [(b, b + 1, e + 1, e), (b + 2, e + 2, e + 3, b + 3), (b, e, e + 2, b + 2), (b + 1, b + 3, e + 3, e + 1)]
    faces += [(0, 2, 3, 1), (4 * n, 4 * n + 1, 4 * n + 3, 4 * n + 2)]
    return vh.mesh(sh, c, name, verts, faces, 'Oscuro', 40)


def semaforo(sh):
    c = lv.collection('Semaforo')
    X0, X1, TOP, BOX, BOT = P(0.83), P(0.89), P(0.82), P(0.95), P(1.0)
    CX, HD = P(0.86), 24
    LAMPS = [P(0.845), P(0.885), P(0.925)]
    LR = P(0.011) - 1.8
    SEED = [(1040, 1170)]
    rigid = {k: [] for k in ('raiz', 'caja', 'luz0', 'luz1', 'luz2')}

    box = pared(sh, c, 'Semaforo.caja', X0, X1, TOP, BOX, HD, SEED + [(CX, y) for y in LAMPS], r=7, step=12, m=7)
    rigid['caja'].append(box)
    rigid['caja'].append(vh.rbox(sh, c, 'Semaforo.respaldo', X0 - 9, X1 + 9, TOP - 9, BOX + 9, 2.5, r=2, re=6, step=40, dc=HD + 2, mat='Oscuro'))
    rigid['caja'].append(vh.rbox(sh, c, 'Semaforo.tapa', X0 - 3, X1 + 3, TOP - 5, TOP + 2, HD + 3, r=2.5, re=3, step=40, mat='Oscuro'))
    for k, (y, mat) in enumerate(zip(LAMPS, ('LampRoja', 'LampAmbar', 'LampVerde'))):
        rigid['caja'].append(vh.cyl(sh, c, f'Semaforo.anillo{k}', (CX, y, -HD + 1), (CX, y, -HD - 2.5), LR + 3, 'Oscuro', seg=24))
        lens = vh.ball(sh, c, f'Semaforo.lente{k}', CX, y, -HD - 2, LR, LR, 4.5, seg=24)
        lv.paint(lens, sh, [(CX, y)])
        rigid['caja'].append(lens)
        rigid['caja'].append(visera(sh, c, f'Semaforo.visera{k}', CX, y, LR + 2, LR + 4, -HD - 2, -HD - 15))
        rigid[f'luz{k}'].append(vh.ball(sh, c, f'Semaforo.luz{k}', CX, y, -HD - 2.6, LR - 1, LR - 1, 4.4, mat, seg=24))
    pole = vh.cyl(sh, c, 'Semaforo.poste', (CX, BOX - 4, 0), (CX, BOT - 3, 0), 9, seg=16)
    paint_box(pole, sh, SEED, CX - 7, BOX + 2, CX + 7, BOT, 2)
    rigid['raiz'] += [pole, vh.cyl(sh, c, 'Semaforo.base', (CX, BOT - 5, 0), (CX, BOT, 0), 17, 'Metal', seg=24),
                      vh.cyl(sh, c, 'Semaforo.anillo.base', (CX, BOT - 9, 0), (CX, BOT - 5, 0), 11, 'Metal', seg=20)]

    bones = [('raiz', (CX, BOT, 0), (CX, BOT - 30, 0), None),
             ('caja', (CX, BOX, 0), (CX, TOP, 0), 'raiz')]
    bones += [(f'luz{k}', (CX, y, -HD - 3), (CX, y - 12, -HD - 3), 'caja') for k, y in enumerate(LAMPS)]
    arm = lv.armature(sh, c, 'Semaforo', bones)
    colgar(arm, rigid, 'Semaforo')

    def cycle(clip):
        """rojo → verde → ámbar, con encendidos rápidos."""
        on = lambda t, a, b: smoothstep(a, a + 0.015, t) * (1 - smoothstep(b - 0.015, b, t))
        clip.scale('luz0', lambda t: (onoff(on(t, -0.1, 0.42) + on(t, 0.99, 1.2)),) * 3)
        clip.scale('luz2', lambda t: (onoff(on(t, 0.44, 0.84)),) * 3)
        clip.scale('luz1', lambda t: (onoff(on(t, 0.85, 0.985)),) * 3)

    idle = lv.Clip(arm, 'Idle', 144)
    cycle(idle)
    idle.rotate('caja', lambda t: [('Y', wave(t, 0.4, 1))])
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 48)
    cycle(walk)
    bounce(walk, 'caja', 2.0, 2)
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 72)                            # parpadeo rápido: rojo, ámbar, verde…
    for k in range(3):
        act.scale(f'luz{k}', lambda t, k=k: (onoff(1.0 if (t < 0.9 and int(t * 15) % 3 == k) or t >= 0.9 else 0.0),) * 3)
    shake = lambda t: math.sin(2 * math.pi * 6 * t) * (1 - smoothstep(0.6, 0.9, t))
    act.rotate('caja', lambda t: [('Y', 3 * shake(t))])
    act.scale('caja', lambda t: (1, 1, 1 + 0.03 * abs(shake(t))))
    act.bake(sh)
    return c, arm


# =============================================================================
#  HOSPITAL (cuerpo bajo + torre de entrada con la cruz, marquesina y sirena)
# =============================================================================
def hospital(sh):
    c = lv.collection('Hospital')
    X0, X1, TOP, BOT, HD = P(0.17), P(0.43), P(1.14), P(1.27), 80
    TX0, TX1, TTOP, HDT = P(0.26), P(0.34), P(1.112), 92
    DF, DFT = -HD, -HDT
    WIN = [(P(0.19), P(1.17), P(0.24), P(1.21)), (P(0.36), P(1.17), P(0.41), P(1.21))]
    DOOR = (P(0.28), P(1.23), P(0.32), BOT)
    CROSS = [(0.29, 1.165), (0.31, 1.165), (0.31, 1.18), (0.325, 1.18), (0.325, 1.2), (0.31, 1.2), (0.31, 1.215), (0.29, 1.215),
             (0.29, 1.2), (0.275, 1.2), (0.275, 1.18), (0.29, 1.18)]
    CX, CY = P(0.3), P(1.19)
    SEED = [(250, 1540)]
    SEED_CROSS, SEED_DOOR = [(CX, CY)], [(372, 1550)]
    seeds_wall = SEED + [((a + b) / 2, (cc + e) / 2) for a, cc, b, e in WIN] + SEED_DOOR + SEED_CROSS
    rigid = {k: [] for k in ('cuerpo', 'cruz', 'halo', 'puertaL', 'puertaR', 'sirena')}

    main = pared(sh, c, 'Hospital.bloque', X0, X1, TOP, BOT, HD, seeds_wall, r=4)
    tower = pared(sh, c, 'Hospital.torre', TX0, TX1, TTOP, BOT, HDT, seeds_wall, r=4, m=6)
    rigid['cuerpo'] += [main, tower]
    # pretiles (remates del techo plano), zócalo y franja
    rigid['cuerpo'].append(bloque(sh, c, 'Hospital.pretil', X0 - 3, X1 + 3, TOP - 4, TOP + 3, DF - 3, HD + 3, 'Marco', 1.2))
    rigid['cuerpo'].append(bloque(sh, c, 'Hospital.pretil.torre', TX0 - 3, TX1 + 3, TTOP - 4, TTOP + 3, DFT - 3, HDT + 3, 'Marco', 1.2))
    rigid['cuerpo'].append(bloque(sh, c, 'Hospital.zocalo', X0 - 2, X1 + 2, BOT - 8, BOT, DF - 2, HD + 2, 'Piedra', 1.2))
    rigid['cuerpo'].append(bloque(sh, c, 'Hospital.zocalo.torre', TX0 - 2, TX1 + 2, BOT - 8, BOT, DFT - 2, HDT + 2, 'Piedra', 1.2))
    for i, (a, cc, b, e) in enumerate(WIN):
        parts, _ = ventana(sh, c, f'Hospital.ventana{i}', a, cc, b, e, DF, ((a + b) / 2, (cc + e) / 2), cruz=False)
        rigid['cuerpo'] += parts
        for k in (1, 2):                                          # persianas: tres divisiones horizontales
            y = cc + (e - cc) * k / 3
            rigid['cuerpo'].append(bloque(sh, c, f'Hospital.ventana{i}.lama{k}', a, b, y - 1.2, y + 1.2, DF - 3.2, DF, 'Marco', 0.5))
    # puerta corrediza de dos hojas de cristal (coloreables), con marco y marquesina
    x0, y0, x1, y1 = DOOR[0], DOOR[1], DOOR[2], BOT - 8
    xm = (x0 + x1) / 2
    rigid['cuerpo'].append(bloque(sh, c, 'Hospital.hueco', x0, x1, y0, y1, DFT - 0.7, DFT - 0.2, 'Interior', 0))
    for nm, a, b, cc, e in (('arriba', x0 - 4, x1 + 4, y0 - 4, y0 + 1), ('izq', x0 - 4, x0 + 0.5, y0, y1), ('der', x1 - 0.5, x1 + 4, y0, y1)):
        rigid['cuerpo'].append(bloque(sh, c, f'Hospital.puerta.marco.{nm}', a, b, cc, e, DFT - 5, DFT + 0.5, 'Metal', 0.8))
    for side, (a, b) in (('L', (x0 + 0.5, xm + 0.5)), ('R', (xm - 0.5, x1 - 0.5))):
        leaf = bloque(sh, c, f'Hospital.puerta{side}', a, b, y0 + 0.5, y1, DFT - 3.5 if side == 'L' else DFT - 2.2, DFT - 2.5 if side == 'L' else DFT - 1.2, CL, 0.4)
        lv.paint(leaf, sh, SEED_DOOR)
        rail = bloque(sh, c, f'Hospital.puerta{side}.canto', a, b, y0 + 0.5, y0 + 3, DFT - 4, DFT - 1, 'Metal', 0.4)
        handle = bloque(sh, c, f'Hospital.puerta{side}.tirador', (b - 5) if side == 'L' else (a + 3), (b - 3) if side == 'L' else (a + 5), y0 + 14, y0 + 30, DFT - 6, DFT - 3, 'Metal', 0.5)
        rigid[f'puerta{side}'] += [leaf, rail, handle]
    rigid['cuerpo'].append(bloque(sh, c, 'Hospital.marquesina', x0 - 14, x1 + 14, y0 - 12, y0 - 6, DFT - 30, DFT, 'Marco', 1.2))
    for x in (x0 - 10, x1 + 10):
        rigid['cuerpo'].append(vh.cyl(sh, c, f'Hospital.columna{x}', (x, y0 - 7, DFT - 26), (x, BOT, DFT - 26), 2, 'Metal', seg=8))
    # la cruz en relieve (late en la Accion) y su halo luminoso detrás
    cross_px = [(P(x), P(y)) for x, y in CROSS]
    cross = vh.slab(sh, c, 'Hospital.cruz', cross_px, DFT - 8, DFT - 1, bevel=1.6)
    lv.paint(cross, sh, SEED_CROSS)
    rigid['cruz'].append(cross)
    halo_px = [(CX + (x - CX) * 1.25, CY + (y - CY) * 1.25) for x, y in cross_px]
    rigid['halo'].append(vh.slab(sh, c, 'Hospital.halo', halo_px, DFT - 1.2, DFT - 0.6, 'Halo'))
    # techo: aire acondicionado y sirena
    rigid['cuerpo'].append(bloque(sh, c, 'Hospital.aire', 455, 500, TOP - 18, TOP - 3, 0, 42, 'Metal', 1.5))
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Hospital.aire.rejilla', (477, TOP - 10.5, -0.5), (477, TOP - 10.5, -2), 6, 'Oscuro', seg=16))
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Hospital.sirena.base', (CX, TTOP - 3, 0), (CX, TTOP - 8, 0), 9, 'Metal', seg=16))
    rigid['cuerpo'].append(vh.ball(sh, c, 'Hospital.sirena', CX, TTOP - 10, 0, 7.5, 8, 7.5, 'LuzRoja', seg=16))
    rigid['sirena'].append(vh.ball(sh, c, 'Hospital.sirena.luz', CX, TTOP - 10, 0, 9, 9.5, 9, 'PilotoOn', seg=16))

    bones = [('raiz', (CX, BOT, 0), (CX, BOT - 30, 0), None),
             ('cuerpo', (CX, BOT, 0), (CX, TTOP, 0), 'raiz'),
             ('cruz', (CX, CY, DFT - 5), (CX, CY - 20, DFT - 5), 'cuerpo'),
             ('halo', (CX, CY, DFT - 1), (CX, CY - 20, DFT - 1), 'cuerpo'),
             ('puertaL', (x0, y1, DFT - 3), (x0, y0, DFT - 3), 'cuerpo'),
             ('puertaR', (x1, y1, DFT - 2), (x1, y0, DFT - 2), 'cuerpo'),
             ('sirena', (CX, TTOP - 10, 0), (CX, TTOP - 25, 0), 'cuerpo')]
    arm = lv.armature(sh, c, 'Hospital', bones)
    colgar(arm, rigid, 'Hospital')

    idle = lv.Clip(arm, 'Idle', 72)                             # respira y la cruz late suavecito
    breathe(idle, 'cuerpo')
    idle.scale('cruz', lambda t: (1 + 0.04 * wave(t, 1, 2),) * 3)
    hidden(idle, ['halo', 'sirena'])
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 24)
    bounce(walk, 'cuerpo')
    hidden(walk, ['halo', 'sirena'])
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 96)                            # la cruz late y brilla, se abren las puertas, sirena
    beat = lambda t: max(0.0, math.sin(2 * math.pi * 4 * t)) ** 3 * (1 - smoothstep(0.75, 0.95, t))
    act.scale('cruz', lambda t: (1 + 0.28 * beat(t),) * 3)
    act.scale('halo', lambda t: (onoff(min(1.0, 1.6 * beat(t))) * (1 + 0.15 * beat(t)),) * 3)
    door = lambda t: lift(t, 0.1, 0.25, 0.7, 0.85)
    act.move('puertaL', lambda t: (-20 * door(t), 0, 0)).move('puertaR', lambda t: (20 * door(t), 0, 0))
    act.scale('sirena', lambda t: (onoff(1.0 if (t < 0.9 and int(t * 16) % 2 == 0) else 0.0),) * 3)
    act.scale('cuerpo', lambda t: (1 + 0.006 * beat(t), 1 + 0.006 * beat(t), 1 + 0.01 * beat(t)))
    act.bake(sh)
    return c, arm


# =============================================================================
#  TIENDA (toldo a rayas inclinado con volantes, escaparate, letrero y cajas de fruta)
# =============================================================================
def tienda(sh):
    c = lv.collection('Tienda')
    AX0, AX1, ATOP, ABOT = P(0.56), P(0.84), P(1.12), P(1.165)
    X0, X1, BOT, HD = P(0.57), P(0.83), P(1.27), 78
    DF = -HD
    WIN = (P(0.6), P(1.215), P(0.65), P(1.25))
    DOOR = (P(0.68), P(1.215), P(0.72), BOT)
    SEED = [(720, 1560)]
    SEED_WIN, SEED_DOOR = [(775, 1528)], [(868, 1545)]
    seeds_wall = SEED + SEED_WIN + SEED_DOOR
    rigid = {k: [] for k in ('cuerpo', 'toldo', 'puerta')}

    walls = pared(sh, c, 'Tienda.muros', X0, X1, ATOP + 2, BOT, HD, seeds_wall)
    rigid['cuerpo'].append(walls)
    rigid['cuerpo'].append(bloque(sh, c, 'Tienda.cornisa', X0 - 5, X1 + 5, ATOP - 4, ATOP + 3, DF - 6, HD + 5, 'Marco', 1.5))
    rigid['cuerpo'].append(bloque(sh, c, 'Tienda.zocalo', X0 - 2, X1 + 2, BOT - 8, BOT, DF - 2, HD + 2, 'Piedra', 1.2))
    # toldo: franjas inclinadas hacia el alumno + volante festoneado + mejillas laterales
    ANG, LEN = 42, 58
    HY, HDd = ATOP + 3, DF - 1                                  # bisagra (arriba, pegada a la pared)
    yb, db = HY + LEN * math.cos(math.radians(ANG)), HDd - LEN * math.sin(math.radians(ANG))
    stripes = [AX0, P(0.6), P(0.64), P(0.68), P(0.72), P(0.76), P(0.8), AX1]
    awn = lambda a, b: (lambda x, y, d: (clampf(x, a + 5, b - 5), clampf(y, ATOP + 8, ABOT - 8)))
    for k in range(len(stripes) - 1):
        a, b = stripes[k] - (2 if k == 0 else 0), stripes[k + 1] + (2 if k == len(stripes) - 2 else 0)
        panel = bloque(sh, c, f'Tienda.toldo{k}', a, b, HY, HY + LEN, HDd - 2.5, HDd, CL, 0.6)
        vh.rot_about(sh, panel, 0, HY, HDd, 'X', -ANG)
        vh.paint_at(panel, sh, SEED, awn(a, b))
        n = 8
        pts = [(a, yb - 1), (b, yb - 1)] + [((b - (b - a) * i / n), yb + 9 + 6 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        val = vh.slab(sh, c, f'Tienda.volante{k}', pts, db - 1.2, db + 1.2, bevel=0.4)
        vh.paint_at(val, sh, SEED, awn(a, b))
        rigid['toldo'] += [panel, val]
    for x, a, b in ((AX0 - 2, AX0, P(0.6)), (AX1 + 2, P(0.8), AX1)):
        v = [(x - 1.2, HY, HDd), (x - 1.2, yb, db), (x - 1.2, yb, HDd), (x + 1.2, HY, HDd), (x + 1.2, yb, db), (x + 1.2, yb, HDd)]
        ch = vh.mesh(sh, c, f'Tienda.mejilla{x:.0f}', v, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], CL, 0)
        vh.paint_at(ch, sh, SEED, awn(a, b))
        rigid['toldo'].append(ch)
    rigid['toldo'].append(vh.cyl(sh, c, 'Tienda.toldo.barra', (AX0 - 4, yb, db), (AX1 + 4, yb, db), 2.2, 'Metal', seg=10))
    rigid['cuerpo'].append(vh.cyl(sh, c, 'Tienda.toldo.eje', (AX0 - 4, HY, HDd - 1), (AX1 + 4, HY, HDd - 1), 3, 'Metal', seg=10))
    # letrero «TIENDA»
    rigid['cuerpo'].append(bloque(sh, c, 'Tienda.letrero', 817, 919, 1465, 1496, DF - 3, DF + 0.5, 'Letrero', 1.2))
    rigid['cuerpo'].append(vh.glyph(sh, c, 'Tienda.letras', 'TIENDA', (827, 1473.5, 909, 1488), DF - 5.5, DF - 2.5, 'Letras'))
    # escaparate con mostrador y puerta
    parts, _ = ventana(sh, c, 'Tienda.escaparate', *WIN, DF, SEED_WIN[0], cruz=False)
    rigid['cuerpo'] += parts
    rigid['cuerpo'].append(bloque(sh, c, 'Tienda.escaparate.trav', (WIN[0] + WIN[2]) / 2 - 1.4, (WIN[0] + WIN[2]) / 2 + 1.4, WIN[1], WIN[3], DF - 3.6, DF, 'Marco', 0.5))
    fixed, leaf, hinge = puerta(sh, c, 'Tienda.puerta', DOOR[0], DOOR[1], DOOR[2], BOT - 8, DF, SEED_DOOR[0])
    rigid['cuerpo'] += fixed
    rigid['puerta'] += leaf
    rigid['puerta'].append(bloque(sh, c, 'Tienda.cartel', DOOR[0] + 8, DOOR[2] - 8, DOOR[1] + 8, DOOR[1] + 16, DF - 7, DF - 6, 'Letrero', 0.4))
    # cajas de fruta en la acera
    for k, (x, fr) in enumerate(((955, 'Naranja'), (993, 'Lima'))):
        rigid['cuerpo'].append(bloque(sh, c, f'Tienda.caja{k}', x - 17, x + 17, BOT - 20, BOT, DF - 34, DF - 4, 'Madera', 1.5))
        for j in range(5):
            for i in range(2):
                rigid['cuerpo'].append(vh.ball(sh, c, f'Tienda.fruta{k}{j}{i}', x - 12 + 6 * j, BOT - 21, DF - 28 + 12 * i + 3 * (j % 2), 4.2, mat=fr if (j + i) % 3 else 'Fruta', seg=10))

    bones = [('raiz', (868, BOT, 0), (868, BOT - 30, 0), None),
             ('cuerpo', (868, BOT, 0), (868, ATOP, 0), 'raiz'),
             ('toldo', (868, HY, HDd), (868, HY, HDd - 20), 'cuerpo'),
             ('puerta', (hinge[0], BOT - 8, hinge[2]), (hinge[0], DOOR[1], hinge[2]), 'cuerpo')]
    arm = lv.armature(sh, c, 'Tienda', bones)
    colgar(arm, rigid, 'Tienda')

    idle = lv.Clip(arm, 'Idle', 72)                             # respira y el toldo se mece con la brisa
    breathe(idle, 'cuerpo')
    idle.rotate('toldo', lambda t: [('X', wave(t, 2.5, 2))])
    idle.bake(sh)

    walk = lv.Clip(arm, 'Caminar', 24)
    bounce(walk, 'cuerpo')
    walk.rotate('toldo', lambda t: [('X', wave(t, 4, 1, 0.1))])
    walk.bake(sh)

    act = lv.Clip(arm, 'Accion', 72)                            # el toldo aletea y se abre la puerta: ¡bienvenidos!
    flap = lambda t: 14 * math.sin(2 * math.pi * 5 * t) * smoothstep(0, 0.06, t) * (1 - smoothstep(0.55, 0.9, t))
    act.rotate('toldo', lambda t: [('X', flap(t))])
    act.rotate('puerta', lambda t: [('Z', -85 * lift(t, 0.1, 0.28, 0.72, 0.9))])
    sq = lambda t: lift(t, 0.0, 0.05, 0.06, 0.12)
    act.scale('cuerpo', lambda t: (1 + 0.02 * sq(t), 1 + 0.02 * sq(t), 1 - 0.04 * sq(t)))
    act.bake(sh)
    return c, arm


# =============================================================================
def main():
    lv.reset_scene()
    materials()
    sh = lv.Sheet('comunidad')
    sh.S, sh.OX, sh.OY = 1 / K, 0.0, 0.0                        # lámina por código: px = coordenada × 1240
    only = os.environ.get('LV_SOLO')                             # depuración: LV_SOLO=casa,carro
    makers = (('casa', casa), ('escuela', escuela), ('arbol', arbol), ('carro', carro),
              ('semaforo', semaforo), ('hospital', hospital), ('tienda', tienda))
    built = {name: fn(sh) for name, fn in makers if not only or name in only.split(',')}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'comunidad.blend'))
    for name, (coll, arm) in built.items():
        lv.export(coll, arm, os.path.join(OUT, f'{name}.glb'))


main()
