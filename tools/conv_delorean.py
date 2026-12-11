"""DeLorean (DMC-12 con el equipo de Regreso al futuro II) del STL montado R2 a ORD7, en la ficha 10.

Uso: python3 -I tools/conv_delorean.py DeLorean_montado_R2.stl <COCHE10.DAT de antes> salida/
Escribe salida/COCHE10.DAT (menú y Salón) y salida/COCHE10L.DAT (carrera). Requiere numpy,
scipy, Pillow y fast-simplification (pip install fast-simplification; solo para convertir).
El donante (el COCHE10.DAT de antes: el 328 GTS) aporta los parámetros de ANI1; la
carrocería, el interior, las ruedas y los volúmenes salen del STL. Presupuesto (docs/DELOREAN.md):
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
import delorean_panels
import delorean_shell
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
BUDGET = [1750, 900, 280, 280, 280, 80, 80, 40, 150, 500, 60, 100,
          140, 50, 80, 80, 32, 100, 280, 80, 80, 280, 280]
MAX_TIRA = 256          # la demo no dibuja más de 256 vértices por tira
ACERO = 0xff7d848c      # la pintura del acero (CEX2 ranura 0): gris medio frio (ronda 5: con mas reflejo)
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


def plate(model):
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
                 [(-.1525, .779, 1.968), (.1525, .779, 1.968),
                  (.1525, .6265, 1.988), (-.1525, .6265, 1.988)],
                 0xffffffff, [(0, 0), (1, 0), (1, 1), (0, 1)])


def reduce_rear(vertices, faces, ratio):
    """Reservar geometría de ambos conductos, reactor y pilotos antes de reducir."""
    import fast_simplification
    centers = vertices[faces].mean(axis=1)
    x, y, z = centers.T
    region = np.zeros(len(faces), dtype=np.int8)
    duct = (np.abs(x) > .18) & (np.abs(x) < .55) & (y > .79) & (z > 1.51)
    region[duct] = np.where(x[duct] < 0, 1, 2)
    fusion = (np.abs(x) < .151) & (y > 1.085) & (z > 1.38) & (z < 1.70)
    region[fusion] = 3
    fascia = (z > 1.84) & (y < .8)
    region[fascia] = 4
    region[(region == 0) & (y > .79) & (z > .6)] = 5
    deck=(np.abs(x)<.79)&(z>.64)&(z<1.77)&(y>.77)
    region[deck] = 6
    output = []
    for key, budget in enumerate((800, 360, 360, 180, 300, 610)):
        if key in (1, 2, 3):
            continue
        points, triangles = mesh.compacta(vertices, faces[region == key])
        target = int(budget * ratio)
        if len(triangles) > target:
            points, triangles = fast_simplification.simplify(points, triangles, target_count=target)
        # Los cortes dejan bordes abiertos en piezas de impresión. Fusionar
        # aristas cortas dentro de cada zona evita que bloqueen el presupuesto.
        cell = max(np.ptp(points, axis=0)) / 250
        while len(triangles) > 3 * target:
            points, triangles = mesh.agrupa(points, triangles, cell, plano_x=False)
            cell *= 1.35
        if len(triangles) > target:
            points, triangles, _ = mesh.simplifica(
                points, triangles, np.zeros(len(triangles), int), target, plano_x=False)
        output.append((points, triangles))
    return native.junta(output)


def capo_liso(puntos, normales):
    """normales de y = a + b x^2 + c z + d z^2 + e x z ajustada a los puntos (el capo es simetrico en x)"""
    x, y, z = puntos.T
    A = np.column_stack((np.ones_like(x), x * x, z, z * z, x * z))
    k, *_ = np.linalg.lstsq(A, y, rcond=None)
    n = np.column_stack((-(2 * k[1] * x + k[4] * z), np.ones_like(x), -(k[2] + 2 * k[3] * z + k[4] * x)))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return np.where((n @ [0, 1, 0] > .5)[:, None], n, normales)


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


def export(source, donor, ratio):
    # (pip install fast-simplification: solo para convertir; las pruebas no lo necesitan)
    import fast_simplification
    model = native.Sal()
    environment = exterior.satin_map(model)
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
        if i in (8, 9, 12, 14, 15, 16):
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
        # Atlas de 256x128 VQ (10 KB) para los dos módulos de carrocería.
        tile = 64 if i in (0, 1) else 32
        textured = i in (0, 1, 2, 18)
        texture = delorean_atlas.bake(model, i, v, f, tile) if textured else -1
        if i == 1:
            nose, nose_faces = v, f
        target = int(BUDGET[i] * ratio)
        if i == 0:
            original_v, original_f = v, f
            v, f = delorean_shell.shell(v, f)
            v, f = reduce_rear(v, f, ratio)
            exterior.engine_deck(model, original_v, original_f, ratio)
            exterior.reactor(model, original_v, original_f, ratio)
            tiras = exterior.rear_lights(model, original_v, original_f, v, f)
            if ratio < 1:                       # (freno y noche: solo en carrera; el normal es el del menú)
                luces.pilotos(model, luz, tiras)
        elif i in (1, 2, 18):
            v, f = delorean_shell.shell(v, f)
            v, f = fast_simplification.simplify(v, f, target_count=target)
        elif len(f) > target:
            v, f = fast_simplification.simplify(v, f, target_count=target)
        if i != 0 and len(f) > 2 * target:
            v, f, _ = mesh.simplifica(v, f, np.zeros(len(f), int), target)
        if i == 1:
            luces.faros(model, luz, exterior.front_panel(model,nose,nose_faces,v,f))
        piece = 0
        body.append((v, f))
        if i in (2,18):
            side = np.sign(center[0])
            exterior.side_glass(model,side)

        if i in (0,1,2,18):
            f = f[~delorean_panels.replaces(v[f].mean(axis=1))]
            # (ronda 5) Fuera las astillas de la simplificacion que asoman por fuera de los paneles por secciones
            # (junto a los montantes, sobre los pasos de rueda) y los dientes del faldon bajo el estribo.
            f = f[~delorean_panels.astillas(v[f].mean(axis=1))]
        normals, _ = mesh.normales_cara(v, f)
        centers = v[f].mean(axis=1)
        materials = np.zeros(len(f), int)
        if i in (2, 18):
            materials[(centers[:, 1] < .81) & (np.abs(normals[:, 0]) > .75)] = 1
        if i in (0, 1, 2, 18):
            roof = (centers[:,1] > 1.07) & (np.abs(centers[:,2]) < .58) & (normals[:,1] > .83)
            materials[roof] = 1
        if i == 1:
            materials[(centers[:, 2] < -1.0) & (normals[:, 1] > .82)] = 1
        if i in (11, 17):
            materials[:] = 4
        axis = np.argmax(abs(normals), axis=1)
        sides = 2*axis + (normals[np.arange(len(f)),axis] > 0).astype(int)
        if i in (0,1,2,18):
            flank=(abs(centers[:,0])>.71)&(centers[:,1]<.86)&(abs(normals[:,0])>.36)
            sides[flank]=(centers[flank,0]>0).astype(int)
        groups = materials*6 + (sides if textured else 0)
        for key in np.unique(groups):
            mat, side = divmod(key,6)
            group = f[groups == key]
            triangles, mapping, normals = mesh.normales(v, group, np.zeros(len(group), int))
            if mat == 1 and i == 1:
                # (ronda 5) El capo: normales de una superficie lisa (y ajustada por minimos cuadrados a un
                # polinomio de grado 2 en x y z), sin las facetas de la malla reducida en el reflejo.
                normals = capo_liso(v[mapping], normals)
            luminance = np.clip(.62 + .38 * (normals @ native.LUZ), .25, 1)
            shade = np.rint(luminance * [124, 190, 43, 150, 105][mat]).astype('uint32')
            colors = 0xff000000 | shade * 0x010101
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
    delorean_panels.emit(model, environment, ratio)
    delorean_panels.finish(model, environment)
    exterior.rear_ducts(model)
    if ratio < 1:                           # (los brillos del vuelo: solo en carrera)
        luces.tiras_bajos(model, luz)
        luces.turbinas(model, luz)
    # El conducto plateado de la cubierta al paso de rueda trasero (fotos 04, 05, 10), por fuera del costado.
    luces.conducto(model, luz if ratio < 1 else None, [(.56, .99, .70), (.76, .94, .92), (.90, .80, 1.20), (.95, .62, 1.46),
                                (.94, .42, 1.58), (.90, .28, 1.60)], .045, 6 if ratio == 1 else 5)
    exterior.windshield(model)
    delorean_cabina.build(model,pivots,ratio)
    plate(model)
    if ratio == 1:
        # El normal solo se ve en el menú y el Salón: sin habitáculo de la vista 1
        # (pieza 13) ni volante móvil (pieza 1); por fuera se ve la copia de la pieza 0.
        model.mallas = [m for m in model.mallas if (m['nodo'] >> 8) not in (1, 13)]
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
    data, stats = model.bytes([[ACERO] * 8], conv_coche.bloque_svl(shadows), ani,
                              conv_coche.fantasma(ghosts)[0], kit_ban=banderas, brillo=.82, f0=.28,
                              cola={"asiento": delorean_cabina.ASIENTO, "animacion": 15,
                                    "rotulo": rotulo, "alto": alto(model)})
    return data, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stl', 'donante', 'salida'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    if args.donante.resolve().parent == args.salida.resolve():
        parser.error("Se requiere una salida distinta del directorio donante")
    source = parts(args.stl)
    donor = native.lee_ord7(args.donante)
    for name, ratio in [('COCHE10.DAT', 1.0), ('COCHE10L.DAT', LIGERO)]:
        data, stats = export(source, donor, ratio)
        (args.salida / name).write_bytes(data)
        print(name, len(data), stats)


if __name__ == '__main__':
    main()
