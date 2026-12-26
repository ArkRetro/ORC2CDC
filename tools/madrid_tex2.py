"""madrid_tex2.py: mas texturas propias de MADRID DREAM (Rev 2.15.83), dibujadas aqui como las de madrid_tex.py: senales,
rotulos, el Madrid de los Austrias, la estacion, el autobus, los coches parados y el mobiliario."""
import numpy as np
from PIL import Image, ImageDraw
import madrid_tex as mt
from madrid_tex import R, T, K, baja, lienzo, mul, ventana

mt.LETRA.update({'F': [(4, 0, 0, 0, 0, 6), (0, 3, 3, 3)], 'G': [(4, 1, 3, 0, 1, 0, 0, 1, 0, 5, 1, 6, 3, 6, 4, 5, 4, 3, 2.4, 3)], 'J': [(4, 0, 4, 5, 3, 6, 1, 6, 0, 5)], 'P': [(0, 6, 0, 0, 3, 0, 4, 1.5, 3, 3, 0, 3)],
                 'Q': [(1, 0, 3, 0, 4, 1, 4, 5, 3, 6, 1, 6, 0, 5, 0, 1, 1, 0), (2.6, 4.4, 4.2, 6.4)], 'V': [(0, 0, 2, 6, 4, 0)], 'X': [(0, 0, 4, 6), (4, 0, 0, 6)], 'Y': [(0, 0, 2, 3, 4, 0), (2, 3, 2, 6)], 'Z': [(0, 0, 4, 0, 0, 6, 4, 6)],
                 '0': [(1, 0, 3, 0, 4, 1, 4, 5, 3, 6, 1, 6, 0, 5, 0, 1, 1, 0)], '1': [(1, 1, 2, 0, 2, 6)], '2': [(0, 1, 1, 0, 3, 0, 4, 1, 4, 2, 0, 6, 4, 6)], '3': [(0, 0, 4, 0, 2, 2.6, 3.4, 3, 4, 4.5, 3, 6, 0, 6)], '7': [(0, 0, 4, 0, 1.5, 6)], '9': [(4, 3, 1, 3, 0, 1.5, 1, 0, 4, 0, 4, 5, 3, 6, 0, 6)], '-': [(.8, 3, 3.2, 3)], '.': [(1.8, 5.6, 2.2, 6)]})


def texto(d, txt, cx, cy, e, c, g=.95):
    """letras de trazos, planas, centradas en (cx, cy)"""
    x = cx - (len(txt) * 5.4 - 1.4) * e / 2
    for ch in txt:
        for tr in mt.LETRA.get(ch, []): d.line([((x + tr[j] * e) * K, (cy + (tr[j + 1] - 3) * e) * K) for j in range(0, len(tr), 2)], fill=tuple(c), width=max(1, int(e * g * K)), joint='curve')
        x += 5.4 * e


BLANCO, AZUL = (244, 244, 240, 255), (24, 62, 150, 255)


def franjas():
    im, d = lienzo(128, 32, (226, 222, 214, 255))
    for i in (0, 2): d.rectangle([i * 32 * K, 0, (i + 1) * 32 * K, 32 * K], fill=T((204, 26, 24)))
    R(d, 0, 0, 128, 2, (250, 248, 240)); R(d, 0, 29, 128, 32, (120, 112, 106)); return baja(im, 3, 21)


def flechas(izq):
    """panel direccional de curva: tres galones amarillos sobre negro, a la izquierda o a la derecha"""
    im = Image.new('RGBA', (128 * K, 64 * K), (18, 18, 20, 255)); d = ImageDraw.Draw(im); d.rectangle([2 * K, 2 * K, 126 * K, 62 * K], outline=(250, 206, 20, 255), width=2 * K)
    for i in range(3):
        x = 14 + i * 36; p = [(x, 10), (x + 14, 10), (x + 30, 32), (x + 14, 54), (x, 54), (x + 16, 32)]; d.polygon([((128 - a if izq else a) * K, b * K) for a, b in p], fill=(252, 208, 20, 255))
    return baja(im)


def glorieta():
    """aviso de la rotonda: disco azul con tres flechas en circulo (sentido espanol)"""
    im = Image.new('RGBA', (64 * K, 64 * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse([K, K, 63 * K, 63 * K], fill=BLANCO); d.ellipse([3 * K, 3 * K, 61 * K, 61 * K], fill=AZUL)
    for a in (0, 120, 240):
        d.arc([15 * K, 15 * K, 49 * K, 49 * K], a, a + 78, fill=BLANCO, width=6 * K); q = np.radians(a - 4); c, s = np.cos(q), np.sin(q); P = lambda r, u: ((32 + r * c + u * s) * K, (32 + r * s - u * c) * K)
        d.polygon([P(20, 0), P(8, 0), P(14, 11)], fill=BLANCO)
    a = baja(im); a[..., 3] = np.where(a[..., 3] > 127, 255, 0); return a


def rotulos(filas, fondo=AZUL, c=BLANCO, w=128, h=128, flecha=True):
    """filas de rotulo (cada una, h / n de alto): el nombre y, delante, la flecha de frente"""
    im = Image.new('RGBA', (w * K, h * K), fondo); d = ImageDraw.Draw(im); a = h / len(filas)
    for i, t in enumerate(filas):
        y = i * a; d.rectangle([1.2 * K, (y + 1.2) * K, (w - 1.2) * K, (y + a - 1.2) * K], outline=c, width=K); m = 14 if flecha else 0; e = min((w - 12 - m) / (len(t) * 5.4), a / 10.5); texto(d, t, (w + m) / 2, y + a / 2, e, c)
        if flecha: d.polygon([(4 * K, (y + a * .5) * K), (9 * K, (y + a * .22) * K), (14 * K, (y + a * .5) * K)], fill=c); d.rectangle([7.6 * K, (y + a * .5) * K, 10.4 * K, (y + a * .8) * K], fill=c)
    return baja(im)


def electronico():
    """panel de mensajes de la M-30 (puntos ambar)"""
    im = Image.new('RGBA', (128 * K, 32 * K), (14, 14, 16, 255)); d = ImageDraw.Draw(im); texto(d, 'M-30 FLUIDO', 64, 10, 1.75, (255, 176, 40, 255)); texto(d, 'CASTELLANA 2 MIN', 64, 23, 1.2, (255, 176, 40, 255)); a = np.asarray(im).copy(); a[::K // 2, :, :3] = a[::K // 2, :, :3] // 2; return baja(Image.fromarray(a))


def lucecita(que):
    """32 x 32: la flecha verde de carril abierto o la senal de salida de emergencia"""
    im = Image.new('RGBA', (32 * K, 32 * K), (10, 14, 12, 255) if que == 'carril' else (14, 128, 66, 255)); d = ImageDraw.Draw(im); P = lambda *p: [(x * K, y * K) for x, y in p]
    if que == 'carril': d.polygon(P((16, 28), (5, 15), (12, 15), (12, 4), (20, 4), (20, 15), (27, 15)), fill=(60, 255, 120, 255))
    else: d.ellipse([12 * K, 5 * K, 17 * K, 10 * K], fill=BLANCO); d.line(P((14, 11), (12, 19), (7, 26)), fill=BLANCO, width=3 * K); d.line(P((12, 19), (19, 25)), fill=BLANCO, width=3 * K); d.line(P((8, 15), (20, 13)), fill=BLANCO, width=2 * K); d.rectangle([22 * K, 5 * K, 28 * K, 27 * K], outline=BLANCO, width=K)
    return baja(im)


def abanico(w=128, h=64):
    """el frente acristalado de la marquesina (medio arco de radios); fuera del arco, transparente"""
    im = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); v = (96, 122, 138) if mt.NOCHE is None else (250, 200, 124); m = (206, 196, 178, 255) if mt.NOCHE is None else (96, 84, 72, 255); d.pieslice([K, K, 127 * K, 127 * K], 180, 360, fill=m); d.pieslice([6 * K, 6 * K, 122 * K, 122 * K], 180, 360, fill=v + (255,))
    for r in (40, 24): d.arc([(64 - r) * K, (64 - r) * K, (64 + r) * K, (64 + r) * K], 180, 360, fill=m, width=int(1.6 * K))
    for a in np.radians(np.arange(180, 361, 15)): d.line([(64 * K, 64 * K), ((64 + 60 * np.cos(a)) * K, (64 + 60 * np.sin(a)) * K)], fill=m, width=int(1.3 * K))
    a = baja(im); a[..., 3] = np.where(a[..., 3] > 127, 255, 0); return a


def chapa(w=64, h=64):
    im, d = lienzo(w, h, (132, 140, 142, 255))
    for x in range(0, w, 8): R(d, x, 0, x + 1.4, h, (96, 104, 108, 255))
    R(d, 0, 28, w, 38, (168, 188, 198, 255) if mt.NOCHE is None else (236, 190, 124, 255), bool(mt.NOCHE)); R(d, 0, 27, w, 28, (84, 90, 94, 255)); R(d, 0, 38, w, 39, (84, 90, 94, 255)); return baja(im, 2, 27)


def hierro(w=128, h=64):
    """el Mercado de San Miguel: pies de hierro, montantes y vidrio"""
    im, d = lienzo(w, h, (78, 66, 56, 255)); v = (124, 146, 150, 255) if mt.NOCHE is None else (255, 206, 128, 255)
    for i in range(4):
        x = i * 32; R(d, x + 3, 20, x + 29, 56, v, True); R(d, x + 3, 8, x + 29, 17, v, True)
        for q in range(1, 4): R(d, x + 3 + q * 6.5 - .5, 8, x + 3 + q * 6.5 + .5, 56, (66, 56, 48, 255), True)
        R(d, x + 3, 38, x + 29, 39.4, (66, 56, 48, 255), True)
    R(d, 0, 0, w, 4, (118, 100, 80, 255)); return baja(im, 2, 28)


def reja(w=64, h=64):
    im = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = (40, 46, 42, 255)
    for x in range(2, w, 8): d.rectangle([x * K, 6 * K, (x + 2) * K, h * K], fill=c); d.polygon([((x - 1) * K, 7 * K), ((x + 1) * K, 0), ((x + 3) * K, 7 * K)], fill=c)
    for y in (12, 54): d.rectangle([0, y * K, w * K, (y + 2.4) * K], fill=c)
    a = baja(im); a[..., 3] = np.where(a[..., 3] > 100, 255, 0); return a


def reloj():
    im, d = lienzo(64, 64, (222, 214, 196, 255)); d.ellipse([5 * K, 5 * K, 59 * K, 59 * K], fill=T((70, 66, 60, 255))); d.ellipse([8 * K, 8 * K, 56 * K, 56 * K], fill=(250, 246, 232, 255) if mt.NOCHE is None else (255, 240, 190, 255))
    for i in range(12): a = i * np.pi / 6; d.line([((32 + r * np.sin(a)) * K, (32 - r * np.cos(a)) * K) for r in (18, 22.5)], fill=(24, 24, 28, 255), width=2 * K)
    d.line([(32 * K, 32 * K), (32 * K, 12 * K)], fill=(20, 20, 24, 255), width=2 * K); d.line([(32 * K, 32 * K), (23 * K, 20 * K)], fill=(20, 20, 24, 255), width=3 * K); return baja(im)


def tiopepe(w=64, h=128):
    """el cartel de la azotea de Sol, en dibujo propio: la botella con sombrero, chaquetilla y guitarra, y su nombre"""
    im = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *p: [(x * K, y * K) for x, y in p]; v, r, y = (24, 74, 44, 255), (206, 28, 34, 255), (248, 206, 70, 255)
    d.rounded_rectangle([19 * K, 40 * K, 45 * K, 100 * K], 7 * K, fill=v); d.rectangle([27 * K, 20 * K, 37 * K, 44 * K], fill=v); d.polygon(P((14, 46), (50, 46), (47, 72), (17, 72)), fill=r); d.polygon(P((29, 46), (35, 46), (34, 72), (30, 72)), fill=BLANCO); d.ellipse([12 * K, 15 * K, 52 * K, 23 * K], fill=r); d.rectangle([23 * K, 6 * K, 41 * K, 18 * K], fill=r)
    d.ellipse([40 * K, 58 * K, 58 * K, 80 * K], fill=(206, 134, 58, 255)); d.line(P((46, 64), (57, 38)), fill=(120, 72, 34, 255), width=3 * K); d.rectangle([21 * K, 76 * K, 43 * K, 92 * K], fill=y); d.rectangle([1 * K, 102 * K, 63 * K, 126 * K], fill=r); texto(d, 'TIO PEPE', 32, 114, 1.34, (255, 244, 210, 255), 1.1)
    a = baja(im); a[..., 3] = np.where(a[..., 3] > 110, 255, 0); return a


def autobus():
    """128 x 128: arriba el costado (12 m) del autobus azul; abajo, el frente y la trasera"""
    a, o = (20, 92, 176, 255), (24, 30, 40, 255); im = Image.new('RGBA', (128 * K, 128 * K), T(a)); d = ImageDraw.Draw(im); v = o if mt.NOCHE is None else (250, 226, 160, 255)
    R(d, 0, 0, 128, 3, (232, 236, 240)); R(d, 2, 10, 126, 34, o)
    for i in range(7): R(d, 3 + i * 17.6, 11, 18.6 + i * 17.6, 33, (70, 92, 108, 255) if mt.NOCHE is None else v, True)
    for x in (6, 58, 100): R(d, x, 10, x + 13, 57, (60, 70, 82)); R(d, x + 6, 10, x + 7, 57, a)
    R(d, 0, 44, 128, 46.5, (236, 238, 240)); R(d, 0, 57, 128, 64, (28, 30, 34))
    for x in (30, 88): d.ellipse([(x - 6.5) * K, 49 * K, (x + 6.5) * K, 62 * K], fill=(16, 16, 18, 255)); d.ellipse([(x - 3) * K, 52.5 * K, (x + 3) * K, 58.5 * K], fill=T((150, 152, 156)))
    for x0 in (0, 64):
        R(d, x0 + 4, 76, x0 + 60, 102, (54, 70, 84, 255) if mt.NOCHE is None else v, True); R(d, x0 + 10, 67, x0 + 54, 74, (16, 16, 18, 255), True); texto(d, '27 SOL' if x0 == 0 else '27', x0 + 32, 70.5, .85, (255, 180, 40, 255)); R(d, x0, 121, x0 + 64, 128, (28, 30, 34))
        for x in (6, 48): R(d, x0 + x, 108, x0 + x + 10, 114, (240, 240, 224, 255) if x0 == 0 else (190, 24, 24, 255), True)
    return baja(im, 1.5, 29)


def turismo(que):
    """128 x 64: el costado de un turismo parado (arriba, 4,5 m) y su frente y su trasera (abajo): taxi de Madrid o policia"""
    im = Image.new('RGBA', (128 * K, 64 * K), T((236, 236, 232) if que == 'taxi' else (240, 242, 244))); d = ImageDraw.Draw(im)
    if que == 'taxi': d.line([(44 * K, 31 * K), (64 * K, 0)], fill=T((204, 22, 26)), width=int(3.4 * K))
    else: R(d, 0, 12, 128, 21, (22, 60, 150)); texto(d, 'POLICIA', 64, 16.5, .95, BLANCO)
    R(d, 0, 27, 128, 32, (40, 42, 46)); R(d, 62, 1, 62.8, 27, (150, 150, 150)); R(d, 92, 1, 92.8, 27, (150, 150, 150))
    for x in (24, 104): d.ellipse([(x - 9) * K, 14.5 * K, (x + 9) * K, 32.5 * K], fill=(20, 20, 22, 255)); d.ellipse([(x - 5) * K, 18.5 * K, (x + 5) * K, 28.5 * K], fill=T((160, 162, 166)))
    for x0 in (0, 64):
        R(d, x0, 55, x0 + 64, 64, (46, 48, 52)); R(d, x0 + 18, 42, x0 + 46, 50, (50, 52, 56) if x0 == 0 else (230, 230, 226))
        for x in (3, 49): R(d, x0 + x, 39, x0 + x + 12, 46, (246, 244, 226, 255) if x0 == 0 else (196, 26, 24, 255), True)
    return baja(im, 1.2, 30)


def lunas(): im, d = lienzo(64, 32, (232, 232, 230, 255)); [R(d, x, 4, x + 27, 27, (44, 54, 64, 255)) for x in (3, 34)]; R(d, 3, 4, 61, 9, (92, 108, 122, 255)); return baja(im)


def banderas():
    """64 x 64: arriba la de Espana; abajo, la de la Comunidad de Madrid (siete estrellas)"""
    im = Image.new('RGBA', (64 * K, 64 * K), T((198, 11, 30))); d = ImageDraw.Draw(im); R(d, 0, 8, 64, 24, (255, 196, 0)); R(d, 17, 12, 24, 20, (172, 34, 34)); R(d, 0, 32, 64, 64, (214, 12, 36))
    for x, y in [(14 + i * 12, 42) for i in range(4)] + [(20 + i * 12, 54) for i in range(3)]: d.polygon([((x + (3.6 if k % 2 == 0 else 1.5) * np.sin(k * np.pi / 5)) * K, (y - (3.6 if k % 2 == 0 else 1.5) * np.cos(k * np.pi / 5)) * K) for k in range(10)], fill=T((250, 250, 250)))
    return baja(im)


def metro():
    im = Image.new('RGBA', (64 * K, 64 * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.polygon([(32 * K, 2 * K), (63 * K, 32 * K), (32 * K, 62 * K), (K, 32 * K)], fill=(214, 24, 32, 255)); d.polygon([(32 * K, 9 * K), (56 * K, 32 * K), (32 * K, 55 * K), (8 * K, 32 * K)], fill=BLANCO); d.rectangle([4 * K, 24 * K, 60 * K, 40 * K], fill=(20, 60, 160, 255)); texto(d, 'METRO', 32, 32, 1.75, BLANCO)
    a = baja(im); a[..., 3] = np.where(a[..., 3] > 127, 255, 0); return a


def semaforo():
    im = Image.new('RGBA', (32 * K, 128 * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = (36, 40, 40, 255); d.rectangle([14.4 * K, 30 * K, 17.6 * K, 128 * K], fill=c); d.rounded_rectangle([8 * K, 2 * K, 24 * K, 40 * K], 3 * K, fill=c)
    for i, q in enumerate(((90, 24, 22), (96, 78, 20), (60, 240, 110))): d.ellipse([11 * K, (4 + i * 12) * K, 21 * K, (14 + i * 12) * K], fill=q + (255,))
    a = baja(im); a[..., 3] = np.where(a[..., 3] > 110, 255, 0); return a


def seto(): return mt.liso((62, 96, 48), 32, 32, 20, semilla=31)


def flores():
    im, d = lienzo(64, 64, (70, 104, 52, 255)); r = np.random.RandomState(6)
    for _ in range(260): x, y = r.rand(2) * 64; R(d, x, y, x + 1.8, y + 1.8, ((206, 40, 54, 255), (240, 200, 60, 255), (236, 232, 240, 255), (150, 60, 150, 255))[r.randint(4)])
    return baja(im)


def sombrilla(): im, d = lienzo(32, 32, (238, 230, 208, 255)); R(d, 0, 26, 32, 32, (176, 40, 36, 255)); [R(d, x, 0, x + .8, 32, (196, 186, 162, 255)) for x in (0, 16)]; return baja(im)


def parada(w=64, h=64):
    """marquesina: vidrio, cartel propio y banco"""
    im, d = lienzo(w, h, (132, 152, 160, 255)); R(d, 0, 0, w, 6, (24, 84, 160)); R(d, 0, 6, 2, h, (70, 74, 78)); R(d, 62, 6, 64, h, (70, 74, 78)); R(d, 44, 10, 61, 56, (250, 250, 250, 255), bool(mt.NOCHE)); R(d, 46, 12, 59, 54, (214, 40, 90, 255), bool(mt.NOCHE)); R(d, 4, 44, 42, 47, (90, 72, 52)); texto(d, 'BUS', 20, 3, .8, BLANCO); return baja(im, 2, 32)


def kiosco(w=64, h=64):
    im, d = lienzo(w, h, (38, 74, 58, 255)); R(d, 4, 18, 60, 48, (250, 214, 150, 255) if mt.NOCHE else (196, 184, 160, 255), bool(mt.NOCHE)); r = np.random.RandomState(8)
    for x in range(6, 58, 7):
        for y in (21, 31): R(d, x, y, x + 5.4, y + 8, tuple(int(v) for v in r.randint(60, 240, 3)) + (255,))
    R(d, 0, 0, w, 10, (30, 60, 48)); R(d, 4, 12, 60, 18, (214, 208, 190)); texto(d, 'PRENSA', 32, 15, .8, (40, 40, 40, 255)); return baja(im, 2, 33)


def cipres(w=32, h=128):
    r = np.random.RandomState(12); y, x = np.mgrid[0:h, 0:w]; q = np.clip(y / h, 0, 1); an = 13 * np.sqrt(np.clip(q * 1.6, 0, 1)) * np.where(q > .9, .5, 1); m = abs(x - 15.5) < an * (.82 + .3 * r.rand(h, w)); a = np.zeros((h, w, 4), np.uint8); f = (.6 + .5 * r.rand(h, w)) * (1.1 - .5 * abs(x - 12) / 16)
    for j, c in enumerate((46, 78, 42)): a[..., j] = np.clip(c * f, 0, 255)
    a[..., 3] = m * 255; return a


NOCHES = ('mayor', 'arcada', 'prado', 'correos', 'atocha', 'abanico', 'chapa', 'hierro', 'reloj', 'autobus', 'taxiP', 'policia', 'lunas', 'parada', 'kiosco', 'bandera')
BRILLAN = ('flechaI', 'flechaD', 'glorieta', 'rotA', 'rotB', 'rotM', 'elec', 'carril', 'emerg', 'tiopepe', 'metro', 'semaforo', 'franjas')      # de noche, con su color (reflectantes o encendidas)


def todas():
    """{nombre: (funcion, lista 0 opaca / 1 recortada / 2 translucida)}"""
    import madrid_tex3 as m3
    return {'franjas': (franjas, 0), 'flechaI': (lambda: flechas(True), 0), 'flechaD': (lambda: flechas(False), 0), 'glorieta': (glorieta, 1), 'rotA': (lambda: rotulos(('CIBELES', 'PRADO', 'ATOCHA', 'SOL')), 0), 'rotB': (lambda: rotulos(('GRAN VIA', 'PALACIO REAL', 'CASTELLANA', 'PALM BEACH')), 0),
            'rotM': (lambda: rotulos(('M-30', 'SALIDA 7'), h=64), 0), 'elec': (electronico, 0), 'carril': (lambda: lucecita('carril'), 0), 'emerg': (lambda: lucecita('emerg'), 0), 'mayor': (m3.mayor, 0), 'arcada': (m3.arcada, 0), 'prado': (m3.prado, 0), 'correos': (m3.correos, 0), 'atocha': (m3.atocha, 0), 'abanico': (abanico, 1), 'chapa': (chapa, 0), 'hierro': (hierro, 0),
            'reja': (reja, 1), 'reloj': (reloj, 0), 'tiopepe': (tiopepe, 1), 'autobus': (autobus, 0), 'taxiP': (lambda: turismo('taxi'), 0), 'policia': (lambda: turismo('policia'), 0), 'lunas': (lunas, 0), 'bandera': (banderas, 0), 'metro': (metro, 1), 'semaforo': (semaforo, 1), 'seto': (seto, 0), 'flores': (flores, 0), 'sombrilla': (sombrilla, 0), 'parada': (parada, 0), 'kiosco': (kiosco, 0), 'cipres': (cipres, 1),
            'pizarraR': (lambda: mt.liso((150, 78, 56), 32, 32, 12, 4), 0)}


if __name__ == '__main__':
    import sys
    L = [(k, f()) for k, (f, _l) in todas().items()] + [(k + '_n', mt.de_noche(todas()[k][0], 3)) for k in NOCHES]; h = Image.new('RGB', (10 * 134, 134 * (len(L) // 10 + 1)), (90, 120, 160)); d = ImageDraw.Draw(h)
    for i, (k, a) in enumerate(L): im = Image.fromarray(a); x, y = i % 10 * 134, i // 10 * 134; h.paste(im, (x, y), im); d.text((x + 2, y + 118), k, fill=(255, 255, 0))
    h.save(sys.argv[1])
