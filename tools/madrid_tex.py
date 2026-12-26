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


def liso(c, w=32, h=32, ruido=5, juntas=0, semilla=5):
    im, d = lienzo(w, h, mul(c, 1))
    if juntas:
        q = 0
        for y in np.arange(0, h, juntas):
            R(d, 0, y, w, y + .5, mul(c, .8)); x = (q % 2) * juntas; q += 1
            while x < w: R(d, x, y, x + .5, y + juntas, mul(c, .84)); x += juntas * 2
    return baja(im, ruido, semilla)


GRANITO = (196, 188, 172)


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
    g = Image.fromarray(__import__('madrid_tex3').alcala()).resize((150 * K, 75 * K), Image.LANCZOS)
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
