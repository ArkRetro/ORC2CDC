"""Ecto-1 (Cadillac Miller-Meteor de 1959, Cazafantasmas, 1984) del kit de impresion del usuario a ORD7, en la ficha
de un Ferrari del Mod (por defecto la 11, el 512 BB). docs/ECTO1.md.

Uso: python3 -I tools/conv_ecto1.py <carpeta de los STL> <donante>/COCHE11.DAT <salida>/ --ferrari <datos>/COCHE05.DAT
         [--ficha 11] [--matricula BLOSTE-1] [--emblema-png <logo.png>] [--emblema generico|aro|ninguno]
Escribe <salida>/COCHEnn.DAT (menu y Salon) y COCHEnnL.DAT (carrera). Repetible byte a byte. Requiere numpy, scipy y
Pillow (el colapso de aristas es el de tools/stl_malla.py). El kit y el mapa de reflejo del Ferrari son material del
usuario: se leen al convertir y no van al repositorio.
"""
import argparse
import os
from pathlib import Path
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

import conv_coche
import conv_stl_coche as native
import stl_malla as sm
import ecto1_piezas as ep

MAX_TIRA = 256
KIT_ECTO = 128                      # demo/main.c: la caza (comun/ecto.c)
MIN_CAMARAS = 8
E = ep.ESCALA
BLANCO = 0xfff4f4f0                 # la pintura (ranura 0 de CEX2, los 8 colores de los dos juegos)
ROJO = 0xffc8101c                   # aletas y molduras
CROMO_FIJO = 0xff6c7076             # el cromo: tipo 2 sin ranura, casi todo reflejo
CROMO_ESP = 0xfff0f0f0
ROJO_ESP = 0xff909090
# triangulos de la mitad simetrica (pintura, rojo, cromo, lentes) y de las piezas sueltas (S): normal y ligero
# (Rev 2.15.35) la pintura de 835/570 a 745/515 (la cara de arriba de las aletas va en rejilla aparte) y las piezas
# sueltas de 590/360 a 670/450: lo que sobra, al equipo del techo
PRESUPUESTO = {'P': (735, 500), 'R': (40, 30), 'C': (285, 190), 'L': (30, 20), 'S': (670, 450)}
LENTE = (150, 14, 18)
CRISTAL_ESP = 0x56ffffff            # alfa 86: que se vea el interior (como el DeLorean de la ronda 12)
CRISTAL_FIJO = 0xff262626
MALLAS = (1095, 995)                # mallas como mucho: normal y ligero (cada union de tiras cuesta 2 vertices)


def K(x, y, z):
    """un punto del kit (unidades del kit, lado izquierdo) en los ejes del juego, en la mitad x >= 0"""
    return np.array([-(x - ep.CX) * E, (z - ep.SUELO) * E, -(y - ep.YC) * E])


# ------------------------------------------------------------------ cristales (media carroceria, x >= 0)
def _ajusta_lamina(P, eje, nu, nw):
    """ajuste por minimos cuadrados de P[:, eje] = f(u, w) (cuadratico; u, w: los otros dos ejes) en una rejilla de
    nu x nw sobre su caja: la superficie media de un marco de ventanilla. Devuelve la rejilla (nu, nw, 3)"""
    u, w = [k for k in range(3) if k != eje]
    def base(a, b):
        return np.column_stack((np.ones(np.size(a)), a, b, a * a, a * b, b * b))
    c, *_ = np.linalg.lstsq(base(P[:, u], P[:, w]), P[:, eje], rcond=None)
    m = .03                                 # 3 cm mas por cada lado: el borde queda tras el marco y la chapa
    gu = np.linspace(P[:, u].min() - m, P[:, u].max() + m, nu)
    gw = np.linspace(P[:, w].min() - m, P[:, w].max() + m, nw)
    A, B = np.meshgrid(gu, gw, indexing='ij')
    G = np.zeros((nu, nw, 3))
    G[..., u], G[..., w] = A, B
    G[..., eje] = (base(A.ravel(), B.ravel()) @ c).reshape(nu, nw)
    return G


def cristales(carpeta):
    """las laminas de cristal de la mitad x >= 0: [rejilla (n1, n2, 3)]. Las ventanillas, en la superficie media de su
    marco (el marco y la chapa quedan por fuera: el cristal solo se ve en el hueco); la luna, por secciones medidas en
    el kit (base sobre la rejilla del capo, cabecero y montante); la de la puerta trasera, en su marco."""
    L = []
    for nombre, n in (('frontwidiw', 3), ('midwindowtrim', 2), ('backwindowx2', 2), ('backwindow1x2', 5)):
        V, _ = ep.espejo_x(*sm.suelda(ep.lee(carpeta, nombre)))
        L.append(_ajusta_lamina(V, 0, 2, n))
    # la luna: columnas de la base (sobre la rejilla, z 189,3) al cabecero (z 219,3), del centro al montante
    base = [(0, 869.6), (14, 868.9), (24, 867.3), (34, 864.7), (44, 861.1), (54, 856.0), (60.5, 851.0), (63.5, 842.5)]
    cols = []
    for dx, y in base:
        t = dx / 63.5
        cols.append([K(ep.CX - dx, y, 189.4), K(ep.CX - dx * 0.86, 841.2 - 1.0 * t, 219.6 - 2.6 * t * t)])
    L.append(np.array(cols))
    # la de la puerta trasera, en la superficie media de su marco
    V, _ = sm.suelda(ep.lee(carpeta, 'backdoortrim'))
    V = V[V[:, 0] >= -1e-6]
    G = _ajusta_lamina(V, 2, 2, 2)
    G[..., 0] = np.where(G[..., 0] < 1e-3, 0.0, G[..., 0])
    G[0, :, 0] = 0.0
    L.append(G)
    return L


def _malla_rejilla(G):
    """(V, F) de una rejilla (n1, n2, 3)"""
    n1, n2 = G.shape[:2]
    V = G.reshape(-1, 3)
    F = []
    for i in range(n1 - 1):
        for j in range(n2 - 1):
            a, b, c, d = i * n2 + j, i * n2 + j + 1, (i + 1) * n2 + j + 1, (i + 1) * n2 + j
            F += [(a, b, c), (a, c, d)]
    return V, np.array(F)


# ------------------------------------------------------------------ lo que se ve y reduccion por pieza
def _visibles(piezas, tapas):
    """por pieza, en cuantas camaras del juego (tools/c/visible.c, las 245 de conv_stl_coche.camaras) gana algun pixel
    cada triangulo, con todas las piezas y lo que ademas tapa (cristales, ruedas). Las camaras son las de un coche de
    4,5 m: se encoge a 0,72."""
    import ctypes
    import nativo
    V, F = native.junta(piezas)
    Vt, Ft = native.junta(tapas)
    T = np.vstack([(V * 0.72 + (0, 0, -0.35))[F].reshape(-1, 9), (Vt * 0.72 + (0, 0, -0.35))[Ft].reshape(-1, 9)])
    T = np.ascontiguousarray(T, np.float32)
    op = np.ones(len(T), np.uint8); C = native.camaras()
    cuenta = np.zeros(len(T), np.int32); f = ctypes.POINTER(ctypes.c_float)
    nativo.lib('visible').visibles(T.ctypes.data_as(f), len(T), op.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)),
                                   C.ctypes.data_as(f), len(C), 1600, 1200, cuenta.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
    res, i = [], 0
    for _, Fp in piezas:
        res.append(cuenta[i:i + len(Fp)]); i += len(Fp)
    return res


GIRO = {'P': .5, 'R': .5}              # (ronda 3) coseno minimo del giro de una cara al reducir: la pintura sin pliegues
# GUIA_RENDER 1: normales de la referencia unida (radio, angulo maximo a la cara de salida), cosido de bordes y vueltas
# del reparto por la malla de salida
RADIO_N, ANGULO_N, COSIDO, VUELTAS_N = .035, 40.0, .03, 2
CAPO_LISO = None                       # la pieza con la normal de una superficie lisa ajustada (None: ninguna; antes 'hood')
REFLEJO_GAUSS = 8                      # (GUIA_RENDER 5) difuminado del reflejo de la pintura, de 256 (0: el nitido)
CAPO_PUNTOS = ((7, 11, 3), (6, 9, 2))  # puntos de la rejilla del capo (media, a lo ancho y a lo largo) y filas del labio
                                       # (Rev 2.15.36): normal y ligero
CAPO_REJILLA = 'hood'                  # (GUIA_RENDER 5) la pieza cuya cara de arriba se rehace en rejilla (ecto1_capo)
# (Rev 2.15.35, GUIA_RENDER 5) la cara de arriba de las aletas delanteras, tambien en rejilla (ecto1_capo.rejilla_franja):
# puntos a lo ancho y a lo largo (normal y ligero); empieza tras la ceja del faro y acaba antes de la curva del parabrisas
ALETA_REJILLA, ALETA_PUNTOS, ALETA_Z = 'frontwingleft', ((4, 12, 2), (3, 10, 2)), (None, -1.30)
# (Rev 2.15.36) la rejilla de la aleta desde el frente (antes desde z -2,36: la ceja quedaba como salia de reducir), con
# el frente de la ceja (2 filas) y sin el escalon de 7 cm de junto al capo (el canal queda de la pieza reducida)
ALETA_SALTO = .045


def _capo_rejilla(r, V, F, otras, dice, nx=7, nz=11, nl=0):
    """(GUIA_RENDER 5) la cara de arriba del capo, rejilla regular sobre el kit sin reducir (ecto1_capo); (Rev 2.15.36)
    con el labio de delante en la misma rejilla (nl filas mas, ecto1_capo.labio): la fila de delante es comun y no
    queda junta ni pliegue entre la cara de arriba y el labio. De la pieza reducida quedan solo los cantos de los lados
    ('hood:borde'): las paredes de los relieves del kit bajo la rejilla y el labio reducido se quitan (eran las
    esquirlas oscuras del frente). Devuelve la pieza de la rejilla"""
    import ecto1_capo as ec
    nombre, clase, P, N, Fn = r
    G = ec.rejilla(V, F, nx, nz)
    if G is None:
        dice('  capo en rejilla: no (sin cara de arriba)')
        return r
    Gf = ec.labio(V, F, G, nl) if nl else None
    if Gf is None:
        Pg, Fg = ec.malla(G)
        Ng = ec.normales_rejilla(G)
        resto = ec.quita_arriba(P, Fn, G)
    else:
        Ng = ec.normales_superficie(Gf, nl, simetria=True)
        Pg, Fg = ec.malla_orientada(Gf, Ng)
        resto = ec.quita_cubiertos(P, Fn, Gf, G[-1, :, 0].max() - .005)
    if len(resto):
        us = np.zeros(len(P), bool); us[resto.ravel()] = True
        nuevo = np.cumsum(us) - 1
        otras.append((nombre + ':borde', clase, P[us], N[us], nuevo[resto]))
    dice('  capo en rejilla %dx%d (+%d filas del labio): %d triangulos (antes %d en toda la pieza; quedan %d del borde)' % (
        G.shape[0], G.shape[1], nl, len(Fg), len(Fn), len(resto)))
    return (nombre, clase, Pg, Ng, Fg)


def _aleta_rejilla(r, V, F, otras, dice, nx, nz, nl=0):
    """(Rev 2.15.35) la cara de arriba de la aleta delantera en rejilla sobre el kit sin reducir; el resto (el costado,
    el canto de delante, la curva de detras) a otras como 'frontwingleft:borde'. (Rev 2.15.36) Desde el frente (la ceja
    del faro), sin el escalon de junto al capo (ALETA_SALTO) y con el frente de la ceja en la misma rejilla (nl filas,
    ecto1_capo.labio)"""
    import ecto1_capo as ec
    nombre, clase, P, N, Fn = r
    G = ec.rejilla_franja(V, F, nx, nz, z_ini=ALETA_Z[0], z_fin=ALETA_Z[1], salto=ALETA_SALTO)
    if G is None:
        dice('  aleta en rejilla: no')
        return r
    Gf = ec.labio(V, F, G, nl) if nl else None
    if Gf is None:
        Pg, Fg = ec.malla(G)
        Ng = ec.normales_franja(G)
        resto = ec.quita_arriba_franja(P, Fn, G, margen=0.0)
    else:
        Ng = ec.normales_superficie(Gf, nl)
        Pg, Fg = ec.malla_orientada(Gf, Ng)
        resto = ec.quita_arriba_franja(P, Fn, G, margen=0.0)
        resto = ec.quita_labio(P, resto, Gf[:, :nl + 1])
    if len(resto):
        us = np.zeros(len(P), bool); us[resto.ravel()] = True
        nuevo = np.cumsum(us) - 1
        otras.append((nombre + ':borde', clase, P[us], N[us], nuevo[resto]))
    dice('  aleta en rejilla %dx%d (+%d filas del frente): %d triangulos (antes %d en toda la pieza; quedan %d)' % (
        G.shape[0], G.shape[1], nl, len(Fg), len(Fn), len(resto)))
    return (nombre, clase, Pg, Ng, Fg)


def _reducida(nombre, clase, V, F, Fv, objetivo, plano_x, dice):
    origen = ep.muestras(V, F)
    Vr, Fr = sm.compacta(V, Fv)
    Vr, Fr = ep.reduce(Vr, Fr, objetivo, plano_x=plano_x, giro=GIRO.get(clase, .2) if isinstance(clase, str) else .2)
    Fn, pos, N0 = sm.normales(Vr, Fr, np.zeros(len(Fr), int), angulo=45.0)
    P = Vr[pos]
    N = ep.normales_transferidas(P, N0, origen, radio=.07 if clase == 'P' else .03)
    dice('  %-16s %-4s vistos %5d de %5d -> %4d (objetivo %d)' % (nombre, clase if isinstance(clase, str) else 'col', len(Fv), len(F), len(Fr), objetivo))
    return (nombre, clase, P, N, Fn), (Vr, Fr), origen


def carroceria(carpeta, ligero, dice=print):
    """(mitad, sueltas, (V, F), tapas): la mitad x >= 0 de lo simetrico y las piezas sueltas, cada una
    (nombre, clase, P, N, tris) con los vertices ya partidos por aristas vivas y las normales transferidas del kit; (V, F)
    de todo junto (las dos mitades) para sombras; tapas: los cristales y las ruedas de bulto"""
    sim, sue = [], []
    for nombre, (clase, lado, peso) in ep.SIMETRICAS.items():
        V, F = ep.solido(ep.lee(carpeta, nombre))
        if lado == 'I':
            V, F = ep.espejo_x(V, F)
        elif lado == 'M':
            V, F = sm.mitad(V, F)
        sim.append((nombre, clase, lado, peso, V, F))
    for nombre, (clase, peso) in ep.SUELTAS.items():
        V, F = ep.solido(ep.lee(carpeta, nombre))
        sue.append((nombre, clase, None, peso, V, F))
    tapas = [_malla_rejilla(G) for G in cristales(carpeta)]
    for z in (K(0, ep.EJE_DELANTE, 0)[2], K(0, ep.EJE_DETRAS, 0)[2]):
        tapas.append(native.cilindro(0.70, 0.90, ep.RADIO_RUEDA * E, z, ep.RADIO_RUEDA * E, 16))
    tapas += [ep.espejo_x(V, F) for V, F in tapas]
    piezas = [(V, F) for *_, V, F in sim] + [ep.espejo_x(V, F) for *_, V, F in sim] + [(V, F) for *_, V, F in sue]
    vis = _visibles(piezas, tapas)
    n = len(sim)
    # la piel de dentro de cada pieza (el kit es de piezas macizas con dos caras) solo se ve por rendijas, desde
    # pocas camaras; la de fuera, desde decenas: cuenta lo que se ve desde MIN_CAMARAS o mas (2 en el equipo del techo)
    vis = [np.maximum(vis[k], vis[n + k]) >= MIN_CAMARAS for k in range(n)] + [c >= 2 for c in vis[2 * n:]]
    # GUIA_RENDER 1: la superficie de referencia, TODAS las caras de pintura (y del rojo) del kit sin reducir, con las dos
    # mitades; y la de cada cromado (la suya, mas la de la chapa de debajo)
    def _dos(V, F, lado):
        o = ep.muestras(V, F, paso=.010)
        if lado in ('I', 'D'):
            o = tuple(np.concatenate((a, a * m)) for a, m in zip(o, ([-1.0, 1, 1], [-1.0, 1, 1], 1.0)))
        return o
    ref = [_dos(V, F, lado) for nombre, clase, lado, peso, V, F in sim if clase in ('P', 'R')]
    ref = tuple(np.concatenate([r[k] for r in ref]) for k in range(3))
    ref_c = {nombre: _dos(V, F, lado) for nombre, clase, lado, peso, V, F in sim + sue if clase == 'C'}
    pesos, datos = {}, []
    for (nombre, clase, lado, peso, V, F), m in zip(sim + sue, vis):
        Fv = F[m]
        if len(Fv) == 0:
            continue
        _, A = sm.normales_cara(V, Fv)
        s = peso * np.sqrt(len(Fv)) * A.sum() ** 0.3
        grupo = clase if lado is not None else 'S'
        pesos[grupo] = pesos.get(grupo, 0.0) + s
        datos.append((nombre, clase, lado, grupo, s, V, F, Fv))
    mitad, sueltas, todo = [], [], []
    for nombre, clase, lado, grupo, s, V, F, Fv in datos:
        objetivo = max(6, int(round(PRESUPUESTO[grupo][ligero] * s / pesos[grupo])))
        r, vf, _ = _reducida(nombre, clase, V, F, Fv, objetivo, lado == 'M', dice)
        if nombre == CAPO_REJILLA:
            r = _capo_rejilla(r, V, F, mitad, dice, *CAPO_PUNTOS[ligero])
        elif nombre == ALETA_REJILLA:
            r = _aleta_rejilla(r, V, F, mitad, dice, *ALETA_PUNTOS[ligero])
        (mitad if lado is not None else sueltas).append(r)
        todo.append(vf)
        if lado is not None:
            todo.append(ep.espejo_x(*vf))
    cose(mitad, dice=dice)
    normales_continuas(mitad, ref, ref_c)
    normales_continuas(sueltas, ref, ref_c)
    return mitad, sueltas, native.junta(todo), tapas


def _soldados(P, tol=1e-5):
    """indice de posicion unica de cada esquina (las esquinas partidas por aristas vivas comparten posicion)"""
    _, u = np.unique(np.round(P / tol).astype(np.int64), axis=0, return_inverse=True)
    return u.ravel()


def _bordes(P, Fn):
    """las aristas de borde (de una sola cara) de una pieza, en indices de esquina (una esquina representante por
    posicion)"""
    u = _soldados(P)
    rep = np.zeros(u.max() + 1, int); rep[u] = np.arange(len(u))
    E = np.concatenate([Fn[:, [0, 1]], Fn[:, [1, 2]], Fn[:, [2, 0]]])
    E = np.sort(u[E], axis=1)
    E, n = np.unique(E, axis=0, return_counts=True)
    return rep[E[n == 1]], u


def cose(piezas, radio=COSIDO, dice=print):
    """(GUIA_RENDER 1, punto 4) cada pieza de pintura (y del rojo) se reduce por separado con los bordes sujetos, asi
    que dos piezas contiguas no comparten vertices y por la junta se veia el casco. Aqui se cosen: los vertices de
    borde de una pieza a menos de `radio` de un borde de otra se llevan a ese borde (primero los pares de vertices
    mas cercanos el uno del otro, a su punto medio; luego cada vertice suelto, a su proyeccion en la arista de borde
    mas cercana de la otra pieza). Los del plano de simetria siguen en x = 0."""
    from scipy.spatial import cKDTree
    idx = [k for k, p in enumerate(piezas) if p[1] in ('P', 'R')]
    datos = []
    for k in idx:
        _, _, P, _, Fn = piezas[k]
        E, u = _bordes(P, Fn)
        datos.append((k, P.copy(), E, u))
    # vertices de borde: (pieza, esquina representante)
    vb = [(j, c) for j, (k, P, E, u) in enumerate(datos) for c in np.unique(E)]
    pid = np.array([j for j, _ in vb]); cid = np.array([c for _, c in vb])
    X = np.array([datos[j][1][c] for j, c in vb])
    en0 = np.abs(X[:, 0]) < 1e-6
    hecho = np.zeros(len(X), bool)
    # 1) pares mutuos a menos de la mitad del radio: al punto medio
    t = cKDTree(X)
    vecinos = t.query_ball_point(X, radio * .5)
    mejor = np.full(len(X), -1)
    for i, g in enumerate(vecinos):
        g = [j for j in g if pid[j] != pid[i]]
        if g:
            mejor[i] = min(g, key=lambda j: np.sum((X[j] - X[i]) ** 2))
    n_par = 0
    for i in range(len(X)):
        j = mejor[i]
        if j > i and mejor[j] == i:
            m = (X[i] + X[j]) / 2
            if en0[i] or en0[j]:
                m[0] = 0.0
            X[i] = X[j] = m; hecho[i] = hecho[j] = True; n_par += 1
    # 2) los sueltos: a la arista de borde mas cercana de otra pieza (dos vueltas)
    pos = {(j, c): i for i, (j, c) in enumerate(vb)}
    segs = []
    for j, (k, P, E, u) in enumerate(datos):
        for a, b in E:
            ia, ib = pos[(j, a)], pos[(j, b)]
            if en0[ia] and en0[ib]:
                continue                                # (el corte del plano de simetria no es una junta)
            segs.append((j, ia, ib))
    segs = np.array(segs)
    n_proy = 0
    for vuelta in range(2):
        A, B = X[segs[:, 1]], X[segs[:, 2]]
        M = (A + B) / 2
        L = np.linalg.norm(B - A, axis=1)
        ts = cKDTree(M)
        for i in np.flatnonzero(~hecho):
            cand = ts.query_ball_point(X[i], radio + L.max() / 2)
            best, bq = radio, None
            for s in cand:
                if segs[s, 0] == pid[i]:
                    continue
                a, b = X[segs[s, 1]], X[segs[s, 2]]
                d = b - a; l2 = d @ d
                f = 0.0 if l2 < 1e-12 else np.clip((X[i] - a) @ d / l2, 0, 1)
                q = a + d * f
                dist = np.linalg.norm(q - X[i])
                if dist < best:
                    best, bq = dist, q
            if bq is not None:
                X[i] = bq
                if en0[i]:
                    X[i, 0] = 0.0
                if vuelta == 1:
                    hecho[i] = True
                n_proy += vuelta == 0
    # a las piezas: todas las esquinas de cada posicion movida
    mov = []
    for j, (k, P, E, u) in enumerate(datos):
        sel = pid == j
        d = np.zeros((u.max() + 1, 3))
        d[u[cid[sel]]] = X[sel] - P[cid[sel]]
        mov.append(np.linalg.norm(d, axis=1).max() if len(d) else 0)
        n_, c_, _, N_, Fn_ = piezas[k]
        piezas[k] = (n_, c_, P + d[u], N_, Fn_)
    dice('cosido: %d vertices de borde, %d pares al punto medio, %d proyectados; movimiento maximo %.1f cm' % (
        len(X), n_par, n_proy, 100 * max(mov)))


def normales_continuas(piezas, ref, ref_c, radio=RADIO_N, angulo=ANGULO_N, vueltas=VUELTAS_N):
    """(GUIA_RENDER 1, puntos 2 y 3; 2: cromados) normales independientes de la topologia: la de cada vertice de salida
    es la media, ponderada por area, de las normales de la superficie de referencia (todas las caras de pintura y del
    rojo del kit sin reducir, las dos mitades: `ref`, muestras de ep.muestras) a menos de `radio`, contando solo las que
    estan a menos de `angulo` grados de la normal de las caras de salida del vertice (asi se conservan las aristas de
    verdad: nervios, hombro, aletas). Las caras de la pieza de al lado cuentan igual: las bandas del reflejo cruzan la
    junta. Los cromados, igual, con su propia malla del kit mas la chapa de debajo: las molduras pequenas reflejan como
    el panel que pisan. Los vertices del mismo sitio acaban con la misma normal; los del plano de simetria, sin x."""
    from scipy.spatial import cKDTree
    arbol = cKDTree(ref[0])
    cu = np.cos(np.radians(angulo))
    for k, (nombre, clase, P, Nv, Fn) in enumerate(piezas):
        if clase not in ('P', 'R', 'C'):
            continue
        if clase == 'C':
            rc = ref_c[nombre]
            Po, No, Wo = (np.concatenate((rc[i], ref[i])) for i in range(3))
            t = cKDTree(Po)
        else:
            (Po, No, Wo), t = ref, arbol
        # la normal propia: la de las caras de salida de cada esquina (media por area)
        Nc = np.cross(P[Fn[:, 1]] - P[Fn[:, 0]], P[Fn[:, 2]] - P[Fn[:, 0]])
        N0 = np.zeros_like(P)
        for c in range(3):
            np.add.at(N0, Fn[:, c], Nc)
        l = np.linalg.norm(N0, axis=1)
        N0 = np.where(l[:, None] > 1e-12, N0 / np.maximum(l, 1e-12)[:, None], Nv)
        if np.einsum('ij,ij->', N0, Nv) < 0:
            N0 = -N0
        N = N0.copy(); asignada = np.zeros(len(P), bool)
        for r in (radio, radio * 2):           # (sin muestras a `radio`: al doble)
            falta = np.flatnonzero(~asignada)
            if not len(falta):
                break
            for i, vec in zip(falta, t.query_ball_point(P[falta], r)):
                if not vec:
                    continue
                vec = np.asarray(vec)
                ok = No[vec] @ N0[i] >= cu
                if not ok.any():
                    continue
                v = vec[ok]
                dist = np.linalg.norm(Po[v] - P[i], axis=1)
                n = (No[v] * (Wo[v] * np.clip(1 - dist / r, .05, 1))[:, None]).sum(0)
                ln = np.linalg.norm(n)
                if ln > 1e-9:
                    N[i] = n / ln; asignada[i] = True
        piezas[k] = (nombre, clase, P, N, Fn)
    # los vertices del mismo sitio (de piezas distintas, tras el cosido), con la misma normal si no es una arista viva
    sel = [k for k, p in enumerate(piezas) if p[1] in ('P', 'R', 'C')]
    if not sel:
        return
    P = np.concatenate([piezas[k][2] for k in sel]); N = np.concatenate([piezas[k][3] for k in sel])
    cortes = np.cumsum([0] + [len(piezas[k][2]) for k in sel])
    # el reparto en la malla de salida: cada normal con las de sus vecinas por arista (de su pieza) y las del mismo sitio
    # (de la pieza de al lado, tras el cosido), a menos de `angulo`. Los triangulos de la pintura miden 20-40 cm: la
    # muestra de 3,5 cm de un vertice recoge el detalle local del kit y no la curva del panel que cubre
    vec = [set(g) for g in cKDTree(P).query_ball_point(P, 2e-3)]
    for k, a in zip(sel, cortes):
        for t in piezas[k][4]:
            for u, w in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                vec[a + u].add(a + w); vec[a + w].add(a + u)
    for _ in range(vueltas):
        Nn = N.copy()
        for i, g in enumerate(vec):
            g = [j for j in g if N[j] @ N[i] >= cu]
            n = N[i] * 2.0 + N[g].sum(0); Nn[i] = n / max(np.linalg.norm(n), 1e-9)
        N = Nn
    # el capo (ronda 3, "el capo parece abollado"): 60-90 triangulos para 3 m2 no siguen sus ondas; lo que mira arriba
    # lleva la normal de una superficie lisa ajustada (cuadratica en x y z, simetrica). En la junta, la soldadura de
    # abajo la promedia con la de la aleta o la rejilla del mismo sitio: sigue continua
    for k, a_, b_ in zip(sel, cortes, cortes[1:]):
        if piezas[k][0] != CAPO_LISO:
            continue
        aj = np.arange(a_, b_)[N[a_:b_, 1] > .80]
        if len(aj) < 12:
            continue
        x, y, z = P[aj].T
        A = np.column_stack((np.ones(len(aj)), x * x, z, z * z, x * x * z))
        c, *_ = np.linalg.lstsq(A, y, rcond=None)
        sel_ = np.arange(a_, b_)[N[a_:b_, 1] > .35]
        x, y, z = P[sel_].T
        gx = 2 * c[1] * x + 2 * c[4] * x * z; gz = c[2] + 2 * c[3] * z + c[4] * x * x
        n = np.column_stack((-gx, np.ones(len(sel_)), -gz)); N[sel_] = n / np.linalg.norm(n, axis=1, keepdims=True)
    Nn = N.copy()
    for i, g in enumerate(cKDTree(P).query_ball_point(P, 2e-3)):
        if len(g) > 1:
            g = [j for j in g if N[j] @ N[i] >= cu]
            n = N[g].sum(0); Nn[i] = n / max(np.linalg.norm(n), 1e-9)
    en0 = np.abs(P[:, 0]) < 1e-6
    Nn[en0, 0] = 0.0; Nn[en0] /= np.maximum(np.linalg.norm(Nn[en0], axis=1, keepdims=True), 1e-9)
    for k, a, b in zip(sel, cortes, cortes[1:]):
        n_, c_, P_, _, Fn_ = piezas[k]
        piezas[k] = (n_, c_, P_, Nn[a:b], Fn_)


def iguala_luz(model, pz, radio=2e-3, angulo=ANGULO_N):
    """(GUIA_RENDER 1, punto 3) tras la oclusion horneada (delorean_luz.hornea), los vertices de chapa del mismo sitio
    (los de una junta cosida: piezas distintas) llevan la misma luz y el mismo especular: la luz no salta en la junta"""
    from scipy.spatial import cKDTree
    sel = [m for m in model.mallas if m['esp'] is not None and m['vd'] is not None and m['lista'] == 0 and m['kit'] is None
           and (m['esp'][1] == 0 or m['esp'][2] == ROJO) and (m['nodo'] >> 8) in (0, P_PUERTA)]
    if not sel:
        return
    P, N, L, C = [], [], [], []
    for m in sel:
        v = m['v']; Q = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
        if (m['nodo'] >> 8):
            Q = Q + pz[m['nodo'] >> 8, :3]
        vd = np.asarray(m['vd'], np.uint32)
        n = -np.column_stack([((vd >> s_) & 255).astype(np.uint8).view(np.int8) for s_ in (0, 8, 16)]) / 127.
        P.append(Q); N.append(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9))
        L.append(((vd >> 24) & 255).astype(float)); C.append(v['c'].astype(np.uint32))
    cortes = np.cumsum([0] + [len(p) for p in P])
    P, N, L, C = (np.concatenate(x) for x in (P, N, L, C))
    cu = np.cos(np.radians(angulo))
    Ln, Cn = L.copy(), C.copy()
    rgb = np.column_stack([(C >> s_) & 255 for s_ in (16, 8, 0)]).astype(float)
    for i, g in enumerate(cKDTree(P).query_ball_point(P, radio)):
        if len(g) > 1:
            g = [j for j in g if N[j] @ N[i] >= cu]
            Ln[i] = L[g].mean()
            c = np.rint(rgb[g].mean(0)).astype(np.uint32)
            Cn[i] = (C[i] & 0xff000000) | (c[0] << 16) | (c[1] << 8) | c[2]
    for m, a, b in zip(sel, cortes, cortes[1:]):
        vd = np.asarray(m['vd'], np.uint32)
        m['vd'] = (vd & 0xffffff) | (np.clip(np.rint(Ln[a:b]), 0, 255).astype(np.uint32) << 24)
        m['v']['c'] = Cn[a:b]


def _liso(Ns, rgb):
    luz = np.clip(.62 + .38 * (Ns @ native.LUZ), .25, 1)
    c = np.clip(np.rint(luz[:, None] * np.asarray(rgb, float)), 0, 255).astype(np.uint32)
    return 0xff000000 | (c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2]


# (Rev 2.15.36, "no estas abriendo la puerta correcta: es la de atras") la puerta que abre la caza es la de ATRAS derecha
# (la central del kit, entre la delantera del emblema y el paso de rueda trasero): sus piezas van en la pieza 2 de ANI1,
# relativas a un pivote en su canto de detras (bisagra(); desde la Rev 2.15.37 ya no gira: es el origen de la traslacion).
# La delantera derecha se queda fija en la carroceria con su emblema. Antes: frontdoorleft, frontdoorred, frontdoortrim,
# frontwidiw y handle
PUERTA = ('middoorleft', 'middoorred', 'middoortrim', 'midwindowtrim')
P_ARMA, P_PUERTA, P_COPILOTO = 1, 2, 3   # (Rev 2.15.37: el arma, en la pieza 1, libre sin KIT_VOLANTE)
LAMINA_PUERTA = 1                       # la lamina de cristal de la puerta (cristales(): la de midwindowtrim)
# m que la demo lleva atras a la copiloto en la caza (demo/main.c ECTO_COPILOTO_DZ): de su plaza de delante a la de atras,
# junto a la puerta de la caza, por cuyo hueco sale su asiento (pieza 3)
COPILOTO_DZ = .87
# (Rev 2.15.37, "la puerta de atras se desliza hacia atras, no tiene bisagras, es corredera") la puerta sale PUERTA_FUERA m
# y luego se desliza PUERTA_ATRAS m hacia atras por fuera del costado (demo/main.c ECTO_PUERTA_FUERA y ECTO_PUERTA_ATRAS;
# los dos tramos, comun/ecto.h ECTO_PUERTA_U1). Lo que sale lo piden la aleta de atras (a la altura del alfeizar, 18 cm
# mas ancha que la base de la ventana de la puerta), la escalera (6 cm sobre la chapa) y la manguera gris (10 cm):
# tools/ecto1_flotantes.py atraviesa lo comprueba en todo el recorrido. En el de carrera, la puerta por debajo de la
# ventana no pasa hacia dentro de PUERTA_X_DENTRO (sus tapas de los cantos, que con la puerta cerrada van en el marco)
PUERTA_FUERA, PUERTA_ATRAS = .245, 1.22
PUERTA_X_DENTRO, PUERTA_Y_VENTANA = .95, .89


def bisagra(carpeta):
    """el pivote de la puerta de atras derecha: su canto de detras, por fuera, a media altura (medido en el kit). (Rev
    2.15.37) la puerta ya no gira: solo es el origen de sus vertices y de la traslacion de la demo"""
    V, _ = ep.espejo_x(*ep.solido(ep.lee(carpeta, 'middoorleft')))
    zb = V[:, 2].max()
    canto = V[V[:, 2] > zb - .03]
    return np.array([canto[:, 0].max(), (V[:, 1].min() + V[:, 1].max()) / 2, zb])


def emite(model, piezas, env, lados=(1.0,), puerta=None, env_c=None, recorta=False):
    """las piezas reducidas en el modelo (lados = (1, -1): las dos mitades de lo simetrico). puerta: el pivote de la
    puerta de la caza (la de atras derecha); sus piezas, en el lado derecho, van en la pieza 2 (relativas al pivote).
    recorta: (Rev 2.15.37, el de carrera) la puerta, por debajo de la ventana, no pasa de PUERTA_X_DENTRO hacia dentro"""
    for nombre, clase, P, N, Fn in piezas:
        for strip in sm.tiras(Fn, maximo=MAX_TIRA):
            for s in lados:
                Ps, Ns = P[strip] * [s, 1, 1], N[strip] * [s, 1, 1]
                kw = {}
                if puerta is not None and s > 0 and nombre in PUERTA:
                    if recorta:
                        Ps = Ps.copy(); b_ = Ps[:, 1] < PUERTA_Y_VENTANA
                        Ps[b_, 0] = np.maximum(Ps[b_, 0], PUERTA_X_DENTRO)
                    Ps = Ps - puerta; kw = dict(pieza=P_PUERTA)
                if clase == 'P':
                    model.malla(0, env, Ps, 0xffffffff, esp=(2, 0, 0), N=Ns, **kw)
                elif clase == 'R':
                    model.malla(0, env, Ps, ROJO_ESP, esp=(2, -1, ROJO), N=Ns, **kw)
                elif clase == 'C':
                    model.malla(0, env if env_c is None else env_c, Ps, CROMO_ESP, esp=(2, -1, CROMO_FIJO), N=Ns, **kw)
                elif clase == 'L':
                    model.malla(0, -1, Ps, _liso(Ns, LENTE), **kw)
                else:
                    model.malla(0, -1, Ps, _liso(Ns, clase), **kw)


def emite_cristales(model, tex, laminas, puerta=None):
    """los cristales translucidos con reflejo (CEX2 tipo 2 sin ranura, lista translucida), las dos mitades; el de la
    puerta de la caza (LAMINA_PUERTA), con ella"""
    for k, G in enumerate(laminas):
        n1, n2 = G.shape[:2]
        d1 = np.gradient(G, axis=0) if n1 > 1 else np.zeros_like(G)
        d2 = np.gradient(G, axis=1) if n2 > 1 else np.zeros_like(G)
        N = np.cross(d1, d2); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
        centro = np.array([0, 1.0, G[..., 2].mean()])
        if ((G - centro) * N).sum() < 0:
            N = -N
        for i in range(n1 - 1):
            P = np.stack((G[i], G[i + 1]), 1).reshape(-1, 3)
            Nn = np.stack((N[i], N[i + 1]), 1).reshape(-1, 3)
            for s in (1.0, -1.0):
                if puerta is not None and k == LAMINA_PUERTA and s > 0:
                    model.malla(2, tex, P - puerta, CRISTAL_ESP, esp=(2, -1, CRISTAL_FIJO), N=Nn, pieza=P_PUERTA)
                else:
                    model.malla(2, tex, P * [s, 1, 1], CRISTAL_ESP, esp=(2, -1, CRISTAL_FIJO), N=Nn * [s, 1, 1])


def corredera(model, piv):
    """(Rev 2.15.37) lo que lleva la puerta corredera en el de carrera: su forro de dentro (la cara que se ve con la puerta
    fuera: gris oscuro, mas claro arriba), y el brazo de abajo, del canto de delante al carril (un brazo oscuro bajo la
    puerta, por debajo de la escalera) y el carril en el estribo, de delante del hueco hasta donde llega el brazo con la
    puerta abierta: el brazo va siempre metido en el carril (nada flotante en todo el recorrido)"""
    import ecto1_extras as ex
    kw = dict(pieza=P_PUERTA)
    x, y0, y1, z0, z1 = PUERTA_X_DENTRO + .005, .27, PUERTA_Y_VENTANA - .03, .18, 1.34
    P = np.array([(x, y0, z0), (x, y1, z0), (x, y0, z1), (x, y1, z1)]) - piv
    c = [native._rgb((62, 64, 70), f) for f in (.7, 1.25, .7, 1.25)]
    model.malla(0, -1, P, np.array(c, np.uint32), **kw)
    ya, yb, za, zb = .226, .263, .30, .36           # (arriba, 1 cm dentro del canto de abajo de la puerta; la escalera empieza en .274)
    xa = .995 - PUERTA_FUERA
    Q = lambda x0, x1, y0, y1, z0, z1: (x0 - piv[0], x1 - piv[0], y0 - piv[1], y1 - piv[1], z0 - piv[2], z1 - piv[2])
    ex._caja(model, *Q(xa, 1.0, ya, yb, za, zb), (34, 35, 38), 'xXYzZ', anillo=True, **kw)
    ex._caja(model, .985, 1.045, ya - .004, .258, za - .02, zb + PUERTA_ATRAS + .02, (30, 31, 34), 'xXYzZ', anillo=True)


HABITACULO_Y1 = 1.30                    # (Rev 2.15.41) m: el techo de la caja del habitaculo (por debajo del techo)
MINIMO_CASCARA = (3, 16)                # (Rev 2.15.41) pixeles de 8 mm: lo menor que se rellena en la cascara (normal, ligero)
MINIMO_SIN_CRISTAL = (3, 60)            # (la pasada sin cristales; en el de carrera, solo las de 38 cm2 o mas)
MAXIMO_CASCARA = 160                    # y lo mayor (1 dm2): mas grande no es una rendija (una ventana)
RELLENO_ALFA = 0xfe000000               # (Rev 2.15.41) el alfa de los rellenos (lista opaca: no se usa; es su marca)


def _triangulos_modelo(model, pz, ids=False, interior=None, sin_cristal=False):
    """las caras del modelo en construccion como las ve tools/delorean_huecos.py (sin la pieza 13 ni lo aditivo); con
    ids, tambien la malla de cada triangulo. interior: (Rev 2.15.41) la caja (x, y0, y1, z0, z1) del habitaculo: sin
    los triangulos de dentro ni el forro del casco (la cascara: lo que tapa el interior desde fuera); sin_cristal: y
    sin los cristales (las rendijas junto a una ventana, por las que se ve el habitaculo y la ventana del otro lado)"""
    T, I = [], []
    for k, m in enumerate(model.mallas):
        p = m['nodo'] >> 8
        if p in (13, P_COPILOTO, P_ARMA) or len(m['v']) < 3 or (m['tex'] >= 0 and model.tex[m['tex']][2] & 0x400):
            continue
        if interior is not None and (m.get('interior') or (sin_cristal and m['lista'] == 2)):
            continue
        v = m['v']
        P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
        if 0 < p < 12:
            P = P + pz[p, :3]
        t = np.stack((P[:-2], P[1:-1], P[2:]), axis=1)
        i = np.full(len(P) - 2, k)
        if interior is not None:
            x_, y0, y1, z0, z1 = interior
            c = t.mean(1)
            fuera = m.get('relleno', False) | ~((np.abs(c[:, 0]) < x_) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1))
            t, i = t[fuera], i[fuera]
        T.append(t)
        I.append(i)
    return (np.concatenate(T), np.concatenate(I)) if ids else np.concatenate(T)


def rellena(model, pz, Q, env, hondo=.03, margen=.03):
    """(Rev 2.15.41) los rellenos de las rendijas que quedan (tools/ecto1_huecos.parches): cada cuadrilatero, con el
    MATERIAL de la chapa que rodea la rendija (la cara mas cercana al frente que la rodea, en la vista del parche): la
    pintura (con su reflejo y la normal hacia la vista), el rojo o el cromo de las molduras, o el color liso de lo demas.
    Antes eran negros (0x0b0b0c) y desde fuera se veian como agujeros. Nunca el cristal (opacos: con el de la ventana
    al lado, el marco). Con el alfa RELLENO_ALFA en el color (la marca de tools/ecto1_flotantes.py: estan por dentro
    de la chapa, detras de la rendija, como los parches de antes). Devuelve [(centro, material)]"""
    T, I = _triangulos_modelo(model, pz, ids=True)
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    T, I = T[a > 1e-9], I[a > 1e-9]
    hechos = []
    for q in Q:
        q = np.asarray(q, float)
        r, u = q[1] - q[0], q[3] - q[0]
        d = np.cross(r, u); d /= np.linalg.norm(d)
        r /= np.linalg.norm(r); u /= np.linalg.norm(u)
        xr, xu, xd = T @ r, T @ u, T @ d
        lo = np.array([(q @ r).min(), (q @ u).min()]) - margen
        hi = np.array([(q @ r).max(), (q @ u).max()]) + margen
        sel = (xr.max(1) >= lo[0]) & (xr.min(1) <= hi[0]) & (xu.max(1) >= lo[1]) & (xu.min(1) <= hi[1])
        sup = (q @ d).mean() + hondo                    # la superficie que rodea la rendija
        zc = xd.mean(1)

        sel &= np.abs(zc - sup) < .06
        cand = [k for k in I[sel] if not model.mallas[k].get('relleno') and model.mallas[k]['lista'] != 2]
        if cand:
            k = max(set(cand), key=cand.count)          # la malla que mas rodea
            m = model.mallas[k]
        else:
            m = None
        kw = dict(N=[tuple(d)] * 4)
        if m is not None and m['esp'] is not None and m['kit'] is None:
            native._cuad(model, 0, m['tex'], q, RELLENO_ALFA | (int(m['v']['c'][0]) & 0xffffff), esp=m['esp'], **kw)
            mat = 'pintura' if m['esp'][1] == 0 else 'molduras %06x' % (m['esp'][2] & 0xffffff)
        elif m is not None:
            c = int(np.median(m['v']['c'].astype(np.int64)))
            native._cuad(model, 0, -1, q, RELLENO_ALFA | (c & 0xffffff))
            mat = 'color %06x' % (c & 0xffffff)
        else:
            native._cuad(model, 0, env, q, RELLENO_ALFA | 0xffffff, esp=(2, 0, 0), **kw)
            mat = 'pintura (sin vecinos)'
        model.mallas[-1]['relleno'] = True
        hechos.append((q.mean(0), '%s, %.0f x %.0f cm' % (mat, 100 * np.linalg.norm(q[1] - q[0]), 100 * np.linalg.norm(q[3] - q[0]))))
    return hechos


def export(carpeta, donor, ligero, ferrari, matricula='BLOSTE-1', emblema=None, escala_menu=1.0, caza=True, brillo=1.0, dice=print):
    import delorean_carroceria as carroceria_d
    import delorean_luz
    import delorean_luces
    import conv_delorean as cd
    import ecto1_extras as ex
    import ecto1_cabina as cab
    model = native.Sal()
    # (GUIA_RENDER 5, punto 3) la pintura con el reflejo del Daytona difuminado (gaussiana de REFLEJO_GAUSS / 256): un
    # blanco de 1959, no un espejo. Los cromos y los cristales, con el nitido
    carroceria_d.DIFUMINADO['ecto'] = REFLEJO_GAUSS
    carroceria_d.REFLEJO_VARIANTE = 'ecto' if REFLEJO_GAUSS else 'nitido'
    env, _, nitido = carroceria_d.mapa_ferrari(model, ferrari)
    tex_cristal = carroceria_d.mapa_cristal(model, nitido)
    luz = ex.textura_halo(model)                               # (ronda 3) todas las luces aditivas, con el disco difuminado
    mitad, sueltas, (bv, bf), tapas = carroceria(carpeta, ligero, dice)
    piv_puerta = bisagra(carpeta) if caza else None
    emite(model, mitad, env, (1.0, -1.0), piv_puerta, env_c=nitido, recorta=bool(ligero))
    emite(model, sueltas, env, env_c=nitido)
    laminas = cristales(carpeta)
    emite_cristales(model, tex_cristal, laminas, piv_puerta)
    # ruedas: una sola rueda en el kit, en los cuatro ejes (ANI1: 8 y 9 delante, 10 y 11 detras; 4..7 sus bujes)
    pivots = np.zeros_like(donor['pz'])
    if caza:
        pivots[P_PUERTA, :3] = piv_puerta
    radio, ancho, xr = ep.RADIO_RUEDA * E, .202, .800
    ejes, ruedas = [], []
    tex_rueda = ex.textura_rueda(model)
    for k, (s, yk_) in enumerate(((-1, ep.EJE_DELANTE), (1, ep.EJE_DELANTE), (-1, ep.EJE_DETRAS), (1, ep.EJE_DETRAS))):
        c = np.array([s * xr, radio, ex.zk(yk_)])
        pivots[8 + k, :3] = pivots[4 + k, :3] = c
        ejes.append(tuple(c)); ruedas.append((*c, radio, ancho / 2))
        ex.rueda(model, tex_rueda, 8 + k, s, radio, ancho, (10 if k < 2 else 8) if ligero else 12,     # (Rev 2.15.36: 14 -> 12 en el normal)
                 disco=False)                       # (Rev 2.15.41: sin el disco de dentro, que no se ve)
    ex.forros(model, ejes, radio, lados=6 if ligero else 8)   # (Rev 2.15.36: 8 -> 6 en el ligero; por dentro del paso de rueda)
    ex.bajos(model, ex.zk(978.0), ex.zk(508.0), ejes, radio)
    ex.rejilla(model, ex.textura_rejilla(model))
    ex.faros(model, ex.textura_faro(model), luz, 6 if ligero else 8)
    # (Rev 2.15.36) los antiniebla: el brillo de noche solo en el de carrera (el normal solo se ve en el menu y el Salon,
    # de dia); el aro cromado solo en el normal (en carrera no se distingue)
    ex.antiniebla(model, luz, nitido, 6 if ligero else 8, carcasa=not ligero, brillo=bool(ligero))
    ex.pilotos(model, luz)
    ex.barras(model, luz, ligero)
    ex.balizas(model, luz, 5 if ligero else 6, 2 if ligero else 3)   # (Rev 2.15.36: los halos del ligero, 2 planos)
    ex.emblemas(model, emblema)                     # (Rev 2.15.36) la puerta delantera ya no abre: el emblema, fijo
    ex.matriculas(model, matricula)
    ex.escalera(model, ligero)
    ex.mangueras(model, ligero)
    ex.alma_baca(model)
    ex.alma_equipo(model)
    ex.casco(model, bv, cab.Z_MAMP - .02, ex.zk(552.0), cab.Y_ALF, .62 if not ligero else .95, env=env)   # (Rev 2.15.36: .48 / .74; 2.15.35: .42 / .55)
    ex.bandejas(model)
    # (Rev 2.15.35) sin el zocalo de tub6: los tubos rojos van sobre su caja (tub4) y el mastil (tub2); el zocalo era una
    # columna de 46 cm entre ellos y la plataforma (las rendijas que deja, con parches)
    ex.pedestales(model, carpeta, ('baggage7', 'baggage8'), ex.yk(240.5))     # (tub1a ya apoya: ep.ASIENTA)
    baliza = ex.baliza_trasera(model, carpeta, 6 if ligero else 8)
    ex.soportes(model, carpeta, 'baggage6')         # (Rev 2.15.36) el deposito amarillo, sobre el techo
    cab.fuera(model, carpeta, ligero)
    if caza:
        ex.sirena(model, luz, baliza)
        if ligero:                          # el asiento de la caza (pieza 3) y el arma (pieza 1): solo en carrera
            ex.asiento_caza(model, pivots, P_COPILOTO, cab.ASIENTO, COPILOTO_DZ, cab.Y_SUELO, P_ARMA)
            corredera(model, piv_puerta)        # (Rev 2.15.37) el forro, el brazo y el carril de la puerta corredera
    if ligero:                              # (Rev 2.15.36) la vista 1, camara de capo: solo el capo (pieza 13)
        cab.capo_vista(model, carpeta, env)
    e_ = 1.0 if ligero else escala_menu
    if e_ != 1.0:
        # el modelo normal solo se ve en la seleccion y en el Salon, encuadrados para un Ferrari de 4,5 m: el coche, de
        # 6,3 m, se salia del cuadro y tapaba los rotulos. Se ensena a escala (el de carrera, a tamano real).
        for m in model.mallas:
            for k in 'xyz':
                m['v'][k] *= e_
        pivots[:, :3] *= e_
        bv = bv * e_
        ruedas = [tuple(v * e_ for v in r) for r in ruedas]
    # (Rev 2.15.36) los trozos pequenos que la reduccion deja sueltos, pegados al resto (tools/ecto1_flotantes.py)
    import ecto1_flotantes
    ecto1_flotantes.pega(model, ecto1_flotantes.TOL * e_, max_tris=16, dice=dice)   # (Rev 2.15.41: 6 -> 16; un trozo del equipo del
    # techo, de 13, solo tocaba la baca por un parche negro)
    # (Rev 2.15.43) los triangulos degenerados de la reduccion (agujas en abanico), sin area (tools/ecto1_malla.py)
    import ecto1_malla
    ecto1_malla.aplana(model, .004 * e_, dice=dice)
    # los huecos que quedan (rendijas entre piezas reducidas por separado), hasta cero. (Rev 2.15.41) Rellenos con la
    # chapa de alrededor (rellena), no con parches negros; y la prueba, sobre la CASCARA (sin el habitaculo ni el forro
    # del casco, caja HABITACULO): las rendijas por las que se veia el interior oscuro (el techo de la zaga, el canto
    # del techo sobre la puerta de atras) tambien son huecos, aunque el fondo no se vea por ellas
    import ecto1_huecos
    caja = tuple(v * e_ for v in (cab.X_INT + .04, cab.Y_SUELO - .02, HABITACULO_Y1, cab.Z_MAMP - .03, ex.zk(552.0) + .01))
    x_, y0_, y1_, z0_, z1_ = caja
    m_ = .04 * e_

    def fuera(q):          # (la cascara: solo las rendijas de la chapa, con el relleno fuera de la caja del habitaculo;
        c = q.mean(0)       # los huecos grandes por dentro son las ventanas abiertas o la vista de lado a lado)
        return not (abs(c[0]) < x_ + m_ and y0_ - m_ < c[1] < y1_ + m_ and z0_ - m_ < c[2] < z1_ + m_)
    pasadas = (('huecos', None, False, ecto1_huecos.dh.MINIMO, None, None),
               ('cascara', caja, False, MINIMO_CASCARA[ligero], MAXIMO_CASCARA, fuera),
               ('sin cristales', caja, True, MINIMO_SIN_CRISTAL[ligero], MAXIMO_CASCARA, fuera))
    limpias = 0
    for vuelta in range(18):
        nombre, interior, sin_cristal, minimo, maximo, vale = pasadas[vuelta % 3]
        T = ecto1_huecos.con_area(_triangulos_modelo(model, pivots, interior=interior, sin_cristal=sin_cristal))
        Q = ecto1_huecos.parches(T, minimo=minimo, maximo=maximo, vale=vale)
        dice('%s, vuelta %d: %d rellenos' % (nombre, vuelta, len(Q)))
        if not Q:
            limpias += 1
            if limpias == 3:                            # (las tres pasadas seguidas sin nada)
                break
            continue
        limpias = 0
        for c, mat in rellena(model, pivots, Q, env):
            dice('  relleno en (%.2f, %.2f, %.2f): %s' % (*c, mat))
    aditivas = {k for k, t in enumerate(model.tex) if t[2] & 0x400}
    delorean_luz.hornea(model, pivots, aditivas, dentro=tuple(v * e_ for v in (.86, .20, 1.36, cab.Z_MAMP - .05, 3.40)))
    iguala_luz(model, pivots)
    cd.quita_texturas(model)
    ecto1_malla.aplana(model, .004 * e_, dice=dice)      # (Rev 2.15.43) otra vez: los del cosido y los rellenos
    dice('antes de juntar: %d mallas, %d vertices' % (len(model.mallas), sum(len(m['v']) for m in model.mallas)))
    cd.junta_tiras(model, MALLAS[ligero])
    shadows = native.volumenes(bv, ruedas, F=bf)
    ghosts = native.volumenes(bv, ruedas, F=bf, solape=0)
    head = struct.pack('<I6f', *donor['ani'])
    ani = b'ANI1' + struct.pack('<I', 69) + head + pivots.astype('<f4').tobytes()
    # sin salto ni aceleron: el color fijo y los ocupantes sentados en la meta. (Rev 2.15.36) Sin KIT_VOLANTE: la vista 1
    # es la camara de capo y no hay volante movil (pieza 1)
    banderas = native.KIT_COLOR_FIJO | native.KIT_META_SENTADOS | (KIT_ECTO if caza else 0)
    data, stats = model.bytes([[BLANCO] * 8, [BLANCO] * 8], conv_coche.bloque_svl(shadows), ani,
                              conv_coche.fantasma(ghosts)[0], kit_ban=banderas, kit_periodo=ex.KIT_PERIODO,
                              kit_col=ex.KIT_COLUMNAS, brillo=brillo, f0=.60,
                              cola={"asiento": cab.ASIENTO, "animacion": donor['ani'][0] if False else None, "brillo": .75,
                                    "alto": cd.alto(model)})
    return data, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stl', 'donante', 'salida'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--ferrari', type=Path, required=True,
                        help='un COCHEnn.DAT de un Ferrari de los datos del usuario: su mapa de reflejo')
    parser.add_argument('--ficha', type=int, default=11)
    parser.add_argument('--matricula', default='BLOSTE-1')
    parser.add_argument('--emblema-png', type=Path,
                        help='el emblema de las puertas y del porton: el PNG del logotipo del usuario (no va al repositorio; '
                             'se le quita el fondo blanco de fuera y se reduce a 128 x 128). Sin el, el generico')
    parser.add_argument('--emblema', default='generico', choices=('generico', 'aro', 'ninguno'),
                        help='sin --emblema-png: el emblema dibujado (aro rojo con barra, solo el aro o ninguno)')
    parser.add_argument('--escala-menu', type=float, default=0.76,
                        help='escala del modelo normal (seleccion y Salon), que estan encuadrados para un coche de 4,5 m; '
                             'el de carrera va siempre a tamano real. 1: sin escalar')
    parser.add_argument('--sin-caza', action='store_true',
                        help='sin la mecanica de la caza (bandera 128 de KIT1, puerta en la pieza 2, copiloto y sirena)')
    parser.add_argument('--brillo', type=float, default=1.0,
                        help='el brillo del reflejo de la pintura en KIT1 (0,75 en los Ferrari; 1,0: el blanco no baja a gris a la sombra)')
    parser.add_argument('--solo', choices=('normal', 'ligero'))
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    if args.donante.resolve().parent == args.salida.resolve():
        parser.error("Se requiere una salida distinta del directorio donante")
    if args.ficha == native.TAXI:
        parser.error("la ficha 7 es el taxi: no se regenera nunca")
    import ecto1_extras
    if args.emblema_png:
        emblema = ecto1_extras.emblema_png(args.emblema_png)
    else:
        emblema = None if args.emblema == 'ninguno' else ecto1_extras.emblema_rgba(args.emblema)
    donor = native.lee_ord7(args.donante)
    for name, ligero in (('COCHE%02d.DAT' % args.ficha, 0), ('COCHE%02dL.DAT' % args.ficha, 1)):
        if args.solo and (args.solo == 'ligero') != bool(ligero):
            continue
        data, stats = export(args.stl, donor, ligero, args.ferrari, args.matricula, emblema, args.escala_menu, not args.sin_caza, args.brillo)
        (args.salida / name).write_bytes(data)
        print(name, len(data), stats)


if __name__ == '__main__':
    main()
