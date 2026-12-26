"""(ronda 8) ¿Se ve el fondo a través del coche? Desde un muestreo de vistas exteriores (32 direcciones repartidas por la
esfera, de 10 grados por debajo del horizonte hasta la vertical), se pinta la silueta del modelo ORD7 (todas sus
caras, las translúcidas incluidas: las ventanillas cuentan como cubiertas) y se buscan píxeles del fondo rodeados por
el coche (agujeros cerrados de la silueta). Los huecos de rueda y los bajos no cuentan: dan al exterior por debajo.

Uso: python3 -I tools/delorean_huecos.py COCHE10.DAT   (imprime los huecos por vista; código de salida 1 si hay)
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

PIXEL = .008            # m por píxel
MINIMO = 3              # agujeros de menos píxeles: ruido de la rasterización


def direcciones(n=32):
    i = np.arange(n) + .5
    el = np.radians(-10 + 100 * i / n)                  # elevación de -10 a 90 grados
    az = np.pi * (1 + 5 ** .5) * i
    return np.column_stack((np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)))


def triangulos(modelo):
    """las caras del modelo (con el pivote de su pieza), (n, 3, 3)"""
    T = []
    v = modelo['v']
    for m in modelo['mall']:
        a, n, tex, nodo = m[4], m[5], m[6], m[7]
        p = (nodo >> 8) & 255
        if p == 13 or n < 3:                            # (el habitáculo de la vista 1: no se ve por fuera)
            continue
        if tex >= 0 and modelo['tex'][tex][2] & 0x400:  # (ronda 10: los brillos aditivos del vuelo no tapan: de día no se ven)
            continue
        P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
        if 0 < p < 12:
            P = P + modelo['pz'][p, :3]
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
    return np.concatenate(T)


def huecos(T, d):
    """(número de píxeles de fondo encerrados por la silueta, el mayor en cm2) en la vista desde la dirección d"""
    d = d / np.linalg.norm(d)
    ref = np.array([0, 1.0, 0]) if abs(d[1]) < .95 else np.array([1.0, 0, 0])
    r = np.cross(ref, d); r /= np.linalg.norm(r)
    u = np.cross(d, r)
    xy = np.stack((T @ r, T @ u), axis=-1)
    lo = xy.reshape(-1, 2).min(0) - .05
    hi = xy.reshape(-1, 2).max(0) + .05
    W, H = np.ceil((hi - lo) / PIXEL).astype(int)
    img = Image.new('1', (int(W), int(H)), 0)
    dib = ImageDraw.Draw(img)
    px = (xy - lo) / PIXEL
    for t in px:
        dib.polygon([tuple(p) for p in t], fill=1, outline=1)
    cub = np.asarray(img, bool)
    dentro = ndimage.binary_fill_holes(cub) & ~cub
    lab, n = ndimage.label(dentro)
    if n == 0:
        return 0, 0.0
    tam = np.bincount(lab.ravel())[1:]
    tam = tam[tam >= MINIMO]
    return int(tam.sum()), float(tam.max() * (PIXEL * 100) ** 2) if len(tam) else 0.0


def revisa(T, n=32):
    return [(tuple(np.round(d, 2)), *huecos(T, d)) for d in direcciones(n)]


def triangulos_marcados(modelo, marca):
    """como triangulos(), y un vector booleano: True en los triángulos de las mallas para las que marca(modelo, m)"""
    T, S = [], []
    v = modelo['v']
    for k, m in enumerate(modelo['mall']):
        a, n, nodo = m[4], m[5], m[7]
        p = (nodo >> 8) & 255
        if p == 13 or n < 3:
            continue
        if k >= modelo['ini'][2] and not marca(modelo, m):     # lo translúcido (cristales, luces de G_FARO) no tapa
            continue
        P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
        if 0 < p < 12:
            P = P + modelo['pz'][p, :3]
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
        S.append(np.full(n - 2, bool(marca(modelo, m))))
    return np.concatenate(T), np.concatenate(S)


def es_calandra(modelo, m):
    """(ronda 9) las tiras de la textura de la calandra y los faros: 256 x 64, en el morro"""
    if m[6] < 0 or tuple(modelo['tex'][m[6]][:2]) != (256, 64):
        return False
    v = modelo['v'][m[4]:m[4] + m[5]]
    return float(v['z'].max()) < -1.8


def visible(T, S, d, pixel=.004, margen=.003):
    """(ronda 9) fracción visible de los triángulos marcados S desde la dirección d (proyección paralela, con
    profundidad): píxeles donde lo marcado es lo primero (con `margen` m de ventaja: lo que está a ras, como una chapa
    coplanar que daría z-fighting, cuenta como tapado) / píxeles que ocupa lo marcado proyectado. Devuelve
    (fracción, imagen RGB: verde visible, rojo tapado)"""
    d = np.asarray(d, float); d = d / np.linalg.norm(d)
    ref = np.array([0, 1.0, 0]) if abs(d[1]) < .95 else np.array([1.0, 0, 0])
    r = np.cross(ref, d); r /= np.linalg.norm(r)
    u = np.cross(d, r)
    Tm = T[S]
    lo = np.stack((Tm @ r, Tm @ u), -1).reshape(-1, 2).min(0) - .05
    hi = np.stack((Tm @ r, Tm @ u), -1).reshape(-1, 2).max(0) + .05
    W, H = np.ceil((hi - lo) / pixel).astype(int)
    zo = np.full((H, W), -np.inf)          # lo más cercano de lo demás
    zm = np.full((H, W), -np.inf)          # lo más cercano de lo marcado
    P2 = (np.stack((T @ r, T @ u), -1) - lo) / pixel
    Z = T @ d
    for t, z, s in zip(P2, Z, S):
        x0, y0 = np.floor(t.min(0)).astype(int); x1, y1 = np.ceil(t.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H - 1)
        if x1 < x0 or y1 < y0:
            continue
        (ax, ay), (bx, by), (cx, cy) = t
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1] + .5
        l0 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / den
        l1 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / den
        l2 = 1 - l0 - l1
        dentro = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        if not dentro.any():
            continue
        zz = l0 * z[0] + l1 * z[1] + l2 * z[2]
        buf = zm if s else zo
        sub = buf[y0:y1 + 1, x0:x1 + 1]
        np.copyto(sub, np.maximum(sub, np.where(dentro, zz, -np.inf)))
    mio = np.isfinite(zm)
    ve = mio & (zm > zo + margen)
    rgb = np.zeros((H, W, 3), np.uint8)
    rgb[np.isfinite(zo)] = 70
    rgb[mio] = [220, 30, 30]
    rgb[ve] = [40, 210, 60]
    return float(ve.sum()) / max(int(mio.sum()), 1), rgb[::-1]


def cabina_triangulos(modelo, piezas=(13, 1)):
    """(ronda 12) los triángulos de la vista 1 (el habitáculo, pieza 13, y el volante, pieza 1, con su pivote): lo
    translúcido (cristales) también tapa: por un cristal se puede ver fuera"""
    T = []
    v = modelo['v']
    for m in modelo['mall']:
        a, n, tex, nodo = m[4], m[5], m[6], m[7]
        p = (nodo >> 8) & 255
        if p not in piezas or n < 3:
            continue
        if tex >= 0 and modelo['tex'][tex][2] & 0x400:
            continue
        P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
        if 0 < p < 12:
            P = P + modelo['pz'][p, :3]
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
    return np.concatenate(T)


def rayos_cabina(T, ojo, fov_h=np.radians(70), giros=(-10, 0, 10), n=(48, 36)):
    """(ronda 12) desde el ojo de la vista 1, mirando al frente (-z) con giros de cabeza de +-10 grados (guiñada y
    cabeceo), rayos por todo el encuadre (4:3, fov horizontal fov_h): devuelve las direcciones de los que no tocan
    ningún triángulo de T (salen al exterior sin cristal)"""
    ojo = np.asarray(ojo, float)
    th = np.tan(fov_h / 2); tv = th * .75
    u, w = np.meshgrid(np.linspace(-th, th, n[0]), np.linspace(-tv, tv, n[1]))
    base = np.column_stack((u.ravel(), w.ravel(), -np.ones(u.size)))
    D = []
    for gy in giros:
        for gp in giros:
            a, b = np.radians(gy), np.radians(gp)
            Ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
            Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
            D.append(base @ (Ry @ Rx).T)
    D = np.concatenate(D); D /= np.linalg.norm(D, axis=1, keepdims=True)
    toca = np.zeros(len(D), bool)
    A, E1, E2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    S = ojo - A
    for i in range(0, len(D), 512):
        d = D[i:i + 512]
        p = np.cross(d[:, None, :], E2[None])                      # (r, t, 3)
        det = np.einsum('rtk,tk->rt', p, E1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        uu = np.einsum('rtk,tk->rt', p, S) * inv
        q = np.cross(S, E1)                                         # (t, 3)
        vv = np.einsum('rk,tk->rt', d, q) * inv
        tt = np.einsum('tk,tk->t', E2, q)[None] * inv
        hit = ok & (uu >= -1e-6) & (vv >= -1e-6) & (uu + vv <= 1 + 1e-6) & (tt > 1e-4)
        toca[i:i + 512] = hit.any(1)
    return D[~toca]


from delorean_camara import OJO as OJO_VISTA1   # (ronda 12) el ojo de la vista 1 (PARAM.DAT, modelo 11)


VISTAS_MORRO = {'frente': (0, .12, -1), '3/4 izq': (-.7, .25, -.7), '3/4 der': (.7, .25, -.7)}


def main():
    if sys.argv[1] == '--cabina':             # (ronda 12) ¿se ve fuera desde la vista 1 sin un cristal?
        from conv_stl_coche import lee_ord7
        fuera = rayos_cabina(cabina_triangulos(lee_ord7(sys.argv[2])), OJO_VISTA1)
        print('vista 1: %d rayos salen sin cristal' % len(fuera))
        for d in fuera[:: max(1, len(fuera) // 20)]:
            print('  ', np.round(d, 2))
        sys.exit(1 if len(fuera) else 0)
    if sys.argv[1] == '--calandra':           # (ronda 9) ¿se ven la calandra y los faros de frente y en 3/4?
        from conv_stl_coche import lee_ord7
        T, S = triangulos_marcados(lee_ord7(sys.argv[2]), es_calandra)
        malas, imgs = 0, []
        for nom, d in VISTAS_MORRO.items():
            f, img = visible(T, S, d)
            imgs.append(img)
            malas += f < .9
            print('calandra y faros, vista %s: %.1f %% visible' % (nom, 100 * f))
        if len(sys.argv) > 3:
            W = sum(i.shape[1] for i in imgs); H = max(i.shape[0] for i in imgs)
            o = np.zeros((H, W, 3), np.uint8); x = 0
            for i in imgs:
                o[:i.shape[0], x:x + i.shape[1]] = i; x += i.shape[1]
            Image.fromarray(o).save(sys.argv[3])
        sys.exit(1 if malas else 0)
    from conv_stl_coche import lee_ord7
    T = triangulos(lee_ord7(sys.argv[1]))
    malos = 0
    for d, npx, mayor in revisa(T):
        if npx:
            malos += 1
            print('vista %s: %d px de fondo dentro de la silueta (el mayor, %.1f cm2)' % (d, npx, mayor))
    print('%d de 32 vistas con huecos' % malos)
    sys.exit(1 if malos else 0)


if __name__ == '__main__':
    main()
