"""(Rev 2.15.36, "no pueden existir elementos flotantes") la comprobacion de piezas sueltas del Ecto-1 sobre un modelo
ORD7 generado (o sobre los triangulos del modelo en construccion):

  python3 -I tools/ecto1_flotantes.py COCHE11L.DAT [--tol 0.01]

Los triangulos con area (sin las uniones de tiras de junta_tiras, que no se dibujan y unirian piezas que no se tocan),
sin lo aditivo (halos y luces), sin las ruedas y sus bujes (piezas 4 a 11 de ANI1: giran), sin el copiloto de la caza
(pieza 3), su arma (pieza 1, Rev 2.15.37) ni la pieza 13 (la vista 1); la puerta (pieza 2) en su sitio (con
--abierta o --recorrido, la caza en marcha: tambien la puerta corredera fuera de su sitio). Tampoco los parches de ecto1_huecos (cuadros de
dos triangulos casi negros, sueltos o tocandose, por dentro de la chapa: tapan rendijas y no se ven desde fuera) ni,
desde la Rev 2.15.41, los rellenos que los sustituyen (del color de la chapa de alrededor, con el alfa RELLENO_ALFA). Se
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
RELLENO_ALFA = 0xfe         # (Rev 2.15.41) el alfa de los rellenos de las rendijas (conv_ecto1.rellena): cuentan como parches


# (Rev 2.15.37) la puerta corredera: demo/main.c ECTO_PUERTA_FUERA y ECTO_PUERTA_ATRAS (tools/conv_ecto1.py PUERTA_FUERA y
# PUERTA_ATRAS), sus dos tramos (comun/ecto.h ECTO_PUERTA_U1: sale hasta U1, se desliza de U1 a 1; comun/ecto.c ecto_tramo)
# y lo que sale el asiento (ECTO_ASIENTO_M)
PUERTA_FUERA, PUERTA_ATRAS, PUERTA_U1, ASIENTO_M = .245, 1.22, .40, .70
P_ARMA = 1
# los puntos del recorrido que se comprueban: (puerta, asiento); el ultimo, la caza en su punto mas abierto
RECORRIDO = ((.15, 0.0), (.40, 0.0), (.55, 0.0), (.75, 0.0), (1.0, 0.0), (1.0, .5), (1.0, 1.0))


def tramo(u, a, b):
    """comun/ecto.c ecto_tramo: de 0 a 1 entre a y b, suave (smoothstep)"""
    u = min(max((u - a) / (b - a), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def desplaza_puerta(u):
    """(dx, dy, dz) de la pieza 2 con la puerta en u (0 cerrada .. 1 abierta): sale y luego se desliza hacia atras"""
    return np.array((PUERTA_FUERA * tramo(u, 0.0, PUERTA_U1), 0.0, PUERTA_ATRAS * tramo(u, PUERTA_U1, 1.0)))


def triangulos(modelo, con_luz=False, abierta=False, piezas=None):
    """los triangulos que cuentan (ver arriba), (n, 3, 3); con_luz: tambien la luminancia media de cada uno. abierta:
    False (cerrada), True (la caza en su punto mas abierto) o (puerta, asiento) de 0 a 1: la puerta corredera (pieza 2)
    en ese punto de su recorrido, el asiento (pieza 3, desde que se abre la puerta) fuera asiento * ASIENTO_M y el arma
    (pieza 1) con el, solo si ya sale. piezas: solo esas piezas de ANI1 (y sin quitar ninguna)"""
    if abierta is True:
        abierta = (1.0, 1.0)
    up, ua = abierta if abierta else (0.0, 0.0)
    T, Lm = [], []
    v = modelo['v']
    for m in modelo['mall']:
        a, n, tex, nodo = m[4], m[5], m[6], m[7]
        p = (nodo >> 8) & 255
        if piezas is not None:
            if p not in piezas:
                continue
        elif p in PIEZAS_FUERA and not (up > 0 and p == 3):
            continue
        if n < 3 or (tex >= 0 and modelo['tex'][tex][2] & 0x400):
            continue
        if piezas is None and p == P_ARMA and not ua > 0:
            continue
        P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
        if p == 2:
            P = P + desplaza_puerta(up)
        if p in (P_ARMA, 3):
            P = P + (ASIENTO_M * ua, 0, 0)
        if 0 < p < 12:
            P = P + modelo['pz'][p, :3]
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
        c = v['c'][a:a + n].astype(np.uint32)
        l = .3 * ((c >> 16) & 255) + .59 * ((c >> 8) & 255) + .11 * (c & 255)
        l = np.where((c >> 24) == RELLENO_ALFA, 0.0, l)           # (los rellenos de conv_ecto1.rellena: como los parches)
        Lm.append((l[:-2] + l[1:-1] + l[2:]) / 3)
    T, Lm = np.concatenate(T), np.concatenate(Lm)
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10
    return (T[a], Lm[a]) if con_luz else T[a]


def atraviesa(modelo, pasos=41, celda=.01, holgura=.005, y_brazo=.265):
    """(Rev 2.15.37) la puerta corredera no atraviesa la carroceria (aleta, paso de rueda, escalera, manguera...) en
    ningun punto de su recorrido: en pasos puntos de u entre el fin del primer tramo (ya fuera) y 1, la puerta (pieza 2,
    sin el brazo de abajo, que va en su carril: por debajo de y_brazo) en una reticula (y, z) de celda m con su x
    minima y maxima; ninguna muestra de la carroceria (pieza 0, sin lo aditivo) puede caer en la misma celda (o en
    las vecinas) entre esas x (con holgura). En el primer tramo la puerta solo sale hacia fuera, en su propio sitio.
    Da [(u, punto de la carroceria, x de la puerta)] de los choques (vacio: limpio)"""
    D = triangulos(modelo, piezas=(2,))
    B = triangulos(modelo, piezas=(0,))
    Pd, _ = _muestras(D, celda / 2); Pb, _ = _muestras(B, celda / 2)
    Pd = Pd[Pd[:, 1] >= y_brazo]
    choques = []
    for u in np.linspace(PUERTA_U1, 1.0, pasos):
        Q = Pd + desplaza_puerta(u)
        lo, hi = Q.min(0) - celda, Q.max(0) + celda
        Bq = Pb[np.all((Pb >= lo) & (Pb <= hi), axis=1)]
        if not len(Bq):
            continue
        y0, z0 = lo[1], lo[2]
        ny, nz = int((hi[1] - y0) / celda) + 2, int((hi[2] - z0) / celda) + 2
        gmin, gmax = np.full((ny, nz), 9.0), np.full((ny, nz), -9.0)
        iy, iz = ((Q[:, 1] - y0) / celda).astype(int), ((Q[:, 2] - z0) / celda).astype(int)
        np.minimum.at(gmin, (iy, iz), Q[:, 0]); np.maximum.at(gmax, (iy, iz), Q[:, 0])
        jy, jz = ((Bq[:, 1] - y0) / celda).astype(int), ((Bq[:, 2] - z0) / celda).astype(int)
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                ky, kz = np.clip(jy + dy, 0, ny - 1), np.clip(jz + dz, 0, nz - 1)
                malo = (Bq[:, 0] > gmin[ky, kz] - holgura) & (Bq[:, 0] < gmax[ky, kz] + holgura)
                for k in np.flatnonzero(malo)[:3]:
                    choques.append((float(u), Bq[k], float(gmin[ky[k], kz[k]])))
    return choques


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
    abierta: con la puerta de la caza abierta y el asiento fuera (True) o en un punto (puerta, asiento) del recorrido"""
    from conv_stl_coche import lee_ord7
    m = lee_ord7(ruta)
    T, L = triangulos(m, True, abierta)
    if tol is None:
        tol = TOL * (.76 if not ruta.upper().endswith('L.DAT') else 1.0)
    return flotantes(T, tol, L)


def lee_ord7_(ruta):
    from conv_stl_coche import lee_ord7
    return lee_ord7(ruta)


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dat', nargs='+')
    ap.add_argument('--tol', type=float)
    ap.add_argument('--abierta', action='store_true', help='la caza abierta: puerta corredera abierta y asiento fuera')
    ap.add_argument('--recorrido', action='store_true',
                    help='(Rev 2.15.37) la caza en todos los puntos de RECORRIDO y la puerta sin atravesar la carroceria')
    a = ap.parse_args()
    malo = 0
    for r in a.dat:
        for ab in (RECORRIDO if a.recorrido else (a.abierta,)):
            res = revisa_dat(r, a.tol, ab)
            print('%s%s: %d piezas flotan' % (r, (' (caza: puerta %.2f, asiento %.2f)' % ab) if isinstance(ab, tuple) else ' (caza abierta)' if ab else '', len(res)))
            for c, t, n, h in res:
                print('  centro (%.3f, %.3f, %.3f) m, tamano %.3f x %.3f x %.3f, %d triangulos: hueco %.1f cm' % (*c, *t, n, 100 * h))
            malo |= bool(res)
        if a.recorrido:
            ch = atraviesa(lee_ord7_(r))
            print('%s: la puerta corredera atraviesa la carroceria en %d puntos' % (r, len(ch)))
            for u, b, x in ch[:12]:
                print('  u %.3f: carroceria en (%.3f, %.3f, %.3f), puerta desde x %.3f' % (u, *b, x))
            malo |= bool(ch)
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
