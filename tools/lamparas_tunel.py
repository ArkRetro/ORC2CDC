#!/usr/bin/env python3
"""lamparas_tunel.py <datos/> <salida/> [--segs 22,54]

Lamparas de los tuneles HORNEADAS por etapa (Rev 3.9.13, rama luces5; DESVIACION pedida, docs/PARIDAD.md "Sombras y
luces de tunel sobre el coche"). El original no ilumina el coche con las lamparas; aqui la franja de luz de cada
lampara recorre la carroceria (demo/main.c luz_aplica) y su posicion sale de los datos de la etapa en lugar de una
separacion fija:

 - Las lamparas son mallas pequenas (arista de TAM_MAX m como mucho) de las listas 1-3 (las de brillo: translucidas y
   aditivas) con una textura casi blanca (media de los texeles >= LUM_MIN: en LASV la 18, 64x64 blanca, la del
   resplandor de cada lampara; la armadura va al lado en la lista 0 con la 20), colgadas por encima de la calzada (de
   ALTO_MIN a ALTO_MAX m sobre el perfil de la ruta y a menos de LADO m de su borde). El techo del tunel (la 13 y la 14
   en LASV) es una textura oscura sin puntos de luz: la luz de cada lampara solo esta en estas mallas.
 - Cada malla se lleva a la ruta (la s del punto mas cercano, proyectada en su tramo) y las que quedan a menos de
   JUNTA m se juntan en una lampara (su s media): en LASV 10 mallas por lampara, cada 16 m.
 - Solo las etapas de las zonas con tuneles (demo/main.c tun_zona: LASV, SNOW, ALAS, MAYA); el juego solo usa la tabla
   dentro de un tunel (tun_f > 0), asi que una farola de fuera no estorba.
 - LAMPARAS.DAT ('LMP1', n): n entradas (desplazamiento en el fichero, lamparas) por SEGnn (0..n-1) y despues, por
   etapa, la s de cada lampara en octavos de metro (u16, de menor a mayor). Pocas: va entero en la RAM de arranque.

Los datos del juego no van al repositorio; la salida tampoco."""
import os, sys, struct, argparse
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import sombra_ruta as sr

ZONAS = ('LASV', 'SNOW', 'ALAS', 'MAYA')
LUM_MIN = 200.0                      # media de los texeles (0..255) de la textura de la lampara
TAM_MAX = 5.0                        # m: arista mayor de la malla
ALTO_MIN, ALTO_MAX = 3.0, 16.0       # m sobre la calzada
LADO = 4.0                           # m fuera del borde de la calzada como mucho
JUNTA = 3.0                          # m: mallas de una misma lampara
NSEG = 100


def segs_zonas(D):
    b = open(os.path.join(D, 'CURSO.DAT'), 'rb').read()
    assert b[:4] == b'CUR1'
    n, R = struct.unpack_from('<2I', b, 4); res = {}
    def regs(o, n):
        for i in range(n):
            p = o + R * i; z = b[p:p + 4].decode('latin-1').rstrip('\0')
            if z in ZONAS: res.setdefault(b[p + 4], z)
    regs(12, n); o = 12 + R * n
    if b[o:o + 4] == b'CURS':
        for k in range(struct.unpack_from('<I', b, o + 4)[0]):
            i, oo, nn = struct.unpack_from('<3I', b, o + 8 + 12 * k); regs(oo, nn)
    return res


def lum_tex(m, t, cache):
    if t not in cache:
        import vq
        try:
            w, h, fmt, lista, o, tam = m.tex[t]; n = ((fmt >> 16) & 255) + 1; b = m.d[m.blob + o:m.blob + o + tam]
            a = np.asarray(vq.decodifica(b, w, h, fmt & 255, n) if fmt & 0x100 else vq.decodifica16(b, w, h, fmt & 255))
            cache[t] = float(a[..., :3].mean())
        except Exception:
            cache[t] = 0.0
    return cache[t]


def s_ruta(R, c):
    """s (m) de la proyeccion de c en la ruta, su desvio a la derecha y la altura de la calzada alli"""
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


def lamparas(m, info=print):
    R = m.ruta; P = m.verts['p'].astype(np.float64); cache = {}; S = []
    for lista in (1, 2, 3):
        for k in range(m.listas[lista], m.listas[lista + 1]):
            ma = m.mallas[k]; v0, n, t = int(ma['v0']), int(ma['n']), int(ma['tex'])
            if n < 3 or t < 0: continue
            nd = int(ma['nodo'])
            if 0 <= nd < m.nn and (int(m.nodos[nd]['fl']) & sr.NODO_LEJ or m.nodos[nd]['cartel'] >= 0): continue
            v = P[v0:v0 + n]
            if np.ptp(v, 0).max() > TAM_MAX or lum_tex(m, t, cache) < LUM_MIN: continue
            c = v.mean(0); s, x, A = s_ruta(R, c)
            h = c[1] - A[5 + sr.NPERF // 2]
            if not (ALTO_MIN <= h <= ALTO_MAX) or x < -A[3] - LADO or x > A[4] + LADO: continue
            S.append(s)
    S = np.sort(np.array(S))
    if not len(S): return S
    g = np.split(S, np.nonzero(np.diff(S) > JUNTA)[0] + 1)
    L = np.array([q.mean() for q in g])
    d = np.diff(L)
    info('  %d mallas de lampara, %d lamparas%s' % (len(S), len(L), (', separacion mediana %.2f m (%.1f-%.1f)' % (np.median(d), d.min(), d.max())) if len(d) else ''))
    # tramos seguidos (huecos de mas de 40 m: otro tunel)
    if len(L):
        cortes = np.nonzero(d > 40)[0] if len(d) else []
        for a, b in zip(np.r_[0, np.array(cortes, int) + 1], np.r_[np.array(cortes, int), len(L) - 1]):
            dd = np.diff(L[a:b + 1])
            info('    s %.1f-%.1f: %d lamparas%s' % (L[a], L[b], b - a + 1, (', cada %.2f m' % np.median(dd)) if len(dd) else ''))
    return L


def escribe(sal, tablas):
    n = max(tablas) + 1 if tablas else 0
    cab = bytearray(b'LMP1' + struct.pack('<I', n)); datos = bytearray(); o0 = 8 + 8 * n
    for seg in range(n):
        L = tablas.get(seg, np.zeros(0))
        q = np.clip(np.round(L * 8), 0, 65535).astype('<u2')
        cab += struct.pack('<2I', o0 + len(datos), len(q)); datos += q.tobytes()
    open(sal, 'wb').write(bytes(cab + datos))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('datos'); ap.add_argument('salida'); ap.add_argument('--segs')
    a = ap.parse_args()
    Z = segs_zonas(a.datos)
    if a.segs: Z = {k: v for k, v in Z.items() if k in {int(x) for x in a.segs.split(',')}}
    tablas = {}
    for seg, z in sorted(Z.items()):
        nombre = 'SEG%02d.DAT' % seg
        if seg >= NSEG or not os.path.isfile(os.path.join(a.datos, nombre)): continue
        print('%s (%s)' % (nombre, z))
        L = lamparas(sr.lee_ord7(a.datos, nombre))
        if len(L): tablas[seg] = L
    os.makedirs(a.salida, exist_ok=True)
    escribe(os.path.join(a.salida, 'LAMPARAS.DAT'), tablas)
    print('LAMPARAS.DAT: %d etapas, %d lamparas, %d bytes' % (len(tablas), sum(len(t) for t in tablas.values()),
                                                            os.path.getsize(os.path.join(a.salida, 'LAMPARAS.DAT'))))


if __name__ == '__main__':
    main()
