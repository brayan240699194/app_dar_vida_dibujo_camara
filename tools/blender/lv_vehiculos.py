"""
=============================================================================
 LÁMINA VIVA · Piezas rígidas para vehículos (complemento de lv_blender.py)
-----------------------------------------------------------------------------
 Los vehículos no son cuerpos orgánicos: son cajas redondeadas, cilindros,
 velas y placas. Aquí están las formas que usan transportes_modelos.py y
 tren_modelos.py. Todas se construyen en px del SVG (x, y, d) con
 sh.W(), igual que el resto de la biblioteca, y quedan en coordenadas de hoja.

   loft()   sección que se desplaza a lo largo de X (fuselaje, casco, caldera)
   rbox()   caja de esquinas redondeadas con malla densa (para que el color
            de cada vértice caiga dentro de su zona del dibujo)
   lathe()  pieza de revolución alrededor de un eje vertical (chimenea, globo)
   slab()   polígono del dibujo con grosor (aleta, ala, banderín)
   sail()   triángulo de tela abombado (velas)
   glyph()  número en relieve ajustado a la caja de su zona en la lámina
=============================================================================
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import lv_blender as lv


# =============================================================================
#  MALLA BÁSICA
# =============================================================================
def auto(o, ang=35):
    """Sombreado suave con aristas vivas por ángulo (cilindros con tapas nítidas)."""
    lv.only(o)
    if ang:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang))
    else:
        bpy.ops.object.shade_flat()
    return o


def mesh(sh, coll, name, verts, faces, mat=lv.COLORABLE, ang=35):
    """Malla a partir de vértices (x, y, d) en px del SVG y caras (índices)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(sh.W(*v)) for v in verts], [], [tuple(f) for f in faces])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=sh.px(0.05))       # polos y tapas degeneradas
    bmesh.ops.dissolve_degenerate(bm, dist=sh.px(0.05), edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    me.materials.append(bpy.data.materials[mat])
    return auto(o, ang)


def cyl(sh, coll, name, a, b, r, mat=lv.COLORABLE, seg=20, r2=None):
    """Cilindro (o tronco de cono si r2) entre a=(x, y, d) y b=(x, y, d)."""
    if r2 is None:
        o = lv.solid(sh, coll, name, 'cylinder', mat, a=a, b=b, r=r, seg=seg)
    else:
        o = lv.solid(sh, coll, name, 'cone', mat, a=a, b=b, r=r, r2=r2, seg=seg)
    return auto(o, 40)


def ball(sh, coll, name, x, y, d, rx, ry=None, rd=None, mat=lv.COLORABLE, seg=20, rot=0):
    return lv.solid(sh, coll, name, 'ellipsoid', mat, x=x, y=y, d=d, rx=rx, ry=ry or rx, rd=rd or rx, seg=seg, rot=rot)


def transform(o, m):
    """Aplica una matriz (de mundo) a los vértices; las UV no cambian."""
    o.data.transform(m)
    o.data.update()
    return o


def rot_about(sh, o, x, y, d, axis, deg):
    """Gira la pieza alrededor de un eje del mundo que pasa por el punto (x, y, d) del SVG."""
    p = sh.W(x, y, d)
    return transform(o, Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-p))


def shift(sh, o, dx=0, dy=0, dd=0):
    """Desplaza la pieza dx, dy, dd px del SVG (dy positivo = hacia abajo en el dibujo)."""
    return transform(o, Matrix.Translation(Vector((sh.px(dx), sh.px(dd), -sh.px(dy)))))


def mirror_far(sh, o, cx, name=None):
    """Copia de la pieza al otro lado (d → −d), girada 180° para leerse bien desde atrás."""
    c = o.copy()
    c.data = o.data.copy()
    c.name = name or o.name + '.atras'
    for col in o.users_collection:
        col.objects.link(c)
    p = sh.W(cx, 0, 0)
    return transform(c, Matrix.Translation(Vector((p.x, 0, 0))) @ Matrix.Diagonal((-1, -1, 1, 1)) @ Matrix.Translation(Vector((-p.x, 0, 0))))


def join(objs, name):
    # Todas las piezas con una sola capa UV llamada igual: al unirlas, Blender junta las capas
    # por nombre; si alguna no la tiene (o se llama distinto) sus caras pierden el color.
    for o in objs:
        if o.type != 'MESH':
            continue
        uv = o.data.uv_layers
        if not uv:
            uv.new(name='UVMap')
        uv.active.name = 'UVMap'
        for extra in [l for l in uv if l.name != 'UVMap']:
            uv.remove(extra)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


# =============================================================================
#  SECCIONES Y LOFT
# =============================================================================
def rr_point(A, B, r, s):
    """Punto s ∈ [0, 1) del perímetro de un rectángulo redondeado (semiejes A en d, B en y).
    Empieza arriba en el centro y va hacia el alumno (−d). Devuelve (dd, dy)."""
    A, B = max(A, 1e-4), max(B, 1e-4)
    r = max(0.0, min(r, A, B))
    a, b = A - r, B - r
    q = math.pi / 2
    segs = [
        (a, lambda u: (-a * u, -B)),
        (r * q, lambda u: (-a - r * math.sin(q * u), -b - r * math.cos(q * u))),
        (2 * b, lambda u: (-A, -b + 2 * b * u)),
        (r * q, lambda u: (-a - r * math.cos(q * u), b + r * math.sin(q * u))),
        (2 * a, lambda u: (-a + 2 * a * u, B)),
        (r * q, lambda u: (a + r * math.sin(q * u), b + r * math.cos(q * u))),
        (2 * b, lambda u: (A, b - 2 * b * u)),
        (r * q, lambda u: (a + r * math.cos(q * u), -b - r * math.sin(q * u))),
        (a, lambda u: (a - a * u, -B)),
    ]
    total = sum(L for L, _ in segs)
    t = (s % 1.0) * total
    for L, f in segs:
        if t <= L or f is segs[-1][1]:
            return f(t / L if L > 1e-9 else 0.0)
        t -= L
    return segs[-1][1](1.0)


def loft(sh, coll, name, xs, ring, mat=lv.COLORABLE, ang=35, caps=True):
    """Superficie que une secciones a lo largo de X. ring(x) → [(y, d), …] (mismo nº de puntos)."""
    rings = [ring(x) for x in xs]
    N = len(rings[0])
    verts = [(x, y, d) for x, R in zip(xs, rings) for y, d in R]
    faces = []
    for s in range(len(xs) - 1):
        for k in range(N):
            a, b = s * N + k, s * N + (k + 1) % N
            faces.append((a, b, b + N, a + N))
    if caps:
        for s in (0, len(xs) - 1):
            pts = verts[s * N:(s + 1) * N]
            verts.append(tuple(sum(p[i] for p in pts) / N for i in range(3)))
            ci = len(verts) - 1
            faces += [(s * N + k, s * N + (k + 1) % N, ci) for k in range(N)]
    return mesh(sh, coll, name, verts, faces, mat, ang)


def end_stations(x0, x1, re, step, n_end=5):
    """Estaciones a lo largo de X: densas en los extremos redondeados, cada `step` px en medio."""
    xs = [x0 + re * (1 - math.cos(math.pi / 2 * i / n_end)) for i in range(n_end)]
    a, b = x0 + re, x1 - re
    n = max(1, int(math.ceil((b - a) / step)))
    xs += [a + (b - a) * i / n for i in range(n + 1)]
    xs += [x1 - re * (1 - math.cos(math.pi / 2 * i / n_end)) for i in range(n_end - 1, -1, -1)]
    return xs


def rbox(sh, coll, name, x0, x1, top, bot, hd, r=10, re=None, step=14, dc=0, N=None, mat=lv.COLORABLE, ang=40, n_end=5):
    """Caja de esquinas redondeadas: x0..x1, top..bot (px del SVG), media profundidad hd.
    r = radio de las aristas a lo largo de X; re = radio de los extremos (delante/detrás)."""
    re = r if re is None else re
    B = (bot - top) / 2
    yc = (top + bot) / 2
    if N is None:
        N = max(12, int(round(4 * (hd + B) / step / 4)) * 4)

    def ring(x):
        dist = min(x - x0, x1 - x)
        e = re - math.sqrt(max(0.0, re * re - (re - dist) ** 2)) if dist < re else 0.0
        return [(yc + dy, dc + dd) for dd, dy in (rr_point(hd - e, B - e, r - e, k / N) for k in range(N))]
    return loft(sh, coll, name, end_stations(x0, x1, re, step, n_end), ring, mat, ang)


def lathe(sh, coll, name, cx, dc, prof, seg=24, mat=lv.COLORABLE, ang=40):
    """Pieza de revolución alrededor del eje vertical x=cx, d=dc. prof: [(radio, y), …] de arriba abajo."""
    verts, faces = [], []
    for r, y in prof:
        verts += [(cx + r * math.cos(2 * math.pi * k / seg), y, dc + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    for s in range(len(prof) - 1):
        for k in range(seg):
            a, b = s * seg + k, s * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    for s in (0, len(prof) - 1):
        if prof[s][0] > 1e-6:                                   # tapa plana
            verts.append((cx, prof[s][1], dc))
            faces += [(s * seg + k, s * seg + (k + 1) % seg, len(verts) - 1) for k in range(seg)]
    return mesh(sh, coll, name, verts, faces, mat, ang)


def slab(sh, coll, name, pts, d0, d1, mat=lv.COLORABLE, bevel=0.0, ang=30):
    """Polígono del dibujo (x, y) con grosor de d0 a d1; bisel opcional (px)."""
    n = len(pts)
    verts = [(x, y, d0) for x, y in pts] + [(x, y, d1) for x, y in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh(sh, coll, name, verts, faces, mat, 0)
    if bevel:
        bv = o.modifiers.new('bisel', 'BEVEL')
        bv.width, bv.segments, bv.limit_method = sh.px(bevel), 2, 'ANGLE'
        lv.only(o)
        bpy.ops.object.modifier_apply(modifier=bv.name)
    tri = o.modifiers.new('tri', 'TRIANGULATE')                # polígonos cóncavos: triángulos estables
    lv.only(o)
    bpy.ops.object.modifier_apply(modifier=tri.name)
    return auto(o, ang)


def sail(sh, coll, name, tri, billow=12, thick=3, n=8, mat=lv.COLORABLE):
    """Vela triangular (3 puntos del dibujo) abombada `billow` px hacia d negativo (alumno)."""
    A, B, C = [Vector(p) for p in tri]
    idx, verts = {}, []
    for side, sgn in ((0, -1), (1, 1)):
        for i in range(n + 1):
            for j in range(n + 1 - i):
                u, v = i / n, j / n
                p = A + (B - A) * u + (C - A) * v
                w = 27 * u * v * (1 - u - v)                     # 0 en el borde, 1 en el centro
                idx[side, i, j] = len(verts)
                verts.append((p.x, p.y, -billow * w + sgn * thick / 2))
    faces = []
    for side in (0, 1):
        for i in range(n):
            for j in range(n - i):
                f = [idx[side, i, j], idx[side, i + 1, j], idx[side, i, j + 1]]
                faces.append(f if side else f[::-1])
                if i + j < n - 1:
                    g = [idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1]]
                    faces.append(g if side else g[::-1])
    border = [(i, 0) for i in range(n)] + [(n - j, j) for j in range(n)] + [(0, n - j) for j in range(n)]
    for k in range(len(border)):
        (i0, j0), (i1, j1) = border[k], border[(k + 1) % len(border)]
        faces.append((idx[0, i0, j0], idx[0, i1, j1], idx[1, i1, j1], idx[1, i0, j0]))
    return mesh(sh, coll, name, verts, faces, mat, 50)


def spokes(sh, coll, name, x, y, d, r0, r1, n=6, w=5, t=4, mat='Metal', phase=0.0):
    """Radios de rueda (cajitas) en el plano XZ, centrados en (x, y) a profundidad d."""
    verts, faces = [], []
    for k in range(n):
        a = 2 * math.pi * (k / n + phase)
        ux, uy = math.cos(a), math.sin(a)
        px, py = -uy, ux
        base = len(verts)
        for rr, ww in ((r0, w), (r1, w)):
            for s in (-1, 1):
                for dd in (-t / 2, t / 2):
                    verts.append((x + ux * rr + px * ww / 2 * s, y + uy * rr + py * ww / 2 * s, d + dd))
        # 8 vértices: [r0/r1][lado][prof]
        q = lambda a, b, c, e: (base + a, base + b, base + c, base + e)
        faces += [q(0, 1, 3, 2), q(4, 6, 7, 5), q(0, 4, 5, 1), q(2, 3, 7, 6), q(0, 2, 6, 4), q(1, 5, 7, 3)]
    return mesh(sh, coll, name, verts, faces, mat, 0)


# =============================================================================
#  COLOR Y NÚMEROS
# =============================================================================
def region_box(sh, seeds):
    """Caja (x0, y0, x1, y1) en px del SVG de la zona blanca de las semillas (sin erosionar)."""
    m, _ = sh.region(list(seeds), erode=0)
    rr, cc = np.where(m)
    X = lambda c: (c / sh.R - sh.OX) / sh.S
    Y = lambda r: (r / sh.R - sh.OY) / sh.S
    return X(cc.min()), Y(rr.min()), X(cc.max()), Y(rr.max())


def glyph(sh, coll, name, ch, box, d0, d1, mat=lv.COLORABLE):
    """Número/letra en relieve: el texto de Blender se estira a la caja (x0, y0, x1, y1) y de d0 a d1."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = ch
    cu.extrude = 0.12
    cu.resolution_u = 3
    o = bpy.data.objects.new(name, cu)
    coll.objects.link(o)
    lv.only(o)
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object
    o.name = name
    me = o.data
    P = np.array([v.co[:] for v in me.vertices])
    lo, hi = P.min(0), P.max(0)
    x0, y0, x1, y1 = box
    a, b = sh.W(x0, y1, d0), sh.W(x1, y0, d1)                    # (izq, abajo, delante) y (der, arriba, detrás)
    for v, p in zip(me.vertices, P):
        k = (p - lo) / np.maximum(hi - lo, 1e-9)
        v.co = (a.x + (b.x - a.x) * k[0], a.y + (b.y - a.y) * k[2], a.z + (b.z - a.z) * k[1])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(bpy.data.materials[mat])
    return auto(o, 30)


def tri_count(coll):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.all_objects if o.type == 'MESH')


def hang(arm, rigid, prefix):
    """Une las piezas de cada hueso en un solo objeto (menos llamadas de dibujo en el móvil)
    y lo cuelga de su hueso. rigid: {hueso: [objetos]}."""
    for bone, objs in rigid.items():
        if not objs:
            continue
        o = join(objs, f'{prefix}.{bone}') if len(objs) > 1 else objs[0]
        o.data.name = o.name
        lv.attach(o, arm, bone)


def paint_at(obj, sh, seeds, where):
    """Como lv.paint, pero cada vértice toma el color del punto where(x, y, d) → (x', y') del SVG
    en vez de su proyección de frente. Sirve para que una superficie grande lea su color en una
    franja limpia de su zona (sin cruzar ventanas, rayas ni contornos del dibujo)."""
    me = obj.data
    mw = obj.matrix_world
    inv = mw.inverted()
    keep = [v.co.copy() for v in me.vertices]
    for v in me.vertices:
        x, y, d = sh.svg(mw @ v.co)
        v.co = inv @ sh.W(*where(x, y, d), d)
    lv.paint(obj, sh, seeds)
    for v, co in zip(me.vertices, keep):
        v.co = co
    me.update()
