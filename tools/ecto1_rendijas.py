"""(Rev 2.15.41) El inventario de huecos negros del Ecto-1 visto desde fuera, sobre el modelo generado:
  python3 -I tools/ecto1_rendijas.py COCHE11.DAT [--png carpeta] [--vistas n]
Pinta el coche (sin las luces aditivas, con los cristales translucidos, como tools/visor_coche_ord7.py) desde las vistas
de VISTAS con z-buffer y busca las manchas oscuras (los tres canales < OSCURO) rodeadas de chapa clara (al menos RODEA del
borde, luminancia >= CLARO) que no estan detras de un cristal. Cada una es:
  - rendija: la mancha queda al menos HONDO por detras de la chapa de alrededor (por la junta se ve el casco, un parche
    o el fondo de dentro);
  - parche: la cara mas cercana es un parche de tools/ecto1_huecos.parches (color 0x0b0b0c sin textura: el de NEGRO);
  - mancha: oscura a ras de la chapa (una cara con la luz horneada a negro: normal invertida, oclusion).
Las zonas oscuras que lo son de verdad no cuentan: el hueco de la rejilla (textura y su fondo, ZONAS_OSCURAS), las
ruedas y sus pasos (ahi el borde no es chapa clara) y el habitaculo visto por los cristales.
Lista cada mancha con su vista, su zona del coche, su area en cm2 (a escala del modelo) y su color. Con --png, cada vista
con un recuadro rojo en cada mancha. Codigo de salida 1 si hay alguna rendija, parche o mancha."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
from pathlib import Path

import numpy as np

PIXEL = .006                    # m por pixel
OSCURO, CLARO = 52, 96          # luminancia
RODEA = .70                     # fraccion del borde que tiene que ser chapa clara
HONDO = .025                    # m por detras de la chapa de alrededor: rendija
MINIMO = 4                      # pixeles
NEGRO = 0x0b0b0c                # el color de los parches (ecto1_huecos) y de lo negro de ecto1_extras

# (nombre, guinada, elevacion): las de las hojas de capturas (ELEGIR COCHE gira el coche) y el techo
VISTAS = (('frente', 180, 8), ('3/4 delante izq', -140, 15), ('lado izq', -90, 5), ('3/4 detras izq', -35, 15),
          ('trasera', 0, 8), ('3/4 detras dcha', 35, 15), ('lado dcho', 90, 5), ('3/4 delante dcha', 140, 15),
          ('techo', 90, 89))


def _ejes(yaw, el):
    yaw, el = np.radians([yaw, el])
    right = np.array([np.cos(yaw), 0, -np.sin(yaw)])
    eye = np.array([np.sin(yaw) * np.cos(el), np.sin(el), np.cos(yaw) * np.cos(el)])
    return right, np.cross(eye, right), eye


def pinta(model, images, yaw, el):
    """(rgb (h, w, 3) float, profundidad (h, w) en m hacia el ojo, malla de cada pixel (-1: fondo), cristal (h, w) bool,
    proyeccion (lo, right, up, eye))"""
    right, up, eye = _ejes(yaw, el)
    v = model['v']
    P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
    pz = model['pz']
    xs, ys = [], []
    for first, count, texture, node in (r[4:] for r in model['mall']):
        p = (node >> 8) & 255
        Q = P[first:first + count] + (pz[p, :3] if 0 < p < 12 else 0)
        xs.append(Q @ right); ys.append(Q @ up)
    xs, ys = np.concatenate(xs), np.concatenate(ys)
    lo = np.array([xs.min() - .05, ys.max() + .05])
    W, H = int((xs.max() - xs.min() + .1) / PIXEL) + 1, int((ys.max() - ys.min() + .1) / PIXEL) + 1
    color = np.zeros((H, W, 3))
    depth = np.full((H, W), -np.inf)
    malla = np.full((H, W), -1, np.int32)
    cristal = np.zeros((H, W), bool)
    for k, (first, count, texture, node) in enumerate(r[4:] for r in model['mall']):
        piece = (node >> 8) & 255
        if count < 3 or piece == 13 or model['grp'].get(k, 0) in (2, 3, 4, 6, 8):
            continue
        if texture >= 0 and model['tex'][texture][2] & 0x400:
            continue
        ch = v[first:first + count]
        Q = P[first:first + count] + (pz[piece, :3] if 0 < piece < 12 else 0)
        xy = np.column_stack(((Q @ right - lo[0]) / PIXEL, (lo[1] - Q @ up) / PIXEL))
        z = Q @ eye
        uv = np.column_stack((ch['u'], ch['v']))
        argb = ch['c'].astype(np.int64)
        rgba = np.column_stack([(argb >> s) & 255 for s in (16, 8, 0, 24)]).astype(float)
        spec = model['esp'].get(k)
        pintura = None
        if spec and spec[0] == 2:
            # la pintura: el color de la ranura (o el fijo) por la luz horneada del vertice (como el visor)
            packed = model['vd'][spec[3]:spec[3] + count]
            light = ((packed >> 24) & 255) / 255.
            c = int(model['col'][spec[1]][0]) if spec[1] >= 0 and len(model['col']) > spec[1] else int(spec[2])
            if spec[1] >= 0 or (c & 0xffffff):
                base = np.array([(c >> 16) & 255, (c >> 8) & 255, c & 255], float)
                rgba[:, :3] *= .55 * light[:, None]
                pintura = base[None] * light[:, None] * .85
        img = images[texture] if texture >= 0 else None
        for j in range(count - 2):
            t3 = xy[j:j + 3]
            a, b, c3 = t3
            lo_ = np.maximum(0, np.floor(t3.min(0)).astype(int))
            hi_ = np.minimum([W - 1, H - 1], np.ceil(t3.max(0)).astype(int))
            if np.any(hi_ < lo_):
                continue
            e1, e2 = b - a, c3 - a
            det = e1[0] * e2[1] - e1[1] * e2[0]
            if abs(det) < 1e-6:
                continue
            sy, sx = slice(lo_[1], hi_[1] + 1), slice(lo_[0], hi_[0] + 1)
            yy, xx = np.mgrid[sy, sx]
            dx, dy = xx + .5 - a[0], yy + .5 - a[1]
            s = (dx * e2[1] - dy * e2[0]) / det
            u = (e1[0] * dy - e1[1] * dx) / det
            w = np.stack((1 - s - u, s, u), -1)
            d = w @ z[j:j + 3]
            m = (w.min(-1) >= -1e-6) & (d >= depth[sy, sx])
            if not m.any():
                continue
            px = w[m] @ rgba[j:j + 3]
            if img is not None:
                st = (w[m] @ uv[j:j + 3]) % 1
                px = px * img[np.minimum((st[:, 1] * img.shape[0]).astype(int), img.shape[0] - 1),
                              np.minimum((st[:, 0] * img.shape[1]).astype(int), img.shape[1] - 1)] / 255.
            if pintura is not None:
                px[:, :3] = np.minimum(px[:, :3] + w[m] @ pintura[j:j + 3], 255)
            al = px[:, 3:4] / 255.
            cv = color[sy, sx]; cv[m] = al * px[:, :3] + (1 - al) * cv[m]; color[sy, sx] = cv
            opaco = al[:, 0] >= .99
            dv = depth[sy, sx]; dv[m] = np.where(opaco, d[m], dv[m]); depth[sy, sx] = dv
            mv = malla[sy, sx]; mv[m] = np.where(opaco, k, mv[m]); malla[sy, sx] = mv
            cr = cristal[sy, sx]; cr[m] = np.where(opaco, False, True); cristal[sy, sx] = cr
    return color, depth, malla, cristal, (lo, right, up, eye)


def zona(p, caja, ruedas):
    """el nombre de la parte del coche en el punto p (m): por su sitio en la caja (lo, hi) del modelo"""
    (x0, y0, z0), (x1, y1, z1) = caja
    L, Hh = z1 - z0, y1 - y0
    f = (p[2] - z0) / L                                     # 0 delante, 1 detras
    h = (p[1] - y0) / Hh
    lado = 'izq' if p[0] < 0 else 'dcha'
    for c, r in ruedas:
        if np.hypot(p[1] - c[1], p[2] - c[2]) < r * 1.45 and abs(abs(p[0]) - abs(c[0])) < .25:
            return 'paso de rueda %s %s' % ('delantero' if c[2] < (z0 + z1) / 2 else 'trasero', lado)
    if h > .62:
        return 'techo y baca' if .25 < f < .85 else ('baliza delantera' if f <= .25 else 'baliza trasera / techo de la zaga')
    if f < .07:
        return 'paragolpes delantero' if h < .30 else 'frente (faros y labio del capo)'
    if f > .94:
        return 'paragolpes trasero' if h < .30 else 'zaga (pilotos y porton)'
    if f < .30:
        return ('capo' if abs(p[0]) < .45 * (x1 - x0) / 2 else 'aleta delantera %s' % lado) if h > .38 else 'aleta delantera %s (bajo)' % lado
    if f < .72:
        return 'puertas %s' % lado if h > .20 else 'estribo %s' % lado
    return 'aleta trasera %s' % lado if h > .20 else 'aleta trasera %s (bajo)' % lado


def manchas(model, vistas=VISTAS, png=None):
    """[(vista, tipo, zona, area cm2, color medio, centro 3D (en la chapa), fondo 3D (lo oscuro), caja en pixeles)]"""
    from scipy import ndimage
    from visor_coche_ord7 import textures
    images = textures(model)
    v = model['v']
    P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
    caja = (P.min(0), P.max(0))
    ruedas = []
    for k in (8, 9, 10, 11):
        c = model['pz'][k, :3]
        if np.any(c):
            ruedas.append((c, c[1]))
    res = []
    for nombre, yaw, el in vistas:
        color, depth, malla, cristal, (lo, right, up, eye) = pinta(model, images, yaw, el)
        lum = color @ np.array([.299, .587, .114])
        cubre = depth > -np.inf
        claro = cubre & (lum >= CLARO) & ~cristal
        oscuro = cubre & (color.max(-1) < OSCURO) & ~cristal         # (negro o gris muy oscuro; no un rojo o azul oscuro)
        lab, n = ndimage.label(oscuro, np.ones((3, 3)))
        marcas = []
        for j, sl in enumerate(ndimage.find_objects(lab), 1):
            comp = lab[sl] == j
            area = int(comp.sum())
            if area < MINIMO:
                continue
            y0, x0 = max(sl[0].start - 3, 0), max(sl[1].start - 3, 0)
            y1, x1 = sl[0].stop + 3, sl[1].stop + 3
            c_ = lab[y0:y1, x0:x1] == j
            anillo = ndimage.binary_dilation(c_, np.ones((3, 3)), 2) & ~c_
            if anillo.sum() == 0:
                continue
            fr = claro[y0:y1, x0:x1][anillo].mean()
            if fr < RODEA:
                continue
            dc = np.median(depth[y0:y1, x0:x1][c_])
            dr = np.median(depth[y0:y1, x0:x1][anillo & claro[y0:y1, x0:x1]])
            mm = malla[y0:y1, x0:x1][c_]
            mk = np.bincount(mm[mm >= 0]).argmax() if (mm >= 0).any() else -1
            first, count, texture = model['mall'][mk][4:7] if mk >= 0 else (0, 0, -1)
            base = int(v['c'][first]) & 0xffffff if mk >= 0 else 0
            if texture >= 0 and not (mk in model['esp'] and model['esp'][mk][0] == 2):
                continue                                    # (lo oscuro con textura: rejilla, ruedas, faros, matricula)
            if dr - dc >= HONDO:
                tipo = 'parche' if base == NEGRO and dr - dc < .06 else 'rendija'
            else:
                tipo = 'parche' if base == NEGRO else 'mancha'
            yy, xx = np.nonzero(c_)
            cx, cy = (xx.mean() + x0 + .5) * PIXEL + lo[0], lo[1] - (yy.mean() + y0 + .5) * PIXEL
            centro = cx * right + cy * up + dr * eye
            fondo = cx * right + cy * up + dc * eye           # (lo oscuro que se ve, por detras)
            col = color[y0:y1, x0:x1][c_].mean(0)
            res.append((nombre, tipo, zona(centro, caja, ruedas), area * (PIXEL * 100) ** 2, '%02x%02x%02x (base %06x)' % (*col.astype(int), base),
                        centro, fondo, (x0, y0, x1, y1)))
            marcas.append((x0, y0, x1, y1, tipo))
        if png is not None:
            from PIL import Image, ImageDraw
            im = Image.fromarray(np.where(cubre[..., None], np.clip(color, 0, 255), [52, 59, 65]).astype(np.uint8))
            dib = ImageDraw.Draw(im)
            for x0, y0, x1, y1, tipo in marcas:
                dib.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline=(255, 0, 0) if tipo != 'mancha' else (255, 160, 0), width=2)
            dib.text((6, 4), '%s: %d' % (nombre, len(marcas)), fill=(255, 255, 0))
            Path(png).mkdir(parents=True, exist_ok=True)
            im.save(Path(png) / ('%d_%s.png' % ([n_ for n_, _, _ in VISTAS].index(nombre), nombre.replace(' ', '_').replace('/', ''))))
    return res


def main():
    from conv_stl_coche import lee_ord7
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dat', type=Path)
    ap.add_argument('--png', type=Path, help='carpeta: una imagen por vista con las manchas recuadradas')
    a = ap.parse_args()
    res = manchas(lee_ord7(a.dat), png=a.png)
    for nombre, tipo, z, area, col, c, f, _ in res:
        print('%-17s %-8s %-36s %6.1f cm2  %s  en (%.2f, %.2f, %.2f) fondo (%.2f, %.2f, %.2f)' % (nombre, tipo, z, area, col, *c, *f))
    cuenta = {}
    for r in res:
        cuenta[r[1]] = cuenta.get(r[1], 0) + 1
    print('%d manchas: %s' % (len(res), ', '.join('%d %s' % (n, t) for t, n in sorted(cuenta.items())) or 'ninguna'))
    sys.exit(1 if res else 0)


if __name__ == '__main__':
    main()
