"""madrid_tex.py: texturas propias de MADRID DREAM, dibujadas aqui (nada de fotos): fachadas de estuco con balcones,
granito, pizarra, vidrio, arcos, toldos y farolas. Imagenes RGBA con la fila 0 arriba; madrid.py les da la vuelta."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

K = 4                                                           # se dibuja a 4x y se reduce


def lienzo(w, h, c=(0, 0, 0, 0)):
    im = Image.new('RGBA', (w * K, h * K), c); return im, ImageDraw.Draw(im)


def baja(im, ruido=0, semilla=1):
    a = np.asarray(im.resize((im.width // K, im.height // K), Image.LANCZOS)).astype(float)
    if ruido:
        r = np.random.RandomState(semilla).normal(0, ruido, a.shape[:2])
        r = (r + np.roll(r, 1, 0) + np.roll(r, 1, 1)) / 1.7; a[..., :3] += r[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)


def R(d, x0, y0, x1, y1, c): d.rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], fill=c)


def mul(c, f): return tuple(int(np.clip(v * f, 0, 255)) for v in c[:3]) + (255,)


def balcon(d, cx, y0, an, al, muro, marco, reja=(38, 40, 42, 255), arco=False):
    """balcon madrileno: hueco alto con guarnicion, vidriera de dos hojas y barandilla de hierro"""
    x0, x1, y1 = cx - an / 2, cx + an / 2, y0 + al
    R(d, x0 - 2.2, y0 - 3, x1 + 2.2, y1, marco); R(d, x0 - 3.2, y0 - 4.4, x1 + 3.2, y0 - 2.6, mul(marco, 1.06))
    R(d, x0 - 3.2, y0 - 2.6, x1 + 3.2, y0 - 2.0, mul(muro, 0.62))
    if arco: d.pieslice([x0 * K, (y0 - an / 2) * K, x1 * K, (y0 + an / 2) * K], 180, 360, fill=(52, 60, 70, 255))
    R(d, x0, y0, x1, y1, (48, 56, 66, 255)); R(d, x0, y0, x1, y0 + al * .4, (86, 100, 116, 255)); R(d, x0, y0, x1, y0 + 1, (30, 34, 40, 255))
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
            R(d, x0 - 1, y0 - 1, x1 + 1, y1 + 1.5, marco); R(d, x0, y0, x1, y1, (58, 68, 80, 255))
            R(d, x0, y0, x1, y0 + (y1 - y0) * (.25 + .3 * ((i * 7 + q * 3) % 3) / 2), (196, 188, 168, 255)); R(d, (x0 + x1) / 2 - .4, y0, (x0 + x1) / 2 + .4, y1, (210, 210, 205, 255))
    return baja(im, 3, semilla)


def vidrio(cristal, perfil, nx=8, ny=8, w=64, h=64, franja=None, semilla=3):
    im, d = lienzo(w, h, mul(perfil, 1)); r = np.random.RandomState(semilla); fx, fy = w / nx, h / ny; g = .5 if fx < 9 else .8
    for j in range(ny):
        for i in range(nx): R(d, i * fx + g, j * fy + g, (i + 1) * fx - g * .3, (j + 1) * fy - g * .3, mul(cristal, .8 + .4 * r.rand()))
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
        x = i * w / 4; R(d, x + 2, 16, x + w / 4 - 2, h - 5, (44, 50, 56, 255)); R(d, x + 3, 20, x + w / 4 - 3, h - 14, (104, 118, 122, 255))
        R(d, x + 4, 36, x + w / 4 - 9, h - 14, (170, 150, 116, 255)); R(d, x + w / 4 - 9, 22, x + w / 4 - 4, h - 5, (60, 66, 70, 255))
        R(d, x + 2, 6, x + w / 4 - 2, 14, mul(T[i], .62)); R(d, x + 5, 8.5, x + w / 4 - 5, 11.5, (226, 220, 200, 255))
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
        d.polygon([((cx - 9) * K, 54 * K), (cx * K, 47 * K), ((cx + 9) * K, 54 * K)], fill=mul(c, 1.12))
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
    for x in (5, 27): d.polygon([((x - 4) * K, 8 * K), ((x + 4) * K, 8 * K), ((x + 2.5) * K, 21 * K), ((x - 2.5) * K, 21 * K)], fill=(236, 232, 206, 255)); R(d, x - 4.5, 5, x + 4.5, 8, c)
    a = baja(im); a[..., 3] = np.where(a[..., 3] > 110, 255, 0); return a
