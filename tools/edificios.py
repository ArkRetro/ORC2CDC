"""edificios.py: los edificios de cerca como en el original en las etapas (ORD7): sin la caja de lejos delante y con sus
cristales. Ver docs/DREAMCAST.md, "Edificios de cerca: la caja de lejos y los cristales".

 edificios.py --info tu.iso datos/ [SEGnn ...]: lo que haria en cada etapa, sin escribir nada.
 edificios.py --datos tu.iso entrada/ salida/ trabajo/ [--solo SEG00,...]: sobre una carpeta de datos ya hecha (etapas
   sueltas o en SEGS.PAK, como tools/remip.py); los ficheros que cambian (SEGS.PAK con todos sus descriptores SEGnn.DAT
   y las etapas sueltas) van a salida/ (puede ser la misma; los enlaces se rompen, no se escribe en su destino). La
   entrada no se toca. Lee la ISO (las tablas de nodos por secciones): nada de esto va al repositorio.

Causa (2026-12-13, video del usuario en PALM, 0'16-0'21: "los edificios de la derecha no se aprecian los detalles"; se
veian bloques gris oscuro emborronados). Medido en SEG00 y en Flycast:
 1. LOD del original por secciones. Cada torre de cristal de PALM tiene dos versiones en el bloque: la de cerca (nodos con
    el cristal, los forjados, las ventanas: p. ej. 513, 514, 520) y una caja de lejos de 3 caras unos metros por fuera
    (nodo 145, textura 82: un collage de 128x64 de fachadas de otros edificios, con el color de los vertices oscuro). El
    original dibuja solo los nodos de la mascara de la seccion del coche (cs_CS_<zona>_bin, tools/conv_viso.py): la
    caja desde las secciones 311-422 (a 700 m o mas) y la torre de cerca desde la 82-187 y la 283-309; nunca las dos. La
    demo dibuja lo que deja ver su PVS (tools/pvs.py), que no sabe de eso: las dos a la vez, y la caja opaca tapa la
    torre de cerca. Eso era el bloque oscuro y borroso. En SEG00, 30 cajas (textura 82) y 19 nodos mas asi.
 2. Los cristales (PALM t95, 474 mallas) son en el original un mapa esferico de la ciudad vista desde abajo (circulo opaco,
    fuera alfa 0) con la UV calculada en cada cuadro por el VU1 (clave 0x15D600, docs/PARIDAD.md "Capas 2"): en el
    fichero no traen UV (0, 0), que cae fuera del circulo: con la caja quitada el cristal no se veria (recorte, alfa 0).

Arreglo (solo datos: ni VRAM, ni texturas, ni codigo):
 1. lejos(): los nodos que el original dibuja solo de lejos (en todas las secciones en que estan en su mascara, su
    esfera a D_LEJOS m o mas del punto de la ruta, y la ruta les pasa a menos de D_LEJOS: versiones de lejos) salen de
    la PVS de la demo fuera de esas secciones (con VENTANA secciones de margen, como tools/pvs_original.py, cuya
    aplica() se usa). La PVS se hizo con la caja tapando: en las secciones en que dejaba ver la caja, las mallas de los
    nodos de dentro de su esfera que el original dibuja ahi vuelven a ella (de_cerca). Nada mas se anade.
 2. entorno(): a los cristales, UV fijas por vertice con el reflejo visto desde la carretera: la normal (media de las de
    sus triangulos en la tira, hacia la carretera), el ojo OJO_ATRAS veces la distancia lateral por detras del punto de
    la ruta mas cercano y OJO_Y m sobre ella, R = V - 2 (N.V) N y, como el mapa (cenital: el cielo en el centro), el
    angulo de R con la vertical al radio (0 arriba, R_MAX en el horizonte y por debajo) y su acimut al angulo. Lo alto
    de la torre refleja el cielo y lo bajo la ciudad; no se mueve con el coche (como los cristales del trafico).
    Texturas de entorno: usadas solo por mallas de la lista de recorte, todas con UV (0, 0), con el centro opaco y las
    cuatro esquinas transparentes (el circulo).
Idempotente: con la PVS ya recortada la caja no se ve en ninguna seccion cercana (nada que quitar ni que devolver) y con
las UV puestas no hay cristales sin UV."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import remip

D_LEJOS = 150.0                                                   # m: version de lejos (ver arriba)
MIN_SECC = 8                                                      # secciones del original como poco
VENTANA = 2                                                       # secciones de margen (16 m)
OJO_Y = 3.0                                                       # m: altura del ojo sobre la ruta
OJO_ATRAS = 1.0                                                   # el ojo, esa vez la distancia lateral por detras
R_MAX = 0.44                                                      # radio del horizonte en el mapa (el circulo, 0,47)
VERT_OFF = 12                                                     # u, v en el vertice (x, y, z, u, v, color)


def ruta(b, d):
    h = d['h']; nm, nv, nr, pr, nt = h[0], h[1], h[2], h[3], h[4]
    o = 56 + 24 * nt + 32 * nm + 24 * nv
    return np.frombuffer(b, '<f4', nr * pr, o).reshape(nr, pr)[:, :3].astype(np.float64)


# ------------------------------------------------------------------ 1. la caja de lejos
def de_lejos(N, R, V, sec_puntos=2):
    """nodos del bloque (< V.shape[1]) que el original solo dibuja de lejos (V: secciones x nodos del original)"""
    ns, nb = V.shape
    if not len(R) or not nb: return []
    P = R[np.minimum(sec_puntos * np.arange(ns), len(R) - 1)]
    C = N['c'][:nb].astype(np.float64); r = N['r'][:nb].astype(np.float64); out = []
    for k in range(nb):
        v = V[:, k]
        if v.sum() < MIN_SECC or v.all(): continue
        dd = np.linalg.norm(P - C[k], axis=1) - r[k]
        if dd[v].min() >= D_LEJOS and dd.min() < D_LEJOS: out.append(k)
    if not out: return out
    # solo las que tienen su version de cerca: algun nodo dentro de su esfera que el original dibuja de cerca
    D = np.linalg.norm(P[:, None, :] - C[None], axis=2) - r[None]                # secciones x nodos
    cerca = (V & (D < D_LEJOS)).any(0)
    return [k for k in out if (cerca & (np.linalg.norm(C - C[k], axis=1) < r[k])).any()]


def de_cerca(G, G2, V, N, g, lej):
    """la PVS se hizo con la caja de lejos tapando: la version de cerca (los nodos dentro de su esfera) pudo quedar fuera
    en secciones en que la caja la tapaba. En las secciones en que la PVS dejaba ver la caja y el original dibuja el de
    cerca, sus mallas vuelven a la PVS (lo unico que se anade: lo que el original dibuja ahi)"""
    ns = min(G.shape[0], V.shape[0]); C = N['c'].astype(np.float64); nb = V.shape[1]; G2 = G2.copy(); lj = set(lej)
    for k in lej:
        mk = np.where(g == k)[0]
        if not len(mk): continue
        vk = G[:ns][:, mk].any(1)
        for j in np.where(np.linalg.norm(C[:nb] - C[k], axis=1) < N['r'][k])[0]:
            if j == k or j in lj: continue
            mj = np.where(g == j)[0]
            if len(mj): G2[:ns, mj] |= (vk & V[:ns, j])[:, None]
    return G2


def lejos(b, iso, n, W):
    """bytes de un ORD7 (SEGnn) -> (bytes nuevos o None, nodos, mallas-seccion quitadas)"""
    import pvs, pvs_original, rehace_pvs
    tmp = os.path.join(W, 'SEG%02d.ent' % n)
    with open(tmp, 'wb') as f: f.write(b)
    try:
        d = pvs.lee(tmp); M, N = d['M'], d['N']; g = M['nodo'].astype(int)
        G = rehace_pvs.guardada(tmp, len(M))
        if G is None: return None, [], 0
        try: V = pvs_original.mascaras_original(iso, n, N)
        except AssertionError as e: print('SEG%02d: %s (sin la caja de lejos)' % (n, e)); return None, [], 0
        if V is None: return None, [], 0
        k = de_lejos(N, d['R'][:, :3].astype(np.float64), V, pvs.SEC_PUNTOS)
        if not k: return None, [], 0
        G2, _ = pvs_original.aplica(d, G, V, 1e30, VENTANA, k)
        G2 = de_cerca(G, G2, V, N, g, k)
        util = (g >= 0) & (g < len(N)) & (M['n'] >= 3)
        ini, li, mapa, hg, s2 = pvs.listas(G2, util, len(d['R']))
        q = int((G & ~s2).sum()); q2 = int((s2 & ~G).sum())
        if not q and not q2: return None, k, 0
        print('SEG%02d: %d mallas-seccion de cerca devueltas' % (n, q2))
        sal = tmp[:-4] + '.sal'; pvs.escribe(d, sal, ini, li, mapa)
        with open(sal, 'rb') as f: nb = f.read()
        os.remove(sal)
        return nb, k, q
    finally: os.remove(tmp)


# ------------------------------------------------------------------ 2. los cristales
def es_mapa(a):
    """el circulo del mapa esferico: centro opaco, esquinas transparentes"""
    h, w = a.shape[:2]; al = a[..., 3]
    c = al[h // 2 - h // 8:h // 2 + h // 8, w // 2 - w // 8:w // 2 + w // 8].mean()
    q = [al[:h // 8, :w // 8], al[:h // 8, -w // 8:], al[-h // 8:, :w // 8], al[-h // 8:, -w // 8:]]
    return c >= 128 and all(x.mean() < 64 for x in q)


def texturas(b, d):
    """{textura: [mallas]} de entorno (ver arriba)"""
    M, V = d['M'], d['V']; li = remip.lista_de(d); por = {}; mal = set()
    for k, m in enumerate(M):
        t = int(m['ti'])
        if t < 0 or m['n'] < 3: continue
        uv = V['uv'][m['i0']:m['i0'] + m['n']]
        if li[k] != 1 or np.any(uv != 0): mal.add(t)
        else: por.setdefault(t, []).append(k)
    res = {}
    for t, ks in por.items():
        if t in mal: continue
        w, h, fmt, l_, off, tam = d['texs'][t]
        if (fmt & 0xff) != 0 or fmt & 0x200: continue             # (ARGB1555 de recorte, sin mipmaps)
        a = np.asarray(remip.decodifica(b[d['blob0'] + off:d['blob0'] + off + tam], w, h, fmt))
        if es_mapa(a): res[t] = ks
    return res


def uv_reflejo(P, R, kd=None):
    """UV del mapa para los vertices P (n, 3) de una tira, con la ruta R (puntos cada 4 m)"""
    from scipy.spatial import cKDTree
    n = len(P); N = np.zeros((n, 3)); kd = kd or cKDTree(R)
    T = np.gradient(R, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    def ojo(p):
        dd, j = kd.query(p); j = np.atleast_1d(j); dd = np.atleast_1d(dd)
        q = R[j] - T[j] * (OJO_ATRAS * dd)[:, None]; q[:, 1] = R[j, 1] + OJO_Y
        return q
    for i in range(n - 2):
        a, b_, c = P[i], P[i + 1], P[i + 2]
        nn = np.cross(b_ - a, c - a); l = np.linalg.norm(nn)
        if l < 1e-9: continue
        nn /= l; cen = (a + b_ + c) / 3
        if np.dot(nn, ojo(cen)[0] - cen) < 0: nn = -nn          # hacia la carretera
        N[i] += nn; N[i + 1] += nn; N[i + 2] += nn
    l = np.linalg.norm(N, axis=1); N = np.where(l[:, None] > 1e-9, N / np.maximum(l, 1e-9)[:, None], [0.0, 0.0, 1.0])
    Vv = P - ojo(P); Vv /= np.maximum(np.linalg.norm(Vv, axis=1), 1e-9)[:, None]
    Rf = Vv - 2 * (Vv * N).sum(1)[:, None] * N
    th = np.arccos(np.clip(Rf[:, 1], -1, 1))                      # 0 arriba
    r = R_MAX * np.minimum(th / (np.pi / 2), 1.0)
    ph = np.arctan2(Rf[:, 2], Rf[:, 0])
    return np.stack([0.5 + r * np.cos(ph), 0.5 + r * np.sin(ph)], 1).astype(np.float32)


def entorno(b):
    """bytes de un ORD7 -> (bytes nuevos o None, {textura: (mallas, vertices)})"""
    if b[:4] != b'ORD7': return None, {}
    d = remip.parte(b); ts = texturas(b, d)
    R = ruta(b, d)
    if not ts or len(R) < 2: return None, {}
    from scipy.spatial import cKDTree
    kd = cKDTree(R); M = d['M']; nb = bytearray(b); pv = 56 + 24 * d['h'][4] + 32 * d['h'][0]; info = {}
    for t, ks in ts.items():
        nvt = 0
        for k in ks:
            i0, c = int(M[k]['i0']), int(M[k]['n'])
            uv = uv_reflejo(d['V']['p'][i0:i0 + c].astype(np.float64), R, kd)
            for j in range(c): struct.pack_into('<2f', nb, pv + 24 * (i0 + j) + VERT_OFF, float(uv[j, 0]), float(uv[j, 1]))
            nvt += c
        info[t] = (len(ks), nvt)
    return bytes(nb), info


def transforma(b, iso, n, W, informe=print, nombre=''):
    """las dos cosas sobre los bytes de un ORD7 -> (bytes, cambia)"""
    nb, k, q = lejos(b, iso, n, W) if iso else (None, [], 0)
    if nb is not None: b = nb
    nb2, info = entorno(b)
    if nb2 is not None: b = nb2
    if q or info:
        informe('%s: %d nodos de lejos, %d mallas-seccion menos; cristales %s' % (nombre, len(k), q,
                ', '.join('t%d %d mallas %d vertices' % (t, m, v) for t, (m, v) in sorted(info.items())) or 'ninguno'))
    return b, bool(q or info)


def datos(iso, E, D, W, solo=None):
    import shutil, subprocess, pak_union
    os.makedirs(D, exist_ok=True); os.makedirs(W, exist_ok=True)
    num = lambda f: int(''.join(c for c in f if c.isdigit()))
    def tr(f, b):
        if solo is not None and f[:-4] not in solo: return b
        return transforma(b, iso, num(f), W, nombre=f)[0]
    def pon(f, src=None, b=None):                                 # (rompe el enlace: nunca escribe en su destino)
        if os.path.lexists(os.path.join(D, f)): os.remove(os.path.join(D, f))
        if src: shutil.copyfile(src, os.path.join(D, f))
        else: pak_union.escribe(os.path.join(D, f), b)
    seg = sorted((f for f in os.listdir(E) if remip.es_modelo(f, 'SEG')), key=num)
    pak = 'SEGS.PAK'; P = pak_union.mapa(os.path.join(E, pak)) if os.path.isfile(os.path.join(E, pak)) else None
    e, s = os.path.join(W, 'ent_' + pak), os.path.join(W, 'sal_' + pak)
    for x in (e, s):
        if os.path.isdir(x): shutil.rmtree(x)
        os.makedirs(x)
    cambia = 0
    for f in seg:
        b = pak_union.lee(os.path.join(E, f))
        if b[:4] == b'ORD7':
            nb = tr(f, b)
            if nb != b: pon(f, b=nb)
            continue
        if b[:4] != b'PAKD' or b[20:36].rstrip(b'\0').decode() != pak or P is None: continue
        b = pak_union.recompone(b, P); nb = tr(f, b); cambia += nb != b
        pak_union.escribe(os.path.join(e, f), nb)
    if P is not None: P.close()
    print('%s: %d cambian' % (pak, cambia))
    if cambia:
        subprocess.run([sys.executable, '-u', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pak_union.py'), e, s,
                        '--pak=SEGS.PAK', '--prefijo=SEG', '--tope=7842'], check=True, stdout=subprocess.DEVNULL)
        for f in os.listdir(s): pon(f, src=os.path.join(s, f))
    shutil.rmtree(e); shutil.rmtree(s)


def main():
    a = sys.argv[1:]
    solo = None
    if '--solo' in a: i = a.index('--solo'); solo = set(a[i + 1].split(',')); a = a[:i] + a[i + 2:]
    if a and a[0] == '--datos' and len(a) == 5: return datos(a[1], a[2], a[3], a[4], solo)
    if len(a) < 3 or a[0] != '--info': raise SystemExit(__doc__)
    iso, E = a[1], a[2]; L = a[3:] or sorted((f[:-4] for f in os.listdir(E) if remip.es_modelo(f, 'SEG')), key=lambda x: int(x[3:]))
    import tempfile
    with tempfile.TemporaryDirectory() as W:
        for s in L:
            b = remip.lee(os.path.join(E, s + '.DAT'))
            if b[:4] == b'ORD7': transforma(b, iso, int(s[3:]), W, nombre=s)


if __name__ == '__main__':
    main()
