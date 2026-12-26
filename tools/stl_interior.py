#!/usr/bin/env python3
"""stl_interior.py: los dos habitaculos del coche de tools/conv_stl_coche.py (el STL se vacia por dentro: no queda interior).
 - hace(ojo): el de la VISTA INTERIOR (vista 1), alrededor del ojo de la vista interior del modelo (tabla CAM1 de
   PARAM.DAT, la que usa demo/camara.c): salpicadero negro, capilla con dos modulos de instrumentos y la columna
   central, dos monitores de tubo con caja gris, fila de botones rojos, botoneras de teclas de colores, montantes y
   borde del techo, y el volante de yugo (pieza 1: gira con la direccion; con la bandera 2 de KIT1 solo se dibuja en
   esta vista). Lo fijo va en un atlas de 256x128 dibujado aqui (textura); lo que cambia son mallas animadas de KIT1
   encima (digitos de 7 segmentos con la velocidad, barra de revoluciones, columnas de barras, modulador de voz,
   intermitentes). Nada lleva la luz del coche (emite); el grupo 8 es un resplandor aditivo solo de noche o en tunel.
 - exterior(...): el que se ve DESDE FUERA por los cristales translucidos (pieza 0), hecho alrededor de los ocupantes:
   suelo, salpicadero con el cuadro encendido en su frente, consola central, paneles de puerta, dos asientos de respaldo
   alto con reposacabezas integrado, pared trasera y bandeja, volante de yugo y retrovisor.
Nada sale de una foto: formas y colores hechos a mano (DESVIACION pedida, docs/PARIDAD.md "Pontiac Firebird")."""
import struct
import numpy as np

G_INTERIOR, P_VOLANTE, P_INTERIOR = 7, 1, 13
KIT_VOLANTE = 2
CAM_BYTES = 0x64c + 0x5460 + 0x438      # demo/main.c CAM_BYTES

def ojo_de(param, modelo):
    """el ojo de la vista interior del modelo (PARAM.DAT, bloque CAM1: 31 x 13 + 20 x 30 x 9 f32 y 30 x 9 f32 por
    modelo, cuyos tres primeros son el ojo; detras va TIM1: demo/main.c)"""
    with open(param, 'rb') as f: d = f.read()
    p = -1
    while True:
        p = d.find(b'CAM1', p + 1)
        if p < 0: raise SystemExit('%s: sin el bloque CAM1' % param)
        if d[p + 4 + CAM_BYTES:p + 8 + CAM_BYTES] == b'TIM1': break
    t = np.frombuffer(d[p + 4:p + 4 + CAM_BYTES], '<f4')
    return t[31 * 13 + 20 * 30 * 9:].reshape(30, 9)[modelo, :3].astype(np.float64)

# Asiento de los ocupantes del modelo de la ficha 12 (tabla ASNT del RBT1 de CHRppaa.DAT, modelo 13: comun/robot.c
# robot_asiento): el origen de cada personaje (a media espalda) en el marco del coche. La demo le suma el desplazamiento
# 'asiento' de la cola KT2; los asientos se hacen alrededor de ese punto.
ASIENTO_BASE = ((-0.375, 0.75, 0.55), (0.375, 0.725, 0.525))
# Luz de la pintura de tipo 1 en carrera (demo/main.c coche_color): sol x max(n.l, 0) + suelo + (cielo - suelo) (1 + n.l) / 2.
# Con la normal vertical de largo s (0..1) y la luz de dia de PALM (sol 0,60, cielo 0,40, suelo 0,25, 0,64 de altura):
LUZ_0, LUZ_1 = 0.325, 0.432       # luz = LUZ_0 + LUZ_1 s (por el brillo de la cola KT2)

def exterior(Sa, V, F, B, cfg, prof, ligero=False):
    """el habitaculo que se ve DESDE FUERA por los cristales translucidos (pieza 0, lista opaca: va antes que el
    cristal), hecho alrededor de los ocupantes (ASIENTO_BASE + 'asiento' de las zonas): suelo, salpicadero con visera,
    frente y hueco de los pies, el cuadro encendido en el frente, consola central con su reposabrazos, la palanca y
    dos botoneras encendidas, paneles de puerta con reposabrazos, dos asientos de respaldo alto con el reposacabezas
    integrado (banqueta y respaldo con laterales, espalda con su panel y la rejilla del reposacabezas), pared trasera,
    bandeja bajo la luneta, volante de yugo con su columna y retrovisor.
    El tapizado (beige / tostado) es pintura de tipo 1 del CEX2 con color fijo: recibe la luz del coche (sombras, noche,
    tuneles). Su SOMBREADO va por vertice: la normal es vertical y de largo s (0..1), asi que la luz de cada vertice no
    depende del rumbo y s hace de color de vertice (costuras y pliegues oscuros, caras de arriba claras); en el menu,
    lo mismo con el octeto de luz. Lo negro (salpicadero, consola, suelo, volante) va sin luz, con su color de vertice.
    Todo queda por debajo de la carroceria: las alturas del cristal salen de prof('arriba', z, x). Devuelve la cola de
    KIT1 (alfa de los cristales, asiento y animaciones de los ocupantes, brillo del habitaculo)"""
    def techo(z, x):
        d = prof('arriba', z, abs(x))
        return 9.0 if d is None else d
    BEIGE, TOSTADO, CUERO, MARRON = 0xFFF2D2A0, 0xFFD0A674, 0xFF9A7650, 0xFF5A4634
    def gris(v, t=0): return 0xFF000000 | int(v) << 16 | int(v) << 8 | min(255, int(v) + t)
    def vd_de(s):
        """palabras de CEX2 de cada vertice: normal hacia dentro (0, -s, 0) x 127 y el octeto de luz del menu"""
        s = np.clip(np.asarray(s, np.float64), 0.0, 1.0)
        q = np.round(-s * 127).astype(np.int8).view(np.uint8).astype(np.uint32)
        return (q << 8) | (np.round((LUZ_0 + LUZ_1 * s) * 255).astype(np.uint32) << 24)
    def cinta(A, Bp, col, sa=1.0, sb=None):
        """tira entre dos polilineas A y B de puntos (x, y, z); sa / sb: sombreado por punto (o uno para todos)"""
        A = np.asarray(A, np.float64); Bp = np.asarray(Bp, np.float64); n = len(A)
        sa = np.broadcast_to(np.asarray(sa, np.float64), (n,)); sb = sa if sb is None else np.broadcast_to(np.asarray(sb, np.float64), (n,))
        P = np.empty((2 * n, 3)); P[0::2] = A; P[1::2] = Bp; s = np.empty(2 * n); s[0::2] = sa; s[1::2] = sb
        Sa.malla(0, -1, P, col, esp=(1, -1, col), vd=vd_de(s))
    def banda(perfil, x0, x1, col, s=1.0):
        """un perfil [(z, y)] barrido de x0 a x1"""
        cinta([(x0, y, z) for z, y in perfil], [(x1, y, z) for z, y in perfil], col, s)
    def lisa(P, c):
        """tira sin luz (lo negro): c un color o uno por vertice"""
        Sa.malla(0, -1, np.asarray(P, np.float64), np.asarray(c, np.uint32) if isinstance(c, (list, tuple)) else c)
    def lisa2(A, Bp, ca, cb=None):
        A = np.asarray(A, np.float64); Bp = np.asarray(Bp, np.float64); n = len(A); P = np.empty((2 * n, 3)); P[0::2] = A; P[1::2] = Bp
        ca = ca if isinstance(ca, (list, tuple)) else [ca] * n; cb = ca if cb is None else (cb if isinstance(cb, (list, tuple)) else [cb] * n)
        c = np.empty(2 * n, np.uint32); c[0::2] = ca; c[1::2] = cb
        Sa.malla(0, -1, P, c)
    des = [float(x) for x in cfg.get('asiento', (0.0, 0.0, 0.0, 1.0))[:3]]
    base = cfg.get('asiento_base', ASIENTO_BASE)
    cx, Yd, zs = base[0][0] + des[0], base[0][1] + des[1], base[0][2] + des[2]      # el origen del piloto (el asiento del otro, su espejo)
    xp, xs = 0.74, 0.70                                         # media anchura de los costados / de la bandeja
    yf, yp, yb = 0.235, 0.875, 0.855                            # suelo, borde de los costados (bajo la ventanilla), bandeja
    yt = yf + 0.012                                             # hasta donde baja el tapizado (el suelo va por debajo)
    zc, zd, zw, zr, zf = -0.54, -0.27, 0.74, 0.84, 2.00         # base del parabrisas, frente del salpicadero, pared trasera, bandeja (de, a)
    # ---------------- suelo, salpicadero (tapa, visera, frente, bajo y hueco de los pies) y costados
    N0, N1, N2, N3 = gris(8, 2), gris(15, 2), gris(24, 3), gris(40, 5)
    # (el suelo, 4 mm por debajo de donde acaba el tapizado y algo mas ancho: por debajo del coche, en un vuelco, lo tapa)
    lisa2([(-xp - 0.015, yf - 0.004, zd - 0.18), (-xp - 0.015, yf - 0.004, zw + 0.03)], [(xp + 0.015, yf - 0.004, zd - 0.18), (xp + 0.015, yf - 0.004, zw + 0.03)], [gris(14), gris(26, 2)])
    yd0 = min(0.90, min(techo(zc, x) for x in (0.0, 0.35, xs)) - 0.03)
    pf = [(zc, yd0), (zd, 0.905), (zd + 0.015, 0.72), (zd - 0.13, 0.64), (zd - 0.17, yf)]
    lisa2([(-xp, y, z) for z, y in pf], [(xp, y, z) for z, y in pf], [N1, N3, N2, N0, N0])
    for sg in (-1, 1):                                          # paneles de puerta: banda alta tostada, reposabrazos, y lo de abajo oscuro
        x = sg * xp; z0, z1 = zd - 0.17, zw
        def fila(xx, yy): return [(sg * xx, yy, z0), (sg * xx, yy, z1)]
        cinta(fila(xp, yp), fila(xp, 0.625), TOSTADO, 0.85, 0.6)
        cinta(fila(xp, 0.625), fila(xp - 0.055, 0.61), BEIGE, 1.0)
        cinta(fila(xp - 0.055, 0.61), fila(xp - 0.04, 0.54), CUERO, 0.55, 0.35)
        cinta(fila(xp - 0.04, 0.54), fila(xp, yt), MARRON, 0.5, 0.25)
    # ---------------- el cuadro encendido, en el frente del salpicadero bajo la visera (por la luneta se ve entre los
    # asientos, como en la referencia): la region 'mini' del atlas; sin luz del coche (emite: no se apaga de noche)
    at = Sa.textura_rgba('cuadro', textura(), 0, 1); r = REG['mini']
    q = np.array([(-0.63, 0.742, zd + 0.021), (0.41, 0.742, zd + 0.021), (-0.63, 0.895, zd + 0.008), (0.41, 0.895, zd + 0.008)])
    Sa.malla(0, at, q, 0xFFFFFFFF, np.array([(r[0] / 256, r[3] / 128), (r[2] / 256, r[3] / 128), (r[0] / 256, r[1] / 128), (r[2] / 256, r[1] / 128)]))
    # ---------------- consola central: sube al salpicadero por delante, la palanca, y el reposabrazos entre los respaldos
    wc = 0.085; pc = [(zd + 0.015, 0.63), (zd + 0.20, 0.50), (zs - 0.26, 0.47), (zs - 0.08, 0.47), (zs - 0.08, 0.525), (zs + 0.22, 0.525), (zs + 0.24, yt)]
    lisa2([(-wc, y, z) for z, y in pc[:4]], [(wc, y, z) for z, y in pc[:4]], [N3, N2, N2, N2])
    cinta([(-wc, y, z) for z, y in pc[3:]], [(wc, y, z) for z, y in pc[3:]], CUERO, [0.4, 0.95, 0.95, 0.4])
    for sg in (-1, 1): lisa2([(sg * wc, y, z) for z, y in pc], [(sg * wc, yf, z) for z, y in pc], N2, N0)
    for k, reg in enumerate(('teclas', 'teclas2')):             # las dos botoneras encendidas de la consola (emiten)
        r = REG[reg]; xa, xb = (-0.075, -0.008) if k == 0 else (0.008, 0.075)
        def pt(t, x): return (x, pc[0][1] + (pc[1][1] - pc[0][1]) * t + 0.006, pc[0][0] + (pc[1][0] - pc[0][0]) * t + 0.004)
        Sa.malla(0, at, np.array([pt(0.88, xa), pt(0.88, xb), pt(0.22, xa), pt(0.22, xb)]), 0xFFFFFFFF,
                 np.array([(r[0] / 256, r[3] / 128), (r[2] / 256, r[3] / 128), (r[0] / 256, r[1] / 128), (r[2] / 256, r[1] / 128)]))
    zp = zs - 0.19                                              # la palanca: un vastago y su pomo
    lisa([(-0.012, 0.47, zp), (0.012, 0.47, zp), (-0.012, 0.57, zp - 0.03), (0.012, 0.57, zp - 0.03)], N3)   # (Rev 2.15.43: hasta el pomo, sin hueco)
    lisa([(-0.028, 0.555, zp - 0.045), (0.028, 0.555, zp - 0.045), (-0.028, 0.60, zp), (0.028, 0.60, zp)], [N2, N2, gris(70, 6), gris(70, 6)])
    # ---------------- asientos de respaldo alto con el reposacabezas integrado
    wa, wl = 0.25, 0.19                                         # media anchura, y la del panel central (lo demas, los laterales)
    yc0 = 0.27                                                  # banqueta: atras; el borde de delante, segun las piernas de cada uno
    # el frente del respaldo (z, y), 1,5 cm por detras de la espalda del piloto en su postura de conducir, y su espalda
    fr = [(zs + 0.03, yc0), (zs + 0.10, Yd - 0.12), (zs + 0.155, Yd + 0.02), (zs + 0.19, Yd + 0.16), (zs + 0.205, Yd + 0.30)]
    es = [(zs + 0.17, yf + 0.015), (zs + 0.245, Yd - 0.10), (zs + 0.29, Yd + 0.10), (zs + 0.30, Yd + 0.30)]
    # de los hombros arriba (media anchura, z del frente, z de la espalda, y): hombro, cuello, reposacabezas y su canto
    ar = [(wa, zs + 0.205, zs + 0.30, Yd + 0.30), (0.11, zs + 0.21, zs + 0.30, Yd + 0.36), (0.10, zs + 0.212, zs + 0.298, Yd + 0.44), (0.075, zs + 0.215, zs + 0.29, Yd + 0.475)]
    sal = [0.0, 0.035, 0.04, 0.03, 0.0]                         # lo que salen los laterales del respaldo hacia delante
    for c0, yc1 in ((cx, Yd - 0.215), (-cx, 0.30)):             # (el piloto lleva las rodillas altas; la acompanante, las piernas estiradas)
        def X(dx): return c0 + dx
        # banqueta: panel central con su pliegue, laterales mas altos, frente y faldones
        bq = [(zs - 0.38, yc1), (zs - 0.36, yc1 + 0.012), (zs - 0.15, yc0 + (yc1 - yc0) * 0.3), (zs + 0.03, yc0)]
        banda(bq, X(-wl), X(wl), BEIGE, [0.55, 1.0, 0.9, 0.4])
        for sg in (-1, 1):
            cinta([(X(sg * wl), y, z) for z, y in bq], [(X(sg * wa), y + (0.035 if 0 < i < 3 else 0.02), z) for i, (z, y) in enumerate(bq)], TOSTADO, 0.35, [0.7, 0.95, 0.95, 0.6])
            if not ligero: cinta([(X(sg * wa), y + 0.035, z) for z, y in bq[1:]], [(X(sg * wa), yt, z) for z, y in bq[1:]], CUERO, 0.6, 0.3)
        cinta([(X(-wa), yc1, zs - 0.38), (X(wa), yc1, zs - 0.38)], [(X(-wa), yt, zs - 0.39), (X(wa), yt, zs - 0.39)], CUERO, 0.55, 0.3)
        # respaldo por delante: panel central con pliegues y laterales que salen
        banda(fr, X(-wl), X(wl), BEIGE, [0.35, 0.9, 0.55, 0.9, 0.6])
        for sg in (-1, 1):
            cinta([(X(sg * wl), y, z) for z, y in fr], [(X(sg * wa), y, z - d) for (z, y), d in zip(fr, sal)], TOSTADO, 0.4, [0.5, 0.85, 0.9, 0.85, 0.65])
        # de los hombros arriba, por delante y por detras; y la espalda
        P = []; s = []
        for (w, z0, z1, y), sh in zip(ar, (0.6, 0.45, 0.9, 0.75)): P += [(X(-w), y, z0), (X(w), y, z0)]; s += [sh, sh]
        Sa.malla(0, -1, np.array(P), BEIGE, esp=(1, -1, BEIGE), vd=vd_de(s))
        P = [(X(-wa), y, z) for z, y in es[:3]] ; Q = [(X(wa), y, z) for z, y in es[:3]]
        P += [(X(-w), y, z1) for w, z0, z1, y in ar]; Q += [(X(w), y, z1) for w, z0, z1, y in ar]
        cinta(P, Q, TOSTADO, [0.35, 0.62, 0.78, 0.85, 0.55, 0.9, 0.95])
        # el panel de la espalda (el bolsillo) y la rejilla del reposacabezas, 5 mm por fuera
        def esp(t, k): return (es[k][1] + (es[k + 1][1] - es[k][1]) * t, es[k][0] + (es[k + 1][0] - es[k][0]) * t + 0.005)
        (ya, za), (yb2, zb) = esp(0.12, 1), esp(0.9, 1)
        cinta([(X(-0.17), ya, za), (X(-0.17), yb2, zb)], [(X(0.17), ya, za), (X(0.17), yb2, zb)], CUERO, [0.5, 0.75])
        (w1, _, z1, y1), (w2, _, z2, y2) = ar[1], ar[2]
        cinta([(X(-0.07), y1 + 0.014, z1 + 0.005), (X(-0.07), y2 - 0.012, z2 + 0.005)], [(X(0.07), y1 + 0.014, z1 + 0.005), (X(0.07), y2 - 0.012, z2 + 0.005)], MARRON, [0.3, 0.5])
        # cantos: los dos lados del respaldo, y el contorno de hombros y reposacabezas (de un hombro al otro)
        for sg in (-1, 1):
            A = [(X(sg * wa), y, z - d) for (z, y), d in zip(fr, sal)]
            em = ((es[1][0] + es[2][0]) * 0.5, (es[1][1] + es[2][1]) * 0.5)
            Bq = [(X(sg * wa), y, z) for z, y in (es[0], es[1], em, es[2], es[3])]
            cinta(A, Bq, CUERO, [0.4, 0.6, 0.65, 0.7, 0.75])
        A = [(X(-w), y, z0) for w, z0, z1, y in ar] + [(X(w), y, z0) for w, z0, z1, y in ar[::-1]]
        Bq = [(X(-w), y, z1) for w, z0, z1, y in ar] + [(X(w), y, z1) for w, z0, z1, y in ar[::-1]]
        cinta(A, Bq, TOSTADO, [0.9, 0.7, 0.75, 1.0, 1.0, 0.75, 0.7, 0.9])
    # ---------------- pared trasera (el respaldo de atras abatido) y la bandeja bajo la luneta
    banda([(zw, yt), (zr, yb)], -xs, xs, TOSTADO, [0.3, 0.7])
    # (su espalda, negra: por debajo del coche, en un vuelco, no se ve el tapizado por el hueco de detras de la placa de los bajos)
    lisa([(-xs - 0.02, yf - 0.004, zw + 0.02), (xs + 0.02, yf - 0.004, zw + 0.02), (-xs - 0.02, yb - 0.02, zr + 0.02), (xs + 0.02, yb - 0.02, zr + 0.02)], N0)
    # la bandeja: un trapecio (mas estrecha atras, como la luneta), cada esquina 4 cm por debajo del cristal
    xf = 0.60; q = [(-xs, zr), (xs, zr), (xf, zf), (-xf, zf)]
    q = [(x, min(yb, techo(z, x * 0.98) - 0.04, techo(z - 0.05, x * 0.9) - 0.04), z) for x, z in q]
    cinta([q[0], q[3]], [q[1], q[2]], TOSTADO, [0.9, 0.6])
    lisa([(x * 1.02, y - 0.012, z + (0.0 if z < 1.0 else 0.01)) for x, y, z in (q[0], q[1], q[3], q[2])], N0)     # (su cara de abajo, negra)
    def bj(u, v, dy=0.006):                                     # un punto de la bandeja (u a lo ancho, v a lo largo), algo por encima
        a = np.array(q[0]) + (np.array(q[1]) - q[0]) * u; b = np.array(q[3]) + (np.array(q[2]) - q[3]) * u; p = a + (b - a) * v
        return (p[0], p[1] + dy, p[2])
    cinta([bj(0.0, 0.0), bj(0.0, 0.035)], [bj(1.0, 0.0), bj(1.0, 0.035)], CUERO, 0.45)            # la junta con la pared
    cinta([bj(0.494, 0.035), bj(0.494, 1.0)], [bj(0.506, 0.035), bj(0.506, 1.0)], CUERO, 0.45)    # la junta central
    # ---------------- volante de yugo delante del piloto (donde lleva las manos en su postura de conducir) y su columna
    vy, vz, vx = Yd + 0.185, zs - 0.515, cx - 0.025; inc = 0.36   # centro (entre las dos manos) e inclinacion (la parte alta, hacia delante)
    def Yg(u, v, f=0.0): return (vx + u, vy + v * np.cos(inc) + f * np.sin(inc), vz - v * np.sin(inc) + f * np.cos(inc))
    G0, G1, G2 = gris(18, 3), gris(36, 4), gris(86, 8)
    lisa([Yg(-0.115, 0.05), Yg(0.115, 0.05), Yg(-0.10, 0.0), Yg(0.10, 0.0), Yg(-0.05, -0.075), Yg(0.05, -0.075)], [G2, G2, G1, G1, G0, G0])
    for sg in (-1, 1):
        lisa([Yg(sg * 0.10, -0.012), Yg(sg * 0.155, -0.02), Yg(sg * 0.10, 0.034), Yg(sg * 0.155, 0.03)], [G1, G1, G2, G2])
        lisa([Yg(sg * 0.148, -0.07, 0.004), Yg(sg * 0.186, -0.07, 0.004), Yg(sg * 0.148, 0.085, 0.004), Yg(sg * 0.186, 0.085, 0.004)], [G0, G0, G2, G2])
    lisa([(vx - 0.035, 0.80, zd + 0.01), (vx + 0.035, 0.80, zd + 0.01), Yg(-0.035, 0.012, -0.004), Yg(0.035, 0.012, -0.004)], [N0, N0, N2, N2])
    # ---------------- retrovisor interior, colgado bajo el borde del techo (por el parabrisas se ve su espalda)
    zm = -0.055; ym = min(techo(zm, 0.0), techo(zm - 0.03, 0.12)) - 0.045
    lisa([(-0.11, ym - 0.05, zm), (0.11, ym - 0.05, zm), (-0.11, ym, zm - 0.012), (0.11, ym, zm - 0.012)], [N1, N1, N3, N3])
    lisa([(-0.10, ym - 0.045, zm + 0.004), (0.10, ym - 0.045, zm + 0.004), (-0.10, ym - 0.005, zm - 0.008), (0.10, ym - 0.005, zm - 0.008)], [gris(46, 14), gris(46, 14), gris(96, 26), gris(96, 26)])
    lisa([(-0.012, ym - 0.012, zm - 0.007), (0.012, ym - 0.012, zm - 0.007), (-0.012, ym + 0.06, zm - 0.012), (0.012, ym + 0.06, zm - 0.012)], N3)   # (Rev 2.15.43) su brazo hasta el techo: no flota
    return dict(alfa=float(cfg.get('alfa', 0.6)), asiento=cfg.get('asiento', (0.0, 0.0, 0.0, 1.0)), ocupantes=bool(cfg.get('ocupantes')),
                animacion=cfg.get('animacion'), brillo=cfg.get('brillo'), brillo_noche=cfg.get('brillo_noche'),
                meta_sentados=bool(cfg.get('meta_sentados')))

# ------------------------------------------------------------------ el cuadro de la vista interior (vista 1)
# Atlas de 256x128 (ARGB1555, 64 KB de VRAM) dibujado aqui, sin fotos. Regiones (x0, y0, x1, y1), en texeles:
REG = {'izq': (0, 0, 112, 56), 'col': (112, 0, 144, 56), 'der': (144, 0, 256, 56), 'crt1': (0, 60, 64, 108), 'crt2': (64, 60, 128, 108),
       'botones': (128, 60, 208, 76), 'teclas': (208, 60, 232, 100), 'teclas2': (232, 60, 256, 100), 'mini': (128, 108, 224, 124),
       'emblema': (232, 104, 248, 120)}
# Huecos de lo animado dentro de su region (texeles de la region): lo dibujan mallas de KIT1 encima de la textura
H_DIG = (50, 7, 104, 31)          # los tres digitos de la velocidad (izq)
H_REV = (50, 37, 104, 44)         # la barra de revoluciones (izq)
H_VEL = (6, 6, 40, 50)          # tres columnas de barras con la velocidad (izq)
H_VOZ = (5, 16, 27, 50)         # el modulador de voz, tres columnas (col)
H_BAR = (66, 6, 108, 50)        # cuatro columnas de barras rojo / ambar / verde (der)

def _seg7(d, x, y, w, h, n, col, g=1):
    """un digito de 7 segmentos dibujado en la textura (lo fijo: consola del techo, el '00' del modulo derecho)"""
    S = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F][n]; m = h // 2
    R = [(x, y, x + w, y + g - 1), (x + w - g + 1, y, x + w, y + m), (x + w - g + 1, y + m, x + w, y + h), (x, y + h - g + 1, x + w, y + h),
         (x, y + m, x + g - 1, y + h), (x, y, x + g - 1, y + m), (x, y + m, x + w, y + m + g - 1)]
    for k in range(7):
        if (S >> k) & 1: d.rectangle(R[k], fill=col)

def textura():
    """el atlas (RGBA 256x128): los dos modulos de instrumentos y la columna central, los dos monitores de tubo con
    su marco gris (uno con la silueta del coche), la fila de botones rojos, las botoneras de teclas de colores, la
    consola del techo y el emblema del volante"""
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (256, 128), (5, 5, 7, 255)); d = ImageDraw.Draw(im)
    RJ, AM, VD, MAR = (255, 52, 24, 255), (255, 176, 24, 255), (48, 232, 72, 255), (58, 58, 66, 255)
    def caja(r, fondo=(12, 2, 2, 255)): d.rectangle([r[0], r[1], r[2] - 1, r[3] - 1], fill=fondo, outline=MAR)
    def hueco(reg, h, fondo=(3, 0, 0, 255)):
        x0, y0 = REG[reg][0], REG[reg][1]; d.rectangle([x0 + h[0] - 1, y0 + h[1] - 1, x0 + h[2], y0 + h[3]], fill=fondo, outline=(40, 10, 8, 255))
    # --- modulo izquierdo: digitos, barra de revoluciones, marcas y tres columnas de barras
    caja(REG['izq']); hueco('izq', H_DIG); hueco('izq', H_REV); hueco('izq', H_VEL)
    for x in range(50, 104, 4): d.point((x, 34), fill=AM)        # escala de la barra
    for i, c in enumerate((RJ, RJ, AM, AM, VD, VD, VD, AM, RJ)):  # fila de testigos fijos
        d.rectangle([50 + i * 6, 48, 53 + i * 6, 51], fill=tuple(int(v * (0.9 if i % 3 else 0.35)) for v in c[:3]) + (255,))
    d.rectangle([43, 8, 46, 10], fill=RJ); d.rectangle([43, 14, 46, 16], fill=AM)
    # --- columna central: dos pilotos y el modulador de voz
    caja(REG['col'], (8, 2, 2, 255)); hueco('col', H_VOZ)
    x0 = REG['col'][0]
    d.rectangle([x0 + 6, 5, x0 + 13, 10], fill=AM); d.rectangle([x0 + 18, 5, x0 + 25, 10], fill=(110, 16, 8, 255))
    # --- modulo derecho: grafica con reticula y cuatro columnas de barras
    caja(REG['der']); hueco('der', H_BAR); x0 = REG['der'][0]
    d.rectangle([x0 + 5, 5, x0 + 60, 41], fill=(2, 8, 4, 255), outline=(30, 60, 34, 255))
    for x in range(x0 + 12, x0 + 60, 8): d.line([(x, 6), (x, 40)], fill=(20, 70, 30, 255))
    for y in range(12, 41, 7): d.line([(x0 + 6, y), (x0 + 59, y)], fill=(20, 70, 30, 255))
    pts = [(x0 + 6 + k * 6, 38 - int(30 * (1 - 0.86 ** k))) for k in range(10)]
    d.line(pts, fill=RJ); d.line([(a, b + 6) for a, b in pts[:8]], fill=AM)
    for k in range(2): _seg7(d, x0 + 38 + k * 9, 9, 6, 10, 0, RJ, 2)
    for i in range(7): d.rectangle([x0 + 6 + i * 8, 46, x0 + 10 + i * 8, 49], fill=(VD if i < 4 else AM))
    # --- monitores de tubo: marco gris, pantalla azulada con barrido
    for k, reg in enumerate(('crt1', 'crt2')):
        x0, y0, x1, y1 = REG[reg]
        d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(96, 98, 104, 255), outline=(52, 54, 60, 255))
        d.rounded_rectangle([x0 + 5, y0 + 5, x1 - 6, y1 - 6], radius=5, fill=(40, 84, 168, 255), outline=(20, 24, 34, 255))
        for y in range(y0 + 7, y1 - 7, 2): d.line([(x0 + 7, y), (x1 - 8, y)], fill=(54, 104, 196, 255))
        if k == 0:                                               # la silueta del coche de perfil (morro a la izquierda)
            cx, cy = x0 + 8, y0 + 31; C = (224, 236, 255, 255)
            perfil = [(0, 0), (4, -3), (16, -5), (22, -11), (33, -11), (41, -5), (46, -4), (47, 0), (46, 3), (0, 3)]
            d.polygon([(cx + a, cy + b) for a, b in perfil], outline=C)
            for wx in (11, 37): d.ellipse([cx + wx - 4, cy - 1, cx + wx + 4, cy + 7], fill=(40, 84, 168, 255), outline=C)
            d.line([(cx + 18, cy - 5), (cx + 23, cy - 10), (cx + 31, cy - 10), (cx + 31, cy - 5)], fill=C)
            d.line([(x0 + 9, y0 + 10), (x0 + 30, y0 + 10)], fill=C)
        else:                                                    # lineas de texto
            for j, w in enumerate((40, 30, 44, 22, 36, 28, 40)): d.line([(x0 + 10, y0 + 10 + j * 4), (x0 + 10 + w, y0 + 10 + j * 4)], fill=(210, 226, 255, 255))
    # --- fila de botones rojos cuadrados (encendidos)
    x0, y0, x1, y1 = REG['botones']; d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(14, 14, 16, 255))
    for i in range(5):
        bx = x0 + 2 + i * 16; d.rectangle([bx, y0 + 2, bx + 11, y0 + 13], fill=(200, 16, 12, 255), outline=(70, 8, 6, 255))
        d.rectangle([bx + 3, y0 + 5, bx + 8, y0 + 10], fill=(255, 120, 90, 255))
    # --- botoneras verticales: 2 columnas x 6 teclas de colores
    for reg, cols in (('teclas', ((255, 214, 40), (255, 60, 30), (60, 230, 80), (240, 240, 240), (255, 150, 20), (255, 214, 40))),
                      ('teclas2', ((255, 214, 40), (255, 214, 40), (255, 150, 20), (255, 60, 30), (60, 230, 80), (240, 240, 240)))):
        x0, y0, x1, y1 = REG[reg]; d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(16, 16, 18, 255), outline=MAR)
        for j in range(6):
            for i in range(2):
                c = cols[(j + i * 2) % 6]; d.rectangle([x0 + 3 + i * 10, y0 + 3 + j * 6, x0 + 10 + i * 10, y0 + 6 + j * 6], fill=c + (255,))
    # --- el cuadro en pequeno, encendido (96x16): lo que se ve del salpicadero DESDE FUERA por la luneta (exterior)
    x0, y0, x1, y1 = REG['mini']; d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(6, 3, 3, 255))
    for k, n in enumerate((0, 8, 8)): _seg7(d, x0 + 3 + k * 6, y0 + 3, 4, 8, n, RJ)
    for i in range(5):
        for j in range(4): d.rectangle([x0 + 24 + i * 3, y0 + 12 - j * 3, x0 + 25 + i * 3, y0 + 13 - j * 3], fill=(VD, VD, AM, RJ)[j] if j <= (3, 1, 2, 3, 2)[i] else (20, 10, 6, 255))
    for j in range(5): d.rectangle([x0 + 43, y0 + 3 + j * 2, x0 + 43 + (5, 3, 5, 2, 4)[j], y0 + 3 + j * 2], fill=RJ)
    d.rectangle([x0 + 52, y0 + 3, x0 + 62, y0 + 12], fill=(4, 30, 10, 255)); d.line([(x0 + 53, y0 + 11), (x0 + 57, y0 + 6), (x0 + 61, y0 + 5)], fill=RJ)
    for i in range(4):
        for j in range(5): d.rectangle([x0 + 65 + i * 3, y0 + 12 - j * 2, x0 + 66 + i * 3, y0 + 12 - j * 2], fill=(VD, VD, AM, AM, RJ)[j] if j <= (4, 2, 3, 1)[i] else (20, 10, 6, 255))
    for k in range(2): d.rectangle([x0 + 78 + k * 8, y0 + 3, x0 + 84 + k * 8, y0 + 9], fill=(70, 130, 255, 255))
    for k in range(3): d.rectangle([x0 + 79 + k * 5, y0 + 11, x0 + 81 + k * 5, y0 + 13], fill=(255, 40, 30, 255))
    # --- emblema del volante: redondo, rojo
    x0, y0, x1, y1 = REG['emblema']; d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(22, 22, 26, 255))
    d.ellipse([x0 + 1, y0 + 1, x1 - 2, y1 - 2], fill=(150, 14, 10, 255), outline=(60, 60, 66, 255))
    d.ellipse([x0 + 4, y0 + 4, x1 - 5, y1 - 5], outline=(240, 80, 60, 255)); d.line([(x0 + 5, y0 + 9), (x0 + 10, y0 + 6)], fill=(240, 120, 100, 255))
    return np.asarray(im, np.uint8).copy()

SEGS = {   # segmento -> rectangulo (x0, y0, x1, y1) en una celda de 1 x 1,8 (a arriba ... g en medio)
    0: (0.12, 1.62, 0.88, 1.80), 1: (0.82, 0.96, 1.00, 1.70), 2: (0.82, 0.10, 1.00, 0.84), 3: (0.12, 0.00, 0.88, 0.18),
    4: (0.00, 0.10, 0.18, 0.84), 5: (0.00, 0.96, 0.18, 1.70), 6: (0.12, 0.81, 0.88, 0.99)}

def _tira_cuads(R):
    """varios cuadrilateros [(a, b, c, d)] en una sola tira con triangulos degenerados entre ellos"""
    P = []
    for i, (a, b, c, d) in enumerate(R):
        q = [a, b, d, c]
        if i: P += [P[-1], q[0]]
        P += q
    return np.array(P, np.float64)

class Panel:
    """una region del atlas puesta en un cuadrilatero plano (abajo-izquierda, abajo-derecha, arriba-derecha, arriba-
    izquierda): pasa de texeles de la region (x a la derecha, y hacia abajo) a 3D, `fuera` m hacia el ojo"""
    def __init__(s, reg, P4, ojo):
        s.r = REG[reg]; s.P = [np.array(p, float) for p in P4]
        n = np.cross(s.P[1] - s.P[0], s.P[3] - s.P[0]); n /= np.linalg.norm(n)
        if n @ (np.array(ojo) - s.P[0]) < 0: n = -n
        s.n = n
    def en(s, x, y, fuera=0.003):
        u = x / (s.r[2] - s.r[0]); v = 1.0 - y / (s.r[3] - s.r[1])
        a = s.P[0] + (s.P[1] - s.P[0]) * u; b = s.P[3] + (s.P[2] - s.P[3]) * u
        return a + (b - a) * v + s.n * fuera
    def rect(s, x0, y0, x1, y1, fuera=0.003): return (s.en(x0, y1, fuera), s.en(x1, y1, fuera), s.en(x1, y0, fuera), s.en(x0, y0, fuera))
    def uv(s):
        x0, y0, x1, y1 = s.r; return [(x0 / 256, y1 / 128), (x1 / 256, y1 / 128), (x1 / 256, y0 / 128), (x0 / 256, y0 / 128)]

def hace(ojo):
    """devuelve interior(Sa, B, pz): anade el habitaculo de la vista 1 al modelo Sa (conv_stl_coche.Sal), pone el pivote
    del volante en pz y devuelve las banderas de KIT1. Encuadre de la vista 1 (medido en Flycast): desde el ojo se ve
    hasta ~0,86 a los lados y ~0,67 arriba y abajo por metro hacia delante; el cuentarrevoluciones del HUD tapa la
    esquina de abajo a la izquierda. Nada lleva la luz del coche: los paneles EMITEN (no se oscurecen de noche ni en los
    tuneles); el grupo 8 (G_INT_NOCHE) es el resplandor que solo se dibuja de noche o en tunel"""
    ex, ey, ez = (float(x) for x in ojo)
    def E(dx, dy, df): return np.array([ex + dx, ey + dy, ez - df])         # desde el ojo: derecha, arriba, delante
    def C(x, dy, df): return np.array([x, ey + dy, ez - df])                # x del coche
    def interior(Sa, B, pz):
        kw = dict(pieza=P_INTERIOR, grupo=G_INTERIOR)
        def cuad(P4, c, tex=-1, uv=None, **k2):
            o = [0, 1, 3, 2]; k = dict(kw); k.update(k2)
            Sa.malla(k.pop('lista', 0), tex, np.array(P4)[o], np.array(c, np.uint32)[o] if isinstance(c, (list, tuple)) else c, None if uv is None else np.array(uv)[o], **k)
        def anim(R, can, on, off, gan=None):
            """cuadrilateros animados de KIT1 en una tira: can[i] el canal de cada uno"""
            P = _tira_cuads(R); ch = []; ga = []
            for i, c in enumerate(can):
                n = (2 if i else 0) + 4; ch += [c] * n; ga += [255 if gan is None else gan[i]] * n
            Sa.malla(0, -1, P, off, kit=(ch, ga, on, off), **kw)
        NG, GR, GC, GL = 0xFF09090B, 0xFF151518, 0xFF22222A, 0xFF34343E
        an = float(np.abs(B['V'][:, 0]).max()) if len(B['V']) else 0.9
        an = min(an, 0.95)
        a = Sa.textura_rgba('cuadro', textura(), 0, 1)             # (RGB565, opaca: 64 KB)
        # --- salpicadero: tapa hasta el parabrisas y frente
        cuad([C(-an, -0.215, 1.05), C(an, -0.215, 1.05), C(an, -0.235, 0.66), C(-an, -0.235, 0.66)], [GR, GR, NG, NG])
        cuad([C(-an, -0.235, 0.66), C(an, -0.235, 0.66), C(an, -0.80, 0.50), C(-an, -0.80, 0.50)], [GR, GR, NG, NG])
        # --- la capilla: dos modulos y la columna central, en abanico hacia el ojo, con visera
        y0, y1 = -0.262, -0.138
        def cara(xa, xb, fa0, fa1, fb0, fb1): return [E(xa, y0, fa0), E(xb, y0, fb0), E(xb, y1, fb1), E(xa, y1, fa1)]
        pI = Panel('izq', cara(-0.285, -0.036, 0.545, 0.595, 0.575, 0.625), ojo)
        pC = Panel('col', cara(-0.036, 0.036, 0.575, 0.625, 0.575, 0.625), ojo)
        pD = Panel('der', cara(0.036, 0.285, 0.575, 0.625, 0.545, 0.595), ojo)
        for p in (pI, pC, pD): cuad(p.P, 0xFFFFFFFF, a, p.uv())
        vis = [E(-0.305, y1, 0.585), E(-0.036, y1, 0.625), E(0.036, y1, 0.625), E(0.305, y1, 0.585)]
        vis2 = [q + (0, 0.016, 0.085) for q in vis]              # (hacia el ojo: +z)
        for k in range(3): cuad([vis[k], vis[k + 1], vis2[k + 1], vis2[k]], [NG, NG, GL, GL])
        for sg, q, q2 in ((-1, vis[0], vis2[0]), (1, vis[3], vis2[3])):
            cuad([E(sg * 0.285, y0, 0.545), E(sg * 0.305, y0 - 0.01, 0.50), q2, q], [NG, NG, GL, GC])
        # --- lo animado de los modulos (KIT1)
        x0, yy0, x1, yy1 = H_DIG; alto = (yy1 - yy0) * 0.86; cel = alto / 1.8; paso = (x1 - x0) / 3.0; R = []; can = []
        for dg in range(3):
            bx = x0 + paso * dg + (paso - cel) * 0.5; by = yy1 - (yy1 - yy0 - alto) * 0.5
            for sgm in range(7):
                sx0, sy0, sx1, sy1 = SEGS[sgm]
                R.append(pI.rect(bx + sx0 * cel, by - sy1 * cel, bx + sx1 * cel, by - sy0 * cel)); can.append(32 + 7 * dg + sgm)
        anim(R, can, 0xFFFF3418, 0xFF2A0402)
        x0, yy0, x1, yy1 = H_REV
        anim([pI.rect(x0 + (x1 - x0) * (i + 0.12) / 16, yy0 + 1, x0 + (x1 - x0) * (i + 0.88) / 16, yy1 - 1) for i in range(16)],
             [64 + i for i in range(16)], 0xFFFF4010, 0xFF240402)
        def columnas(p, h, ncol, canal, desfase=0, nseg=8):
            """columnas de `nseg` barras (abajo verde, luego ambar, arriba rojo): una malla por color"""
            x0, yy0, x1, yy1 = h; aw = (x1 - x0) / ncol; ah = (yy1 - yy0) / nseg
            for col, on, off in (((0, 1, 2), 0xFF30E848, 0xFF04200A), ((3, 4, 5), 0xFFFFB018, 0xFF2A1802), ((6, 7), 0xFFFF3418, 0xFF2A0402)):
                R = []; can = []
                for c in range(ncol):
                    for i in col:
                        if i >= nseg: continue
                        R.append(p.rect(x0 + aw * (c + 0.14), yy1 - ah * (i + 0.86), x0 + aw * (c + 0.86), yy1 - ah * (i + 0.14)))
                        can.append(canal(c, i))
                anim(R, can, on, off)
        columnas(pI, H_VEL, 3, lambda c, i: 80 + min(7, i + c))                      # con la velocidad (cada columna, un paso antes)
        columnas(pD, H_BAR, 4, lambda c, i: (64 + 2 * i + c if c < 2 else 88 + min(7, i + (c - 2) * 2)))   # revoluciones y voz
        x0, yy0, x1, yy1 = H_VOZ; aw = (x1 - x0) / 3; ah = (yy1 - yy0) / 8; R = []; can = []
        for c in range(3):                                         # el modulador de voz: barras rojas desde el centro
            for i in range(4):
                for sg in (-1, 1):
                    ym = (yy0 + yy1) * 0.5 + sg * ah * (i + 0.5)
                    R.append(pC.rect(x0 + aw * (c + 0.12), ym - ah * 0.36, x0 + aw * (c + 0.88), ym + ah * 0.36)); can.append(88 + min(7, 2 * i + (0 if c == 1 else 2)))
        anim(R, can, 0xFFFF2C14, 0xFF200402)
        x0 = 6; anim([pC.rect(18, 5, 26, 11)], [112], 0xFFFF3018, 0xFF300604)      # el piloto rojo de la columna, intermitente
        # --- a la derecha: dos monitores de tubo con su caja gris, y debajo la fila de botones rojos
        for i, reg in enumerate(('crt1', 'crt2')):
            xa = 0.315 + 0.115 * i; xb = xa + 0.105; fa, fb = 0.64 - 0.02 * i, 0.63 - 0.02 * i
            p = Panel(reg, [E(xa, -0.230, fa - 0.01), E(xb, -0.230, fb - 0.01), E(xb, -0.150, fb + 0.02), E(xa, -0.150, fa + 0.02)], ojo)
            cuad(p.P, 0xFFFFFFFF, a, p.uv())
            cuad([p.P[3], p.P[2], p.P[2] + (0, 0.012, 0.07), p.P[3] + (0, 0.012, 0.07)], [0xFF3A3A40, 0xFF3A3A40, 0xFF5C5C64, 0xFF5C5C64])   # la tapa de la caja
            if i == 1: anim([p.rect(46, 34, 52, 37)], [113], 0xFFFFFFFF, 0xFF3668C4)   # el cursor del texto
        pB = Panel('botones', [E(0.315, -0.290, 0.61), E(0.535, -0.290, 0.57), E(0.535, -0.246, 0.585), E(0.315, -0.246, 0.625)], ojo)
        cuad(pB.P, 0xFFFFFFFF, a, pB.uv())
        anim([pB.rect(2 + 16 * i + 3, 5, 2 + 16 * i + 9, 11) for i in (1, 3)], [114, 116], 0xFFFFD0B0, 0xFFE04030)
        # --- botoneras verticales de teclas a los lados del volante (la izquierda queda bajo el cuentarrevoluciones del HUD)
        for sg, reg in ((-1, 'teclas'), (1, 'teclas2')):
            xa, xb = (0.235, 0.305) if sg > 0 else (-0.305, -0.235)
            p = Panel(reg, [E(xa, -0.372, 0.50), E(xb, -0.372, 0.50), E(xb, -0.272, 0.54), E(xa, -0.272, 0.54)], ojo)
            cuad(p.P, 0xFFFFFFFF, a, p.uv())
            anim([p.rect(3 + 10 * i, 3 + 6 * j, 11 + 10 * i, 7 + 6 * j) for i, j in ((0, 1), (1, 4))], [115 + (sg > 0), 117 + (sg > 0)], 0xFFFFFFFF, 0xFF806010)
        # --- montantes del parabrisas y borde del techo (negro liso: encima va el HUD del juego; sin consola de techo)
        for sg in (-1, 1):
            cuad([C(sg * (an - 0.05), -0.24, 1.02), C(sg * (an + 0.03), -0.24, 0.95), C(sg * (an - 0.17), 0.16, 0.24), C(sg * (an - 0.25), 0.16, 0.31)], [GR, NG, NG, GR])
        cuad([C(-an, 0.175, 0.36), C(an, 0.175, 0.36), C(an, 0.22, 0.10), C(-an, 0.22, 0.10)], [GR, GR, NG, NG])
        # --- el capo negro por encima del salpicadero (dos mitades: el lomo del centro algo mas claro, como un reflejo) y
        # el retrovisor interior arriba a la derecha (un espejo liso con su marco; debajo de los rotulos del HUD)
        CP0, CP1, CP2 = 0xFF0B0C10, 0xFF2A3242, 0xFF55657E
        for sg in (-1, 1):
            cuad([C(0.0, -0.212, 1.06), C(sg * an * 0.97, -0.222, 1.06), C(sg * an * 0.84, -0.335, 2.7), C(0.0, -0.315, 2.7)], [CP1, CP0, CP1, CP2])
        cuad([E(0.245, 0.100, 0.52), E(0.415, 0.100, 0.50), E(0.415, 0.160, 0.50), E(0.245, 0.160, 0.52)], NG)
        cuad([E(0.252, 0.106, 0.515), E(0.408, 0.106, 0.495), E(0.408, 0.154, 0.495), E(0.252, 0.154, 0.515)], [0xFF1E242C, 0xFF1A2028, 0xFF566476, 0xFF66788E])
        cuad([E(0.318, 0.158, 0.512), E(0.342, 0.158, 0.508), E(0.338, 0.215, 0.44), E(0.322, 0.215, 0.44)], NG)
        # --- el resplandor de noche (grupo 8, aditivo): azul violeta sobre la tapa y rojizo bajo la capilla
        luz = Sa.textura_rgba('luz', np.full((8, 8, 4), 255, np.uint8), 2, 1, 0x400)
        kn = dict(pieza=P_INTERIOR, grupo=8, lista=2)
        cuad([C(-an, -0.214, 1.04), C(an, -0.214, 1.04), C(an, -0.232, 0.67), C(-an, -0.232, 0.67)], [0xFF000000, 0xFF000000, 0xFF241A4C, 0xFF241A4C], luz, np.zeros((4, 2)), **kn)
        cuad([E(-0.30, -0.36, 0.52), E(0.62, -0.36, 0.50), E(0.62, -0.262, 0.545), E(-0.30, -0.262, 0.545)], [0xFF000000, 0xFF000000, 0xFF3A0C10, 0xFF3A0C10], luz, np.zeros((4, 2)), **kn)
        # --- volante de yugo (pieza 1), en el marco de su pivote: el plano del volante es xy, el eje de giro z
        # En pantalla: el escudo por debajo de los modulos (los digitos y la grafica quedan libres), las empunaduras
        # abiertas a los lados, delante de las columnas de barras. Local: x a la derecha, y arriba, +z hacia el conductor
        pz[P_VOLANTE] = (ex, ey - 0.302, ez - 0.455, -0.42, 0.0)
        kv = dict(pieza=P_VOLANTE)
        def cv(pts, c, z=0.0, tex=-1, uv=None):
            o2 = [0, 1, 3, 2]; Sa.malla(0, tex, np.array([(x, y, z) for x, y in pts])[o2], np.array(c, np.uint32)[o2] if isinstance(c, list) else c,
                                        None if uv is None else np.array(uv)[o2], **kv)
        Y0, Y1, FILO = 0xFF0A0A0C, 0xFF1C1C22, 0xFF5A5A68
        for sg in (-1, 1):
            # brazo del escudo a la empunadura, y la empunadura vertical (negra) con un filo de luz por dentro y arriba
            q = [(sg * 0.10, -0.010), (sg * 0.188, -0.020), (sg * 0.188, 0.022), (sg * 0.10, 0.036)]
            cv(q if sg > 0 else [q[1], q[0], q[3], q[2]], [Y0, Y0, Y1, Y1])
            xa, xb = (0.184, 0.222) if sg > 0 else (-0.222, -0.184)
            cv([(xa, -0.070), (xb, -0.070), (xb, 0.086), (xa, 0.086)], [Y0, Y0, Y1, Y1], 0.004)
            xi = xa if sg > 0 else xb
            cv([(xi - 0.003, -0.066), (xi + 0.003, -0.066), (xi + 0.003, 0.086), (xi - 0.003, 0.086)], FILO, 0.006)
            cv([(xa, 0.083), (xb, 0.083), (xb, 0.090), (xa, 0.090)], FILO, 0.006)
        # la pieza central: un escudo negro (trapecio ancho arriba que se cierra hacia abajo) con el canto de arriba claro
        Sa.malla(0, -1, np.array([(-0.125, 0.056, 0.002), (0.125, 0.056, 0.002), (-0.110, 0.008, 0.002), (0.110, 0.008, 0.002),
                                  (-0.055, -0.080, 0.002), (0.055, -0.080, 0.002)]), np.array([Y1, Y1, Y1, Y1, Y0, Y0], np.uint32), **kv)
        cv([(-0.125, 0.052), (0.125, 0.052), (0.125, 0.058), (-0.125, 0.058)], FILO, 0.004)
        r = REG['emblema']; e = 0.022                               # el emblema redondo rojo
        cv([(-e, 0.020 - e), (e, 0.020 - e), (e, 0.020 + e), (-e, 0.020 + e)], 0xFFFFFFFF, 0.006, a,
           [(r[0] / 256, r[3] / 128), (r[2] / 256, r[3] / 128), (r[2] / 256, r[1] / 128), (r[0] / 256, r[1] / 128)])
        return KIT_VOLANTE
    return interior
