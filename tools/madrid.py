#!/usr/bin/env python3
"""madrid.py datos/ [salida/]: la etapa propia MADRID DREAM (de dia), hecha aqui desde cero (no hay etapa asi en el
original): SEG66.DAT (geometria ORD7), COL66.DAT (colision COL1), y el arbol 400 de CURSO.DAT con esa etapa sola y la meta
de NEWY (BK29). Se hace sobre una carpeta de datos ya convertida: el asfalto, los bordillos, las vallas, las senales, el
publico, los arboles, el tunel y el cielo son texturas de las etapas del disco de quien la genera (se leen de sus
SEGnn.DAT; aqui no va ninguna). Trazado: madrid_traza.py; texturas propias: madrid_tex.py; monumentos: madrid_mon.py.

Colision: un poligono de calzada (tipo 1) por posicion (8 m), arcen de 2 m (tipo 11) y muro (tipo 5, codigo 10) a cada
lado, encadenados como en el original (vecinos de delante y de detras). La etapa mide mas de 3 km hacia -z: la palabra 10
de COL1 (0 en las del original) son las celdas de 24 m que se corre la rejilla en z (demo/coli.c celda)."""
import mmap, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import madrid_traza, madrid_tex as mt

SEG, ARBOL, POS, BK = 66, 400, 8.0, 900                         # etapa, arbol de CURSO.DAT, m por posicion y union de la meta
Q_BK = 676                                                      # f_bk en el registro de etapa (demo/main.c etapa_t)
VERT = np.dtype([('x', '<f4'), ('y', '<f4'), ('z', '<f4'), ('u', '<f4'), ('v', '<f4'), ('c', '<u4')])
SOL = np.array([-0.52, 0.72, 0.46]); SOL = SOL / np.linalg.norm(SOL)      # hacia el sol


# ---------------------------------------------------------------- datos del port
class Puerto:
    """las texturas de las etapas ya convertidas (sin descomprimir: sus bytes tal cual)"""
    def __init__(s, D): s.D = D; s.m = {}; s.pak = None
    def etapa(s, n):
        if n not in s.m:
            from sombra_ruta import Ord7, lee_ord7
            if isinstance(n, str): s.m[n] = lee_ord7(s.D, n); return s.m[n]
            b = open(os.path.join(s.D, 'SEG%02d.DAT' % n), 'rb').read()
            if b[:4] == b'PAKD':
                import pak_union
                if s.pak is None: s.f = open(os.path.join(s.D, 'SEGS.PAK'), 'rb'); s.pak = mmap.mmap(s.f.fileno(), 0, access=mmap.ACCESS_READ)
                b = bytes(pak_union.recompone(b, s.pak))
            s.m[n] = Ord7(b)
        return s.m[n]
    def tex(s, n, i):
        m = s.etapa(n); w, h, fmt, li, o, tam = m.tex[i]; return w, h, fmt, li, m.d[m.blob + o:m.blob + o + tam]


def luz(n, base=(0.50, 0.53, 0.60), sol=(0.56, 0.52, 0.44)):
    d = max(0.0, float(np.dot(n, SOL))); return np.clip([base[i] + sol[i] * d + 0.06 * max(0.0, n[1]) for i in range(3)], 0, 1)


# ---------------------------------------------------------------- geometria
class Escena:
    def __init__(s, puerto):
        s.p = puerto; s.tx = {}; s.texs = []; s.blob = b''; s.mallas = []; s.verts = []; s.nv = 0; s.nodos = []; s.act = -1; s.prop = {}

    def tex(s, clave):
        """indice de una textura: (etapa, numero) del port o el nombre de una propia (s.prop)"""
        if clave not in s.tx:
            if isinstance(clave, tuple): w, h, fmt, li, d = s.p.tex(*clave)
            else:
                import modelo, vq
                a, li = s.prop[clave]; a = a[::-1]; h, w = a.shape[:2]; fmt = 1 if li == 0 else 0
                r = vq.elige(a, fmt); d = modelo.codifica16(a, fmt) if r is None else r[0]
                fmt |= 0x800 | (0 if r is None else 0x100 | (r[1] - 1) << 16)
            d += b'\0' * (-len(d) % 32); s.tx[clave] = len(s.texs); s.texs.append((w, h, fmt, li, len(s.blob), len(d))); s.blob += d
        return s.tx[clave]

    def nodo(s, umbral=7): s.nodos.append([None, 0.0, umbral, -1]); s.act = len(s.nodos) - 1; return s.act

    def tira(s, clave, P, UV, C):
        """una tira de triangulos; C: color por vertice (0..1, n x 3) o uno para todos"""
        P = np.asarray(P, np.float32); n = len(P); UV = np.asarray(UV, float); C = np.broadcast_to(np.asarray(C, float), (n, 3))
        i = s.tex(clave); v = np.zeros(n, VERT); v['x'], v['y'], v['z'] = P.T; v['u'], v['v'] = UV.T
        q = np.clip(C * 255, 0, 255).astype(np.uint32); v['c'] = 0xff000000 | q[:, 0] << 16 | q[:, 1] << 8 | q[:, 2]
        cc = (P.min(0) + P.max(0)) / 2; s.mallas.append([s.texs[i][3], i, cc, float(np.linalg.norm(P - cc, axis=1).max()), s.nv, n, None, s.act])
        s.verts.append(v); s.nv += n

    def cuadro(s, clave, a, b, h, uv, c, inc=(0, 0, 0)):
        """pared de a a b (puntos de abajo) y alto h; uv = (u0, u1, v0, v1); inc: lo que se corre la arista de arriba"""
        a, b = np.asarray(a, float), np.asarray(b, float); t = np.array([0, h, 0]) + np.asarray(inc, float); u0, u1, v0, v1 = uv
        s.tira(clave, [a, a + t, b, b + t], [(u0, v0), (u0, v1), (u1, v0), (u1, v1)], c)

    def prisma(s, clave, pol, y0, y1, mu, mv, v0=0.0, caras=None, tono=1.0, base=1.0, pol2=None):
        """paredes de un poligono convexo o no (n x 2 en xz, en el sentido en que lo de fuera queda a la izquierda de cada
        arista vista desde arriba): textura de mu x mv metros, encajada a un numero entero de veces por cara. pol2: la
        planta de arriba (torres inclinadas o ahusadas). base: luz abajo (oclusion)"""
        pol = np.asarray(pol, float); n = len(pol); q = pol if pol2 is None else np.asarray(pol2, float); area = 0.5 * sum(pol[i - 1][0] * pol[i][1] - pol[i][0] * pol[i - 1][1] for i in range(n))
        for i in range(n):
            if caras is not None and i not in caras: continue
            a, b = pol[i], pol[(i + 1) % n]; L = np.hypot(*(b - a))
            if L < 0.05: continue
            N = np.array([b[1] - a[1], 0, a[0] - b[0]]) / L * (1 if area > 0 else -1); c = luz(N) * tono; rep = max(1, round(L / mu)); a2, b2 = q[i], q[(i + 1) % n]
            s.tira(clave, [(a[0], y0, a[1]), (a2[0], y1, a2[1]), (b[0], y0, b[1]), (b2[0], y1, b2[1])],
                   [(0, v0), (0, v0 + (y1 - y0) / mv), (rep, v0), (rep, v0 + (y1 - y0) / mv)], [c * base, c, c * base, c])

    def tapa(s, clave, pol, y, m=8.0, tono=1.0):
        pol = np.asarray(pol, float); n = len(pol); o = []; i, j = 0, n - 1
        while i <= j: o.append(i); i += 1; (o.append(j) if i <= j else None); j -= 1
        s.tira(clave, [(pol[k][0], y, pol[k][1]) for k in o], [(pol[k][0] / m, pol[k][1] / m) for k in o], luz(np.array([0, 1.0, 0])) * tono)

    def caja(s, clave, M, x0, x1, z0, z1, y0, y1, mu=8, mv=8, techo=None, **k):
        """caja en el marco M (Marco): paredes y, con techo, la tapa"""
        pol = [M.q(x0, z0), M.q(x1, z0), M.q(x1, z1), M.q(x0, z1)]; s.prisma(clave, pol, M.y + y0, M.y + y1, mu, mv, **k)
        if techo: s.tapa(techo, pol, M.y + y1)

    def cruz(s, clave, p, ancho, alto, tono=1.0, ang=0.0, u=(0, 1), uno=False):
        """dos cuadros cruzados (arboles, farolas) o uno"""
        for q in range(1 if uno else 2):
            a = ang + q * np.pi / 2; d = np.array([np.cos(a), 0, np.sin(a)]) * ancho / 2; s.cuadro(clave, p - d, p + d, alto, (u[0], u[1], 0, 1), np.array([1.0, .99, .96]) * tono)

    def cierra(s):
        """esferas de los nodos"""
        cen = {}
        for m in s.mallas:
            if m[7] >= 0: cen.setdefault(m[7], []).append(m)
        for i, nd in enumerate(s.nodos):
            L = cen.get(i)
            if not L: nd[0] = np.zeros(3, np.float32); nd[1] = 0.01; continue
            lo = np.min([m[2] - m[3] for m in L], 0); hi = np.max([m[2] + m[3] for m in L], 0); c = (lo + hi) / 2
            nd[0] = np.float32(c); nd[1] = float(max(np.linalg.norm(m[2] - c) + m[3] for m in L)) * 1.01


class Marco:
    """marco de un edificio: origen, y del suelo y rumbo (x a la derecha, z hacia el fondo segun se mira la fachada)"""
    def __init__(s, o, ang): s.o = np.array([o[0], o[2]], float); s.y = float(o[1]); c, n = np.cos(ang), np.sin(ang); s.ex = np.array([c, -n]); s.ez = np.array([-n, -c]); s.ang = ang
    def q(s, x, z): return s.o + s.ex * x + s.ez * z
    def p(s, x, y, z): a = s.q(x, z); return np.array([a[0], s.y + y, a[1]])


def cruzan(a, b):
    """dos poligonos convexos (n x 2) se tocan"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    for P in (a, b):
        e = np.roll(P, -1, 0) - P; n = np.stack([e[:, 1], -e[:, 0]], 1); pa, pb = a @ n.T, b @ n.T
        if ((pa.max(0) < pb.min(0)) | (pb.max(0) < pa.min(0))).any(): return False
    return True


# ---------------------------------------------------------------- calle
MADERA = None
def rango(a, b, paso): return np.linspace(a, b, max(1, int(round((b - a) / paso))) + 1)


def banda(e, t, clave, s0, s1, f0, f1, h0, h1, uv, paso=8.0, tono=1.0, luzv=None):
    """franja a lo largo de la carretera entre los desvios f0(s) y f1(s); uv(s, lado) -> (u, v)"""
    P, UV, C = [], [], []; c = luz(np.array([0, 1.0, 0])) if luzv is None else luzv
    for q in rango(s0, s1, paso):
        for l, (f, h) in enumerate(((f0, h0), (f1, h1))): P.append(t.p(q, f(q), h)); UV.append(uv(q, l)); C.append(np.asarray(c) * tono)
    e.tira(clave, P, UV, C)


def en_tunel(s, m=0.0): return madrid_traza.TUNEL[0] + m <= s <= madrid_traza.TUNEL[1] - m


def calle(e, t):
    LAR = madrid_traza.LARGO; T0, T1 = madrid_traza.TUNEL; cortes = sorted(set(list(range(-madrid_traza.ATRAS, LAR, 64)) + [T0, T1, LAR])); osc = np.array([.60, .55, .47])
    PASOS = [(700, 708), (1112, 1120), (2540, 2548), (4180, 4188)]
    for s0, s1 in zip(cortes[:-1], cortes[1:]):
        tun = en_tunel((s0 + s1) / 2); c = osc if tun else None; e.nodo(6)
        for q in (-1, 0):                                       # calzada: dos franjas de media calzada en tiras de 8 m
            f0 = lambda s, q=q: q * t.ancho(s); f1 = lambda s, q=q: (q + 1) * t.ancho(s)
            fm = lambda s, q=q: (q + .5) * t.ancho(s)
            for a, b in ((f0, fm), (fm, f1)): banda(e, t, (30, 5), s0, s1, a, b, 0, 0, lambda s, l, a=a, b=b: ((a, b)[l](s) / 7.6, s / 48), luzv=c)
        for sg in (-1, 1):
            a = lambda s, sg=sg: sg * t.ancho(s); b = lambda s, sg=sg: sg * (t.ancho(s) + 2.1)
            banda(e, t, (30, 4), s0, s1, a, b, 0, 0, lambda s, l: (s / 48, l), luzv=c)
        if not tun:
            e.nodo(6)
            for sg in (-1, 1):                                  # acera, y el suelo hasta detras de las casas
                a = lambda s, sg=sg: sg * (t.ancho(s) + 2.1); b = lambda s, sg=sg: t.hueco(s, sg * (t.ancho(s) + 14)); f = lambda s, sg=sg: t.hueco(s, sg * 70)
                verde = s0 < 560 and sg < 0 or 2680 <= s0 < 3450 and sg < 0
                banda(e, t, (30, 65), s0, s1, a, b, .14, .14, lambda s, l: (s / 6, l * 2))
                banda(e, t, (0, 4) if verde else (30, 65), s0, s1, b, f, .13, .1, lambda s, l: (s / (12 if verde else 8), l * 5), paso=16)
            for sg in (-1, 1):
                e.nodo(7); f = lambda s, sg=sg: t.hueco(s, sg * 70); g = lambda s, sg=sg: t.hueco(s, sg * 165)
                banda(e, t, (0, 4), s0, s1, f, g, .1, -1.5, lambda s, l: (s / 30, l * 3), paso=32, tono=.92)
    for a, b in PASOS:
        e.nodo(6); banda(e, t, (30, 7), a, b, lambda s: -t.ancho(s), lambda s: t.ancho(s), .02, .02, lambda s, l: (l * 3, (s - a) / 8 * 1.0))


def valla(e, t):
    """la valla a los dos lados: la metalica del port; flechas por fuera de las curvas cerradas"""
    k = madrid_traza.suave_k(t); T0, T1 = madrid_traza.TUNEL
    for s0 in range(-madrid_traza.ATRAS, madrid_traza.LARGO, 32):
        s1 = min(s0 + 32, madrid_traza.LARGO); m = (s0 + s1) / 2
        if s1 > T0 and s0 < T1: continue
        kk = float(t.en(m, k)); e.nodo(6)
        for sg in (-1, 1):
            f = lambda s, sg=sg: sg * (t.ancho(s) + 2.05); fuera = abs(kk) > 1 / 185.0 and kk * sg > 0; P, UV = [], []
            for q in rango(s0, s1, 8):
                P += [t.p(q, f(q), 0.0), t.p(q, f(q), 1.35 if fuera else 1.05)]; u = q / 8 * (1 if not fuera else -sg)
                UV += [(1, -u), (0, -u)] if fuera else [(q / 4, 0), (q / 4, 1)]
            if fuera and sg < 0: UV = [(a, -b) for a, b in UV]
            e.tira((30, 86) if fuera else (25, 96), P, UV, (.97, .97, .95))


def tunel(e, t):
    T0, T1 = madrid_traza.TUNEL; H = 5.8; an = lambda s: t.ancho(s) + 2.1
    for s0 in rango(T0, T1, 48)[:-1]:
        s1 = s0 + (T1 - T0) / (len(rango(T0, T1, 48)) - 1); e.nodo(6); c = np.array([.78, .70, .56])
        for sg in (-1, 1):
            f = lambda s, sg=sg: sg * an(s)
            for h0, h1, tx, f2 in ((0, 1.2, (13, 113), .8), (1.2, 4.4, (13, 105), 1.25), (4.4, H, (13, 116), .55)):
                banda(e, t, tx, s0, s1, f, f, h0, h1, lambda s, l: (s / 4, l), luzv=np.minimum(c * f2, 1))
            q = lambda s, sg=sg: sg * an(s) * .52; r = lambda s, sg=sg: sg * an(s) * .40
            for x in np.arange(s0 + 4, s1, 12): banda(e, t, (13, 110), x, x + 5, q, r, H - .06, H - .06, lambda s, l: ((s - x) / 5, l), paso=5, luzv=(1, 1, .92))
        banda(e, t, (13, 113), s0, s1, lambda s: -an(s), lambda s: an(s), H, H, lambda s, l: (s / 6, l * 3), luzv=c * .5)
    for s, sg in ((T0, 1), (T1, -1)):                          # bocas: muro de granito con el hueco, y el terreno encima
        e.nodo(8); a = an(s); alto = H + 3.2; g = 58
        for x0, x1, y0, y1 in ((-g, -a, 0, alto), (a, g, 0, alto), (-a, a, H, alto)):
            e.cuadro('granito', t.p(s, x0, y0), t.p(s, x1, y0), y1 - y0, (x0 / 6, x1 / 6, y0 / 6, y1 / 6), (.86, .84, .8))
        e.cuadro('cornisa', t.p(s - sg * .4, -g, alto - .7), t.p(s - sg * .4, g, alto - .7), .9, (0, g / 3, 0, 1), (.95, .93, .88))
    for s0 in range(T0, T1, 50):
        e.nodo(7)
        for a, b in ((-58, 0), (0, 58)): banda(e, t, (0, 4), s0, s0 + 50, lambda s: a, lambda s: b, H + 3.2, H + 3.2, lambda s, l: (s / 14, l * 4), paso=25)


# ---------------------------------------------------------------- ciudad
def propias(e):
    P = e.prop; cr, bl, oc, sa, bk = (214, 200, 170), (232, 226, 212), (206, 172, 118), (206, 150, 122), (236, 230, 216)
    P['cremaA'] = mt.estuco(cr, bk, semilla=1), 0; P['blanco'] = mt.estuco(bl, (246, 242, 232), arco=True, semilla=2, sillar=True), 0
    P['ocre'] = mt.estuco(oc, bk, semilla=3), 0; P['salmon'] = mt.estuco(sa, bk, semilla=4), 0
    P['piedra'] = mt.estuco((198, 190, 174), (218, 210, 194), n=4, semilla=5, sillar=True), 0; P['ladrillo'] = mt.ladrillo((166, 98, 70), (214, 204, 186)), 0
    P['oficina'] = mt.vidrio((92, 112, 128), (186, 186, 180), franja=(196, 194, 186, 255)), 0; P['vidrio'] = mt.vidrio((96, 128, 150), (70, 84, 96), 6, 8), 0
    P['tiendas'] = mt.tiendas(), 0; P['cornisa'] = mt.cornisa((222, 214, 196)), 0; P['pizarra'] = mt.pizarra(), 0; P['pizarraL'] = mt.pizarra(32, 32, False), 0
    P['granito'] = mt.liso(mt.GRANITO, 64, 64, 6, 8), 0; P['liso'] = mt.liso((214, 208, 196)), 0; P['farola'] = mt.farola(), 1


def casa(e, M, an, fo, plantas, est, r, moderno=False):
    """un edificio de la calle: bajo con tiendas, cuerpo por parejas de plantas, cornisa y cubierta"""
    e.nodo(8); hb = 5.0; h = hb + plantas * 3.6
    if moderno:
        e.caja(est, M, 0, an, 0, fo, 0, h, 16, 16, techo='liso', base=.8); e.caja('liso', M, an * .25, an * .7, fo * .3, fo * .7, h, h + 4, 8, 8, techo='liso'); return
    e.caja('tiendas', M, 0, an, 0, fo, 0, hb, 14, hb, base=.75); e.caja(est, M, 0, an, 0, fo, hb, h, 11, 7.2)
    e.caja('cornisa', M, -.5, an + .5, -.6, fo + .5, h, h + 1.6, 6, 1.6, techo='liso' if r % 3 == 0 else None)
    if r % 3:                                                   # mansarda de pizarra
        a = [M.q(0, 0), M.q(an, 0), M.q(an, fo), M.q(0, fo)]; b = [M.q(1.5, 2.2), M.q(an - 1.5, 2.2), M.q(an - 1.5, fo - 2), M.q(1.5, fo - 2)]
        y = M.y + h + 1.6; e.prisma('pizarra', a, y, y + 4.2, 6, 4.2, pol2=b); e.tapa('liso', b, y + 4.2, tono=.8)
    elif r % 2 == 0: e.caja(est, M, an * .3, an * .7, 1, fo * .5, h + 1.6, h + 6, 8, 7.2, techo='liso')


# (desde, hasta, lado o 0, estilo): alta = Gran Via, media = Alcala, norte = Castellana, parque, nada
ZONAS = [(-160, 560, 1, 'media'), (-160, 560, -1, 'parque'), (560, 860, 0, 'plaza'), (860, 1135, 0, 'media'), (1135, 2440, 0, 'alta'), (2440, 2800, -1, 'plaza'),
         (2440, 2800, 1, 'nada'), (2800, 3010, 1, 'media'), (2800, 3330, -1, 'parque'), (3010, 3330, 1, 'nada'), (3330, 3450, 0, 'parque'), (4000, 4120, -1, 'norte'), (4120, 4330, -1, 'norte'),
         (4330, 4560, -1, 'norte'), (4560, 4990, -1, 'norte'), (4990, 5400, -1, 'jardin'), (4000, 4110, 1, 'parque'), (4110, 4400, 1, 'nada'), (4400, 5400, 1, 'norte')]
EST = {'media': ['cremaA', 'blanco', 'piedra', 'ocre', 'blanco', 'salmon'], 'alta': ['blanco', 'piedra', 'cremaA', 'piedra', 'blanco'], 'norte': ['oficina', 'ladrillo', 'vidrio', 'oficina', 'ladrillo']}


def ciudad(e, t, ocupado):
    r = np.random.RandomState(28)                               # siempre la misma
    q5 = np.arange(-madrid_traza.ATRAS, madrid_traza.LARGO, 4.0); eje = [[t.p(a, x)[[0, 2]] for a, x in ((s, -t.ancho(s) - 4), (s, t.ancho(s) + 4), (s + 8, t.ancho(s) + 4), (s + 8, -t.ancho(s) - 4))] for s in q5]
    ec = np.array([np.mean(x, 0) for x in eje]); puestos = list(ocupado); n = 0
    def libre(pol, holg=0.2):
        c = np.mean(pol, 0); rr = max(np.hypot(*(np.asarray(p) - c)) for p in pol)
        for i in np.where(np.hypot(*(ec - c).T) < rr + 22)[0]:
            if cruzan(pol, eje[i]): return False
        pp = c + (np.asarray(pol) - c) * (1 - holg / rr)
        return not any(cruzan(pp, o) for o in puestos)
    for s0, s1, lado, z in ZONAS:
        if z in ('parque', 'plaza', 'nada', 'jardin'): continue
        for sg in ((-1, 1) if lado == 0 else (lado,)):
            for fila in (0, 1):
                s = s0
                while s < s1 - 8:
                    an = r.uniform(17, 27) if z != 'norte' else r.uniform(26, 44); fo = r.uniform(14, 19) if z != 'norte' else r.uniform(18, 28)
                    d = {'media': 11, 'alta': 8, 'norte': 22}[z] + fila * {'media': 26, 'alta': 26, 'norte': 40}[z] + (r.uniform(0, 8) if fila else 0)
                    m = s + an / 2; lat = sg * (t.ancho(min(m, s1)) + 2.1 + d); g = t.rumbo(m); o = t.p(m, lat)
                    M = Marco(o, g + (np.pi / 2 if sg < 0 else -np.pi / 2)); M.o = M.o - M.ex * an / 2   # la fachada mira a la calle
                    pol = [M.q(0, 0), M.q(an, 0), M.q(an, fo), M.q(0, fo)]
                    if libre(pol):
                        pl = {'media': r.randint(5, 8), 'alta': r.randint(7, 11), 'norte': r.randint(7, 17)}[z] + (2 if fila else 0); es = EST[z][r.randint(len(EST[z]))]
                        casa(e, M, an, fo, pl, es, r.randint(6), moderno=z == 'norte'); puestos.append(pol); n += 1
                        s += an * max(.6, 1 - float(t.en(m, t.k)) * -lat) if False else an + (0 if r.rand() > .16 or fila else 9)
                    else: s += 5
    print('ciudad: %d edificios' % n); return libre


def mobiliario(e, t, libre):
    r = np.random.RandomState(7); T0, T1 = madrid_traza.TUNEL; k = madrid_traza.suave_k(t); nt = 0
    def zona(s, sg):
        for a, b, l, z in ZONAS:
            if a <= s < b and l in (0, sg): return z
        return 'nada'
    for s in range(-150, madrid_traza.LARGO - 4, 12):           # arboles: filas en Alcala y la Castellana, masa en los parques
        if T0 - 14 < s < T1 + 14: continue
        for sg in (-1, 1):
            z = zona(s, sg); d = [4.2] if z in ('media', 'plaza') and s % 24 == 6 else [5, 14] if z == 'norte' and (s // 12) % 2 else []
            if z == 'parque': d = [4 + r.uniform(0, 3), 13 + r.uniform(0, 9), 28 + r.uniform(0, 16)]
            if z == 'jardin' and s % 36 < 12: d = [34, 40]
            for q in d:
                lat = t.hueco(s, sg * (t.ancho(s) + 2.1 + q)); p = t.p(s + r.uniform(-3, 3), lat, .1); c = [p[[0, 2]] + np.array(v) * 1.6 for v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if not libre(c): continue
                e.nodo(7); al = r.uniform(8.5, 12) * (1.15 if z == 'parque' else 1); e.cruz((30, 116) if r.rand() < .7 else (0, 107), p, al * .95, al, r.uniform(.82, 1), r.uniform(0, 1.5)); nt += 1
    for s in range(-140, madrid_traza.LARGO, 40):               # farolas
        if T0 - 6 < s < T1 + 6: continue
        for sg in (-1, 1): e.nodo(7); e.cruz('farola', t.p(s + (20 if sg > 0 else 0), sg * (t.ancho(s) + 3.0), .1), 2.1, 8.4, 1, t.rumbo(s), uno=True)
    for a, b, sg in ((-60, 150, 1), (-60, 90, -1), (820, 860, -1), (700, 850, 1), (1010, 1120, -1), (1010, 1120, 1), (1700, 1880, -1), (2460, 2600, 1), (4120, 4320, 1), (5250, 5390, -1), (5250, 5390, 1)):
        for s in np.arange(a, b, 7.0):                          # publico detras de la valla
            e.nodo(7); u = r.randint(4) * .25; v = r.randint(2) * .5; tx = (30, 119) if r.rand() < .6 else (30, 120); l = sg * (t.ancho(s) + 3.4)
            e.cuadro(tx, t.p(s, l, .12), t.p(s + 6, sg * (t.ancho(s + 6) + 3.4), .12), 1.95, (u, u + .75, v + .01, v + .49), (.95, .94, .9))
    ini = None                                                  # senales antes de las curvas
    for s in range(20, madrid_traza.LARGO - 60, 4):
        kk = float(t.en(s, k))
        if abs(kk) > 1 / 170.0 and ini is None:
            ini = np.sign(kk); q = max(4, s - 62)
            if T0 - 40 < q < T1 + 10 or q < 60: continue
            sig = float(np.sign(t.en(min(s + 130, madrid_traza.LARGO), k))); ese = sig == -ini and abs(float(t.en(s + 110, k))) > 1 / 200.0
            for sg in (-1, 1):
                e.nodo(7); o = t.p(q, sg * (t.ancho(q) + 2.9)); M = Marco(o, t.rumbo(q)); u = (.5, 1)
                if ini < 0: u = u[::-1]
                e.cuadro((30, 133) if ese else (30, 134), M.p(-1.1, 2.0, 0), M.p(1.1, 2.0, 0), 2.6, (u[0], u[1], 0, 1), (1, 1, 1))
                for x in (-.7, .7): e.cuadro((30, 125), M.p(x - .07, 0, .05), M.p(x + .07, 0, .05), 2.1, (0, .2, 0, 1), (.8, .8, .8))
        elif abs(kk) < 1 / 500.0: ini = None
    print('arboles %d' % nt)


# ---------------------------------------------------------------- ruta, colision y curso
def ruta(t):
    import conv_tramo as ct
    s = np.arange(2.4, madrid_traza.LARGO - 1.5, 4.0); s = np.r_[s, madrid_traza.LARGO - .2]; R = []
    for q in s:
        w = t.ancho(q); y = t.p(q)[1]; n = max(1, int(round((2 * w - 1) / 3.7))); pos = [-w + .5 + (m + .5) * (2 * w - 1) / n for m in range(n)]
        car = [pos[int(round(i * (n - 1) / (ct.NCARRIL - 1)))] for i in range(ct.NCARRIL)]; l = w + 2.0
        ban = [(-l, 11), (-w, 1), (w, 11)]; ban += [(l, 11)] * (ct.NBANDA - len(ban))
        R.append([*t.p(q), w, w] + [y] * ct.NPERF + car + [l, l] + [y] * (2 * ct.NEXT) + [v for x in ban for v in x])
    return np.array(R, np.float32)


def colision(t, sal, cel_z):
    n = int(madrid_traza.LARGO / POS); V = []; P = []; vi = {}
    def ver(p):
        k = tuple(np.float32(p).tolist())
        if k not in vi: vi[k] = len(V); V.append(k)
        return vi[k]
    for tipo, fl, a, b in ((1, 0, lambda w: -w, lambda w: w), (11, 0x10, lambda w: -w - 2, lambda w: -w), (11, 0x10, lambda w: w, lambda w: w + 2),
                           (5, 0xa0, lambda w: -w - 9, lambda w: -w - 2), (5, 0xa0, lambda w: w + 2, lambda w: w + 9)):
        for i in range(n):
            s0, s1 = i * POS - (.1 if i == 0 else 0), (i + 1) * POS; w0, w1 = t.ancho(s0), t.ancho(s1); muro = tipo == 5
            nb = 0 if muro else (1 if i < n - 1 else 0) | (0x40 if i else 0)
            v = [ver(t.p(s1, a(w1))), ver(t.p(s1, b(w1))), ver(t.p(s0, b(w0))), ver(t.p(s0, a(w0)))]
            P.append((v, tipo, fl, nb, 0xffff if nb == 0x41 else 0))
    X = np.array(V, float); cel = {}
    for i, (v, *_r) in enumerate(P):
        q = X[v]; x0, x1 = q[:, 0].min() - .05, q[:, 0].max() + .05; z0, z1 = q[:, 2].min() - .05, q[:, 2].max() + .05
        for cx in range(int((x0 + 3072) // 24), int((x1 + 3072) // 24) + 1):
            for cz in range(int((z0 + 3072) // 24) + cel_z, int((z1 + 3072) // 24) + cel_z + 1):
                assert 0 <= cx < 256 and 0 <= cz < 256, (cx, cz)
                a = (cx * 24 - 3072., (cz - cel_z) * 24 - 3072.); c = [a, (a[0] + 24, a[1]), (a[0] + 24, a[1] + 24), (a[0], a[1] + 24)]
                if cruzan(q[:, [0, 2]], c): cel.setdefault((cz, cx), []).append(i)
    zz = [k[0] for k in cel]; xx = [k[1] for k in cel]; z0, x0 = min(zz), min(xx); h, w = max(zz) - z0 + 1, max(xx) - x0 + 1; rej = np.zeros((h, w), '<u2'); li = [0]
    for (cz, cx), L in sorted(cel.items()): rej[cz - z0, cx - x0] = len(li); li += [len(L)] + L
    assert len(li) < 65536 and len(V) < 65535
    al = lambda b: b + b'\0' * (-len(b) & 3); pol = b''.join(struct.pack('<4HBBHH', *v, ti, f, nb, no) for v, ti, f, nb, no in P)
    out = b'COL1' + struct.pack('<12I', len(P), len(V), 1, 1, x0, z0, w, h, len(li), 0, cel_z, 1) + np.array(V, '<f4').tobytes() + struct.pack('<3f', 0, 1, 0) \
        + al(pol) + al(struct.pack('<4H', 0, 0, 0, 0)) + al(rej.tobytes()) + al(np.array(li, '<u2').tobytes())
    open(sal, 'wb').write(out); print('%s: %d poligonos, %d vertices, rejilla %dx%d, %d KB' % (os.path.basename(sal), len(P), len(V), w, h, len(out) >> 10))


def arboles(b):
    n, r = struct.unpack_from('<2I', b, 4); i = 12 + n * r; m = struct.unpack_from('<I', b, i + 4)[0]; return n, r, i, [struct.unpack_from('<3I', b, i + 8 + 12 * j) for j in range(m)]


def curso(D, sal, t):
    """el arbol ARBOL al final de CURSO.DAT (si ya esta, se rehace): el registro de NEWY como etapa final del arbol 1
    con la luz, la niebla y el sol de PALM"""
    b = open(os.path.join(D, 'CURSO.DAT'), 'rb').read(); n, r, i, L = arboles(b); regs = {e[0]: b[e[1]:e[1] + e[2] * r] for e in L if e[0] != ARBOL}; orden = [e[0] for e in L if e[0] != ARBOL]
    q = bytearray(next(regs[1][k * r:(k + 1) * r] for k in range(15) if regs[1][k * r:k * r + 4] == b'NEWY')); palm = b[12:12 + r]; assert palm[:4] == b'PALM'
    fin = t.p(madrid_traza.LARGO); struct.pack_into('<4sBBbb4f', q, 0, b'MADR', SEG, 0, -1, -1, *fin, t.rumbo(madrid_traza.LARGO))
    q[64:268] = palm[64:268]; q[280:668] = palm[280:668]
    for o in (64, 472):                                         # una niebla para toda la etapa
        nn, = struct.unpack_from('<I', q, o)
        if nn: struct.pack_into('<I2H', q, o, 1, 0, 4000)
    struct.pack_into('<f', q, 56, madrid_traza.LARGO / round(madrid_traza.LARGO / 7.96)); q[668:676] = bytes(8); struct.pack_into('<2h', q, 680, 100, 560)
    struct.pack_into('<h', q, Q_BK, BK)
    regs[ARBOL] = bytes(q); orden.append(ARBOL); o = i + 8 + 12 * len(orden); d = b''; c = b''
    for k in orden: d += struct.pack('<3I', k, o + len(c), len(regs[k]) // r); c += regs[k]
    open(os.path.join(sal, 'CURSO.DAT'), 'wb').write(b[:i] + b'CURS' + struct.pack('<I', len(orden)) + d + c)
    f = os.path.join(D, 'TAPD.DAT')                             # las apariciones de trafico: las de NEWY (SEG30)
    if os.path.exists(f):
        x = open(f, 'rb').read(); m, = struct.unpack_from('<I', x, 4); z = (len(x) - 8) // m
        if m >= SEG: open(os.path.join(sal, 'TAPD.DAT'), 'wb').write(x[:4] + struct.pack('<I', SEG + 1) + x[8:8 + SEG * z] + x[8 + 30 * z:8 + 31 * z])


def cielo(e, n=0):
    """el cielo de una etapa del port, tal cual"""
    m = e.p.etapa(n)
    for x in m.mallas[m.listas[3]:m.listas[4]]:
        if x['nodo'] not in (-256, -257): continue
        i = e.tex((n, int(x['tex']))); w = e.texs[i]; v = np.zeros(int(x['n']), VERT); o = m.verts[x['v0']:x['v0'] + x['n']]
        v['x'], v['y'], v['z'] = o['p'].T; v['u'], v['v'] = o['uv'].T; v['c'] = o['c']; e.mallas.append([3, i, np.array(x['c']), float(x['r']), e.nv, len(v), None, int(x['nodo'])]); e.verts.append(v); e.nv += len(v)


def meta(D, sal, Marco):
    """BK900.DAT: la meta. La de NEWY (pancarta, publico, suelo y vallas del port) sin la estatua, con el norte de la
    Castellana de fondo (edificios de aqui)"""
    import modelo
    n = 'BK29.DAT'; e = Escena(Puerto(D)); propias(e); m = e.p.etapa(n); r = np.random.RandomState(5)
    nn = next((i for i, q in enumerate(m.nodos) if int(q['fl']) & 0x20), len(m.nodos))   # (los lejanos, al final: el motor no mira mas alla)
    e.nodos = [[np.float32(q['c']), float(q['r']), int(q['fl']), int(q['cartel']), int(q['x'][0]), int(q['x'][1])] for q in m.nodos[:nn]]; k0 = len(e.nodos)
    for j, x in enumerate(m.mallas):
        if int(x['tex']) in (8, 9) or x['nodo'] >= 0 and x['c'][1] > 60 or x['nodo'] >= nn: continue                    # la estatua y su pedestal
        i = e.tex((n, int(x['tex']))); v = np.frombuffer(m.verts[x['v0']:x['v0'] + x['n']].tobytes(), VERT)
        e.mallas.append([max(l for l in range(4) if m.listas[l] <= j), i, np.array(x['c']), float(x['r']), e.nv, len(v), None, int(x['nodo'])]); e.verts.append(v); e.nv += len(v)
    for sg in (-1, 1):                                          # las dos aceras y el fondo
        z = -20.0 if sg > 0 else -245.0                         # (a la izquierda, sitio para las Cuatro Torres y Caleido)
        while z > -300:
            an = r.uniform(28, 44); casa(e, Marco((sg * 62, 0, z - an / 2 + (an / 2) * sg * -1), sg * -np.pi / 2), an, r.uniform(18, 26), r.randint(5, 10), EST['norte'][r.randint(5)], 0, moderno=True); z -= an + 6
        for z in np.arange(-16, -300, -13.0): e.nodo(7); al = r.uniform(8, 11); e.cruz((30, 116), np.array([sg * r.uniform(40, 50), 0, z]), al, al, r.uniform(.85, 1), r.uniform(0, 1.5))
    for x0, x1, z0, z1 in [(sg * a, sg * (a + 60), z, z - 60) for sg in (-1, 1) for a in (18, 78, 138) for z in range(20, -400, -60)] + [(x, x + 36, -270, -400) for x in (-18,)]:
        e.nodo(8); e.tapa((30, 65), [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], -.12, 6)
    x = -190.0
    while x < 190:
        an = r.uniform(28, 46)
        if x < 20 and x + an > -20: x = 20.0                    # (el eje, libre: el motor quita lo que corta la carretera)
        casa(e, Marco((x, 0, -372 - r.uniform(0, 40)), 0), an, 26, r.randint(6, 13), EST['norte'][r.randint(5)], 0, moderno=True); x += an + 5
    e.cierra()
    for i in range(k0): q = m.nodos[i]; e.nodos[i] = [np.float32(q['c']), float(q['r']), int(q['fl']), int(q['cartel']), int(q['x'][0]), int(q['x'][1])]
    w = modelo.Modelo(); w.mallas, w.verts, w.nv, w.texs, w.blob, w.nodos = e.mallas, e.verts, e.nv, e.texs, e.blob, e.nodos; w._comprimido = w._ajustadas = True
    w.carteles = list(m.carteles); w.ruta = m.ruta.astype(np.float32); fn = os.path.join(sal, 'BK%d.DAT' % BK); w.escribe(fn); print('BK%d: %d tiras, %d vertices, %d KB' % (BK, len(w.mallas), w.nv, os.path.getsize(fn) >> 10))


def main():
    import modelo, pvs, grupos_nodos, madrid_mon
    D = sys.argv[1]; sal = sys.argv[2] if len(sys.argv) > 2 else D; t = madrid_traza.Traza(); e = Escena(Puerto(D)); propias(e)
    cielo(e); calle(e, t); valla(e, t); tunel(e, t); oc = madrid_mon.monumentos(e, t, Marco); libre = ciudad(e, t, oc); mobiliario(e, t, libre); e.cierra()
    m = modelo.Modelo(); m.mallas, m.verts, m.nv, m.texs, m.blob, m.nodos = e.mallas, e.verts, e.nv, e.texs, e.blob, e.nodos; m._comprimido = m._ajustadas = True
    m.ruta = ruta(t); fn = os.path.join(sal, 'SEG%d.DAT' % SEG); m.escribe(fn); grupos_nodos.aplica(fn)
    if os.environ.get('PVS', '1') != '0': pvs.anade(fn)
    print('SEG%d: %d tiras, %d vertices, %d nodos, %d texturas (%d KB), %d KB' % (SEG, len(m.mallas), m.nv, len(m.nodos), len(m.texs), len(m.blob) >> 10, os.path.getsize(fn) >> 10))
    P = t.p(np.arange(-20, madrid_traza.LARGO, 8.0)); colision(t, os.path.join(sal, 'COL%d.DAT' % SEG), max(0, int(np.ceil((-3072 + 120 - P[2].min()) / 24)))); curso(D, sal, t); meta(D, sal, Marco)


if __name__ == '__main__': main()
