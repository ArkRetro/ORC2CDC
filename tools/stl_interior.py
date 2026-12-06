#!/usr/bin/env python3
"""stl_interior.py: el habitaculo de la vista interior (vista 1) del coche de tools/conv_stl_coche.py. El STL es macizo
(no tiene interior), asi que se hace aqui, alrededor del ojo de la vista interior del modelo (tabla CAM1 de PARAM.DAT,
la que usa demo/camara.c): salpicadero negro, cuadro de instrumentos con una textura pequena dibujada aqui (rejilla,
barras; 128x64), los tres digitos rojos de 7 segmentos de la velocidad y la barra de revoluciones (mallas animadas de
KIT1: la demo les pone el color en cada cuadro), dos monitores, los montantes y el borde del techo, y el volante de
yugo (pieza 1: gira con la direccion como el de los Ferrari; con la bandera 2 de KIT1 solo se dibuja en esta vista).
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

def textura():
    """el atlas de 128x64 (RGBA): arriba el cuadro (128x40), abajo los dos monitores (64x24 cada uno)"""
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (128, 64), (6, 6, 8, 255)); d = ImageDraw.Draw(im)
    # cuadro: tres pantallas con marco
    for x0, x1 in ((2, 38), (42, 86), (90, 126)):
        d.rectangle([x0, 2, x1, 37], fill=(10, 2, 2, 255), outline=(40, 40, 46, 255))
        for x in range(x0 + 4, x1, 6): d.line([(x, 4), (x, 35)], fill=(34, 8, 6, 255))      # reticula fina
        for y in range(7, 36, 6): d.line([(x0 + 2, y), (x1 - 2, y)], fill=(34, 8, 6, 255))
    # izquierda: vumetros verticales rojos y ambar
    for i, h in enumerate((20, 26, 14, 23, 9)):
        c = (230, 40, 16, 255) if i % 2 == 0 else (240, 150, 20, 255)
        for y in range(34, 34 - h, -3): d.rectangle([6 + i * 6, y - 1, 9 + i * 6, y], fill=c)
    # centro: el hueco de los digitos (negro) y, debajo, una linea de marcas
    d.rectangle([46, 10, 82, 30], fill=(4, 0, 0, 255))
    for x in range(46, 83, 4): d.point((x, 33), fill=(200, 40, 20, 255))
    # derecha: barras horizontales
    for i, w in enumerate((28, 18, 24, 12, 30, 20)):
        c = (230, 40, 16, 255) if i < 4 else (240, 150, 20, 255)
        d.rectangle([94, 6 + i * 5, 94 + w, 8 + i * 5], fill=c)
    # monitores: azul oscuro con un barrido claro y una figura
    for x0 in (0, 64):
        d.rectangle([x0 + 1, 41, x0 + 62, 62], fill=(8, 14, 30, 255), outline=(44, 44, 50, 255))
        for y in range(43, 62, 2): d.line([(x0 + 3, y), (x0 + 60, y)], fill=(14, 24, 48, 255))
    d.polygon([(14, 56), (22, 49), (40, 48), (50, 53), (48, 57), (16, 58)], fill=(90, 120, 170, 255))   # un coche de perfil
    d.ellipse([84, 46, 104, 58], outline=(120, 150, 200, 255)); d.line([(94, 46), (94, 58)], fill=(120, 150, 200, 255))
    d.line([(84, 52), (104, 52)], fill=(120, 150, 200, 255))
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

def hace(ojo):
    """devuelve interior(Sa, B, pz): anade el habitaculo al modelo Sa (conv_stl_coche.Sal), pone el pivote del volante
    en pz y devuelve las banderas de KIT1"""
    ex, ey, ez = (float(x) for x in ojo)
    def E(dx, dy, df): return np.array([ex + dx, ey + dy, ez - df])         # desde el ojo: derecha, arriba, delante
    def C(x, dy, df): return np.array([x, ey + dy, ez - df])                # x del coche
    def interior(Sa, B, pz):
        kw = dict(pieza=P_INTERIOR, grupo=G_INTERIOR)
        def cuad(P4, c, tex=-1, uv=None, **k2):
            o = [0, 1, 3, 2]; k = dict(kw); k.update(k2)
            Sa.malla(0, tex, np.array(P4)[o], np.array(c)[o] if isinstance(c, (list, tuple)) else c, None if uv is None else np.array(uv)[o], **k)
        NG, GR, GC = 0xFF09090B, 0xFF151518, 0xFF202026
        an = float(np.abs(B['V'][:, 0]).max()) if len(B['V']) else 0.9
        an = min(an, 0.95)
        # tapa del salpicadero (hasta el parabrisas) y su frente
        cuad([C(-an, -0.215, 1.05), C(an, -0.215, 1.05), C(an, -0.235, 0.56), C(-an, -0.235, 0.56)], [GR, GR, NG, NG])
        cuad([C(-an, -0.235, 0.56), C(an, -0.235, 0.56), C(an, -0.75, 0.46), C(-an, -0.75, 0.46)], [GR, GR, NG, NG])
        # cuadro de instrumentos: una cara inclinada hacia el ojo, con visera
        a = Sa.textura_rgba('cuadro', textura(), 0, 1)
        w, f0, f1, y0, y1 = 0.27, 0.530, 0.585, -0.262, -0.142
        cara = [E(-w, y0, f0), E(w, y0, f0), E(w, y1, f1), E(-w, y1, f1)]
        cuad(cara, 0xFFFFFFFF, a, [(0, 40 / 64), (1, 40 / 64), (1, 0), (0, 0)])
        cuad([E(-w - 0.02, y1, f1), E(w + 0.02, y1, f1), E(w + 0.02, y1 + 0.012, f1 - 0.07), E(-w - 0.02, y1 + 0.012, f1 - 0.07)], [NG, NG, GC, GC])   # visera
        for sg in (-1, 1):
            cuad([E(sg * w, y0, f0), E(sg * (w + 0.02), y0, f0 - 0.02), E(sg * (w + 0.02), y1 + 0.012, f1 - 0.07), E(sg * w, y1, f1)], [NG, NG, GC, GR])
        # la cara como plano: (u a la derecha, v arriba) -> 3D, 3 mm hacia el ojo
        o = cara[0]; U = (cara[1] - cara[0]) / (2 * w); Vv = cara[3] - cara[0]; hv = float(np.linalg.norm(Vv)); Vv = Vv / hv
        nn = np.cross(U, Vv); nn = nn / np.linalg.norm(nn)
        if nn[2] < 0: nn = -nn                                               # hacia el ojo (+z: hacia atras)
        def F(u, v): return o + U * u + Vv * v + nn * 0.003
        # digitos: en el hueco del centro del atlas (x 46..82 de 128, y 10..30 de 40)
        u0, u1 = 2 * w * 46 / 128, 2 * w * 83 / 128; v0, v1 = hv * (1 - 30 / 40), hv * (1 - 10 / 40)
        alto = (v1 - v0) * 0.80; cel = alto / 1.8; paso = (u1 - u0) / 3.0
        R = []; can = []
        for dg in range(3):
            bx = u0 + paso * dg + (paso - cel) * 0.5; by = v0 + (v1 - v0 - alto) * 0.5
            for sgm in range(7):
                x0, yy0, x1, yy1 = SEGS[sgm]
                R.append((F(bx + x0 * cel, by + yy0 * cel), F(bx + x1 * cel, by + yy0 * cel), F(bx + x1 * cel, by + yy1 * cel), F(bx + x0 * cel, by + yy1 * cel)))
                can.append(32 + 7 * dg + sgm)
        P = _tira_cuads(R); ch = []
        for i, c in enumerate(can): ch += ([c] * 2 if i else []) + [c] * 4
        Sa.malla(0, -1, P, 0xFF200000, kit=(ch, [255] * len(ch), 0xFFFF3418, 0xFF2A0402), **kw)
        # barra de revoluciones encima de los digitos (16 trozos)
        R = []; can = []
        for i in range(16):
            a0 = u0 + (u1 - u0) * (i + 0.12) / 16; a1 = u0 + (u1 - u0) * (i + 0.88) / 16
            R.append((F(a0, v1 + hv * 0.03), F(a1, v1 + hv * 0.03), F(a1, v1 + hv * 0.085), F(a0, v1 + hv * 0.085))); can.append(64 + i)
        P = _tira_cuads(R); ch = []
        for i, c in enumerate(can): ch += ([c] * 2 if i else []) + [c] * 4
        Sa.malla(0, -1, P, 0xFF200000, kit=(ch, [255] * len(ch), 0xFFFF4010, 0xFF240402), **kw)
        # lamparas que parpadean: dos columnas a los lados del cuadro (ambar a la izquierda, verde a la derecha)
        for sg, on, off in ((-1, 0xFFFFA010, 0xFF2A1802), (1, 0xFF30E040, 0xFF04200A)):
            R = []; can = []
            for i in range(5):
                x = w + 0.035 if sg > 0 else -0.035 - 0.022
                R.append((F(w + sg * w + (0.012 if sg > 0 else -0.034), hv * (0.08 + 0.18 * i)), F(w + sg * w + (0.034 if sg > 0 else -0.012), hv * (0.08 + 0.18 * i)),
                          F(w + sg * w + (0.034 if sg > 0 else -0.012), hv * (0.19 + 0.18 * i)), F(w + sg * w + (0.012 if sg > 0 else -0.034), hv * (0.19 + 0.18 * i))))
                can.append(96 + i + (5 if sg > 0 else 0))
            P = _tira_cuads(R); ch = []
            for i, c in enumerate(can): ch += ([c] * 2 if i else []) + [c] * 4
            Sa.malla(0, -1, P, off, kit=(ch, [255] * len(ch), on, off), **kw)
        # monitores a la derecha
        for i in range(2):
            x0 = w + 0.09 + 0.20 * i; x1 = x0 + 0.17
            cuad([E(x0, -0.262, 0.545), E(x1, -0.262, 0.555), E(x1, -0.150, 0.60), E(x0, -0.150, 0.59)], 0xFFFFFFFF, a,
                 [(i * 0.5, 1), (i * 0.5 + 0.5, 1), (i * 0.5 + 0.5, 40 / 64), (i * 0.5, 40 / 64)])
        # montantes del parabrisas y borde del techo
        for sg in (-1, 1):
            cuad([C(sg * (an - 0.05), -0.24, 1.02), C(sg * (an + 0.03), -0.24, 0.95), C(sg * (an - 0.17), 0.16, 0.24), C(sg * (an - 0.25), 0.16, 0.31)], [GR, NG, NG, GR])
        cuad([C(-an, 0.175, 0.36), C(an, 0.175, 0.36), C(an, 0.22, 0.10), C(-an, 0.22, 0.10)], [GR, GR, NG, NG])
        # --- volante de yugo (pieza 1), en el marco de su pivote: el plano del volante es xy, el eje de giro z
        pz[P_VOLANTE] = (ex, ey - 0.350, ez - 0.41, -0.42, 0.0)
        kv = dict(pieza=P_VOLANTE)
        def cv(pts, c):
            o2 = [0, 1, 3, 2]; Sa.malla(0, -1, np.array([(x, y, 0.0) for x, y in pts])[o2], np.array(c)[o2] if isinstance(c, list) else c, **kv)
        Y0, Y1 = 0xFF0C0C0E, 0xFF2A2A30
        cv([(-0.19, -0.035), (0.19, -0.035), (0.19, 0.035), (-0.19, 0.035)], [Y0, Y0, Y1, Y1])                 # travesano
        for sg in (-1, 1):
            cv([(sg * 0.155, 0.02), (sg * 0.20, 0.02), (sg * 0.185, 0.135), (sg * 0.145, 0.135)], [Y0, Y0, Y1, Y1])  # empunadura de arriba
            cv([(sg * 0.155, -0.02), (sg * 0.20, -0.02), (sg * 0.19, -0.085), (sg * 0.15, -0.085)], [Y1, Y1, Y0, Y0])
        Sa.malla(0, -1, np.array([(-0.075, 0.05, -0.004), (0.075, 0.05, -0.004), (-0.085, -0.02, -0.004), (0.085, -0.02, -0.004), (0.0, -0.085, -0.004)]),
                 np.array([Y1, Y1, 0xFF1A1A20, 0xFF1A1A20, Y0], np.uint32), **kv)                               # el escudo del centro
        return KIT_VOLANTE
    return interior
