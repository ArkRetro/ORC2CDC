"""movil_cabina.py: el habitaculo de Blost-movil (tools/conv_movil.py), en los ejes del juego (x a los lados, y arriba, el morro en
-z). Alrededor de los ocupantes del juego: los de la furgoneta, con la misma postura, 0,70 m mas abajo, 0,94 m mas atras y mas juntos
(el coche mide 1,37 m de alto).
(Rev 2.15.70) Rehecho sobre las fotos de referencia del usuario (el de la 2.15.69 era de cabina de avion, con visera cuadrada y volante
abierto). (Rev 2.15.73) El salpicadero, otra vez, sobre otra foto suya: techo bajo y parabrisas en visera curva, panel de llaves y pilotos
detras del volante y un bloque de relojes apinados, girado hacia el piloto, que sigue la curva del cristal. Lo de la 2.15.70: salpicadero negro en arco, dos relojes grandes de aro blanco (el velocimetro, con la aguja que marca, y el cuentavueltas), seis
pequenos, una tableta con la ruta entre visores verdes, botones rojos y verdes, volante redondo de tres radios de acero con agujeros,
consola con la palanca, el freno de mano rojo y un mazo de cables rojos y amarillos, suelo de goma con tacos y dos baquets de cuero negro
acolchado con arnes. Dibujo propio: sin los emblemas ni los rotulos de las fotos (en la tableta y el cubo, los del coche del usuario).
El atlas es de 512 x 512 en VQ: el doble de detalle que el de antes en la mitad de sitio.
 - asientos, consola, costados, mamparo y salpicadero en la pieza 0 (se ven desde fuera por los cristales);
 - salpicadero, costados y techo en la 13 (la vista interior); volante en la 1 y aguja en la 3, en las dos vistas."""
import numpy as np
import conv_stl_coche as csc
import bloste_cabina as bc
from bloste_cabina import g, P_VOLANTE, P_AGUJA, P_INTERIOR, VEL_MAX, VEL_A0, VEL_A1

MODELO = 8                              # el de la tabla (tools/retrocars.py MOVIL): su asiento (tabla ASNT)
ASIENTO = (0.0, 0.049, 0.098)           # KT2: del asiento de ese modelo al de este coche (x, en espejo para la copiloto)
OJO = (-0.300, 1.065, 0.220)            # m: la vista interior, adelantada hacia el volante: mas carretera, aunque corte algo del volante y del salpicadero (pedido del usuario)
X0, X = 0.315, 0.600                    # el centro de cada asiento y el costado
VOLANTE = (-0.305, 0.657, -0.225)       # entre las manos del piloto
INCLINA, RADIO = np.radians(30.0), 0.205
SUELO = 0.165
N = 512
R = dict(cuadro=(0, 0, 400, 180), panel=(400, 0, 512, 90), goma=(400, 90, 512, 180), respaldo=(0, 180, 112, 340), cojin=(0, 340, 112, 440),
         costado=(112, 180, 336, 300), grano=(336, 180, 512, 244), consola=(112, 300, 192, 512), cables=(192, 300, 232, 512), radio=(336, 244, 464, 284),
         cubo=(232, 300, 312, 380), cabeza=(0, 440, 112, 512), mamparo=(312, 300, 512, 400), acero=(464, 244, 512, 284))
# el frente del salpicadero: un plano, de (CX0, CY1) a (CX1, CY0), con las fotos delante a ESC pixeles por metro; el arco lo recorta por arriba
CX0, ESC, CY1 = -0.590, 480.0, 0.815
CX1, CY0 = CX0 + 400 / ESC, CY1 - 180 / ESC
Z_AB, Z_AR = -.400, -.462               # el plano: z abajo y arriba
VELO, VUEL, DIAL_R, VUEL_R = (-.092, .716), (.187, .681), 25.0, 21.0   # el velocimetro (con aguja) y el cuentavueltas, en el bloque del centro
X_BL, GIRO_BL = -.160, .20               # el bloque de relojes: donde empieza y cuanto se gira hacia el piloto (m por m)
ARCO = ((-.600, .768), (-.500, .772), (-.400, .775), (-.300, .776), (-.200, .776), (-.160, .778), (-.110, .791), (-.050, .799), (.020, .802), (.080, .799), (.140, .789), (.190, .770), (.2425, .728))   # (2.15.73: bajo y recto delante del piloto; el bloque de relojes sigue la curva del cristal)
MARCO = ((1.30, -.020, .43), (1.10, .068, .42), (.92, .138, .41), (.70, .202, .40), (.47, .246, .395), (.24, .270, .39), (0.0, .277, .39))   # (techo, a peticion del usuario: el parabrisas de su foto, una visera curva y baja: 146 pixeles en el centro y mas a los lados, sin montantes)
AMBAR, ROJO, VERDE, METAL, NEGRO, BLANCO = (255, 178, 60), (232, 34, 26), (120, 250, 60), (150, 154, 160), (9, 9, 11), (236, 236, 228)


def _zx(x): return GIRO_BL * np.maximum(0, x - X_BL)       # (el bloque de relojes, girado hacia el piloto)
def _z(y): return Z_AB + (Z_AR - Z_AB) * (y - CY0) / (CY1 - CY0)


def textura():
    """el atlas de la cabina, 512 x 512, dibujado a 3x"""
    from PIL import Image, ImageDraw
    import fuentes
    E = 3; im = Image.new('RGB', (N * E, N * E), (22, 22, 24)); d = ImageDraw.Draw(im); az = np.random.default_rng(1989)
    def F(t): return fuentes.cargar('DejaVuSans-Bold.ttf', int(t * E))
    def rect(x0, y0, x1, y1, r=0, **k):
        b = [x0 * E, y0 * E, x1 * E - 1, y1 * E - 1]
        d.rounded_rectangle(b, radius=r * E, **k) if r else d.rectangle(b, **k)
    def texto(x, y, s, t, c=BLANCO): d.text((x * E, y * E), s, font=F(t), fill=c, anchor='mm')
    def linea(p, c, w=1.0): d.line([(a * E, b * E) for a, b in p], fill=c, width=max(1, int(w * E)), joint='curve')
    def disco(x, y, r, **k): d.ellipse([(x - r) * E, (y - r) * E, (x + r) * E, (y + r) * E], **k)
    def grano(reg, tono, fuerza=5, paso=2):
        """plastico o cuero de grano fino"""
        x0, y0, x1, y1 = [q * E for q in R[reg]]; h, w = (y1 - y0) // (paso * E), (x1 - x0) // (paso * E)
        a = az.normal(0, fuerza, (h, w)); a = Image.fromarray(np.uint8(np.clip(a + tono, 0, 255))).resize((x1 - x0, y1 - y0), Image.BICUBIC); im.paste(Image.merge('RGB', (a, a, a.point(lambda v: v + 2))), (x0, y0))
    def tornillo(x, y): disco(x, y, 1.9, fill=(104, 107, 112)); linea([(x - 1, y - 1), (x + 1, y + 1)], (30, 30, 32), .5)
    def boton(x, y, r, c):
        disco(x, y, r + 1.7, fill=(86, 88, 94)); disco(x, y, r + .7, fill=(14, 14, 15)); disco(x, y, r, fill=tuple(int(q * .72) for q in c)); disco(x - r * .2, y - r * .25, r * .55, fill=c)
    def palanquita(x, y, arriba=True): disco(x, y, 3.0, fill=(120, 123, 128)); disco(x, y, 1.8, fill=(20, 20, 22)); linea([(x, y), (x, y + (-6 if arriba else 6))], (214, 216, 220), 1.9)
    def reloj(x, y, r, fondo=(12, 12, 14), marca=BLANCO, aguja=None, n=8, aro=BLANCO, rojo=0):
        """aro cromado, aro blanco, marcas de 225 a -45 grados"""
        disco(x, y, r + 2.4, fill=(20, 20, 22)); disco(x, y, r + 1.6, fill=METAL); disco(x, y, r + .4, fill=(40, 41, 45)); disco(x, y, r - .4, fill=aro); disco(x, y, r - max(1.3, r * .08), fill=fondo)
        for k in range(n + 1 if n else 0):
            t = np.radians(225 - 270 * k / n); c, s = np.cos(t), np.sin(t); a, b = r * .88, r * .68
            linea([(x + a * c, y - a * s), (x + b * c, y - b * s)], ROJO if k > n - rojo else marca, max(.9, r * .06))
        if aguja is not None:
            t = np.radians(225 - 270 * aguja); c, s = np.cos(t), np.sin(t); linea([(x - r * .18 * c, y + r * .18 * s), (x + r * .74 * c, y - r * .74 * s)], (255, 96, 28), max(1.0, r * .075)); disco(x, y, r * .14, fill=(70, 72, 78))
    def px(x, y): return (x - CX0) * ESC, (CY1 - y) * ESC
    # ---- el frente del salpicadero
    grano('cuadro', 25, 5)
    # (Rev 2.15.73, sobre la foto del usuario) detras del volante, un panel negro liso con una fila de llaves y dos cajas de pilotos
    for k in range(9): x_, y_ = px(-.452 + .030 * k, .742); palanquita(x_, y_, k % 3 != 1)
    x_, y_ = px(-.560, .752); rect(x_ - 9, y_ - 4, x_ + 33, y_ + 40, 2, fill=(15, 15, 17), outline=(52, 54, 59), width=E // 2)
    for k in range(12): boton(x_ + 1 + 11 * (k % 3 + k % 2 * .3), y_ + 4 + 9.5 * (k // 3), 1.8, (ROJO, ROJO, VERDE, ROJO, AMBAR)[k % 5])
    x_, y_ = px(-.300, .712); rect(x_ - 22, y_ - 7, x_ + 34, y_ + 44, 2, fill=(15, 15, 17), outline=(52, 54, 59), width=E // 2)
    for k in range(15): boton(x_ - 15 + 10.5 * (k % 5), y_ + 2 + 15 * (k // 5), 2.4, (ROJO, BLANCO, ROJO, VERDE, ROJO, AMBAR)[k * 7 % 6])
    # el bloque de relojes: dos grandes y siete pequenos, apinados, con pilotos entre ellos
    x_, _ = px(X_BL, 0); rect(x_, 0, 400, 180, 0, fill=(15, 15, 17)); linea([(x_ + .7, 0), (x_ + .7, 180)], (66, 68, 74), 1.2)
    (vx, vy), (tx, ty) = px(*VELO), px(*VUEL); r = DIAL_R; r2 = VUEL_R
    reloj(vx, vy, r, n=0); reloj(tx, ty, r2, n=0)
    for k in range(0, VEL_MAX + 1, 20):
        t = np.radians(VEL_A0 + (VEL_A1 - VEL_A0) * k / VEL_MAX); c, s = np.cos(t), np.sin(t); q = k % 100 == 0; a, b = r * .88, r * (.68 if q else .78)
        linea([(vx + a * c, vy - a * s), (vx + b * c, vy - b * s)], BLANCO if k < 320 else ROJO, 1.6 if q else .9)
        if q: texto(vx + r * .46 * c, vy - r * .46 * s + .5, str(k // 100), 7.4)
    texto(vx, vy + r * .72, 'x100', 5.0, (255, 150, 60))
    for k in range(0, 21):
        t = np.radians(225 - 270 * k / 20); c, s = np.cos(t), np.sin(t); q = k % 4 == 0; a, b = r2 * .88, r2 * (.68 if q else .78)
        linea([(tx + a * c, ty - a * s), (tx + b * c, ty - b * s)], BLANCO if k < 16 else ROJO, 1.5 if q else .9)
        if q: texto(tx + r2 * .46 * c, ty - r2 * .46 * s + .5, str(k // 2), 6.6)
    t = np.radians(225 - 270 * .42); linea([(tx, ty), (tx + r2 * .74 * np.cos(t), ty - r2 * .74 * np.sin(t))], (255, 96, 28), 2.0); disco(tx, ty, 3.2, fill=(70, 72, 78))
    for (x, y), a in zip(((-.004, .754), (.053, .757), (.108, .745), (.000, .696), (.057, .699), (.109, .685), (-.120, .636), (-.058, .640), (.003, .638), (.060, .641), (.117, .627)), (.4, .62, .3, .75, .5, .55, .2, .45, .66, .35, .58)):
        reloj(*px(x, y), 10.6, aguja=a, n=6, rojo=1)
    for k, (x, y) in enumerate(((.0245, .726), (.081, .727), (-.030, .725), (.029, .669), (.085, .669), (-.028, .668), (.142, .742), (.152, .632), (.182, .612), (.212, .626))):
        boton(*px(x, y), 2.7, (ROJO, VERDE, ROJO, ROJO, AMBAR, VERDE, ROJO, ROJO, VERDE, ROJO)[k])
    # debajo, los botones de la consola: el teclado de colores y las llaves
    for k in range(18): x_, y_ = px(-.100 + .034 * (k % 9), .575 - .032 * (k // 9)); rect(x_ - 5.5, y_ - 4.5, x_ + 5.5, y_ + 4.5, 1.2, fill=((190, 30, 24), (24, 130, 60), (190, 190, 184), (190, 30, 24), (40, 42, 47))[k * 3 % 5])
    for k in range(9): x_, y_ = px(-.100 + .034 * k, .500); palanquita(x_, y_, k % 2 == 0)
    for x_, y_ in ((-.575, .47), (-.18, .47), (-.145, .47), (.228, .47), (.228, .74), (-.18, .755)): tornillo(*px(x_, y_))
    for k in range(5): linea([px(-.50, .53 - .011 * k), px(-.20, .53 - .011 * k)], (9, 9, 10), 2.4)      # (una rejilla)
    # ---- el panel de la copiloto: una pantalla apagada, pilotos rojos y verdes y llaves
    x0, y0, x1, y1 = R['panel']; grano('panel', 26, 5); rect(x0 + 4, y0 + 8, x0 + 52, y1 - 26, 3, fill=(52, 54, 59)); rect(x0 + 7, y0 + 11, x0 + 49, y1 - 29, 2, fill=(8, 10, 13)); linea([(x0 + 13, y1 - 33), (x0 + 32, y0 + 14)], (26, 31, 38), 3)
    for k in range(6): boton(x0 + 64 + 16 * (k % 3), y0 + 18 + 18 * (k // 3), 4.4, (ROJO, ROJO, AMBAR, VERDE, VERDE, ROJO)[k])
    for k in range(6): palanquita(x0 + 12 + 17.5 * k, y1 - 12, k % 2 == 0)
    for a in (x0 + 4, x1 - 4): tornillo(a, y0 + 5); tornillo(a, y1 - 4)
    # ---- el suelo de goma con tacos
    x0, y0, x1, y1 = R['goma']; rect(x0, y0, x1, y1, fill=(16, 16, 18))
    for j in range(8):
        for i in range(10): a, b = x0 + 5.6 + 11.2 * i, y0 + 5.6 + 11.2 * j; disco(a, b, 3.6, fill=(44, 45, 49)); disco(a - .7, b - .8, 2.2, fill=(74, 76, 82))
    # ---- cuero negro acolchado en cuadros, con pespunte y brillo en cada almohadilla
    def cuero(reg, ax, ay, orla):
        x0, y0, x1, y1 = R[reg]; grano(reg, 30, 3); w, h = (x1 - x0 - 2 * orla) / ax, (y1 - y0 - 8) / ay
        for j in range(ay):
            for i in range(ax):
                a, b = x0 + orla + w * i, y0 + 4 + h * j; rect(a, b, a + w, b + h, 4, fill=(13, 13, 14)); rect(a + 1.2, b + 1.2, a + w - 1.2, b + h - 1.2, 4, fill=(46, 47, 51)); rect(a + 3, b + 2.6, a + w - 3, b + h * .55, 4, fill=(60, 61, 66)); rect(a + 5, b + 4, a + w - 6, b + h * .30, 3, fill=(80, 82, 88))
        for a in (x0 + orla - 3, x1 - orla + 2.4): linea([(a, y0), (a, y1)], (92, 94, 100), .8)
    cuero('respaldo', 3, 5, 14); cuero('cojin', 3, 3, 14); cuero('cabeza', 1, 1, 10)
    # el arnes: dos tirantes grises con su costura en el respaldo, y las cintas y el cierre rojo en el cojin
    x0, y0, x1, y1 = R['respaldo']
    for q in (-1, 1): m = (x0 + x1) / 2; linea([(m + q * 19, y0), (m + q * 16, y1)], (18, 18, 20), 13); linea([(m + q * 19, y0), (m + q * 16, y1)], (74, 77, 84), 11); linea([(m + q * 19, y0), (m + q * 16, y1)], (92, 95, 102), 1); rect(m + q * 17 - 7, y1 - 46, m + q * 17 + 7, y1 - 34, 1.5, fill=(178, 182, 188)); rect(m + q * 17 - 4.5, y1 - 42.5, m + q * 17 + 4.5, y1 - 37.5, 1, fill=(24, 24, 26))
    x0, y0, x1, y1 = R['cojin']; m = (x0 + x1) / 2
    linea([(x0 + 2, y0 + 16), (m, y0 + 26), (x1 - 2, y0 + 16)], (18, 18, 20), 13); linea([(x0 + 2, y0 + 16), (m, y0 + 26), (x1 - 2, y0 + 16)], (74, 77, 84), 11)
    for q in (-1, 1): rect(m + q * 29 - 5, y0 + 13, m + q * 29 + 5, y0 + 27, 1, fill=(226, 228, 230))
    disco(m, y0 + 25, 9, fill=(24, 24, 26)); disco(m, y0 + 25, 7.4, fill=(140, 144, 150)); disco(m, y0 + 25, 5, fill=ROJO); linea([(m - 8, y0 + 32), (m + 8, y0 + 18)], ROJO, 3.4)
    # ---- el costado: cuero liso con pespunte, tirador y una rejilla de altavoz
    x0, y0, x1, y1 = R['costado']; grano('costado', 30, 4); rect(x0, y0, x1, y0 + 9, fill=(52, 53, 58)); linea([(x0, y0 + 9.5), (x1, y0 + 9.5)], (10, 10, 11), 1.6); linea([(x0, y0 + 13), (x1, y0 + 13)], (96, 98, 104), .8)
    rect(x0 + 92, y0 + 26, x0 + 158, y0 + 37, 5, fill=(12, 12, 13)); rect(x0 + 94, y0 + 26, x0 + 156, y0 + 34, 4, fill=(62, 64, 69)); rect(x0 + 97, y0 + 27.5, x0 + 153, y0 + 29.5, 1, fill=(104, 107, 113))
    disco(x0 + 40, y0 + 62, 25, fill=(14, 14, 15), outline=(76, 78, 84), width=E)
    for j in range(-6, 7):
        for i in range(-6, 7):
            if i * i + j * j < 40: disco(x0 + 40 + 3.5 * i, y0 + 62 + 3.5 * j, 1.0, fill=(58, 60, 65))
    rect(x0 + 84, y0 + 52, x1 - 12, y1 - 12, 6, fill=(24, 24, 26), outline=(12, 12, 13), width=E); rect(x0 + 88, y0 + 56, x1 - 16, y0 + 74, 5, fill=(40, 41, 45))
    # ---- el vinilo de la tapa del salpicadero, con un pespunte
    grano('grano', 33, 6); x0, y0, x1, y1 = R['grano']; linea([(x0, y1 - 7), (x1, y1 - 7)], (12, 12, 13), 1.4)
    for a in range(x0 + 1, x1, 6): linea([(a, y1 - 9.5), (a + 3.4, y1 - 9.5)], (98, 100, 106), .9)
    # ---- la consola: la rejilla de la palanca, sus botones y un cofre de cuero
    x0, y0, x1, y1 = R['consola']; grano('consola', 28, 4); rect(x0 + 5, y0 + 6, x1 - 5, y0 + 92, 3, fill=(36, 37, 40), outline=(88, 91, 97), width=E); rect(x0 + 30, y0 + 16, x0 + 40, y0 + 78, 4, fill=(5, 5, 6))
    for k, s in enumerate('PRND2'): texto(x0 + 52, y0 + 22 + 13 * k, s, 8, ROJO if s == 'D' else BLANCO)
    for k in range(4): boton(x0 + 17, y0 + 22 + 15 * k, 3.6, (ROJO, VERDE, ROJO, AMBAR)[k])
    for q in ((9, 10), (x1 - x0 - 9, 10), (9, 88), (x1 - x0 - 9, 88)): tornillo(x0 + q[0], y0 + q[1])
    rect(x0 + 5, y0 + 104, x1 - 5, y1 - 6, 5, fill=(44, 45, 49), outline=(11, 11, 12), width=E); rect(x0 + 10, y0 + 109, x1 - 10, y0 + 150, 5, fill=(56, 57, 62))
    # ---- el mazo de cables
    x0, y0, x1, y1 = R['cables']; rect(x0, y0, x1, y1, fill=(12, 12, 13))
    for k, (c, w) in enumerate((((206, 28, 24), 6), ((160, 18, 18), 5), ((236, 196, 60), 3), ((216, 34, 28), 6), ((226, 226, 220), 2.6), ((232, 150, 40), 3), ((40, 42, 46), 5))):
        a = x0 + 5 + 5.1 * k; p = [(a + 1.6 * np.sin(b * .055 + k * 1.7), b) for b in range(y0, y1 + 4, 6)]; linea(p, tuple(int(q * .55) for q in c), w); linea([(u - .5, v) for u, v in p], c, w * .55)
    for b in range(y0 + 20, y1, 48): rect(x0 + 1, b, x1 - 1, b + 5, 1, fill=(24, 24, 26))
    # ---- un radio del volante: acero cepillado con tres agujeros (del cubo, a la izquierda, al aro)
    x0, y0, x1, y1 = R['radio']
    for j in range((y1 - y0) * E): k = 196 - 70 * abs(j / ((y1 - y0) * E) - .38) + 9 * np.sin(j * 1.9); d.line([(x0 * E, y0 * E + j), (x1 * E, y0 * E + j)], fill=(int(k), int(k + 2), int(k + 6)))
    for a, r_ in ((x0 + 38, 9.5), (x0 + 67, 8.2), (x0 + 93, 6.8)): disco(a, (y0 + y1) / 2, r_, fill=(110, 113, 118)); disco(a + .8, (y0 + y1) / 2 + .8, r_ - 1.4, fill=(12, 12, 14))
    x0, y0, x1, y1 = R['acero']
    for j in range((y1 - y0) * E): k = 205 - 110 * j / ((y1 - y0) * E); d.line([(x0 * E, y0 * E + j), (x1 * E, y0 * E + j)], fill=(int(k), int(k + 2), int(k + 6)))
    # ---- el cubo: aro de acero con seis tornillos y una B
    x0, y0, x1, y1 = R['cubo']; rect(x0, y0, x1, y1, fill=(150, 153, 158)); x_, y_ = (x0 + x1) / 2, (y0 + y1) / 2; disco(x_, y_, 39, fill=(186, 189, 194)); disco(x_, y_, 28, fill=(60, 62, 67)); disco(x_, y_, 26, fill=(14, 14, 16))
    for k in range(6): c, s = np.cos(k * np.pi / 3 + .52), np.sin(k * np.pi / 3 + .52); disco(x_ + 33.4 * c, y_ + 33.4 * s, 2.7, fill=(48, 50, 54))
    disco(x_, y_, 21.5, outline=(170, 173, 178), width=E); texto(x_, y_ + .5, 'B', 27)
    # ---- el mamparo de detras, acolchado
    x0, y0, x1, y1 = R['mamparo']; grano('mamparo', 26, 4)
    for a in range(5): rect(x0 + 5 + 38.5 * a, y0 + 5, x0 + 41 + 38.5 * a, y1 - 5, 5, fill=(36, 37, 40), outline=(11, 11, 12), width=E); rect(x0 + 10 + 38.5 * a, y0 + 10, x0 + 36 + 38.5 * a, y0 + 38, 5, fill=(46, 47, 51))
    return np.dstack([np.asarray(im.resize((N, N), Image.LANCZOS)), np.full((N, N), 255, np.uint8)])


class Cabina(bc.Cabina):
    def __init__(s, Sa):
        import vq
        s.Sa = Sa; b, _ = vq.codifica(textura(), 1, tiempo=1e9); s.t = Sa.textura('cabina', N, N, 1 | 0x100 | 255 << 16, 0, b)

    def _uv(s, reg, u, v):
        a = R[reg]; m = .6; w, h = a[2] - a[0] - 2 * m, a[3] - a[1] - 2 * m; return (a[0] + m + w * u) / N, (a[1] + m + h * v) / N

    def tex(s, P, reg, pieza, tono=1.0, sub=(0, 0, 1, 1)):
        """P: arriba izq., arriba der., abajo der., abajo izq. (como la region del atlas)"""
        k = tono if isinstance(tono, (tuple, list)) else (tono,) * 4
        c = np.array([csc._rgb((255, 255, 255), k[i]) for i in (0, 1, 3, 2)], np.uint32)
        csc._cuad(s.Sa, 0, s.t, P, c, [s._uv(reg, sub[i], sub[j]) for i, j in ((0, 1), (2, 1), (2, 3), (0, 3))], pieza=pieza)

    def banda(s, A, Bp, reg, ua, ub, pieza, tono=(1.0, 1.0)):
        """una tira con textura entre dos polilineas; ua, ub: las (u, v) de cada punto en la region"""
        n = len(A); P = np.empty((2 * n, 3)); P[0::2] = A; P[1::2] = Bp; uv = np.empty((2 * n, 2)); uv[0::2] = [s._uv(reg, *q) for q in ua]; uv[1::2] = [s._uv(reg, *q) for q in ub]
        c = np.empty(2 * n, np.uint32); c[0::2] = csc._rgb((255, 255, 255), tono[0]); c[1::2] = csc._rgb((255, 255, 255), tono[1]); s.Sa.malla(0, s.t, P, c, uv, pieza=pieza)

    def salpicadero(s, pieza):
        dentro = pieza == P_INTERIOR; t = s.tex; arco = np.array(ARCO if dentro else ARCO[::2]); xs, ys = arco.T; n = len(xs); u = (xs - xs[0]) / (xs[-1] - xs[0])
        def cu(x, y): return min(1.0, max(0.0, (x - CX0) / (CX1 - CX0))), (CY1 - y) / (CY1 - CY0)
        # el frente, recortado por el arco
        s.banda([(x, y, _z(y) + _zx(x)) for x, y in arco], [(x, CY0, Z_AB + _zx(x)) for x in xs], 'cuadro', [cu(x, y) for x, y in arco], [cu(x, CY0) for x in xs], pieza, (1.0, 1.0))
        # la visera: un canto redondeado que sale hacia el piloto, y la tapa hasta el cristal
        lab = [(0, .004, .0, 30), (.010, -.002, .040, 18), (.018, .006, .048, 52), (.026, .014, .036, 64), (.029, .017, .010, 46)]   # (cuanto se ensancha, dy, dz, tono)
        L = [[(x + (x > .1) * a, y + b, _z(y) + _zx(x) + c) for x, y in arco] for a, b, c, _ in lab]
        for k in range(len(lab) - 1): A, Bp = L[k], L[k + 1]; P = np.empty((2 * n, 3)); P[0::2] = A; P[1::2] = Bp; c = np.empty(2 * n, np.uint32); c[0::2] = g(lab[k][3]); c[1::2] = g(lab[k + 1][3]); s.Sa.malla(0, -1, P, c, pieza=pieza)
        fin = [(x + (x > .1) * .029, .700 + .35 * (y - .700), -.640) if not dentro else (x + (x > .1) * .029, y - .015, _z(y) - .075) for x, y in arco]
        s.banda(fin, L[-1], 'grano', [(q, 0) for q in u], [(q, 1) for q in u], pieza, (.7, 1.0))
        # el costado derecho del arco, hacia los pies de la copiloto
        xd = xs[-1]; yd = ys[-1]; s.cinta([(xd, yd + .017, _z(yd) + _zx(xd) + .01), (xd, .56, _z(.56) + _zx(xd)), (xd, CY0, Z_AB + _zx(xd))], [(xd + .029, yd + .017, _z(yd) - .07), (xd + .029, .56, -.50), (xd + .029, CY0, -.50)], [g(66), g(40), g(20)], pieza)
        # el lado de la copiloto: una repisa mas baja y retrasada con su panel
        a, zf, ya, yb = xd + .02, -.485, .668 if not dentro else .738, .490 if not dentro else .560   # (por dentro, mas alta: cierra la cabina por la derecha)
        t([(a, ya + .012, -.640 if not dentro else -.56), (X, ya + .012, -.640 if not dentro else -.56), (X, ya, zf + .012), (a, ya, zf + .012)], 'grano', pieza, (.7, .7, 1.0, 1.0), sub=(0, 0, .6, 1))
        s.cinta([(a, ya, zf + .012), (a, ya - .014, zf + .016), (a, ya - .022, zf)], [(X, ya, zf + .012), (X, ya - .014, zf + .016), (X, ya - .022, zf)], [g(88), g(62), g(20)], pieza)
        t([(a, ya - .022, zf), (X, ya - .022, zf), (X, yb, zf + .02), (a, yb, zf + .02)], 'panel', pieza, 1.0)
        s.cinta([(a, yb, zf + .02), (a, yb - .012, zf - .01), (a, .30, -.80), (a, SUELO, -.84)], [(X, yb, zf + .02), (X, yb - .012, zf - .01), (X, .30, -.80), (X, SUELO, -.84)], [g(58), g(16), g(10), g(14)], pieza)
        # debajo del cuadro, los pies del piloto
        s.cinta([(-X, CY0, Z_AB), (-X, CY0 - .015, Z_AB - .02), (-X, .28, -.80), (-X, SUELO, -.84)], [(xd, CY0, Z_AB), (xd, CY0 - .015, Z_AB - .02), (xd, .28, -.80), (xd, SUELO, -.84)], [g(54), g(16), g(9), g(14)], pieza)
        # la columna de la direccion
        c, sn = np.cos(INCLINA), np.sin(INCLINA); V = np.array(VOLANTE); ej = np.array([0, -sn, -c]); lad = np.array([1., 0, 0]); arrb = np.array([0, c, -sn])
        p, q = V + ej * .030, V + ej * .22; an = np.radians(np.linspace(0, 360, 7)); s.cinta([p + (lad * np.cos(k) + arrb * np.sin(k)) * .036 for k in an], [q + (lad * np.cos(k) + arrb * np.sin(k)) * .042 for k in an], [g(70), g(96), g(96), g(70), g(30), g(30), g(70)], pieza)
        # la consola entre los asientos, inclinada desde el salpicadero, con el mazo de cables a su derecha
        w, z0, z1, y0, y1 = .078, Z_AB + .01, .300, .480, .420
        t([(-w, y0, z0), (w * .7, y0, z0), (w * .7, y1, z1), (-w, y1, z1)], 'consola', pieza, 1.0)
        t([(w * .7, y0 - .004, z0), (w * 1.25, y0 - .030, z0), (w * 1.25, y1 - .03, z1), (w * .7, y1 - .004, z1)], 'cables', pieza, 1.0)
        for x, h in ((-w, 0), (w * 1.25, .03)): s.cinta([(x, y0 - h, z0), (x, y1 - h, z1)], [(x + np.sign(x) * .01, SUELO, z0), (x + np.sign(x) * .01, SUELO, z1)], [g(38), g(28)], pieza)
        # la palanca, de acero con el puno negro, y el freno de mano rojo
        def z_(z): return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
        zp = -.285; m = np.array([-.013, z_(zp), zp]); q = m + (0, .105, .035)
        for e in ((.007, 0, 0), (0, 0, .007)): s.cinta([m - e, q - e], [m + e, q + e], [g(120), g(206)], pieza)
        s.caja(-.040, .014, q[1] - .006, q[1] + .022, q[2] - .014, q[2] + .014, 74, pieza, 'xXYZz')
        m = np.array([.030, z_(-.16), -.16]); q = m + (0, .060, -.105); e = np.array([.009, 0, 0]); f = np.array([0, .009, .005])
        s.cinta([m - e, q - e], [m + e, q + e], [0xFF7A1210, 0xFFE02420], pieza); s.cinta([m - e, q - e], [m - e - f, q - e - f], [0xFF50100E, 0xFF901814], pieza)

    def tina(s, pieza):
        """los costados y el suelo (0 y 13) y, en la 0, el mamparo de detras de los asientos y la bandeja bajo la luneta"""
        dentro = pieza == P_INTERIOR; zp, zq = (-.54, .62) if not dentro else (-.56, .70); ya = .745 if not dentro else .705
        for sg in (-1, 1): s.tex([(sg * X, ya, zp), (sg * X, ya, zq), (sg * X, SUELO, zq), (sg * X, SUELO, zp)], 'costado', pieza, 1.0)
        for sg in (-1, 1): s.cinta([(sg * X, .47, -.84), (sg * X, .47, zp)], [(sg * X, SUELO, -.84), (sg * X, SUELO, zp)], [g(10), g(20)], pieza)   # (junto a los pies: ahi se veia la calle)
        for x0, x1 in ((-X, -.08), (.09, X)): s.tex([(x0, SUELO, -.84), (x1, SUELO, -.84), (x1, SUELO, -.10), (x0, SUELO, -.10)], 'goma', pieza, (.7, .7, 1.0, 1.0))
        s.cinta([(-X, SUELO, -.10), (-X, SUELO, zq)], [(X, SUELO, -.10), (X, SUELO, zq)], [g(18), g(30)], pieza)
        if not dentro:
            s.tex([(-.55, .80, .66), (.55, .80, .66), (X, SUELO, .60), (-X, SUELO, .60)], 'mamparo', 0, (1.0, 1.0, .5, .5))
            s.cinta([(-.55, .80, .66), (-.50, .82, 1.0)], [(.55, .80, .66), (.50, .82, 1.0)], [g(30), g(16)], 0)

    def asientos(s):
        """dos baquets de cuero negro acolchado, con arnes y los costados altos (el piloto a la izquierda; la copiloto, 3 cm mas atras)"""
        t = s.tex; w = .200
        for sg, dz in ((-1, 0.0), (1, .030)):
            c = sg * X0; a, b = c - w, c + w; z0, z1, y0, y1 = -.200 + dz, .285 + dz, .310, .258
            t([(a, y1, z1), (b, y1, z1), (b, y0, z0), (a, y0, z0)], 'cojin', 0, (.8, .8, 1.0, 1.0))
            s.cinta([(a, y0, z0), (a, y0 - .09, z0 + .02), (a + .03, SUELO, z0 + .06)], [(b, y0, z0), (b, y0 - .09, z0 + .02), (b - .03, SUELO, z0 + .06)], [g(70), g(42), g(14)], 0)
            y2, z2, e = .905, z1 + .125, .085; h = w - .025           # el respaldo, tumbado
            t([(c - h, y2, z2), (c + h, y2, z2), (b, y1, z1), (a, y1, z1)], 'respaldo', 0, (1.0, 1.0, .8, .8))
            s.cinta([(c - h, y2, z2), (c - h, y2, z2 + e), (a, y1, z1 + e)], [(c + h, y2, z2), (c + h, y2, z2 + e), (b, y1, z1 + e)], [g(74), g(50), g(18)], 0)
            for q in (-1, 1):                                       # los costados: una moldura recta en el cojin y otra en el respaldo
                def moldura(p0, p1, n, an, al):
                    """de p0 a p1, con la cara de dentro, el canto y la de fuera; n: hacia el ocupante; an, al: grueso y alto"""
                    p0, p1, n = (np.array(k, float) for k in (p0, p1, n)); o = np.array([q * an, 0, 0])
                    v = [(0 * o, 0), (o * .35, al), (o, al), (o, -.05)]
                    for (u0, h0), (u1, h1), k in zip(v[:-1], v[1:], (44, 62, 32)): s.cinta([p0 + u0 + n * h0, p1 + u0 + n * h0], [p0 + u1 + n * h1, p1 + u1 + n * h1], g(k), 0)
                    s.cinta([p0 + v[0][0], p0 + v[3][0]], [p0 + v[1][0] + n * al, p0 + v[2][0] + n * al], g(44), 0)
                    s.cinta([p1 + v[0][0], p1 + v[3][0]], [p1 + v[1][0] + n * al, p1 + v[2][0] + n * al], g(50), 0)
                x, x2 = c + q * w, c + q * h
                moldura((x, y0, z0), (x, y1, z1 - .02), (0, 1, 0), .030, .045)
                nr = np.array([0, z2 - z1, -(y2 - y1)]); nr /= np.linalg.norm(nr); nr = nr if nr[2] < 0 else -nr
                moldura((x, y1 + .05, z1 + .01), (x2, y2 - .05, z2 - .01), nr, .030, .050)
                s.cinta([(x2, y2, z2), (x, y1, z1)], [(x2, y2, z2 + e), (x, y1, z1 + e)], [g(62), g(34)], 0)
            hw, hz, ha, hb = .105, z2 + .015, 1.075, .925             # el reposacabezas
            t([(c - hw, ha, hz + .02), (c + hw, ha, hz + .02), (c + hw + .012, hb, hz), (c - hw - .012, hb, hz)], 'cabeza', 0, 1.0)
            s.cinta([(c - hw, ha, hz + .02), (c - hw, ha, hz + .075), (c - hw - .012, hb, hz + .07)], [(c + hw, ha, hz + .02), (c + hw, ha, hz + .075), (c + hw + .012, hb, hz + .07)], [g(84), g(66), g(34)], 0)
            for q in (-1, 1): s.cinta([(c + q * hw, ha, hz + .02), (c + q * (hw + .012), hb, hz)], [(c + q * hw, ha, hz + .075), (c + q * (hw + .012), hb, hz + .07)], g(52), 0)

    def volante(s):
        """en el marco de su pivote: redondo, en el plano xy, mirando a +z (al conductor); la demo lo inclina y lo gira"""
        an = np.radians(np.linspace(0, 360, 25)); r, a = RADIO, .0155
        def aro(rr, z): return [(rr * np.cos(q), rr * np.sin(q), z) for q in an]
        for (r0, z0, k0), (r1, z1, k1) in (((r - a, -.002, 20), (r - a * .4, .013, 62)), ((r - a * .4, .013, 62), (r + a * .5, .013, 78)), ((r + a * .5, .013, 78), (r + a, -.002, 26)), ((r + a, -.002, 26), (r - a, -.002, 20))):
            P = np.empty((50, 3)); P[0::2] = aro(r0, z0); P[1::2] = aro(r1, z1); luz = .72 + .55 * np.maximum(0, np.sin(np.repeat(an, 2)))
            k = np.tile([k0, k1], 25) * luz; s.Sa.malla(0, -1, P, np.array([g(q) for q in k], np.uint32), pieza=P_VOLANTE)
        for q in np.radians((10, 170, 270)):                        # tres radios de acero, mas anchos en el cubo
            e, n = np.array([np.cos(q), np.sin(q), 0]), np.array([-np.sin(q), np.cos(q), 0]); z = np.array([0, 0, 1.0]); p0, p1 = e * .040, e * (r - .006)
            s.tex([p0 + n * .031 + z * .012, p1 + n * .021 + z * .004, p1 - n * .021 + z * .004, p0 - n * .031 + z * .012], 'radio', P_VOLANTE, 1.0)
        k = np.radians(np.linspace(0, 360, 13)); q = .052; C = [(q * np.cos(u), q * np.sin(u), .018) for u in k]
        for a_, b_ in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5)):         # el cubo: un disco de doce lados, en franjas
            i = [a_, 12 - a_, b_, 12 - b_] if a_ else [0, b_, 12 - b_]
            s.Sa.malla(0, s.t, [C[u] for u in i], 0xFFFFFFFF, [s._uv('cubo', .5 + .49 * np.cos(k[u]), .5 - .49 * np.sin(k[u])) for u in i], pieza=P_VOLANTE)
        i = [5, 7, 6]; s.Sa.malla(0, s.t, [C[u] for u in i], 0xFFFFFFFF, [s._uv('cubo', .5 + .49 * np.cos(k[u]), .5 - .49 * np.sin(k[u])) for u in i], pieza=P_VOLANTE)
        s.cinta(C, [(x * 1.02, y * 1.02, -.03) for x, y, _ in C], g(56), P_VOLANTE)

    def aguja(s, largo):
        """la de BLOSTE-A, mas gruesa: la esfera es pequena y la fina se perdia entre dos lineas de la pantalla"""
        s.Sa.malla(0, -1, [(-.014, .0042, 0), (-.014, -.0042, 0), (largo, .0026, 0), (largo, -.0026, 0)], 0xFFFF5020, pieza=P_AGUJA)
        P = [(.007 * np.cos(q), .007 * np.sin(q), .002) for q in np.linspace(0, 2 * np.pi, 7)[:-1]]; s.Sa.malla(0, -1, [P[k] for k in (0, 1, 5, 2, 4, 3)], g(70), pieza=P_AGUJA)

    def techo(s):
        """(Rev 2.15.71; 2.15.72: sin montantes; 2.15.73: mas bajo y mas recto) el techo visto desde dentro: el arco de encima del parabrisas, de borde a
        borde de la pantalla, con el canto claro y el forro de cuero cosido que viene hacia la camara. MARCO: por donde pasa el borde,
        en pendientes desde OJO (x / fondo, y / fondo) y su fondo; asi se decide cuanto tapa"""
        for sg in (-1, 1): s.cinta([(sg * X, .705, -.56), (sg * X, .705, .70)], [(sg * (X + .03), .727, -.56), (sg * (X + .03), .727, .70)], g(46), P_INTERIOR)
        izq = MARCO[:-1]; m = np.array([(-a, b, d) for a, b, d in izq] + [MARCO[-1]] + [(a, b, d) for a, b, d in izq[::-1]])
        def anillo(ancho, cerca): q = m * (1, 1, cerca); f = np.hypot(m[:, 0], m[:, 1] + .3); q[:, :2] += ancho * np.column_stack([m[:, 0], np.maximum(0, m[:, 1] + .1)]) / f[:, None]; return np.array(OJO) + np.column_stack([q[:, 0], q[:, 1], -np.ones(len(q))]) * q[:, 2:]
        L = [anillo(0, 1.03), anillo(.012, 1.0), anillo(.034, .985), anillo(.050, .97)]
        for k, (c0, c1) in enumerate(((12, 40), (40, 62), (62, 22))):
            P = np.empty((2 * len(m), 3)); P[0::2] = L[k]; P[1::2] = L[k + 1]; s.Sa.malla(0, -1, P, np.tile(np.array([g(c0), g(c1)], np.uint32), len(m)), pieza=P_INTERIOR)
        r = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L[3], axis=0), axis=1))] / .22; u = np.abs((r + 1) % 2 - 1); q = len(m)   # (el pespunte, en espejo cada 22 cm)
        fondo = anillo(0, .72); fondo[:, 1] = OJO[1] + 1.0 * m[:, 2] * .72   # (hasta mas alla del borde de arriba de la pantalla)
        s.banda(fondo, L[3], 'grano', [(k, 0) for k in u], [(k, 1) for k in u], P_INTERIOR, (.55, 1.0))


def monta(Sa, pz):
    """todo el habitaculo; pone los pivotes del volante y de la aguja en pz (ANI1)"""
    c = Cabina(Sa); c.asientos()
    for p in (0, P_INTERIOR): c.salpicadero(p); c.tina(p)
    c.volante(); c.techo()
    x, y = VELO; dy, dz = CY1 - CY0, Z_AR - Z_AB; n = np.array([0, -dz, dy]) / np.hypot(dy, dz)
    c.aguja(DIAL_R * .80 / ESC); p = np.array([x, y, _z(y) + _zx(x)]) + n * .013   # (delante del bloque girado)
    pz[P_VOLANTE] = (*VOLANTE, -INCLINA, 0); pz[P_AGUJA] = (*p, -np.arctan2(-dz, dy), 0)
    return dict(asiento=(*ASIENTO, 1))
