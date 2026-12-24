"""bloste_cabina.py: (Rev 2.15.67) el habitaculo de BlosTeam-A (tools/conv_bloste.py), en los ejes del juego (x a los lados, y arriba, el
morro en -z). Hecho alrededor de los ocupantes del juego, medidos en su postura de conducir (-DPRUEBA_HUESOS en demo/main.c):
cadera, manos y pies del piloto y de la copiloto; el volante va donde lleva las manos, el cojin bajo la cadera y el suelo
bajo los pies, que es el del modelo del usuario.
La distribucion es la de una furgoneta americana de los 80: tablero ancho y plano, visera sobre el cuadro, el velocimetro en
el centro con gasolina, temperatura, aceite y bateria a los lados, la radio y los mandos del aire a la derecha del volante,
guantera, la tapa del motor entre los asientos, palanca en la columna y asientos de capitan con reposabrazos. Todo
dibujado aqui: ni fotos ni marcas de nadie.
 - asientos y salpicadero en la pieza 0 (se ven desde fuera por los cristales);
 - salpicadero, puertas y montantes en la pieza 13 (la vista interior, que no dibuja la carroceria ni a los ocupantes);
 - volante en la pieza 1 (gira con la direccion) y aguja del velocimetro en la 3 (gira con la velocidad): en las dos vistas."""
import numpy as np
import conv_stl_coche as csc

P_VOLANTE, P_AGUJA, P_INTERIOR = 1, 3, 13
ASIENTO = (-0.13, 0.55, -1.24)          # KT2: del asiento del modelo 4 al de la furgoneta (x, en espejo para la copiloto)
OJO = (-0.46, 1.80, -0.46)               # m: la vista interior, alta y adelantada: del salpicadero, solo la franja de abajo (pedido del usuario)
X0 = 0.465                              # el centro de cada asiento
VOLANTE = (-0.465, 1.357, -1.165)        # el centro del aro, entre las manos
INCLINA, RADIO = np.radians(30.0), 0.210
SUELO = 0.872
N = 256                                 # lado del atlas de la cabina
R = dict(cuadro=(0, 0, 160, 64), pila=(160, 0, 256, 88), guantera=(0, 64, 112, 104), rejilla=(112, 64, 160, 88), respaldo=(0, 104, 72, 200),
         cojin=(72, 104, 144, 168), puerta=(144, 88, 256, 168), motor=(72, 168, 144, 248), tablero=(144, 168, 256, 200),
         cubo=(144, 200, 192, 248), izquierda=(192, 200, 256, 240), cabeza=(0, 200, 72, 232))
DIAL = (0.5, 0.52)                      # el centro del velocimetro en la region 'cuadro' (0..1) y su radio, en px del atlas
DIAL_R = 29.0
VEL_MAX, VEL_A0, VEL_A1 = 400, 225.0, -45.0   # la escala de tools/vaina_comun.py (la del HUD)
# el cuadro: su cara, de (x izq., x der.), abajo (y, z) y arriba (y, z)
CUADRO_X, CUADRO_AB, CUADRO_AR = (-0.735, -0.195), (1.280, -1.376), (1.490, -1.412)


def textura():
    """el atlas de la cabina, 256 x 256, dibujado a 4x"""
    from PIL import Image, ImageDraw, ImageFilter
    import fuentes
    E = 4; im = Image.new('RGB', (N * E, N * E), (26, 27, 30)); d = ImageDraw.Draw(im)
    def F(t): return fuentes.cargar('DejaVuSans-Bold.ttf', int(t * E))
    def rect(x0, y0, x1, y1, r=0, **k):
        b = [x0 * E, y0 * E, x1 * E - 1, y1 * E - 1]
        d.rounded_rectangle(b, radius=r * E, **k) if r else d.rectangle(b, **k)
    def texto(x, y, s, t, c=(226, 226, 218)): d.text((x * E, y * E), s, font=F(t), fill=c, anchor='mm')
    def linea(p, c, w=1.0): d.line([(a * E, b * E) for a, b in p], fill=c, width=max(1, int(w * E)))
    PLATA, NEGRO, CREMA, ROJO = (150, 152, 156), (12, 12, 14), (232, 230, 216), (214, 40, 26)
    # ---- el cuadro: marco plateado, el velocimetro redondo en el centro y dos relojes a cada lado
    x0, y0, x1, y1 = R['cuadro']; rect(x0, y0, x1, y1, fill=(30, 31, 34)); rect(x0 + 2, y0 + 2, x1 - 2, y1 - 2, 5, fill=NEGRO, outline=PLATA, width=int(1.2 * E))
    cx, cy = x0 + (x1 - x0) * DIAL[0], y0 + (y1 - y0) * DIAL[1]; r = DIAL_R
    d.ellipse([(cx - r) * E, (cy - r) * E, (cx + r) * E, (cy + r) * E], fill=(16, 17, 19), outline=PLATA, width=E)
    for v in range(0, VEL_MAX + 1, 20):
        t = np.radians(VEL_A0 + (VEL_A1 - VEL_A0) * v / VEL_MAX); c, s = np.cos(t), np.sin(t); g = v % 100 == 0
        linea([(cx + (r - (7 if g else 4.5)) * c, cy - (r - (7 if g else 4.5)) * s), (cx + (r - 2) * c, cy - (r - 2) * s)], CREMA if v < 300 else ROJO, 1.5 if g else 0.8)
        if g: texto(cx + (r - 13) * c, cy - (r - 12) * s, str(v), 6.0)
    texto(cx, cy + 14, 'km/h', 5.0, PLATA)
    for k, (s_, a, b, rot) in enumerate(((-1, 'E', 'F', 'GAS'), (-1, 'L', 'H', 'OIL'), (1, 'C', 'H', 'TEMP'), (1, '8', '18', 'VOLT'))):
        u, v = cx + s_ * 53, y0 + (18.5 if k % 2 == 0 else 45.5); w, h = 19, 11.5
        rect(u - w, v - h, u + w, v + h, 3, fill=(18, 19, 21), outline=(96, 98, 102), width=E // 2)
        d.arc([(u - 13) * E, (v - 6) * E, (u + 13) * E, (v + 20) * E], 215, 325, fill=CREMA, width=E)
        texto(u - 14, v + 3.5, a, 5); texto(u + 14, v + 3.5, b, 5); texto(u, v + 7.5, rot, 4.4, PLATA)
        t = np.radians((62, 80, 100, 76)[k]); linea([(u, v + 5), (u + 11 * np.cos(t), v + 6 - 12 * np.sin(t))], (240, 90, 40), 1.1)
    for k, c in enumerate(((60, 190, 70), (60, 190, 70))):          # los intermitentes, junto al velocimetro
        s_ = -1 if k == 0 else 1; u = cx + s_ * 29.5; d.polygon([((u + s_ * 3) * E, (y0 + 7) * E), ((u - s_ * 2) * E, (y0 + 4) * E), ((u - s_ * 2) * E, (y0 + 10) * E)], fill=c)
    # ---- la pila central: dos aireadores, la radio y los mandos del aire
    x0, y0, x1, y1 = R['pila']; rect(x0, y0, x1, y1, fill=(34, 35, 38)); rect(x0 + 2, y0 + 2, x1 - 2, y1 - 2, 4, outline=PLATA, width=E, fill=(24, 25, 27))
    for k in range(2):
        a = x0 + 6 + k * 43; rect(a, y0 + 6, a + 41, y0 + 24, 2, fill=(8, 8, 9), outline=(90, 92, 96), width=E // 2)
        for j in range(4): linea([(a + 3, y0 + 9.5 + 4 * j), (a + 38, y0 + 9.5 + 4 * j)], (70, 72, 76), 1.3)
    rect(x0 + 6, y0 + 28, x1 - 6, y0 + 53, 2, fill=(14, 14, 16), outline=PLATA, width=E // 2)
    rect(x0 + 24, y0 + 31, x1 - 24, y0 + 41, 1, fill=(26, 70, 58)); texto((x0 + x1) / 2, y0 + 34.2, '88  92  96  104', 4.6, (170, 240, 200)); linea([(x0 + 55, y0 + 37), (x0 + 55, y0 + 41)], (240, 90, 40), 1.2)
    for a in (x0 + 15, x1 - 15):
        d.ellipse([(a - 6.5) * E, (y0 + 34) * E, (a + 6.5) * E, (y0 + 47) * E], fill=PLATA, outline=(50, 50, 52), width=E // 2); d.ellipse([(a - 3.8) * E, (y0 + 36.7) * E, (a + 3.8) * E, (y0 + 44.3) * E], fill=(64, 65, 68))
    for k in range(5): rect(x0 + 25 + 9.4 * k, y0 + 44, x0 + 32.5 + 9.4 * k, y0 + 50, 1, fill=(120, 122, 126))
    rect(x0 + 6, y0 + 57, x1 - 6, y0 + 81, 2, fill=(14, 14, 16), outline=(90, 92, 96), width=E // 2)
    linea([(x0 + 14, y0 + 65), (x1 - 34, y0 + 65)], (70, 110, 210), 1.6); linea([(x0 + 40, y0 + 65), (x1 - 34, y0 + 65)], ROJO, 1.6); linea([(x0 + 14, y0 + 74), (x1 - 34, y0 + 74)], (110, 112, 116), 1.6)
    rect(x0 + 32, y0 + 61, x0 + 37, y0 + 69, 1, fill=CREMA); rect(x0 + 46, y0 + 70, x0 + 51, y0 + 78, 1, fill=CREMA)
    d.ellipse([(x1 - 27) * E, (y0 + 61) * E, (x1 - 11) * E, (y0 + 77) * E], fill=(58, 59, 62), outline=PLATA, width=E // 2); linea([(x1 - 19, y0 + 69), (x1 - 19, y0 + 63)], CREMA, 1.4)
    # ---- guantera, aireador de los extremos y el panel de la izquierda (luces y limpia)
    x0, y0, x1, y1 = R['guantera']; rect(x0, y0, x1, y1, fill=(40, 41, 45)); rect(x0 + 3, y0 + 3, x1 - 3, y1 - 3, 3, fill=(48, 49, 54), outline=(16, 16, 18), width=E)
    linea([(x0 + 6, y0 + 9), (x1 - 6, y0 + 9)], ROJO, 1.6); rect(x0 + 47, y0 + 14, x0 + 65, y0 + 21, 2, fill=PLATA, outline=(60, 60, 64), width=E // 2)
    x0, y0, x1, y1 = R['rejilla']; rect(x0, y0, x1, y1, fill=(40, 41, 45)); rect(x0 + 3, y0 + 3, x1 - 3, y1 - 3, 2, fill=(8, 8, 9), outline=PLATA, width=E // 2)
    for j in range(4): linea([(x0 + 6, y0 + 6.5 + 3.7 * j), (x1 - 6, y0 + 6.5 + 3.7 * j)], (70, 72, 76), 1.2)
    x0, y0, x1, y1 = R['izquierda']; rect(x0, y0, x1, y1, fill=(40, 41, 45))
    for k, s in enumerate(('LUCES', 'LIMPIA')):
        a = x0 + 17 + 30 * k; d.ellipse([(a - 8) * E, (y0 + 8) * E, (a + 8) * E, (y0 + 24) * E], fill=(16, 16, 18), outline=PLATA, width=E); linea([(a, y0 + 16), (a, y0 + 10)], CREMA, 1.4); texto(a, y0 + 31, s, 5.0, PLATA)
    # ---- asientos: cuero gris con canales cosidos y una franja roja, como la de la carroceria
    def cuero(reg, canales, horizontal=False):
        x0, y0, x1, y1 = R[reg]; rect(x0, y0, x1, y1, fill=(116, 118, 124)); m = 11
        rect(x0 + m, y0 + (2 if not horizontal else 5), x1 - m, y1 - 3, 4, fill=(146, 148, 154), outline=(78, 80, 86), width=E)
        n = canales
        for k in range(1, n):
            v = y0 + (y1 - y0) * k / n; linea([(x0 + m + 1, v), (x1 - m - 1, v)], (84, 86, 92), 1.0); linea([(x0 + m + 1, v + 1.3), (x1 - m - 1, v + 1.3)], (172, 174, 180), 0.8)
        for a in (x0 + m - 4.5, x1 - m + 1.5): rect(a, y0, a + 3, y1, fill=(176, 32, 24))
    cuero('respaldo', 7); cuero('cojin', 5); cuero('cabeza', 2)
    # ---- panel de puerta: vinilo, franja roja, reposabrazos, manilla, elevalunas y bolsillo
    x0, y0, x1, y1 = R['puerta']; rect(x0, y0, x1, y1, fill=(54, 55, 60)); rect(x0 + 3, y0 + 3, x1 - 3, y1 - 4, 4, fill=(66, 67, 73), outline=(28, 28, 31), width=E)
    rect(x0 + 5, y0 + 12, x1 - 5, y0 + 17, fill=(176, 32, 24)); rect(x0 + 30, y0 + 32, x1 - 12, y0 + 42, 3, fill=(104, 106, 112), outline=(30, 30, 33), width=E)
    rect(x0 + 14, y0 + 24, x0 + 28, y0 + 29, 2, fill=PLATA); d.ellipse([(x0 + 20) * E, (y0 + 47) * E, (x0 + 30) * E, (y0 + 57) * E], fill=PLATA); linea([(x0 + 25, y0 + 52), (x0 + 38, y0 + 58)], PLATA, 2.4)
    rect(x0 + 46, y0 + 53, x1 - 8, y1 - 8, 3, fill=(34, 35, 38), outline=(24, 24, 26), width=E)
    # ---- la tapa del motor: moqueta, bandeja con dos huecos para vasos y sus cierres
    x0, y0, x1, y1 = R['motor']; rect(x0, y0, x1, y1, fill=(52, 53, 58)); rect(x0 + 6, y0 + 6, x1 - 6, y0 + 38, 4, fill=(30, 31, 34), outline=(90, 92, 98), width=E)
    for a in (x0 + 22, x1 - 22): d.ellipse([(a - 9) * E, (y0 + 13) * E, (a + 9) * E, (y0 + 31) * E], fill=(12, 12, 13), outline=PLATA, width=E // 2)
    linea([(x0 + 4, y0 + 46), (x1 - 4, y0 + 46)], (30, 30, 33), 1.2)
    for a in (x0 + 10, x1 - 16): rect(a, y0 + 54, a + 6, y0 + 66, 1, fill=PLATA)
    # ---- vinilo del tablero (con la luz del parabrisas, mas clara delante) y el cubo del volante
    x0, y0, x1, y1 = R['tablero']
    for j in range((y1 - y0) * E): k = 60 - 26 * j / ((y1 - y0) * E); d.line([(x0 * E, y0 * E + j), (x1 * E, y0 * E + j)], fill=(int(k), int(k + 1), int(k + 5)))
    linea([(x0, y0 + 21), (x1, y0 + 21)], (22, 22, 24), 1.0)
    x0, y0, x1, y1 = R['cubo']; rect(x0, y0, x1, y1, fill=(34, 35, 38)); rect(x0 + 4, y0 + 8, x1 - 4, y1 - 8, 5, fill=(22, 23, 25), outline=(100, 102, 108), width=E)
    texto((x0 + x1) / 2, (y0 + y1) / 2 - 4, 'BlosTeam', 7.0, PLATA); texto((x0 + x1) / 2, (y0 + y1) / 2 + 6, 'A', 11, ROJO)
    return np.dstack([np.asarray(im.resize((N, N), Image.LANCZOS)), np.full((N, N), 255, np.uint8)])


def g(v, b=2): return 0xFF000000 | min(255, int(v)) << 16 | min(255, int(v)) << 8 | min(255, int(v) + b)


class Cabina:
    def __init__(s, Sa):
        s.Sa = Sa; s.t = Sa.textura_rgba('cabina', textura(), 0, 1)

    def tex(s, P, reg, pieza, tono=1.0, sub=(0, 0, 1, 1), espejo=False):
        """P: arriba izq., arriba der., abajo der., abajo izq. (como la region del atlas)"""
        a = R[reg]; w, h = a[2] - a[0], a[3] - a[1]; m = 0.4
        u0, u1 = (a[0] + w * sub[0] + m) / N, (a[0] + w * sub[2] - m) / N; v0, v1 = (a[1] + h * sub[1] + m) / N, (a[1] + h * sub[3] - m) / N
        if espejo: u0, u1 = u1, u0
        k = tono if isinstance(tono, (tuple, list)) else (tono,) * 4
        c = np.array([csc._rgb((255, 255, 255), k[i]) for i in (0, 1, 3, 2)], np.uint32)
        csc._cuad(s.Sa, 0, s.t, P, c, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], pieza=pieza)

    def cinta(s, A, Bp, c, pieza):
        """tira lisa entre dos polilineas; c, un color o uno por punto"""
        n = len(A); P = np.empty((2 * n, 3)); P[0::2] = A; P[1::2] = Bp
        c = np.broadcast_to(np.asarray(c, np.uint32), (n,)); s.Sa.malla(0, -1, P, np.repeat(c, 2), pieza=pieza)

    def caja(s, x0, x1, y0, y1, z0, z1, tono, pieza, caras='xXYzZ'):
        q = dict(x=([(x0, y0, z0), (x0, y1, z0)], [(x0, y0, z1), (x0, y1, z1)], .62), X=([(x1, y0, z0), (x1, y1, z0)], [(x1, y0, z1), (x1, y1, z1)], .62),
                 Y=([(x0, y1, z0), (x0, y1, z1)], [(x1, y1, z0), (x1, y1, z1)], 1.0), y=([(x0, y0, z0), (x0, y0, z1)], [(x1, y0, z0), (x1, y0, z1)], .4),
                 z=([(x0, y0, z0), (x0, y1, z0)], [(x1, y0, z0), (x1, y1, z0)], .75), Z=([(x0, y0, z1), (x0, y1, z1)], [(x1, y0, z1), (x1, y1, z1)], .8))
        for k in caras: s.cinta(q[k][0], q[k][1], g(tono * q[k][2]), pieza)

    # -------------------------------------------------------------- el salpicadero (piezas 0 y 13)
    def salpicadero(s, pieza):
        X = 0.90; t = s.tex
        zf, yb = -1.345, 1.125                                      # el frente del tablero y su canto de abajo
        def tapa(z): return 1.345 + .023 * (z + 1.655) / (zf - .02 + 1.655)
        zd = -1.655 if pieza == 0 else -1.50                        # (por dentro, corta: detras asoma la calzada)
        for a, b, z in ((-X, CUADRO_X[0] - .02, zf - .02), (CUADRO_X[0] - .02, CUADRO_X[1] + .02, -1.44), (CUADRO_X[1] + .02, X, zf - .02)):   # (el cuadro, sin tapa que lo cruce)
            u0, u1 = (a + X) / (2 * X), (b + X) / (2 * X)
            t([(a, tapa(zd), zd), (b, tapa(zd), zd), (b, tapa(z), z), (a, tapa(z), z)], 'tablero', pieza, (1.25, 1.25, 1.0, 1.0), sub=(u0, 0, u1, (z + 1.655) / (zf - .02 + 1.655)))
        for a, b in ((-X, CUADRO_X[0] - .02), (CUADRO_X[1] + .02, X)):   # (el canto, a los dos lados del cuadro)
            s.cinta([(a, 1.368, zf - .02), (a, 1.35, zf + .012), (a, 1.335, zf)], [(b, 1.368, zf - .02), (b, 1.35, zf + .012), (b, 1.335, zf)], [g(74), g(58), g(30)], pieza)
        def frente(x0, x1, y1=1.335, y0=yb): return [(x0, y1, zf), (x1, y1, zf), (x1, y0, zf - .02), (x0, y0, zf - .02)]
        t(frente(-X, -.765, 1.335, 1.225), 'izquierda', pieza); t(frente(-X, -.765, 1.225, yb), 'rejilla', pieza)
        s.cinta([(-.765, 1.262, zf + .02), (-.765, yb, zf - .02)], [(-.165, 1.262, zf + .02), (-.165, yb, zf - .02)], [g(50), g(34)], pieza)
        t(frente(-.165, .215), 'pila', pieza)
        t(frente(.215, .715), 'guantera', pieza); t(frente(.715, X, 1.335, 1.225), 'rejilla', pieza)
        s.cinta([(.715, 1.225, zf - .01), (.715, yb, zf - .02)], [(X, 1.225, zf - .01), (X, yb, zf - .02)], g(42), pieza)
        # el canto de abajo, el hueco de los pies y la chapa de delante
        s.cinta([(-X, yb, zf - .02), (-X, 1.10, zf - .08), (-X, .98, -1.66), (-X, SUELO, -1.70)], [(X, yb, zf - .02), (X, 1.10, zf - .08), (X, .98, -1.66), (X, SUELO, -1.70)], [g(46), g(16), g(12), g(20)], pieza)
        # el cuadro bajo su visera
        (x0, x1), (ya, za), (yr, zr) = CUADRO_X, CUADRO_AB, CUADRO_AR
        t([(x0, yr, zr), (x1, yr, zr), (x1, ya, za), (x0, ya, za)], 'cuadro', pieza, (1.0, 1.0, 1.1, 1.1))
        e, zv = .028, -1.325                                        # lo que sobresale la visera a los lados y hasta donde llega
        arr = [(x0 - e, 1.366, -1.60), (x0 - e, 1.488, -1.50), (x0 - e, 1.515, zv - .02), (x0 - e, 1.503, zv), (x0 - .004, yr, zv + .002), (x0, yr, zr)]
        s.cinta(arr, [(-p[0] + x0 + x1, p[1], p[2]) for p in arr], [g(64), g(70), g(84), g(46), g(22), g(10)], pieza)
        for sg, xx in ((-1, x0), (1, x1)):                          # sus costados: por fuera, el canto y por dentro
            o = xx + sg * e
            s.cinta([(o, 1.366, -1.60), (o, 1.488, -1.50), (o, 1.515, zv - .02), (o, 1.503, zv)], [(o, 1.25, -1.46), (o, 1.25, -1.45), (o, 1.25, za + .02), (o, 1.25, za + .035)], [g(34), g(40), g(48), g(40)], pieza)
            s.cinta([(o, 1.503, zv), (o, 1.25, za + .035)], [(xx, yr, zv + .002), (xx, ya, za + .03)], g(58), pieza)
            s.cinta([(xx, yr, zv + .002), (xx, ya, za + .03)], [(xx, yr, zr), (xx, ya, za)], [g(24), g(30)], pieza)
        s.cinta([(x0 - e, 1.25, za + .035), (x0, ya, za + .03), (x0, ya, za)], [(x1 + e, 1.25, za + .035), (x1, ya, za + .03), (x1, ya, za)], [g(50), g(70), g(34)], pieza)
        # la columna de la direccion y la palanca del cambio, a su derecha
        c, sn = np.cos(INCLINA), np.sin(INCLINA); V = np.array(VOLANTE); ej = np.array([0, -sn, -c]); lad = np.array([1., 0, 0]); arrb = np.array([0, c, -sn])
        a, b = V + ej * .035, V + ej * .24
        an = [np.radians(45 + 90 * k) for k in range(5)]
        s.cinta([a + (lad * np.cos(q) + arrb * np.sin(q)) * .045 for q in an], [b + (lad * np.cos(q) + arrb * np.sin(q)) * .06 for q in an], [g(60), g(60), g(32), g(32), g(60)], pieza)
        m = V + ej * .075; p = m + np.array([.235, .030, -.005])
        s.cinta([m + (0, .008, 0), p + (0, .007, 0)], [m - (0, .008, 0), p - (0, .007, 0)], [g(150), g(190)], pieza)
        s.caja(p[0] - .012, p[0] + .03, p[1] - .016, p[1] + .016, p[2] - .016, p[2] + .016, 44, pieza, 'XYZ')
        # la tapa del motor, entre los asientos
        w0, w1, zt, za_ = .185, .165, -1.36, -.80
        t([(-w0, 1.10, zt), (w0, 1.10, zt), (w1, 1.055, za_), (-w1, 1.055, za_)], 'motor', pieza)
        s.cinta([(-w1, 1.055, za_), (-w1 - .02, SUELO, za_ + .03)], [(w1, 1.055, za_), (w1 + .02, SUELO, za_ + .03)], [g(66), g(36)], pieza)
        for sg in (-1, 1): s.cinta([(sg * w0, 1.10, zt), (sg * w1, 1.055, za_)], [(sg * (w0 + .02), SUELO, zt), (sg * (w1 + .02), SUELO, za_ + .03)], g(38), pieza)

    # -------------------------------------------------------------- los dos asientos (pieza 0)
    def asientos(s):
        t = s.tex; w = .255
        for sg in (-1, 1):                                          # el panel de la puerta por dentro: cierra la rendija del modelo bajo la ventanilla
            t([(sg * .915, 1.362, -1.50), (sg * .915, 1.362, -.52), (sg * .885, SUELO, -.52), (sg * .885, SUELO, -1.50)], 'puerta', 0, .8)
        for sg, dz in ((-1, 0.0), (1, .055)):                       # la copiloto se sienta 5,5 cm mas atras
            c = sg * X0; a, b = c - w, c + w
            zc0, zc1, yc0, yc1 = -1.15 + dz, -.655 + dz, 1.0, .955  # cojin: delante y detras
            t([(a, yc1, zc1), (b, yc1, zc1), (b, yc0, zc0), (a, yc0, zc0)], 'cojin', 0, (.7, .7, 1.05, 1.05))
            s.cinta([(a, yc0, zc0), (a, yc0 - .10, zc0 + .015), (a + .04, SUELO, zc0 + .08)], [(b, yc0, zc0), (b, yc0 - .10, zc0 + .015), (b - .04, SUELO, zc0 + .08)], [g(150), g(96), g(26)], 0)
            for x in (a, b): s.cinta([(x, yc0, zc0), (x, yc1, zc1), (x, yc1 + .02, zc1 + .13)], [(x, yc0 - .10, zc0 + .015), (x, yc1 - .07, zc1), (x, yc1 - .07, zc1 + .13)], [g(112), g(90), g(84)], 0)
            # respaldo, algo tumbado, y reposacabezas
            z1, y2, z2, e = zc1 + .01, 1.60, zc1 + .115, .115; h = w - .03
            t([(a + .03, y2, z2), (b - .03, y2, z2), (b, yc1 - .01, z1), (a, yc1 - .01, z1)], 'respaldo', 0, (1.05, 1.05, .72, .72))
            s.cinta([(a + .03, y2, z2), (a + .05, y2 + .012, z2 + e * .5), (a + .03, y2 - .01, z2 + e), (a, yc1 - .04, z1 + e)], [(b - .03, y2, z2), (b - .05, y2 + .012, z2 + e * .5), (b - .03, y2 - .01, z2 + e), (b, yc1 - .04, z1 + e)], [g(168), g(176), g(120), g(74)], 0)
            for x, x2 in ((a, a + .03), (b, b - .03)): s.cinta([(x2, y2, z2), (x, yc1 - .01, z1)], [(x2, y2 - .01, z2 + e), (x, yc1 - .04, z1 + e)], [g(120), g(84)], 0)
            hz, hw = z2 + .012, .125
            t([(c - hw, 1.80, hz + .03), (c + hw, 1.80, hz + .03), (c + hw + .015, 1.635, hz), (c - hw - .015, 1.635, hz)], 'cabeza', 0)
            s.cinta([(c - hw, 1.80, hz + .03), (c - hw, 1.80, hz + .10), (c - hw - .015, 1.635, hz + .09)], [(c + hw, 1.80, hz + .03), (c + hw, 1.80, hz + .10), (c + hw + .015, 1.635, hz + .09)], [g(170), g(150), g(96)], 0)
            for q in (-1, 1):
                s.cinta([(c + q * hw, 1.80, hz + .03), (c + q * (hw + .015), 1.635, hz)], [(c + q * hw, 1.80, hz + .10), (c + q * (hw + .015), 1.635, hz + .09)], g(108), 0)
                s.cinta([(c + q * .06 - .008, 1.645, hz + .045), (c + q * .06 - .008, 1.59, hz + .045)], [(c + q * .06 + .008, 1.645, hz + .045), (c + q * .06 + .008, 1.59, hz + .045)], g(170), 0)
            # el reposabrazos de dentro (el de fuera es el de la puerta)
            r = c - sg * (w + .028)
            s.caja(r - .025, r + .025, 1.115, 1.165, zc1 - .30, zc1 + .07, 136, 0, 'xXYz')

    # -------------------------------------------------------------- volante (pieza 1) y aguja (pieza 3)
    def volante(s, lados):
        """en el marco de su pivote: el aro en el plano xy, mirando a +z (al conductor); la demo lo inclina y lo gira"""
        S = s.Sa; an = np.linspace(0, 2 * np.pi, lados + 1); r, a = RADIO, .015
        def aro(rr, z): return [(rr * np.cos(q), rr * np.sin(q), z) for q in an]
        for (r0, z0), (r1, z1), k in (((r - a, -.004), (r, .013), 74), ((r, .013), (r + a, -.004), 58), ((r + a, -.004), (r - a, -.004), 26)):
            s.cinta(aro(r0, z0), aro(r1, z1), g(k), P_VOLANTE)
        for sg in (-1, 1):                                          # dos radios anchos, algo caidos
            s.cinta([(sg * .045, .004, .002), (sg * (r - .008), -.004, .002)], [(sg * .045, -.054, .002), (sg * (r - .012), -.040, .002)], [g(120), g(150)], P_VOLANTE)
        q = .055; s.tex([(-q, .018, .016), (q, .018, .016), (q, -.070, .016), (-q, -.070, .016)], 'cubo', P_VOLANTE, 1.25)
        s.cinta([(-q, .018, .016), (q, .018, .016), (q, -.070, .016), (-q, -.070, .016), (-q, .018, .016)],
                [(-q, .018, -.03), (q, .018, -.03), (q, -.070, -.03), (-q, -.070, -.03), (-q, .018, -.03)], g(40), P_VOLANTE)

    def aguja(s, largo):
        """en su pivote, apuntando a +x (0 grados de la escala); la demo la gira"""
        c = 0xFFFF5020
        s.Sa.malla(0, -1, [(-.012, .0032, 0), (-.012, -.0032, 0), (largo, .0011, 0), (largo, -.0011, 0)], c, pieza=P_AGUJA)
        an = np.linspace(0, 2 * np.pi, 7); P = [(.008 * np.cos(q), .008 * np.sin(q), .002) for q in an[:-1]]
        s.Sa.malla(0, -1, [P[k] for k in (0, 1, 5, 2, 4, 3)], g(70), pieza=P_AGUJA)

    # -------------------------------------------------------------- lo que solo se ve desde dentro (pieza 13)
    def interior(s):
        """puertas y montante. Sin techo, parasoles, retrovisor ni capo: solo tapaban pista (pedido del usuario)"""
        I = P_INTERIOR; X = .90; zp, zq = -1.50, -.30
        for sg in (-1, 1):
            s.tex([(sg * X, 1.32, zp), (sg * X, 1.32, zq), (sg * X, SUELO, zq), (sg * X, SUELO, zp)], 'puerta', I, .95)
            s.cinta([(sg * X, 1.32, zp), (sg * X, 1.32, zq)], [(sg * (X + .035), 1.345, zp), (sg * (X + .035), 1.345, zq)], g(52), I)
            b0 = np.array([sg * .945, 1.33, -1.665]); b1 = b0 + (np.array([sg * .875, 1.965, -1.225]) - b0) * 2.0   # (sigue hasta salir de la pantalla)
            d = np.array([-sg * .034, 0, .008]); f = np.array([sg * .012, 0, .04])
            s.cinta([b0, b1], [b0 + d, b1 + d], [g(50), g(66)], I); s.cinta([b0 + d, b1 + d], [b0 + d + f, b1 + d + f], [g(32), g(44)], I)
        s.cinta([(-X, SUELO, -1.70), (-X, SUELO, zq)], [(X, SUELO, -1.70), (X, SUELO, zq)], [g(18), g(40)], I)


def quita_interior(P, F):
    """(P: vertices; F: triangulos de lo pintado con el atlas) sin los asientos delanteros, el volante, el cuadro y el salpicadero de bloques
    del modelo: las piezas sueltas que caben enteras en la caja de la cabina. Lo demas (suelo, marcos, limpias, retrovisor, bancos de atras) sigue"""
    _, q = np.unique(np.round(P * 1e3).astype(int), axis=0, return_inverse=True); q = q.ravel(); padre = np.arange(q.max() + 1)
    def raiz(x):
        while padre[x] != x: padre[x] = padre[padre[x]]; x = padre[x]
        return x
    for a, b, c in q[F]:
        r = raiz(a); padre[raiz(b)] = r; padre[raiz(c)] = r
    comp = np.array([raiz(a) for a in q[F][:, 0]]); queda = np.ones(len(F), bool)
    for r in np.unique(comp):
        k = comp == r; Q = P[F[k]].reshape(-1, 3); lo, hi = Q.min(0), Q.max(0)
        if np.abs(Q[:, 0]).max() < .92 and lo[1] > .88 and hi[1] < 1.80 and lo[2] > -1.70 and -1.58 < hi[2] < -.05: queda[k] = False
    return F[queda], int((~queda).sum())


def monta(Sa, pz):
    """todo el habitaculo; pone los pivotes del volante y de la aguja en pz (ANI1)."""
    c = Cabina(Sa)
    c.asientos(); c.salpicadero(0); c.salpicadero(P_INTERIOR); c.volante(14)
    (x0, x1), (ya, za), (yr, zr) = CUADRO_X, CUADRO_AB, CUADRO_AR; r = R['cuadro']; esc = (x1 - x0) / (r[2] - r[0])
    n = np.array([0, zr - za, -(yr - ya)]); n = -n / np.linalg.norm(n); n = n if n[2] > 0 else -n
    p = np.array([x0 + (x1 - x0) * DIAL[0], yr + (ya - yr) * DIAL[1], zr + (za - zr) * DIAL[1]]) + n * .004
    c.aguja((DIAL_R - 4) * esc)
    c.interior()
    pz[P_VOLANTE] = (*VOLANTE, -INCLINA, 0); pz[P_AGUJA] = (*p, -np.arctan2(za - zr, yr - ya), 0)
    return dict(asiento=(*ASIENTO, 1))
