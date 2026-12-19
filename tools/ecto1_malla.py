"""(Rev 2.15.43) La limpieza de malla del Ecto-1 sobre un modelo ORD7 generado:
  python3 -I tools/ecto1_malla.py COCHE11.DAT [--lista n]
Cuenta, en los triangulos de las tiras que se dibujan (sin lo aditivo ni la pieza 13, la vista de capo):
  - uniones: los triangulos sin area (dos esquinas en el mismo sitio: las uniones de tiras de conv_delorean.junta_tiras
    y los giros de tira; o las tres en linea, los degenerados ya aplanados por aplana): no se dibujan ni cuentan;
  - degenerados: triangulos con las tres esquinas distintas pero sin superficie que se vea (area < AREA_MIN) o agujas
    (altura menor que AGUJA_ALTO con el lado mayor de al menos AGUJA_LARGO): la reduccion los deja en abanico y se ven
    como rayas o puntas sueltas;
  - aristas abiertas visibles: aristas de la pintura de un solo triangulo (los vertices soldados a SOLDA) que no se apoyan en otra
    superficie (a mas de APOYO de cualquier otro triangulo) y que se ven desde alguna de las vistas de
    tools/ecto1_rendijas.py (la cara del pixel de su punto medio esta a menos de VISIBLE de la arista).
Codigo de salida 1 si hay degenerados o aristas abiertas visibles."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

AREA_MIN = 2e-7         # m2 (2 mm2)
AGUJA_ALTO = .0015      # m
AGUJA_LARGO = .03       # m
SOLDA = 2e-4            # m
APOYO = .006            # m
VISIBLE = .012          # m
PLANO = 2e-5           # m: altura por debajo de la cual el triangulo no tiene superficie (no se dibuja)
LARGO_MIN = .015        # m: aristas mas cortas no se ven a la escala del juego


def triangulos(modelo, piezas_fuera=(13,)):
    """(T (n, 3, 3), malla de cada triangulo, union bool): todos los triangulos de las tiras que se dibujan, las
    piezas 1..11 en su sitio (pz); union: dos esquinas en el mismo sitio"""
    v, pz = modelo['v'], modelo['pz']
    T, K = [], []
    for k, m in enumerate(modelo['mall']):
        a, n, tex, nodo = m[4], m[5], m[6], m[7]
        p = (nodo >> 8) & 255
        if n < 3 or p in piezas_fuera or (tex >= 0 and modelo['tex'][tex][2] & 0x400):
            continue
        P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
        if 0 < p < 12:
            P = P + pz[p, :3]
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
        K.append(np.full(n - 2, k))
    T, K = np.concatenate(T), np.concatenate(K)
    # (las uniones y los triangulos sin area: la consola no dibuja nada)
    return T, K, sin_area(T)


def sin_area(T):
    """los triangulos que no se dibujan: altura menor que PLANO (las esquinas en linea, con el redondeo a float32)"""
    a2 = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    L = np.max(np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2), axis=1)
    return a2 <= PLANO * np.maximum(L, 1e-9)


def degenerados(T):
    """indices de los triangulos (sin uniones) sin superficie o en aguja"""
    e = np.stack((T[:, 1] - T[:, 0], T[:, 2] - T[:, 1], T[:, 0] - T[:, 2]), 1)
    L = np.linalg.norm(e, axis=2)
    area = .5 * np.linalg.norm(np.cross(e[:, 0], -e[:, 2]), axis=1)
    largo = L.max(1)
    alto = 2 * area / np.maximum(largo, 1e-12)
    malo = (area < AREA_MIN) | ((alto < AGUJA_ALTO) & (largo >= AGUJA_LARGO))
    return np.flatnonzero(malo)


def aristas_abiertas(T, K=None):
    """(n, 2, 3): las aristas de un solo triangulo (vertices soldados a SOLDA), sin las mas cortas que LARGO_MIN; con K
    (la malla de cada triangulo), tambien la malla de cada arista"""
    q = np.round(T.reshape(-1, 3) / SOLDA).astype(np.int64)
    _, idx = np.unique(q, axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    E = np.concatenate((idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]))
    P = np.concatenate((T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]))
    E.sort(1)
    _, inv, cnt = np.unique(E, axis=0, return_inverse=True, return_counts=True)
    uno = cnt[inv.ravel()] == 1
    A = P[uno]
    largo = np.linalg.norm(A[:, 1] - A[:, 0], axis=1) >= LARGO_MIN
    if K is None:
        return A[largo]
    return A[largo], np.concatenate((K, K, K))[uno][largo]


def sueltas(A, T, apoyo=APOYO):
    """de las aristas A, las que no se apoyan en ningun triangulo que no las contenga (muestras a 1/4, 1/2 y 3/4)"""
    from scipy.spatial import cKDTree
    import ecto1_flotantes as ef
    S, I = ef._muestras(T, .003)
    arbol = cKDTree(S)
    fuera = []
    for j, (a, b) in enumerate(A):
        libre = 0
        for t in (.25, .5, .75):
            p = a + t * (b - a)
            # una muestra a menos de apoyo que no este en la propia arista (su triangulo pasa por ella)
            cerca = arbol.query_ball_point(p, apoyo)
            ok = False
            for c in cerca:
                tri = T[I[c]]
                # el triangulo contiene la arista: sus dos extremos son esquinas suyas
                if (np.min(np.linalg.norm(tri - a, axis=1)) < 2 * SOLDA and np.min(np.linalg.norm(tri - b, axis=1)) < 2 * SOLDA):
                    continue
                ok = True
                break
            libre += not ok
        if libre >= 2:
            fuera.append(j)
    return np.array(fuera, int)


def visibles(modelo, A, vistas=None):
    """de las aristas A, las que se ven en alguna vista de ecto1_rendijas: [(j, vista)]"""
    import ecto1_rendijas as er
    from visor_coche_ord7 import textures
    imgs = textures(modelo)
    vistas = vistas or er.VISTAS
    vis = {}
    for nombre, yaw, el in vistas:
        _, depth, malla, _, (lo, right, up, eye) = er.pinta(modelo, imgs, yaw, el)
        H, W = depth.shape
        for j, (a, b) in enumerate(A):
            if j in vis:
                continue
            for t in (.3, .5, .7):
                p = a + t * (b - a)
                x, y = int((p @ right - lo[0]) / er.PIXEL), int((lo[1] - p @ up) / er.PIXEL)
                if 0 <= x < W and 0 <= y < H and np.isfinite(depth[y, x]) and depth[y, x] - p @ eye < VISIBLE:
                    vis[j] = nombre
                    break
    return sorted(vis.items())


def es_pintura(modelo, k):
    """la malla k es de la pintura (CEX2 tipo 2 con ranura de color): la chapa blanca"""
    sp = modelo['esp'].get(k)
    return bool(sp and sp[0] == 2 and sp[1] >= 0)


def revisa(modelo, con_vistas=True):
    """las aristas abiertas cuentan solo en la pintura (la chapa: las molduras, el equipo del techo y las piezas finas,
    de una sola cara, tienen el borde abierto por construccion)"""
    T, K, u = triangulos(modelo)
    Tn, Kn = T[~u], K[~u]
    d = degenerados(Tn)
    A, KA = aristas_abiertas(Tn, Kn)
    A = A[np.array([es_pintura(modelo, k) for k in KA], bool)] if len(A) else A
    s = sueltas(A, Tn) if len(A) else np.zeros(0, int)
    v = visibles(modelo, A[s]) if (con_vistas and len(s)) else []
    return {'triangulos': len(Tn), 'uniones': int(u.sum()), 'degenerados': d, 'Tn': Tn, 'Kn': Kn,
            'abiertas': A, 'sueltas': s, 'visibles': v}


def main():
    import argparse
    from conv_stl_coche import lee_ord7
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dat', nargs='+')
    ap.add_argument('--lista', type=int, default=20)
    ap.add_argument('--sin-vistas', action='store_true')
    a = ap.parse_args()
    malo = 0
    for r in a.dat:
        m = lee_ord7(r)
        res = revisa(m, not a.sin_vistas)
        Tn, Kn, A, s = res['Tn'], res['Kn'], res['abiertas'], res['sueltas']
        print('%s: %d triangulos (+%d uniones), %d degenerados, %d aristas abiertas, %d sin apoyo, %d visibles'
              % (r, res['triangulos'], res['uniones'], len(res['degenerados']), len(A), len(s), len(res['visibles'])))
        for i in res['degenerados'][:a.lista]:
            k = Kn[i]
            print('  degenerado malla %d (pieza %d) en (%.3f, %.3f, %.3f)' % (k, (m['mall'][k][7] >> 8) & 255, *Tn[i].mean(0)))
        for j, vista in res['visibles'][:a.lista]:
            e = A[s[j]]
            print('  arista abierta %.1f cm en (%.3f, %.3f, %.3f), %s' % (100 * np.linalg.norm(e[1] - e[0]), *e.mean(0), vista))
        malo |= bool(len(res['degenerados']) or len(res['visibles']))
    sys.exit(1 if malo else 0)


if __name__ == '__main__':
    main()


# ------------------------------------------------------------------ al convertir: aplanar los degenerados
def aplana(model, max_mov=.004, vueltas=4, dice=print):
    """(Rev 2.15.43) los triangulos degenerados (agujas y astillas de la reduccion) de un modelo en construccion
    (conv_stl_coche.Sal), sin area: la esquina mas cercana al lado opuesto se lleva a la recta de ese lado (como mucho
    max_mov), en todas las mallas de la misma pieza que tienen un vertice en ese sitio (las tiras comparten vertices
    por posicion: no se abre ninguna junta). El triangulo queda sin superficie (no se dibuja) y los vecinos se mueven
    menos de max_mov. Devuelve cuantas esquinas"""
    n = 0
    for _ in range(vueltas):
        T, R = [], []
        for k, m in enumerate(model.mallas):
            if len(m['v']) < 3 or (m['tex'] >= 0 and model.tex[m['tex']][2] & 0x400):
                continue
            v = m['v']
            P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
            c = len(P)
            T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
            R.append(np.stack([np.column_stack((np.full(c - 2, k), np.arange(c - 2) + d)) for d in (0, 1, 2)], 1))
        T, R = np.concatenate(T), np.concatenate(R)
        sel = np.flatnonzero(~sin_area(T))
        sel = sel[degenerados(T[sel])]
        if not len(sel):
            break
        idx = {}
        for k, m in enumerate(model.mallas):
            v = m['v']
            for i in range(len(v)):
                idx.setdefault((m['nodo'], round(float(v['x'][i]), 6), round(float(v['y'][i]), 6), round(float(v['z'][i]), 6)), []).append((k, i))
        hecho = set()
        mov = 0
        for t in sel:
            tri = T[t]
            mejor = None
            for j in range(3):
                x, a, b = tri[j], tri[(j + 1) % 3], tri[(j + 2) % 3]
                ab = b - a
                L2 = ab @ ab
                if L2 < 1e-12:
                    continue
                s = (x - a) @ ab / L2           # (sin recortar: en las agujas obtusas la esquina queda fuera del lado)
                q = a + s * ab
                d = np.linalg.norm(q - x)
                if mejor is None or d < mejor[0]:
                    mejor = (d, j, q)
            if mejor is None or mejor[0] > max_mov:
                continue
            d, j, q = mejor
            k0, i0 = R[t, j]
            m0 = model.mallas[k0]
            clave = (m0['nodo'], round(float(m0['v']['x'][i0]), 6), round(float(m0['v']['y'][i0]), 6), round(float(m0['v']['z'][i0]), 6))
            if clave in hecho:
                continue
            hecho.add(clave)
            for k, i in idx.get(clave, ()):
                v = model.mallas[k]['v']
                v['x'][i], v['y'][i], v['z'][i] = q
            mov += 1
        n += mov
        if not mov:
            break
    dice('  aplanados: %d esquinas de triangulos degenerados' % n)
    return n

