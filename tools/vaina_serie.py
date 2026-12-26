#!/usr/bin/env python3
"""vaina_serie.py: la vaina de carreras DE SERIE de RetroCars, «VAINA RC» (Rev 2.15.45, docs/VAINA.md): dibujada
aqui, sin ninguna fuente externa (ni modelos, ni texturas, ni fotos). Es la que se reparte.

Uso: python3 -I tools/vaina_serie.py <salida>/ --donante <datos>/COCHE12.DAT [--ficha 9]
  Escribe <salida>/COCHEnnL.DAT (carrera) y COCHEnn.DAT (menu y Salon). Repetible byte a byte.
  --donante: un COCHEnn.DAT de los datos (el del Firebird): solo se toma la cabecera de ANI1 (la vaina no tiene
  ruedas ni sombra plana del donante).

El diseno (propio de RetroCars): dos motores largos de seccion redonda en grafito con la toma y la faja en naranja,
una cuchilla dorsal inclinada hacia atras en cada uno y la tobera oscura con su brillo ambar; una cabina abierta en
forma de trineo (crema por fuera, banda naranja en la borda, interior gris oscuro) con un piloto generico (mono gris
azulado, casco blanco con visera oscura y franja naranja, brazos a dos palancas). Los cables entre los motores y la
cabina los dibuja la demo cada cuadro (vaina_comun). Todo en el marco de tools/vaina_comun.py.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vaina_comun as vc

GRAFITO = (74, 78, 86)
NARANJA = (232, 112, 26)
OSCURO = (34, 36, 40)
CREMA = (236, 226, 202)
INTERIOR = (58, 60, 66)
MONO = (70, 84, 96)
CASCO = (240, 240, 236)
VISERA = (20, 24, 30)
AMBAR = (255, 170, 60)


def _malla_anillos(model, R, cols, pieza, cerrado=True, lista=0):
    """bandas de tira entre anillos consecutivos: R (nr, n, 3) puntos; cols (nr,) colores RGB por anillo (o (nr, n));
    la normal de cada vertice para la luz horneada, por diferencias en la rejilla"""
    R = np.asarray(R, float); nr, n = R.shape[:2]
    idx = list(range(n)) + ([0] if cerrado else [])
    du = np.roll(R, -1, 1) - np.roll(R, 1, 1)
    dv = np.concatenate([R[1:2] - R[0:1], R[2:] - R[:-2], R[-1:] - R[-2:-1]], 0)
    N = np.cross(dv, du); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    if not cerrado:
        N[:, 0] = np.cross(dv[:, 0], R[:, 1] - R[:, 0]); N[:, -1] = np.cross(dv[:, -1], R[:, -1] - R[:, -2])
        N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    for i in range(nr - 1):
        P = []; C = []
        for k in idx:
            for j in (i, i + 1):
                P.append(R[j, k]); c = cols[j] if np.ndim(cols[j]) == 1 else cols[j][k]
                C.append(vc.sombra(c, N[j, k]))
        model.malla(lista, -1, P, np.array(C, np.uint32), pieza=pieza)


def _disco(model, c, r, eje, n, col, pieza, normal):
    """un disco (abanico como tira) en el plano perpendicular a eje (0 x, 1 y, 2 z)"""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    a, b = [k for k in range(3) if k != eje]
    Q = np.zeros((n, 3)); Q[:, eje] = c[eje]; Q[:, a] = c[a] + r * np.cos(t); Q[:, b] = c[b] + r * np.sin(t)
    o = [0, 1]; i, j = 2, n - 1
    while i <= j:
        o.append(j); j -= 1
        if i <= j: o.append(i); i += 1
    model.malla(0, -1, Q[o], vc.sombra(col, normal), pieza=pieza)


def motor(model, lado, halo, ligero):
    """un motor (pieza 4 el izquierdo, 5 el derecho) en su sitio del marco comun"""
    pieza = vc.P_MOTOR_I if lado < 0 else vc.P_MOTOR_D
    cx, cy = lado * vc.MOTOR_X, vc.MOTOR_Y
    z0, z1 = vc.MOTOR_Z0, vc.MOTOR_Z1; L = z1 - z0
    # perfil (fraccion del largo, radio, color): toma con labio naranja, cuerpo, faja, estrechamiento y tobera
    prof = [(0.000, 0.29, NARANJA), (0.012, 0.36, NARANJA), (0.045, 0.40, NARANJA), (0.07, 0.41, GRAFITO),
            (0.36, 0.42, GRAFITO), (0.37, 0.425, NARANJA), (0.43, 0.425, NARANJA), (0.44, 0.42, GRAFITO),
            (0.80, 0.40, GRAFITO), (0.92, 0.33, GRAFITO), (0.99, 0.275, OSCURO), (1.0, 0.25, OSCURO)]
    n = 12 if ligero else 16
    t = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / n
    R = np.array([[(cx + r * np.cos(a) * 0.94, cy + r * np.sin(a), z0 + f * L) for a in t] for f, r, _ in prof])
    _malla_anillos(model, R, [c for _, _, c in prof], pieza)
    # la toma: hueco oscuro con un cono naranja en medio
    _disco(model, (cx, cy, z0 + 0.05), 0.29, 2, n, OSCURO, pieza, (0, 0, -1))
    cono = np.array([[(cx + r * np.cos(a), cy + r * np.sin(a), z) for a in t] for z, r in ((z0 + 0.04, 0.12), (z0 - 0.10, 0.02))])
    _malla_anillos(model, cono, [NARANJA, NARANJA], pieza)
    # la tobera: fondo oscuro y el brillo ambar (aditivo; su color lo apaga la demo sin gas: no, fijo)
    _disco(model, (cx, cy, z1 - 0.01), 0.24, 2, n, (18, 18, 20), pieza, (0, 0, 1))
    c = np.array([cx, cy, z1 + 0.005]); e = 0.30
    native = __import__('conv_stl_coche')
    native._cuad(model, 2, halo, [c + (-e, e, 0), c + (e, e, 0), c + (e, -e, 0), c + (-e, -e, 0)],
                 vc.sombra(AMBAR, (0, 0, 1)) | 0xff000000, [(0, 0), (1, 0), (1, 1), (0, 1)], pieza=pieza)
    # la cuchilla dorsal: placa inclinada hacia atras y hacia fuera, de canto naranja (6 cm de grueso)
    zb0, zb1 = z0 + 0.50 * L, z0 + 0.86 * L
    base_y = cy + 0.40; alto = 0.42; inc = lado * 0.16; atras = 0.34
    for s in (-1, 1):
        ex = s * 0.03
        Q = [(cx + ex, base_y, zb0), (cx + ex, base_y, zb1), (cx + ex + inc, base_y + alto, zb1 + atras * 0.4),
             (cx + ex + inc, base_y + alto, zb0 + atras)]
        Nn = (s, 0, 0)
        native._cuad(model, 0, -1, Q if s > 0 else Q[::-1], vc.sombra(GRAFITO, Nn), pieza=pieza)
    top = [(cx - 0.03 + inc, base_y + alto, zb0 + atras), (cx + 0.03 + inc, base_y + alto, zb0 + atras),
           (cx + 0.03 + inc, base_y + alto, zb1 + atras * 0.4), (cx - 0.03 + inc, base_y + alto, zb1 + atras * 0.4)]
    native._cuad(model, 0, -1, top, vc.sombra(NARANJA, (0, 1, 0)), pieza=pieza)
    fr = [(cx - 0.03, base_y, zb0), (cx + 0.03, base_y, zb0), (cx + 0.03 + inc, base_y + alto, zb0 + atras),
          (cx - 0.03 + inc, base_y + alto, zb0 + atras)]
    native._cuad(model, 0, -1, fr, vc.sombra(NARANJA, (0, 0.5, -0.86)), pieza=pieza)
    # orejeta del cable en la cara de dentro de la tobera
    a = np.array(vc.CABLE_MOTOR[0 if lado < 0 else 1])
    native._cuad(model, 0, -1, [a + (0, 0.06, -0.10), a + (0, 0.06, 0.06), a + (0, -0.06, 0.06), a + (0, -0.06, -0.10)],
                 vc.sombra(NARANJA, (-lado, 0, 0)), pieza=pieza)


def freno_aero(model, lado, ligero):
    """(Rev 2.15.47) el freno aerodinamico de un motor (pieza 6 el izquierdo, 7 el derecho), diseno propio: una placa
    curva de grafito sobre lo alto del motor, detras del labio de la toma, con el canto de atras naranja y la cara de
    abajo oscura; la demo la abre girandola en su bisagra (el borde de delante, el pivote de ANI1)"""
    pieza = vc.P_FLAP_I if lado < 0 else vc.P_FLAP_D
    cx, cy = lado * vc.MOTOR_X, vc.MOTOR_Y
    n = 5 if ligero else 7
    t = np.radians(np.linspace(58, 122, n)); r = 0.432
    zs = [(vc.FLAP_Z0, GRAFITO), (vc.FLAP_Z1 - 0.10, GRAFITO), (vc.FLAP_Z1 - 0.09, NARANJA), (vc.FLAP_Z1, NARANJA)]
    R = np.array([[(cx + r * np.cos(a) * 0.94, cy + r * np.sin(a), z) for a in t] for z, _ in zs])
    _malla_anillos(model, R, [c for _, c in zs], pieza, cerrado=False)
    Ri = R.copy(); Ri[:, :, 1] -= 0.012
    _malla_anillos(model, Ri[:, ::-1], [OSCURO] * len(zs), pieza, cerrado=False)


def cabina(model, ligero):
    """la cabina abierta (pieza 2) y su piloto generico"""
    cx, cy, cz = vc.CABINA_C; L = vc.CABINA_L; A = vc.CABINA_A
    z0, z1 = cz - L / 2, cz + L / 2
    ns = 9 if ligero else 13
    # largo: (fraccion, medio ancho, fondo y, borda y)
    est = [(0.00, 0.10, 0.50, 0.78), (0.06, 0.30, 0.38, 0.84), (0.20, 0.52, 0.30, 0.90), (0.45, A / 2, 0.28, 0.92),
           (0.80, A / 2 * 0.97, 0.30, 0.90), (1.00, A / 2 * 0.80, 0.36, 0.86)]
    t = np.linspace(-np.pi / 2, np.pi / 2, ns)
    def sec(w, yb, yt, e=0.0):
        hh = yt - yb
        return np.stack([cx + (w - e) * np.sin(t), yt - (hh - e) * np.cos(t), np.zeros(ns)], 1)
    R = []; Ri = []; cols = []
    for f, w, yb, yt in est:
        s = sec(w, yb, yt); s[:, 2] = z0 + f * L; R.append(s)
        si = sec(w, yb, yt, 0.05); si[:, 2] = z0 + f * L + (0.05 if f == 0 else -0.04 if f == 1 else 0); Ri.append(si)
        # crema con la banda naranja junto a la borda (los dos puntos mas altos de cada lado)
        c = [NARANJA if (k < 2 or k > ns - 3) else CREMA for k in range(ns)]
        cols.append(c)
    R = np.array(R); Ri = np.array(Ri)
    _malla_anillos(model, R, cols, vc.P_CABINA, cerrado=False)
    _malla_anillos(model, Ri[:, ::-1], [[INTERIOR] * ns] * len(est), vc.P_CABINA, cerrado=False)
    # la borda (canto de arriba entre fuera y dentro) y el espejo de popa
    native = __import__('conv_stl_coche')
    for k in (0, ns - 1):
        for i in range(len(est) - 1):
            native._cuad(model, 0, -1, [R[i, k], R[i + 1, k], Ri[i + 1, k], Ri[i, k]], vc.sombra(NARANJA, (0, 1, 0)), pieza=vc.P_CABINA)
    popa = np.concatenate([R[-1], Ri[-1][::-1]])
    for i in range(ns - 1):
        native._cuad(model, 0, -1, [R[-1, i], R[-1, i + 1], Ri[-1, i + 1], Ri[-1, i]], vc.sombra(CREMA, (0, 0, 1)), pieza=vc.P_CABINA)
    # el fondo de dentro (asiento) cubre el hueco de popa
    _ = popa
    # orejetas de los cables en el morro
    for a in vc.CABLE_CABINA:
        a = np.array(a)
        native._cuad(model, 0, -1, [a + (-0.05, 0.06, 0), a + (0.05, 0.06, 0), a + (0.05, -0.08, 0.10), a + (-0.05, -0.08, 0.10)],
                     vc.sombra(NARANJA, (0, 0.6, -0.8)), pieza=vc.P_CABINA)
    piloto(model, ligero)


def _cilindro(model, a, b, r, col, n, pieza):
    a = np.asarray(a, float); b = np.asarray(b, float); d = b - a; d /= np.linalg.norm(d)
    u = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(d, u)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    R = np.array([[p + r * (np.cos(q) * u + np.sin(q) * v) for q in t] for p in (a, b)])
    _malla_anillos(model, R, [col, col], pieza)


def _esfera(model, c, r, cols, n, pieza):
    """esfera de n meridianos; cols(lat, lon) -> color"""
    la = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1); lo = np.linspace(0, 2 * np.pi, n, endpoint=False)
    R = np.array([[(c[0] + r * np.cos(a) * np.sin(b), c[1] + r * np.sin(a), c[2] - r * np.cos(a) * np.cos(b)) for b in lo] for a in la])
    C = [[cols(a, b) for b in lo] for a in la]
    _malla_anillos(model, R, C, pieza)


def piloto(model, ligero):
    """piloto generico sentado en la cabina (pieza 2): mono, casco con visera y franja, brazos a dos palancas"""
    cx, cy, cz = vc.CABINA_C; n = 8 if ligero else 10
    zs = cz + 0.25                                               # la espalda
    _cilindro(model, (cx, 0.42, zs), (cx, 1.02, zs - 0.05), 0.19, MONO, n, vc.P_CABINA)      # tronco
    _cilindro(model, (cx, 1.02, zs - 0.05), (cx, 1.10, zs - 0.06), 0.07, MONO, n, vc.P_CABINA)   # cuello
    def col(a, b):
        if abs(b - 0.0) < 0.75 and -0.45 < a < 0.30: return VISERA          # la visera, delante
        if abs(np.sin(b)) < 0.18 and a > 0.1: return NARANJA               # la franja de arriba
        return CASCO
    _esfera(model, (cx, 1.24, zs - 0.08), 0.16, col, 12 if ligero else 14, vc.P_CABINA)
    for s in (-1, 1):
        h = (cx + s * 0.23, 0.84, cz - 0.42)                    # las manos, en las palancas
        _cilindro(model, (cx + s * 0.20, 0.96, zs - 0.06), h, 0.055, MONO, 6, vc.P_CABINA)
        _cilindro(model, (cx + s * 0.23, 0.36, cz - 0.50), h, 0.025, OSCURO, 6, vc.P_CABINA)   # palanca
        _esfera(model, h, 0.06, lambda a, b: OSCURO, 6, vc.P_CABINA)                          # guante


def textura_halo(model, n=32):
    """el brillo de la tobera: disco con caida suave hasta negro (aditivo), n x n RGB565"""
    y, x = (np.mgrid[:n, :n] + .5) / n * 2 - 1
    r = np.clip(np.hypot(x, y), 0, 1); v = (1 - r) ** 2
    a = np.zeros((n, n, 4), np.uint8); a[..., :3] = np.clip(np.rint(255 * v), 0, 255)[..., None]; a[..., 3] = 255
    return model.textura_rgba('brillo tobera', a, 2, 1, 0x400)


def construye(donante, ligero, dice=print):
    import conv_stl_coche as native
    model = native.Sal()
    halo = textura_halo(model)
    for lado in (-1, 1): motor(model, lado, halo, ligero); freno_aero(model, lado, ligero)
    cabina(model, ligero)
    return vc.escribe(model, vc.cabecera_ani(donante), ligero, dice=dice)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('salida'); ap.add_argument('--donante', default=None); ap.add_argument('--ficha', type=int, default=vc.FICHA)
    a = ap.parse_args()
    if a.ficha == vc.TAXI: ap.error('la ficha 7 es el taxi: no se regenera nunca')
    os.makedirs(a.salida, exist_ok=True)
    for nombre, ligero in (('COCHE%02d.DAT' % a.ficha, 0), ('COCHE%02dL.DAT' % a.ficha, 1)):
        data, st = construye(a.donante, ligero)
        with open(os.path.join(a.salida, nombre), 'wb') as f: f.write(data)
        print(nombre, len(data), st)


if __name__ == '__main__':
    main()
