#!/usr/bin/env python3
"""madrid.py datos/ [salida/]: la etapa propia MADRID DREAM (de dia), hecha aqui desde cero (no hay etapa asi en el
original): SEG66.DAT (geometria ORD7), COL66.DAT (colision COL1), y el arbol 400 de CURSO.DAT con esa etapa sola y la meta
de NEWY (BK29). Se hace sobre una carpeta de datos ya convertida: el asfalto, los bordillos, las vallas, las senales, el
publico, los arboles, el tunel y el cielo son texturas de las etapas del disco de quien la genera (se leen de sus
SEGnn.DAT; aqui no va ninguna). Trazado: madrid_traza.py; texturas propias: madrid_tex.py; monumentos: madrid_mon.py.

Colision: un poligono de calzada (tipo 1) por posicion (8 m), arcen de 2 m (tipo 11) y muro (tipo 5, codigo 10) a cada
lado, encadenados como en el original (vecinos de delante y de detras). La etapa mide mas de 3 km hacia -z y hacia -x: la
palabra 10 de COL1 (0 en las del original) son las celdas de 24 m que se corre la rejilla en z y, en los 16 bits altos, en x
(demo/coli.c celda)."""
import mmap, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import madrid_traza, madrid_tex as mt
from madrid_tex2 import BRILLAN

SEG, ARBOL, POS, BK = 66, 400, 8.0, 900                         # (la de noche: SEG + 1, ARBOL + 1, BK + 1 y la misma colision)
#                        # etapa, arbol de CURSO.DAT, m por posicion y union de la meta
VERSION = 2                                                     # al final de MADCART.DAT ('MVER'): subirla si cambia lo que se hace aqui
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


def luz(n, base=(0.60, 0.60, 0.64), sol=(0.46, 0.44, 0.38)):
    d = max(0.0, float(np.dot(n, SOL))); return np.clip([base[i] + sol[i] * d + 0.06 * max(0.0, n[1]) for i in range(3)], 0, 1)


# ---------------------------------------------------------------- geometria
VENTANAS = ('mayor', 'espana', 'espanab', 'blanca', 'tiendas', 'arcada', 'abanico', 'atocha', 'hierro', 'reloj', 'vidrio', 'cristal', 'chapa', 'correos')      # (de noche: iluminados por fuera y con las ventanas encendidas)
class Escena:
    def __init__(s, puerto, noche=False):
        s.noche = noche; s.fuentes = []; s.claro = None; s.fijo = False; s.foco = None; s.lum = None; s.p = puerto; s.tx = {}; s.texs = []; s.blob = b''; s.mallas = []; s.verts = []; s.nv = 0; s.nodos = []; s.act = -1; s.prop = {}; s.grupos = {}

    def tex(s, clave):
        """indice de una textura: (etapa, numero) del port o el nombre de una propia (s.prop)"""
        if clave not in s.tx:
            if isinstance(clave, tuple): w, h, fmt, li, d = s.p.tex(*clave)
            else:
                import modelo, vq
                a, li = s.prop[clave]; a = a[::-1]; h, w = a.shape[:2]; fmt = (1, 0, 2)[li]
                if w == h and w >= 64 and not li: n = 256 if w > 64 else 128; d = vq.codifica_mip(modelo.niveles_mip(a), fmt, n, tiempo=1e9)[0]; fmt |= 0xB00 | (n - 1) << 16      # (con mipmaps: de lejos no hormiguean)
                else:
                    r = (vq.codifica(a, fmt, 256, tiempo=1e9)[0], 256) if w * h >= 32768 else vq.elige(a, fmt); d = modelo.codifica16(a, fmt) if r is None else r[0]
                    fmt |= 0x800 | (0 if r is None else 0x100 | (r[1] - 1) << 16)
            d += b'\0' * (-len(d) % 32); s.tx[clave] = len(s.texs); s.texs.append((w, h, fmt, li, len(s.blob), len(d))); s.blob += d
        return s.tx[clave]

    def noc(s, clave, P, C):
        """la noche: (textura, color por vertice). Las farolas dejan charcos de luz en el suelo; los monumentos, con focos"""
        n = len(P); az = np.array([.27, .30, .43])
        if s.fijo: return clave, C                              # (el tunel: con su luz, como de dia)
        if s.foco is not None and clave in VENTANAS and clave + '_n' in s.prop: return clave + '_n', np.clip((.8 + .3 * C) * (.5 + .5 * np.array(s.foco)), 0, 1)
        if s.foco is not None: g = np.where(P[:, 1] < P[:, 1].min() + .5 * np.ptp(P[:, 1]) + .01, 1.1, .82)[:, None]; return clave, C * np.array(s.foco) * g
        lam = np.zeros(n)
        if s.lum is not None: d2 = ((P[:, None, 0] - s.lum[None, :, 0]) ** 2 + (P[:, None, 2] - s.lum[None, :, 1]) ** 2).min(1); lam = np.exp(-d2 / 150.0)
        cal = lam[:, None] * np.array([1.0, .80, .50])
        if isinstance(clave, tuple):
            if clave in ((30, 116), (0, 107)): return clave, C * np.where(P[:, 1] < P[:, 1].min() + 1, 1, 0)[:, None] * np.array([.50, .46, .36]) + C * np.array([.16, .19, .24])
            if clave in ((30, 119), (30, 120)): return clave, C * np.array([.86, .78, .68])
            if clave in ((30, 86), (30, 133), (30, 134), (30, 130)): return clave, C * .92
            return clave, C * (az + .85 * cal)
        if clave + '_n' in s.prop: return clave + '_n', .72 + .28 * C
        if clave in ('farola', 'neon', 'halo') or clave in BRILLAN: return clave, C
        if clave == 'lama': return clave, C * np.array([.80, .84, 1.0])
        if clave == 'cornisa': return clave, C * np.array([.52, .46, .42])
        return clave, C * (az + .5 * cal)

    def nodo(s, umbral=7): s.nodos.append([None, 0.0, umbral, -1]); s.act = len(s.nodos) - 1; return s.act

    def grupo(s, clave, umbral=7):
        """el nodo de las cosas pequenas de un mismo sitio (el motor lleva 3456 como mucho)"""
        if clave not in s.grupos: s.grupos[clave] = s.nodo(umbral)
        s.act = s.grupos[clave]; return s.act

    def tira(s, clave, P, UV, C):
        """una tira de triangulos; C: color por vertice (0..1, n x 3) o uno para todos"""
        P = np.asarray(P, np.float32); n = len(P); UV = np.asarray(UV, float); C = np.broadcast_to(np.asarray(C, float), (n, 3))
        if s.claro is not None: C = np.minimum(C * np.asarray(s.claro), 1)     # piedra blanca que ha de verse de lejos (las fuentes)
        if s.noche: clave, C = s.noc(clave, P, C)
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


PASOS = [(1190, 1198), (1706, 1714), (2180, 2188), (2744, 2752), (3400, 3408), (3790, 3798), (4560, 4568), (4900, 4908), (5310, 5318), (5956, 5964), (8872, 8880), (9290, 9298), (10020, 10028)]
VERDE = [(-160, 330, -1), (330, 1040, 0), (2470, 2770, -1), (6000, 6190, -1), (6190, 6700, 0), (6700, 6990, 1), (6990, 7300, -1), (8180, 8420, 0)]
def verde(s, sg): return any(a <= s < b and l in (0, sg) for a, b, l in VERDE)


def calle(e, t):
    LAR = t.largo; T0, T1 = madrid_traza.TUNEL; cortes = sorted(set(list(range(-t.atras, LAR, 64)) + [T0, T1, LAR]))
    for s0, s1 in zip(cortes[:-1], cortes[1:]):
        tun = en_tunel((s0 + s1) / 2); e.nodo(6); e.fijo = tun; calzada(e, t, s0, s1, OSC if tun else None)
        if tun: continue
        e.nodo(6)
        for sg in (-1, 1):                                      # acera, y el suelo hasta detras de las casas
            a = lambda s, sg=sg: sg * (t.ancho(s) + 2.1); b = lambda s, sg=sg: t.hueco(s, sg * (t.ancho(s) + 14)); f = lambda s, sg=sg: t.hueco(s, sg * 70); v = verde(s0 + 32, sg)
            banda(e, t, (30, 65), s0, s1, a, b, .14, .14, lambda s, l: (s / 6, l * 2)); banda(e, t, (0, 4) if v else (30, 65), s0, s1, b, f, .13, .1, lambda s, l: (s / (12 if v else 8), l * 5), paso=16)
        for sg in (-1, 1):
            if t.hueco((s0 + s1) / 2, sg * 70) * sg < 69 and t.hueco(s0, sg * 70) * sg < 69: continue
            e.nodo(7); f = lambda s, sg=sg: t.hueco(s, sg * 70); g = lambda s, sg=sg: t.hueco(s, sg * 165); banda(e, t, (0, 4), s0, s1, f, g, .1, -1.5, lambda s, l: (s / 30, l * 3), paso=32, tono=.92)
    e.fijo = False
    for a, b in PASOS:
        e.nodo(6); banda(e, t, (30, 7), a, b, lambda s: -t.ancho(s), lambda s: t.ancho(s), .02, .02, lambda s, l: (l * 3, (s - a) / 8 * 1.0))


OSC = np.array([.60, .55, .47])


def calzada(e, t, s0, s1, c=None):
    """dos franjas de media calzada en tiras de 8 m, y los arcenes"""
    for q in (-1, 0):
        f0 = lambda s, q=q: q * t.ancho(s); f1 = lambda s, q=q: (q + 1) * t.ancho(s); fm = lambda s, q=q: (q + .5) * t.ancho(s)
        for a, b in ((f0, fm), (fm, f1)): banda(e, t, (30, 5), s0, s1, a, b, 0, 0, lambda s, l, a=a, b=b: ((a, b)[l](s) / 7.6, s / 48), luzv=c)
    for sg in (-1, 1):
        a = lambda s, sg=sg: sg * t.ancho(s); b = lambda s, sg=sg: sg * (t.ancho(s) + 2.1); banda(e, t, (30, 4), s0, s1, a, b, 0, 0, lambda s, l: (s / 48, l), luzv=c)


CURVA = 1 / 260.0                                               # (desde ahi, defensas y paneles por fuera)
def lado_curva(t, s):
    """el lado de fuera de la curva en s (0: no hace falta): lo dice la curvatura de verdad, tambien 24 m antes de cada una"""
    k = madrid_traza.suave_k(t); m = max((float(t.en(min(s + d, t.largo), k)) for d in (0, 24)), key=abs); return 0 if abs(m) < CURVA else int(np.sign(m))


def valla(e, t):
    """lo de la R05 del autor: valla metalica en las rectas y por dentro; por fuera de las curvas, defensa roja y blanca y encima
    paneles amarillos con galones hacia donde gira la calle, mirando a quien llega (cada 16 m; cada 8 en lo mas cerrado)"""
    k = madrid_traza.suave_k(t); T0, T1 = madrid_traza.TUNEL; n = 0
    for s0 in range(-t.atras, t.largo, 32):
        s1 = min(s0 + 32, t.largo)
        if s1 > T0 and s0 < T1: continue
        e.nodo(6); fu = lado_curva(t, (s0 + s1) / 2)
        for sg in (-1, 1):
            f = lambda s, sg=sg: sg * (t.ancho(s) + 2.05); fuera = fu == sg; P, UV = [], []
            for q in rango(s0, s1, 8): P += [t.p(q, f(q), 0.0), t.p(q, f(q), 1.26 if fuera else 1.05)]; UV += [(q / 8, 0), (q / 8, 1)] if fuera else [(q / 4, 0), (q / 4, 1)]
            e.tira('franjas' if fuera else (25, 96), P, UV, (.97, .97, .95))
            if fuera: banda(e, t, 'liso', s0, s1, f, lambda s, sg=sg: sg * (t.ancho(s) + 2.5), 1.26, 1.26, lambda s, l: (s / 4, l), tono=.95)
        if fu:
            e.nodo(7); kk = float(t.en((s0 + s1) / 2, k)); paso = 8 if abs(kk) > 1 / 135.0 else 16; izq = fu > 0      # (por fuera a la derecha: gira a la izquierda)
            for s in range(s0 + 4, s1, paso):
                if lado_curva(t, s) != fu: continue
                M = Marco(t.p(s, fu * (t.ancho(s) + 3.1)), t.rumbo(s) - fu * .62); e.cuadro('flechaI' if izq else 'flechaD', M.p(-1.6, 1.3, 0), M.p(1.6, 1.3, 0), 1.6, (0, 1, 0, 1), (1, 1, 1)); n += 1
                e.cuadro((30, 125), M.p(-.09, 0, .06), M.p(.09, 0, .06), 1.4, (0, .2, 0, 1), (.8, .8, .8))
    print('paneles de curva: %d' % n)


ALTO = 9.12                                                     # del tunel
def tubo(e, t, T0, T1, C=lambda s: (1.0, 1.0, 1.0)):
    """el tunel de la R05 del autor: el perfil del de PARIS (SEG13: pared 106, bovedilla 105, techo 107 y luces 110) a la medida
    de la calzada de Madrid. C(s): tinte de la luz"""
    a = lambda s: t.ancho(s) + 2.1; perf = [(0.0, 0.0), (0.0, 7.12), (-.5, 8.12), (-.5, 9.12)]; w = np.array([.91, .86, .776]); N = max(1, round((T1 - T0) / 48)); e.fijo = True
    for i in range(N):
        s0, s1 = T0 + (T1 - T0) * i / N, T0 + (T1 - T0) * (i + 1) / N; e.nodo(6); c = np.array(C((s0 + s1) / 2))
        for sg in (-1, 1):
            for j, tx in enumerate(((13, 106), (13, 105), (13, 105))):
                f0, f1 = (lambda s, d=perf[q][0], sg=sg: sg * (a(s) + d) for q in (j, j + 1)); banda(e, t, tx, s0, s1, f0, f1, perf[j][1], perf[j + 1][1], lambda s, l: (s / 7, 1 - l), luzv=np.minimum(w * c, 1))
            f0, f1 = (lambda s, d=d, sg=sg: sg * (a(s) + d) for d in (-.1, -.6))
            for x in np.arange(s0 + 2, s1 - 6, 12): banda(e, t, (13, 110), x, x + 8, f0, f1, 7.12, 8.12, lambda s, l, x=x: ((s - x) / 8, 1 - l), luzv=(1, 1, 1))
        f0, f1 = (lambda s, sg=sg: sg * (a(s) - .5) for sg in (-1, 1)); banda(e, t, (13, 107), s0, s1, f0, f1, ALTO, ALTO, lambda s, l: (s / 7, l * 3), luzv=np.minimum(w * c * .86, 1))
        e.nodo(6)
        for x in np.arange(s0 + 4, s1 - 3, 12):                 # la linea de luces del centro del techo
            banda(e, t, (13, 110), x, x + 5, lambda s: -.45, lambda s: .45, ALTO - .06, ALTO - .06, lambda s, l, x=x: ((s - x) / 5, l), paso=5, luzv=np.minimum(np.array((1.0, .95, .84)) * c, 1))
        if i % 2 == 0:                                          # nicho de emergencia: hueco oscuro, su senal verde y el extintor
            for sg in (-1, 1):
                x = s0 + 24; f = lambda s, sg=sg: sg * (a(s) - .04); banda(e, t, 'nicho', x, x + 3, f, f, 0, 2.7, lambda s, l, x=x: ((s - x) / 3, l), paso=3, luzv=(.95, .93, .88)); M = Marco(t.p(x - 1, sg * (a(x) - .75), 3.0), t.rumbo(x)); e.cuadro('emerg', M.p(-.6, 0, 0), M.p(.6, 0, 0), 1.2, (0, 1, 0, 1), (1, 1, 1))
        if i % 3 == 1:                                          # carril abierto
            M = Marco(t.p(s0, 0, 7.7), t.rumbo(s0)); [e.cuadro('carril', M.p(x - .7, 0, 0), M.p(x + .7, 0, 0), 1.35, (0, 1, 0, 1), (1, 1, 1)) for x in (-5, 0, 5)]
    e.fijo = False


def boca(e, t, s, sg, g=58):
    """la boca: muro de granito con el hueco, e imposta"""
    e.nodo(8); a = t.ancho(s) + 2.1; alto = ALTO + 3.2
    for x0, x1, y0, y1 in ((-g, -a, 0, alto), (a, g, 0, alto), (-a, a, ALTO, alto)): e.cuadro('granito', t.p(s, x0, y0), t.p(s, x1, y0), y1 - y0, (x0 / 6, x1 / 6, y0 / 6, y1 / 6), (.86, .84, .8))
    e.cuadro('cornisa', t.p(s - sg * .4, -g, alto - .7), t.p(s - sg * .4, g, alto - .7), .9, (0, g / 3, 0, 1), (.95, .93, .88))


def monte(e, t, T0, T1, g=58):
    """el terreno de encima"""
    N = round((T1 - T0) / 50)
    for i in range(N):
        e.nodo(7); s0, s1 = T0 + (T1 - T0) * i / N, T0 + (T1 - T0) * (i + 1) / N
        for a, b in ((-g, 0), (0, g)): banda(e, t, (0, 4), s0, s1, lambda s: a, lambda s: b, ALTO + 3.2, ALTO + 3.2, lambda s, l: (s / 14, l * 4), paso=25)


def tunel(e, t):
    T0, T1 = madrid_traza.TUNEL; q = lambda s: 1.0 + .35 * max(0, 1 - min(s - T0, T1 - s) / 60)     # (algo mas de luz junto a las bocas)
    tubo(e, t, T0, T1, lambda s: np.array([1, .97, .92]) * q(s)); boca(e, t, T0, 1); boca(e, t, T1, -1); monte(e, t, T0, T1); e.fijo = True; e.nodo(8); M = Marco(t.p(T0 + .2, 0, ALTO + .1), t.rumbo(T0)); e.cuadro('rotM', M.p(-4, 0, -.9), M.p(4, 0, -.9), 2.4, (0, 1, .5, 1), (1, 1, 1))
    for s in (T0 + 250, T0 + 520): e.nodo(7); M = Marco(t.p(s, 0, 7.3), t.rumbo(s)); e.cuadro('elec', M.p(-3.4, 0, 0), M.p(3.4, 0, 0), 1.7, (0, 1, 0, 1), (1, 1, 1))
    e.nodo(7); s = T1 - 200; M = Marco(t.p(s, 4.6, 7.2), t.rumbo(s)); e.cuadro('rotM', M.p(-2.6, 0, 0), M.p(2.6, 0, 0), 1.5, (0, 1, 0, .5), (1, 1, 1)); M = Marco(t.p(s, -3.2, 7.2), t.rumbo(s)); e.cuadro('rotB', M.p(-3, 0, 0), M.p(3, 0, 0), 1.5, (0, 1, .25, .5), (1, 1, 1)); e.fijo = False


# ---------------------------------------------------------------- ciudad
def propias(e):
    def fachadas(q, f): P[q] = f(), 0; e.noche and P.__setitem__(q + '_n', (mt.de_noche(f, len(P)), 0))
    import madrid_tex3 as m3
    P = e.prop; cr, bl, oc, sa, bk = (214, 200, 170), (232, 226, 212), (206, 172, 118), (206, 150, 122), (236, 230, 216)
    fachadas('cremaA', lambda: m3.estuco(cr, bk, semilla=1)); fachadas('blanco', lambda: m3.estuco(bl, (246, 242, 232), arco=True, semilla=2, sillar=True))
    fachadas('ocre', lambda: m3.estuco(oc, bk, semilla=3, remates=('recto', 'curvo'))); fachadas('salmon', lambda: m3.estuco(sa, bk, semilla=4, remates=('recto', 'recto'), postigo=(74, 96, 78)))
    fachadas('piedra', lambda: m3.estuco((198, 190, 174), (218, 210, 194), n=4, semilla=5, sillar=True)); fachadas('ladrillo', lambda: m3.ladrillo((166, 98, 70), (214, 204, 186)))
    fachadas('oficina', lambda: m3.vidrio((92, 112, 128), (186, 186, 180), franja=(196, 194, 186))); fachadas('vidrio', lambda: m3.vidrio((96, 128, 150), (70, 84, 96), 6, 8))
    fachadas('tiendas', lambda: m3.tiendas()); P['cornisa'] = m3.cornisa((222, 214, 196)), 0; P['pizarra'] = m3.pizarra(), 0; P['pizarraL'] = m3.pizarra(32, 32, False), 0
    P['granito'] = m3.piedra(mt.GRANITO), 0; P['liso'] = mt.liso((214, 208, 196)), 0; P['panelA'] = mt.panel('ARKRETRO', 128, 64), 0; P['panelB'] = mt.panel('RETROCARS', 128, 32), 0; P['panelC'] = mt.panel('ARKRETRO', 128, 64, (30, 40, 120)), 0; P['sombra'] = mt.sombra(), 2
    P['farola'] = (mt.de_noche(mt.farola, 1) if e.noche else mt.farola()), 1
    P['neon'] = mt.neones(), 0; P['nicho'] = m3.piedra((58, 54, 48), 32, 32, 8, 8), 0
    if e.noche: P['halo'] = mt.halo(), 2
    import madrid_tex2 as m2
    for q, (f, li) in m2.todas().items():
        P[q] = f(), li
        if e.noche and q in m2.NOCHES: P[q + '_n'] = mt.de_noche(f, len(P)), li


def casa(e, M, an, fo, plantas, est, r, moderno=False):
    """un edificio de la calle: bajo con tiendas, cuerpo por parejas de plantas, cornisa y cubierta"""
    e.nodo(8); hb = 5.0; h = hb + plantas * 3.6
    if moderno:
        e.caja(est, M, 0, an, 0, fo, 0, h, 16, 16, techo='liso', base=.8); e.caja('liso', M, an * .25, an * .7, fo * .3, fo * .7, h, h + 4, 8, 8, techo='liso'); return
    ca = None if fo < 12 else (0, 1, 3); e.caja('tiendas', M, 0, an, 0, fo, 0, hb, 14, hb, base=.75, caras=ca); e.caja(est, M, 0, an, 0, fo, hb, h, 11, 7.2, caras=ca)
    e.caja('cornisa', M, -.5, an + .5, -.6, fo + .5, h, h + 1.6, 6, 1.6, techo='liso' if r % 3 == 0 else None)
    if r % 3:                                                   # mansarda de pizarra
        a = [M.q(0, 0), M.q(an, 0), M.q(an, fo), M.q(0, fo)]; b = [M.q(1.5, 2.2), M.q(an - 1.5, 2.2), M.q(an - 1.5, fo - 2), M.q(1.5, fo - 2)]
        y = M.y + h + 1.6; e.prisma('pizarra', a, y, y + 4.2, 6, 4.2, pol2=b); e.tapa('liso', b, y + 4.2, tono=.8)
    elif r % 2 == 0: e.caja(est, M, an * .3, an * .7, 1, fo * .5, h + 1.6, h + 6, 8, 7.2, techo='liso')


# (desde, hasta, lado o 0, estilo): alta = Gran Via, media = Alcala y el Prado, centro = los Austrias, norte = Castellana, parque, nada
ZONAS = [(-160, 196, 1, 'media'), (-160, 330, -1, 'parque'), (330, 560, 0, 'ronda'), (560, 880, 0, 'anillo'), (880, 1046, 0, 'ronda'), (1046, 1240, 0, 'media'), (1240, 1560, 0, 'plaza'), (1560, 1860, 0, 'media'), (1860, 2110, 0, 'plaza'), (2110, 2470, 1, 'media'), (2160, 2470, -1, 'paseo'),
         (2470, 2770, -1, 'parque'), (2470, 2790, 1, 'media'), (2790, 2880, 1, 'media'), (2880, 3010, 1, 'media'), (2935, 3010, -1, 'media'), (3010, 3430, 0, 'centro'), (3430, 3640, 1, 'sol'), (3430, 3500, -1, 'centro'), (3640, 3760, 0, 'centro'), (3760, 3925, 0, 'centro'), (4115, 4330, 0, 'centro'), (4330, 4640, 0, 'media'), (4640, 5545, 0, 'alta'), (5545, 5960, 0, 'alta'),
         (6190, 6200, -1, 'parque'), (5960, 6200, 1, 'plaza'), (6200, 6470, 1, 'media'), (6200, 6320, -1, 'parque'), (6430, 6700, -1, 'parque'), (6570, 6720, 1, 'parque'), (6700, 6900, -1, 'parque'), (6990, 7060, 1, 'parque'), (6900, 7290, -1, 'parque'), (7150, 7290, 1, 'parque'),
         (8112, 8420, -1, 'norte'), (8112, 8430, 1, 'norte'), (8430, 8700, 1, 'norte'), (8700, 9560, 0, 'norte'), (9660, 10340, 0, 'norte'), (10340, 10500, -1, 'jardin'), (10340, 10500, 1, 'norte')]
EST = {'media': ['cremaA', 'blanco', 'piedra', 'ocre', 'blanco', 'salmon'], 'alta': ['blanco', 'piedra', 'cremaA', 'piedra', 'blanco'], 'norte': ['oficina', 'ladrillo', 'vidrio', 'oficina', 'ladrillo'], 'sol': ['cremaA', 'ocre', 'blanco', 'salmon'], 'anillo': ['cremaA', 'blanco', 'piedra', 'ocre'], 'centro': ['ocre', 'salmon', 'cremaA', 'correos', 'ocre', 'mayor']}


def banderola(e, M, an, n, sg):
    """un neon vertical, perpendicular a la fachada (madrid_tex.neones)"""
    e.nodo(7); u = (n // 2 % 4) * .25; y = 7.5 + n % 3; e.cuadro('neon', M.p(an * .5, y, -3.3), M.p(an * .5, y, -.4), 11.5, (u, u + .25, 0, 1) if sg > 0 else (u + .25, u, 0, 1), (1, 1, 1))


def ciudad(e, t, ocupado):
    r = np.random.RandomState(28)                               # siempre la misma
    q5 = np.arange(-madrid_traza.ATRAS, madrid_traza.LARGO, 4.0); eje = [[t.p(a, x)[[0, 2]] for a, x in ((s, -t.ancho(s) - 4), (s, t.ancho(s) + 4), (s + 8, t.ancho(s) + 4), (s + 8, -t.ancho(s) - 4))] for s in q5]
    ec = np.array([np.mean(x, 0) for x in eje]); puestos = list(ocupado); n = 0
    def libre(pol, holg=0.2, via=True):
        c = np.mean(pol, 0); rr = max(np.hypot(*(np.asarray(p) - c)) for p in pol)
        for i in np.where(np.hypot(*(ec - c).T) < rr + 22)[0] if via else ():
            if cruzan(pol, eje[i]): return False
        pp = c + (np.asarray(pol) - c) * (1 - holg / rr)
        return not any(cruzan(pp, o) for o in puestos)
    for s0, s1, lado, z in ZONAS:
        if z in ('parque', 'plaza', 'nada', 'jardin', 'ronda', 'paseo'): continue
        for sg in ((-1, 1) if lado == 0 else (lado,)):
            for fila in ((0, 1) if z not in ('centro', 'sol', 'anillo') else (0,)):
                s = s0
                while s < s1 - 8:
                    an = r.uniform(17, 27) if z != 'norte' else r.uniform(28, 46); fo = r.uniform(14, 19) if z != 'norte' else r.uniform(18, 28)
                    d = {'media': 11, 'sol': 27, 'anillo': 30, 'alta': 8, 'norte': 22, 'centro': 5.5}[z] + fila * {'media': 26, 'sol': 26, 'anillo': 26, 'alta': 26, 'norte': 40, 'centro': 0}[z] + (r.uniform(0, 8) if fila else 0)
                    m = s + an / 2; lat = sg * (t.ancho(min(m, s1)) + 2.1 + d); g = t.rumbo(m); o = t.p(m, lat)
                    M = Marco(o, g + (np.pi / 2 if sg < 0 else -np.pi / 2)); M.o = M.o - M.ex * an / 2   # la fachada mira a la calle
                    pol = [M.q(0, 0), M.q(an, 0), M.q(an, fo), M.q(0, fo)]
                    if libre(pol):
                        pl = {'media': r.randint(5, 8), 'sol': r.randint(4, 6), 'anillo': r.randint(5, 8), 'alta': r.randint(7, 11), 'centro': r.randint(3, 6), 'norte': r.randint(7, 17)}[z] + (2 if fila else 0); es = EST[z][r.randint(len(EST[z]))]
                        casa(e, M, an, fo, pl, es, r.randint(6), moderno=z == 'norte'); puestos.append(pol); n += 1
                        if z == 'alta' and not fila and n % (2 if e.noche else 3) == 0: banderola(e, M, an, n, sg)
                        s += an * max(.6, 1 - float(t.en(m, t.k)) * -lat) if False else an + (0 if r.rand() > .16 or fila else 9)
                    else: s += 5
    print('ciudad: %d edificios' % n); return libre


SALIDA = 22.0                                                   # m del arco START desde el principio de la ruta (los de PALM)


def sitio_salida(t):
    """el suelo de las gradas (nada de arboles ni edificios encima)"""
    return [[t.p(s, l)[[0, 2]] for s, l in ((6, -14.5), (6, -32), (132, -32), (132, -14.5))]]


def salida(e, t):
    """la zona de salida de PALM (SEG00): el arco START con sus semaforos y su sombra, y las gradas con el publico. El arco
    crece por igual (la avenida es mas ancha); los paneles de marcas ajenas llevan rotulos propios"""
    m = e.p.etapa(0); k = t.ancho(SALIDA) / 8.0; o = np.array(m.ruta, float).reshape(-1, 55)[0, :3]; nodos = {}; n = 0
    propio = {93: 'panelA', 122: 'panelB', 149: 'panelC'}; grada = (93, 122, 124, 125, 126, 128, 147, 149, 150, 157)
    for x in m.mallas:
        tx = int(x['tex'])
        if x['nodo'] < 0 or x['n'] < 3 or tx not in grada + (39, 92, 94, 161): continue
        v = m.verts[x['v0']:x['v0'] + x['n']]; d = v['p'] - o; la, y, f = d[:, 0], d[:, 1], -d[:, 2]      # (PALM sale recta hacia -z)
        arco = 20 < f.min() and f.max() < 26 and abs(la).max() < 12; gr = tx in grada and la.max() < -26 and la.min() > -42 and f.min() > 11 and f.max() < 128
        if not (arco or gr) or tx == 161 and e.noche: continue
        if arco: P = [t.p(SALIDA + (b - SALIDA) * k, a * k, max(h, 0) * k + (.03 if tx == 161 else 0)) for a, h, b in zip(la, y, f)]
        else: P = [t.p(b, a + 11.5, h + .05) for a, h, b in zip(la, y, f)]
        q = (int(x['nodo']), arco)
        if q not in nodos: nodos[q] = e.nodo(8 if arco else int(m.nodos[int(x['nodo'])]['fl']) & 15)
        c = v['c']; C = np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], 1) / 255.0; e.act = nodos[q]; e.foco = ((.95, .92, .86) if arco else (.74, .68, .60)) if e.noche else None
        e.tira(propio.get(tx, (0, tx)), P, v['uv'], C); n += 1
    e.foco = None; print('salida: %d tiras en %d nodos' % (n, len(nodos)))


def pantallas(e, t):
    """pantallas ARKRETRO (la del port, SEG00) sobre dos postes, a lo largo del recorrido"""
    for s, sg in ((250, -1), (1090, 1), (1640, 1), (2720, 1), (3330, -1), (5250, -1), (6230, 1), (8150, 1), (9130, -1), (9880, 1), (10330, 1)):
        M = Marco(t.p(s, sg * (t.ancho(s) + 6.5)), t.rumbo(s) + sg * -.12); e.nodo(8); e.foco = (1, 1, 1) if e.noche else None
        e.cuadro((0, 150), M.p(-4, 5.2, 0), M.p(4, 5.2, 0), 4.4, (0, 1, 0, 1), (1, 1, 1)); e.foco = (.4, .4, .5) if e.noche else None
        for x in (-2.6, 2.6): e.cuadro((30, 125), M.p(x - .16, 0, .08), M.p(x + .16, 0, .08), 5.3, (0, .2, 0, 1), (.8, .8, .8))
    e.foco = None


# ---------------------------------------------------------------- ruta, colision y curso
def ruta(t):
    import conv_tramo as ct
    s = np.arange(2.4, t.largo - 1.5, 4.0); s = np.r_[s, t.largo - .2]; R = []
    for q in s:
        w = t.ancho(q); y = t.p(q)[1]; n = max(1, int(round((2 * w - 1) / 3.7))); pos = [-w + .5 + (m + .5) * (2 * w - 1) / n for m in range(n)]
        car = [pos[int(round(i * (n - 1) / (ct.NCARRIL - 1)))] for i in range(ct.NCARRIL)]; l = w + 2.0
        ban = [(-l, 11), (-w, 1), (w, 11)]; ban += [(l, 11)] * (ct.NBANDA - len(ban))
        R.append([*t.p(q), w, w] + [y] * ct.NPERF + car + [l, l] + [y] * (2 * ct.NEXT) + [v for x in ban for v in x])
    return np.array(R, np.float32)


def colision(t, sal, cel_z, cel_x, tipo_f=0):
    n = int(t.largo / POS); V = []; P = []; vi = {}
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
        for cx in range(int((x0 + 3072) // 24) + cel_x, int((x1 + 3072) // 24) + cel_x + 1):
            for cz in range(int((z0 + 3072) // 24) + cel_z, int((z1 + 3072) // 24) + cel_z + 1):
                assert 0 <= cx < 256 and 0 <= cz < 256, (cx, cz)
                a = ((cx - cel_x) * 24 - 3072., (cz - cel_z) * 24 - 3072.); c = [a, (a[0] + 24, a[1]), (a[0] + 24, a[1] + 24), (a[0], a[1] + 24)]
                if cruzan(q[:, [0, 2]], c): cel.setdefault((cz, cx), []).append(i)
    zz = [k[0] for k in cel]; xx = [k[1] for k in cel]; z0, x0 = min(zz), min(xx); h, w = max(zz) - z0 + 1, max(xx) - x0 + 1; rej = np.zeros((h, w), '<u2'); li = [0]
    for (cz, cx), L in sorted(cel.items()): rej[cz - z0, cx - x0] = len(li); li += [len(L)] + L
    assert len(li) < 65536 and len(V) < 65535
    al = lambda b: b + b'\0' * (-len(b) & 3); pol = b''.join(struct.pack('<4HBBHH', *v, ti, f, nb, no) for v, ti, f, nb, no in P)
    out = b'COL1' + struct.pack('<12I', len(P), len(V), 1, 1, x0, z0, w, h, len(li), tipo_f, cel_x << 16 | cel_z, 1) + np.array(V, '<f4').tobytes() + struct.pack('<3f', 0, 1, 0) \
        + al(pol) + al(struct.pack('<4H', 0, 0, 0, 0)) + al(rej.tobytes()) + al(np.array(li, '<u2').tobytes())
    open(sal, 'wb').write(out); print('%s: %d poligonos, %d vertices, rejilla %dx%d, %d KB' % (os.path.basename(sal), len(P), len(V), w, h, len(out) >> 10))


def arboles(b):
    n, r = struct.unpack_from('<2I', b, 4); i = 12 + n * r; m = struct.unpack_from('<I', b, i + 4)[0]; return n, r, i, [struct.unpack_from('<3I', b, i + 8 + 12 * j) for j in range(m)]


def curso(D, sal, t):
    """el arbol ARBOL al final de CURSO.DAT (si ya esta, se rehace): el registro de NEWY como etapa final del arbol 1
    con la luz, la niebla y el sol de PALM"""
    b = open(os.path.join(D, 'CURSO.DAT'), 'rb').read(); n, r, i, L = arboles(b); mios = tuple(range(ARBOL, ARBOL + 4)); regs = {e[0]: b[e[1]:e[1] + e[2] * r] for e in L if e[0] not in mios}; orden = [e[0] for e in L if e[0] not in mios]
    base = next(regs[1][k * r:(k + 1) * r] for k in range(15) if regs[1][k * r:k * r + 4] == b'NEWY'); palm = b[12:12 + r]; assert palm[:4] == b'PALM'
    metr = next(q[k:k + r] for q in regs.values() for k in range(0, len(q), r) if q[k:k + 4] == b'METR'); fin = t.p(madrid_traza.LARGO)
    for no, luz_de in ((0, palm), (1, metr)):
        q = bytearray(base); struct.pack_into('<4sBBbb4f', q, 0, b'MADN' if no else b'MADR', SEG + no, 0, -1, -1, *fin, t.rumbo(madrid_traza.LARGO)); q[64:268] = luz_de[64:268]; q[280:668] = luz_de[280:668]
        if no: q[268:272] = luz_de[268:272]                     # las banderas de METR: noche (faros) y su brillo
        for o in (64, 472):                                     # una niebla para toda la etapa
            nn, = struct.unpack_from('<I', q, o)
            if nn: struct.pack_into('<I2H', q, o, 1, 0, 4000)
        struct.pack_into('<f', q, 56, madrid_traza.LARGO / round(madrid_traza.LARGO / 7.96)); q[668:676] = bytes(8); struct.pack_into('<2h', q, 680, 100, 560)
        struct.pack_into('<h', q, Q_BK, BK + no); regs[ARBOL + no] = bytes(q); orden.append(ARBOL + no)
    # (Rev 2.15.83) OUTRUN con la etapa delante de PALM: 402 (dia) y 403 (noche): el arbol 0 y, en el nodo 15, Madrid
    import madrid_union
    u = madrid_union.traza(); ue = u.p(u.largo); orden = [k for k in orden if k not in (ARBOL + 2, ARBOL + 3)]
    for no in (0, 1):
        q = bytearray(regs[ARBOL + no]); q[5:8] = struct.pack('<Bbb', 15, 0, 0); struct.pack_into('<8f', q, 24, *([*ue, u.rumbo(u.largo)] * 2)); struct.pack_into('<IHbBf', q, 268, struct.unpack_from('<I', q, 268)[0], 100, 3, 0, 700.0)
        struct.pack_into('<hb', q, Q_BK, BK + 2 + no, 90); regs[ARBOL + 2 + no] = b[12:12 + 15 * r] + bytes(q); orden.append(ARBOL + 2 + no)
    o = i + 8 + 12 * len(orden); d = b''; c = b''
    for k in orden: d += struct.pack('<3I', k, o + len(c), len(regs[k]) // r); c += regs[k]
    open(os.path.join(sal, 'CURSO.DAT'), 'wb').write(b[:i] + b'CURS' + struct.pack('<I', len(orden)) + d + c)
    f = os.path.join(D, 'TAPD.DAT')                             # las apariciones de trafico: las de NEWY (SEG30)
    if os.path.exists(f):
        x = open(f, 'rb').read(); m, = struct.unpack_from('<I', x, 4); z = (len(x) - 8) // m; ny = x[8 + 30 * z:8 + 31 * z]
        if m >= SEG: open(os.path.join(sal, 'TAPD.DAT'), 'wb').write(x[:4] + struct.pack('<I', SEG + 2) + x[8:8 + SEG * z] + trafico(ny) * 2)


def trafico(ny):
    """(Rev 2.15.83) las apariciones de trafico de la etapa: la tabla de NEWY se queda sin coches en su posicion 350 (2,8 km); esta
    llega a los 10,5 km. Tabla de 12 bytes: posicion (de unos 7,96 m), coches como mucho, separacion en posiciones"""
    q = bytearray(ny); m = madrid_traza.LARGO / round(madrid_traza.LARGO / 7.96)
    T = [(0, 5, 16), (900, 6, 14), (3000, 5, 16), (4600, 6, 14), (7150, 6, 15), (10000, 4, 18)]     # m, coches, separacion
    for k, (s, n, d) in enumerate(T): q[12 * k:12 * k + 12] = struct.pack('<H10B', int(s / m), 3, 5, n, d, 0, 0, 0, 0, 100, 0)
    q[12 * len(T):12 * len(T) + 12] = bytes.fromhex('ffff007f007f00000000003f')
    F = [(8, 1, 9, 1), (400, 4, 0x25, 0), (1200, 1, 8, 1), (1600, 0, 0x25, 0), (2450, 4, 9, 1), (3150, 1, 0x25, 0), (4450, 4, 8, 1), (5000, 0, 9, 1), (5700, 1, 0x25, 0), (6350, 4, 8, 1),
         (7050, 1, 9, 1), (7600, 4, 0x25, 0), (8300, 1, 8, 1), (8800, 0, 0x25, 0), (9250, 4, 9, 1), (9700, 1, 8, 1)]                          # m, carril, modelo, color
    struct.pack_into('<I', q, 0x1c0, len(F)); q[0x1c4:] = bytes(len(q) - 0x1c4)
    for k, (s, c, o, l) in enumerate(F): struct.pack_into('<H3bB', q, 0x1c4 + 8 * k, max(1, int(s / m)), c, o, l, 0)
    return bytes(q)


def cielo_noche(p, c):
    """el cielo de dia, a oscuras: azul muy oscuro arriba y el resplandor violeta de la ciudad en el horizonte"""
    f = np.exp(-np.maximum(p[:, 1], 0) / 330.0)[:, None]; q = np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], 1) * (np.array([.07, .09, .21]) * (1 - f) + np.array([.42, .24, .40]) * f)
    q = np.clip(q, 0, 255).astype(np.uint32); return (c & 0xff000000) | q[:, 0] << 16 | q[:, 1] << 8 | q[:, 2]


def cielo(e, n=0):
    """el cielo de una etapa del port, tal cual"""
    m = e.p.etapa(n)
    for x in m.mallas[m.listas[3]:m.listas[4]]:
        if x['nodo'] not in (-256, -257): continue
        i = e.tex((n, int(x['tex']))); w = e.texs[i]; v = np.zeros(int(x['n']), VERT); o = m.verts[x['v0']:x['v0'] + x['n']]
        v['x'], v['y'], v['z'] = o['p'].T; v['u'], v['v'] = o['uv'].T; v['c'] = o['c'] if not e.noche else cielo_noche(o['p'], o['c']); e.mallas.append([3, i, np.array(x['c']), float(x['r']), e.nv, len(v), None, int(x['nodo'])]); e.verts.append(v); e.nv += len(v)


def meta(D, sal, Marco, noche=False):
    """BK900.DAT: la meta. La de NEWY (pancarta, publico, suelo y vallas del port) sin la estatua, con el norte de la
    Castellana de fondo (edificios de aqui)"""
    import modelo
    n = 'BK29.DAT'; bk = BK + noche; e = Escena(Puerto(D), noche); propias(e); m = e.p.etapa(n); r = np.random.RandomState(5)
    nn = next((i for i, q in enumerate(m.nodos) if int(q['fl']) & 0x20), len(m.nodos))   # (los lejanos, al final: el motor no mira mas alla)
    e.nodos = [[np.float32(q['c']), float(q['r']), int(q['fl']), int(q['cartel']), int(q['x'][0]), int(q['x'][1])] for q in m.nodos[:nn]]; k0 = len(e.nodos)
    for j, x in enumerate(m.mallas):
        if int(x['tex']) in (8, 9) or x['nodo'] >= 0 and x['c'][1] > 60 or x['nodo'] >= nn: continue                    # la estatua y su pedestal
        i = e.tex((n, int(x['tex']))); v = np.frombuffer(m.verts[x['v0']:x['v0'] + x['n']].tobytes(), VERT).copy(); li = max(l for l in range(4) if m.listas[l] <= j)
        if noche:
            if x['nodo'] in (-256, -257): v['c'] = cielo_noche(m.verts['p'][x['v0']:x['v0'] + x['n']], v['c'])
            else: c = v['c']; g = np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], 1) * ((.88, .82, .74) if li == 1 else (.52, .47, .46)); g = g.astype(np.uint32); v['c'] = (c & 0xff000000) | g[:, 0] << 16 | g[:, 1] << 8 | g[:, 2]
        e.mallas.append([li, i, np.array(x['c']), float(x['r']), e.nv, len(v), None, int(x['nodo'])]); e.verts.append(v); e.nv += len(v)
    for sg in (-1, 1):                                          # las dos aceras y el fondo
        z = -20.0 if sg > 0 else -245.0                         # (a la izquierda, sitio para las Cuatro Torres y Caleido)
        while z > -300:
            an = r.uniform(28, 44); casa(e, Marco((sg * 62, 0, z - an / 2 + (an / 2) * sg * -1), sg * -np.pi / 2), an, r.uniform(18, 26), r.randint(5, 10), EST['norte'][r.randint(5)], 0, moderno=True); z -= an + 6
        for z in np.arange(-16, -300, -13.0): e.nodo(7); al = r.uniform(8, 11); e.cruz((30, 116), np.array([sg * r.uniform(40, 50), 0, z]), al, al, r.uniform(.85, 1), r.uniform(0, 1.5))
    e.foco = (.52, .47, .46) if noche else None
    for x0, x1, z0, z1 in [(sg * a, sg * (a + 60), z, z - 60) for sg in (-1, 1) for a in (18, 78, 138) for z in range(20, -400, -60)] + [(x, x + 36, -270, -400) for x in (-18,)]:
        e.nodo(8); e.tapa((30, 65), [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], -.12, 6)
    x = -190.0; e.foco = None
    while x < 190:
        an = r.uniform(28, 46)
        if x < 20 and x + an > -20: x = 20.0                    # (el eje, libre: el motor quita lo que corta la carretera)
        casa(e, Marco((x, 0, -372 - r.uniform(0, 40)), 0), an, 26, r.randint(6, 13), EST['norte'][r.randint(5)], 0, moderno=True); x += an + 5
    e.cierra()
    for i in range(k0): q = m.nodos[i]; e.nodos[i] = [np.float32(q['c']), float(q['r']), int(q['fl']), int(q['cartel']), int(q['x'][0]), int(q['x'][1])]
    w = modelo.Modelo(); w.mallas, w.verts, w.nv, w.texs, w.blob, w.nodos = e.mallas, e.verts, e.nv, e.texs, e.blob, e.nodos; w._comprimido = w._ajustadas = True
    w.carteles = list(m.carteles); w.ruta = m.ruta.astype(np.float32); fn = os.path.join(sal, 'BK%d.DAT' % bk); w.escribe(fn); print('BK%d: %d tiras, %d vertices, %d KB' % (bk, len(w.mallas), w.nv, os.path.getsize(fn) >> 10))


def etapa(D, sal, t, noche):
    import modelo, pvs, grupos_nodos, madrid_mon, madrid_calle
    e = Escena(Puerto(D), noche); propias(e); seg = SEG + noche
    if noche: e.lum = np.array([]) if False else np.array([t.p(q, sg * (t.ancho(q) + 3.0))[[0, 2]] for s in range(-140, madrid_traza.LARGO - 16, 32) for sg, q in ((-1, s), (1, s + 16))])
    cielo(e); calle(e, t); valla(e, t); tunel(e, t); oc = madrid_mon.monumentos(e, t, Marco); libre = ciudad(e, t, list(oc) + sitio_salida(t)); madrid_calle.todo(e, t, libre); salida(e, t); pantallas(e, t); e.cierra()
    m = modelo.Modelo(); m.mallas, m.verts, m.nv, m.texs, m.blob, m.nodos = e.mallas, e.verts, e.nv, e.texs, e.blob, e.nodos; m._comprimido = m._ajustadas = True
    m.ruta = ruta(t); fn = os.path.join(sal, 'SEG%d.DAT' % seg); m.escribe(fn); grupos_nodos.aplica(fn)
    if os.environ.get('PVS', '1') != '0': visibilidad(fn, noche)
    print('SEG%d: %d tiras, %d vertices, %d nodos, %d texturas (%d KB), %d KB' % (seg, len(m.mallas), m.nv, len(m.nodos), len(m.texs), len(m.blob) >> 10, os.path.getsize(fn) >> 10))
    if os.environ.get('MADRID_FUENTES') and not noche:          # comun/madrid_fuentes.h, para el motor (tools/prueba/madrid_datos.py lo compara)
        open(os.environ['MADRID_FUENTES'], 'w').write(cabecera_fuentes(e.fuentes))
    meta(D, sal, Marco, noche)


def cabecera_fuentes(l):
    return ('/* hecho por tools/madrid.py (MADRID_FUENTES=...): las fuentes de MADRID DREAM, x y z en el marco de la etapa, radio de los chorros y su altura (m) */\n'
            '#define MADRID_NFUENTES %d\nstatic const float madrid_fuentes[MADRID_NFUENTES][5] = {\n%s\n};\n' % (len(l), '\n'.join('    { %s },' % ', '.join('%.2ff' % v for v in q) for q in l)))


VIS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'madrid_vis.bin')


def huella(d):
    """de la geometria de un ORD7 (pvs.lee): lo que tiene que coincidir para que valga una visibilidad ya calculada"""
    import hashlib
    h = hashlib.sha256(struct.pack('<3I', len(d['M']), len(d['V']), len(d['R'])))
    for c in d['M'].dtype.names:
        if d['M'][c].dtype.kind in 'iu': h.update(d['M'][c].astype('<i8').tobytes())
    h.update(np.array([np.rint(d['V'][c].astype(np.float64).mean()) for c in 'xyz'], '<i8').tobytes()); return h.digest()


def guarda_visibilidad(ficheros):
    """madrid_vis.bin (32 bytes de huella, tres tamanos y, comprimido, las secciones de pvs.py) desde SEG66 / SEG67 ya calculados"""
    import pvs, zlib, zdef
    s = b''
    for fn in ficheros:
        b = zdef.expande(open(fn, 'rb').read()); t = fn + '.vis'; open(t, 'wb').write(b); d = pvs.lee(t); os.remove(t)
        ns = d['h'][12] & ~pvs.XOR; assert ns and d['h'][12] & pvs.XOR
        p = 56 + sum(len(d[k]) for k in ('texs', 'mallas', 'verts', 'ruta', 'nodos', 'carteles')); ini = np.frombuffer(b, '<u4', ns + 1, p); p += 4 * (ns + 1)
        li = b[p:p + int(ini[-1])]; p += len(li); p += p % 2; mapa = b[p:p + 2 * len(d['R'])]; z = zlib.compress(ini.tobytes() + li + mapa, 9)
        s += huella(d) + struct.pack('<4I', ns + 1, len(li), len(mapa) // 2, len(z)) + z
    open(VIS, 'wb').write(s)


def visibilidad(fn, noche):
    """la ya calculada (madrid_vis.bin) si es de esta misma geometria; si no, se calcula aqui (pvs.py, varios minutos)"""
    import pvs, zlib
    if os.path.isfile(VIS) and os.environ.get('MADRID_VIS', '1') != '0':
        b = open(VIS, 'rb').read(); d = pvs.lee(fn); k = huella(d); o = 0
        while o < len(b):
            ni, nl, nm, nz = struct.unpack_from('<4I', b, o + 32); z = b[o + 48:o + 48 + nz]
            if b[o:o + 32] == k:
                q = zlib.decompress(z); ini = np.frombuffer(q, '<u4', ni); pvs.escribe(d, fn, ini, q[4 * ni:4 * ni + nl], np.frombuffer(q, '<u2', nm, 4 * ni + nl))
                print('%s: visibilidad ya calculada (%d secciones)' % (os.path.basename(fn), ni - 1)); return
            o += 48 + nz
        print('%s: la geometria no es la de madrid_vis.bin; se calcula' % os.path.basename(fn))
    g = pvs.HUECO, pvs.MAX_KB; pvs.HUECO, pvs.MAX_KB = 16, 700    # (a la etapa le sobra sitio en su hueco de RAM: listas mas finas)
    try: pvs.anade(fn)
    finally: pvs.HUECO, pvs.MAX_KB = g


def tarjetas(sal):
    """MADCART.DAT: las tarjetas de los menus (dia y noche): 'MCT1', n y, desde el byte 32, n texturas VQ de 256 x 256 RGB565"""
    import vq
    b = b''
    for no in (False, True): d = vq.codifica(mt.tarjeta(no), 1, 256)[0]; assert len(d) == 2048 + 16384; b += d
    open(os.path.join(sal, 'MADCART.DAT'), 'wb').write(b'MCT1' + struct.pack('<I', 2) + bytes(24) + b + b'MVER' + struct.pack('<I', VERSION))


def version_de(D):
    """la VERSION de la etapa que hay en D (0: no esta)"""
    f = os.path.join(D, 'MADCART.DAT')
    if not os.path.isfile(f): return 0
    with open(f, 'rb') as q: b = q.read()
    return struct.unpack('<I', b[-4:])[0] if b[-8:-4] == b'MVER' else 0


def cambia_texturas(D, sal, nombre, modelo, pinta):
    """un fichero con texturas de un modelo del port y sus cambiadas, para ponerlas en su sitio de la VRAM (demo/main.c
    taxi_pon): 'MTX1', n, n indices y n tamanos (cabecera de 64 bytes), los texeles de las n suyas y los de las n nuevas.
    pinta: {indice: f(RGBA del derecho)}"""
    import vq
    from sombra_ruta import Ord7
    m = Ord7(open(os.path.join(D, modelo), 'rb').read()); a = []; b = []
    for i, f in pinta.items():
        w, h, fmt, li, o, tam = (int(v) for v in m.tex[i]); x = m.d[m.blob + o:m.blob + o + tam]; n = (fmt >> 16 & 255) + 1; assert fmt & 0x9ff == 0x101 and tam >= n * 8 + w * h // 4, (i, hex(fmt))
        q = np.frombuffer(x, np.uint8)[n * 8:]; cod = np.frombuffer(x, '<u2', n * 4).reshape(n, 4); im = np.zeros((h, w), np.uint16); c = cod[q[modelo_twiddle(w // 2, h // 2)].astype(int) - (256 - n)]
        im[0::2, 0::2], im[1::2, 0::2], im[0::2, 1::2], im[1::2, 1::2] = c[..., 0], c[..., 1], c[..., 2], c[..., 3]
        rgb = np.stack([(im >> 11) * 255 // 31, (im >> 5 & 63) * 255 // 63, (im & 31) * 255 // 31, np.full_like(im, 255)], -1).astype(np.uint8)
        d = vq.codifica(f(rgb[::-1])[::-1], 1, n)[0]; assert len(d) <= tam; a.append(bytes(x)); b.append(d + bytes(tam - len(d)))
    n = len(a); cab = b'MTX1' + struct.pack('<%dI' % (1 + 2 * n), n, *pinta, *map(len, a)); open(os.path.join(sal, nombre), 'wb').write(cab + bytes(64 - len(cab)) + b''.join(a + b))


def taxi(D, sal):
    """MADTAXI.DAT: el taxi del trafico (TRAF7.DAT), de taxi de Madrid; CTAXI.DAT: el Crazy Taxi (COCHE07.DAT) en blanco con la franja"""
    cambia_texturas(D, sal, 'MADTAXI.DAT', 'TRAF7.DAT', {1: mt.taxi, 6: lambda a: mt.taxi(a, True)})
    if os.path.exists(os.path.join(D, 'COCHE07.DAT')): cambia_texturas(D, sal, 'CTAXI.DAT', 'COCHE07.DAT', {2: mt.taxi_loco, 12: lambda a: mt.taxi_loco(a, True), 15: mt.taxi_loco, 18: mt.taxi_loco})


def modelo_twiddle(w, h):
    import modelo
    return modelo.twiddle(w, h)


def main():
    import multiprocessing, zdef
    D = sys.argv[1]; sal = sys.argv[2] if len(sys.argv) > 2 else D; t = madrid_traza.Traza()
    import madrid_union
    ps = [multiprocessing.Process(target=etapa, args=(D, sal, t, no)) for no in (False, True)] + [multiprocessing.Process(target=madrid_union.todo, args=(D, sal))]     # el dia y la noche a la vez
    for p in ps: p.start()
    P = t.p(np.arange(-20, madrid_traza.LARGO, 8.0)); colision(t, os.path.join(sal, 'COL%d.DAT' % SEG), *(max(0, int(np.ceil((-3072 + 120 - P[i].min()) / 24))) for i in (2, 0))); curso(D, sal, t); tarjetas(sal); taxi(D, sal)
    for p in ps: p.join(); assert p.exitcode == 0
    if os.environ.get('ZDEF', '1') != '0': zdef.carpeta(sal, ['SEG%d.DAT' % (SEG + i) for i in (0, 1)] + ['BK%d.DAT' % (BK + i) for i in range(4)])


if __name__ == '__main__': main()
