"""Exportación geométrica de diagnóstico del STL montado R2 a ORD7.

Uso: python tools/conv_delorean.py DeLorean_montado_R2.stl COCHE10.DAT salida/
Requiere numpy, scipy y fast-simplification. El donante aporta parámetros de
animación. La carrocería, el interior, las cuatro ruedas y los volúmenes salen del STL.
"""
import argparse
import hashlib
from pathlib import Path
import struct

import fast_simplification
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import delorean_cabina
import delorean_panels
import delorean_shell
import delorean_atlas
import delorean_exterior as exterior
import conv_coche
import conv_stl_coche as native
import stl_malla as mesh


# Identificadores de componentes conexos del STL R2, ordenados por su primer
# vértice en orden lexicográfico. Cada rueda tiene su propio eje en ANI1.
WHEELS = {4: 8, 22: 9, 3: 10, 21: 11}
BUJES = {5: 3, 6: 4, 19: 21, 20: 22}
BUDGET = [1750, 900, 280, 280, 280, 80, 80, 90, 150, 500, 60, 170,
          140, 50, 80, 80, 32, 170, 280, 80, 80, 280, 280]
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
    from PIL import Image, ImageDraw, ImageFont
    scale = 4
    image = Image.new("RGBA", (256 * scale, 128 * scale), "#e8e7df")
    draw = ImageDraw.Draw(image)
    def label(text, y, height, color, width):
        font = ImageFont.truetype("DejaVuSansCondensed-Bold.ttf", height * scale)
        left, top, right, bottom = font.getbbox(text)
        mask = Image.new("L", (right - left, bottom - top))
        ImageDraw.Draw(mask).text((-left, -top), text, font=font, fill=255)
        mask = mask.resize((width * scale, height * scale), Image.Resampling.LANCZOS)
        image.paste(color, ((256 - width) * scale // 2, y * scale), mask)
    draw.ellipse((111*scale, 5*scale, 145*scale, 39*scale), fill="#e39328")
    label("CALIFORNIA", 11, 16, "#932c24", 134)
    label("BLOSTETIME", 44, 58, "#162a50", 228)
    rgba = np.asarray(image.resize((128, 64), Image.Resampling.LANCZOS))
    texture = model.textura_rgba("BLOSTETIME", rgba, 0, 1)
    # Hueco central medido en el STL, por encima del paragolpes trasero.
    native._cuad(model, 0, texture,
                 [(-.1525, .779, 1.968), (.1525, .779, 1.968),
                  (.1525, .6265, 1.988), (-.1525, .6265, 1.988)],
                 0xffffffff, [(0, 0), (1, 0), (1, 1), (0, 1)])


def reduce_rear(vertices, faces, ratio):
    """Reservar geometría de ambos conductos, reactor y pilotos antes de reducir."""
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


def export(source, donor, ratio):
    model = native.Sal()
    environment = exterior.satin_map(model)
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
        if i in (8, 9, 12, 14, 15):
            # Suelo y volante de impresión sustituidos, y ejes internos.
            continue
        if i in WHEELS:
            piece = WHEELS[i]
            pivots[piece, :3] = pivots[piece - 4, :3] = center
            wheels.append((*center, (high[1]-low[1])/2, (high[0]-low[0])/2))
            exterior.road_wheel(model,v,f,center,piece,ratio)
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
        tile = 128 if i in (0, 1) else 32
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
            exterior.rear_lights(model, original_v, original_f, v, f)
        elif i in (1, 2, 18):
            v, f = delorean_shell.shell(v, f)
            v, f = fast_simplification.simplify(v, f, target_count=target)
        elif len(f) > target:
            v, f = fast_simplification.simplify(v, f, target_count=target)
        if i != 0 and len(f) > 2 * target:
            v, f, _ = mesh.simplifica(v, f, np.zeros(len(f), int), target)
        if i == 1:
            exterior.front_panel(model,nose,nose_faces,v,f)
        piece = 0
        body.append((v, f))
        if i in (2,18):
            side = np.sign(center[0])
            exterior.side_glass(model,side)

        if i in (0,1,2,18):
            f = f[~delorean_panels.replaces(v[f].mean(axis=1))]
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
            luminance = np.clip(.62 + .38 * (normals @ native.LUZ), .25, 1)
            shade = np.rint(luminance * [145, 190, 43, 170, 105][mat]).astype('uint32')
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
    delorean_panels.emit(model, environment)
    delorean_panels.finish(model, environment)
    exterior.rear_ducts(model)
    exterior.windshield(model)
    delorean_cabina.build(model,pivots,ratio)
    plate(model)
    bv, bf = native.junta(body)
    shadows = native.volumenes(bv, wheels, F=bf)
    ghosts = native.volumenes(bv, wheels, F=bf, solape=0)
    head = struct.pack('<I6f', *donor['ani'])
    ani = b'ANI1' + struct.pack('<I', 69) + head + pivots.astype('<f4').tobytes()
    data, stats = model.bytes([[0xffaaaaaa] * 8], conv_coche.bloque_svl(shadows), ani,
                              conv_coche.fantasma(ghosts)[0],kit_ban=native.KIT_VOLANTE | native.KIT_META_SENTADOS | native.KIT_SALTO | native.KIT_DELOREAN,brillo=.75,f0=.6,
                              cola={"asiento": delorean_cabina.ASIENTO, "animacion": 15})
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
    for name, ratio in [('COCHE10.DAT', 1.0), ('COCHE10L.DAT', 0.60)]:
        data, stats = export(source, donor, ratio)
        (args.salida / name).write_bytes(data)
        print(name, len(data), stats)


if __name__ == '__main__':
    main()
