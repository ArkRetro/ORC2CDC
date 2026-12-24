"""movil_cabina.py: (Rev 2.15.69) el habitaculo de Blost-movil (tools/conv_movil.py), en los ejes del juego (x a los lados, y arriba, el
morro en -z). Como tools/bloste_cabina.py (de donde salen los ayudantes de dibujo), alrededor de los ocupantes del juego: los de la
furgoneta, con la misma postura, 0,70 m mas abajo, 0,94 m mas atras y mas juntos (el coche mide 1,37 m de alto).
Dibujo propio, de cabina de avion: negro y metal oscuro, el cuadro con el velocimetro en ambar entre la turbina y el empuje, una pantalla
de radar verde con la carretera, un panel de interruptores delante de la copiloto, el tunel con la palanca de empuje, volante
abierto por arriba y dos baquets. Sin emblemas ni fotos de nadie.
 - asientos, tunel, costados, mamparo y salpicadero en la pieza 0 (se ven desde fuera por los cristales);
 - salpicadero, costados y montantes en la 13 (la vista interior); volante en la 1 y aguja en la 3, en las dos vistas."""
import numpy as np
import conv_stl_coche as csc
import bloste_cabina as bc
from bloste_cabina import g, P_VOLANTE, P_AGUJA, P_INTERIOR, VEL_MAX, VEL_A0, VEL_A1

MODELO = 8                              # el de la tabla (tools/retrocars.py MOVIL): su asiento (tabla ASNT)
ASIENTO = (0.0, 0.049, 0.098)           # KT2: del asiento de ese modelo al de este coche (x, en espejo para la copiloto)
OJO = (-0.300, 1.090, 0.480)            # m: la vista interior (la de la furgoneta respecto a su cuadro)
X0, X = 0.315, 0.600                    # el centro de cada asiento y el costado
VOLANTE = (-0.305, 0.657, -0.225)       # entre las manos del piloto
INCLINA, RADIO = np.radians(30.0), 0.205
SUELO = 0.165
N = 256
R = dict(cuadro=(0, 0, 160, 64), radar=(160, 0, 256, 80), panel=(0, 64, 160, 120), respaldo=(0, 120, 64, 216), cojin=(64, 120, 128, 184),
         costado=(128, 120, 256, 184), tunel=(64, 184, 112, 256), tablero=(112, 184, 224, 216), cubo=(224, 184, 256, 216), mamparo=(112, 216, 256, 256),
         cabeza=(0, 216, 64, 256))
DIAL, DIAL_R = (0.5, 0.52), 29.0
CUADRO_X, CUADRO_AB, CUADRO_AR = (-0.500, -0.110), (0.588, -0.408), (0.758, -0.440)
AMBAR, ROJO, VERDE, METAL, NEGRO = (255, 178, 60), (226, 40, 28), (70, 240, 130), (112, 116, 124), (9, 9, 11)


def textura():
    """el atlas de la cabina, 256 x 256, dibujado a 4x"""
    from PIL import Image, ImageDraw
    import fuentes
    E = 4; im = Image.new('RGB', (N * E, N * E), (22, 23, 26)); d = ImageDraw.Draw(im)
    def F(t): return fuentes.cargar('DejaVuSans-Bold.ttf', int(t * E))
    def rect(x0, y0, x1, y1, r=0, **k):
        b = [x0 * E, y0 * E, x1 * E - 1, y1 * E - 1]
        d.rounded_rectangle(b, radius=r * E, **k) if r else d.rectangle(b, **k)
    def texto(x, y, s, t, c=AMBAR): d.text((x * E, y * E), s, font=F(t), fill=c, anchor='mm')
    def linea(p, c, w=1.0): d.line([(a * E, b * E) for a, b in p], fill=c, width=max(1, int(w * E)))
    def disco(x, y, r, **k): d.ellipse([(x - r) * E, (y - r) * E, (x + r) * E, (y + r) * E], **k)
    # ---- el cuadro: velocimetro en el centro, la turbina y el empuje a los lados
    x0, y0, x1, y1 = R['cuadro']; rect(x0, y0, x1, y1, fill=(24, 25, 28)); rect(x0 + 2, y0 + 2, x1 - 2, y1 - 2, 6, fill=NEGRO, outline=METAL, width=E)
    cx, cy, r = x0 + (x1 - x0) * DIAL[0], y0 + (y1 - y0) * DIAL[1], DIAL_R
    disco(cx, cy, r, fill=(16, 13, 10), outline=METAL, width=E)
    for v in range(0, VEL_MAX + 1, 20):
        t = np.radians(VEL_A0 + (VEL_A1 - VEL_A0) * v / VEL_MAX); c, s = np.cos(t), np.sin(t); q = v % 100 == 0
        linea([(cx + (r - (7 if q else 4.5)) * c, cy - (r - (7 if q else 4.5)) * s), (cx + (r - 2) * c, cy - (r - 2) * s)], AMBAR if v < 300 else ROJO, 1.6 if q else 0.8)
        if q: texto(cx + (r - 13) * c, cy - (r - 12) * s, str(v), 6.0)
    texto(cx, cy + 14, 'km/h', 5.0, (200, 140, 60))
    for s_, nom, k in ((-1, 'TURBINA', 7), (1, 'EMPUJE', 6)):       # dos escalas de barras
        u = cx + s_ * 53; rect(u - 20, y0 + 7, u + 20, y1 - 7, 3, fill=(14, 15, 17), outline=(74, 77, 84), width=E // 2)
        for j in range(10):
            h = 3 + 1.9 * j; a = u - 17 + 3.5 * j; rect(a, y1 - 21 - h, a + 2.4, y1 - 21, fill=(ROJO if j > 7 else AMBAR) if j < k else (60, 44, 24))
        texto(u, y1 - 14, nom, 5.4)
    for s_ in (-1, 1): d.polygon([((cx + s_ * 32.5) * E, (y0 + 7) * E), ((cx + s_ * 28) * E, (y0 + 4) * E), ((cx + s_ * 28) * E, (y0 + 10) * E)], fill=(50, 190, 80))
    # ---- la pantalla del radar (la carretera y dos ecos) y su fila de botones
    x0, y0, x1, y1 = R['radar']; rect(x0, y0, x1, y1, fill=(28, 29, 33)); rect(x0 + 3, y0 + 3, x1 - 3, y0 + 61, 5, fill=(6, 22, 13), outline=METAL, width=E)
    u, v = (x0 + x1) / 2, y0 + 56
    for q in (16, 30, 44): d.arc([(u - q) * E, (v - q) * E, (u + q) * E, (v + q) * E], 200, 340, fill=(28, 110, 62), width=E // 2)
    for q in (-28, 0, 28): linea([(u, v), (u + 46 * np.sin(np.radians(q)), v - 46 * np.cos(np.radians(q)))], (22, 84, 48), .6)
    for q in (-5, 5): linea([(u + q, v), (u + q * .8 + 1, v - 16), (u + q * .6 + 8, v - 32), (u + q * .4 + 10, v - 46)], VERDE, 1.2)
    for a, b in ((-14, 27), (21, 38)): disco(u + a, v - b, 2.2, fill=VERDE)
    texto(x0 + 17, y0 + 11, 'RUTA', 5.4, VERDE)
    for k in range(7): rect(x0 + 6 + 12.2 * k, y0 + 65, x0 + 16 + 12.2 * k, y0 + 74, 1.5, fill=(ROJO, AMBAR, (70, 74, 82), (70, 74, 82), AMBAR, (70, 74, 82), VERDE)[k], outline=(10, 10, 12), width=E // 2)
    # ---- el panel de la copiloto: interruptores con su piloto y dos relojes
    x0, y0, x1, y1 = R['panel']; rect(x0, y0, x1, y1, fill=(30, 31, 35)); rect(x0 + 3, y0 + 4, x1 - 3, y1 - 4, 4, fill=(20, 21, 24), outline=(84, 88, 96), width=E // 2)
    for a, t in ((x0 + 24, 118), (x0 + 60, 60)):
        disco(a, y0 + 28, 15, fill=(14, 12, 10), outline=METAL, width=E)
        for q in range(-40, 221, 26): c, s = np.cos(np.radians(q)), np.sin(np.radians(q)); linea([(a + 10.5 * c, y0 + 28 - 10.5 * s), (a + 13 * c, y0 + 28 - 13 * s)], AMBAR, .9)
        linea([(a, y0 + 28), (a + 10 * np.cos(np.radians(t)), y0 + 28 - 10 * np.sin(np.radians(t)))], ROJO, 1.4)
    for k in range(10):
        a, b = x0 + 87 + 14 * (k % 5), y0 + 13 + 21 * (k // 5); disco(a, b, 2.0, fill=(VERDE, AMBAR, ROJO, AMBAR, VERDE)[(k * 3) % 5])
        rect(a - 3.5, b + 4, a + 3.5, b + 13, 1, fill=(52, 55, 61)); rect(a - 1.4, b + (4.5 if k % 3 else 8), a + 1.4, b + (9 if k % 3 else 12.5), 1, fill=(190, 194, 200))
    # ---- cuero negro acolchado con pespunte
    def cuero(reg, n):
        x0, y0, x1, y1 = R[reg]; rect(x0, y0, x1, y1, fill=(44, 45, 50)); m = 11
        rect(x0 + m, y0 + 3, x1 - m, y1 - 3, 4, fill=(62, 63, 70), outline=(24, 24, 27), width=E)
        for k in range(1, n):
            v = y0 + (y1 - y0) * k / n; linea([(x0 + m + 1, v), (x1 - m - 1, v)], (26, 26, 29), 1.2); linea([(x0 + m + 1, v + 1.4), (x1 - m - 1, v + 1.4)], (92, 94, 102), .7)
        for a in (x0 + m - 4, x1 - m + 2.6): linea([(a, y0), (a, y1)], (150, 104, 40), 1.0)
    cuero('respaldo', 8); cuero('cojin', 5); cuero('cabeza', 3)
    # ---- el costado: chapa con remaches, asidero y una linea ambar de luz
    x0, y0, x1, y1 = R['costado']; rect(x0, y0, x1, y1, fill=(34, 35, 39)); rect(x0 + 4, y0 + 12, x1 - 4, y1 - 5, 3, fill=(42, 43, 48), outline=(16, 16, 18), width=E)
    linea([(x0 + 4, y0 + 7), (x1 - 4, y0 + 7)], AMBAR, 1.5); rect(x0 + 34, y0 + 22, x0 + 92, y0 + 29, 3, fill=(94, 97, 105), outline=(20, 20, 22), width=E // 2)
    for a in np.arange(x0 + 9, x1 - 6, 15.6):
        for b in (y0 + 16.5, y1 - 10): disco(a, b, 1.1, fill=(104, 107, 115))
    for k in range(5): linea([(x0 + 20, y0 + 38 + 3.4 * k), (x1 - 20, y0 + 38 + 3.4 * k)], (18, 18, 20), 1.4)
    # ---- el tunel: la ranura de la palanca y sus botones
    x0, y0, x1, y1 = R['tunel']; rect(x0, y0, x1, y1, fill=(30, 31, 35)); rect(x0 + 4, y0 + 4, x1 - 4, y1 - 4, 3, fill=(38, 39, 44), outline=(84, 88, 96), width=E // 2)
    rect(x0 + 20, y0 + 10, x0 + 28, y0 + 42, 3, fill=(6, 6, 7))
    for k in range(5): linea([(x0 + 11, y0 + 12 + 7 * k), (x0 + 17, y0 + 12 + 7 * k)], AMBAR if k else ROJO, 1.0)
    for k in range(6): rect(x0 + 10 + 10 * (k % 3), y0 + 48 + 9 * (k // 3), x0 + 17 + 10 * (k % 3), y0 + 54 + 9 * (k // 3), 1, fill=(AMBAR, (76, 80, 88), ROJO, (76, 80, 88), VERDE, (76, 80, 88))[k])
    x0, y0, x1, y1 = R['tablero']
    for j in range((y1 - y0) * E): k = 48 - 22 * j / ((y1 - y0) * E); d.line([(x0 * E, y0 * E + j), (x1 * E, y0 * E + j)], fill=(int(k), int(k + 1), int(k + 4)))
    x0, y0, x1, y1 = R['cubo']; rect(x0, y0, x1, y1, fill=(26, 27, 30)); rect(x0 + 3, y0 + 3, x1 - 3, y1 - 3, 4, fill=(16, 17, 19), outline=METAL, width=E)
    disco((x0 + x1) / 2, (y0 + y1) / 2, 6.5, fill=(120, 24, 16), outline=AMBAR, width=E)
    x0, y0, x1, y1 = R['mamparo']; rect(x0, y0, x1, y1, fill=(24, 25, 28))
    for a in range(5): rect(x0 + 5 + 27.6 * a, y0 + 5, x0 + 28 + 27.6 * a, y1 - 5, 3, fill=(34, 35, 40), outline=(12, 12, 14), width=E)
    return np.dstack([np.asarray(im.resize((N, N), Image.LANCZOS)), np.full((N, N), 255, np.uint8)])


class Cabina(bc.Cabina):
    def __init__(s, Sa): s.Sa = Sa; s.t = Sa.textura_rgba('cabina', textura(), 0, 1)

    def tex(s, P, reg, pieza, tono=1.0, sub=(0, 0, 1, 1)):
        """P: arriba izq., arriba der., abajo der., abajo izq. (como la region del atlas)"""
        a = R[reg]; w, h = a[2] - a[0], a[3] - a[1]; m = 0.4
        u0, u1 = (a[0] + w * sub[0] + m) / N, (a[0] + w * sub[2] - m) / N; v0, v1 = (a[1] + h * sub[1] + m) / N, (a[1] + h * sub[3] - m) / N
        k = tono if isinstance(tono, (tuple, list)) else (tono,) * 4
        c = np.array([csc._rgb((255, 255, 255), k[i]) for i in (0, 1, 3, 2)], np.uint32)
        csc._cuad(s.Sa, 0, s.t, P, c, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], pieza=pieza)

    def salpicadero(s, pieza):
        t = s.tex; zf, yt, yb = -.425, .640, .430; (x0, x1), (ya, za), (yr, zr) = CUADRO_X, CUADRO_AB, CUADRO_AR
        zd, yd = (-.640, .705) if pieza == 0 else (-.560, .675)     # (por dentro, corta: detras asoma la calzada)
        for a, b, z in ((-X, x0 - .02, zf), (x0 - .02, x1 + .02, -.47), (x1 + .02, X, zf)):
            y = yt + (yd - yt) * (z - zf) / (zd - zf)
            t([(a, yd, zd), (b, yd, zd), (b, y, z), (a, y, z)], 'tablero', pieza, (1.3, 1.3, 1.0, 1.0), sub=((a + X) / (2 * X), 0, (b + X) / (2 * X), 1))
        def frente(a, b, y1=yt, y0=yb): return [(a, y1, zf), (b, y1, zf), (b, y0, zf - .02), (a, y0, zf - .02)]
        s.cinta([(-X, yt, zf), (-X, yb, zf - .02)], [(x0 - .02, yt, zf), (x0 - .02, yb, zf - .02)], [g(52), g(28)], pieza)
        s.cinta([(x0 - .02, ya - .02, zf + .02), (x0 - .02, yb, zf - .02)], [(x1 + .02, ya - .02, zf + .02), (x1 + .02, yb, zf - .02)], [g(44), g(24)], pieza)
        # la pantalla del centro, algo mas alta que el tablero y vuelta hacia el piloto
        p = [(-.085, .735, -.445), (.170, .735, -.470), (.170, .500, -.425), (-.085, .500, -.400)]
        t(p, 'radar', pieza, 1.15)
        at = [(q[0], q[1], -.52) for q in p]
        s.cinta([p[3], p[0], p[1], p[2]], [at[3], at[0], at[1], at[2]], [g(34), g(66), g(52), g(26)], pieza)
        s.cinta([(-.085, .5, -.40), (-.085, yb, zf - .02)], [(.170, .5, -.425), (.170, yb, zf - .02)], [g(48), g(26)], pieza)
        t(frente(.185, X, yt, .455), 'panel', pieza, 1.05); s.cinta([(.185, .455, zf - .018), (.185, yb, zf - .02)], [(X, .455, zf - .018), (X, yb, zf - .02)], g(40), pieza)
        s.cinta([(-X, yb, zf - .02), (-X, .40, zf - .08), (-X, .28, -.80), (-X, SUELO, -.84)], [(X, yb, zf - .02), (X, .40, zf - .08), (X, .28, -.80), (X, SUELO, -.84)], [g(38), g(14), g(10), g(16)], pieza)
        # el cuadro bajo su visera
        t([(x0, yr, zr), (x1, yr, zr), (x1, ya, za), (x0, ya, za)], 'cuadro', pieza, (1.1, 1.1, 1.2, 1.2))
        e, zv = .022, -.365
        arr = [(x0 - e, .655, -.55), (x0 - e, .740, -.485), (x0 - e, .782, zv - .02), (x0 - e, .772, zv), (x0 - .004, yr, zv + .002), (x0, yr, zr)]
        s.cinta(arr, [(-q[0] + x0 + x1, q[1], q[2]) for q in arr], [g(46), g(54), g(66), g(34), g(16), g(8)], pieza)
        for sg, xx in ((-1, x0), (1, x1)):
            o = xx + sg * e
            s.cinta([(o, .655, -.55), (o, .740, -.485), (o, .782, zv - .02), (o, .772, zv)], [(o, .56, -.50), (o, .56, -.48), (o, .56, za + .015), (o, .56, za + .03)], [g(26), g(30), g(38), g(32)], pieza)
            s.cinta([(o, .772, zv), (o, .56, za + .03)], [(xx, yr, zv + .002), (xx, ya, za + .025)], g(46), pieza)
            s.cinta([(xx, yr, zv + .002), (xx, ya, za + .025)], [(xx, yr, zr), (xx, ya, za)], [g(18), g(24)], pieza)
        s.cinta([(x0 - e, .56, za + .03), (x0, ya, za + .025), (x0, ya, za)], [(x1 + e, .56, za + .03), (x1, ya, za + .025), (x1, ya, za)], [g(40), g(58), g(26)], pieza)
        # la columna de la direccion
        c, sn = np.cos(INCLINA), np.sin(INCLINA); V = np.array(VOLANTE); ej = np.array([0, -sn, -c]); lad = np.array([1., 0, 0]); arrb = np.array([0, c, -sn])
        a, b = V + ej * .035, V + ej * .24; an = [np.radians(45 + 90 * k) for k in range(5)]
        s.cinta([a + (lad * np.cos(q) + arrb * np.sin(q)) * .042 for q in an], [b + (lad * np.cos(q) + arrb * np.sin(q)) * .055 for q in an], [g(48), g(48), g(24), g(24), g(48)], pieza)
        # el tunel entre los asientos y la palanca de empuje
        w, y0, y1, z0, z1 = .080, .455, .420, zf, .300
        t([(-w, y0, z0), (w, y0, z0), (w, y1, z1), (-w, y1, z1)], 'tunel', pieza, 1.1)
        for sg in (-1, 1): s.cinta([(sg * w, y0, z0), (sg * w, y1, z1)], [(sg * (w + .01), SUELO, z0), (sg * (w + .01), SUELO, z1)], [g(38), g(26)], pieza)
        m = np.array([0, .45, -.20]); q = np.array([0, .575, -.155])
        s.cinta([m - (.009, 0, 0), q - (.009, 0, 0)], [m + (.009, 0, 0), q + (.009, 0, 0)], [g(120), g(190)], pieza)
        s.caja(-.034, .034, .565, .600, -.175, -.135, 150, pieza, 'xXYZz')

    def tina(s, pieza):
        """los costados y el suelo (0 y 13) y, en la 0, el mamparo de detras de los asientos y la bandeja bajo la luneta"""
        zp, zq = (-.54, .62) if pieza == 0 else (-.56, .70)
        ya = .745 if pieza == 0 else .735
        for sg in (-1, 1): s.tex([(sg * X, ya, zp), (sg * X, ya, zq), (sg * X, SUELO, zq), (sg * X, SUELO, zp)], 'costado', pieza, 1.0 if pieza == 0 else .95)
        s.cinta([(-X, SUELO, -.84), (-X, SUELO, zq)], [(X, SUELO, -.84), (X, SUELO, zq)], [g(14), g(30)], pieza)
        if pieza == 0:
            s.tex([(-.55, .80, .66), (.55, .80, .66), (X, SUELO, .60), (-X, SUELO, .60)], 'mamparo', 0, (1.1, 1.1, .6, .6))
            s.cinta([(-.55, .80, .66), (-.50, .82, 1.0)], [(.55, .80, .66), (.50, .82, 1.0)], [g(34), g(18)], 0)

    def asientos(s):
        """dos baquets de cuero negro con los costados altos (el piloto a la izquierda; la copiloto, 3 cm mas atras)"""
        t = s.tex; w = .200
        for sg, dz in ((-1, 0.0), (1, .030)):
            c = sg * X0; a, b = c - w, c + w; z0, z1, y0, y1 = -.200 + dz, .285 + dz, .310, .258
            t([(a, y1, z1), (b, y1, z1), (b, y0, z0), (a, y0, z0)], 'cojin', 0, (.8, .8, 1.35, 1.35))
            s.cinta([(a, y0, z0), (a, y0 - .09, z0 + .02), (a + .03, SUELO, z0 + .06)], [(b, y0, z0), (b, y0 - .09, z0 + .02), (b - .03, SUELO, z0 + .06)], [g(84), g(52), g(16)], 0)
            y2, z2, e = .905, z1 + .125, .085; h = w - .025           # el respaldo, tumbado
            t([(c - h, y2, z2), (c + h, y2, z2), (b, y1, z1), (a, y1, z1)], 'respaldo', 0, (1.5, 1.5, .9, .9))
            s.cinta([(c - h, y2, z2), (c - h, y2, z2 + e), (a, y1, z1 + e)], [(c + h, y2, z2), (c + h, y2, z2 + e), (b, y1, z1 + e)], [g(92), g(66), g(24)], 0)
            for q in (-1, 1):                                       # los costados: una moldura recta en el cojin y otra en el respaldo
                def moldura(p0, p1, n, an, al):
                    """de p0 a p1, con la cara de dentro, el canto y la de fuera; n: hacia el ocupante; an, al: grueso y alto"""
                    p0, p1, n = (np.array(k, float) for k in (p0, p1, n)); o = np.array([q * an, 0, 0])
                    v = [(0 * o, 0), (o * .35, al), (o, al), (o, -.05)]
                    for (u0, h0), (u1, h1), k in zip(v[:-1], v[1:], (60, 70, 44)): s.cinta([p0 + u0 + n * h0, p1 + u0 + n * h0], [p0 + u1 + n * h1, p1 + u1 + n * h1], g(k), 0)
                    s.cinta([p0 + v[0][0], p0 + v[3][0]], [p0 + v[1][0] + n * al, p0 + v[2][0] + n * al], g(54), 0)
                    s.cinta([p1 + v[0][0], p1 + v[3][0]], [p1 + v[1][0] + n * al, p1 + v[2][0] + n * al], g(62), 0)
                x, x2 = c + q * w, c + q * h
                moldura((x, y0, z0), (x, y1, z1 - .02), (0, 1, 0), .030, .045)
                nr = np.array([0, z2 - z1, -(y2 - y1)]); nr /= np.linalg.norm(nr); nr = nr if nr[2] < 0 else -nr
                moldura((x, y1 + .05, z1 + .01), (x2, y2 - .05, z2 - .01), nr, .030, .050)
                s.cinta([(x2, y2, z2), (x, y1, z1)], [(x2, y2, z2 + e), (x, y1, z1 + e)], [g(80), g(44)], 0)
            hw, hz, ha, hb = .105, z2 + .015, 1.075, .925             # el reposacabezas
            t([(c - hw, ha, hz + .02), (c + hw, ha, hz + .02), (c + hw + .012, hb, hz), (c - hw - .012, hb, hz)], 'cabeza', 0, 1.6)
            s.cinta([(c - hw, ha, hz + .02), (c - hw, ha, hz + .075), (c - hw - .012, hb, hz + .07)], [(c + hw, ha, hz + .02), (c + hw, ha, hz + .075), (c + hw + .012, hb, hz + .07)], [g(110), g(90), g(48)], 0)
            for q in (-1, 1): s.cinta([(c + q * hw, ha, hz + .02), (c + q * (hw + .012), hb, hz)], [(c + q * hw, ha, hz + .075), (c + q * (hw + .012), hb, hz + .07)], g(72), 0)

    def volante(s):
        """en el marco de su pivote: el aro abierto por arriba en el plano xy, mirando a +z (al conductor); la demo lo inclina y lo gira"""
        an = np.radians(np.linspace(140, 400, 14)); r, a = RADIO, .016
        def aro(rr, z): return [(rr * np.cos(q), rr * np.sin(q), z) for q in an]
        for (r0, z0), (r1, z1), k in (((r - a, -.004), (r, .014), 92), ((r, .014), (r + a, -.004), 70), ((r + a, -.004), (r - a, -.004), 26)):
            s.cinta(aro(r0, z0), aro(r1, z1), g(k), P_VOLANTE)
        for sg in (-1, 1):
            for q, k in ((140, 120), (400, 120)):                     # los extremos, de metal
                c, sn = np.cos(np.radians(q)), np.sin(np.radians(q))
                if (c < 0) == (sg < 0): s.cinta([((r - .024) * c, (r - .024) * sn, .016), ((r + .024) * c, (r + .024) * sn, .016)], [((r - .024) * c, (r - .024) * sn - .03, .016), ((r + .024) * c, (r + .024) * sn - .03, .016)], g(k), P_VOLANTE)
            s.cinta([(sg * .04, .012, .002), (sg * (r - .008), .020, .002)], [(sg * .04, -.045, .002), (sg * (r - .010), -.022, .002)], [g(90), g(140)], P_VOLANTE)
        s.cinta([(-.018, -.045, .002), (-.014, -r + .008, .002)], [(.018, -.045, .002), (.014, -r + .008, .002)], [g(90), g(140)], P_VOLANTE)
        q = .050; s.tex([(-q, .032, .016), (q, .032, .016), (q, -.062, .016), (-q, -.062, .016)], 'cubo', P_VOLANTE, 1.3)
        k = [(-q, .032), (q, .032), (q, -.062), (-q, -.062), (-q, .032)]
        s.cinta([(*p, .016) for p in k], [(*p, -.03) for p in k], g(34), P_VOLANTE)

    def montantes(s):
        for sg in (-1, 1):
            s.cinta([(sg * X, .735, -.56), (sg * X, .735, .70)], [(sg * (X + .03), .757, -.56), (sg * (X + .03), .757, .70)], g(40), P_INTERIOR)
            b0 = np.array([sg * .615, .750, -.60]); b1 = b0 + (np.array([sg * .470, 1.190, -.14]) - b0) * 2.0   # (sigue hasta salir de la pantalla)
            d = np.array([-sg * .026, 0, .006]); f = np.array([sg * .010, 0, .03])
            s.cinta([b0, b1], [b0 + d, b1 + d], [g(36), g(48)], P_INTERIOR); s.cinta([b0 + d, b1 + d], [b0 + d + f, b1 + d + f], [g(22), g(30)], P_INTERIOR)


def monta(Sa, pz):
    """todo el habitaculo; pone los pivotes del volante y de la aguja en pz (ANI1)"""
    c = Cabina(Sa); c.asientos()
    for p in (0, P_INTERIOR): c.salpicadero(p); c.tina(p)
    c.volante(); c.montantes()
    (x0, x1), (ya, za), (yr, zr) = CUADRO_X, CUADRO_AB, CUADRO_AR; r = R['cuadro']
    n = np.array([0, zr - za, -(yr - ya)]); n = -n / np.linalg.norm(n); n = n if n[2] > 0 else -n
    p = np.array([x0 + (x1 - x0) * DIAL[0], yr + (ya - yr) * DIAL[1], zr + (za - zr) * DIAL[1]]) + n * .004
    c.aguja((DIAL_R - 4) * (x1 - x0) / (r[2] - r[0]))
    pz[P_VOLANTE] = (*VOLANTE, -INCLINA, 0); pz[P_AGUJA] = (*p, -np.arctan2(za - zr, yr - ya), 0)
    return dict(asiento=(*ASIENTO, 1))
