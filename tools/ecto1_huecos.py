"""Las pruebas de huecos del Ecto-1 (docs/ECTO1.md), con las de tools/delorean_huecos.py:
  python3 -I tools/ecto1_huecos.py COCHE11.DAT            32 vistas: ningun pixel del fondo encerrado en la silueta
  python3 -I tools/ecto1_huecos.py --cabina COCHE11L.DAT  desde el ojo de la vista 1, ningun rayo sale sin un cristal
Codigo de salida 1 si hay huecos. A diferencia de delorean_huecos.triangulos, aqui no cuentan los triangulos sin area
(las uniones de tiras de conv_delorean.junta_tiras: la consola no los dibuja, y su contorno, una linea de un pixel de
punta a punta del coche, tapaba huecos de verdad y encerraba trozos de fondo que no lo son)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import delorean_huecos as dh


def con_area(T, minimo=1e-9):
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    return T[a > minimo]


P_COPILOTO = 3          # el copiloto de la caza: la demo solo lo dibuja mientras dura (recogido no cuenta)


def triangulos(modelo):
    """como delorean_huecos.triangulos, sin el copiloto (pieza 3) y sin los triangulos sin area"""
    T = []
    v = modelo['v']
    for m in modelo['mall']:
        a, n, tex, nodo = m[4], m[5], m[6], m[7]
        p = (nodo >> 8) & 255
        if p in (13, P_COPILOTO) or n < 3 or (tex >= 0 and modelo['tex'][tex][2] & 0x400):
            continue
        P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
        if 0 < p < 12:
            P = P + modelo['pz'][p, :3]
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
    return con_area(np.concatenate(T))


def revisa(modelo, n=32):
    """[(direccion, pixeles de fondo encerrados, el mayor en cm2)] de las n vistas"""
    return dh.revisa(triangulos(modelo), n)


def cabina(modelo):
    """las direcciones de los rayos que salen de la cabina de la vista 1 sin tocar nada (ni un cristal)"""
    from ecto1_cabina import OJO
    return dh.rayos_cabina(con_area(dh.cabina_triangulos(modelo)), OJO)


def main():
    from conv_stl_coche import lee_ord7
    if sys.argv[1] == '--cabina':
        fuera = cabina(lee_ord7(sys.argv[2]))
        print('vista 1: %d rayos salen sin cristal' % len(fuera))
        for d in fuera[:: max(1, len(fuera) // 20)]:
            print('  ', np.round(d, 2))
        sys.exit(1 if len(fuera) else 0)
    malos = 0
    for d, npx, mayor in revisa(lee_ord7(sys.argv[1])):
        if npx:
            malos += 1
            print('vista %s: %d px de fondo dentro de la silueta (el mayor, %.1f cm2)' % (np.round(d, 2), npx, mayor))
    print('%d de 32 vistas con huecos' % malos)
    sys.exit(1 if malos else 0)


if __name__ == '__main__':
    main()


def _borde(lab, j, sl, cub, px, zd):
    """(Rev 2.15.41) la profundidad (hacia la vista) de la chapa que se ve alrededor del hueco j: la mediana, en el
    anillo de pixeles cubiertos que lo rodea, de la cara mas cercana al ojo en cada pixel (px: los triangulos en pixeles
    (n, 3, 2); zd: su profundidad en cada vertice (n, 3)). Antes, la mediana de TODAS las caras que se proyectan cerca
    del hueco (de lado a lado del coche): el parche podia quedar por delante de la chapa (aletas sobre el capo)."""
    from scipy import ndimage
    y0, x0 = max(sl[0].start - 3, 0), max(sl[1].start - 3, 0)
    c = lab[y0:sl[0].stop + 3, x0:sl[1].stop + 3] == j
    an = ndimage.binary_dilation(c, np.ones((3, 3)), 2) & ~c & cub[y0:y0 + c.shape[0], x0:x0 + c.shape[1]]
    yy, xx = np.nonzero(an)
    if not len(yy):
        return None
    P = np.column_stack((xx + x0 + .5, yy + y0 + .5))
    a = px[:, 0]; e1 = px[:, 1] - a; e2 = px[:, 2] - a
    det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    ok = np.abs(det) > 1e-9
    det = np.where(ok, det, 1)
    dx = P[:, None, 0] - a[None, :, 0]; dy = P[:, None, 1] - a[None, :, 1]
    s_ = (dx * e2[:, 1] - dy * e2[:, 0]) / det
    t_ = (e1[:, 0] * dy - e1[:, 1] * dx) / det
    den = ok & (s_ >= -.02) & (t_ >= -.02) & (s_ + t_ <= 1.02)
    z = (1 - s_ - t_) * zd[:, 0] + s_ * zd[:, 1] + t_ * zd[:, 2]
    z = np.where(den, z, -np.inf).max(1)
    z = z[np.isfinite(z)]
    return float(np.median(z)) if len(z) else None


def parches(T, n=32, hondo=.03, minimo=dh.MINIMO, maximo=None, vale=None):
    """para cada hueco que queda (rendijas de pocos centimetros entre piezas reducidas por separado), un parche: un
    cuadrilatero perpendicular a la vista que cubre el hueco, `hondo` m por detras de la superficie que lo rodea (queda
    dentro del coche: desde las demas vistas lo tapa la chapa). Devuelve [(4, 3)]; vacio si no hay huecos.
    (Rev 2.15.41) Por orden: los parches de una vista entran en T antes de mirar la siguiente (antes, una rendija que se
    veia desde cinco vistas se llevaba cinco parches). minimo, maximo: los huecos de menos (o mas) pixeles
    (de dh.PIXEL) no cuentan; vale(q): si se pone el parche q."""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    Q = []
    for d in dh.direcciones(n):
        if Q:
            R = np.array(Q[-nuevos:]) if nuevos else np.zeros((0, 4, 3))
            if len(R):
                T = np.concatenate((T, R[:, [0, 1, 2]], R[:, [0, 2, 3]]))
        nuevos = 0
        d = d / np.linalg.norm(d)
        ref = np.array([0, 1.0, 0]) if abs(d[1]) < .95 else np.array([1.0, 0, 0])
        r = np.cross(ref, d); r /= np.linalg.norm(r)
        u = np.cross(d, r)
        xy = np.stack((T @ r, T @ u), axis=-1)
        lo = xy.reshape(-1, 2).min(0) - .05
        hi = xy.reshape(-1, 2).max(0) + .05
        W, H = np.ceil((hi - lo) / dh.PIXEL).astype(int)
        img = Image.new('1', (int(W), int(H)), 0)
        dib = ImageDraw.Draw(img)
        px = (xy - lo) / dh.PIXEL
        for t in px:
            dib.polygon([tuple(p) for p in t], fill=1, outline=1)
        cub = np.asarray(img, bool)
        lab, k = ndimage.label(ndimage.binary_fill_holes(cub) & ~cub)
        if not k:
            continue
        zc = (T @ d).mean(1)
        pmin, pmax = px.min(1), px.max(1)
        for j, sl in enumerate(ndimage.find_objects(lab), 1):
            npx = (lab[sl] == j).sum()
            if npx < minimo or (maximo is not None and npx > maximo):
                continue
            y0, y1, x0, x1 = sl[0].start - 1.5, sl[0].stop + 1.5, sl[1].start - 1.5, sl[1].stop + 1.5
            cerca = (pmax[:, 0] >= x0 - 2) & (pmin[:, 0] <= x1 + 2) & (pmax[:, 1] >= y0 - 2) & (pmin[:, 1] <= y1 + 2)
            if not cerca.any():
                continue
            z = _borde(lab, j, sl, cub, px[cerca], (T[cerca] @ d))
            z = (np.median(zc[cerca]) if z is None else z) - hondo
            esq = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            q = np.array([r * (a * dh.PIXEL + lo[0]) + u * (b * dh.PIXEL + lo[1]) + d * z for a, b in esq])
            if vale is not None and not vale(q):
                continue
            Q.append(q)
            nuevos += 1
    return Q
