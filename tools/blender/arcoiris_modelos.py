"""
=============================================================================
 LÁMINA VIVA · «Los colores del arcoíris»: arcoíris, sol y dos nubes con esqueleto
-----------------------------------------------------------------------------
 Medidas tomadas de assets/ilustraciones/arcoiris.svg (px del SVG). Cada
 personaje tiene volumen de verdad, huesos y tres animaciones:
   Idle     brilla, respira, parpadea (bucle)
   Caminar  su forma de moverse en el sitio (bucle)
   Accion   su gesto propio (las franjas salen una a una, el sol late y gira,
            la nube salta y llueve), una vez

 Uso:  blender --background --factory-startup --python tools/blender/arcoiris_modelos.py
 Sale: assets/models/arcoiris/{arcoiris,sol,nube1,nube2}.glb + arcoiris.blend (editable)
=============================================================================
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import lv_blender as lv  # noqa: E402
from lv_blender import blink, ellipsoid, lift, smoothstep, surface_d, wave  # noqa: E402

OUT = os.path.join(lv.ROOT, 'assets', 'models', 'arcoiris')


def materials():
    lv.material('Ojo', (0.02, 0.015, 0.015, 1), 0.08)
    lv.material('Brillo', (1, 1, 1, 1), 0.1)
    lv.material('Boca', (0.05, 0.03, 0.03, 1), 0.4)
    lv.material('Gota', (0.45, 0.72, 1.0, 1), 0.1)


# =============================================================================
#  AYUDAS LOCALES
# =============================================================================
def lineas(obj, sh, seeds_for, reach=14):
    """Tras lv.paint: los vértices que caen sobre una línea negra INTERIOR del dibujo
    (boca, ojos…) recuperan su proyección directa, así la línea se ve nítida.
    Una línea es interior si hay zona del personaje a ambos lados (a ≤ reach px);
    el contorno exterior no lo cumple y sigue «pegado» a su zona (sin manchas negras)."""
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
        for j in np.where(inner)[0]:
            direct[idx[j]] = sh.uv_rc(R[j], C[j])
    uvl = me.uv_layers.active.data
    for li, loop in enumerate(me.loops):
        if loop.vertex_index in direct:
            uvl[li].uv = direct[loop.vertex_index]
    return len(direct)


def ease_back(x):
    """0 → 1 con un rebote al final (como en popup.js)."""
    x = max(0.0, min(1.0, x))
    return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


def tubo_surface(sh, coll, name, pts, r, mat, ell, lift_px=1.5):
    """Tubo pegado a la superficie de un elipsoide ell = (cx, cy, rx, ry, rd, d0)."""
    return lv.solid(sh, coll, name, 'tube', mat, pts=[(x, y, surface_d(*ell, x, y) - lift_px) for x, y in pts], r=r)


# =============================================================================
#  ARCOÍRIS (de pie como en el dibujo; se queda en su sitio)
# =============================================================================
CX, BASE = 620, 1000
BANDS = [495 - 50 * k for k in range(6)]                   # radio medio de cada franja (rojo → morado)


def arcoiris(sh):
    c = lv.collection('Arcoiris')
    bands = []
    for k, R in enumerate(BANDS):
        pts = [(CX + R * math.cos(math.pi * i / 48), BASE - R * math.sin(math.pi * i / 48), 0) for i in range(49)]
        b = lv.solid(sh, c, f'Arcoiris.franja{k}', 'tube', pts=pts, r=23.5)
        for v in b.data.vertices:                              # sección ovalada: más gruesa hacia el alumno
            v.co.y *= 1.55
        lv.paint(b, sh, [(CX, BASE - R)])
        bands.append(b)

    bones = [('arco', (CX, BASE, 0), (CX, BASE - 120, 0), None)]
    bones += [(f'franja{k}', (CX, BASE, 0), (CX, BASE - R, 0), 'arco') for k, R in enumerate(BANDS)]
    arm = lv.armature(sh, c, 'Arcoiris', bones)
    for k, b in enumerate(bands):
        lv.attach(b, arm, f'franja{k}')

    idle = lv.Clip(arm, 'Idle', 96)                            # se mece y brilla en ondas
    idle.rotate('arco', lambda t: [('Y', wave(t, 1.8, 1))])
    for k in range(6):
        idle.move(f'franja{k}', lambda t, k=k: (0, 0, 3 * wave(t, 1, 2, -k / 12)))
        idle.scale(f'franja{k}', lambda t, k=k: (lambda s: (s, 1 + 0.04 * wave(t, 1, 2, -k / 12), s))(1 + 0.012 * wave(t, 1, 2, -k / 12)))
    idle.bake(sh)

    dance = lv.Clip(arm, 'Caminar', 48)                        # las franjas saltan en ola
    dance.rotate('arco', lambda t: [('Y', wave(t, 4, 1))])
    dance.scale('arco', lambda t: (1 + 0.02 * wave(t, 1, 2), 1, 1 - 0.03 * wave(t, 1, 2)))
    for k in range(6):
        dance.move(f'franja{k}', lambda t, k=k: (0, 0, 14 * max(0.0, math.sin(2 * math.pi * (2 * t - k / 8)))))
    dance.bake(sh)

    pop = lv.Clip(arm, 'Accion', 72)                           # se esconde y las franjas salen una a una
    hide = lambda t: smoothstep(0.0, 0.12, t)

    def grow(t, k):
        j = 5 - k                                              # de dentro (morado) hacia fuera (rojo)
        s0 = 0.16 + j * 0.075
        return 0.02 + 0.98 * (ease_back((t - s0) / 0.16) if t > s0 else 0.0) if t > 0.12 else 1 - 0.98 * hide(t)
    for k in range(6):
        pop.scale(f'franja{k}', lambda t, k=k: (lambda s: (s, max(0.3, s), s))(max(0.02, grow(t, k))))
    pop.rotate('arco', lambda t: [('Y', wave(t, 4, 3) * lift(t, 0.72, 0.78, 0.92, 1.0))])
    pop.move('arco', lambda t: (0, 0, 18 * math.sin(math.pi * smoothstep(0.72, 0.86, t)) if t < 0.86 else 0))
    pop.bake(sh)
    return c, arm


# =============================================================================
#  SOL (cara redonda con rayos que giran)
# =============================================================================
SUN = (620, 270, 95, 95, 72, 0)
RAYS = [((596, 165), (620, 120), (644, 165)), ((677, 178), (726, 164), (712, 213)), ((725, 246), (770, 270), (725, 294)),
        ((712, 327), (726, 376), (677, 362)), ((644, 375), (620, 420), (596, 375)), ((563, 362), (514, 376), (528, 327)),
        ((515, 294), (470, 270), (515, 246)), ((528, 213), (514, 164), (563, 178))]


def sol(sh):
    c = lv.collection('Sol')
    face = lv.solid(sh, c, 'Sol.cara', 'ellipsoid', x=620, y=270, rx=95, ry=95, rd=72, seg=48)
    lv.paint(face, sh, [(620, 205)])
    lineas(face, sh, [(620, 205)], reach=16)                   # boca y ojos nítidos

    bones = [('sol', (620, 270, 0), (620, 170, 0), None),
             ('cara', (620, 270, 0), (620, 190, 0), 'sol'),
             ('rayos', (620, 270, 0), (620, 120, 0), 'sol'),
             ('boca', (620, 315, surface_d(*SUN, 620, 315)), (620, 315, surface_d(*SUN, 620, 315) - 20), 'cara')]
    for i, x in enumerate((588, 652)):
        dz = surface_d(*SUN, x, 252)
        bones.append((f'ojo{i}', (x, 252, dz), (x, 252, dz - 18), 'cara'))
    arm = lv.armature(sh, c, 'Sol', bones)
    lv.attach(face, arm, 'cara')

    for i, x in enumerate((588, 652)):
        for o in lv.eye(sh, c, f'Sol.ojo{i}', x, 252, 15.5, surface_d(*SUN, x, 252) + 3):
            lv.attach(o, arm, f'ojo{i}')
    for i, x in enumerate((565, 675)):
        ck = lv.solid(sh, c, f'Sol.mejilla{i}', 'ellipsoid', x=x, y=295, rx=13, ry=13, rd=3.5, d=surface_d(*SUN, x, 295) + 1.5, seg=16)
        lv.paint(ck, sh, [(x, 295)])
        lv.attach(ck, arm, 'cara')
    mouth = tubo_surface(sh, c, 'Sol.boca', lv.qbez((580, 298), (620, 332), (660, 298), 10), 3, 'Boca', SUN)
    lv.attach(mouth, arm, 'boca')
    for i, (b0, apex, b1) in enumerate(RAYS):
        mid = ((b0[0] + b1[0]) / 2, (b0[1] + b1[1]) / 2)
        half = math.dist(b0, b1) / 2
        # la base entra un poco hacia el centro para que el rayo «salga» de la cara al latir
        inner = (mid[0] + (mid[0] - apex[0]) * 0.25, mid[1] + (mid[1] - apex[1]) * 0.25)
        ray = lv.solid(sh, c, f'Sol.rayo{i}', 'cone', a=(*inner, 0), b=(*apex, 0), r=half, r2=2.5, flat=0.5, seg=16)
        cen = ((b0[0] + b1[0] + apex[0]) / 3, (b0[1] + b1[1] + apex[1]) / 3)
        lv.paint(ray, sh, [cen])
        lv.attach(ray, arm, 'rayos')

    idle = lv.Clip(arm, 'Idle', 192)                           # los rayos giran despacio y laten
    idle.rotate('rayos', lambda t: [('Y', -360 * t)])
    idle.scale('rayos', lambda t: (lambda s: (s, 1, s))(1 + 0.05 * wave(t, 1, 8)))
    idle.move('sol', lambda t: (0, 0, wave(t, 5, 2)))
    idle.scale('cara', lambda t: (1 + 0.015 * wave(t, 1, 4), 1, 1 - 0.015 * wave(t, 1, 4)))
    idle.rotate('cara', lambda t: [('Z', wave(t, 10, 1)), ('Y', wave(t, 4, 2))])
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.4, 0.03) * blink(t, 0.78, 0.03)))
    idle.scale('ojo1', lambda t: (1, 1, blink(t, 0.4, 0.03) * blink(t, 0.78, 0.03)))
    idle.bake(sh)

    fly = lv.Clip(arm, 'Caminar', 48)                          # se desplaza: rayos más rápidos y balanceo
    fly.rotate('rayos', lambda t: [('Y', -360 * t)])
    fly.rotate('sol', lambda t: [('Y', wave(t, 6, 1))])
    fly.move('sol', lambda t: (0, 0, 6 * abs(math.sin(2 * math.pi * t))))
    fly.scale('rayos', lambda t: (lambda s: (s, 1, s))(1 + 0.06 * wave(t, 1, 4)))
    fly.bake(sh)

    act = lv.Clip(arm, 'Accion', 72)                           # ¡gran latido! gira y sonríe
    big = lambda t: lift(t, 0.08, 0.3, 0.62, 0.85)
    pulse = lambda t: 1 + 0.22 * big(t) + 0.05 * wave(t, 1, 6) * big(t)
    act.scale('sol', lambda t: (pulse(t), pulse(t), pulse(t)))
    act.rotate('rayos', lambda t: [('Y', -720 * smoothstep(0.05, 0.9, t))])
    act.scale('rayos', lambda t: (lambda s: (s, 1, s))(1 + 0.18 * big(t)))
    act.scale('ojo0', lambda t: (1, 1, 1 - 0.4 * big(t))).scale('ojo1', lambda t: (1, 1, 1 - 0.4 * big(t)))
    act.scale('boca', lambda t: (1 + 0.35 * big(t), 1, 1 + 0.6 * big(t)))
    act.rotate('cara', lambda t: [('Y', wave(t, 8, 3) * big(t))])
    act.bake(sh)
    return c, arm


# =============================================================================
#  NUBES (la 2 es la 1 desplazada 820 px)
# =============================================================================
def nube(sh, name, dx):
    c = lv.collection(name)
    P = [(96 + dx, 1069, 70), (202 + dx, 1038, 100), (335 + dx, 1050, 75)]      # bultos del contorno
    parts = [ellipsoid(sh, f'b{i}', x, y, r, r, r * 0.72) for i, (x, y, r) in enumerate(P)]
    parts.append(ellipsoid(sh, 'base', 212 + dx, 1080, 168, 34, 62))
    body = lv.organic(f'{name}.cuerpo', parts, c, tris=7000)
    for v in body.data.vertices:                               # base plana, como en el dibujo
        x, y, d = sh.svg(v.co)
        if y > 1098:
            v.co = sh.W(x, 1098 + (y - 1098) * 0.3, d)

    seed = [(205 + dx, 1020)]
    F = (202 + dx, 1038, 100, 100, 72, 0)
    bones = [('nube', (210 + dx, 1110, 0), (210 + dx, 1030, 0), None)]
    bones += [(f'bulto{i}', (x, 1105, 0), (x, y - r, 0), 'nube') for i, (x, y, r) in enumerate(P)]
    for i, x in enumerate((185 + dx, 245 + dx)):
        dz = surface_d(*F, x, 1060)
        bones.append((f'ojo{i}', (x, 1060, dz), (x, 1060, dz - 16), 'bulto1'))
    drops = [(110 + dx + 50 * i, -18 + 12 * (i % 3)) for i in range(5)]
    bones += [(f'gota{i}', (x, 1060, d), (x, 1090, d), 'nube') for i, (x, d) in enumerate(drops)]
    arm = lv.armature(sh, c, name, bones)

    rules = {f'b{i}': (lambda i: lambda *a: {f'bulto{i}': 1})(i) for i in range(3)}
    rules['base'] = lambda *a: {'nube': 1}
    lv.skin(body, arm, lv.tag_weights(sh, body, rules), smooth_iters=12)
    lv.paint(body, sh, seed)
    lineas(body, sh, seed, reach=16)                           # ojos y sonrisa nítidos

    for i, x in enumerate((185 + dx, 245 + dx)):
        for o in lv.eye(sh, c, f'{name}.ojo{i}', x, 1060, 12.5, surface_d(*F, x, 1060) + 2):
            lv.attach(o, arm, f'ojo{i}')
    for i, (x, d) in enumerate(drops):                          # gotas escondidas dentro de la nube
        g = lv.solid(sh, c, f'{name}.gota{i}', 'ellipsoid', 'Gota', x=x, y=1062, rx=8, ry=12, rd=8, d=d, seg=14)
        tip = lv.solid(sh, c, f'{name}.punta{i}', 'cone', 'Gota', a=(x, 1056, d), b=(x, 1038, d), r=7, r2=0.5, seg=14)
        lv.attach(g, arm, f'gota{i}')
        lv.attach(tip, arm, f'gota{i}')

    idle = lv.Clip(arm, 'Idle', 72)                            # respira bulto a bulto
    idle.move('nube', lambda t: (0, 0, wave(t, 4, 1)))
    idle.rotate('nube', lambda t: [('Y', wave(t, 2, 1, 0.25))])
    for i in range(3):
        idle.scale(f'bulto{i}', lambda t, i=i: (1 + 0.03 * wave(t, 1, 1, -i / 3), 1 + 0.03 * wave(t, 1, 1, -i / 3), 1 + 0.07 * wave(t, 1, 1, -i / 3)))
    idle.scale('ojo0', lambda t: (1, 1, blink(t, 0.62))).scale('ojo1', lambda t: (1, 1, blink(t, 0.62)))
    idle.bake(sh)

    drift = lv.Clip(arm, 'Caminar', 36)                        # flota hacia delante, los bultos ondulan
    drift.rotate('nube', lambda t: [('Y', -5 + wave(t, 2, 1))])
    drift.move('nube', lambda t: (0, 0, wave(t, 5, 1)))
    for i in range(3):
        drift.scale(f'bulto{i}', lambda t, i=i: (1 - 0.04 * wave(t, 1, 2, -i / 4), 1, 1 + 0.1 * wave(t, 1, 2, -i / 4)))
    drift.bake(sh)

    rain = lv.Clip(arm, 'Accion', 72)                          # salta de alegría y deja caer gotitas
    sq = lambda t: lift(t, 0.02, 0.1, 0.12, 0.18) + 0.7 * lift(t, 0.38, 0.42, 0.44, 0.52)
    jump = lambda t: math.sin(math.pi * (t - 0.18) / 0.2) if 0.18 < t < 0.38 else 0.0
    rain.move('nube', lambda t: (0, 0, 45 * jump(t)))
    rain.scale('nube', lambda t: (1 + 0.1 * sq(t) - 0.04 * jump(t), 1 + 0.06 * sq(t), 1 - 0.16 * sq(t) + 0.08 * jump(t)))
    rain.scale('ojo0', lambda t: (1, 1, 1 - 0.6 * lift(t, 0.15, 0.2, 0.85, 0.95)))
    rain.scale('ojo1', lambda t: (1, 1, 1 - 0.6 * lift(t, 0.15, 0.2, 0.85, 0.95)))
    for i in range(3):
        rain.scale(f'bulto{i}', lambda t, i=i: (1, 1, 1 + 0.08 * wave(t, 1, 6, -i / 3) * lift(t, 0.45, 0.55, 0.9, 1.0)))
    for i in range(5):
        def fall(t, i=i):
            p = (t - 0.45 - 0.07 * (i % 3) - 0.03 * i) / 0.3
            return p if 0 < p < 1 else (-1 if p <= 0 else 2)
        rain.move(f'gota{i}', lambda t, f=fall: (0, 0, -(70 + 220 * f(t) ** 1.6) if 0 <= f(t) <= 1 else 0))
        rain.scale(f'gota{i}', lambda t, f=fall: (lambda s: (s, s, s))(1.0 if 0 <= f(t) <= 0.85 else max(0.01, (1 - f(t)) / 0.15) if 0.85 < f(t) <= 1 else 1.0))
    rain.bake(sh)
    return c, arm


def main():
    lv.reset_scene()
    materials()
    sh = lv.Sheet('arcoiris')
    built = {'arcoiris': arcoiris(sh), 'sol': sol(sh), 'nube1': nube(sh, 'Nube1', 0), 'nube2': nube(sh, 'Nube2', 820)}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'arcoiris.blend'))
    for name, (coll, arm) in built.items():
        lv.export(coll, arm, os.path.join(OUT, f'{name}.glb'))


main()
