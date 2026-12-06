#!/usr/bin/env python3
"""lamparas_tunel.py <datos/> <salida/> [--segs 22,54] [--informe] [--png DIR] [--lmp1]

Los EMISORES de luz de los tuneles, uno a uno y por etapa (rama lamp2, 2026-12-06; DESVIACION pedida, docs/PARIDAD.md
"Emisores de luz de los tuneles sobre el coche"). El original no ilumina el coche con las lamparas; aqui cada punto de
luz deja su brillo en la carroceria al pasar (demo/main.c luz_aplica) y todo sale de los datos de la etapa:

 1. TUNELES. Se recorren TODAS las etapas (SEGnn.DAT: tambien las invertidas y las variantes de mision) y en cada punto
    de la ruta (cada 4 m) se mira hacia arriba, en el centro y a LADOS m a cada lado, contra la geometria opaca (lista 0,
    sin los nodos lejanos ni los carteles): hay techo si los tres dan con algo entre TECHO_MIN y TECHO_MAX m sobre la
    calzada. Un tramo cubierto son TRAMO_MIN m seguidos o mas (se tapan los huecos de HUECO m). Un puente o un tronco
    caido (SEQU) son cortos o no llevan luces: un tramo cubierto solo es un TUNEL ILUMINADO si dentro hay EMIS_MIN
    emisores o mas. El juego ya no tira rayos para saber si esta en un tunel: lo esta entre el principio y el final de
    cada tunel de esta tabla (sin falsos tuneles).
 2. EMISORES. Dentro de cada tramo cubierto (y MARGEN m antes y despues: las de la boca) se buscan las mallas pequenas
    (arista de TAM_MAX m como mucho) que EMITEN: color = media de la textura (pesada por su alfa) x color medio de los
    vertices (que ya lleva la emision del material del original: tools/luz_horneada.py lo hornea desde la ISO). Emite
    una malla translucida o aditiva (listas 2 y 3: el resplandor de las lamparas, blanco en LASV, SNOW y METR, naranja
    de sodio en ALAS) con el canal mayor >= LUM_MIN, o una opaca / de recorte (listas 0 y 1) igual de clara y ademas
    saturada (max - min >= SAT_MIN: las llamas de las antorchas de MAYA) o casi blanca (>= LUM_BLANCO). Tiene que estar
    sobre la calzada o junto a ella (a LADO m del borde mas lejano como mucho, a los dos lados) entre ALTO_MIN m y el techo. Una textura que solo
    da REPITE_MIN grupos o menos en la etapa no cuenta (un rotulo suelto no es una lampara).
 3. Las mallas de una misma lampara se juntan (enlace simple: centros a menos de JUNTA m en s, lado y alto). Por emisor:
    s en la ruta (el punto mas cercano, proyectado en su tramo), desplazamiento lateral con signo (+ a la derecha, como
    la x del coche en la ruta), altura sobre la calzada, color medio, tamano (la extension mayor) e intensidad (del
    area que emite: sqrt(area x claridad / AREA_REF), 1 como mucho).
 4. LAMPARAS.DAT ('LMP2', n): n entradas de 4 bytes (desplazamiento / 2 u16, emisores u16; 0: sin tuneles) por SEGnn
    (0..n-1) y despues, por etapa (desplazamiento par): tuneles (u8), tipos (u8), los tuneles (u16 s0, u16 s1, en octavos
    de metro), los tipos de emisor de la etapa (6 bytes: r, g, b, alto en octavos de metro, tamano en medios metros,
    intensidad 255 = 1; el alto va a medios metros y el color a 5 bits para que salgan pocos) y los emisores de menor a
    mayor s, 4 bytes cada uno: s (u16, octavos de metro), lado (i8, cuartos de metro) y tipo (u8). Menos de 4 KB: va
    entero en la RAM de arranque. --lmp1 escribe el formato anterior ('LMP1': solo la s de cada lampara; el juego de la
    rama lamp2 lo ignora sin fallar y el de antes lo usa).

--informe: no escribe LAMPARAS.DAT; lista por etapa los tramos cubiertos, los tuneles iluminados, cuantos emisores, su
separacion media, colores, alturas y lados. --png DIR: ademas un plano cenital por etapa con tunel (NN_ZONA_lamparas.png):
la ruta enderezada (s a lo largo, 1 px = 0,5 m; el lado a lo ancho), la calzada, los tramos cubiertos y cada emisor con
su color y su tamano.

Repetible: con los mismos datos sale el mismo fichero byte a byte. Los datos del juego no van al repositorio; la
salida tampoco."""
import os, sys, struct, argparse
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import sombra_ruta as sr

LADOS = 2.2                          # m: los rayos del techo, en el centro y a cada lado (como los del juego)
TECHO_MIN, TECHO_MAX = 2.5, 20.0     # m sobre la calzada (la boveda de LASV, 15,4 m en el centro)
TRAMO_MIN = 30.0                     # m de techo seguidos (demo/main.c TUNEL_MIN)
HUECO = 8.0                          # m: huecos del techo que se tapan
EMIS_MIN = 3                         # emisores para que un tramo cubierto sea un tunel iluminado
MARGEN = 12.0                        # m antes y despues del tramo: las lamparas de la boca
TAM_MAX = 8.0                        # m: arista mayor de la malla que emite
LUM_MIN = 200.0                      # canal mayor (0..255) del color de la malla
SAT_MIN = 60.0                       # listas 0 y 1: max - min de los canales (las llamas), o
LUM_BLANCO = 235.0                   #   el canal menor (un foco blanco opaco)
ALTO_MIN = 1.0                       # m sobre la calzada
LADO = 8.0                           # m fuera del borde (el mas lejano del centro de la ruta) como mucho
JUNTA = 3.0                          # m: mallas de una misma lampara
REPITE_MIN = 2                       # una textura con estos grupos o menos en la etapa no es una lampara
AREA_REF = 4.0                       # m2 de resplandor blanco que dan la intensidad 1
NSEG = 100
TIPOS_MAX = 255


def segs_zonas(D):
    """zona de cada SEGnn de CURSO.DAT (todas)"""
    b = open(os.path.join(D, 'CURSO.DAT'), 'rb').read()
    assert b[:4] == b'CUR1'
    n, R = struct.unpack_from('<2I', b, 4); res = {}
    def regs(o, n):
        for i in range(n):
            p = o + R * i; res.setdefault(b[p + 4], b[p:p + 4].decode('latin-1').rstrip('\0'))
    regs(12, n); o = 12 + R * n
    if b[o:o + 4] == b'CURS':
        for k in range(struct.unpack_from('<I', b, o + 4)[0]):
            i, oo, nn = struct.unpack_from('<3I', b, o + 8 + 12 * k); regs(oo, nn)
    return res


def color_tex(m, t, cache):
    """color medio (rgb 0..255) de la textura t, pesado por su alfa"""
    if t not in cache:
        import vq
        try:
            w, h, fmt, lista, o, tam = m.tex[t]; n = ((fmt >> 16) & 255) + 1; b = m.d[m.blob + o:m.blob + o + tam]
            a = np.asarray(vq.decodifica(b, w, h, fmt & 255, n) if fmt & 0x100 else vq.decodifica16(b, w, h, fmt & 255)).astype(np.float64)
            al = a[..., 3:4] / 255.0
            cache[t] = (a[..., :3] * al).sum((0, 1)) / max(float(al.sum()), 1e-6)
        except Exception:
            cache[t] = np.zeros(3)
    return cache[t]


def marco(R):
    """delante y derecha (x, z) de cada punto de la ruta"""
    n = len(R); fw = np.zeros((n, 2)); fw[:-1] = R[1:, [0, 2]] - R[:-1, [0, 2]]; fw[-1] = fw[-2]
    fw /= np.maximum(np.linalg.norm(fw, axis=1), 1e-6)[:, None]
    return fw, np.stack([-fw[:, 1], fw[:, 0]], 1)           # la derecha: (-fz, fx), como sombra_ruta.muestras


def altura(A, x):
    """la calzada en el desvio x del punto de ruta A (perfil de NPERF alturas de -iz-2 a dr+2, como altura_punto)"""
    iz, dr = A[3], A[4]; g = (x + iz + 2) / max(iz + dr + 4, 1e-6) * (sr.NPERF - 1)
    g = min(max(g, 0.0), sr.NPERF - 1.0); g0 = min(int(g), sr.NPERF - 2)
    return A[5 + g0] + (A[5 + g0 + 1] - A[5 + g0]) * (g - g0)


def s_ruta(R, c):
    """s (m) de la proyeccion de c en la ruta, su desvio a la derecha y el punto de la ruta alli (interpolado)"""
    d = np.hypot(R[:, 0] - c[0], R[:, 2] - c[2]); j = int(d.argmin()); best = None
    for k in (j - 1, j):
        if k < 0 or k >= len(R) - 1: continue
        a, b = R[k], R[k + 1]; sx, sz = b[0] - a[0], b[2] - a[2]; l2 = sx * sx + sz * sz
        t = ((c[0] - a[0]) * sx + (c[2] - a[2]) * sz) / l2 if l2 > 1e-6 else 0.0; t = min(max(t, 0.0), 1.0)
        px, pz = a[0] + t * sx, a[2] + t * sz; dd = np.hypot(c[0] - px, c[2] - pz)
        if best is None or dd < best[0]:
            l = np.sqrt(l2) + 1e-6; x = ((c[0] - a[0]) * -sz + (c[2] - a[2]) * sx) / l
            best = (dd, (k + t) * sr.PASO_RUTA, x, a + t * (b - a))
    _, s, x, A = best
    return s, x, A


def triangulos(m):
    """triangulos (n, 3, 3) de la lista 0 que pueden ser techo (sin nodos lejanos ni carteles)"""
    P = m.verts['p'].astype(np.float64); T = []
    for k in range(m.listas[0], m.listas[1]):
        ma = m.mallas[k]; v0, n = int(ma['v0']), int(ma['n'])
        if n < 3: continue
        nd = int(ma['nodo'])
        if 0 <= nd < m.nn and (int(m.nodos[nd]['fl']) & sr.NODO_LEJ or m.nodos[nd]['cartel'] >= 0): continue
        p = P[v0:v0 + n]; T.append(np.stack([p[:-2], p[1:-1], p[2:]], 1))
    return np.concatenate(T) if T else np.zeros((0, 3, 3))


def techo(m, T, cel=8.0):
    """altura del techo sobre la calzada (inf: cielo) en cada punto de la ruta, a -LADOS, 0 y +LADOS m: (n, 3)"""
    R = m.ruta; n = len(R); lat = (-LADOS, 0.0, LADOS); H = np.full((n, 3), np.inf)
    if not len(T): return H
    fw, de = marco(R)
    c0 = R[:, [0, 2]].min(0) - 4 * cel
    rc = {(a + i, b + j) for a, b in set(map(tuple, np.floor((R[:, [0, 2]] - c0) / cel).astype(int))) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    a = np.floor((T[:, :, [0, 2]].min(1) - c0) / cel).astype(int); b = np.floor((T[:, :, [0, 2]].max(1) - c0) / cel).astype(int)
    rmin = np.array(list(rc)).min(0); rmax = np.array(list(rc)).max(0)
    cerca = (b >= rmin).all(1) & (a <= rmax).all(1); ok = cerca & ((b - a).max(1) < 40)
    celdas = {}
    for i in np.nonzero(ok)[0]:
        for cx in range(a[i, 0], b[i, 0] + 1):
            for cz in range(a[i, 1], b[i, 1] + 1):
                if (cx, cz) in rc: celdas.setdefault((cx, cz), []).append(i)
    gr = np.nonzero(cerca & ~ok)[0]
    celdas = {k: np.r_[np.array(v, int), gr] for k, v in celdas.items()}
    for k in range(n):
        for j, x in enumerate(lat):
            p = R[k, [0, 2]] + de[k] * x
            idx = celdas.get(tuple(np.floor((p - c0) / cel).astype(int)), gr)
            if not len(idx): continue
            t = T[idx]; A, B, C = t[:, 0], t[:, 1], t[:, 2]
            d = (B[:, 2] - C[:, 2]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 2] - C[:, 2])
            v = np.abs(d) > 1e-9; d = np.where(v, d, 1.0)
            w0 = ((B[:, 2] - C[:, 2]) * (p[0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (p[1] - C[:, 2])) / d
            w1 = ((C[:, 2] - A[:, 2]) * (p[0] - C[:, 0]) + (A[:, 0] - C[:, 0]) * (p[1] - C[:, 2])) / d
            w2 = 1 - w0 - w1
            v &= (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not v.any(): continue
            y = w0[v] * A[v, 1] + w1[v] * B[v, 1] + w2[v] * C[v, 1] - altura(R[k], x)
            y = y[(y > TECHO_MIN) & (y <= TECHO_MAX)]
            if len(y): H[k, j] = y.min()
    return H


def tramos(c, minimo, hueco):
    """intervalos (i, j) de indices con c cierto, tapando los huecos de hasta `hueco` puntos, de `minimo` puntos o mas"""
    res = []; i = 0; n = len(c)
    while i < n:
        if not c[i]: i += 1; continue
        j = ult = i
        while j < n and (c[j] or j - ult <= hueco):
            if c[j]: ult = j
            j += 1
        if ult - i + 1 >= minimo: res.append((i, ult))
        i = ult + 1
    return res


def cubiertos(m):
    """tramos cubiertos de la etapa: lista de (s0, s1, alto mediano del techo en el centro), en metros"""
    H = techo(m, triangulos(m)); c = np.isfinite(H).all(1); P = sr.PASO_RUTA
    return [(a * P, b * P, float(np.median(H[a:b + 1, 1]))) for a, b in tramos(c, int(TRAMO_MIN / P) + 1, int(HUECO / P))]


def mallas_emisoras(m, cub):
    """mallas que emiten en los tramos cubiertos: filas (s, lado, alto, tamano, area, r, g, b, textura, tramo)"""
    R = m.ruta; P = m.verts['p'].astype(np.float64); C = m.verts['c']; cache = {}; S = []
    if not cub: return np.zeros((0, 10))
    ks = np.zeros(len(R), bool)
    for s0, s1, _ in cub: ks[max(0, int((s0 - MARGEN - 40) / sr.PASO_RUTA)):int((s1 + MARGEN + 40) / sr.PASO_RUTA) + 2] = True
    Rk = R[ks]
    for lista in range(4):
        for k in range(m.listas[lista], m.listas[lista + 1]):
            ma = m.mallas[k]; v0, n, t = int(ma['v0']), int(ma['n']), int(ma['tex'])
            if n < 3 or t < 0: continue
            nd = int(ma['nodo'])
            if 0 <= nd < m.nn and int(m.nodos[nd]['fl']) & sr.NODO_LEJ: continue
            c = ma['c'].astype(np.float64)
            if np.hypot(Rk[:, 0] - c[0], Rk[:, 2] - c[2]).min() > 60.0 + float(ma['r']): continue
            v = P[v0:v0 + n]; tam = float(np.ptp(v, 0).max())
            if tam > TAM_MAX: continue
            vc = C[v0:v0 + n]; rgb = np.stack([(vc >> 16) & 255, (vc >> 8) & 255, vc & 255], 1).mean(0) * color_tex(m, t, cache) / 255.0
            if rgb.max() < LUM_MIN: continue
            if lista < 2 and rgb.max() - rgb.min() < SAT_MIN and rgb.min() < LUM_BLANCO: continue
            c = v.mean(0); s, x, A = s_ruta(R, c); h = c[1] - altura(A, x)
            tr = [i for i, (s0, s1, alto) in enumerate(cub) if s0 - MARGEN <= s <= s1 + MARGEN and ALTO_MIN <= h <= alto + 3.0]
            if not tr or abs(x) > max(A[3], A[4]) + LADO: continue     # (a los dos lados por igual: en LASV la ruta va por un lado del tunel)
            area = float(0.5 * np.linalg.norm(np.cross(v[1:-1] - v[:-2], v[2:] - v[:-2]), axis=1).sum())
            S.append((s, x, h, tam, area, rgb[0], rgb[1], rgb[2], t, tr[0]))
    return np.array(S) if S else np.zeros((0, 10))


def agrupa(S):
    """junta las mallas de una misma lampara (enlace simple a JUNTA m): lista de indices por grupo"""
    n = len(S); p = list(range(n))
    def raiz(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    o = np.argsort(S[:, 0], kind='stable')
    for a in range(n):
        i = o[a]
        for b in range(a + 1, n):
            j = o[b]
            if S[j, 0] - S[i, 0] > JUNTA: break
            if S[i, 8] == S[j, 8] and np.linalg.norm(S[i, :3] - S[j, :3]) <= JUNTA: p[raiz(i)] = raiz(j)
    G = {}
    for i in range(n): G.setdefault(raiz(i), []).append(i)
    return list(G.values())


def emisores(m, info=None):
    """(tuneles iluminados [(s0, s1)], emisores (n, 9): s, lado, alto, r, g, b, tamano, intensidad, tunel) y los tramos
    cubiertos [(s0, s1, alto, emisores)] de la etapa"""
    cub = cubiertos(m); S = mallas_emisoras(m, cub); E = []
    if len(S):
        G = agrupa(S); nt = {}
        for g in G: nt[S[g[0], 8]] = nt.get(S[g[0], 8], 0) + 1
        for g in G:
            q = S[g]
            if nt[q[0, 8]] <= REPITE_MIN: continue
            w = q[:, 4] + 1e-6; c = (q[:, :3] * w[:, None]).sum(0) / w.sum(); rgb = (q[:, 5:8] * w[:, None]).sum(0) / w.sum()
            tam = float(max(np.ptp(q[:, 0]), np.ptp(q[:, 1])) + np.median(q[:, 3]))
            it = float(min(1.0, np.sqrt(w.sum() * rgb.max() / 255.0 / AREA_REF)))
            E.append((c[0], c[1], c[2], rgb[0], rgb[1], rgb[2], tam, it, q[0, 9]))
    E = np.array(sorted(E)) if E else np.zeros((0, 9))
    cub = [(s0, s1, alto, int((E[:, 8] == i).sum())) for i, (s0, s1, alto) in enumerate(cub)]
    tun = [i for i, c in enumerate(cub) if c[3] >= EMIS_MIN]
    E = E[np.isin(E[:, 8], tun)] if len(E) else E
    for k, i in enumerate(tun): E[E[:, 8] == i, 8] = k
    return [(cub[i][0], cub[i][1]) for i in tun], E, cub


def tipos(E):
    """tipos de emisor de la etapa (r, g, b, alto x 8, tamano x 2, intensidad x 255; enteros) y el de cada emisor.
    Determinista: color a 5 bits, alto a medios metros, tamano a metros e intensidad a dieciseisavos; si no caben en
    TIPOS_MAX se juntan los mas parecidos"""
    q = np.stack([*(np.clip(np.round(E[:, 3:6] / 8.0) * 8.0, 0, 255).T), np.clip(np.round(E[:, 2] * 2) * 4, 0, 255),
                  np.clip(np.round(E[:, 6]) * 2, 1, 255), np.clip(np.round(E[:, 7] * 16) * 16, 1, 255)], 1) if len(E) else np.zeros((0, 6))
    T = sorted({tuple(c) for c in q.tolist()})
    while len(T) > TIPOS_MAX:
        a = np.array(T); d = np.abs(a[:, None] - a[None]).sum(2) + np.eye(len(a)) * 1e9; i, j = np.unravel_index(d.argmin(), d.shape)
        T[min(i, j)] = tuple(np.round((a[i] + a[j]) / 2)); del T[max(i, j)]
    a = np.array(T) if T else np.zeros((0, 6))
    idx = np.abs(q[:, None] - a[None]).sum(2).argmin(1) if len(q) else np.zeros(0, int)
    return np.clip(a, 0, 255).astype(np.uint8), idx


def bloque(tun, E):
    """los bytes de una etapa: tuneles, tipos y emisores"""
    T, idx = tipos(E); b = bytearray(struct.pack('<2B', len(tun), len(T)))
    for s0, s1 in tun: b += struct.pack('<2H', int(min(max(round(s0 * 8), 0), 65535)), int(min(max(round(s1 * 8), 0), 65535)))
    b += T.tobytes()
    for e, i in zip(E, idx):
        b += struct.pack('<HbB', int(min(max(round(e[0] * 8), 0), 65535)), int(min(max(round(e[1] * 4), -127), 127)), int(i))
    return bytes(b)


def escribe(sal, tablas):
    """tablas: {seg: (tuneles, emisores)}"""
    n = max(tablas) + 1 if tablas else 0
    cab = bytearray(b'LMP2' + struct.pack('<I', n)); datos = bytearray(); o0 = 8 + 4 * n
    for seg in range(n):
        if seg not in tablas: cab += struct.pack('<2H', 0, 0); continue
        tun, E = tablas[seg]; assert len(tun) < 256 and len(E) < 65536 and not (o0 + len(datos)) & 1 and o0 + len(datos) < 131072
        cab += struct.pack('<2H', (o0 + len(datos)) >> 1, len(E)); datos += bloque(tun, E)
    open(sal, 'wb').write(bytes(cab + datos))


def escribe_lmp1(sal, tablas):
    """el formato anterior: la s de cada lampara (las filas de emisores a menos de 3 m se juntan)"""
    n = max(tablas) + 1 if tablas else 0
    cab = bytearray(b'LMP1' + struct.pack('<I', n)); datos = bytearray(); o0 = 8 + 8 * n
    for seg in range(n):
        S = np.sort(tablas[seg][1][:, 0]) if seg in tablas else np.zeros(0)
        L = np.array([g.mean() for g in np.split(S, np.nonzero(np.diff(S) > 3.0)[0] + 1)]) if len(S) else S
        q = np.clip(np.round(L * 8), 0, 65535).astype('<u2')
        cab += struct.pack('<2I', o0 + len(datos), len(q)); datos += q.tobytes()
    open(sal, 'wb').write(bytes(cab + datos))


def lee(b):
    """LAMPARAS.DAT 'LMP2' -> {seg: (tuneles [(s0, s1)], emisores (n, 8): s, lado, alto, r, g, b, tamano, intensidad)}"""
    assert b[:4] == b'LMP2', 'no es LMP2'
    n = struct.unpack_from('<I', b, 4)[0]; res = {}
    for seg in range(n):
        o, ne = struct.unpack_from('<2H', b, 8 + 4 * seg); o *= 2
        if not o: continue
        nt, ntp = struct.unpack_from('<2B', b, o); o += 2
        tun = [tuple(x / 8.0 for x in struct.unpack_from('<2H', b, o + 4 * i)) for i in range(nt)]; o += 4 * nt
        T = np.frombuffer(b, np.uint8, 6 * ntp, o).reshape(ntp, 6); o += 6 * ntp
        E = []
        for i in range(ne):
            s, x, t = struct.unpack_from('<HbB', b, o + 4 * i); assert t < ntp
            E.append((s / 8.0, x / 4.0, T[t, 3] / 8.0, *T[t, :3].tolist(), T[t, 4] / 2.0, T[t, 5] / 255.0))
        res[seg] = (tun, np.array(E).reshape(-1, 8))
    return res


def resumen(seg, zona, m, tun, E, cub, info=print):
    info('SEG%02d %-4s ruta %4d m: %d tramos cubiertos, %d tuneles iluminados, %d emisores' % (seg, zona, len(m.ruta) * sr.PASO_RUTA, len(cub), len(tun), len(E)))
    for s0, s1, alto, ne in cub:
        info('    cubierto s %6.1f-%6.1f (%3.0f m, techo a %4.1f m): %s' % (s0, s1, s1 - s0, alto, ('%d emisores' % ne) if ne >= EMIS_MIN else 'sin luces (%d): no es tunel iluminado' % ne))
    for k, (s0, s1) in enumerate(tun):
        e = E[E[:, 8] == k]; f = np.unique(np.round(e[:, 0] / 2.0)) * 2.0; d = np.diff(f)
        col = {}
        for c in np.round(e[:, 3:6]).astype(int).tolist(): col['%02X%02X%02X' % tuple(c)] = col.get('%02X%02X%02X' % tuple(c), 0) + 1
        info('    tunel s %6.1f-%6.1f: %3d emisores en %d filas%s; lado %+.1f..%+.1f m, alto %.1f..%.1f m, tamano %.1f m, intensidad %.2f; colores %s'
             % (s0, s1, len(e), len(f), (', separacion media %.1f m (mediana %.1f)' % (d.mean(), np.median(d))) if len(d) else '', e[:, 1].min(), e[:, 1].max(),
                e[:, 2].min(), e[:, 2].max(), np.median(e[:, 6]), np.median(e[:, 7]), ' '.join('%s x%d' % kv for kv in sorted(col.items(), key=lambda kv: -kv[1])[:4])))


def plano(seg, zona, m, tun, E, cub, sal):
    """plano cenital con la ruta enderezada: s a lo largo (0,5 m / px), el lado a lo ancho (0,25 m / px); un trozo por tunel"""
    from PIL import Image, ImageDraw
    R = m.ruta; filas = []
    for k, (s0, s1) in enumerate(tun):
        a, b = s0 - 30, s1 + 30; W = int((b - a) * 2) + 1; Hh = 200; im = Image.new('RGB', (W, Hh + 14), (16, 16, 20)); d = ImageDraw.Draw(im)
        for x in range(W):
            s = a + x / 2.0; i = int(min(max(s / sr.PASO_RUTA, 0), len(R) - 1)); iz, dr = R[i, 3], R[i, 4]
            dentro = any(c0 <= s <= c1 for c0, c1, _, _ in cub)
            d.line([(x, Hh / 2 - iz * 4), (x, Hh / 2 + dr * 4)], fill=(58, 58, 64) if dentro else (30, 34, 44))
        d.line([(0, Hh / 2), (W, Hh / 2)], fill=(90, 90, 90))
        for s in np.arange(np.ceil(a / 50) * 50, b, 50):
            d.line([((s - a) * 2, Hh), ((s - a) * 2, Hh + 3)], fill=(200, 200, 200)); d.text(((s - a) * 2 + 2, Hh + 2), '%d' % s, fill=(200, 200, 200))
        for e in E[E[:, 8] == k]:
            x, y, r = (e[0] - a) * 2, Hh / 2 + e[1] * 4, max(2.0, e[6] * 1.0 * (0.5 + e[7]))
            d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v) for v in e[3:6]))
        d.text((2, 1), 'SEG%02d %s tunel %d: s %.0f-%.0f, %d emisores (izquierda arriba)' % (seg, zona, k, s0, s1, int((E[:, 8] == k).sum())), fill=(255, 255, 255))
        filas.append(im)
    if not filas: return
    im = Image.new('RGB', (max(f.width for f in filas), sum(f.height + 4 for f in filas)), (0, 0, 0)); y = 0
    for f in filas: im.paste(f, (0, y)); y += f.height + 4
    os.makedirs(sal, exist_ok=True); im.save(os.path.join(sal, '%02d_%s_lamparas.png' % (seg, zona)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('datos'); ap.add_argument('salida', nargs='?'); ap.add_argument('--segs')
    ap.add_argument('--informe', action='store_true'); ap.add_argument('--png'); ap.add_argument('--lmp1', action='store_true')
    a = ap.parse_args()
    if not a.informe and not a.salida: ap.error('falta la carpeta de salida (o --informe)')
    Z = segs_zonas(a.datos); solo = {int(x) for x in a.segs.split(',')} if a.segs else None
    tablas = {}; lista = []
    for seg in range(NSEG):
        nombre = 'SEG%02d.DAT' % seg
        if (solo is not None and seg not in solo) or not os.path.isfile(os.path.join(a.datos, nombre)): continue
        m = sr.lee_ord7(a.datos, nombre); tun, E, cub = emisores(m); zona = Z.get(seg, '?')
        if a.informe or tun: resumen(seg, zona, m, tun, E, cub)
        if tun:
            tablas[seg] = (tun, E[:, :8]); lista.append('%s (SEG%02d) %d' % (zona, seg, len(E)))
            if a.png: plano(seg, zona, m, tun, E, cub, a.png)
    print('Etapas con tunel iluminado: %d, %d emisores: %s' % (len(tablas), sum(len(t[1]) for t in tablas.values()), ', '.join(lista)))
    if a.informe: return
    os.makedirs(a.salida, exist_ok=True); f = os.path.join(a.salida, 'LAMPARAS.DAT')
    (escribe_lmp1 if a.lmp1 else escribe)(f, tablas)
    print('LAMPARAS.DAT (%s): %d etapas, %d bytes' % ('LMP1' if a.lmp1 else 'LMP2', len(tablas), os.path.getsize(f)))


if __name__ == '__main__':
    main()
