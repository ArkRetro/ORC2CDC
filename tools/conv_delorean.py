"""DeLorean (DMC-12 con el equipo de Regreso al futuro II) del STL montado R2 a ORD7, en la ficha 10.

Uso: python3 -I tools/conv_delorean.py DeLorean_montado_R2.stl <COCHE10.DAT de antes> salida/ --ferrari <COCHE00.DAT> [--reflejo leve]
Escribe salida/COCHE10.DAT (menú y Salón) y salida/COCHE10L.DAT (carrera). Requiere numpy,
scipy, Pillow y fast-simplification (pip install fast-simplification; solo para convertir).
El donante (el COCHE10.DAT de antes: el 328 GTS) aporta los parámetros de ANI1; la
carrocería es de planos (delorean_carroceria, ronda 6); el equipo de la película, el interior y las ruedas
salen del STL; la pintura y el reflejo, del F430 de los datos del usuario (--ferrari). Presupuesto (docs/DELOREAN.md):
ligero <= 8000 vértices y 900 mallas, normal <= 10500 y 1000, texturas <= 100 KB.
Repetible byte a byte con el mismo STL (comprobado por su SHA-256).
"""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import delorean_cabina
import delorean_carroceria as carroceria
import delorean_luz
import delorean_atlas
import delorean_exterior as exterior
import delorean_luces as luces
import conv_coche
import conv_stl_coche as native
import stl_malla as mesh


# Identificadores de componentes conexos del STL R2, ordenados por su primer
# vértice en orden lexicográfico. Cada rueda tiene su propio eje en ANI1.
WHEELS = {4: 8, 22: 9, 3: 10, 21: 11}
BUJES = {5: 3, 6: 4, 19: 21, 20: 22}
BUDGET = [1750, 900, 280, 280, 280, 80, 80, 40, 150, 500, 60, 260,
          140, 50, 80, 80, 32, 260, 280, 80, 80, 280, 280]   # (ronda 11: los asientos, 11 y 17, de 100 a 260)
MAX_TIRA = 256          # la demo no dibuja más de 256 vértices por tira
MALLAS = (1000, 1080)    # mallas como mucho: ligero (carrera) y normal (menú); cada unión cuesta 2 vértices
LIGERO = 0.39           # fracción del presupuesto de triángulos en el ligero
SOURCE_HASH = '305382c6c37998a7c70624bb3a3e4ed30c52fdfafab8e27672213dfdf407da7d'


def parts(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("Este perfil de componentes corresponde al STL R2 suministrado")
    vertices, faces = mesh.suelda(mesh.lee_stl(path))
    graph = coo_matrix((np.ones(faces.size, bool),
                        (faces.ravel(), faces[:, [1, 2, 0]].ravel())),
                       shape=(len(vertices), len(vertices)))
    count, labels = connected_components(graph, directed=False)
    if count != len(BUDGET):
        raise ValueError(f"Se esperaban 23 componentes, encontrados {count}")
    face_labels = labels[faces[:, 0]]
    return [mesh.compacta(vertices, faces[face_labels == i]) for i in range(count)]


def plate(model, prof):
    """Placa personalizada. Crear el atlas sin copiar píxeles de la referencia."""
    from PIL import Image, ImageDraw
    import fuentes
    scale = 4
    image = Image.new("RGBA", (256 * scale, 128 * scale), "#e8e7df")
    draw = ImageDraw.Draw(image)
    def label(text, y, height, color, width):
        font = fuentes.cargar("DejaVuSans-Bold.ttf", height * scale)
        left, top, right, bottom = font.getbbox(text)
        mask = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(mask).text((-left, -top), text, font=font, fill=255)
        mask = mask.resize((width * scale, height * scale), Image.Resampling.LANCZOS)
        image.paste(color, ((256 - width) * scale // 2, y * scale), mask)
    draw.ellipse((111*scale, 5*scale, 145*scale, 39*scale), fill="#e39328")
    label("CALIFORNIA", 11, 16, "#932c24", 134)
    label("BLOSTETIME", 44, 58, "#162a50", 228)
    # 128x32 (8 KB de VRAM): la placa es de 2:1 y cada texel queda el doble de alto.
    rgba = np.asarray(image.resize((128, 32), Image.Resampling.LANCZOS))
    texture = model.textura_rgba("BLOSTETIME", rgba, 0, 1)
    # Hueco central medido en el STL, por encima del paragolpes trasero.
    native._cuad(model, 0, texture,
                 [(-.1525, .779, prof(.15, .779) + .013), (.1525, .779, prof(.15, .779) + .013),
                  (.1525, .6265, prof(.15, .6265) + .013), (-.1525, .6265, prof(.15, .6265) + .013)],
                 0xffffffff, [(0, 0), (1, 0), (1, 1), (0, 1)])


def kit_trasero(vertices, faces, ratio):
    """(ronda 6) Del módulo trasero del STL solo queda el equipo de la cubierta (bobinas, cajas, tubos), entre los
    contrafuertes de la carrocería nueva; los conductos, el reactor y Mr. Fusion se rehacen aparte (delorean_exterior) y
    la chapa es la de delorean_carroceria."""
    import fast_simplification
    x, y, z = vertices[faces].mean(axis=1).T
    duct = (np.abs(x) > .18) & (np.abs(x) < .55) & (y > .79) & (z > 1.51)
    fusion = (np.abs(x) < .151) & (y > 1.085) & (z > 1.38) & (z < 1.70)
    deck = (np.abs(x) < .60) & (z > .66) & (z < 1.77) & (y > .80) & ~duct & ~fusion
    points, triangles = mesh.compacta(vertices, faces[deck])
    target = int(900 * ratio)
    if len(triangles) > target:
        points, triangles = fast_simplification.simplify(points, triangles, target_count=target)
    cell = max(np.ptp(points, axis=0)) / 250
    while len(triangles) > 3 * target:
        points, triangles = mesh.agrupa(points, triangles, cell, plano_x=False)
        cell *= 1.35
    if len(triangles) > target:
        points, triangles, _ = mesh.simplifica(points, triangles, np.zeros(len(triangles), int), target, plano_x=False)
    return points, triangles


def kit_lateral(model, source, mapas, ratio):
    """(ronda 8) El equipo adosado a la chapa (cables y conductos de los costados, cajas de las aletas delanteras,
    retrovisores) sacado del STL: las caras que sobresalen más de 1 cm de la superficie limpia del costado
    (delorean_mapas.residuo), por componentes conexas; lo menudo (menos de 12 cm2: tornillos) fuera; cada componente
    diezmada aparte con su parte del presupuesto, su base hundida 1,5 cm en la chapa (sin huecos) y las normales
    transferidas de las caras originales cercanas (2 cm). Devuelve (V, F) para las sombras."""
    import fast_simplification
    from scipy.spatial import cKDTree
    V_all, F_all = [], []
    base = 0
    for i in (0, 1, 2, 18):
        v, f = source[i]
        v = v * [1, 1, -1]
        f = np.ascontiguousarray(f[:, ::-1])
        C = v[f].mean(axis=1)
        x, y, z = C.T
        r = mapas.residuo(C)                                            # (la chapa suave: delorean_lofting)
        sel = np.isfinite(r) & (r > .010) & (y > .10) & (y < 1.02)
        sel &= ~((np.abs(x) < .62) & (z > .55) & (y > .78))            # la cubierta (kit_trasero)
        sel &= ~((y > .78) & (z > 1.50))                               # conductos traseros y reactor (aparte)
        # (ronda 8b) Solo las piezas que se reconocen en las fotos: el conducto tras la puerta y su bajada al paso de
        # rueda, las cajas de las aletas delanteras, los retrovisores y el cableado del estribo; lo demás del residuo
        # (restos y astillas de la impresión) fuera.
        zona = (((z > .50) & (z < 1.60) & (y > .18)) | ((z < -1.85) & (y > .28) & (y < .62))
                | ((z > -.72) & (z < -.42) & (y > .78)))                      # (ronda 9: sin el cableado bajo el estribo: colgaba)
        sel &= zona
        if not sel.any():
            continue
        V_all.append(v); F_all.append(f[sel] + base); base += len(v)
    V = np.concatenate(V_all); F = np.concatenate(F_all)
    V, F = mesh.compacta(V, F)
    graph = coo_matrix((np.ones(F.size, bool), (F.ravel(), F[:, [1, 2, 0]].ravel())), shape=(len(V), len(V)))
    n_comp, labels = connected_components(graph, directed=False)
    Nf, A = mesh.normales_cara(V, F)
    arbol = cKDTree(V[F].mean(axis=1))
    area_c = np.bincount(labels[F[:, 0]], weights=A, minlength=n_comp)
    grandes = np.flatnonzero((area_c >= .0012) & (area_c <= .07))   # (más de 7 dm2 es chapa: aletas, paragolpes)
    total = area_c[grandes].sum()
    objetivo = 740 if ratio == 1 else 250
    salida_v, salida_f = [], []
    for c in grandes:
        fc = F[labels[F[:, 0]] == c]
        pv, pf = mesh.compacta(V, fc)
        t = int(max(6, objetivo * area_c[c] / total))
        if len(pf) > t:
            pv, pf = fast_simplification.simplify(pv.astype(np.float32), pf.astype(np.int64), target_count=t)
            pv = pv.astype(float)
        if len(pf) > 2 * t:                 # (piezas de impresión abiertas: el colapso se queda corto)
            pv, pf, _ = mesh.simplifica(pv, pf, np.zeros(len(pf), int), t, plano_x=False)
        if len(pf) == 0:
            continue
        rv = mapas.residuo(pv)
        hundir = np.isfinite(rv) & (rv < .02)
        pv[hundir, 0] -= np.sign(pv[hundir, 0]) * .015
        # Normales: media por área de las caras originales a menos de 2 cm.
        N = np.zeros_like(pv)
        for k, vecinas in enumerate(arbol.query_ball_point(pv, .02)):
            if vecinas:
                N[k] = (Nf[vecinas] * A[vecinas, None]).sum(0)
        g, _ = mesh.normales_cara(pv, pf)
        for k in range(3):
            np.add.at(N, pf[:, k], g * 1e-6)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        y_med, z_med = pv[:, 1].mean(), pv[:, 2].mean()
        negro = abs(z_med + .55) < .12 and y_med > .78                 # los retrovisores
        rgb = np.array((44, 45, 46) if negro else (92, 94, 96), float)
        luz = np.clip(.60 + .40 * (N @ native.LUZ), .3, 1.1)
        col = np.clip(luz[:, None] * rgb, 0, 255).astype(np.uint32)
        colores = 0xff000000 | (col[:, 0] << 16) | (col[:, 1] << 8) | col[:, 2]
        for strip in mesh.tiras(pf):
            model.malla(0, -1, pv[strip], colores[strip])
        salida_v.append(pv); salida_f.append(pf + sum(len(q) for q in salida_v[:-1]))
    return (np.concatenate(salida_v), np.concatenate(salida_f)) if salida_v else None


def zaga_horneada(model, lof, prof):
    """(ronda 9) el escalón de arriba del paragolpes trasero con su rótulo en relieve, horneado del STL: render
    ortográfico de la zaga (el mapa en bruto, z máxima por píxel) sombreado por su gradiente, en el gris oscuro del
    paragolpes; 256 x 32 VQ. Se pega sobre la superficie de la zaga (prof)"""
    from scipy.ndimage import gaussian_filter, map_coordinates
    import vq
    mapa = lof.mapas.zaga
    x0, x1, y0, y1 = -.80, .80, .455, .585
    W, H = 256, 32
    yy, xx = np.mgrid[y1:y0:complex(0, H * 2), x1:x0:complex(0, W * 2)]
    # (ronda 10) El modelo es el STL con la z invertida (un espejo): el relieve del rótulo, muestreado en la misma x,
    # salía al revés. Se muestrea en -x (la zaga es simétrica; el rótulo, no).
    ij = np.stack(((-xx - mapa.lo[0]) / .004, (yy - mapa.lo[1]) / .004))
    h = mapa.crudo.copy()
    h[~np.isfinite(h)] = np.nanmin(np.where(np.isfinite(h), h, np.inf))
    from scipy.ndimage import grey_closing
    z = map_coordinates(gaussian_filter(grey_closing(h, size=(3, 3)), 1.4), ij, order=1)
    gy, gx = np.gradient(z, (y1 - y0) / (H * 2), (x1 - x0) / (W * 2))
    luz = np.clip(.72 + 2.2 * (gy * .55 - gx * .25), .35, 1.25)
    hundido = np.clip((np.median(z) - z) / .01, 0, 1)
    g = np.clip(68 * luz * (1 - .45 * hundido), 18, 170)
    from PIL import Image
    a = np.asarray(Image.fromarray(g.astype(np.uint8)).resize((W, H), Image.Resampling.LANCZOS)).astype(float)
    rgba = np.full((H, W, 4), 255, np.uint8)
    rgba[..., 0] = np.clip(a, 0, 255); rgba[..., 1] = np.clip(a + 2, 0, 255); rgba[..., 2] = np.clip(a + 4, 0, 255)
    datos, _ = vq.codifica(rgba, 1, tiempo=float('inf'))
    tex = model.textura('zaga horneada', W, H, (255 << 16) | 0x101, 0, datos)
    xs = np.linspace(x0, x1, 9)
    for ya, yb in ((y1, y0),):
        P = [p for x in xs for p in ((x, ya, prof(x, ya) + .006), (x, yb, prof(x, yb) + .006))]
        # (vista desde detrás: la x del coche crece hacia la izquierda; la imagen va al revés para leer el rótulo)
        uv = [p for x in xs for p in (((x1 - x) / (x1 - x0) * (W - 1) / W + .5 / W, .5 / H), ((x1 - x) / (x1 - x0) * (W - 1) / W + .5 / W, 1 - .5 / H))]
        model.malla(0, tex, P, 0xffffffff, uv=uv)


def sigue_chapa(model, desde, campo):
    """(ronda 9) las mallas emitidas desde `desde` (cristales y sus marcos) siguen a la chapa ajustada al STL"""
    if campo is None:
        return
    for m in model.mallas[desde:]:
        v = m['v']
        P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
        P += campo(P)
        v['x'], v['y'], v['z'] = P[:, 0], P[:, 1], P[:, 2]


def quita_texturas(model):
    """(ronda 7) fuera las texturas que no usa ninguna malla (en el normal, la de los instrumentos de la vista 1)"""
    usadas = sorted({m['tex'] for m in model.mallas if m['tex'] >= 0})
    nuevo = {t: k for k, t in enumerate(usadas)}
    model.tex = [model.tex[t] for t in usadas]
    model._tk = {c: nuevo[t] for c, t in model._tk.items() if t in nuevo}
    for m in model.mallas:
        if m['tex'] >= 0:
            m['tex'] = nuevo[m['tex']]


def junta_tiras(model, objetivo):
    """Une tiras opacas consecutivas con la misma textura, pieza, grupo y material
    CEX2 repitiendo dos vértices (triángulos degenerados; la demo no descarta
    caras). Menos cabeceras de malla y menos envíos por cuadro."""
    salida, abiertas = [], {}
    # Cada unión cuesta dos vértices: solo las necesarias para bajar a `objetivo` mallas.
    sobran = len(model.mallas) - objetivo
    for malla in model.mallas:
        if malla['kit'] is not None or malla['lista'] != 0:
            salida.append(malla)
            continue
        clave = (malla['tex'], malla['nodo'], malla['grupo'], malla['esp'])
        actual = abiertas.get(clave)
        if sobran > 0 and actual is not None and len(actual['v']) + 2 + len(malla['v']) <= MAX_TIRA:
            sobran -= 1
            a, b = actual['v'], malla['v']
            actual['v'] = np.concatenate((a, a[-1:], b[:1], b))
            if actual['vd'] is not None:
                a, b = np.asarray(actual['vd']), np.asarray(malla['vd'])
                actual['vd'] = np.concatenate((a, a[-1:], b[:1], b))
            continue
        malla = dict(malla)
        abiertas[clave] = malla
        salida.append(malla)
    model.mallas = salida


def alto(model):
    """Altura del coche (el techo de la pieza 0 sobre el suelo), en la cola KT2:
    el turbo boost comprueba con ella que el coche cabe en la cima del salto."""
    ys = [m['v']['y'] for m in model.mallas if (m['nodo'] >> 8) == 0]
    return float(np.ceil(np.concatenate(ys).max() * 100) / 100)


def alma_conducto(model, ruta):
    """(ronda 10) el alma oscura entre el conducto plateado y la chapa: el tubo va separado del costado y, desde arriba,
    se veía el fondo entre los dos (huecos de delorean_huecos)"""
    for lado in (-1, 1):
        P = []
        R = np.array(ruta, float)
        t = np.linspace(0, len(R) - 1, 11)
        R = np.column_stack([np.interp(t, np.arange(len(R)), R[:, k]) for k in range(3)])
        for x, y, z in R:
            yc = float(carroceria.cintura(z))
            if y < yc:                      # (bajo la cintura: hasta dentro del costado, a la misma altura)
                P += [(lado * x, y, z), (lado * min(float(carroceria.costado_x(y, z)) - .015, x - .02), y - .004, z)]
            else:                           # (por encima: en diagonal hasta debajo de la arista, ya dentro de la chapa)
                P += [(lado * x, y, z), (lado * (float(carroceria.arista(z)[0]) - .04), yc - .03, z)]
        model.malla(0, -1, P, 0xff1c1c1f)


def export(source, donor, ratio, ferrari, mapas=None, horno=None):
    """horno: (ronda 10) los mapas del STL solo para hornear texturas (rótulo de la zaga) con la chapa de planos"""
    # (pip install fast-simplification: solo para convertir; las pruebas no lo necesitan)
    import fast_simplification
    model = native.Sal()
    # (ronda 6) El material de los Ferrari grises del juego: el reflejo propio del F430 y su gris metalizado.
    environment, pintura, nitido = carroceria.mapa_ferrari(model, ferrari)
    anclas, chapa = carroceria.construye(model, environment, ratio, mapas, horneado=horno is not None)
    reflejo_cristal = carroceria.mapa_cristal(model, nitido)   # (los cristales sí son espejo: el mapa del F430 sin difuminar)
    luz = luces.textura(model)
    pivots = np.zeros_like(donor['pz'])
    body, wheels = [], []
    for i, (vertices, faces) in enumerate(source):
        # El STL tiene el morro en +Z, el motor en -Z. Conservar el lado del
        # volante. El cambio de base invierte la orientación de las caras.
        v = vertices * [1, 1, -1]
        f = np.ascontiguousarray(faces[:, ::-1], dtype=np.int32)
        if i in (11, 17):
            # Alinear el cojín con la cadera y adelantar la parte alta del respaldo.
            v[:,0] += -.040 if i == 11 else .040
            v[:,2] -= .100 + .095*np.clip((v[:,1]-.32)/.40,0,1)
            v[:,1] -= .125*np.clip((v[:,1]-.15)/.17,0,1)
        low, high = v.min(axis=0), v.max(axis=0)
        center = (low + high) / 2
        if i in (1, 2, 7, 8, 9, 10, 12, 14, 15, 16, 18):
            # (6b) Los suelos del STL (7, 10) bajaban casi al suelo: un suelo plano de la carroceria.
            # (ronda 6) El morro (1) y las puertas (2, 18) del STL los sustituye la carrocería de planos.
            # Suelo y volante de impresión sustituidos, ejes internos y una
            # pieza de 9 cm detrás de los asientos que no se ve desde ninguna cámara.
            continue
        if i in WHEELS:
            piece = WHEELS[i]
            pivots[piece, :3] = pivots[piece - 4, :3] = center
            wheels.append((*center, (high[1]-low[1])/2, (high[0]-low[0])/2))
            exterior.road_wheel(model,v,f,center,piece,ratio,luz if ratio < 1 else None)
            continue
        if i in BUJES:
            # La parte exterior del buje acompaña al portamangueta al plegarse.
            rueda = BUJES[i]
            rv = source[rueda][0]
            pivote = (rv.min(0) + rv.max(0)) * [.5,.5,-.5]
            f = f[np.abs(v[f].mean(axis=1)[:,0]) > abs(pivote[0])-.10]
            v,f = mesh.compacta(v,f)
            v,f = fast_simplification.simplify(v,f,target_count=int(BUDGET[i]*ratio))
            for strip in mesh.tiras(f):
                model.malla(0,-1,v[strip]-pivote,0xff3d4142,pieza=WHEELS[rueda]-4)
            continue
        # (ronda 7) El equipo de la cubierta sin el atlas (se veía a manchas): colores por zona, normales suavizadas
        # y la oclusión horneada al final (delorean_luz).
        tile = 32
        textured = False
        texture = -1
        target = int(BUDGET[i] * ratio) if not (i in (11, 17) and ratio < 1) else 50   # (ronda 11: asientos del ligero; ronda 14: 50)
        if i == 0:
            original_v, original_f = v, f
            v, f = kit_trasero(v, f, ratio)
            exterior.engine_deck(model, original_v, original_f, ratio)
            exterior.reactor(model, original_v, original_f, ratio)
            tiras = exterior.rear_lights(model, anclas['zaga'])
            if ratio < 1:                       # (freno y noche: solo en carrera; el normal es el del menú)
                luces.pilotos(model, luz, tiras)
        elif len(f) > target:
            v, f = fast_simplification.simplify(v, f, target_count=target)
        if i != 0 and len(f) > 2 * target:
            v, f, _ = mesh.simplifica(v, f, np.zeros(len(f), int), target)
        piece = 0
        body.append((v, f))
        normals, _ = mesh.normales_cara(v, f)
        centers = v[f].mean(axis=1)
        materials = np.zeros(len(f), int)
        if i in (11, 17):
            materials[:] = 4
        if i == 0:
            materials[:] = 5                                        # metal gris oscuro
            x_, y_, z_ = centers.T
            materials[(np.abs(x_) > .25) & (np.abs(x_) < .48) & (z_ > .76) & (z_ < .97) & (y_ > .88)] = 6   # las bobinas
            materials[(z_ > 1.70) & (y_ > .95)] = 7                 # rejillas y lamas (negro)
        axis = np.argmax(abs(normals), axis=1)
        sides = 2*axis + (normals[np.arange(len(f)),axis] > 0).astype(int)
        groups = materials*6 + (sides if textured else 0)
        for key in np.unique(groups):
            mat, side = divmod(key,6)
            group = f[groups == key]
            triangles, mapping, normals = mesh.normales(v, group, np.zeros(len(group), int), angulo=45.0)
            luminance = np.clip(.62 + .38 * (normals @ native.LUZ), .25, 1)
            base = [(124,) * 3, (190,) * 3, (43,) * 3, (150,) * 3, (138, 139, 136),   # (ronda 12: asientos de 105 a 138)
                     (92, 94, 96), (170, 34, 26), (34, 35, 36)][mat]
            rgb = np.rint(luminance[:, None] * np.array(base, float)).astype('uint32')
            colors = 0xff000000 | (rgb[:, 0] << 16) | (rgb[:, 1] << 8) | rgb[:, 2]
            for strip in mesh.tiras(triangles):
                points = v[mapping[strip]]
                if mat == 1:
                    model.malla(0, environment, points, 0xffededed, pieza=piece,
                                esp=(2, 0, 0), N=normals[strip])
                elif textured:
                    uv = delorean_atlas.uv(points, low, high, side, tile)
                    model.malla(0, texture, points, 0xffffffff, uv=uv, pieza=piece)
                else:
                    model.malla(0, -1, points, colors[strip], pieza=piece)
    # (ronda 14) los brazos de las ruedas plegadas (las piezas 8-11 de las ruedas y 4-7 de los bujes, en este orden)
    exterior.brazos(model, [pivots[p, :3] for p in (8, 9, 10, 11)], ratio)
    body.append(chapa)
    antes = len(model.mallas)
    exterior.side_glass(model, -1, reflejo_cristal)
    exterior.side_glass(model, 1, reflejo_cristal)
    luces.faros(model, luz, exterior.front_panel(model, anclas['morro'], frente=anclas.get('frente')))
    if mapas is not None:
        lateral = kit_lateral(model, source, mapas, ratio)
        if lateral is not None:
            body.append(lateral)
    exterior.rear_ducts(model)
    if ratio < 1:                           # (los brillos del vuelo: solo en carrera)
        luces.tiras_bajos(model, luz)
        luces.turbinas(model, luz)
        luces.llamas(model, luces.textura_llama(model), luz=luz)   # (ronda 11)
    # El conducto plateado de la cubierta al paso de rueda trasero (fotos 04, 05, 10), por fuera del costado.
    ruta = [(.56, .99, .70), (.76, .94, .92), (.90, .80, 1.20), (.95, .62, 1.46), (.94, .42, 1.58), (.90, .28, 1.60)]
    luces.conducto(model, luz if ratio < 1 else None, ruta, .031, 6 if ratio == 1 else 5,
                   tubo=mapas is None)   # (ronda 8: el tubo sale del STL con el equipo lateral; aquí solo su brillo)
    if mapas is None:
        alma_conducto(model, ruta)
    antes = len(model.mallas)
    exterior.windshield(model, reflejo_cristal)
    delorean_cabina.build(model,pivots,ratio,luz)
    plate(model, anclas['zaga'])
    if mapas is not None:
        zaga_horneada(model, mapas, anclas['zaga'])
    elif horno is not None:                 # (ronda 10) con la chapa de planos: sobre el escalón alto del paragolpes
        zaga_horneada(model, horno, lambda x, y: carroceria.Z_COLA + .040 - .003)
    if ratio == 1:
        # El normal solo se ve en el menú y el Salón: sin habitáculo de la vista 1
        # (pieza 13) ni volante móvil (pieza 1); por fuera se ve la copia de la pieza 0.
        model.mallas = [m for m in model.mallas if (m['nodo'] >> 8) not in (1, 13)]
    # (ronda 7) Oclusión ambiental horneada en los colores de vértice, como la luz horneada de los Ferrari.
    aditivas = {k for k, t in enumerate(model.tex) if t[2] & 0x400}
    delorean_luz.hornea(model, pivots, aditivas)
    quita_texturas(model)
    if os.environ.get('DELOREAN_CUENTA'):           # (diagnóstico: mallas y vértices antes de juntar)
        print('antes de juntar', len(model.mallas), sum(len(m['v']) for m in model.mallas))
    junta_tiras(model, MALLAS[ratio == 1])
    bv, bf = native.junta(body)
    shadows = native.volumenes(bv, wheels, F=bf)
    ghosts = native.volumenes(bv, wheels, F=bf, solape=0)
    head = struct.pack('<I6f', *donor['ani'])
    ani = b'ANI1' + struct.pack('<I', 69) + head + pivots.astype('<f4').tobytes()
    # El rótulo del HUD del vuelo largo (pedido: "no debe poner turbo boost debe poner Hover Conversión"), 256x16.
    rotulo = model.textura_rgba('boost', native.rotulo_boost(256, 16, 'HOVER CONVERSION'), 2, 2)
    banderas = (native.KIT_VOLANTE | native.KIT_COLOR_FIJO | native.KIT_META_SENTADOS
                | native.KIT_SALTO | native.KIT_DELOREAN)
    # Acero inoxidable cepillado gris medio (fotos 05, 06 y 10): pintura de la ranura 0 de CEX2 y reflejo más suave
    # que el de los Ferrari (antes 0xaaaaaa, 0,75 y 0,6: casi blanco en la selección).
    data, stats = model.bytes([[pintura] * 8, [pintura] * 8], conv_coche.bloque_svl(shadows), ani,
                              conv_coche.fantasma(ghosts)[0], kit_ban=banderas, brillo=.75, f0=.60,
                              cola={"asiento": delorean_cabina.ASIENTO, "animacion": 15,
                                    "rotulo": rotulo, "alto": alto(model)})
    return data, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stl', 'donante', 'salida'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--ferrari', type=Path, required=True,
                        help='el COCHE00.DAT (365 GTS/4 Daytona, ficha 0; ronda 13) de los datos del usuario: su plata '
                             'metalizada (juego 0, color 4) y su mapa de reflejo')
    parser.add_argument('--reflejo', choices=('nitido', 'leve', 'difuso'), default=carroceria.REFLEJO_VARIANTE,
                        help='el mapa de reflejo de la pintura: tal cual, difuminado leve (5 / 256) o difuminado (14 / 256)')
    parser.add_argument('--ajustada', action='store_true',
                        help='la chapa ajustada al STL de las rondas 8 y 9 (sale deformada en el morro y las aletas: rechazada); '
                             'sin la opcion, la chapa de planos limpia')
    args = parser.parse_args()
    carroceria.REFLEJO_VARIANTE = args.reflejo
    args.salida.mkdir(parents=True, exist_ok=True)
    if args.donante.resolve().parent == args.salida.resolve():
        parser.error("Se requiere una salida distinta del directorio donante")
    source = parts(args.stl)
    # (ronda 8) La superficie limpia de la carrocería, del STL entero (delorean_mapas), una vez para los dos modelos.
    import delorean_mapas
    mapas = delorean_mapas.Mapas([(source[i][0] * [1, 1, -1], np.ascontiguousarray(source[i][1][:, ::-1])) for i in (0, 1, 2, 18)])
    # (ronda 8b) Las superficies suaves por bandas (delorean_lofting); la planta medida en ellas y otra pasada con ella.
    import delorean_lofting
    mapas = delorean_lofting.Lofting(mapas, carroceria)
    carroceria.mide_planta_lofting(mapas)
    mapas = delorean_lofting.Lofting(mapas.mapas, carroceria)
    horno = mapas                           # (ronda 10: los mapas, solo para hornear texturas)
    if not args.ajustada:
        mapas = None
    donor = native.lee_ord7(args.donante)
    for name, ratio in [('COCHE10.DAT', 1.0), ('COCHE10L.DAT', LIGERO)]:
        data, stats = export(source, donor, ratio, args.ferrari, mapas, horno)
        (args.salida / name).write_bytes(data)
        print(name, len(data), stats)


if __name__ == '__main__':
    main()
