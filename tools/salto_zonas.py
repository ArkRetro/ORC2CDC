#!/usr/bin/env python3
"""salto_zonas.py <datos/> <salida/> [--segs 0,17] [--informe] [--png DIR] [--libre 7.1] [--vuelo]

Las ZONAS DE SALTO del Firebird (rama kitt-sal, 2026-12-07; DESVIACION pedida, docs/PARIDAD.md "Turbo boost: el salto del
Firebird"). El coche solo puede saltar si TODO el vuelo cabe en un intervalo de la pista de esta tabla (demo/main.c
boost_zona: [s, s + velocidad x tiempo de vuelo + margen] dentro de un intervalo de la etapa). Aqui se decide, sin prisa
y con la geometria entera de cada etapa del modo OutRun (los arboles 0 y 1 de CURSO.DAT: SEG00..SEG16 y SEG17..SEG33; los
cursos seguidos 290 / 291 usan los mismos SEGnn), donde se puede estar en el aire. Un punto de la ruta (cada 4 m) es
de zona si se cumple TODO:

 1. RECTA. La curvatura de la ruta (el rumbo de demo/main.c ruta_prepara, derivado y suavizado en +-VENT_K m) no pasa
    de K_MAX (1 / 1200 m). Las carreteras del juego son rectas (curvatura ~0) o curvas de radio 120-330 m (0,003-0,008):
    entre 1 / 2000 y 1 / 800 la fraccion de puntos casi no cambia, el umbral cae en el hueco. En un vuelo de 210 m (el
    mas largo) por una "recta" de radio 1200 m el rumbo cambia 10 grados como mucho; el coche sigue el eje.
 2. CALZADA. El centro de la ruta esta sobre firme de carretera en las franjas de la colision del original (C_BANDA de
    tools/conv_tramo.py: material de cada franja; en las 30 etapas la seccion es tierra / arcen / CALZADA / arcen / tierra)
    y la calzada (la tira seguida de franjas de material de carretera que contiene el centro: asfalto 1, tablero 20 / 21,
    el firme de LASV 22, la nieve pisada 23; el arcen 8 / 10 / 11 / 12 no) mide ANCHO_MIN m o mas, con LADO_MIN m a cada
    lado del centro. Una mediana, un arcen o un muro entre calzadas parte la calzada.
 3. NADA POR ENCIMA. Ningun triangulo de la etapa (listas 0 y 1, opaco y recorte, con los carteles que giran hacia la
    camara en doce giros: las copas de las palmeras; y de la lista 2, translucido, lo que no es un cartel y lleva una
    textura con la mitad de los texeles opacos o mas: rotulos y senales, no los resplandores de las farolas, las nubes
    ni la niebla; sin las copias lejanas) pasa sobre la calzada (con MARGEN_X m a cada lado)
    entre ALTO_MIN y LIBRE m por encima de ella: puentes, porticos, senales, arcos, ramas. Los triangulos se muestrean
    en puntos (cada PASO_TRI m, tambien sus aristas) y cada punto se lleva a (s, lado, alto) de la ruta: una viga de 10 cm
    cruzada sobre la calzada no se escapa entre dos rayos. LIBRE = la cima mas alta del salto (el techo del trafico mas
    alto + 0,80 m: 5,21 m con el remolque del modelo 43) + el alto del coche (1,27 m) + HOLGURA m. Cada obstaculo se
    ensancha MARGEN_OBS m a lo largo.
 4. SIN TECHO. Ningun tramo cubierto (techo sobre el centro y a +-2,2 m a cualquier altura hasta TECHO_MAX m durante
    TRAMO_MIN m o mas: los tuneles, iluminados o no, las copas de SEQU), con MARGEN_TUNEL m antes y despues. "Nunca en
    tuneles": un tunel de boveda alta (LASV, 15 m) tampoco.
 5. LEJOS DE LOS EXTREMOS. Ni en los INI m del principio (el coche acaba de entrar desde la union o esta en la salida) ni
    en los FIN m del final (viene la union: la bifurcacion, el checkpoint o la meta; en las uniones no hay zonas).

Los puntos que cumplen se juntan en intervalos; los de menos de LARGO_MIN m se tiran (no cabe el vuelo mas corto).

SALTO.DAT ('SLT1'): u32 n (entradas del indice: SEG00..SEGn-1), f32 LIBRE (m: la altura libre que garantiza la tabla; el
juego no salta si su cima + el alto del coche no cabe), f32 K_MAX, y n entradas de 4 bytes (u16 desplazamiento / 2 desde
el principio del fichero, u16 intervalos; 0: sin zonas); despues, por etapa, sus intervalos (u16 s0, u16 s1 en octavos de
metro desde el principio de la etapa, de menor a mayor). Menos de 2 KB: entero en la RAM de arranque. Sin el fichero no
hay salto.

--vuelo: en vez de SALTO.DAT escribe VUELO.DAT, el perfil de altura libre del vuelo largo del DeLorean (Hover
Conversion: ver VUELO_TOPE mas abajo y docs/DELOREAN.md); SALTO.DAT no cambia.
--informe: no escribe; lista por etapa los metros de zona / totales, lo que quita cada regla y los obstaculos altos.
--png DIR: ademas NN_ZONA_salto.png por etapa: la ruta enderezada (s a lo largo, 1 px = 1 m en tramos de 1 km; el lado a
lo ancho, 4 px = 1 m) con la calzada, la curvatura, los techos, cada obstaculo (su alto en color) y las zonas en verde.

Repetible: con los mismos datos sale el mismo fichero byte a byte. Los datos del juego no van al repositorio; la salida
tampoco."""
import os, sys, struct, argparse
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

PASO = 4.0                           # m entre puntos de la ruta (demo/main.c PASO)
NPERF, NCARRIL, NEXT, NBANDA = 16, 6, 3, 10
C_LIM = 5 + NPERF + NCARRIL
C_BANDA = C_LIM + 2 + 2 * NEXT
K_MAX = 1.0 / 1200.0                 # 1 / m: curvatura de una "recta"
VENT_K = 20.0                        # m a cada lado: la ventana de la curvatura
ANCHO_MIN = 9.0                      # m de calzada
LADO_MIN = 2.5                       # m de calzada a cada lado del centro de la ruta
MARGEN_X = 0.3                       # m a cada lado de la calzada donde tambien cuenta lo que hay por encima (en el aire
                                     # el centro del coche va a BOOST_BORDE = 1,3 m del borde o mas: su costado, a 0,38 m)
OPACA_MIN = 0.5                      # lista translucida: fraccion de texeles opacos de la textura de algo solido
ALTO_MIN = 1.0                       # m sobre la calzada: por debajo no es un obstaculo "alto" (bordillos, marcas, sombras)
CIMA_MAX = 5.21                      # m: la cima mas alta (techo del remolque del modelo 43, 4,41 m, + 0,80)
ALTO_COCHE = 1.27                    # m
HOLGURA = 0.6                        # m
LIBRE = CIMA_MAX + ALTO_COCHE + HOLGURA
PASO_TRI = 0.4                       # m entre las muestras de un triangulo
MARGEN_OBS = 12.0                    # m antes y despues de cada obstaculo
TECHO_MAX = 80.0                     # m: techo de un tramo cubierto
TRAMO_MIN = 20.0                     # m de techo seguidos
HUECO = 8.0                          # m: huecos del techo que se tapan
MARGEN_TUNEL = 24.0                  # m antes y despues de un tramo cubierto
INI, FIN = 60.0, 100.0               # m del principio y del final de la etapa sin zona
LARGO_MIN = 90.0                     # m: intervalos mas cortos, fuera
CARRETERA = frozenset((1, 20, 21, 22, 23))   # materiales de la COLI que son calzada: asfalto (1), tablero de puente (20, 21),
                                     # el firme de LASV (22) y la nieve pisada de SNOW y ALAS (23). El arcen (8, 10, 11, 12)
                                     # no: en el hay farolas, vallas y palmeras sin colision
SEGS_OUTRUN = (0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33)
NODO_LEJ = 0x20 | 0x40               # (sombra_ruta.py)


# ---------------------------------------------------------------- lo que no necesita los datos (pruebas de anfitrion)
def rumbo(R):
    """rumbo de la carretera en cada punto (rad, + a la derecha), como demo/main.c ruta_prepara"""
    n = len(R); a = R[np.maximum(np.arange(n) - 1, 0)]; b = R[np.minimum(np.arange(n) + 1, n - 1)]
    return np.unwrap(np.arctan2(b[:, 0] - a[:, 0], -(b[:, 2] - a[:, 2])))


def curvatura(R, vent=VENT_K):
    """curvatura (1 / m, + a la derecha) suavizada: la media de la derivada del rumbo en +-vent m"""
    th = rumbo(R); k = np.gradient(th) / PASO; w = int(round(vent / PASO))
    return np.convolve(np.pad(k, w, mode='edge'), np.ones(2 * w + 1) / (2 * w + 1), 'valid')


def calzada(R):
    """la calzada de cada punto: (n, 2) desvios izquierdo y derecho (xa <= 0 <= xb) de la tira de franjas de carretera
    que contiene el centro; (0, 0) si el centro no esta sobre carretera. Sin las columnas de la colision (ficheros
    antiguos): el asfalto de la ruta"""
    n = len(R); C = np.zeros((n, 2))
    if R.shape[1] < C_BANDA + 2 * NBANDA: C[:, 0] = -R[:, 3]; C[:, 1] = R[:, 4]; return C
    ld = R[:, C_LIM + 1]; B = R[:, C_BANDA:C_BANDA + 2 * NBANDA].reshape(n, NBANDA, 2)
    for i in range(n):
        x0 = B[i, :, 0]; x1 = np.r_[x0[1:], ld[i]]; mat = B[i, :, 1].astype(int)
        val = (x1 - x0) >= 0.01; ctr = -1
        for j in range(NBANDA):
            if val[j] and x0[j] <= 0.0 < x1[j]: ctr = j
        if ctr < 0 or mat[ctr] not in CARRETERA: continue
        a = b = ctr
        while True:                                          # hacia la izquierda, saltando las franjas vacias
            j = a - 1
            while j >= 0 and not val[j]: j -= 1
            if j < 0 or mat[j] not in CARRETERA or abs(x1[j] - x0[a]) > 0.05: break
            a = j
        while True:
            j = b + 1
            while j < NBANDA and not val[j]: j += 1
            if j >= NBANDA or mat[j] not in CARRETERA or abs(x0[j] - x1[b]) > 0.05: break
            b = j
        C[i] = (x0[a], x1[b])
    return C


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


def ensancha(c, m):
    """c (bool por punto) ensanchado m m a cada lado"""
    w = int(np.ceil(m / PASO))
    return np.convolve(c.astype(int), np.ones(2 * w + 1, int), 'same') > 0 if w > 0 else c.copy()


def intervalos(ok, largo_min=LARGO_MIN):
    """[(s0, s1)] en metros: los tramos seguidos de puntos buenos de largo_min m o mas. El intervalo va del primer al
    ultimo punto bueno (sus vecinos no lo son)"""
    res = []
    for a, b in tramos(np.asarray(ok, bool), 1, 0):
        if (b - a) * PASO >= largo_min: res.append((a * PASO, b * PASO))
    return res


def empaqueta(zonas, libre=LIBRE, k_max=K_MAX):
    """SALTO.DAT con {seg: [(s0, s1) m]}"""
    n = max(zonas) + 1 if zonas else 0
    ind = bytearray(4 * n); cuerpo = b''; base = 16 + 4 * n
    for seg in range(n):
        z = zonas.get(seg) or []
        if not z: continue
        assert len(z) < 65536 and (base + len(cuerpo)) % 2 == 0
        struct.pack_into('<2H', ind, 4 * seg, (base + len(cuerpo)) // 2, len(z))
        for s0, s1 in z:
            a, b = int(round(s0 * 8)), int(round(s1 * 8)); assert 0 <= a < b < 65536
            cuerpo += struct.pack('<2H', a, b)
    return b'SLT1' + struct.pack('<I2f', n, libre, k_max) + bytes(ind) + cuerpo


def desempaqueta(b):
    """lo contrario de empaqueta: (libre, k_max, {seg: [(s0, s1) m]})"""
    assert b[:4] == b'SLT1'
    n, libre, k = struct.unpack_from('<I2f', b, 4); z = {}
    for seg in range(n):
        o, c = struct.unpack_from('<2H', b, 16 + 4 * seg)
        if o: z[seg] = [tuple(x / 8.0 for x in struct.unpack_from('<2H', b, 2 * o + 4 * i)) for i in range(c)]
    return libre, k, z


def cabe(z, s, d):
    """como demo/main.c boost_zona: 1 si [s, s + d] cabe en un intervalo de z (metros)"""
    return any(s0 <= s and s + d <= s1 for s0, s1 in z)


# ---------------------------------------------------------------- el perfil de altura libre del vuelo del DeLorean
# VUELO.DAT ('VLO1'; DeLorean, docs/DELOREAN.md "Hover Conversion"): por etapa, la altura libre sobre la calzada en cada
# tramo donde hay algo por encima mas bajo que VUELO_TOPE m (puentes, porticos, senales, copas, tuneles). Donde no hay
# tramo, libre >= VUELO_TOPE. u32 n (entradas del indice: SEG00..SEGn-1), f32 VUELO_TOPE, f32 PASO; n entradas de 4
# bytes (u16 desplazamiento / 2 desde el principio del fichero, u16 tramos; 0: sin tramos) y, por etapa, sus tramos de
# 4 bytes: u16 primer punto (de PASO m), u8 puntos - 1, u8 altura libre en decimetros (la menor del tramo). Entero en la
# RAM de arranque (unos KB): demo/main.c boost_libre.
VUELO_TOPE = 12.0                    # m: lo que este mas alto no limita el vuelo (la cima mas alta + coche + holgura: 6,9)
VUELO_MARGEN = 8.0                   # m antes y despues de cada obstaculo (el coche mide 4,5 m y avanza 2 m por paso)
VUELO_SALTO = 0.5                    # m: las alturas se redondean hacia abajo a multiplos de esto (menos tramos)
VUELO_BORDE = 2.0                    # m: en el vuelo largo el centro del coche va a esto del borde de la calzada o mas
                                     # (demo/main.c BOOST_HOVER_BORDE); su costado, a 1,0 m: lo que haya encima de esa
                                     # franja de 1,0 m junto al borde (farolas, ramas) no limita la altura


def perfil(m, ancho=False):
    """altura libre (m) en cada punto de la ruta de la etapa m: lo mas bajo de lo que hay sobre la calzada (menos
    VUELO_BORDE - 1 m de cada lado) entre ALTO_MIN y VUELO_TOPE m, y de cualquier techo sobre el centro y a +-2,2 m;
    ensanchado VUELO_MARGEN m a lo largo; inf donde no hay nada. (ronda 13) Con ancho: lo mismo en todo el ancho rodable
    (los limites de la ruta, los mismos muros que en el suelo, menos 1 m por lado: el muro de la orilla, a menos de 0,3 m
    del limite, no cuenta; lo para la colision). El perfil del vuelo fuera de la calzada."""
    R = m.ruta
    if ancho and R.shape[1] > C_LIM + 1:
        C = np.column_stack((-R[:, C_LIM], R[:, C_LIM + 1])); margen = -1.0
    else:
        C = calzada(R); margen = -(VUELO_BORDE - 1.0)
    alto, _, _, techo = obstaculos(m, C, VUELO_TOPE, margen)
    li = np.minimum(alto, techo.min(1))
    w = int(np.ceil(VUELO_MARGEN / PASO)); n = len(li); out = li.copy()
    for d in range(1, w + 1):
        out[:n - d] = np.minimum(out[:n - d], li[d:]); out[d:] = np.minimum(out[d:], li[:n - d])
    return out


def tramos_libre(li):
    """[(i0, i1, dm)]: tramos seguidos de puntos con la misma altura libre (redondeada hacia abajo a VUELO_SALTO) por
    debajo de VUELO_TOPE; de 256 puntos como mucho"""
    q = np.where(np.isfinite(li) & (li < VUELO_TOPE), np.floor(np.minimum(li, VUELO_TOPE) / VUELO_SALTO) * VUELO_SALTO, -1.0)
    res = []; i = 0; n = len(q)
    while i < n:
        if q[i] < 0: i += 1; continue
        j = i
        while j + 1 < n and q[j + 1] == q[i] and j + 1 - i < 256: j += 1
        res.append((i, j, int(round(q[i] * 10)))); i = j + 1
    return res


def empaqueta_vuelo(perfiles):
    """VUELO.DAT con {seg: [(i0, i1, dm)]}"""
    n = max(perfiles) + 1 if perfiles else 0
    ind = bytearray(4 * n); cuerpo = b''; base = 16 + 4 * n
    for seg in range(n):
        t = perfiles.get(seg) or []
        if not t: continue
        assert len(t) < 65536 and (base + len(cuerpo)) % 2 == 0
        struct.pack_into('<2H', ind, 4 * seg, (base + len(cuerpo)) // 2, len(t))
        for i0, i1, dm in t:
            assert 0 <= i0 <= i1 < 65536 and i1 - i0 < 256 and 0 <= dm < 256
            cuerpo += struct.pack('<H2B', i0, i1 - i0, dm)
    return b'VLO1' + struct.pack('<I2f', n, VUELO_TOPE, PASO) + bytes(ind) + cuerpo


def desempaqueta_vuelo(b):
    """lo contrario de empaqueta_vuelo: (tope, paso, {seg: [(i0, i1, dm)]})"""
    assert b[:4] == b'VLO1'
    n, tope, paso = struct.unpack_from('<I2f', b, 4); t = {}
    for seg in range(n):
        o, c = struct.unpack_from('<2H', b, 16 + 4 * seg)
        if o: t[seg] = [(i0, i0 + k, dm) for i0, k, dm in (struct.unpack_from('<H2B', b, 2 * o + 4 * i) for i in range(c))]
    return tope, paso, t


def libre_en(t, s, tope=VUELO_TOPE, paso=PASO):
    """como demo/main.c boost_libre: la altura libre en s (m desde el principio de la etapa)"""
    i = int(s / paso)
    for i0, i1, dm in t:
        if i0 <= i <= i1: return dm / 10.0
    return tope


# ---------------------------------------------------------------- la geometria de la etapa
def altura_perfil(A, x):
    """la calzada en el desvio x (vector) de los puntos de ruta A (n, PR): el perfil de NPERF alturas de -iz-2 a dr+2"""
    iz, dr = A[:, 3], A[:, 4]; g = (x + iz + 2) / np.maximum(iz + dr + 4, 1e-6) * (NPERF - 1)
    g = np.clip(g, 0.0, NPERF - 1.0); g0 = np.minimum(g.astype(int), NPERF - 2); f = g - g0; k = np.arange(len(A))
    return A[k, 5 + g0] + (A[k, 5 + g0 + 1] - A[k, 5 + g0]) * f


def opaca(m, t, cache):
    """la textura t (lista translucida) es de algo solido: la mitad de sus texeles o mas son opacos (alfa > 200). Un
    rotulo o una senal lo son (94-97 %); un resplandor, la niebla o un rayo de luz no (1-2 %)"""
    if t < 0: return True
    if t not in cache:
        import vq
        try:
            w, h, fmt, lista, o, tam = m.tex[t]; nb = ((fmt >> 16) & 255) + 1; b = m.d[m.blob + o:m.blob + o + tam]
            a = np.asarray(vq.decodifica(b, w, h, fmt & 255, nb) if fmt & 0x100 else vq.decodifica16(b, w, h, fmt & 255))
            cache[t] = float((a[..., 3] > 200).mean()) >= OPACA_MIN
        except Exception:
            cache[t] = True                                  # (sin poder leerla: cuenta)
    return cache[t]


def muestras_tri(m, paso=PASO_TRI, cerca=None):
    """puntos (n, 3) sobre los triangulos de las listas 0, 1 y 2 (sin nodos lejanos; los carteles de las listas 0 y 1 en
    doce giros; de la 2 solo lo solido: ni carteles ni texturas de resplandor) y la lista de cada punto.
    cerca(pmin, pmax) -> bool: el triangulo puede importar (su caja toca la franja de la ruta)"""
    P = m.verts['p'].astype(np.float64); VC = m.verts['c']; S = []; L = []; cache = {}
    for lista in (0, 1, 2):
        for k in range(m.listas[lista], m.listas[lista + 1]):
            ma = m.mallas[k]; v0, n = int(ma['v0']), int(ma['n'])
            if n < 3: continue
            nd = int(ma['nodo']); p = P[v0:v0 + n]; giros = [p]
            if lista == 2 and (not opaca(m, int(ma['tex']), cache) or int((VC[v0:v0 + n] >> 24).max()) < 128): continue
            if 0 <= nd < m.nn:
                if int(m.nodos[nd]['fl']) & NODO_LEJ: continue
                ct = int(m.nodos[nd]['cartel'])
                if ct >= 0 and lista == 2: continue          # (resplandores, nubes, humo: de cara a la camara, sin cuerpo)
                if ct >= 0:                                  # cartel: gira sobre su eje vertical hacia la camara
                    W = m.carteles[ct]; giros = []
                    for a in np.arange(12) * (np.pi / 6):
                        cs, sn = np.cos(a), np.sin(a); RW = W.copy()
                        RW[0] = cs * W[0] - sn * W[2]; RW[2] = sn * W[0] + cs * W[2]
                        giros.append(p @ RW[:3, :3] + RW[3, :3])
            for q in giros:
                if cerca is not None and not cerca(q.min(0), q.max(0)): continue
                a, b, c = q[:-2], q[1:-1], q[2:]
                for t in range(len(a)):
                    if cerca is not None and not cerca(np.minimum(np.minimum(a[t], b[t]), c[t]), np.maximum(np.maximum(a[t], b[t]), c[t])): continue
                    l = max(np.linalg.norm(b[t] - a[t]), np.linalg.norm(c[t] - a[t]), np.linalg.norm(c[t] - b[t]))
                    if l < 1e-6: continue
                    kk = int(min(np.ceil(l / paso), 400)) + 1
                    i, j = np.meshgrid(np.arange(kk + 1), np.arange(kk + 1), indexing='ij'); v = (i + j) <= kk
                    w1, w2 = i[v] / kk, j[v] / kk
                    S.append(a[t] + (b[t] - a[t]) * w1[:, None] + (c[t] - a[t]) * w2[:, None]); L.append(np.full(len(w1), lista, np.int8))
    if not S: return np.zeros((0, 3)), np.zeros(0, np.int8)
    return np.concatenate(S), np.concatenate(L)


def obstaculos(m, C, libre=LIBRE, margen=MARGEN_X):
    """lo que pasa sobre la calzada C entre ALTO_MIN y libre m: por punto de la ruta, el alto mas bajo (inf: nada), el
    lado de ese punto y su lista; y el alto mas bajo de CUALQUIER techo hasta TECHO_MAX m en el centro y a +-2,2 m (n, 3)"""
    from scipy.spatial import cKDTree
    R = m.ruta; n = len(R)
    fw = np.zeros((n, 2)); fw[1:-1] = R[2:, [0, 2]] - R[:-2, [0, 2]]; fw[0] = R[1, [0, 2]] - R[0, [0, 2]]; fw[-1] = R[-1, [0, 2]] - R[-2, [0, 2]]
    fw /= np.maximum(np.linalg.norm(fw, axis=1), 1e-6)[:, None]; de = np.stack([-fw[:, 1], fw[:, 0]], 1)
    ancho = np.maximum(np.abs(C).max(1), 2.2) + MARGEN_X
    arbol = cKDTree(R[:, [0, 2]]); rmax = float(ancho.max()) + PASO
    ymin = R[:, 5:5 + NPERF].min(1) + ALTO_MIN; ymax = R[:, 5:5 + NPERF].max(1) + TECHO_MAX

    def cerca(p0, p1):
        c = (p0[[0, 2]] + p1[[0, 2]]) * 0.5; r = float(np.linalg.norm(p1[[0, 2]] - p0[[0, 2]])) * 0.5 + rmax
        ii = arbol.query_ball_point(c, r)
        if not ii: return False
        return p1[1] >= ymin[ii].min() and p0[1] <= ymax[ii].max()
    S, L = muestras_tri(m, cerca=cerca)
    alto = np.full(n, np.inf); lado = np.zeros(n); lista = np.full(n, -1, int); techo = np.full((n, 3), np.inf)
    if not len(S): return alto, lado, lista, techo
    ts = cKDTree(S[:, [0, 2]])
    for i in range(n):
        ii = ts.query_ball_point(R[i, [0, 2]], float(np.hypot(ancho[i], PASO * 0.55)))
        if not ii: continue
        ii = np.asarray(ii); d = S[ii][:, [0, 2]] - R[i, [0, 2]]
        ds = d @ fw[i]; x = d @ de[i]
        v = np.abs(ds) <= PASO * 0.55
        if not v.any(): continue
        ii = ii[v]; x = x[v]
        h = S[ii, 1] - altura_perfil(np.repeat(R[i:i + 1], len(ii), 0), x)
        o = (x >= C[i, 0] - margen) & (x <= C[i, 1] + margen) & (h >= ALTO_MIN) & (h <= libre)
        if o.any():
            j = int(np.argmin(np.where(o, h, np.inf))); alto[i] = h[j]; lado[i] = x[j]; lista[i] = int(L[ii[j]])
        for q, xc in enumerate((-2.2, 0.0, 2.2)):
            t = (np.abs(x - xc) <= 0.6) & (h >= 2.5) & (h <= TECHO_MAX) & (L[ii] < 2)
            if t.any(): techo[i, q] = h[t].min()
    return alto, lado, lista, techo


def etapa(m, libre=LIBRE):
    """las zonas de la etapa m (Ord7): ([(s0, s1)], dict con lo de cada regla por punto para el informe y el plano)"""
    R = m.ruta; n = len(R)
    k = curvatura(R); C = calzada(R)
    alto, lado, lista, techo = obstaculos(m, C, libre)
    recta = np.abs(k) <= K_MAX
    firme = (C[:, 1] - C[:, 0] >= ANCHO_MIN) & (-C[:, 0] >= LADO_MIN) & (C[:, 1] >= LADO_MIN)
    obst = np.isfinite(alto)
    cub = np.zeros(n, bool); cubs = []
    for a, b in tramos(np.isfinite(techo).all(1), int(TRAMO_MIN / PASO) + 1, int(HUECO / PASO)):
        cub[a:b + 1] = True; cubs.append((a * PASO, b * PASO, float(np.median(techo[a:b + 1, 1]))))
    s = np.arange(n) * PASO
    extremo = (s < INI) | (s > (n - 1) * PASO - FIN)
    ok = recta & firme & ~ensancha(obst, MARGEN_OBS) & ~ensancha(cub, MARGEN_TUNEL) & ~extremo
    z = intervalos(ok)
    return z, dict(k=k, C=C, alto=alto, lado=lado, lista=lista, techo=techo, recta=recta, firme=firme, obst=obst, cub=cub, cubs=cubs,
                   extremo=extremo, ok=ok)


def grupos_obst(info):
    """los obstaculos juntos: [(s0, s1, alto minimo, lado de ese punto, lista)]"""
    res = []
    for a, b in tramos(info['obst'], 1, 1):
        h = info['alto'][a:b + 1]; j = a + int(np.argmin(h))
        res.append((a * PASO, b * PASO, float(info['alto'][j]), float(info['lado'][j]), int(info['lista'][j])))
    return res


def plano(m, info, z, ruta_png, zona=''):
    """la ruta enderezada con lo de cada regla (--png)"""
    from PIL import Image, ImageDraw
    n = len(m.ruta); L = int((n - 1) * PASO) + 1; KM = 1000; filas = (L + KM - 1) // KM; E = 4; AN = 24.0
    alto_f = int(2 * AN * E) + 34
    im = Image.new('RGB', (KM + 60, filas * alto_f + 4), (16, 16, 20)); d = ImageDraw.Draw(im)
    for f in range(filas):
        y0 = f * alto_f + 18; yc = y0 + int(AN * E)
        d.text((2, y0 - 16), '%s  %d-%d m' % (zona, f * KM, min((f + 1) * KM, L)), fill=(200, 200, 200))
        for sx in range(KM):
            s = f * KM + sx
            if s >= L: break
            i = min(int(s / PASO + 0.5), n - 1); x = 50 + sx
            xa, xb = info['C'][i]
            if xb > xa:
                col = (70, 70, 78) if info['firme'][i] else (60, 40, 40)
                d.line([(x, yc + int(xa * E)), (x, yc + int(xb * E))], fill=col)
            if info['ok'][i]: d.line([(x, yc + int(xa * E)), (x, yc + int(xb * E))], fill=(40, 150, 60) if cabe(z, s, 0) else (40, 80, 50))
            if not info['recta'][i]: d.point((x, y0 + 2), fill=(230, 160, 40)); d.point((x, y0 + 3), fill=(230, 160, 40))
            if info['cub'][i]: d.point((x, y0 + 6), fill=(90, 140, 255)); d.point((x, y0 + 7), fill=(90, 140, 255))
            if info['extremo'][i]: d.point((x, y0 + 10), fill=(150, 150, 150))
            if info['obst'][i]:
                h = info['alto'][i]; c = (255, int(40 + 180 * min(h / LIBRE, 1.0)), 40)
                yy = yc + int(max(-AN, min(AN, info['lado'][i])) * E); d.rectangle([x - 1, yy - 2, x + 1, yy + 2], fill=c)
        d.line([(50, yc), (50 + min(KM, L - f * KM), yc)], fill=(110, 110, 120))
    im.save(ruta_png)


def segs_zonas(D):
    """zona de cada SEGnn de CURSO.DAT (todos los arboles)"""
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


def _una(arg):
    """una etapa (para --jobs): (seg, zonas, texto del informe, metros de zona, largo)"""
    datos, seg, libre, informe, png, nombre = arg
    import sombra_ruta as sr
    fich = 'SEG%02d.DAT' % seg
    if not os.path.exists(os.path.join(datos, fich)): return seg, None, '%s: no esta' % fich, 0.0, 0.0
    m = sr.lee_ord7(datos, fich); z, info = etapa(m, libre)
    n = len(m.ruta); largo = (n - 1) * PASO; mz = sum(b - c for c, b in z)
    p = lambda c: 100.0 * float(np.mean(c))
    t = ['SEG%02d %s: %4.0f de %4.0f m de zona (%4.1f %%) en %d intervalos; recta %2.0f %%, calzada %3.0f %%, sin obstaculo %3.0f %%, sin techo %3.0f %%'
         % (seg, nombre, mz, largo, 100.0 * mz / largo, len(z), p(info['recta']), p(info['firme']),
            p(~ensancha(info['obst'], MARGEN_OBS)), p(~ensancha(info['cub'], MARGEN_TUNEL)))]
    if informe or png:
        t.append('   zonas: ' + ' '.join('%.0f-%.0f' % x for x in z))
        if info['cubs']: t.append('   cubiertos: ' + ' '.join('%.0f-%.0f (techo %.1f m)' % x for x in info['cubs']))
        for s0, s1, h, x, l in grupos_obst(info):
            t.append('   obstaculo s %4.0f-%4.0f: lo mas bajo a %.1f m sobre la calzada, lado %+.1f m, lista %d%s' % (s0, s1, h, x, l, '' if info['recta'][int(s0 / PASO):int(s1 / PASO) + 1].any() else ' (en curva)'))
    if png: plano(m, info, z, os.path.join(png, '%02d_%s_salto.png' % (seg, nombre)), nombre)
    return seg, z, '\n'.join(t), mz, largo


def _una_vuelo(arg):
    """los perfiles de una etapa (para --jobs): (seg, (tramos sobre la calzada, tramos en todo el ancho), texto)"""
    datos, seg, nombre = arg
    import sombra_ruta as sr
    fich = 'SEG%02d.DAT' % seg
    if not os.path.exists(os.path.join(datos, fich)): return seg, None, '%s: no esta' % fich
    m = sr.lee_ord7(datos, fich); li = perfil(m); t = tramos_libre(li); t2 = tramos_libre(perfil(m, True))
    bajo = float(np.min(li)) if np.isfinite(li).any() else float('inf')
    return seg, (t, t2), 'SEG%02d %s: %d tramos, %.0f m con algo encima por debajo de %.0f m, lo mas bajo a %.1f m; fuera de la calzada %d tramos, %.0f m' % (
        seg, nombre, len(t), PASO * sum(b - a + 1 for a, b, _ in t), VUELO_TOPE, bajo, len(t2), PASO * sum(b - a + 1 for a, b, _ in t2))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('datos'); ap.add_argument('salida')
    ap.add_argument('--segs', default=None); ap.add_argument('--informe', action='store_true'); ap.add_argument('--png', default=None)
    ap.add_argument('--libre', type=float, default=LIBRE); ap.add_argument('--jobs', type=int, default=1)
    ap.add_argument('--vuelo', action='store_true')
    a = ap.parse_args()
    nombres = segs_zonas(a.datos)
    segs = [int(x) for x in a.segs.split(',')] if a.segs else list(SEGS_OUTRUN)
    if a.vuelo:
        args = [(a.datos, seg, nombres.get(seg, 'SEG')) for seg in segs]
        if a.jobs > 1:
            import multiprocessing as mp
            with mp.Pool(a.jobs) as pool: res = pool.map(_una_vuelo, args, 1)
        else: res = [_una_vuelo(x) for x in args]
        perfiles, perfiles_ancho = {}, {}
        for seg, t, texto in res:
            print(texto)
            if t is not None: perfiles[seg], perfiles_ancho[seg] = t
        os.makedirs(a.salida, exist_ok=True)
        b = empaqueta_vuelo(perfiles)
        # (ronda 13) Detras, alineado a 4, el perfil fuera de la calzada (todo el ancho rodable): otro bloque VLO1 que el
        # juego usa cuando el centro del coche no esta sobre la calzada (demo/main.c boost_hover_techo).
        b += b'\0' * (-len(b) % 4) + empaqueta_vuelo(perfiles_ancho)
        ruta = os.path.join(a.salida, 'VUELO.DAT')
        if os.path.islink(ruta): os.unlink(ruta)
        with open(ruta, 'wb') as f: f.write(b)
        print('VUELO.DAT: %d bytes, %d etapas, %d tramos' % (len(b), len(perfiles), sum(len(t) for t in perfiles.values())))
        return
    zonas = {}; tot = [0.0, 0.0]
    if a.png: os.makedirs(a.png, exist_ok=True)
    args = [(a.datos, seg, a.libre, a.informe, a.png, nombres.get(seg, 'SEG')) for seg in segs]
    if a.jobs > 1:
        import multiprocessing as mp
        with mp.Pool(a.jobs) as pool: res = pool.map(_una, args, 1)
    else: res = [_una(x) for x in args]
    for seg, z, texto, mz, largo in res:
        print(texto)
        if z is None: continue
        zonas[seg] = z; tot[0] += mz; tot[1] += largo
    if tot[1]: print('total: %.0f de %.0f m (%.1f %%)' % (tot[0], tot[1], 100.0 * tot[0] / tot[1]))
    if not a.informe:
        os.makedirs(a.salida, exist_ok=True)
        b = empaqueta(zonas, a.libre); ruta = os.path.join(a.salida, 'SALTO.DAT')
        if os.path.islink(ruta): os.unlink(ruta)
        with open(ruta, 'wb') as f: f.write(b)
        print('SALTO.DAT: %d bytes, %d etapas con zona, altura libre %.2f m' % (len(b), sum(1 for z in zonas.values() if z), a.libre))


if __name__ == '__main__':
    main()
