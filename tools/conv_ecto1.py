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
CAPO_AJUSTADO = True                # el capo, con la normal de una superficie lisa ajustada (False: la del campo de toda la pintura)
E = ep.ESCALA
BLANCO = 0xfff4f4f0                 # la pintura (ranura 0 de CEX2, los 8 colores de los dos juegos)
ROJO = 0xffc8101c                   # aletas y molduras
CROMO_FIJO = 0xff6c7076             # el cromo: tipo 2 sin ranura, casi todo reflejo
CROMO_ESP = 0xfff0f0f0
ROJO_ESP = 0xff909090
# triangulos de la mitad simetrica (pintura, rojo, cromo, lentes) y de las piezas sueltas (S): normal y ligero
PRESUPUESTO = {'P': (865, 610), 'R': (40, 30), 'C': (285, 190), 'L': (30, 20), 'S': (590, 360)}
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


def _reducida(nombre, clase, V, F, Fv, objetivo, plano_x, dice):
    origen = ep.muestras(V, F)
    Vr, Fr = sm.compacta(V, Fv)
    Vr, Fr = ep.reduce(Vr, Fr, objetivo, plano_x=plano_x)
    Fn, pos, N0 = sm.normales(Vr, Fr, np.zeros(len(Fr), int), angulo=45.0)
    P = Vr[pos]
    # la pintura, con un radio mayor (7 cm): el reflejo corre liso por los paneles (con 3 cm salia arrugado)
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
    mitad, sueltas, todo, origenes = [], [], [], []
    for nombre, clase, lado, grupo, s, V, F, Fv in datos:
        objetivo = max(6, int(round(PRESUPUESTO[grupo][ligero] * s / pesos[grupo])))
        r, vf, org = _reducida(nombre, clase, V, F, Fv, objetivo, lado == 'M', dice)
        if clase == 'P' and lado is not None:
            origenes.append(org)
        (mitad if lado is not None else sueltas).append(r)
        todo.append(vf)
        if lado is not None:
            todo.append(ep.espejo_x(*vf))
    _suelda_pintura(mitad, origenes)
    return mitad, sueltas, native.junta(todo), tapas


def _suelda_pintura(piezas, origenes=(), radio=.012, angulo=45.0, vueltas=8):
    """(ronda 2: "el capo parece abollado") las piezas de pintura se reducen por separado y cada una calcula sus
    normales sola: en la junta de dos piezas contiguas (capo y aletas, techo y montantes) los vertices casi iguales
    llevaban normales distintas y el reflejo se partia a facetas. Aqui se sueldan: los vertices de pintura a menos de
    `radio` y con normales a menos de `angulo` comparten posicion (la media) y normal; y despues cada normal se promedia
    con las de sus vecinas de malla y de junta (dos vueltas) para que el reflejo corra liso por los paneles. Las
    aristas vivas (mas de `angulo`) no se tocan."""
    from scipy.spatial import cKDTree
    idx = [k for k, p in enumerate(piezas) if p[1] == 'P']
    P = np.concatenate([piezas[k][2] for k in idx]); N = np.concatenate([piezas[k][3] for k in idx])
    cortes = np.cumsum([0] + [len(piezas[k][2]) for k in idx])
    cu = np.cos(np.radians(angulo))
    # el plano de simetria: los vertices de x = 0 llevan la normal sin componente x (su espejo es el mismo)
    grupos = cKDTree(P).query_ball_point(P, radio)
    Pn, Nn = P.copy(), N.copy()
    for i, g in enumerate(grupos):
        g = [j for j in g if N[j] @ N[i] >= cu]
        Pn[i] = P[g].mean(0); n = N[g].sum(0); Nn[i] = n / max(np.linalg.norm(n), 1e-9)
    P, N = Pn, Nn
    # (ronda 3: "los elementos del chasis parecen poco integrados") cada pieza transferia las normales solo de SU malla
    # del kit: a los dos lados de una junta (capo y aletas, aletas y puertas, techo y montantes, porton y aletas de
    # detras) salian normales distintas y cada pieza reflejaba con su tono. Ahora toda la pintura las toma del mismo
    # campo: las muestras de TODAS las piezas de pintura del kit (las dos mitades), a 10 cm y a menos de 50 grados.
    if origenes:
        Po = np.concatenate([o[0] for o in origenes]); No = np.concatenate([o[1] for o in origenes]); Wo = np.concatenate([o[2] for o in origenes])
        esp = [-1.0, 1.0, 1.0]
        N = ep.normales_transferidas(P, N, (np.vstack((Po, Po * esp)), np.vstack((No, No * esp)), np.concatenate((Wo, Wo))), radio=.10, angulo=50.0)
    # vecinos por arista dentro de cada pieza, mas los soldados
    vec = [set(g) for g in cKDTree(P).query_ball_point(P, 1e-4)]
    for k, a in zip(idx, cortes):
        for t in piezas[k][4]:
            for u, w in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                vec[a + u].add(a + w); vec[a + w].add(a + u)
    for _ in range(vueltas):
        Nn = N.copy()
        for i, g in enumerate(vec):
            g = [j for j in g if N[j] @ N[i] >= cu]
            n = N[i] * 2.0 + N[g].sum(0); Nn[i] = n / max(np.linalg.norm(n), 1e-9)
        N = Nn
    # el capo: lo que mira arriba lleva la normal de una superficie lisa ajustada a sus vertices (cuadratica en x y z):
    # un degradado continuo, sin facetas (como el capo_liso del DeLorean)
    for k, a_, b_ in zip(idx, cortes, cortes[1:]):
        if piezas[k][0] != 'hood' or not CAPO_AJUSTADO:
            continue
        aj = np.arange(a_, b_)[N[a_:b_, 1] > .80]
        if len(aj) < 12:
            continue
        x, y, z = P[aj].T
        A = np.column_stack((np.ones(len(aj)), x * x, z, z * z, x * x * z))         # (simetrica en x)
        c, *_ = np.linalg.lstsq(A, y, rcond=None)
        # (ronda 3) la llevan TODOS los vertices del capo que miran arriba (antes solo los de normal casi vertical: el
        # nervio central y el borde de delante quedaban con la suya y el reflejo salia a dientes y a planos sueltos)
        sel = np.arange(a_, b_)[N[a_:b_, 1] > .35]
        x, y, z = P[sel].T
        gx = 2 * c[1] * x + 2 * c[4] * x * z; gz = c[2] + 2 * c[3] * z + c[4] * x * x
        n = np.column_stack((-gx, np.ones(len(sel)), -gz)); N[sel] = n / np.linalg.norm(n, axis=1, keepdims=True)
    # y al final los vertices del mismo sitio (los de una junta) llevan la misma normal
    Nn = N.copy()
    for i, g in enumerate(cKDTree(P).query_ball_point(P, 1e-4)):
        if len(g) > 1:
            g = [j for j in g if N[j] @ N[i] >= cu]
            n = N[g].sum(0); Nn[i] = n / max(np.linalg.norm(n), 1e-9)
    N = Nn
    en0 = np.abs(P[:, 0]) < 1e-6
    N[en0, 0] = 0.0; N[en0] /= np.maximum(np.linalg.norm(N[en0], axis=1, keepdims=True), 1e-9)
    for k, a, b_ in zip(idx, cortes, cortes[1:]):
        n_, c_, _, _, Fn = piezas[k]
        piezas[k] = (n_, c_, P[a:b_], N[a:b_], Fn)


def _liso(Ns, rgb):
    luz = np.clip(.62 + .38 * (Ns @ native.LUZ), .25, 1)
    c = np.clip(np.rint(luz[:, None] * np.asarray(rgb, float)), 0, 255).astype(np.uint32)
    return 0xff000000 | (c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2]


# la puerta delantera derecha (la que abre la caza): sus piezas del kit van en la pieza 2 de ANI1, alrededor de su bisagra
PUERTA = ('frontdoorleft', 'frontdoorred', 'frontdoortrim', 'frontwidiw', 'handle')
P_PUERTA, P_COPILOTO = 2, 3


def bisagra():
    """el pivote de la puerta delantera derecha: su canto de delante, por fuera, a media altura"""
    return np.array([(9932.8 - ep.CX) * E, (165.0 - ep.SUELO) * E, -(865.7 - ep.YC) * E])


def emite(model, piezas, env, lados=(1.0,), puerta=None):
    """las piezas reducidas en el modelo (lados = (1, -1): las dos mitades de lo simetrico). puerta: el pivote de la
    puerta delantera derecha; sus piezas, en el lado derecho, van en la pieza 2 (relativas al pivote)"""
    for nombre, clase, P, N, Fn in piezas:
        for strip in sm.tiras(Fn, maximo=MAX_TIRA):
            for s in lados:
                Ps, Ns = P[strip] * [s, 1, 1], N[strip] * [s, 1, 1]
                kw = {}
                if puerta is not None and s > 0 and nombre in PUERTA:
                    Ps = Ps - puerta; kw = dict(pieza=P_PUERTA)
                if clase == 'P':
                    model.malla(0, env, Ps, 0xffffffff, esp=(2, 0, 0), N=Ns, **kw)
                elif clase == 'R':
                    model.malla(0, env, Ps, ROJO_ESP, esp=(2, -1, ROJO), N=Ns, **kw)
                elif clase == 'C':
                    model.malla(0, env, Ps, CROMO_ESP, esp=(2, -1, CROMO_FIJO), N=Ns, **kw)
                elif clase == 'L':
                    model.malla(0, -1, Ps, _liso(Ns, LENTE), **kw)
                else:
                    model.malla(0, -1, Ps, _liso(Ns, clase), **kw)


def emite_cristales(model, tex, laminas, puerta=None):
    """los cristales translucidos con reflejo (CEX2 tipo 2 sin ranura, lista translucida), las dos mitades; el de la
    puerta delantera derecha (la primera lamina), con ella"""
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
                if puerta is not None and k == 0 and s > 0:
                    model.malla(2, tex, P - puerta, CRISTAL_ESP, esp=(2, -1, CRISTAL_FIJO), N=Nn, pieza=P_PUERTA)
                else:
                    model.malla(2, tex, P * [s, 1, 1], CRISTAL_ESP, esp=(2, -1, CRISTAL_FIJO), N=Nn * [s, 1, 1])


def _triangulos_modelo(model, pz):
    """las caras del modelo en construccion como las ve tools/delorean_huecos.py (sin la pieza 13 ni lo aditivo)"""
    T = []
    for m in model.mallas:
        p = m['nodo'] >> 8
        if p in (13, P_COPILOTO) or len(m['v']) < 3 or (m['tex'] >= 0 and model.tex[m['tex']][2] & 0x400):
            continue
        v = m['v']
        P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
        if 0 < p < 12:
            P = P + pz[p, :3]
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
    return np.concatenate(T)


def export(carpeta, donor, ligero, ferrari, matricula='BLOSTE-1', emblema=None, escala_menu=1.0, caza=True, brillo=1.0, dice=print):
    import delorean_carroceria as carroceria_d
    import delorean_luz
    import delorean_luces
    import conv_delorean as cd
    import ecto1_extras as ex
    import ecto1_cabina as cab
    model = native.Sal()
    carroceria_d.REFLEJO_VARIANTE = 'nitido'
    env, _, nitido = carroceria_d.mapa_ferrari(model, ferrari)
    tex_cristal = carroceria_d.mapa_cristal(model, nitido)
    luz = ex.textura_halo(model)                               # (ronda 3) todas las luces aditivas, con el disco difuminado
    mitad, sueltas, (bv, bf), tapas = carroceria(carpeta, ligero, dice)
    piv_puerta = bisagra() if caza else None
    emite(model, mitad, env, (1.0, -1.0), piv_puerta)
    emite(model, sueltas, env)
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
        ex.rueda(model, tex_rueda, 8 + k, s, radio, ancho, (10 if k < 2 else 8) if ligero else 14)
    ex.forros(model, ejes, radio)
    ex.bajos(model, ex.zk(978.0), ex.zk(508.0), ejes, radio)
    ex.rejilla(model, ex.textura_rejilla(model))
    ex.faros(model, ex.textura_faro(model), luz, 6 if ligero else 8)
    ex.pilotos(model, luz)
    ex.barras(model, luz, ligero)
    ex.balizas(model, luz, 5 if ligero else 6)
    ex.emblemas(model, emblema, piv_puerta)
    ex.matriculas(model, matricula)
    ex.escalera(model, ligero)
    ex.mangueras(model, ligero)
    ex.alma_baca(model)
    ex.alma_equipo(model)
    ex.casco(model, bv, cab.Z_MAMP - .02, ex.zk(552.0), cab.Y_ALF, .42 if not ligero else .55)
    ex.bandejas(model)
    ex.pedestales(model, carpeta, ('tub6', 'tub1a', 'baggage7', 'baggage8'), ex.yk(240.5))
    cab.fuera(model, carpeta, ligero)
    if caza:
        ex.sirena(model, luz)
        if ligero:                          # el asiento de la caza con su lanzador (pieza 3): solo en carrera
            ex.asiento_caza(model, pivots, P_COPILOTO, cab.ASIENTO)
    if ligero:                              # la cabina de la vista 1 y el volante movil: solo en el de carrera
        cab.cabina(model, pivots, laminas[4], tex_cristal, CRISTAL_ESP, CRISTAL_FIJO)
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
    # los huecos que quedan (rendijas entre piezas reducidas por separado): parches oscuros por dentro, hasta cero
    import ecto1_huecos
    for vuelta in range(6):
        T = ecto1_huecos.con_area(_triangulos_modelo(model, pivots))
        Q = ecto1_huecos.parches(T)
        dice('huecos, vuelta %d: %d parches' % (vuelta, len(Q)))
        if not Q:
            break
        for q in Q:
            native._cuad(model, 0, -1, q, 0xff0b0b0c)
    aditivas = {k for k, t in enumerate(model.tex) if t[2] & 0x400}
    delorean_luz.hornea(model, pivots, aditivas, dentro=tuple(v * e_ for v in (.86, .20, 1.36, cab.Z_MAMP - .05, 3.40)))
    cd.quita_texturas(model)
    dice('antes de juntar: %d mallas, %d vertices' % (len(model.mallas), sum(len(m['v']) for m in model.mallas)))
    cd.junta_tiras(model, MALLAS[ligero])
    shadows = native.volumenes(bv, ruedas, F=bf)
    ghosts = native.volumenes(bv, ruedas, F=bf, solape=0)
    head = struct.pack('<I6f', *donor['ani'])
    ani = b'ANI1' + struct.pack('<I', 69) + head + pivots.astype('<f4').tobytes()
    # sin salto ni aceleron: solo el volante de la vista 1, el color fijo y los ocupantes sentados en la meta
    banderas = native.KIT_VOLANTE | native.KIT_COLOR_FIJO | native.KIT_META_SENTADOS | (KIT_ECTO if caza else 0)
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
