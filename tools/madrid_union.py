"""madrid_union.py: BK902.DAT (dia) y BK903.DAT (noche), y su colision COLBK90.DAT: la union de MADRID DREAM con PALM en el curso
de OUTRUN (Rev 2.15.83). Un paso inferior bajo las Cuatro Torres: rampa entre muros, tunel en curva (el de la M-30) con la luz
que pasa de la de Madrid a la de la playa, y la salida a PALM. 1.240 m: como las uniones del original, lo que tarda en leerse
la etapa siguiente."""
import os
import numpy as np
import madrid_traza as mz


def traza(): return mz.Traza(mz.U_CURVAS, mz.U_ALTURA, mz.U_ANCHO, mz.U_LARGO, 0)


def union(D, sal, noche):
    import madrid as md, modelo
    t = traza(); e = md.Escena(md.Puerto(D), noche); md.propias(e); T0, T1 = mz.U_TUNEL; G = (.93, .95, .97)
    e.fijo = False
    if noche: e.lum = np.array([t.p(s, sg * (t.ancho(s) + 3))[[0, 2]] for s in range(4, T0, 32) for sg in (-1, 1)])
    for s0 in range(0, T0, 50): e.nodo(6); md.calzada(e, t, s0, min(T0, s0 + 50))
    e.fijo = True
    for i in range(20): a, b = (T0 + (T1 - T0) * q / 20 for q in (i, i + 1)); e.nodo(6); md.calzada(e, t, a, b, md.OSC * tinte((a + b) / 2, noche))
    md.tubo(e, t, T0, T1, lambda s: tinte(s, noche)); e.nodo(6); md.calzada(e, t, T1, t.largo, G); e.fijo = False
    for s0 in range(0, T0, 50):                                 # la rampa: muros de granito y barandilla
        e.nodo(7); s1 = min(T0, s0 + 50)
        for sg in (-1, 1):
            P, UV = [], []
            for s in md.rango(s0, s1, 8): x = sg * (t.ancho(s) + 2.1); y = t.p(s)[1]; P += [t.p(s, x), t.p(s, x) + [0, .2 - y, 0]]; UV += [(s / 6, 0), (s / 6, max(.05, -y / 6))]
            e.tira('granito', P, UV, (.84, .82, .78)); P, UV = [], []
            for s in md.rango(s0, s1, 8): P += [t.p(s, x := sg * (t.ancho(s) + 2.2)) * [1, 0, 1] + [0, y, 0] for y in (.1, 1.25)]; UV += [(s / 4, 0), (s / 4, 1)]
            e.tira((25, 96), P, UV, (.97, .97, .95))
        for sg in (-1, 1):
            for f0, f1, h0, h1, tx, m in ((2.2, 70, .14, .1, (30, 65), 8), (70, 190, .1, -1.5, (0, 4), 30)):
                P, UV = [], []
                for s in md.rango(s0, s1, 25):
                    for f, h in ((f0, h0), (f1, h1)): q = t.p(s, sg * (t.ancho(s) + f)); q[1] = h; P.append(q); UV.append((s / m, f / m))
                e.tira(tx, P, UV, (.95, .97, .99))
    a = t.ancho(T0) + 2.1
    for i in range(6):                                          # la plaza de encima, bajo las torres
        z = -T0 - i * 62
        for x in range(-190, 190, 76): e.nodo(8); e.tapa((30, 65), [(x, z), (x + 76, z), (x + 76, z - 62), (x, z - 62)], .12, 8)
    md.boca(e, t, T0, 1, a + .4); e.fijo = True; M = md.Marco(t.p(T0 - .3, 0, md.ALTO + .3), t.rumbo(T0)); e.nodo(8); e.cuadro('rotB', M.p(-3.6, 0, 0), M.p(3.6, 0, 0), 1.9, (0, 1, 0, .25), (1, 1, 1)); e.fijo = False
    sn = e.noche; e.noche = False                               # la otra boca es ya de PALM: de dia siempre
    md.boca(e, t, T1, -1); md.monte(e, t, T1 - 100, T1)
    for sg in (-1, 1): e.nodo(7); md.banda(e, t, (30, 65), T1, t.largo, lambda s: sg * (t.ancho(s) + 2.1), lambda s: sg * 60, -.04, -.04, lambda s, l: (s / 8, l * 6), paso=12); e.tira((25, 96), [t.p(s, sg * (t.ancho(s) + 2.05), h) for s in (T1, T1 + 12, t.largo) for h in (0, 1.05)], [(s / 4, h) for s in (T1, T1 + 12, t.largo) for h in (0, 1)], (.97, .97, .95))
    for s in (T0 + 260, T0 + 700): e.nodo(7); M = md.Marco(t.p(s, 0, 7.3), t.rumbo(s)); e.cuadro('rotB', M.p(-3.2, 0, 0), M.p(3.2, 0, 0), 1.6, (0, 1, 0, .25), (1, 1, 1))
    e.noche = sn; e.cierra(); m = modelo.Modelo(); m.mallas, m.verts, m.nv, m.texs, m.blob, m.nodos = e.mallas, e.verts, e.nv, e.texs, e.blob, e.nodos; m._comprimido = m._ajustadas = True
    m.ruta = md.ruta(t); fn = os.path.join(sal, 'BK%d.DAT' % (md.BK + 2 + noche)); m.escribe(fn); print('BK%d: %d tiras, %d vertices, %d nodos, %d KB' % (md.BK + 2 + noche, len(m.mallas), m.nv, len(m.nodos), os.path.getsize(fn) >> 10))


def tinte(s, noche):
    """la luz del tunel: calida (de noche, mas baja) y, en los ultimos 330 m, cada vez mas la del dia de la playa"""
    a = np.array([.80, .74, .66] if noche else [1.0, .95, .88]); f = np.clip((s - (mz.U_TUNEL[1] - 330)) / 330, 0, 1) ** 1.6; return a * (1 - f) + np.array([1.7, 1.78, 1.9]) * f


def todo(D, sal):
    import madrid as md
    for no in (0, 1): union(D, sal, no)
    md.colision(traza(), os.path.join(sal, 'COLBK90.DAT'), 0, 0, 1)
