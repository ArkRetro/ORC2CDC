"""(Rev 2.15.36, "no pueden existir elementos flotantes") la comprobacion de piezas sueltas del Ecto-1 sobre un modelo
ORD7 generado (o sobre los triangulos del modelo en construccion):

  python3 -I tools/ecto1_flotantes.py COCHE11L.DAT [--tol 0.01]

Los triangulos con area (sin las uniones de tiras de junta_tiras, que no se dibujan y unirian piezas que no se tocan),
sin lo aditivo (halos y luces), sin las ruedas y sus bujes (piezas 4 a 11 de ANI1: giran), sin el copiloto de la caza
(pieza 3) ni la pieza 13 (la vista 1); la puerta (pieza 2) en su sitio. Tampoco los parches de ecto1_huecos (cuadros de
dos triangulos casi negros, sueltos o tocandose, por dentro de la chapa: tapan rendijas y no se ven desde fuera). Se
parten en trozos conexos (vertices en el mismo sitio) y
cada trozo se une a los que estan a menos de `tol` (distancia minima entre sus superficies, con muestras cada ~4 mm
sobre los triangulos y la distancia de cada muestra al triangulo mas cercano del otro trozo). Lo que no queda en el
grupo mayor (la carroceria) flota: se da su centro, su tamano y el hueco hasta el resto. Codigo de salida 1 si flota
algo."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

TOL = .010                  # m: el hueco maximo entre una pieza y el resto del coche (el modelo de carrera, a escala 1)
PASO = .004                 # m entre muestras sobre los triangulos
PIEZAS_FUERA = (3, 4, 5, 6, 7, 8, 9, 10, 11, 13)
PARCHE = 24                 # luminancia: los parches (0x0b0b0c, con la luz horneada aun menos)


PUERTA_GIRO, ASIENTO_M = -1.40, .70     # demo/main.c ECTO_PUERTA_GIRO y ECTO_ASIENTO_M: la caza en su punto mas abierto


def triangulos(modelo, con_luz=False, abierta=False):
    """los triangulos que cuentan (ver arriba), (n, 3, 3); con_luz: tambien la luminancia media de cada uno. abierta:
    (Rev 2.15.36) la caza en su punto mas abierto: la puerta de atras (pieza 2) girada PUERTA_GIRO en su bisagra y el
    asiento con su rail (pieza 3) fuera ASIENTO_M"""
    T, Lm = [], []
    cg, sg = np.cos(PUERTA_GIRO), np.sin(PUERTA_GIRO)
    v = modelo['v']
    for m in modelo['mall']:
        a, n, tex, nodo = m[4], m[5], m[6], m[7]
        p = (nodo >> 8) & 255
        if (p in PIEZAS_FUERA and not (abierta and p == 3)) or n < 3 or (tex >= 0 and modelo['tex'][tex][2] & 0x400):
            continue
        P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
        if abierta and p == 2:
            P = np.column_stack((cg * P[:, 0] + sg * P[:, 2], P[:, 1], -sg * P[:, 0] + cg * P[:, 2]))
        if abierta and p == 3:
            P = P + (ASIENTO_M, 0, 0)
        if 0 < p < 12:
            P = P + modelo['pz'][p, :3]
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
        c = v['c'][a:a + n].astype(np.uint32)
        l = .3 * ((c >> 16) & 255) + .59 * ((c >> 8) & 255) + .11 * (c & 255)
        Lm.append((l[:-2] + l[1:-1] + l[2:]) / 3)
    T, Lm = np.concatenate(T), np.concatenate(Lm)
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10
    return (T[a], Lm[a]) if con_luz else T[a]


def trozos(T, tol=2e-4):
    """etiqueta de trozo conexo de cada triangulo (vertices a menos de tol: el mismo)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, u = np.unique(np.round(T.reshape(-1, 3) / tol).astype(np.int64), axis=0, return_inverse=True)
    u = u.reshape(-1, 3)
    nv = u.max() + 1
    filas = np.concatenate((u[:, 0], u[:, 1]))
    cols = np.concatenate((u[:, 1], u[:, 2]))
    g = coo_matrix((np.ones(len(filas), bool), (filas, cols)), shape=(nv, nv))
    _, lab = connected_components(g, directed=False)
    return lab[u[:, 0]]


def _muestras(T, paso=PASO):
    """puntos sobre cada triangulo (reticula baricentrica), con el indice de su triangulo"""
    lado = np.max(np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2), axis=1)
    k = np.clip(np.ceil(lado / paso).astype(int), 1, 64)
    P, I = [T.reshape(-1, 3)], [np.repeat(np.arange(len(T)), 3)]
    for kk in np.unique(k):
        sel = np.flatnonzero(k == kk)
        u, w = np.meshgrid(np.arange(kk + 1), np.arange(kk + 1))
        ok = u + w <= kk
        u, w = u[ok] / kk, w[ok] / kk
        a, b, c = T[sel, 0], T[sel, 1], T[sel, 2]
        Q = a[:, None] + (b - a)[:, None] * u[None, :, None] + (c - a)[:, None] * w[None, :, None]
        P.append(Q.reshape(-1, 3)); I.append(np.repeat(sel, len(u)))
    return np.concatenate(P), np.concatenate(I)


def _dist_tri(p, t):
    """distancia de los puntos p (n, 3) a los triangulos t (n, 3, 3), uno a uno (Ericson, punto mas cercano)"""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v = vb / den; w = vc / den
    q = a + ab * v[:, None] + ac * w[:, None]
    casos = [((d1 <= 0) & (d2 <= 0), a), ((d3 >= 0) & (d4 <= d3), b), ((d6 >= 0) & (d5 <= d6), c)]
    def seg(x, y):
        d = y - x; l2 = np.maximum((d * d).sum(1), 1e-30)
        f = np.clip(((p - x) * d).sum(1) / l2, 0, 1)
        return x + d * f[:, None]
    casos += [((vc <= 0) & (d1 >= 0) & (d3 <= 0), seg(a, b)), ((vb <= 0) & (d2 >= 0) & (d6 <= 0), seg(a, c)),
              ((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), seg(b, c))]
    hecho = np.zeros(len(p), bool)
    for m, r in casos:
        m = m & ~hecho
        q[m] = r[m]; hecho |= m
    return np.linalg.norm(p - q, axis=1)


def huecos(T, lab, tol=TOL, paso=PASO):
    """para cada par de trozos a menos de tol, la distancia minima aproximada (las muestras de cada uno, a menos de
    tol + paso de las del otro, contra los triangulos del otro; error de medio paso como mucho). Candidatos por las
    cajas de los trozos. Devuelve {(i, j): d} con i < j"""
    from scipy.spatial import cKDTree
    n = lab.max() + 1
    orden = np.argsort(lab, kind='stable')
    cortes = np.searchsorted(lab[orden], np.arange(n + 1))
    idx = [orden[cortes[k]:cortes[k + 1]] for k in range(n)]
    lo = np.array([T[i].reshape(-1, 3).min(0) for i in idx]) - tol
    hi = np.array([T[i].reshape(-1, 3).max(0)for i in idx]) + tol
    cache = {}
    def datos(k):
        if k not in cache:
            P, I = _muestras(T[idx[k]], paso)
            cache[k] = (P, idx[k][I], cKDTree(P))
        return cache[k]
    res = {}
    for i in range(n):
        j = np.flatnonzero(np.all(lo[i + 1:] <= hi[i], axis=1) & np.all(hi[i + 1:] >= lo[i], axis=1)) + i + 1
        for jj in j:
            Pa, Ia, ta = datos(i); Pb, Ib, tb = datos(int(jj))
            if len(Pa) > len(Pb):
                Pa, Ia, ta, Pb, Ib, tb = Pb, Ib, tb, Pa, Ia, ta
            d, k = tb.query(Pa, distance_upper_bound=tol + paso)
            ok = np.isfinite(d)
            if not ok.any():
                continue
            dd = np.minimum(_dist_tri(Pa[ok], T[Ib[k[ok]]]), _dist_tri(Pb[k[ok]], T[Ia[ok]]))
            res[(i, int(jj))] = float(dd.min())
        cache.pop(i, None)
    return res


def flotantes(T, tol=TOL, luz=None):
    """[(centro, tamano, triangulos, hueco)] de los grupos de trozos que no tocan (a menos de tol) el grupo mayor; el
    hueco, la distancia minima de sus muestras a los triangulos del resto (hasta 0,5 m; mas: inf). luz: la luminancia
    de cada triangulo; con ella, los grupos de hasta 8 triangulos casi negros (parches sueltos o que se tocan) no cuentan"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    lab = trozos(T)
    n = lab.max() + 1
    h = huecos(T, lab, tol)
    cerca = [k for k, d in h.items() if d <= tol]
    g = coo_matrix((np.ones(len(cerca), bool), ([a for a, _ in cerca], [b for _, b in cerca])), shape=(n, n))
    _, grupo = connected_components(g, directed=False)
    gt = grupo[lab]
    mayor = np.bincount(gt).argmax()
    res = []
    P, I = _muestras(T, .01)
    resto = gt[I] == mayor
    arbol = cKDTree(P[resto]); Ir = I[resto]
    for gi in np.unique(gt):
        if gi == mayor:
            continue
        sel = gt == gi
        if luz is not None and sel.sum() <= 8 and luz[sel].max() < PARCHE:      # (parches, sueltos o juntos)
            continue
        Q = T[sel].reshape(-1, 3)
        Pm, Im = _muestras(T[sel], .005)
        dd, kk = arbol.query(Pm, distance_upper_bound=.5)
        ok = np.isfinite(dd)
        hueco = float(_dist_tri(Pm[ok], T[Ir[kk[ok]]]).min()) if ok.any() else float('inf')
        res.append((Q.mean(0), np.ptp(Q, axis=0), int(sel.sum()), hueco))
    res.sort(key=lambda r: -r[3])
    return res


def revisa_dat(ruta, tol=None, abierta=False):
    """los flotantes de un COCHEnn.DAT; tol por defecto TOL (el normal, a la escala del menu: TOL por la escala medida);
    abierta: con la puerta de la caza abierta y el asiento fuera"""
    from conv_stl_coche import lee_ord7
    m = lee_ord7(ruta)
    T, L = triangulos(m, True, abierta)
    if tol is None:
        tol = TOL * (.76 if not ruta.upper().endswith('L.DAT') else 1.0)
    return flotantes(T, tol, L)


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dat', nargs='+')
    ap.add_argument('--tol', type=float)
    ap.add_argument('--abierta', action='store_true', help='la caza abierta: puerta de atras girada y asiento fuera')
    a = ap.parse_args()
    malo = 0
    for r in a.dat:
        res = revisa_dat(r, a.tol, a.abierta)
        print('%s%s: %d piezas flotan' % (r, ' (caza abierta)' if a.abierta else '', len(res)))
        for c, t, n, h in res:
            print('  centro (%.3f, %.3f, %.3f) m, tamano %.3f x %.3f x %.3f, %d triangulos: hueco %.1f cm' % (*c, *t, n, 100 * h))
        malo |= bool(res)
    sys.exit(1 if malo else 0)


if __name__ == '__main__':
    main()


# ------------------------------------------------------------------ al convertir: pegar los trozos pequenos
def _tris_sal(model):
    """los triangulos de un modelo en construccion (conv_stl_coche.Sal) que cuentan, con (malla, vertice) de cada
    esquina (las piezas 1..11 en su sitio con pz no hace falta: aqui solo la pieza 0)"""
    T, R = [], []
    for k, m in enumerate(model.mallas):
        p = m['nodo'] >> 8
        if p != 0 or len(m['v']) < 3 or m['lista'] == 2 or (m['tex'] >= 0 and model.tex[m['tex']][2] & 0x400):
            continue
        v = m['v']; P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
        n = len(P); i = np.arange(n - 2)
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
        R.append(np.stack([np.column_stack((np.full(n - 2, k), i + d)) for d in (0, 1, 2)], 1))
    T, R = np.concatenate(T), np.concatenate(R)
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10
    return T[a], R[a]


def pega(model, tol=TOL, max_tris=6, max_hueco=.04, dice=print):
    """(Rev 2.15.36) los trozos de pocos triangulos (max_tris) que la reduccion deja sueltos a menos de max_hueco del
    resto (las tapas de los tubos, triangulos de los bajos) se llevan hasta tocarlo: se trasladan por el vector del
    punto mas cercano (mas 2 mm dentro). Solo la pieza 0. Devuelve cuantos"""
    from scipy.spatial import cKDTree
    T, R = _tris_sal(model)
    lab = trozos(T)
    tam = np.bincount(lab)
    peq = np.flatnonzero(tam <= max_tris)
    if not len(peq):
        return 0
    P, I = _muestras(T, .006)
    LI = lab[I]
    n = 0
    for g in peq:
        sel = np.flatnonzero(lab == g)
        Pm, Im = _muestras(T[sel], .004)
        lo, hi = Pm.min(0) - max_hueco, Pm.max(0) + max_hueco
        cerca = np.flatnonzero((LI != g) & np.all(P >= lo, axis=1) & np.all(P <= hi, axis=1))
        if not len(cerca):
            continue
        d, k = cKDTree(P[cerca]).query(Pm)
        f = int(np.argmin(d))
        mejor = (d[f], Pm[f], P[cerca[k[f]]])
        if mejor[1] is None or mejor[0] <= tol:
            continue
        v = mejor[2] - mejor[1]
        v = v * (np.linalg.norm(v) + .002) / max(np.linalg.norm(v), 1e-9)
        # todas las esquinas en el sitio de las del trozo (de cualquier malla: las tiras comparten vertices por posicion)
        pos = {tuple(np.round(q, 6)) for q in T[sel].reshape(-1, 3)}
        for mi, vi in {tuple(x) for x in R[sel].reshape(-1, 2)}:
            m = model.mallas[mi]
            q = (float(m['v']['x'][vi]), float(m['v']['y'][vi]), float(m['v']['z'][vi]))
            if tuple(np.round(q, 6)) in pos:
                m['v']['x'][vi] += v[0]; m['v']['y'][vi] += v[1]; m['v']['z'][vi] += v[2]
        n += 1
        dice('  pegado: trozo de %d triangulos en (%.3f, %.3f, %.3f), %.1f cm' % (len(sel), *T[sel].reshape(-1, 3).mean(0), 100 * mejor[0]))
    return n
