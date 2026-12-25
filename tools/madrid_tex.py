"""madrid_tex.py: texturas propias de MADRID DREAM, dibujadas aqui (nada de fotos): fachadas de estuco con balcones,
granito, pizarra, vidrio, arcos, toldos y farolas. Imagenes RGBA con la fila 0 arriba; madrid.py les da la vuelta."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

K = 4                                                           # se dibuja a 4x y se reduce


def lienzo(w, h, c=(0, 0, 0, 0)):
    im = Image.new('RGBA', (w * K, h * K), T(c) if c[3:] != (0,) else c); return im, ImageDraw.Draw(im)


def baja(im, ruido=0, semilla=1):
    a = np.asarray(im.resize((im.width // K, im.height // K), Image.LANCZOS)).astype(float)
    if ruido:
        r = np.random.RandomState(semilla).normal(0, ruido, a.shape[:2])
        r = (r + np.roll(r, 1, 0) + np.roll(r, 1, 1)) / 1.7; a[..., :3] += r[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)


NOCHE = None                                                    # RandomState: las fachadas, de noche (muro oscuro y ventanas encendidas)


def T(c, f=(.27, .27, .36)): return tuple(c) if NOCHE is None or len(c) > 3 and c[3] == 0 else tuple(int(v * q) for v, q in zip(c, f)) + (255,)


def R(d, x0, y0, x1, y1, c, luz=False): d.rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], fill=tuple(c) if luz else T(c))


def ventana(d, x0, y0, x1, y1, c, parte=.5):
    """un cristal: de dia el color c; de noche, encendido (parte de ellos) o a oscuras. Devuelve si esta encendido"""
    if NOCHE is None: R(d, x0, y0, x1, y1, c); return False
    on = NOCHE.rand() < parte; f = .72 + .28 * NOCHE.rand(); w = ((255, 208, 128), (255, 226, 168), (236, 232, 214))[NOCHE.randint(3)]
    R(d, x0, y0, x1, y1, tuple(int(v * f) for v in w) + (255,) if on else (18, 22, 36, 255), True); return on


def de_noche(f, semilla, *a, **k):
    """la textura f(*a, **k) en su version de noche"""
    global NOCHE
    NOCHE = np.random.RandomState(semilla)
    try: return f(*a, **k)
    finally: NOCHE = None


def mul(c, f): return tuple(int(np.clip(v * f, 0, 255)) for v in c[:3]) + (255,)


def balcon(d, cx, y0, an, al, muro, marco, reja=(38, 40, 42, 255), arco=False):
    """balcon madrileno: hueco alto con guarnicion, vidriera de dos hojas y barandilla de hierro"""
    x0, x1, y1 = cx - an / 2, cx + an / 2, y0 + al
    R(d, x0 - 2.2, y0 - 3, x1 + 2.2, y1, marco); R(d, x0 - 3.2, y0 - 4.4, x1 + 3.2, y0 - 2.6, mul(marco, 1.06))
    R(d, x0 - 3.2, y0 - 2.6, x1 + 3.2, y0 - 2.0, mul(muro, 0.62))
    if arco: d.pieslice([x0 * K, (y0 - an / 2) * K, x1 * K, (y0 + an / 2) * K], 180, 360, fill=T((52, 60, 70, 255)))
    ventana(d, x0, y0, x1, y1, (48, 56, 66, 255))
    if NOCHE is None: R(d, x0, y0, x1, y0 + al * .4, (86, 100, 116, 255)); R(d, x0, y0, x1, y0 + 1, (30, 34, 40, 255))
    R(d, cx - .7, y0, cx + .7, y1, (214, 208, 194, 255)); R(d, x0, y0 + al * .34, x1, y0 + al * .34 + 1, (214, 208, 194, 255))
    yb = y1 - al * .36
    R(d, x0 - 3.4, y1, x1 + 3.4, y1 + 1.8, mul(marco, .92)); R(d, x0 - 3.4, y1 + 1.8, x1 + 3.4, y1 + 3.4, mul(muro, .55))
    R(d, x0 - 3, yb, x1 + 3, yb + .9, reja)
    x = x0 - 3
    while x < x1 + 3: R(d, x, yb, x + .5, y1, reja); x += 1.75


def estuco(muro, marco, arco=False, n=3, w=128, h=128, semilla=1, sillar=False):
    """dos plantas de fachada de la calle de Alcala / Gran Via: n balcones por planta"""
    im, d = lienzo(w, h, mul(muro, 1))
    for q in (0, 1):
        y = q * h / 2
        R(d, 0, y, w, y + 2.2, mul(marco, 1.02)); R(d, 0, y + 2.2, w, y + 3.6, mul(muro, .68))
        if sillar:
            for j in range(1, 5): R(d, 0, y + j * h / 10, w, y + j * h / 10 + .6, mul(muro, .84))
        for i in range(n): balcon(d, (i + .5) * w / n, y + h * .135, w / n * .36, h * .29, muro, marco, arco=arco and q == 0)
    return baja(im, 3.2, semilla)


def ladrillo(muro, marco, n=4, plantas=4, w=128, h=128, semilla=2):
    """bloque de ladrillo del norte (ventanas cuadradas con persiana)"""
    im, d = lienzo(w, h, mul(muro, 1)); fh = h / plantas; fw = w / n
    for y in range(0, h, 2): R(d, 0, y, w, y + .5, mul(muro, .9))
    for q in range(plantas):
        R(d, 0, q * fh, w, q * fh + 1.2, marco)
        for i in range(n):
            x0, x1 = (i + .2) * fw, (i + .8) * fw; y0 = q * fh + fh * .24; y1 = q * fh + fh * .8
            R(d, x0 - 1, y0 - 1, x1 + 1, y1 + 1.5, marco); ventana(d, x0, y0, x1, y1, (58, 68, 80, 255))
            R(d, x0, y0, x1, y0 + (y1 - y0) * (.25 + .3 * ((i * 7 + q * 3) % 3) / 2), (196, 188, 168, 255)); R(d, (x0 + x1) / 2 - .4, y0, (x0 + x1) / 2 + .4, y1, (210, 210, 205, 255))
    return baja(im, 3, semilla)


def vidrio(cristal, perfil, nx=8, ny=8, w=64, h=64, franja=None, semilla=3):
    im, d = lienzo(w, h, mul(perfil, 1)); r = np.random.RandomState(semilla); fx, fy = w / nx, h / ny; g = .5 if fx < 9 else .8
    for j in range(ny):
        for i in range(nx): ventana(d, i * fx + g, j * fy + g, (i + 1) * fx - g * .3, (j + 1) * fy - g * .3, mul(cristal, .8 + .4 * r.rand()), .34)
        if franja: R(d, 0, j * fy, w, j * fy + fy * .3, franja)
    return baja(im, 1.5, semilla)


def liso(c, w=32, h=32, ruido=5, juntas=0, semilla=5):
    im, d = lienzo(w, h, mul(c, 1))
    if juntas:
        q = 0
        for y in np.arange(0, h, juntas):
            R(d, 0, y, w, y + .5, mul(c, .8)); x = (q % 2) * juntas; q += 1
            while x < w: R(d, x, y, x + .5, y + juntas, mul(c, .84)); x += juntas * 2
    return baja(im, ruido, semilla)


def tiendas(w=128, h=64):
    """bajo comercial: escaparates con toldos lisos, sin marcas"""
    im, d = lienzo(w, h, (150, 142, 130, 255)); T = [(150, 34, 34, 255), (32, 70, 60, 255), (34, 52, 96, 255), (168, 120, 40, 255)]
    for i in range(4):
        x = i * w / 4; R(d, x + 2, 16, x + w / 4 - 2, h - 5, (44, 50, 56, 255)); R(d, x + 3, 20, x + w / 4 - 3, h - 14, (255, 222, 150, 255) if NOCHE else (104, 118, 122, 255), bool(NOCHE))
        R(d, x + 4, 36, x + w / 4 - 9, h - 14, (236, 176, 96, 255) if NOCHE else (170, 150, 116, 255), bool(NOCHE)); R(d, x + w / 4 - 9, 22, x + w / 4 - 4, h - 5, (60, 66, 70, 255))
        R(d, x + 2, 6, x + w / 4 - 2, 14, mul(T[i], .62)); R(d, x + 5, 8.5, x + w / 4 - 5, 11.5, (255, 240, 200, 255) if NOCHE else (226, 220, 200, 255), bool(NOCHE))
        for q in range(7): R(d, x + 1 + q * 4.3, 15, x + 3.2 + q * 4.3, 25, T[i]); R(d, x + 3.2 + q * 4.3, 15, x + 5.3 + q * 4.3, 25, (232, 228, 214, 255))
    R(d, 0, h - 4, w, h, (96, 92, 88, 255)); return baja(im, 3, 7)


def cornisa(c, w=64, h=32):
    im, d = lienzo(w, h, mul(c, 1)); R(d, 0, 0, w, 5, mul(c, 1.1)); R(d, 0, 5, w, 7, mul(c, .6)); R(d, 0, 7, w, 11, mul(c, .98))
    for i in range(8): R(d, i * 8 + 1, 11, i * 8 + 5, 17, mul(c, 1.08)); R(d, i * 8 + 5, 11, i * 8 + 9, 17, mul(c, .55))
    R(d, 0, 17, w, 19, mul(c, .72)); return baja(im, 3, 8)


def pizarra(w=64, h=64, buhardilla=True):
    """cubierta de pizarra con una buhardilla"""
    im, d = lienzo(w, h, (74, 80, 90, 255))
    for j in range(16):
        R(d, 0, j * 4, w, j * 4 + .8, (50, 55, 64, 255))
        for i in range(17): R(d, i * 4 + (j % 2) * 2, j * 4, i * 4 + (j % 2) * 2 + .5, j * 4 + 4, (58, 63, 72, 255))
    if buhardilla:
        d.polygon([(18 * K, 26 * K), (32 * K, 14 * K), (46 * K, 26 * K)], fill=(214, 206, 190, 255)); R(d, 21, 26, 43, 58, (214, 206, 190, 255))
        R(d, 25, 30, 39, 56, (52, 60, 70, 255)); R(d, 31.4, 30, 32.6, 56, (200, 196, 184, 255))
    return baja(im, 3, 9)


GRANITO = (196, 188, 172)


def alcala(w=256, h=128):
    """la Puerta de Alcala de frente (44 x 22 m): cinco vanos (tres de medio punto y dos adintelados), pilastras,
    entablamento, atico y fronton; los vanos, transparentes. Escala: 5,8 px/m"""
    im, d = lienzo(w, h); c = GRANITO; e = w / 44.0; Y = lambda m: h - m * e; X = lambda m: w / 2 + m * e
    def B(x0, x1, y0, y1, f=1.0): R(d, X(x0), Y(y1), X(x1), Y(y0), mul(c, f))
    B(-21.5, 21.5, 0, 14.6); B(-22, 22, 0, .9, .86); B(-22, 22, 12.4, 12.9, 1.12); B(-22, 22, 11.9, 12.4, .62); B(-22, 22, 13.9, 14.6, 1.12); B(-22, 22, 13.5, 13.9, .6)
    B(-7.6, 7.6, 14.6, 18.6); B(-8.2, 8.2, 18.2, 18.8, 1.1); B(-5.2, 5.2, 15.2, 17.8, 1.1); B(-4.8, 4.8, 15.5, 17.5, .9)
    for q in range(3): B(-4, 4, 15.8 + q * .55, 16.05 + q * .55, .55)
    arco = lambda r, y0, f: d.polygon([(X(r * np.sin(a)) * K, Y(y0 + 2.2 * r / 7.6 * np.cos(a)) * K) for a in np.linspace(-np.pi / 2, np.pi / 2, 24)], fill=mul(c, f))
    arco(7.6, 18.8, 1.1); arco(6.3, 18.9, .72); arco(5.6, 18.9, .95)                             # el remate, curvo
    B(-1.6, 1.6, 19, 21.2, 1.16); d.ellipse([X(-1) * K, Y(21.95) * K, X(1) * K, Y(20.4) * K], fill=mul(c, 1.14))   # el escudo
    for x in (-20.4, -13.4, 13.4, 20.4): B(x - .7, x + .7, 14.6, 16.2, 1.05); d.ellipse([X(x - .75) * K, Y(18) * K, X(x + .75) * K, Y(16.1) * K], fill=mul(c, .95))
    for x in (-10.6, -8.9, -3.9, 3.9, 8.9, 10.6, -5.4, 5.4): B(x - .55, x + .55, .9, 11.9, 1.12); B(x + .3, x + .55, .9, 11, .72); B(x - .8, x + .8, 11, 11.9, 1.16)
    for x in (-21, -14, 14, 21): B(x - .5, x + .5, .9, 11.9, 1.08); B(x + .25, x + .5, .9, 11.9, .75)
    def vano(cx, a, alto, arco):
        r = a / 2; y = alto - (r if arco else 0)
        if arco: d.ellipse([X(cx - r - .5) * K, Y(y + r + .5) * K, X(cx + r + .5) * K, Y(y - r - .5) * K], fill=mul(c, .74))
        else: B(cx - r - .5, cx + r + .5, 0, y + .5, .74)
        if arco: d.ellipse([X(cx - r) * K, Y(y + r) * K, X(cx + r) * K, Y(y - r) * K], fill=(0, 0, 0, 0))
        R(d, X(cx - r), Y(y), X(cx + r), h, (0, 0, 0, 0))
    for x in (-7.2, 0, 7.2): vano(x, 4.3, 9.6 if x else 10, True)
    for x in (-17.3, 17.3): vano(x, 3.2, 6.6, False); B(x - 1.5, x + 1.5, 8.2, 10.6, .84); d.ellipse([X(x - 1) * K, Y(10.3) * K, X(x + 1) * K, Y(8.5) * K], fill=mul(c, 1.1))
    a = baja(im, 3, 11); a[..., 3] = np.where(a[..., 3] > 127, 255, 0); return a


def palacio(w=128, h=128, c=(206, 200, 188)):
    """Palacio Real / Palacio de Cibeles: orden de pilastras con tres pisos de huecos"""
    im, d = lienzo(w, h, mul(c, 1)); R(d, 0, 0, w, 6, mul(c, 1.1)); R(d, 0, 6, w, 9, mul(c, .6))
    for i in range(4):
        cx = (i + .5) * w / 4
        balcon(d, cx, 58, 10, 26, c, mul(c, 1.1)); R(d, cx - 4, 34, cx + 4, 44, (56, 64, 74, 255)); R(d, cx - 4, 14, cx + 4, 24, (56, 64, 74, 255))
        d.polygon([((cx - 9) * K, 54 * K), (cx * K, 47 * K), ((cx + 9) * K, 54 * K)], fill=T(mul(c, 1.12)))
        x = i * w / 4; R(d, x - 2.6, 9, x + 2.6, 94, mul(c, 1.14)); R(d, x + 1.6, 9, x + 2.8, 94, mul(c, .74)); R(d, x + w - 2.6, 9, x + w, 94, mul(c, 1.14))
        R(d, cx - 5, 102, cx + 5, 122, (50, 56, 66, 255))
    R(d, 0, 94, w, 97, mul(c, .7))
    for y in range(98, h, 6): R(d, 0, y, w, y + .7, mul(c, .8))
    return baja(im, 3, 12)


def estadio(w=128, h=128):
    """piel de lamas de acero curvas"""
    im, d = lienzo(w, h, (150, 156, 164, 255))
    for j in range(-4, 20):
        y = j * 8; f = .72 + .5 * ((j * 5) % 7) / 7
        pts = [(x * K, (y + 5 * np.sin(x / w * 2 * np.pi)) * K) for x in range(0, w + 1, 4)]
        d.polygon(pts + [(x, yy + 6 * K) for x, yy in pts[::-1]], fill=mul((186, 192, 200), f))
    return baja(im, 2, 13)


def farola(w=32, h=128):
    im, d = lienzo(w, h); c = (42, 48, 46, 255); R(d, 14.6, 14, 17.4, h, c); R(d, 13, 104, 19, h, c); R(d, 11.5, 120, 20.5, h, c); R(d, 4, 22, 28, 24, c)
    for x in (5, 27): d.polygon([((x - 4) * K, 8 * K), ((x + 4) * K, 8 * K), ((x + 2.5) * K, 21 * K), ((x - 2.5) * K, 21 * K)], fill=(236, 232, 206, 255) if NOCHE is None else (255, 236, 176, 255)); R(d, x - 4.5, 5, x + 4.5, 8, c)
    a = baja(im); a[..., 3] = np.where(a[..., 3] > 110, 255, 0); return a


# ---------------------------------------------------------------- neones y tarjetas de los menus
# letras de trazos (rejilla de 4 x 6, la y hacia abajo), hechas aqui
LETRA = {'A': [(0, 6, 0, 2, 2, 0, 4, 2, 4, 6), (0, 4, 4, 4)], 'B': [(0, 0, 3, 0, 4, 1.5, 3, 3, 0, 3), (3, 3, 4, 4.5, 3, 6, 0, 6, 0, 0)], 'C': [(4, 1, 3, 0, 1, 0, 0, 1, 0, 5, 1, 6, 3, 6, 4, 5)],
         'D': [(0, 0, 2.6, 0, 4, 1.6, 4, 4.4, 2.6, 6, 0, 6, 0, 0)], 'E': [(4, 0, 0, 0, 0, 6, 4, 6), (0, 3, 3, 3)], 'H': [(0, 0, 0, 6), (4, 0, 4, 6), (0, 3, 4, 3)], 'I': [(2, 0, 2, 6)],
         'K': [(0, 0, 0, 6), (4, 0, 0, 3.4), (1.4, 2.4, 4, 6)], 'L': [(0, 0, 0, 6, 4, 6)], 'M': [(0, 6, 0, 0, 2, 3, 4, 0, 4, 6)], 'N': [(0, 6, 0, 0, 4, 6, 4, 0)],
         'O': [(1, 0, 3, 0, 4, 1, 4, 5, 3, 6, 1, 6, 0, 5, 0, 1, 1, 0)], 'R': [(0, 6, 0, 0, 3, 0, 4, 1.5, 3, 3, 0, 3), (2, 3, 4, 6)], 'S': [(4, 1, 3, 0, 1, 0, 0, 1.4, 1, 2.8, 3, 3.2, 4, 4.6, 3, 6, 1, 6, 0, 5)],
         'T': [(0, 0, 4, 0), (2, 0, 2, 6)], 'U': [(0, 0, 0, 5, 1, 6, 3, 6, 4, 5, 4, 0)]}


def letrero(im, txt, x, y, e, c, vertical=False, paso=None, encendido=True):
    """texto de tubo de neon en la imagen im (a K por pixel): halo y tubo claro; e = pixeles por cuadro de la rejilla"""
    capa = Image.new('RGBA', im.size, tuple(c) + (0,)); d = ImageDraw.Draw(capa); q = Image.new('RGBA', im.size, (0, 0, 0, 0)); d2 = ImageDraw.Draw(q); paso = paso or (7.4 if vertical else 5.4) * e
    for i, ch in enumerate(txt):
        ox, oy = (x, y + i * paso) if vertical else (x + i * paso, y)
        for tr in LETRA.get(ch, []):
            pt = [((ox + tr[j] * e) * K, (oy + tr[j + 1] * e) * K) for j in range(0, len(tr), 2)]; d.line(pt, fill=tuple(c) + (255,), width=max(2, int(e * 1.5 * K)), joint='curve')
            d2.line(pt, fill=tuple(int(v * .35 + 255 * .65) for v in c) + (255,) if encendido else tuple(c) + (255,), width=max(1, int(e * .62 * K)), joint='curve')
    if encendido: im.alpha_composite(capa.filter(ImageFilter.GaussianBlur(e * 1.1 * K)))
    im.alpha_composite(capa.filter(ImageFilter.GaussianBlur(e * .25 * K))); im.alpha_composite(q); return im


def neones(w=128, h=128):
    """cuatro banderolas verticales de 32 x 128: rotulos propios, sin marcas ajenas"""
    im, d = lienzo(w, h, (12, 10, 22, 255))
    for i, (txt, c) in enumerate((('ARKRETRO', (255, 52, 150)), ('HOTEL', (60, 200, 255)), ('RETROCARS', (255, 150, 40)), ('TEATRO', (150, 90, 255)))):
        x = i * 32; d.rectangle([(x + 2) * K, 2 * K, (x + 30) * K, 126 * K], outline=c + (255,), width=K); n = len(txt); p = 118 / n; e = min(2.9, p / 7.6)
        letrero(im, txt, x + 16 - 2 * e, 5 + (p - 6 * e) / 2, e, c, True, p)
    return baja(im)


def halo(n=32):
    y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x - n / 2 + .5, y - n / 2 + .5) / (n / 2); a = np.zeros((n, n, 4), np.uint8); a[..., :3] = (255, 222, 150); a[..., 3] = 150 * np.clip(1 - r, 0, 1) ** 1.8; return a


def tarjeta(noche):
    """la tarjeta de los menus (256 x 256, se ve a 177 x 194): la Puerta de Alcala, las torres inclinadas y las Cuatro
    Torres, dibujadas aqui"""
    W = 256; im = Image.new('RGBA', (W * K, W * K)); d = ImageDraw.Draw(im); a, b = ((14, 12, 44), (150, 52, 120)) if noche else ((52, 122, 214), (206, 228, 244)); r = np.random.RandomState(4); hz = 172
    for y in range(hz * K): f = (y / (hz * K)) ** 1.5; d.line([(0, y), (W * K, y)], fill=tuple(int(p * (1 - f) + q * f) for p, q in zip(a, b)) + (255,))
    if noche:
        for _ in range(70): x, y = r.rand() * W * K, r.rand() * 90 * K; d.ellipse([x, y, x + 3, y + 3], fill=(230, 230, 255, 255))
        d.ellipse([196 * K, 18 * K, 222 * K, 44 * K], fill=(250, 240, 214, 255))
    else:
        for cx, cy, s in ((52, 40, 1.0), (206, 62, .8), (130, 24, .6)):
            for dx, dy, q in ((-20, 4, 12), (-6, -3, 16), (12, 2, 13), (26, 6, 9)): d.ellipse([(cx + (dx - q) * s) * K, (cy + (dy - q * .7) * s) * K, (cx + (dx + q) * s) * K, (cy + (dy + q * .7) * s) * K], fill=(250, 252, 255, 255))
    def torre(p0, p1, y1, inc, c, nx=5):
        """torre de p0 a p1 (abajo) hasta la altura y1, corrida inc arriba, con sus ventanas"""
        P = lambda u, v: ((p0 + (p1 - p0) * u + inc * v) * K, (hz + (y1 - hz) * v) * K); c = tuple(int(q * (.22 if noche else 1)) for q in c); d.polygon([P(0, 0), P(0, 1), P(1, 1), P(1, 0)], fill=c + (255,)); ny = max(3, int((hz - y1) / 5))
        for j in range(ny):
            for i in range(nx):
                on = noche and r.rand() < .45; q = (255, 214, 130) if on else tuple(int(v * (.7 if noche else .74 + .2 * r.rand())) for v in c); u0, u1, v0, v1 = (i + .18) / nx, (i + .82) / nx, (j + .25) / ny, (j + .75) / ny; d.polygon([P(u0, v0), P(u0, v1), P(u1, v1), P(u1, v0)], fill=q + (255,))
    for x0, x1, y1, c in ((8, 26, 52, (120, 146, 166)), (32, 49, 42, (140, 168, 186)), (55, 71, 48, (108, 136, 160)), (77, 92, 58, (150, 160, 168)), (98, 108, 86, (128, 150, 170))): torre(x0, x1, y1, 0, c, 4)
    torre(150, 176, 78, 20, (92, 104, 122)); torre(222, 248, 78, -20, (92, 104, 122))
    for x in range(-10, W, 23): torre(x, x + 21, hz - r.uniform(14, 34), 0, (206, 192, 168), 4)
    s = (40, 38, 52) if noche else (122, 122, 122); d.rectangle([0, hz * K, W * K, W * K], fill=((26, 34, 34) if noche else (112, 138, 84)) + (255,)); d.polygon([(118 * K, hz * K), (138 * K, hz * K), (300 * K, W * K), (-44 * K, W * K)], fill=s + (255,))
    for f0, f1 in ((.05, .12), (.2, .34), (.48, .74)):
        y0, y1 = hz + (W - hz) * f0, hz + (W - hz) * f1; d.polygon([((128 - .3 - 3 * f0) * K, y0 * K), ((128 + .3 + 3 * f0) * K, y0 * K), ((128 + .3 + 3 * f1) * K, y1 * K), ((128 - .3 - 3 * f1) * K, y1 * K)], fill=(236, 226, 190, 255))
    g = Image.fromarray(alcala()).resize((150 * K, 75 * K), Image.LANCZOS)
    if noche: q = np.asarray(g).astype(float); q[..., :3] *= np.array([1.12, .86, .56]) * np.linspace(.72, 1.0, q.shape[0])[:, None, None]; g = Image.fromarray(np.clip(q, 0, 255).astype(np.uint8))
    im.alpha_composite(g, (53 * K, 112 * K)); im = im.convert('RGBA')
    o = Image.new('RGBA', im.size); ImageDraw.Draw(o).rectangle([0, 196 * K, W * K, 250 * K], fill=(10, 8, 26, 150 if noche else 120)); im.alpha_composite(o.filter(ImageFilter.GaussianBlur(5 * K)))
    letrero(im, 'MADRID', 24, 202, 3.0, (255, 60, 150), paso=19); letrero(im, 'DREAM', 142, 216, 3.4, (60, 210, 255), paso=21.5); return baja(im)


def panel(txt, w, h, c=(214, 30, 60)):
    """panel publicitario propio: letras sobre blanco"""
    im = Image.new('RGBA', (w * K, h * K), (240, 240, 244, 255)); d = ImageDraw.Draw(im); d.rectangle([0, 0, w * K - 1, h * K - 1], outline=(150, 152, 160, 255), width=2 * K); n = len(txt); e = min((w - 14) / (n * 5.6), h / 10.0)
    letrero(im, txt, (w - (n * 5.4 - 1.4) * e) / 2, h / 2 - 3 * e, e, c, paso=5.4 * e, encendido=False); return baja(im)


def sombra(n=64):
    """la sombra de un arbol en el suelo: manchas de hojas con el borde roto"""
    r = np.random.RandomState(9); im = Image.new('L', (n * K, n * K), 0); d = ImageDraw.Draw(im)
    for _ in range(150):
        a, q, w = r.rand() * 6.28, r.rand() ** .6 * n * .36, r.uniform(2, 6); x, y = n / 2 + np.cos(a) * q, n / 2 + np.sin(a) * q; d.ellipse([(x - w) * K, (y - w * .8) * K, (x + w) * K, (y + w * .8) * K], fill=150)
    a = np.zeros((n, n, 4), np.uint8); a[..., :3] = (10, 12, 26); a[..., 3] = np.asarray(im.filter(ImageFilter.GaussianBlur(K)).resize((n, n), Image.LANCZOS)); return a


def taxi(a, lejos=False):
    """la textura del taxi del trafico (modelo 7: 128 x 128 y la de lejos, 64 x 64), de amarillo a taxi de Madrid: blanco y
    con la franja roja diagonal en las puertas delanteras, de la esquina de abajo a la del retrovisor (Ordenanza del Taxi de
    Madrid, anexo V: RAL 3020, unos 10 cm). Sin el escudo municipal. a: RGBA del derecho"""
    q = a[..., :3].astype(float); h, w = q.shape[:2]; r, g, b = q[..., 0], q[..., 1], q[..., 2]; am = (r > 60) & (b < (.86 if lejos else .72) * np.minimum(r, g)) & (g > .55 * r)
    if not lejos: am[int(h * .87):, :w // 2] = False            # (los faros y sus intermitentes)
    L = np.clip(np.maximum(r, g) * .96, 0, 246); o = a.copy(); o[am, 0] = L[am]; o[am, 1] = L[am]; o[am, 2] = np.clip(L[am] * 1.01, 0, 255)
    if lejos:                                                   # (la de lejos es el coche entero de lado, arriba)
        y, x = np.mgrid[0:h, 0:w] + .5; f = w / 64.0; t = np.clip((y / f - 12) / 13.6, 0, 1); k = (np.abs(x / f - 16 - 11.7 * t) < 1.2) & (y / f > 12) & (y / f < 26); o[k, :3] = (200, 24, 28); return o
    e = 1024 / w; y, x = np.mgrid[0:h, 0:w]; X = (x + .5) * e / 222.0; Y = (y + .5) * e / 700.0                   # a metros en la chapa
    A = np.array([526 / 222.0, 440 / 700.0]); B = np.array([334 / 222.0, 4 / 700.0]); d = (B - A) / np.hypot(*(B - A)); dist = np.abs((X - A[0]) * d[1] - (Y - A[1]) * d[0])
    k = np.clip((.068 - dist) / .02, 0, 1) * ((x + .5) * e > 330) * ((x + .5) * e < 530) * (y * e < 450) * am; c = np.array([204, 20, 24.]) * (L / 246)[..., None] ** .5
    o[..., :3] = np.clip(o[..., :3] * (1 - k[..., None]) + c * k[..., None], 0, 255); return o


def taxi_loco(a, lado=False):
    """las texturas amarillas del taxi de COCHE07.DAT, en blanco; lado: la del costado (256 x 64), con la franja roja en la puerta
    delantera, de la esquina de abajo y atras a la del retrovisor. a: RGBA del derecho"""
    q = a[..., :3].astype(float); h, w = q.shape[:2]; r, g, b = q[..., 0], q[..., 1], q[..., 2]; am = (r > 50) & (b < .66 * np.minimum(r, g)) & (g > .5 * r)
    L = np.clip(np.maximum(r, g) / 255.0, 0, 1) ** .55; o = a.copy()
    for j, f in enumerate((246, 246, 250)): o[am, j] = (L * f)[am]
    if not lado: return o
    e = 1280 / w; y, x = np.mgrid[0:h, 0:w]; X = (x + .5) * e; Y = (y + .5) * e; P = np.array([612 / 230.0, 280 / 378.0]); Q = np.array([862 / 230.0, 38 / 378.0]); d = (Q - P) / np.hypot(*(Q - P))
    dist = np.abs((X / 230.0 - P[0]) * d[1] - (Y / 378.0 - P[1]) * d[0]); k = np.clip((.072 - dist) / .022, 0, 1) * (X > 606) * (X < 888) * (Y > 34) * (Y < 286) * am
    c = np.array([208, 20, 24.]) * L[..., None]; o[..., :3] = np.clip(o[..., :3] * (1 - k[..., None]) + c * k[..., None], 0, 255); return o
