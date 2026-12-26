#!/usr/bin/env python3
"""sombra_ruta.py <datos/> <salida/> [--mapas DIR] [--cenital DIR] [--segs 20,52] [--jobs N]

Sombra del sol HORNEADA por etapa (Rev 3.9.12, rama sombra_ruta; docs/PARIDAD.md "Sombra horneada en la ruta").
DESVIACION pedida por el usuario (el original no oscurece el coche): en lugar de adivinar la sombra en cada cuadro con
dos rayos (demo/main.c luces_rayos), se calcula aqui, sin prisa, para cada etapa de OUTRUN2SP (las 15 zonas del arbol 1
y las variantes de mision con sus SEGnn propios) contra TODA la geometria opaca y de recorte de la etapa:

 - Direccion: la luz 1 de la zona en CURSO.DAT (la misma que usa luces_rayos: luz_dir con el marco de la etapa en el
   origen, hacia el sol = -d). Sin sol sobre el horizonte (seno < 0,08) la etapa no lleva tabla.
 - Sombra con un mapa de profundidad en el espacio de la luz (rayos paralelos: proyeccion ortografica sobre el plano
   perpendicular al sol, texeles de TEXEL m). Cada triangulo de las listas 0 y 1 (mallas en tiras; los carteles
   girados hacia el sol como hace lrayo_malla) se rasteriza guardando lo mas cercano al sol; los de recorte (lista 1)
   solo donde su textura es opaca (alfa > 127 en el punto: un arbol tapa con sus hojas, no con su rectangulo). Solo
   cuenta la geometria a menos de RADIO m de la ruta en horizontal y que empiece a menos de ALTO m por encima de ella (los
   fondos lejanos y las capas de nubes opacas de la lista 0, como las de MACH a 1,2 km, no tapan la carretera). Con el
   sol bajo RADIO crece (radio_sol: ALTO_EDIF / tan(altura), hasta RADIO_MAX; NEWY, sol a 25 grados: 751 m).
 - Correcciones de la revision de los mapas (Rev 3.9.12, correccion 1):
   * no tapan las mallas de nodos lejanos (fl & 0x60: NODO_LEJ de lod_veg.py y NODO_LEJ3D de lod_grande.py): son copias
     para ver de lejos, sin textura y sin detalle, que el juego no dibuja de cerca (SEQU, SANF, PRIN, NEWY: cortaban la
     calzada a 1-7 m o la cubrian a 6-107 m);
   * un triangulo casi horizontal (|ny| > NY_SUELO) solo tapa si esta mas de H_SUELO m por encima de la muestra (su
     profundidad se guarda H_SUELO / Ly mas lejos del sol): el tablero del puente de NEWY y el suelo que va un poco por
     encima del perfil de la ruta ya no dan manchas a cuadros; un techo, un puente o una viga de 3,5 m si;
   * no tapan los triangulos de la lista 0 que quedan justo encima de la calzada a mas de TAPA_H m (tapas): la meseta y
     el acantilado que cubren la salida de MAYA a 107-276 m (no se ven desde la ruta; la pared del canon si tapa).
 - Muestras: FILAS_PUNTO filas por punto de la ruta (2 m) y NCAR carriles de borde a borde de la calzada (de -ancho
   izquierdo a +ancho derecho de la ruta). Cada muestra es la fraccion de luz en un trozo del tamano de una zona del
   coche (LARGO x ANCHO m, como las tres zonas de luz_aplica) a tres alturas de la carroceria (ALTURAS): 36 puntos.
 - Suavizado en el espacio (suaviza): una gaussiana de SUAVE_S m a lo largo y [1 2 1] / 4 entre carriles (penumbra
   natural: el borde de la sombra de un tronco o de un edificio ocupa ~10-15 m de ruta, menos de medio segundo a 100 km/h).
   (correccion 4) Donde la luz se alterna (moteado: MOTA_N1 o mas cambios de sentido de MOTA_H en MOTA_VENT m, las copas
   y los arcos de tronco de SEQU y AMAZ) la luz es la media movil de MOTA_MEDIA m: en SEQU las manchas de sol y sombra son
   de 20-60 m cada 100-200 m, asi que una media de 40-60 m dejaba un vaiven cada ~2-3 s a 220 km/h. Donde hay un borde
   suelto o una sombra suelta (puente, edificio, ladera: MOTA_N0 cambios o menos) se queda la gaussiana de 6 m. Elegido
   repitiendo el filtro del juego (somb_tab_paso y el tope de luz_aplica) sobre los recorridos registrados en Flycast.
 - SOMBRA.DAT ('SMB1'): sector 0 con la cabecera ('SMB1', n, NCAR, FILAS_PUNTO) y n entradas (sector, filas, puntos de
   la ruta) por SEGnn (0..n-1); cada tabla en sus sectores, 4 bytes por fila (7 carriles de 4 bits, el bajo primero;
   15 = sol entero, 0 = sombra entera). La lee el juego con la etapa (demo/main.c somb_lee), no va en la RAM de
   arranque.
 - --mapas: por etapa una imagen de revision con la sombra horneada sobre el plano cenital (--cenital DIR con los
   NN_ZONA_cenital.png de la escala de cenital.py: 3000 px de ancho, la ruta con 250 m de margen) o sobre negro, con
   los NCAR carriles separados por una raya fina; y (correccion 3) NN_ZONA_tira.png: la ruta enderezada (s a lo largo,
   1 m/px, en tramos de 1 km; el plano cenital a lo ancho, 0,5 m/px, con 30 m a cada lado de la calzada) y debajo los
   NCAR carriles uno por fila en gris, para revisar la sombra de cada lado contra los arboles y edificios de al lado.

Los datos del juego no van al repositorio; la salida tampoco."""
import os, sys, struct, argparse, time
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

ZONAS_SP = ('BEAC', 'SANF', 'YOSE', 'NIAG', 'SEQU', 'GRAN', 'MACH', 'LASV', 'ALAS', 'AMAZ', 'EAST', 'MAYA', 'PRIN', 'FLOR', 'NEWY')
NIEBLA_MAX = 8                       # (conv_union.py)
NPERF = 16                           # alturas del perfil de la calzada en la ruta (demo/main.c NPERF)
NCAR = 7                             # carriles de la tabla, de borde a borde
FILAS_PUNTO = 2                      # filas por punto de la ruta (la ruta va cada 4 m: una fila cada 2 m)
PASO_RUTA = 4.0                      # m entre puntos de la ruta (demo/main.c PASO)
NSEG = 100                           # entradas del indice (SEG00..SEG99)
TEXEL = 0.2                          # m por texel del mapa de profundidad
TESELA = 128                         # texeles por lado de cada tesela del mapa
RADIO = 250.0                        # m: la geometria que cuenta, en horizontal desde la ruta
ALTO = 600.0                         # m: y como mucho tan por encima de la ruta cercana (las nubes de MACH, a 1,2 km, no;
                                     #    el remate de un rascacielos de NEWY si: con 250 m se perdia)
EPS = 0.15                           # m: lo que tiene que estar un tapador por encima (hacia el sol) del punto
LARGO, ANCHO = 1.5, 1.2              # trozo de cada muestra (m a lo largo y a lo ancho, centrado)
ALTURAS = (0.55, 0.95, 1.35)         # alturas de la carroceria sobre la calzada (m)
SOL_MIN = 0.08                       # seno de la altura del sol (como luces_rayos)
SUAVE_S = 6.0                        # m: la gaussiana a lo largo de la ruta (suaviza)
MOTA_VENT = 150.0                    # (correccion 4, moteado) m: la ventana en la que se cuentan los cambios de sentido
MOTA_H = 0.1                         #    lo que tiene que cambiar la luz para contar como cambio de sentido
MOTA_N0, MOTA_N1 = 1, 3              #    cambios en la ventana: hasta N0 bordes sueltos (peso 0), desde N1 motas (peso 1)
MOTA_SW = 15.0                       #    m: la gaussiana del peso
MOTA_MEDIA = 140.0                   #    m: la media movil donde hay motas (~2,3 s a 220 km/h)
NODO_LEJ = 0x20 | 0x40               # nodos lejanos (lod_veg.py) y versiones lejanas lowpoly (lod_grande.py): no tapan
H_SUELO = 2.0                        # m: un triangulo casi horizontal (|ny| > NY_SUELO) a menos de esto por encima de la
NY_SUELO = 0.7                       #    muestra es el suelo o el tablero bajo el coche (el perfil va mas bajo), no tapa
TAPA_H = 80.0                        # m: un triangulo grande (arista de TAPA_ARISTA m o mas) de la lista 0 justo encima
TAPA_ARISTA = 60.0                   #    de la calzada a mas de TAPA_H m es una tapa del decorado que no se ve desde la
                                     #    ruta (la meseta y el acantilado sobre la salida de MAYA), no tapa; las copas
                                     #    de SEQU (aristas de 24-30 m) y los puentes (a menos de 80 m) si tapan
ALTO_EDIF = 350.0                    # m: con el sol bajo, RADIO crece hasta ALTO_EDIF / tan(altura) (como mucho RADIO_MAX)
RADIO_MAX = 800.0


# ---------------------------------------------------------------- lectura
class Ord7:
    """ORD7 (tools/modelo.py): cabecera, texturas, mallas, vertices, ruta, nodos y carteles"""
    def __init__(s, d):
        assert d[:4] == b'ORD7', 'no es ORD7'
        s.d = d
        s.nm, s.nv, s.nr, s.fpr, s.nt = struct.unpack_from('<5I', d, 4)
        s.listas = struct.unpack_from('<5I', d, 24)
        s.nn, s.nc, s.ns = struct.unpack_from('<3I', d, 44)
        o = 56
        s.tex = [struct.unpack_from('<6I', d, o + 24 * i) for i in range(s.nt)]; o += 24 * s.nt
        s.mallas = np.frombuffer(d, np.dtype([('c', '<f4', 3), ('r', '<f4'), ('v0', '<u4'), ('n', '<u4'), ('tex', '<i4'),
                                              ('nodo', '<i4')]), s.nm, o); o += 32 * s.nm
        s.verts = np.frombuffer(d, np.dtype([('p', '<f4', 3), ('uv', '<f4', 2), ('c', '<u4')]), s.nv, o); o += 24 * s.nv
        s.ruta = np.frombuffer(d, '<f4', s.nr * s.fpr, o).reshape(s.nr, s.fpr).astype(np.float64); o += 4 * s.nr * s.fpr
        s.nodos = np.frombuffer(d, np.dtype([('c', '<f4', 3), ('r', '<f4'), ('fl', '<u4'), ('cartel', '<i4'), ('x', '<u4', 2)]), s.nn, o)
        o += 32 * s.nn
        s.carteles = np.frombuffer(d, '<f4', 16 * s.nc, o).reshape(s.nc, 4, 4).astype(np.float64)
        s.blob = len(d) - max(((t[4] + t[5] + 31) & ~31) for t in s.tex) if s.nt else len(d)
        s._alfa = {}

    def alfa(s, i):
        """mascara de opacidad (alto x ancho, bool) de la textura i"""
        if i not in s._alfa:
            import vq
            w, h, fmt, lista, o, tam = s.tex[i]; n = ((fmt >> 16) & 255) + 1; b = s.d[s.blob + o:s.blob + o + tam]
            try:
                a = np.asarray(vq.decodifica(b, w, h, fmt & 255, n) if fmt & 0x100 else vq.decodifica16(b, w, h, fmt & 255))
                s._alfa[i] = a[..., 3] > 127
            except Exception:
                s._alfa[i] = None
        return s._alfa[i]


def lee_ord7(D, nombre):
    b = open(os.path.join(D, nombre), 'rb').read()
    if b[:4] == b'PAKD':
        import pak_union
        pk = b[20:36].split(b'\0')[0].decode()
        b = pak_union.recompone(b, open(os.path.join(D, pk), 'rb').read())
    return Ord7(b)


def soles(D):
    """{seg: (zona, inclinacion, rumbo)} de las etapas de las zonas de OUTRUN2SP en todos los arboles de CURSO.DAT
    (la luz 1, la que usa luces_rayos)"""
    b = open(os.path.join(D, 'CURSO.DAT'), 'rb').read()
    assert b[:4] == b'CUR1'
    n, R = struct.unpack_from('<2I', b, 4)
    res = {}
    def regs(o, n):
        for i in range(n):
            p = o + R * i; z = b[p:p + 4].decode('latin-1').rstrip('\0'); seg = b[p + 4]
            if z not in ZONAS_SP: continue
            so = p + 4 + 4 + 16 + 32 + 8 + 4 + 24 * NIEBLA_MAX + 8 + 12
            L1 = struct.unpack_from('<16f', b, so + 64)
            v = (z, round(L1[12], 3), round(L1[13], 3))
            if seg in res and res[seg] != v: print('AVISO: SEG%02d con dos soles %s %s (vale el primero)' % (seg, res[seg], v))
            res.setdefault(seg, v)
    regs(12, n); o = 12 + R * n
    if b[o:o + 4] == b'CURS':
        for k in range(struct.unpack_from('<I', b, o + 4)[0]):
            i, oo, nn = struct.unpack_from('<3I', b, o + 8 + 12 * k); regs(oo, nn)
    return res


def hacia_sol(p, y):
    """direccion hacia el sol de la luz con inclinacion p y rumbo y (grados) en el marco de la etapa (demo/main.c
    luz_dir con M[3] = 0; luces_rayos tira el rayo a -d)"""
    p, y = np.radians(p), np.radians(y)
    d = np.array([-np.cos(p) * np.sin(y), np.sin(p), -np.cos(p) * np.cos(y)])
    return -d / np.linalg.norm(d)


# ---------------------------------------------------------------- muestras de la ruta
def muestras(m):
    """puntos de cada muestra: (F, NCAR, P, 3) y la geometria de cada fila (centro, delante, derecha, anchos) para
    los mapas. Filas: FILAS_PUNTO por punto de la ruta; la fila r esta en el indice r / FILAS_PUNTO, en el tramo
    i -> i + 1 (como lo busca el juego: somb_zonas)"""
    R = m.ruta; n = len(R); F = (n - 1) * FILAS_PUNTO + 1
    r = np.arange(F); i = np.minimum(r // FILAS_PUNTO, n - 2); f = (r - i * FILAS_PUNTO) / FILAS_PUNTO
    a, b = R[i], R[i + 1]
    A = a + (b - a) * f[:, None]
    fw = b[:, [0, 2]] - a[:, [0, 2]]; fw /= np.maximum(np.linalg.norm(fw, axis=1), 1e-6)[:, None]
    de = np.stack([-fw[:, 1], fw[:, 0]], 1)                 # la derecha: (-fz, fx), x positiva (rumbo de ruta_prepara)
    iz, dr = A[:, 3], A[:, 4]
    u = np.arange(NCAR) / (NCAR - 1)
    xc = -iz[:, None] + u[None, :] * (iz + dr)[:, None]        # (F, NCAR) desvio del centro de cada carril
    la = (np.arange(4) + 0.5) / 4 * LARGO - LARGO / 2           # a lo largo: 4 puntos en LARGO
    an = (np.arange(3) + 0.5) / 3 * ANCHO - ANCHO / 2           # a lo ancho: 3 puntos en ANCHO
    al = np.array(ALTURAS)
    G = np.stack(np.meshgrid(la, an, al, indexing='ij'), -1).reshape(-1, 3)   # (P, 3): a lo largo, a lo ancho, alto
    x = xc[:, :, None] + G[None, None, :, 1]                    # (F, NCAR, P)
    # altura de la calzada en x: el perfil (NPERF alturas de -iz-2 a dr+2), como altura_punto
    g = (x + iz[:, None, None] + 2) / (iz + dr + 4)[:, None, None] * (NPERF - 1)
    g = np.clip(g, 0, NPERF - 1); g0 = np.minimum(np.floor(g).astype(int), NPERF - 2); gf = g - g0
    perf = A[:, 5:5 + NPERF]
    y0 = np.take_along_axis(perf, g0.reshape(F, -1), 1).reshape(g0.shape)
    y1 = np.take_along_axis(perf, (g0 + 1).reshape(F, -1), 1).reshape(g0.shape)
    yy = y0 + (y1 - y0) * gf + G[None, None, :, 2]
    px = A[:, None, None, 0] + x * de[:, None, None, 0] + G[None, None, :, 0] * fw[:, None, None, 0]
    pz = A[:, None, None, 2] + x * de[:, None, None, 1] + G[None, None, :, 0] * fw[:, None, None, 1]
    return np.stack([px, yy, pz], -1), dict(A=A, fw=fw, de=de, iz=iz, dr=dr, xc=xc)


# ---------------------------------------------------------------- triangulos
def triangulos(m):
    """triangulos de las listas 0 y 1: posiciones (N, 3, 3), uv (N, 3, 2), textura, lista"""
    P = m.verts['p'].astype(np.float64); UV = m.verts['uv'].astype(np.float64)
    TP, TU, TT, TL = [], [], [], []
    for lista in (0, 1):
        for k in range(m.listas[lista], m.listas[lista + 1]):
            ma = m.mallas[k]; v0, n = int(ma['v0']), int(ma['n'])
            if n < 3: continue
            p = P[v0:v0 + n]
            nd = int(ma['nodo'])
            if 0 <= nd < m.nn and (int(m.nodos[nd]['fl']) & NODO_LEJ): continue   # (copias lejanas: no tapan)
            if 0 <= nd < m.nn and m.nodos[nd]['cartel'] >= 0:  # cartel: girado hacia el sol (lrayo_malla), lo hace gira_carteles
                p = ('cartel', int(m.nodos[nd]['cartel']), p)
            j = np.arange(n - 2)
            TP.append((p, j)); TU.append(UV[v0:v0 + n]); TT.append(int(ma['tex'])); TL.append(lista)
    return TP, TU, TT, TL


def gira_cartel(W, p, L):
    """vertices del cartel W (vectores fila; columna 3: eje z del padre) girado hacia el rayo de direccion L (hacia el
    sol), como lrayo_malla: to = -d en horizontal"""
    to_x, to_z = -L[0], -L[2]; l = np.hypot(to_x, to_z)
    to_x, to_z = (to_x / l, to_z / l) if l > 1e-4 else (0.0, 1.0)
    dx, dz = W[0][3], W[2][3]
    sn = dz * to_x - to_z * dx; cs = to_z * dz + to_x * dx
    if abs(sn) < 1.1920929e-7: sn, cs = 0.0, (-1.0 if cs < 0 else 1.0)
    RW = W.copy()
    RW[0] = cs * W[0] - sn * W[2]; RW[2] = sn * W[0] + cs * W[2]
    return p @ RW[:3, :3] + RW[3, :3]


# ---------------------------------------------------------------- horneado
def radio_sol(L):
    """m en horizontal desde la ruta que cuenta: RADIO, o mas con el sol bajo (la sombra de un edificio de ALTO_EDIF m)"""
    h = np.hypot(L[0], L[2])
    return float(np.clip(ALTO_EDIF * h / max(L[1], 1e-3), RADIO, RADIO_MAX))


def calzada(Pm, cel=4.0):
    """la calzada en una rejilla de cel m: (c0, n, cel, y) con la altura mas alta de la calzada por celda (-inf: fuera;
    donde la ruta se cruza consigo misma vale la de arriba: un puente sobre la ruta de abajo no es una tapa)"""
    P = Pm.reshape(-1, 3)
    c0 = P[:, [0, 2]].min(0) - 2 * cel
    n = np.ceil((P[:, [0, 2]].max(0) + 2 * cel - c0) / cel).astype(int) + 1
    y = np.full(n, -np.inf)
    ci = np.floor((P[:, [0, 2]] - c0) / cel).astype(int)
    np.maximum.at(y, (ci[:, 0], ci[:, 1]), P[:, 1])
    return c0, n, cel, y


def tapas(T3, cz):
    """de los triangulos T3 (n, 3, 3), los grandes que estan justo encima de la calzada a mas de TAPA_H m: (n,) bool"""
    c0, n, cel, yc = cz
    res = np.zeros(len(T3), bool)
    for q in range(len(T3)):
        a, b, c = T3[q]
        l = max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b))
        if l < TAPA_ARISTA: continue
        nr = np.cross(b - a, c - a)
        if abs(nr[1]) < 0.15 * np.linalg.norm(nr): continue          # (una pared junto a la calzada no es una tapa)
        k = int(min(np.ceil(l / (cel * 0.7)), 300)) + 1
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij'); v = (i + j) <= k
        w1, w2 = i[v] / k, j[v] / k
        p = a + (b - a) * w1[:, None] + (c - a) * w2[:, None]
        ci = np.floor((p[:, [0, 2]] - c0) / cel).astype(int)
        ok = (ci[:, 0] >= 0) & (ci[:, 1] >= 0) & (ci[:, 0] < n[0]) & (ci[:, 1] < n[1])
        if not ok.any(): continue
        y = yc[ci[ok, 0], ci[ok, 1]]
        res[q] = bool(np.any(np.isfinite(y) & (p[ok, 1] > y + TAPA_H)))
    return res


def hornea(m, L, info=print):
    """la luz (0..1) de cada fila y carril: (F, NCAR)"""
    t0 = time.time()
    RADIO = radio_sol(L)
    U = np.cross(L, [0.0, 1.0, 0.0]); U /= np.linalg.norm(U); V = np.cross(L, U)
    Pm, geo = muestras(m)
    F = Pm.shape[0]
    su = Pm @ U / TEXEL; sv = Pm @ V / TEXEL; st = Pm @ L
    iu = np.floor(su).astype(np.int64); iv = np.floor(sv).astype(np.int64)
    u0, v0 = iu.min() - 1, iv.min() - 1
    iu -= u0; iv -= v0
    tu, tv = iu // TESELA, iv // TESELA
    NTU, NTV = tu.max() + 2, tv.max() + 2
    act = np.zeros((NTU, NTV), bool); act[tu.ravel(), tv.ravel()] = True
    idx = -np.ones((NTU, NTV), np.int64); idx[act] = np.arange(act.sum())
    teselas = np.full((int(act.sum()), TESELA, TESELA), -1e9, np.float32)
    sat = np.zeros((NTU + 1, NTV + 1), np.int64); sat[1:, 1:] = act.cumsum(0).cumsum(1)
    # la ruta en una rejilla de 50 m para la distancia de la geometria
    R = m.ruta[:, [0, 2]]
    cel = 50.0; c0 = R.min(0) - RADIO - cel
    nc = np.ceil((R.max(0) + RADIO + cel - c0) / cel).astype(int) + 1
    cerca = np.full(nc, -1e9)                                     # por celda: lo mas alto de la ruta cercana (-1e9: lejos)
    rr = int(np.ceil(RADIO / cel)) + 1
    ci = np.floor((R - c0) / cel).astype(int); ry = m.ruta[:, 1]
    for dx in range(-rr, rr + 1):
        for dz in range(-rr, rr + 1):
            if (max(abs(dx), abs(dz)) - 1) * cel > RADIO: continue
            np.maximum.at(cerca, (np.clip(ci[:, 0] + dx, 0, nc[0] - 1), np.clip(ci[:, 1] + dz, 0, nc[1] - 1)), ry)
    TP, TU, TT, TL = triangulos(m)
    cz = calzada(Pm)
    ntri = nras = ntapa = 0
    dsuelo = H_SUELO / max(L[1], 1e-3)                            # (lo que se aleja del sol un triangulo de suelo)
    for (p, j), uvm, tex, lista in zip(TP, TU, TT, TL):
        if isinstance(p, tuple): p = gira_cartel(m.carteles[p[1]], p[2], L)
        A, B, C = p[j], p[j + 1], p[j + 2]
        ar = np.linalg.norm(np.cross(B - A, C - A), axis=1)
        ok = ar > 1e-6
        cen = (A + B + C) / 3
        cc = np.floor((cen[:, [0, 2]] - c0) / cel).astype(int)
        dentro = (cc[:, 0] >= 0) & (cc[:, 1] >= 0) & (cc[:, 0] < nc[0]) & (cc[:, 1] < nc[1])
        ok &= dentro
        lo = np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1])
        ok[dentro] &= lo[dentro] < cerca[cc[dentro, 0], cc[dentro, 1]] + ALTO   # (ni las nubes ni el cielo de la lista 0)
        if not ok.any(): continue
        js = j[ok]
        T3 = np.stack([p[js], p[js + 1], p[js + 2]], 1)           # (n, 3, 3)
        nor = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0])
        ny = np.abs(nor[:, 1]) / np.maximum(np.linalg.norm(nor, axis=1), 1e-12)
        if lista == 0:                                              # tapas encima de la calzada: no tapan
            cand = T3[:, :, 1].max(1) > cz[3][np.isfinite(cz[3])].min() + TAPA_H
            if cand.any():
                tp = np.zeros(len(T3), bool); tp[cand] = tapas(T3[cand], cz)
                if tp.any():
                    ntapa += int(tp.sum()); keep = ~tp
                    js, T3, ny = js[keep], T3[keep], ny[keep]
                    if not len(js): continue
        Q = np.stack([T3 @ U / TEXEL - u0, T3 @ V / TEXEL - v0, T3 @ L], -1)   # (n, 3, 3): u, v (texeles), t
        Q[ny > NY_SUELO, :, 2] -= dsuelo                             # (suelo: solo tapa a mas de H_SUELO por encima)
        bu0 = np.floor(Q[:, :, 0].min(1)).astype(np.int64); bu1 = np.floor(Q[:, :, 0].max(1)).astype(np.int64)
        bv0 = np.floor(Q[:, :, 1].min(1)).astype(np.int64); bv1 = np.floor(Q[:, :, 1].max(1)).astype(np.int64)
        a0 = np.clip(bu0 // TESELA, 0, NTU); a1 = np.clip(bu1 // TESELA + 1, 0, NTU)
        b0 = np.clip(bv0 // TESELA, 0, NTV); b1 = np.clip(bv1 // TESELA + 1, 0, NTV)
        hay = (a1 > a0) & (b1 > b0)
        hay &= (sat[a1, b1] - sat[a0, b1] - sat[a1, b0] + sat[a0, b0]) > 0
        if not hay.any(): continue
        al = m.alfa(tex) if (lista == 1 and tex >= 0) else None
        UVs = np.stack([uvm[js], uvm[js + 1], uvm[js + 2]], 1)
        for q in np.nonzero(hay)[0]:
            ntri += 1
            x, y, t = Q[q, :, 0], Q[q, :, 1], Q[q, :, 2]
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-9: continue
            for ta in range(a0[q], a1[q]):
                for tb in range(b0[q], b1[q]):
                    k = idx[ta, tb]
                    if k < 0: continue
                    xa = max(bu0[q], ta * TESELA); xb = min(bu1[q], ta * TESELA + TESELA - 1)
                    ya = max(bv0[q], tb * TESELA); yb = min(bv1[q], tb * TESELA + TESELA - 1)
                    if xa > xb or ya > yb: continue
                    xx = np.arange(xa, xb + 1)[:, None] + 0.5; yy = np.arange(ya, yb + 1)[None, :] + 0.5
                    w0 = ((y[1] - y[2]) * (xx - x[2]) + (x[2] - x[1]) * (yy - y[2])) / den
                    w1 = ((y[2] - y[0]) * (xx - x[2]) + (x[0] - x[2]) * (yy - y[2])) / den
                    w2 = 1 - w0 - w1
                    g = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
                    if not g.any(): continue
                    tt = w0 * t[0] + w1 * t[1] + w2 * t[2]
                    if al is not None:
                        uv = UVs[q]; th, tw = al.shape
                        uu = w0 * uv[0, 0] + w1 * uv[1, 0] + w2 * uv[2, 0]; vv = w0 * uv[0, 1] + w1 * uv[1, 1] + w2 * uv[2, 1]
                        g &= al[np.floor(vv * th).astype(np.int64) % th, np.floor(uu * tw).astype(np.int64) % tw]
                        if not g.any(): continue
                    sub = teselas[k, xa - ta * TESELA:xb - ta * TESELA + 1, ya - tb * TESELA:yb - tb * TESELA + 1]
                    np.maximum(sub, np.where(g, tt, -1e9).astype(np.float32), out=sub)
                    nras += 1
    # la luz de cada punto: nada mas cerca del sol que el (con EPS)
    k = idx[tu, tv]
    prof = teselas[k, iu - tu * TESELA, iv - tv * TESELA]
    lit = prof <= st + EPS
    hornea.ultimo = (Pm, lit)                                       # (para --comprueba)
    luz = lit.mean(-1)                                              # (F, NCAR)
    luz = suaviza(luz)
    info('  %d filas x %d carriles, radio %.0f m, %d teselas, %d triangulos dibujados (%d trozos), %d tapas fuera, %.1f s' %
         (F, NCAR, RADIO, len(teselas), ntri, nras, ntapa, time.time() - t0))
    return luz, geo


def _gauss(x, sig):
    """gaussiana de sig m a lo largo de la ruta (las filas van cada PASO_RUTA / FILAS_PUNTO m), por carril"""
    paso = PASO_RUTA / FILAS_PUNTO; h = int(np.ceil(3 * sig / paso))
    r = np.arange(-h, h + 1) * paso; k = np.exp(-0.5 * (r / sig) ** 2); k /= k.sum()
    P = np.pad(x, ((h, h), (0, 0)), mode='edge')
    return np.stack([np.convolve(P[:, c], k, 'valid') for c in range(x.shape[1])], 1)


def _giros(v, h):
    """filas de los extremos (cambios de sentido de al menos h) de v"""
    out = []; ext = v[0]; ie = 0; d = 0
    for i in range(1, len(v)):
        a = v[i]
        if d == 0:
            if abs(a - ext) >= h: d = 1 if a > ext else -1; ext = a; ie = i
            continue
        if (a - ext) * d > 0: ext = a; ie = i
        elif abs(a - ext) >= h: out.append(ie); d = -d; ext = a; ie = i
    return out


def moteado(g):
    """(correccion 4) peso 0..1 de las motas: los cambios de sentido (de MOTA_H o mas) de la luz de cada carril en
    MOTA_VENT m alrededor; 0 con MOTA_N0 o menos (un borde suelto, una sombra suelta: puente, edificio, ladera), 1 con
    MOTA_N1 o mas (luz y sombra que se alternan: copas, arcos de tronco seguidos); suavizado con MOTA_SW m"""
    F, C = g.shape; w = np.zeros_like(g)
    hv = int(round(MOTA_VENT / (PASO_RUTA / FILAS_PUNTO) / 2)); i = np.arange(F)
    a = np.clip(i - hv, 0, F); b = np.clip(i + hv + 1, 0, F)
    for c in range(C):
        cnt = np.zeros(F + 1)
        for j in _giros(g[:, c], MOTA_H): cnt[j + 1] += 1
        cs = np.cumsum(cnt); n = cs[b] - cs[a]
        w[:, c] = np.clip((n - MOTA_N0) / (MOTA_N1 - MOTA_N0), 0, 1)
    return np.clip(_gauss(w, MOTA_SW), 0, 1)


def suaviza(luz, peso=False):
    """penumbra y motas: gaussiana de SUAVE_S m a lo largo; (correccion 4) donde la luz se alterna (moteado) la media
    movil de MOTA_MEDIA m (una gaussiana de la misma desviacion que una caja de MOTA_MEDIA m), mezclada con el peso de
    las motas; y [1 2 1] / 4 entre carriles (de borde a borde, el borde repetido)"""
    g = _gauss(luz, SUAVE_S)
    w = moteado(g)
    m = _gauss(g, MOTA_MEDIA / np.sqrt(12.0))
    luz = (1 - w) * g + w * m
    P = np.pad(luz, ((0, 0), (1, 1)), mode='edge')
    luz = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) / 4
    return (luz, w) if peso else luz


def cuantiza(luz):
    q = np.clip(np.rint(luz * 15), 0, 15).astype(np.uint8)
    q = np.concatenate([q, np.full((q.shape[0], 8 - NCAR), 15, np.uint8)], 1)
    return (q[:, 0::2] | (q[:, 1::2] << 4)).astype(np.uint8)        # (F, 4)


def escribe(sal, tablas):
    """SOMBRA.DAT: tablas {seg: (bytes (F, 4), nruta)}"""
    cab = bytearray(2048); cab[0:16] = b'SMB1' + struct.pack('<3I', NSEG, NCAR, FILAS_PUNTO)
    cuerpo = b''; sec = 1
    for seg in sorted(tablas):
        t, nr = tablas[seg]; b = t.tobytes(); b += b'\0' * (-len(b) % 2048)
        struct.pack_into('<3I', cab, 16 + 12 * seg, sec, t.shape[0], nr)
        cuerpo += b; sec += len(b) // 2048
    tmp = sal + '.tmp'
    with open(tmp, 'wb') as f: f.write(bytes(cab) + cuerpo)
    os.replace(tmp, sal)


# ---------------------------------------------------------------- mapas de revision
def mapa(m, luz, geo, sal, fondo=None, titulo='', sol=None):
    from PIL import Image, ImageDraw
    import fuentes
    R = m.ruta[:, :3]; W = 3000
    x0, x1 = R[:, 0].min() - 250, R[:, 0].max() + 250; z0, z1 = R[:, 2].min() - 250, R[:, 2].max() + 250
    esc = W / (x1 - x0); H = int((z1 - z0) * esc)
    if fondo and os.path.isfile(fondo):
        with Image.open(fondo) as f0: im = f0.convert('RGB')
        if im.size != (W, H): im = im.resize((W, H))
        im = Image.blend(im, Image.new('RGB', im.size, (0, 0, 0)), 0.25)
    else: im = Image.new('RGB', (W, H), (20, 20, 20))
    cap = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(cap)
    A, fw, de, iz, dr, xc = geo['A'], geo['fw'], geo['de'], geo['iz'], geo['dr'], geo['xc']
    F = len(A); paso = (iz + dr) / (NCAR - 1)
    lon = PASO_RUTA / FILAS_PUNTO / 2
    for r in range(F):
        for c in range(NCAR):
            x = xc[r, c]; h = paso[r] / 2
            pts = []
            for a, b in ((-lon, -h), (lon, -h), (lon, h), (-lon, h)):
                px = A[r, 0] + (x + b) * de[r, 0] + a * fw[r, 0]; pz = A[r, 2] + (x + b) * de[r, 1] + a * fw[r, 1]
                pts.append(((px - x0) * esc, (pz - z0) * esc))
            l = float(luz[r, c])
            col = (255, 230, 60, int(110 * l)) if l > 0.5 else (90, 0, 200, int(60 + 170 * (1 - l)))
            d.polygon(pts, fill=col)
    im = Image.alpha_composite(im.convert('RGBA'), cap).convert('RGB')
    d = ImageDraw.Draw(im)
    for c in range(1, NCAR - 1):                                   # (correccion 3) las rayas entre carriles, finas
        w = -iz + (c + 0.5) * paso
        px = (A[:, 0] + w * de[:, 0] - x0) * esc; pz = (A[:, 2] + w * de[:, 1] - z0) * esc
        d.line(list(zip(px[::2], pz[::2])), fill=(0, 0, 0), width=1)
    for sgn, w in ((-1, iz), (1, dr)):                             # los bordes de la calzada
        px = (A[:, 0] + sgn * w * de[:, 0] - x0) * esc; pz = (A[:, 2] + sgn * w * de[:, 1] - z0) * esc
        d.line(list(zip(px[::2], pz[::2])), fill=(255, 255, 255), width=2)
    fnt = fuentes.cargar('DejaVuSans-Bold.ttf', W // 40)          # (Rev 3.9.14 (win_fuentes): la del paquete; sin fallback callado)
    if sol is not None:                                            # hacia donde esta el sol (en planta)
        h = np.hypot(sol[0], sol[2]); cx, cy = W - 220, 220
        if h > 1e-3:
            ex, ey = cx + 170 * sol[0] / h, cy + 170 * sol[2] / h
            d.line([(cx, cy), (ex, ey)], fill=(255, 220, 0), width=10); d.ellipse([ex - 28, ey - 28, ex + 28, ey + 28], fill=(255, 220, 0))
        d.text((cx - 150, cy + 190), 'sol %.0f grados' % np.degrees(np.arcsin(sol[1])), fill=(255, 255, 255), font=fnt, stroke_width=3, stroke_fill=(0, 0, 0))
    d.text((W // 40, W // 40), titulo + '  (amarillo: sol; violeta: sombra; %d carriles; %.2f m/px)' % (NCAR, 1 / esc), fill=(255, 255, 255),
           font=fnt, stroke_width=3, stroke_fill=(0, 0, 0))
    im.save(sal)


def tira(m, luz, geo, sal, fondo=None, titulo='', tramo=1000.0, margen=30.0, lat=0.5):
    """(correccion 3) la ruta enderezada para revisar los lados: por cada tramo de `tramo` m de s, una banda con el plano
    cenital muestreado a lo ancho (de -iz - margen a dr + margen, `lat` m por pixel; 1 m de s por pixel; la izquierda
    de la ruta arriba) con los NCAR carriles sombreados encima (gris: luz 0..1 de la tabla, sin cuantizar) y, debajo, los
    NCAR carriles uno por fila (de borde izquierdo a borde derecho) en gris; marcas cada 100 m de s"""
    from PIL import Image, ImageDraw, ImageFont
    import fuentes
    R = m.ruta[:, :3]; W = 3000
    x0, x1 = R[:, 0].min() - 250, R[:, 0].max() + 250; z0, z1 = R[:, 2].min() - 250, R[:, 2].max() + 250
    esc = W / (x1 - x0); H = int((z1 - z0) * esc)
    if fondo and os.path.isfile(fondo):
        with Image.open(fondo) as f0: bg = f0.convert('RGB')
        if bg.size != (W, H): bg = bg.resize((W, H))
        bg = np.asarray(bg)
    else: bg = np.full((H, W, 3), 20, np.uint8)
    A, fw, de, iz, dr = geo['A'], geo['fw'], geo['de'], geo['iz'], geo['dr']
    F = len(A); ds = PASO_RUTA / FILAS_PUNTO
    wmax = float(max(iz.max(), dr.max())) + margen
    xs = np.arange(-wmax, wmax + 1e-6, lat)                       # (Lx) desvio de cada pixel a lo ancho
    LB = 22                                                        # alto de cada carril en la franja de abajo
    nt = int(np.ceil(F * ds / tramo)); hb = len(xs); hband = hb + NCAR * LB + 40
    out = Image.new('RGB', (int(tramo) + 90, nt * hband + 60), (30, 30, 30)); d = ImageDraw.Draw(out)
    fnt = fuentes.cargar('DejaVuSans-Bold.ttf', 16)
    peq = ImageFont.load_default()                                 # (la de Pillow, que va dentro de Pillow: no del sistema)
    d.text((8, 8), titulo + ': la ruta enderezada (s a lo largo, 1 m/px; a lo ancho %.1f m/px, la izquierda arriba); '
           'carriles 1-%d de borde a borde: blanco = sol, negro = sombra' % (lat, NCAR), fill=(255, 255, 255), font=fnt)
    for t in range(nt):
        r0 = int(t * tramo / ds); r1 = min(F, int((t + 1) * tramo / ds))
        cols = np.arange(r0, r1)
        sm = cols * ds                                             # s de cada fila
        # cenital muestreado: (hb, ncols)
        px = A[cols, 0][None, :] + xs[:, None] * de[cols, 0][None, :]; pz = A[cols, 2][None, :] + xs[:, None] * de[cols, 1][None, :]
        ix = np.clip(((px - x0) * esc).astype(int), 0, W - 1); iy = np.clip(((pz - z0) * esc).astype(int), 0, H - 1)
        img = bg[iy, ix].astype(np.float32)                        # (hb, ncols, 3)
        # la luz de la tabla en la calzada: interpolada por carril
        u = (xs[:, None] + iz[cols][None, :]) / np.maximum(iz[cols] + dr[cols], 1e-3)[None, :] * (NCAR - 1)
        dentro = (u >= -0.5) & (u <= NCAR - 0.5)
        uc = np.clip(u, 0, NCAR - 1); c0 = np.minimum(np.floor(uc).astype(int), NCAR - 2); fc = uc - c0
        lv = luz[cols][None, :, :]
        l = np.take_along_axis(np.broadcast_to(lv, (hb,) + lv.shape[1:]), c0[:, :, None], 2)[:, :, 0] * (1 - fc) + \
            np.take_along_axis(np.broadcast_to(lv, (hb,) + lv.shape[1:]), (c0 + 1)[:, :, None], 2)[:, :, 0] * fc
        sol = np.array([255, 230, 60], np.float32); som = np.array([90, 0, 200], np.float32)
        tinte = l[:, :, None] * sol + (1 - l[:, :, None]) * som
        a = np.where(dentro, 0.30 + 0.25 * (1 - l), 0.0)[:, :, None]
        img = img * (1 - a) + tinte * a
        for w, sg in ((iz, -1), (dr, 1)):                         # bordes de la calzada
            yy = np.clip(((sg * w[cols] + wmax) / lat).astype(int), 0, hb - 1); img[yy, np.arange(len(cols))] = 255
        y0 = 40 + t * hband; anc = max(1, int(round(len(cols) * ds)))   # (1 m de s por pixel)
        out.paste(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((anc, hb), Image.NEAREST), (80, y0))
        # los carriles uno por fila
        g = (np.clip(luz[cols], 0, 1) * 255).astype(np.uint8)       # (ncols, NCAR)
        for c in range(NCAR):
            fila = np.repeat(g[None, :, c], LB - 2, 0)
            out.paste(Image.fromarray(np.stack([fila] * 3, -1)).resize((anc, LB - 2), Image.NEAREST), (80, y0 + hb + 4 + c * LB))
            d.text((8, y0 + hb + 4 + c * LB), 'carril %d' % (c + 1), fill=(200, 200, 200), font=peq)
        d.text((8, y0 + hb // 2 - 8), 'izq', fill=(200, 200, 200), font=fnt)
        for sv in range(int(np.ceil(sm[0] / 100)) * 100, int(sm[-1]) + 1, 100):
            xk = 80 + int(sv - sm[0])
            d.line([(xk, y0 - 4), (xk, y0 + hb + 4 + NCAR * LB)], fill=(255, 80, 80) if sv % 500 == 0 else (160, 60, 60), width=1)
            d.text((xk + 2, y0 - 16), 's %d' % sv, fill=(255, 255, 255), font=peq)
    out.save(sal)



def uno(args):
    D, seg, z, p, y, mapas, cenital, num = args
    nombre = 'SEG%02d.DAT' % seg
    lin = []
    if not os.path.isfile(os.path.join(D, nombre)): return seg, None, ['%s: no esta' % nombre]
    L = hacia_sol(p, y)
    if L[1] < SOL_MIN: return seg, None, ['%s (%s): sol bajo el horizonte, sin tabla' % (nombre, z)]
    m = lee_ord7(D, nombre)
    lin.append('%s (%s): sol inclinacion %.1f rumbo %.1f, altura %.1f grados, %d puntos de ruta' % (nombre, z, p, y, np.degrees(np.arcsin(L[1])), m.nr))
    luz, geo = hornea(m, L, info=lin.append)
    lin.append('  luz media %.2f, sombra entera (< 0,2) %.1f %%, parcial %.1f %%' %
               (luz.mean(), 100 * (luz < 0.2).mean(), 100 * ((luz >= 0.2) & (luz < 0.8)).mean()))
    if mapas:
        os.makedirs(mapas, exist_ok=True)
        fondo = os.path.join(cenital, '%02d_%s_cenital.png' % (num, z)) if (cenital and num) else None
        mapa(m, luz, geo, os.path.join(mapas, '%02d_%s_sombra.png' % (num, z) if num else '%s_SEG%02d_sombra.png' % (z, seg)),
             fondo, '%s SEG%02d' % (z, seg), L)
        tira(m, luz, geo, os.path.join(mapas, '%02d_%s_tira.png' % (num, z) if num else '%s_SEG%02d_tira.png' % (z, seg)),
             fondo, '%s SEG%02d' % (z, seg))
    return seg, (cuantiza(luz), m.nr), lin


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('datos'); ap.add_argument('salida')
    ap.add_argument('--mapas'); ap.add_argument('--cenital'); ap.add_argument('--segs'); ap.add_argument('--jobs', type=int, default=1)
    a = ap.parse_args()
    S = soles(a.datos)
    if a.segs: S = {k: v for k, v in S.items() if k in {int(x) for x in a.segs.split(',')}}
    # el numero de la etapa en OUTRUN2SP (el orden de los planos cenitales) para la etapa del arbol 1
    num = {}
    import struct as _s
    b = open(os.path.join(a.datos, 'CURSO.DAT'), 'rb').read(); n, Rg = _s.unpack_from('<2I', b, 4); o = 12 + Rg * n
    if b[o:o + 4] == b'CURS':
        for k in range(_s.unpack_from('<I', b, o + 4)[0]):
            i, oo, nn = _s.unpack_from('<3I', b, o + 8 + 12 * k)
            if i == 1:
                for j in range(nn): num[b[oo + Rg * j + 4]] = j + 1
    trab = [(a.datos, seg, z, p, y, a.mapas, a.cenital, num.get(seg, 0)) for seg, (z, p, y) in sorted(S.items())]
    print('sombra_ruta: %d etapas de OUTRUN2SP (%s)' % (len(trab), ' '.join('%s/%02d' % (t[2], t[1]) for t in trab)))
    tablas = {}
    if a.jobs > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(a.jobs) as ex: res = list(ex.map(uno, trab))
    else: res = [uno(t) for t in trab]
    for seg, t, lin in res:
        for l in lin: print(l)
        if t is not None: tablas[seg] = t
    os.makedirs(a.salida, exist_ok=True)
    escribe(os.path.join(a.salida, 'SOMBRA.DAT'), tablas)
    kb = sum(t[0].nbytes for t in tablas.values()) / 1024
    print('SOMBRA.DAT: %d tablas, %.1f KB (la mayor %.1f KB)' % (len(tablas), kb, max((t[0].nbytes for t in tablas.values()), default=0) / 1024))


if __name__ == '__main__':
    main()
