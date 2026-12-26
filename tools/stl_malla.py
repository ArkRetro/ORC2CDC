#!/usr/bin/env python3
"""stl_malla.py: geometria para tools/conv_stl_coche.py (un STL de impresion 3D -> la carroceria de un coche del
juego). Solo numpy y la biblioteca estandar; todo determinista (sin azar ni orden de diccionarios dependiente de la
ejecucion): dos pasadas dan los mismos bytes.

 - lee_stl / suelda: STL binario -> vertices unicos y triangulos.
 - agrupa: decimacion por celdas (un vertice por celda de una rejilla, en el minimo de la cuadrica de sus caras: las
   aristas vivas se quedan en su sitio) para bajar de cientos de miles de triangulos a decenas de miles.
 - parte_plano: corta la malla por un plano (los triangulos que lo cruzan se parten; las aristas compartidas se
   parten una sola vez: sin grietas).
 - zonas: materiales por zonas (poligonos en una proyeccion ortogonal) con el borde cortado en la malla.
 - simplifica: colapso de aristas con cuadricas (Garland-Heckbert) hasta un numero de triangulos, respetando los
   bordes abiertos, los limites entre materiales y el plano de simetria.
 - normales: suaves por vertice con aristas vivas (angulo entre caras mayor que el umbral: vertice partido).
"""
import heapq, struct
import numpy as np

# ------------------------------------------------------------------ entrada
def lee_stl(ruta):
    """triangulos (n, 3, 3) float64 de un STL binario"""
    with open(ruta, 'rb') as f: b = f.read()
    if len(b) < 84: raise SystemExit('STL demasiado corto: %s' % ruta)
    n = struct.unpack('<I', b[80:84])[0]
    if 84 + 50 * n != len(b): raise SystemExit('no es un STL binario (cabecera de 80 bytes, n, 50 bytes por triangulo): %s' % ruta)
    a = np.frombuffer(b, dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)
    return a['v'].astype(np.float64)

def suelda(T):
    """(vertices unicos, indices (n, 3)); fuera los triangulos degenerados"""
    V, inv = np.unique(T.reshape(-1, 3), axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    return V, F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]

def normales_cara(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-30)[:, None], a * 0.5

def compacta(V, F):
    """solo los vertices usados (en su orden)"""
    us = np.zeros(len(V), bool); us[F.ravel()] = True
    nuevo = np.cumsum(us) - 1
    return V[us], nuevo[F]

# ------------------------------------------------------------------ rejilla
def agrupa(V, F, celda, M=None, plano_x=True):
    """un vertice por celda de lado `celda`: el que minimiza la suma de las distancias al cuadrado a los planos de las
    caras de la celda (por area), regularizado hacia la media y acotado a la celda. M: material por triangulo"""
    N, A = normales_cara(V, F)
    c = np.floor(V / celda).astype(np.int64)
    c -= c.min(0); dim = c.max(0) + 1
    clave = (c[:, 0] * dim[1] + c[:, 1]) * dim[2] + c[:, 2]
    u, cel = np.unique(clave, return_inverse=True); n = len(u)
    cnt = np.bincount(cel, minlength=n).astype(float)
    med = np.stack([np.bincount(cel, V[:, k], n) for k in range(3)], 1) / cnt[:, None]
    QA = np.zeros((n, 3, 3)); Qb = np.zeros((n, 3))
    d = (N * V[F[:, 0]]).sum(1)
    for k in range(3):                                          # cada cara a las celdas de sus tres vertices
        ci = cel[F[:, k]]
        for i in range(3):
            Qb[:, i] += np.bincount(ci, A * N[:, i] * d, n)
            for j in range(3): QA[:, i, j] += np.bincount(ci, A * N[:, i] * N[:, j], n)
    lam = np.trace(QA, axis1=1, axis2=2) * 0.02 + 1e-12
    QA += lam[:, None, None] * np.eye(3)[None]; Qb += lam[:, None] * med
    P = np.linalg.solve(QA, Qb[:, :, None])[:, :, 0]
    P = np.clip(P, med - celda * 0.75, med + celda * 0.75)
    if plano_x:                                                 # las celdas con vertices del corte de simetria: en su plano
        en = np.bincount(cel, (V[:, 0] == 0.0).astype(float), n) > 0
        P[en, 0] = 0.0
    G = cel[F]
    ok = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])
    G = G[ok]; Mg = None if M is None else M[ok]
    k3 = np.sort(G, axis=1); kk = (k3[:, 0] * n + k3[:, 1]) * n + k3[:, 2]
    _, prim = np.unique(kk, return_index=True); prim.sort()   # caras repetidas (laminas aplastadas): la primera
    G = G[prim]; Mg = None if Mg is None else Mg[prim]
    P, G = compacta(P, G)
    return (P, G) if M is None else (P, G, Mg)

# ------------------------------------------------------------------ corte por un plano
def parte_plano(V, F, n, d, M=None, cuales=None, eps=1e-7):
    """parte por el plano n.p = d los triangulos que lo cruzan (cuales: mascara de los que se pueden partir; sus
    aristas se parten tambien en los vecinos, sin grietas). Devuelve V, F, M, padre (indice del triangulo de origen)"""
    s = V @ np.asarray(n, float) - d
    s[np.abs(s) < eps] = 0.0
    lado = np.sign(s).astype(int)
    E = {}; nuevos = []
    def corte(a, b):
        k = (a, b) if a < b else (b, a)
        i = E.get(k)
        if i is None:
            t = s[k[0]] / (s[k[0]] - s[k[1]])
            i = len(V) + len(nuevos); nuevos.append(V[k[0]] + (V[k[1]] - V[k[0]]) * t); E[k] = i
        return i
    cruza = (lado[F].min(1) < 0) & (lado[F].max(1) > 0)
    if cuales is not None: cruza &= cuales
    for f in np.nonzero(cruza)[0]:
        a, b, c = (int(x) for x in F[f])
        for p, q in ((a, b), (b, c), (c, a)):
            if lado[p] * lado[q] < 0: corte(p, q)
    if not E: return V, F, M, np.arange(len(F))
    Fn = []; padre = []
    for f in range(len(F)):
        t = [int(x) for x in F[f]]
        m = [E.get((t[i], t[(i + 1) % 3]) if t[i] < t[(i + 1) % 3] else (t[(i + 1) % 3], t[i])) for i in range(3)]
        k = sum(x is not None for x in m)
        if k == 0: Fn.append(t)
        elif k == 1:
            i = [x is not None for x in m].index(True); a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]; x = m[i]
            Fn.append([a, x, c]); Fn.append([x, b, c]); padre.append(f)
        elif k == 2:
            i = [x is None for x in m].index(True)               # la arista entera: (a, b); c al otro lado
            a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]; x, y = m[(i + 1) % 3], m[(i + 2) % 3]   # x en (b, c), y en (c, a)
            Fn.append([c, y, x]); Fn.append([a, b, x]); Fn.append([a, x, y]); padre.append(f); padre.append(f)
        else:
            a, b, c = t; x, y, z = m
            Fn.append([a, x, z]); Fn.append([x, b, y]); Fn.append([z, y, c]); Fn.append([x, y, z]); padre += [f, f, f]
        padre.append(f)
    padre = np.array(padre)
    V2 = np.vstack([V, np.array(nuevos)])
    return V2, np.array(Fn, np.int64), (None if M is None else M[padre]), padre

def mitad(V, F, M=None, eje=0):
    """la mitad eje >= 0 de una malla simetrica, cortada por el plano eje = 0 (los vertices del corte, a 0 exacto)"""
    n = np.zeros(3); n[eje] = 1.0
    V, F, M, _ = parte_plano(V, F, n, 0.0, M)
    V = V.copy(); V[np.abs(V[:, eje]) < 1e-7, eje] = 0.0
    ok = V[F][:, :, eje].mean(1) > 0
    F = F[ok]; M = None if M is None else M[ok]
    V, F = compacta(V, F)
    return (V, F) if M is None else (V, F, M)

def espejo(V, F, M=None, eje=0, tol=1e-9):
    """la malla entera de su mitad: la copia reflejada comparte los vertices del plano"""
    en = np.abs(V[:, eje]) <= tol
    idx = np.where(en, np.arange(len(V)), len(V) + np.cumsum(~en) - 1)
    V2 = V[~en].copy(); V2[:, eje] *= -1
    F2 = idx[F][:, ::-1]
    Vt = np.vstack([V, V2]); Ft = np.vstack([F, F2])
    return (Vt, Ft) if M is None else (Vt, Ft, np.concatenate([M, M]))

# ------------------------------------------------------------------ zonas
EJES = {'arriba': (2, 0, 1, 1.0), 'abajo': (2, 0, 1, -1.0), 'lado': (2, 1, 0, 1.0),
        'frente': (0, 1, 2, -1.0), 'atras': (0, 1, 2, 1.0)}   # (eje h, eje v, eje de la vista, signo de la normal)

def dentro(P, pol):
    """puntos (n, 2) dentro del poligono (regla par-impar)"""
    x, y = P[:, 0], P[:, 1]; r = np.zeros(len(P), bool); m = len(pol)
    for i in range(m):
        x0, y0 = pol[i]; x1, y1 = pol[(i + 1) % m]
        if y0 == y1: continue
        c = ((y0 > y) != (y1 > y)) & (x < x0 + (x1 - x0) * (y - y0) / (y1 - y0))
        r ^= c
    return r

def zonas(V, F, M, lista):
    """lista de zonas {'mat', 'vista' (EJES), 'pol' [(h, v)], 'nmin' (componente minima de la normal hacia la vista),
    'prof' (min, max) del eje de la vista o None, 'sobre' (materiales que puede pisar; por defecto 0)}: corta la malla
    por los lados de cada poligono y pone el material a los triangulos de dentro. En la mitad x >= 0: los poligonos de
    'arriba', 'frente' y 'atras' se dan con x >= 0 (el lado en x = 0 no hace falta cortarlo)"""
    for z in lista:
        h, v, e, sg = EJES[z['vista']]; pol = [tuple(map(float, p)) for p in z['pol']]
        pa = np.array(pol); mn = pa.min(0); mx = pa.max(0); nmin = z.get('nmin', 0.3); prof = z.get('prof'); sobre = z.get('sobre', (0,))
        def cand(V, F, M):
            N, _ = normales_cara(V, F); C = V[F].mean(1)
            ok = (N[:, e] * sg >= nmin) & np.isin(M, sobre)
            if prof is not None: ok &= (C[:, e] >= prof[0]) & (C[:, e] <= prof[1])
            return ok, C
        for i in range(len(pol)):
            (h0, v0), (h1, v1) = pol[i], pol[(i + 1) % len(pol)]
            if h == 0 and h0 == 0 and h1 == 0: continue        # el plano de simetria
            n = np.zeros(3); n[h] = v1 - v0; n[v] = -(h1 - h0); l = np.linalg.norm(n)
            if l < 1e-12: continue
            n /= l; d = n[h] * h0 + n[v] * v0
            ok, C = cand(V, F, M)
            T = V[F]; m2 = 0.02 * max(mx[0] - mn[0], mx[1] - mn[1]) + 1e-6
            ok &= (T[:, :, h].max(1) >= min(h0, h1) - m2) & (T[:, :, h].min(1) <= max(h0, h1) + m2) & \
                  (T[:, :, v].max(1) >= min(v0, v1) - m2) & (T[:, :, v].min(1) <= max(v0, v1) + m2)
            V, F, M, _ = parte_plano(V, F, n, d, M, ok, eps=1e-6)
        ok, C = cand(V, F, M)
        ok &= dentro(C[:, [h, v]], pol)
        M = M.copy(); M[ok] = z['mat']
    return V, F, M

# ------------------------------------------------------------------ colapso de aristas
def _q_plano(n, d, w):
    a, b, c = n
    return [w * a * a, w * a * b, w * a * c, -w * a * d, w * b * b, w * b * c, -w * b * d, w * c * c, -w * c * d, w * d * d]

def _q_err(q, p):
    x, y, z = p
    return (q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z + 2 * q[6] * y
            + q[7] * z * z + 2 * q[8] * z + q[9])

def _q_min(q):
    """el punto de error minimo (o None si la cuadrica es casi plana)"""
    a, b, c, d, e, f, g, h, i = q[0], q[1], q[2], q[1], q[4], q[5], q[2], q[5], q[7]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    tr = a + e + i
    if abs(det) < 1e-9 * tr * tr * tr or tr <= 0: return None
    r0, r1, r2 = -q[3], -q[6], -q[8]
    x = (r0 * (e * i - f * h) - b * (r1 * i - f * r2) + c * (r1 * h - e * r2)) / det
    y = (a * (r1 * i - f * r2) - r0 * (d * i - f * g) + c * (d * r2 - r1 * g)) / det
    z = (a * (e * r2 - r1 * h) - b * (d * r2 - r1 * g) + r0 * (d * h - e * g)) / det
    return (x, y, z)

def simplifica(V, F, M, objetivo, borde=20.0, limite=20.0, giro=0.2, plano_x=True, fijo=None, peso=None):
    """colapsa aristas hasta `objetivo` triangulos. borde / limite: peso de los planos que sujetan los bordes abiertos y
    los limites entre materiales; giro: coseno minimo entre la normal de una cara antes y despues; plano_x: los vertices
    con x = 0 (el corte de la mitad) no salen del plano; fijo: mascara de vertices que no se mueven; peso: por material,
    factor del error (menos de 1: se simplifica antes). Devuelve V, F, M"""
    P = [tuple(map(float, p)) for p in V]; nv = len(P)
    T = [tuple(int(i) for i in t) for t in F]; Mt = [int(m) for m in M]
    vivo = [True] * len(T); caras = [[] for _ in range(nv)]
    for f, t in enumerate(T):
        for i in t: caras[i].append(f)
    Q = [[0.0] * 10 for _ in range(nv)]
    def normal(a, b, c):
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        l = (nx * nx + ny * ny + nz * nz) ** 0.5
        return (nx, ny, nz, l)
    def suma(q, r):
        for k in range(10): q[k] += r[k]
    aris = {}
    for f, t in enumerate(T):
        nx, ny, nz, l = normal(P[t[0]], P[t[1]], P[t[2]])
        if l <= 0: continue
        n = (nx / l, ny / l, nz / l); d = n[0] * P[t[0]][0] + n[1] * P[t[0]][1] + n[2] * P[t[0]][2]
        w = 0.5 * l * (1.0 if peso is None else peso.get(Mt[f], 1.0))
        q = _q_plano(n, d, w)
        for i in t: suma(Q[i], q)
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): aris.setdefault((a, b) if a < b else (b, a), []).append(f)
    enplano = [plano_x and p[0] == 0.0 for p in P]
    borde_v = [False] * nv
    for (a, b), fs in sorted(aris.items()):
        mats = {Mt[f] for f in fs}
        if len(fs) == 1 or len(mats) > 1:
            if len(fs) == 1 and enplano[a] and enplano[b]: continue   # el corte de simetria no es un borde
            wq = borde if len(fs) == 1 else limite
            borde_v[a] = borde_v[b] = True
            for f in fs:                                        # plano por la arista, perpendicular a la cara
                t = T[f]; nx, ny, nz, l = normal(P[t[0]], P[t[1]], P[t[2]])
                if l <= 0: continue
                ex, ey, ez = P[b][0] - P[a][0], P[b][1] - P[a][1], P[b][2] - P[a][2]
                px, py, pz = ey * nz - ez * ny, ez * nx - ex * nz, ex * ny - ey * nx
                pl = (px * px + py * py + pz * pz) ** 0.5
                if pl <= 0: continue
                el2 = ex * ex + ey * ey + ez * ez
                n = (px / pl, py / pl, pz / pl); d = n[0] * P[a][0] + n[1] * P[a][1] + n[2] * P[a][2]
                q = _q_plano(n, d, wq * el2)
                suma(Q[a], q); suma(Q[b], q)
    ver = [0] * nv; monton = []
    def coste(a, b):
        q = [Q[a][k] + Q[b][k] for k in range(10)]
        fa = fijo is not None and fijo[a]; fb = fijo is not None and fijo[b]
        if fa and fb: return None
        if fa: cand = [P[a]]
        elif fb: cand = [P[b]]
        elif enplano[a] != enplano[b]: cand = [P[a] if enplano[a] else P[b]]
        else:
            cand = [P[a], P[b], tuple((P[a][k] + P[b][k]) * 0.5 for k in range(3))]
            o = _q_min(q)
            if o is not None:
                l2 = sum((P[a][k] - P[b][k]) ** 2 for k in range(3)); m = cand[2]
                if sum((o[k] - m[k]) ** 2 for k in range(3)) <= 4.0 * l2: cand.append(o)
            if enplano[a]: cand = [(0.0, c[1], c[2]) for c in cand]
        mejor = None
        for c in cand:
            e = _q_err(q, c)
            if mejor is None or e < mejor[0]: mejor = (e, c)
        return mejor
    def mete(a, b):
        if a > b: a, b = b, a
        r = coste(a, b)
        if r is not None: heapq.heappush(monton, (r[0], a, b, ver[a], ver[b], r[1]))
    for (a, b) in sorted(aris): mete(a, b)
    nt = sum(1 for t in T if len(set(t)) == 3)
    del aris
    while nt > objetivo and monton:
        e, a, b, va, vb, c = heapq.heappop(monton)
        if ver[a] != va or ver[b] != vb: continue
        # las caras que quedan no pueden darse la vuelta ni quedar sin area
        mal = False; comunes = 0
        for u, o in ((a, b), (b, a)):
            for f in caras[u]:
                if not vivo[f]: continue
                t = T[f]
                if o in t:
                    if u == a: comunes += 1
                    continue
                n0 = normal(P[t[0]], P[t[1]], P[t[2]])
                p3 = [c if i == u else P[i] for i in t]; n1 = normal(*p3)
                if n1[3] <= 1e-14 or n0[3] <= 0: mal = True; break
                if (n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2]) < giro * n0[3] * n1[3]: mal = True; break
            if mal: break
        if mal: continue
        # b -> a
        P[a] = c; suma(Q[a], Q[b]); ver[a] += 1; ver[b] += 1
        enplano[a] = enplano[a] or enplano[b]; borde_v[a] = borde_v[a] or borde_v[b]
        if fijo is not None: fijo[a] = fijo[a] or fijo[b]
        for f in caras[b]:
            if not vivo[f]: continue
            t = T[f]
            if a in t: vivo[f] = False; nt -= 1; continue
            T[f] = tuple(a if i == b else i for i in t); caras[a].append(f)
        caras[b] = []
        caras[a] = [f for f in caras[a] if vivo[f]]
        # caras repetidas (dos laminas que se juntan): fuera una
        vistos = {}
        for f in caras[a]:
            k = tuple(sorted(T[f]))
            if k in vistos: vivo[f] = False; nt -= 1
            else: vistos[k] = f
        caras[a] = [f for f in caras[a] if vivo[f]]
        vec = sorted({i for f in caras[a] for i in T[f] if i != a})
        for i in vec: mete(a, i)
    Fo = np.array([T[f] for f in range(len(T)) if vivo[f]], np.int64).reshape(-1, 3)
    Mo = np.array([Mt[f] for f in range(len(T)) if vivo[f]], np.int64)
    Vo, Fo = compacta(np.array(P), Fo)
    return Vo, Fo, Mo

# ------------------------------------------------------------------ normales y tiras
def normales(V, F, M, angulo=35.0, suelta=80.0):
    """vertices partidos por aristas vivas: dos caras de un vertice comparten normal si se llega de una a otra por
    aristas de menos de `angulo` grados (y del mismo material). Devuelve (Fn (n, 3) indices de esquina, pos (m,)
    indice de vertice de cada esquina, N (m, 3) normales unitarias hacia fuera)"""
    Nc, A = normales_cara(V, F); cu = np.cos(np.radians(angulo)); cs = np.cos(np.radians(suelta))
    por_v = [[] for _ in range(len(V))]
    for f, t in enumerate(F):
        for k in range(3): por_v[int(t[k])].append((f, k))
    Fn = np.zeros_like(F); pos = []; Nn = []
    for v, L in enumerate(por_v):
        if not L: continue
        fs = [f for f, _ in L]; n = len(fs); gr = list(range(n))
        def raiz(i):
            while gr[i] != i: gr[i] = gr[gr[i]]; i = gr[i]
            return i
        for i in range(n):
            ti = set(int(x) for x in F[fs[i]])
            for j in range(i + 1, n):
                if M[fs[i]] != M[fs[j]]: continue
                if len(ti & set(int(x) for x in F[fs[j]])) >= 2 and float(Nc[fs[i]] @ Nc[fs[j]]) >= cu:
                    gr[raiz(j)] = raiz(i)
        # una cara sola en su grupo (una astilla entre dos aristas vivas): con la vecina de normal mas parecida si no
        # pasa de `suelta` grados (su normal propia chispea en el reflejo y rompe las tiras)
        cuenta = {}
        for i in range(n): cuenta[raiz(i)] = cuenta.get(raiz(i), 0) + 1
        for i in range(n):
            if cuenta[raiz(i)] != 1: continue
            ti = set(int(x) for x in F[fs[i]]); mejor = None
            for j in range(n):
                if j == i or M[fs[i]] != M[fs[j]] or len(ti & set(int(x) for x in F[fs[j]])) < 2: continue
                d = float(Nc[fs[i]] @ Nc[fs[j]])
                if d >= cs and (mejor is None or d > mejor[0]): mejor = (d, j)
            if mejor is not None:
                a, b = raiz(i), raiz(mejor[1])
                if a != b: gr[a] = b; cuenta[b] = cuenta.get(b, 0) + cuenta[a]
        ids = {}
        for i in range(n):
            r = raiz(i)
            if r not in ids: ids[r] = len(pos); pos.append(v); Nn.append(np.zeros(3))
            # peso: area por el angulo de la esquina
            f, k = L[i]; t = F[f]; a = V[t[(k + 1) % 3]] - V[v]; b = V[t[(k + 2) % 3]] - V[v]
            la = np.linalg.norm(a) * np.linalg.norm(b)
            ang = np.arccos(np.clip(float(a @ b) / la, -1, 1)) if la > 0 else 0.0
            Nn[ids[r]] = Nn[ids[r]] + Nc[f] * ang
            Fn[f, k] = ids[r]
    Nn = np.array(Nn); l = np.linalg.norm(Nn, axis=1)
    Nn = Nn / np.maximum(l, 1e-12)[:, None]
    return Fn, np.array(pos, np.int64), Nn

def tiras(tris, maximo=256, giro=True):
    """tiras voraces (como tools/conv_coche.py tiras con giro): desde el triangulo libre con menos vecinos, hacia
    delante y hacia atras; cuando no puede seguir por la ultima arista sigue por la otra (repite un vertice). Sin
    descarte de caras el sentido da igual. Devuelve [indices]"""
    por = {}
    for f, t in enumerate(tris):
        for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): por.setdefault((e[0], e[1]) if e[0] < e[1] else (e[1], e[0]), []).append(f)
    libre = [True] * len(tris)
    def ar(a, b): return por.get((a, b) if a < b else (b, a), ())
    def grado(f):
        t = tris[f]
        return sum(1 for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])) for g in ar(*e) if g != f and libre[g])
    def sigue(s, us):
        while len(s) < maximo:
            rec = [g for g in ar(s[-2], s[-1]) if libre[g] and g not in us]
            gir = [g for g in ar(s[-3], s[-1]) if libre[g] and g not in us] if giro and len(s) + 2 <= maximo else []
            gr = min(rec, key=lambda x: (grado(x), x)) if rec else None
            gg = min(gir, key=lambda x: (grado(x), x)) if gir else None
            # recto si se puede, salvo que el del giro se quede sin salida (grado menor): un vertice repetido cuesta
            # menos que empezar otra tira para el
            if gr is not None and (gg is None or grado(gr) <= grado(gg) + 1):
                r = [i for i in tris[gr] if i != s[-2] and i != s[-1]]
                if len(r) != 1: break
                s.append(r[0]); us.add(gr)
            elif gg is not None:
                r = [i for i in tris[gg] if i != s[-3] and i != s[-1]]
                if len(r) != 1: break
                s += [s[-3], r[0]]; us.add(gg)
            else: break
        return s
    res = []; orden = [(grado(f), f) for f in range(len(tris))]; heapq.heapify(orden)
    while orden:
        g0, f = heapq.heappop(orden)
        if not libre[f]: continue
        g1 = grado(f)
        if g1 != g0: heapq.heappush(orden, (g1, f)); continue      # (el grado de cuando se metio ya no vale)
        mejor = None
        for r in range(3):
            t = tris[f]; us = {f}; s = sigue([t[r], t[(r + 1) % 3], t[(r + 2) % 3]], us)
            s.reverse(); s = sigue(s, us)
            if mejor is None or len(us) > len(mejor[1]): mejor = (s, us)
        for g in mejor[1]: libre[g] = False
        for g in sorted(mejor[1]):                                 # los vecinos libres, con su grado de ahora
            t = tris[g]
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                for h in ar(*e):
                    if libre[h]: heapq.heappush(orden, (grado(h), h))
        res.append(mejor[0])
    return res

# ------------------------------------------------------------------ (Rev 2.15.43) cuchillas
def _ang_min(P):
    """el angulo menor (grados) de cada triangulo (n, 3, 3)"""
    L = np.stack([np.linalg.norm(P[:, (i + 1) % 3] - P[:, i], axis=1) for i in range(3)], 1)
    o = np.sort(L, 1)
    a2 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    return np.degrees(np.arcsin(np.clip(a2 / np.maximum(o[:, 1] * o[:, 2], 1e-12), 0, 1)))

def voltea_cuchillas(V, F, M=None, angulo=1.5, largo=0.06, giro=30.0, pasadas=6):
    """(Rev 2.15.43) las cuchillas de un colapso (triangulos de mas de `largo` de lado con un angulo menor de `angulo`
    grados: casi una recta, con la luz por vertice hacen rayas) se arreglan volteando su lado largo con el vecino del
    mismo material, si el angulo menor de los dos nuevos mejora, sus normales no se separan mas de `giro` grados de
    las de antes y la arista nueva no existe ya. Los bordes (el plano de simetria, los cortes) no se tocan. Mismos
    vertices; devuelve (F, M) y cuantas se voltearon"""
    F = F.copy(); M = np.zeros(len(F), np.int64) if M is None else M.copy()
    cg = np.cos(np.radians(giro)); hechas = 0
    for _ in range(pasadas):
        P = V[F]; am = _ang_min(P)
        L = np.stack([np.linalg.norm(P[:, (i + 1) % 3] - P[:, i], axis=1) for i in range(3)], 1)
        malas = np.flatnonzero((am < angulo) & (L.max(1) > largo))
        if not len(malas): break
        ar = {}
        for f, t in enumerate(F.tolist()):
            for i in range(3): ar[(t[i], t[(i + 1) % 3])] = f
        n0 = hechas; usada = set()
        for f in malas[np.argsort(am[malas])]:
            if f in usada: continue
            t = F[f].tolist(); i = int(np.argmax(L[f])); a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            g = ar.get((b, a))
            if g is None or g in usada or M[g] != M[f]: continue
            d = [x for x in F[g].tolist() if x != a and x != b]
            if len(d) != 1: continue
            d = d[0]
            if (c, d) in ar or (d, c) in ar or c == d: continue
            n1 = np.array([[c, a, d], [c, d, b]])
            Q = V[n1]; Nn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); ln = np.linalg.norm(Nn, axis=1)
            if (ln < 1e-14).any(): continue
            Nv = np.cross(V[F[g]][1] - V[F[g]][0], V[F[g]][2] - V[F[g]][0]); Nv /= max(np.linalg.norm(Nv), 1e-14)
            if ((Nn / ln[:, None]) @ Nv < cg).any(): continue
            if _ang_min(Q).min() <= min(am[f], _ang_min(V[F[g]][None])[0]): continue
            F[f] = n1[0]; F[g] = n1[1]; usada |= {f, g}; hechas += 1
            for x in ((a, b), (b, c), (c, a), (b, a), (a, d), (d, b)): ar.pop(x, None)
            for k, tt in ((f, n1[0]), (g, n1[1])):
                for i in range(3): ar[(int(tt[i]), int(tt[(i + 1) % 3]))] = k
        if hechas == n0: break
    return F, M, hechas
