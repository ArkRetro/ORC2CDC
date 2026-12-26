"""madrid_tex3.py: las fachadas de MADRID DREAM con relieve (Rev 2.15.83), dibujadas aqui como las de madrid_tex.py. Cada
textura se dibuja dos veces a la vez, el color y la altura (cm que sobresale del muro), y de la altura salen la sombra
arrojada, el canto iluminado, el rincon oscuro y la suciedad que escurre. Las medidas van en las unidades de las texturas
de antes (128 por lado): salen al doble de resolucion, con el mismo reparto y las mismas UV."""
import numpy as np
from PIL import Image, ImageDraw
import madrid_tex as mt

S = 6                                                           # pixeles de dibujo por unidad; F de ellos por texel
HIERRO, HUECO = (34, 36, 38), (30, 36, 44)


def _borra(a, r):
    """gaussiana de sigma r (la textura se repite: con vuelta por los bordes)"""
    n = int(r * 2.5 + 1); k = np.exp(-np.arange(-n, n + 1) ** 2 / (2.0 * r * r)); k /= k.sum(); a = a.astype(np.float32)
    for e in (0, 1):
        N = a.shape[e]; K = np.zeros(N, np.float32); K[np.arange(-n, n + 1) % N] += k.astype(np.float32); F = np.fft.rfft(K); a = np.fft.irfft(np.fft.rfft(a, axis=e) * (F[:, None] if e == 0 else F[None, :]), N, axis=e).astype(np.float32)
    return a


def tono(c, f): return tuple(int(np.clip(v * f, 0, 255)) for v in c[:3])


class Relieve:
    def __init__(s, w, h, muro, F=3, semilla=1, z=0.0):
        s.w, s.h, s.F = w, h, F; s.t = w * S, h * S; s.c = Image.new('RGB', s.t, tuple(muro)); s.z = Image.new('F', s.t, z); s.l = Image.new('L', s.t, 0); s.a = Image.new('L', s.t, 255)
        s.d = [ImageDraw.Draw(q) for q in (s.c, s.z, s.l, s.a)]; s.r = np.random.RandomState(semilla)

    def _pon(s, que, xy, c, z, luz, *a):
        for d, v in zip(s.d, (None if c is None else tuple(c[:3]), z, 255 if luz else 0, 255)):
            if v is not None: getattr(d, que)(xy, *a, fill=v)

    def R(s, x0, y0, x1, y1, c, z=None, luz=False):
        if x1 > x0 and y1 > y0: s._pon('rectangle', [x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], c, z, luz)

    def P(s, pts, c, z=None, luz=False): s._pon('polygon', [(x * S, y * S) for x, y in pts], c, z, luz)
    def E(s, cx, cy, rx, ry, c, z=None, luz=False): s._pon('ellipse', [(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], c, z, luz)
    def A(s, cx, cy, rx, ry, c, z=None, luz=False): s._pon('pieslice', [(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], c, z, luz, 180, 360)

    def quita(s, que, *xy):
        """un hueco pasante (alfa 0): 'R' x0 y0 x1 y1 o 'E' cx cy rx ry"""
        if que == 'R': s.d[3].rectangle([xy[0] * S, xy[1] * S, xy[2] * S - 1, xy[3] * S - 1], fill=0)
        else: s.d[3].ellipse([(xy[0] - xy[2]) * S, (xy[1] - xy[3]) * S, (xy[0] + xy[2]) * S, (xy[1] + xy[3]) * S], fill=0)

    def cristal(s, x0, y0, x1, y1, z=-14, parte=.5, tinte=(64, 78, 94), cortina=.45):
        """un cristal: de dia, el reflejo del cielo y a veces la cortina; de noche, encendido o a oscuras"""
        if mt.NOCHE is not None:
            on = mt.NOCHE.rand() < parte; f = .74 + .26 * mt.NOCHE.rand(); w = ((255, 204, 120), (255, 224, 160), (238, 232, 210))[mt.NOCHE.randint(3)]
            if not on: s.R(x0, y0, x1, y1, (20, 24, 40), z, True); return
            for i in range(6): s.R(x0, y0 + (y1 - y0) * i / 6, x1, y0 + (y1 - y0) * (i + 1) / 6, tono(w, f * (1.06 - .07 * i)), z, True)
            return
        n = 10; k = .85 + .3 * s.r.rand()
        for i in range(n): f = 1 - i / (n - 1.0); s.R(x0, y0 + (y1 - y0) * i / n, x1, y0 + (y1 - y0) * (i + 1) / n + .2, [int(np.clip((t * .55 + q * f * f) * k, 0, 255)) for t, q in zip(tinte, (74, 92, 112))], z)
        if s.r.rand() < cortina:
            q = (x1 - x0) * (.16 + .16 * s.r.rand()); [s.R(a, y0, b, y1, (150, 148, 140), z) for a, b in ((x0, x0 + q), (x1 - q, x1))]

    def textura(s, suciedad=.16, grano=2.2, manchas=.05, sol=1.0):
        z = np.asarray(s.z).astype(np.float32); c = np.asarray(s.c).astype(np.float32); luz = np.asarray(s.l)[..., None] / 255.0; noche = mt.NOCHE is not None; H, W = z.shape
        som = np.zeros_like(z)                                  # (el sol, arriba a la izquierda: 1 cm de sombra por cm de vuelo)
        for i in range(1, 25): som = np.maximum(som, np.clip((np.roll(z, (i, i * 2 // 3), (0, 1)) - z - i * 1.15) / 2.5, 0, 1))
        som = _borra(som, 2); g = (z - np.roll(z, (2, 2), (0, 1))) + (z - np.roll(z, (-2, -2), (0, 1))) * -1; canto = np.clip(_borra(g, 1) * .018, -.22, .22)
        ao = np.clip((_borra(z, 9) - z) * .022, 0, .34); k = 1 + canto * sol - ao
        vuelo = np.clip((np.roll(z, 5, 0) - z - 4) / 8, 0, 1); esc = np.zeros_like(z); v = vuelo.copy()       # chorretones bajo lo que vuela
        for i in range(7): esc = np.maximum(esc, np.roll(v, i * 14, 0) * (1 - i / 7.0))
        q = s.r.rand(W // 12 + 1); col = np.interp(np.arange(W) / 12.0, np.arange(len(q)), q) ** 2; k = k - suciedad * _borra(esc * col[None, :], 3)
        m = s.r.normal(0, 1, (H // 48, W // 48)); m = np.asarray(Image.fromarray(np.pad(m, 1, 'wrap').astype(np.float32)).resize((W + 96, H + 96), Image.BICUBIC))[48:48 + H, 48:48 + W]; k = k + manchas * np.clip(m, -1.6, 1.6)
        L = c * k[..., None]; L = L * (1 - som[..., None] * (np.array([.44, .40, .30]) * sol if not noche else .22))
        if noche:
            L = L * np.array([.27, .27, .36]); halo = np.stack([_borra(c[..., j] * luz[..., 0] * (c.sum(2) > 330), 16) for j in range(3)], -1); L = L + halo * .20 * (c / 220.0); L = np.where(luz > .5, c, L)
        a = np.concatenate([L, np.asarray(s.a).astype(np.float32)[..., None]], -1); F = s.F; a = a.reshape(H // F, F, W // F, F, 4).mean((1, 3))
        a[..., :3] = a[..., :3] * 1.03 + s.r.normal(0, grano, a.shape[:2])[..., None]; a[..., 3] = np.where(a[..., 3] > 127, 255, 0); return np.clip(a, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- piezas
def reja(q, x0, x1, y0, y1, paso=1.9, z=13):
    """barandilla de hierro: pasamanos, barrotes y una greca abajo"""
    x = x0
    while x < x1: q.R(x, y0, x + .55, y1, HIERRO, z); x += paso
    q.R(x0, y0 - .5, x1 + .5, y0 + .7, tono(HIERRO, 1.2), z + 2); q.R(x0, y1 - 3.4, x1, y1 - 2.9, HIERRO, z); q.R(x0, y1 - .8, x1, y1, HIERRO, z)


def balcon(q, cx, y0, an, al, muro, marco, remate='recto', postigo=None, vuelo=3.6, parte=.5):
    """balcon madrileno: jambas y dintel de piedra, puerta de dos hojas con cuarterones, losa con mensulas y barandilla"""
    x0, x1, y1 = cx - an / 2, cx + an / 2, y0 + al; m = 2.4
    if remate == 'triangulo': q.P([(x0 - 5, y0 - 5), (cx, y0 - 11), (x1 + 5, y0 - 5)], tono(marco, 1.05), 9); q.P([(x0 - 1.5, y0 - 5.8), (cx, y0 - 9.3), (x1 + 1.5, y0 - 5.8)], tono(marco, .9), 4)
    if remate == 'curvo': q.A(cx, y0 - 5, an / 2 + 5, 6, tono(marco, 1.05), 9); q.A(cx, y0 - 5.4, an / 2 + 2, 3.9, tono(marco, .9), 4)
    q.R(x0 - m, y0 - 3.6, x1 + m, y1, marco, 5); q.R(x0 - m - 1.6, y0 - 5.2, x1 + m + 1.6, y0 - 3.4, tono(marco, 1.06), 10); q.R(x0 - m, y0 - 3.4, x1 + m, y0 - 2.6, tono(marco, .88), 6)
    if remate == 'arco':
        q.A(cx, y0 + .5, an / 2 + m, 6.8, marco, 5); q.A(cx, y0 + .5, an / 2, 5, (56, 62, 70), -8); q.P([(cx - 1.5, y0 - 7.4), (cx + 1.5, y0 - 7.4), (cx + 1, y0 - 3.2), (cx - 1, y0 - 3.2)], tono(marco, 1.08), 10); q.R(x0 - m - 1.6, y0 - 5.2, cx - an / 2 - m, y0 - 3.4, marco, 5)
    q.R(x0, y0, x1, y1, (58, 50, 44), -10); q.cristal(x0 + .6, y0 + .7, x1 - .6, y1, parte=parte); w = (222, 216, 202) if postigo is None else tono(postigo, 1.0)
    q.R(cx - .75, y0, cx + .75, y1, w, -9); [q.R(a, y0, a + .8, y1, w, -9) for a in (x0, x1 - .8)]; [q.R(x0, y0 + al * f, x1, y0 + al * f + .9, w, -9) for f in (0, .28, .55)]
    q.R(x0, y0 + al * .8, x1, y1, w, -9)
    if postigo is not None:
        for a, b in ((x0 - 5.6, x0 - .4), (x1 + .4, x1 + 5.6)):
            q.R(a, y0 - .4, b, y1, tono(postigo, .85), 7)
            for y in np.arange(y0 + .8, y1 - 1, 1.7): q.R(a + .7, y, b - .7, y + .9, tono(postigo, 1.18), 8)
    q.R(x0 - vuelo, y1, x1 + vuelo, y1 + 2.2, tono(marco, .98), 16); q.R(x0 - vuelo + 1, y1 + 2.2, x1 + vuelo - 1, y1 + 3.2, tono(marco, .8), 10)
    for a in (x0 - 1.2, x1 - 1.0): q.R(a, y1 + 3.2, a + 2.2, y1 + 6.4, tono(marco, .95), 8)
    reja(q, x0 - vuelo + .4, x1 + vuelo - .6, y1 - al * .33, y1)


def sillares(q, x0, y0, x1, y1, c, an, al, z=0.0, junta=.7, var=.07):
    """aparejo de piedra: cada sillar con su tono y la junta hundida"""
    q.R(x0, y0, x1, y1, tono(c, .74), z - 2.5); j = 0
    for y in np.arange(y0, y1 - .01, al):
        x = x0 - (an / 2 if j % 2 else 0); f0 = q.r.normal(1, var); fila = f0; n = 0
        while x < x1 - .01:
            f = fila if x < x0 else q.r.normal(1, var); q.R(max(x, x0) + (junta / 2 if x >= x0 else 0), y + junta / 2, min(x + an, x1) - (junta / 2 if x + an <= x1 else 0), min(y + al, y1) - junta / 2, tono(c, float(np.clip(fila if x + an > x1 else f, .86, 1.12))), z); x += an; n += 1
        j += 1


def hiladas(q, x0, y0, x1, y1, c, al=1.6, an=4.0):
    """ladrillo visto: cada pieza con su tono (de cerca se ve; de lejos lo promedian los mipmaps)"""
    q.R(x0, y0, x1, y1, tono(c, .80), -1); j = 0; P = [tono(c, f) for f in (.86, .94, 1.0, 1.04, 1.12)]
    for y in np.arange(y0, y1 - .01, al):
        for i, x in enumerate(np.arange(x0 - (an / 2 if j % 2 else 0), x1 - .01, an)): q.R(max(x, x0), y, min(x + an - .35, x1), min(y + al - .35, y1), P[q.r.randint(5)] if x >= x0 else P[2], 0)
        j += 1


# ---------------------------------------------------------------- fachadas de la calle
def estuco(muro, marco, arco=False, n=3, w=128, h=128, semilla=1, sillar=False, remates=('triangulo', 'recto'), postigo=None):
    q = Relieve(w, h, muro, semilla=semilla)
    if sillar: sillares(q, 0, 0, w, h, muro, 16, h / 16, junta=.55, var=.035)
    for p in (0, 1):
        y = p * h / 2; q.R(0, y, w, y + 2.6, tono(marco, 1.03), 12); q.R(0, y + 2.6, w, y + 3.8, tono(marco, .84), 6)
        for i in range(n): balcon(q, (i + .5) * w / n, y + h * .15, w / n * .34, h * .275, muro, marco, 'arco' if arco and p == 0 else remates[p], postigo, vuelo=3.4 if n < 4 else 2.6)
    if not sillar:                                              # pilastras lisas entre los huecos
        for i in range(n): x = i * w / n; [q.R(a, 4, a + 2.4, 64, tono(muro, 1.05), 3) or q.R(a, 68, a + 2.4, h, tono(muro, 1.05), 3) for a in ((x - 1.2,) if i else (-1.2, w - 1.2))]
    return q.textura()


def ladrillo(muro, marco, n=4, plantas=4, w=128, h=128, semilla=2, visto=True):
    """bloque de pisos: ladrillo visto (o revoco), ventanas correderas con persiana y alfeizar"""
    q = Relieve(w, h, muro, semilla=semilla, F=3 if w > 64 else 3); fh = h / plantas; fw = w / n
    if visto: hiladas(q, 0, 0, w, h, muro)
    for p in range(plantas):
        q.R(0, p * fh, w, p * fh + 2.0, marco, 6)
        for i in range(n):
            x0, x1 = (i + .2) * fw, (i + .8) * fw; y0 = p * fh + fh * .25; y1 = p * fh + fh * .8; q.R(x0 - 1.3, y0 - 1.3, x1 + 1.3, y1, marco, 3); q.cristal(x0, y0, x1, y1, -12, parte=.5)
            b = y0 + (y1 - y0) * (.12, .3, .55, .2, .85)[q.r.randint(5)]; q.R(x0, y0, x1, b, (200, 194, 178), -8)
            for y in np.arange(y0 + 1, b, 1.3): q.R(x0, y, x1, y + .4, (150, 144, 130), -9)
            q.R((x0 + x1) / 2 - .5, b, (x0 + x1) / 2 + .5, y1, (206, 206, 202), -10); [q.R(a, b, a + .6, y1, (206, 206, 202), -10) for a in (x0, x1 - .6)]; q.R(x0 - 2, y1, x1 + 2, y1 + 1.7, tono(marco, 1.02), 9)
    return q.textura()


def vidrio(cristal, perfil, nx=8, ny=8, w=128, h=128, franja=None, semilla=3):
    """muro cortina: el cielo y las nubes reflejados, panos desiguales y perfileria con su sombra"""
    q = Relieve(w, h, perfil, semilla=semilla); fx, fy = w / nx, h / ny; g = .55; noche = mt.NOCHE is not None; r = q.r; Q = r.normal(0, 1, (5, 5))
    Q = np.asarray(Image.fromarray(np.pad(Q, (0, 1), 'wrap').astype(np.float32)).resize((nx * 2, ny * 2), Image.BICUBIC))
    for j in range(ny):
        for i in range(nx):
            x0, y0, x1, y1 = i * fx + g, j * fy + g, (i + 1) * fx - g, (j + 1) * fy - g
            if noche: q.cristal(x0, y0, x1, y1, -6, .36)
            else:
                k = r.normal(1, .05)
                for a in (0, 1):
                    for b in (0, 1): f = k * (1 + .13 * float(np.clip(Q[j * 2 + b, i * 2 + a], -1.6, 1.8)) + (.06 if b == 0 else -.04)); q.R(x0 if a == 0 else (x0 + x1) / 2, y0 if b == 0 else (y0 + y1) / 2, (x0 + x1) / 2 if a == 0 else x1, (y0 + y1) / 2 if b == 0 else y1, tono(cristal, f * 1.06), -6)
        if franja: q.R(0, j * fy, w, j * fy + fy * .3, franja, 4); q.R(0, j * fy + fy * .3, w, j * fy + fy * .34, tono(franja, .7), 0)
    if franja: [q.R(i * fx - .7, 0, i * fx + .7, h, tono(franja, .94), 6) for i in range(nx + 1)]
    return q.textura(suciedad=.05, grano=1.2, manchas=.015, sol=.8)


def tiendas(w=128, h=128):
    """bajo comercial: cuatro locales con toldo, rotulo liso, escaparate con genero y zocalo de granito (sin marcas)"""
    q = Relieve(w, h, (176, 166, 150), semilla=7); n = mt.NOCHE is not None; C = ((150, 34, 34), (32, 84, 70), (36, 58, 110), (176, 124, 40)); r = q.r; sillares(q, 0, 0, w, h, (184, 174, 156), 8, 16, junta=.5)
    for i in range(4):
        x, x1 = i * 32 + 2.6, i * 32 + 29.4; q.R(x - .6, 10, x1 + .6, h - 6, (52, 48, 44), 2); q.R(x, 14, x1, h - 10, (40, 44, 50), -10); xe = x1 - 8
        for a in range(8): f = 1 - a / 8.0; q.R(x + .8, 44 + a * 8.2, xe - .6, 44 + (a + 1) * 8.2, (255, int(226 - 16 * a / 8), int(164 - 40 * a / 8)) if n else tono((126, 138, 142), .62 + .5 * f), -12, n)
        for a in range(5): b = x + 1.6 + a * 3.3; t = r.randint(12, 26); q.R(b, 104 - t, b + 2.3, 106, tuple(int(v) for v in r.randint(70, 225, 3)), -11, n)
        q.R(x + .8, 106, xe - .6, 109, (112, 84, 58), -9); q.R(xe, 40, x1 - .6, h - 6, (66, 56, 48), -6); q.R(xe + 1, 46, x1 - 1.6, 96, (250, 214, 150) if n else (86, 100, 108), -9, n); q.R(xe + .9, 80, xe + 1.8, 90, (206, 180, 90), -4)
        q.R(x, 12, x1, 27, tono(C[i], .66), 8); q.R(x + 5, 17, x1 - 5, 22, (255, 240, 204) if n else (232, 226, 206), 9, n)
        for a in range(9):                                      # el toldo, a rayas, con su faldon ondulado
            b = x - .4 + a * 3.06; c = C[i] if a % 2 == 0 else (234, 230, 216); q.P([(b + .5, 29), (b + 2.8, 29), (b + 3.06, 45), (b, 45)], c, 15); q.R(b, 45, b + 3.06, 50, tono(c, .84), 15); q.E(b + 1.53, 50, 1.53, 2, tono(c, .84), 15)
        q.R(x, 28, x1, 29.4, (70, 70, 70), 16)
    q.R(0, 0, w, 6, (206, 198, 180), 14); q.R(0, 6, w, 9, (168, 160, 144), 6); q.R(0, h - 6, w, h, (112, 108, 104), 4); return q.textura(suciedad=.10)


def cornisa(c, w=64, h=32):
    q = Relieve(w, h, c, semilla=8); q.R(0, 0, w, 5, tono(c, 1.08), 20); q.R(0, 5, w, 8, tono(c, .98), 14); q.R(0, 8, w, 12, tono(c, .8), 4)
    for i in range(8): q.R(i * 8 + 1.6, 8, i * 8 + 6, 14, tono(c, 1.08), 12); q.R(i * 8 + 2.4, 14, i * 8 + 5.2, 16.4, tono(c, 1.0), 8)
    q.R(0, 18, w, 20, tono(c, 1.04), 6); q.R(0, h - 2, w, h, tono(c, .98), 4); return q.textura()


def pizarra(w=64, h=64, buhardilla=True):
    """cubierta de pizarra: escamas solapadas, y la buhardilla con su fronton"""
    q = Relieve(w, h, (70, 76, 86), semilla=9); P = [tono((76, 82, 93), f) for f in (.8, .9, 1.0, 1.08, 1.2)]
    for j in range(17):
        for i in range(-1, 17): q.R(i * 4 + (j % 2) * 2, j * 4 - 4, i * 4 + (j % 2) * 2 + 3.6, j * 4, P[2 if i in (-1, 15, 16) else q.r.randint(5)], 0); q.R(i * 4 + (j % 2) * 2, j * 4 - .5, i * 4 + (j % 2) * 2 + 4, j * 4, (44, 48, 56), -2)
    if buhardilla:
        c = (216, 208, 190); q.R(20, 24, 44, 60, c, 14); q.R(24, 30, 40, 57, (60, 50, 44), 2); q.cristal(25, 31, 39, 56, 0, .5); q.R(31.3, 30, 32.7, 57, (218, 212, 198), 3); q.R(24, 40, 40, 41, (218, 212, 198), 3); q.P([(16, 26), (32, 13), (48, 26)], tono(c, 1.06), 20); q.P([(22, 24.4), (32, 16.4), (42, 24.4)], tono(c, .88), 13); q.R(18, 58, 46, 61, c, 18)
    return q.textura(manchas=.06)


def piedra(c, w=64, h=64, an=16, al=8, semilla=5, var=.05):
    """silleria (granito, arenisca, marmol)"""
    q = Relieve(w, h, c, semilla=semilla); sillares(q, 0, 0, w, h, c, an, al, junta=.5, var=var); return q.textura(suciedad=.05, grano=4)


def columnas(w=64, h=64):
    """columnata: fustes redondos con basa y capitel delante del muro en sombra, con su puerta"""
    c = (216, 208, 192); q = Relieve(w, h, (112, 108, 104), semilla=14, z=-30)
    for i in range(2):
        x = i * 32; q.R(x + 20, 26, x + 30, 60, (70, 68, 70), -34); q.R(x + 19, 23, x + 31, 26, (146, 140, 130), -26); a, b = x + 4, x + 16
        for k in range(12): t = (k + .5) / 6 - 1; q.R(a + k, 8, a + k + 1, 60, tono(c, .54 + .54 * np.sqrt(max(0, 1 - (t + .35) ** 2 / 1.9))), 6 * np.sqrt(1 - t * t))
        q.R(a - 1.5, 6, b + 1.5, 9, tono(c, 1.08), 10); q.R(a - .5, 9, b + .5, 11, tono(c, .92), 7); q.R(a - 1.5, 58, b + 1.5, 64, tono(c, 1.02), 10); q.R(a - .5, 56, b + .5, 58, tono(c, .92), 7)
    q.R(0, 0, w, 6, tono(c, 1.05), 14); return q.textura(suciedad=.06)


# ---------------------------------------------------------------- monumentos
def alcala(w=256, h=128):
    """la Puerta de Alcala (madrid_tex.alcala, con relieve): silleria de granito, columnas jonicas, claves, atico con su
    cartela y el escudo entre trofeos. 5,8 unidades por metro"""
    c = (206, 196, 176); q = Relieve(w, h, c, semilla=11); q.d[3].rectangle([0, 0, w * S, h * S], fill=0); e = w / 44.0; X = lambda m: w / 2 + m * e; Y = lambda m: h - m * e
    def B(x0, x1, y0, y1, f=1.0, z=0.0): q.R(X(x0), Y(y1), X(x1), Y(y0), tono(c, f), z)
    sillares(q, X(-21.5), Y(12), X(21.5), h, c, 9, 4.6, junta=.45, var=.035); B(-21.5, 21.5, 11.8, 14, 1.0, 2)
    B(-22, 22, 0, 1, .92, 8); B(-22, 22, 12, 12.4, 1.02, 6); B(-22, 22, 13.5, 14.6, 1.06, 18); B(-22, 22, 13.2, 13.5, .9, 8)
    for x in np.arange(-21.4, 21.6, .8): B(x, x + .4, 13.0, 13.5, 1.05, 14)                     # dentellones
    B(-7.6, 7.6, 14.6, 18.6, 1.0, 0); sillares(q, X(-7.6), Y(18.3), X(-5.6), Y(14.6), c, 6, 4.4, junta=.4); sillares(q, X(5.6), Y(18.3), X(7.6), Y(14.6), c, 6, 4.4, junta=.4); B(-5.3, 5.3, 15.0, 18, 1.05, 6); B(-4.8, 4.8, 15.3, 17.7, 1.02, 1)
    for k in range(3): [B(x, x + .42, 15.75 + k * .62, 16.05 + k * .62, .52, 0) for x in np.arange(-3.9 + .5 * (k == 1), 3.6 - .5 * (k == 1), .62)]
    B(-8.2, 8.2, 18.3, 18.9, 1.08, 16); ar = lambda r, y0, f, z: q.P([(X(r * np.sin(a)), Y(y0 + 2.2 * r / 7.6 * np.cos(a))) for a in np.linspace(-np.pi / 2, np.pi / 2, 30)], tono(c, f), z)
    ar(7.7, 18.8, 1.08, 14); ar(6.5, 18.9, .95, 2); B(-1.7, 1.7, 18.9, 21, 1.1, 12); q.E(X(0), Y(20.2), 1.25 * e, 1.5 * e, tono(c, 1.0), 16); q.E(X(0), Y(20.2), .85 * e, 1.1 * e, tono(c, .84), 11); q.E(X(0), Y(21.4), .75 * e, .5 * e, tono(c, 1.1), 16)
    for g in (-1, 1): q.E(X(g * 2.6), Y(20), .7 * e, 1.05 * e, tono(c, 1.06), 13); q.E(X(g * 2.7), Y(21.2), .38 * e, .42 * e, tono(c, 1.08), 13); q.E(X(g * 4.1), Y(19.8), .9 * e, .55 * e, tono(c, .98), 9)
    for x in (-20.4, -13.4, 13.4, 20.4): B(x - .8, x + .8, 14.6, 15.7, 1.02, 6); q.E(X(x), Y(16.5), .75 * e, .95 * e, tono(c, 1.0), 8); q.E(X(x), Y(17.7), .4 * e, .45 * e, tono(c, 1.05), 8); q.E(X(x + .5), Y(16.9), .3 * e, .7 * e, tono(c, .92), 5)
    def columna(x, a, z):
        for k in range(10): t = (k + .5) / 5 - 1; q.R(X(x - a) + k * a * e / 5, Y(11), X(x - a) + (k + 1) * a * e / 5, Y(1.5), tono(c, .74 + .36 * np.sqrt(max(0, 1 - (t + .35) ** 2 / 1.9))), z * np.sqrt(1 - t * t) + 2)
        B(x - a - .28, x + a + .28, 11.55, 12, 1.08, z + 5); B(x - a - .12, x + a + .12, 11, 11.55, .98, z); q.E(X(x - a), Y(11.35), .3 * e, .3 * e, tono(c, 1.08), z + 3); q.E(X(x + a), Y(11.35), .3 * e, .3 * e, tono(c, 1.08), z + 3); B(x - a - .3, x + a + .3, .9, 1.5, 1.02, z + 3)
    def vano(cx, a, alto, arco):
        r = a / 2; y = alto - (r if arco else 0); B(cx - r - .55, cx + r + .55, 0, y, 1.04, 4)
        if arco: q.E(X(cx), Y(y), (r + .75) * e, (r + .75) * e, tono(c, 1.05), 6); q.E(X(cx), Y(y), (r + .3) * e, (r + .3) * e, tono(c, .9), 3); q.P([(X(cx - .5), Y(y + r + 1.2)), (X(cx + .5), Y(y + r + 1.2)), (X(cx + .3), Y(y + r - .1)), (X(cx - .3), Y(y + r - .1))], tono(c, 1.1), 12); B(cx - r - .8, cx + r + .8, y - .35, y, 1.06, 9)
        else: B(cx - r - .6, cx + r + .6, y, y + .7, 1.06, 9)
        if arco: q.quita('E', X(cx), Y(y), r * e, r * e)
        q.quita('R', X(cx - r), Y(y), X(cx + r), h)
    for x in (-7.2, 0, 7.2): vano(x, 4.3, 9.6 if x else 10, True)
    for x in (-17.3, 17.3): vano(x, 3.2, 6.6, False); B(x - 1.7, x + 1.7, 8, 10.8, 1.04, 6); B(x - 1.4, x + 1.4, 8.3, 10.5, .86, 0); q.E(X(x), Y(9.3), .7 * e, .85 * e, tono(c, 1.04), 7); q.E(X(x - .8), Y(9.1), .4 * e, .5 * e, tono(c, .98), 5); q.E(X(x + .8), Y(9.1), .4 * e, .5 * e, tono(c, .98), 5)
    for x in (-10.6, -3.9, 3.9, 10.6): columna(x, .55, 10)
    for x in (-21, -14, 14, 21): columna(x, .5, 5)
    return q.textura(suciedad=.12, grano=2)


def palacio(w=128, h=128, c=(212, 205, 190)):
    """Palacio Real / Palacio de Cibeles: zocalo almohadillado, orden gigante de pilastras y tres pisos de huecos"""
    q = Relieve(w, h, c, semilla=12); sillares(q, 0, 97, w, h, tono(c, .96), 16, 6.2, 2, junta=.9, var=.04)
    for i in range(4):
        cx = (i + .5) * 32; x = i * 32; balcon(q, cx, 59, 9.5, 27, c, tono(c, 1.08), 'triangulo' if i % 2 == 0 else 'curvo', vuelo=2.6)
        for y0, y1 in ((33, 44), (13.5, 24)): q.R(cx - 6, y0 - 2, cx + 6, y1 + 2, tono(c, 1.07), 5); q.cristal(cx - 4, y0, cx + 4, y1, -12); q.R(cx - .5, y0, cx + .5, y1, (220, 214, 200), -9); q.R(cx - 4, (y0 + y1) / 2, cx + 4, (y0 + y1) / 2 + .7, (220, 214, 200), -9)
        q.R(cx - 6.4, 101, cx + 6.4, 125, tono(c, 1.02), 7); q.cristal(cx - 4.6, 103.5, cx + 4.6, 123, -12); [q.R(cx - 4.6 + a * 1.9, 103.5, cx - 4.1 + a * 1.9, 123, HIERRO, -3) for a in range(5)]
        for a in ((x - 2.8,) if i else (-2.8, w - 2.8)): q.R(a, 13, a + 5.6, 92, tono(c, 1.05), 9); q.R(a - 1, 9.5, a + 6.6, 13.5, tono(c, 1.1), 14); q.R(a - .8, 90, a + 6.4, 94, tono(c, 1.04), 12)
    q.R(0, 0, w, 5, tono(c, 1.08), 24); q.R(0, 5, w, 9, tono(c, .96), 10); q.R(0, 93.5, w, 97, tono(c, 1.05), 16); return q.textura()


def mayor(w=128, h=128):
    """la Plaza Mayor: revoco rojo, recercado claro, contraventanas verdes y balcon corrido por planta"""
    m, b = (176, 62, 46), (218, 204, 176); q = Relieve(w, h, m, semilla=22)
    for p in (0, 1):
        y = p * 64; q.R(0, y, w, y + 2.4, b, 10)
        for i in range(4):
            x = 16 + i * 32; q.R(x - 8, y + 9, x + 8, y + 51, b, 5); q.R(x - 9.4, y + 7, x + 9.4, y + 9.4, tono(b, 1.05), 11); q.cristal(x - 5.8, y + 12, x + 5.8, y + 51, -12)
            q.R(x - .8, y + 12, x + .8, y + 51, (216, 206, 186), -8); [q.R(x - 5.8, y + v, x + 5.8, y + v + 1, (216, 206, 186), -8) for v in (12, 22, 32)]
            for a in (x - 13.4, x + 8.2):
                q.R(a, y + 11, a + 5.2, y + 51, (62, 84, 64), 7)
                for v in np.arange(y + 13, y + 50, 1.8): q.R(a + .7, v, a + 4.5, v + .9, (92, 118, 92), 8)
        q.R(0, y + 51, w, y + 54, tono(b, .96), 16); q.R(0, y + 54, w, y + 55, tono(b, .8), 8); reja(q, 0, w, y + 38, y + 51, 2.0)
        for x in range(4, w, 16): q.R(x, y + 55, x + 2.4, y + 58.5, tono(b, .95), 8)
    return q.textura()


def arcada(c=(196, 188, 172), w=128, h=64, dentro=(40, 34, 32)):
    """soportales: cuatro arcos de silleria con el fondo en sombra y la luz de dentro"""
    q = Relieve(w, h, c, semilla=23); n = mt.NOCHE is not None; sillares(q, 0, 6, w, h, c, 8, 5.8, junta=.5)
    for i in range(4):
        x = 16 + i * 32; q.A(x, 22, 13, 13, tono(c, 1.06), 5); f = (176, 122, 66) if n else dentro; q.A(x, 22, 11, 11, tono(f, .8), -26, n); q.R(x - 11, 22, x + 11, h, f, -26, n); q.R(x - 11, 50, x + 11, h, tono(f, 1.25), -26, n)
        q.R(x - 6, 29, x + 6, h - 3, tono(f, .7), -27, n); q.R(x - 5, 30, x + 5, h - 3, (255, 214, 140) if n else (92, 92, 94), -28, n); q.R(x - .4, 30, x + .4, h - 3, tono(f, .6), -26, n); q.P([(x - 1.8, 8), (x + 1.8, 8), (x + 1.2, 13), (x - 1.2, 13)], tono(c, 1.1), 10)
        for a in (x - 13.4, x + 11): q.R(a, 21, a + 2.4, 23.4, tono(c, 1.08), 8)
    q.R(0, 0, w, 4, tono(c, 1.08), 14); q.R(0, 4, w, 6, tono(c, .92), 6); return q.textura()


def prado(w=128, h=128):
    """el Museo del Prado: panos de ladrillo entre pilastras de granito, hueco alto abajo y galeria jonica arriba"""
    g, l = (212, 204, 188), (184, 112, 82); q = Relieve(w, h, g, semilla=24); n = mt.NOCHE is not None
    for i in range(4):
        x = i * 32; hiladas(q, x + 5, 52, x + 27, 119, l, 1.7, 4.4); q.R(x + 9, 68, x + 23, 119, tono(g, 1.05), 6); q.R(x + 8, 65, x + 24, 68.4, tono(g, 1.08), 12); q.cristal(x + 11.5, 72, x + 20.5, 117, -14, .7); q.R(x + 15.6, 72, x + 16.4, 117, (120, 108, 92), -10); [q.R(x + 11.5, v, x + 20.5, v + .8, (120, 108, 92), -10) for v in (83, 94, 105)]
        q.R(x + 10, 55, x + 22, 63, tono(g, 1.06), 5); q.E(x + 16, 59, 4.4, 3, tono(g, .9), 1); q.R(x + 5, 13, x + 27, 42, (222, 166, 94) if n else (74, 76, 82), -30, n); q.R(x + 9, 20, x + 23, 42, (250, 206, 130) if n else (52, 58, 68), -34, n)
        for a in ((x,) if i else (0, w)):
            for k in range(10): t = (k + .5) / 5 - 1; q.R(a - 5 + k, 13, a - 4 + k, 42, tono(g, .74 + .34 * np.sqrt(max(0, 1 - (t + .35) ** 2 / 1.9))), 8 * np.sqrt(1 - t * t))
            q.R(a - 6.4, 10, a + 6.4, 13.4, tono(g, 1.08), 12); q.R(a - 5, 50, a + 5, 119, tono(g, 1.0), 6); q.R(a - 6, 50, a + 6, 53, tono(g, 1.06), 10)
    q.R(0, 0, w, 6, tono(g, 1.06), 24); q.R(0, 6, w, 10, tono(g, .95), 8); q.R(0, 42, w, 47, tono(g, 1.05), 15); q.R(0, 47, w, 50, tono(g, .94), 6); sillares(q, 0, 119, w, h, tono(g, .88), 16, 9, 10); return q.textura()


def correos(w=128, h=128):
    """la Real Casa de Correos: ladrillo visto, guarniciones y esquinas de piedra"""
    l, g = (188, 104, 76), (228, 220, 202); q = Relieve(w, h, l, semilla=25); hiladas(q, 0, 0, w, h, l, 1.6, 4.0)
    for p in (0, 1):
        y = p * 64; q.R(0, y, w, y + 3, g, 12); q.R(0, y + 3, w, y + 4.4, tono(g, .86), 6)
        for i in range(3): balcon(q, 21.33 + i * 42.67, y + 15, 13, 36, l, g, 'triangulo' if p else 'curvo', vuelo=4)
    for i in range(16): a = 3.4 if i % 2 else 5; q.R(0, i * 8 + .4, a, i * 8 + 7.6, g, 5); q.R(w - a, i * 8 + .4, w, i * 8 + 7.6, g, 5)
    return q.textura()


def atocha(w=128, h=128):
    """los cuerpos de la estacion: ladrillo con fajas claras y arcos altos de hierro y vidrio"""
    l, g = (178, 92, 66), (226, 210, 182); q = Relieve(w, h, l, semilla=26); hiladas(q, 0, 0, w, h, l, 1.6, 4.0); n = mt.NOCHE is not None; k = (54, 58, 56)
    for y in range(0, h, 16): q.R(0, y, w, y + 1.8, g, 3)
    for i in range(2):
        x = 32 + i * 64; q.A(x, 38, 20.5, 20.5, g, 7); q.R(x - 20.5, 38, x + 20.5, 117, g, 7); q.A(x, 38, 16, 16, (246, 194, 112) if n else (104, 122, 136), -14, n); q.cristal(x - 16, 38, x + 16, 116, -14, 1.0, (92, 108, 122), 0)
        for v in (-8, 0, 8): q.R(x + v - .7, 22.5 if v == 0 else 24, x + v + .7, 116, k, -8)
        for y in (38, 62, 88): q.R(x - 16, y, x + 16, y + 1.6, k, -8)
        q.P([(x - 2.6, 14.6), (x + 2.6, 14.6), (x + 1.7, 23), (x - 1.7, 23)], tono(g, 1.06), 13); q.R(x - 22, 116, x + 22, 119, tono(g, 1.04), 12)
    q.R(0, 0, w, 7, g, 18); q.R(0, 7, w, 9, tono(g, .86), 8)
    for x in np.arange(1, w, 5.333): q.R(x, 9, x + 2.6, 12, g, 10)
    return q.textura()


def muestra(sal):
    G = (196, 188, 172); L = [lambda: estuco((214, 200, 170), (236, 230, 216)), lambda: estuco((232, 226, 212), (246, 242, 232), True, semilla=2, sillar=True), lambda: estuco((206, 172, 118), (236, 230, 216), semilla=3, remates=('recto', 'curvo')), lambda: estuco((198, 190, 174), (218, 210, 194), n=4, semilla=5, sillar=True), lambda: ladrillo((166, 98, 70), (214, 204, 186)),
        lambda: vidrio((92, 112, 128), (186, 186, 180), franja=(196, 194, 186)), lambda: vidrio((96, 128, 150), (70, 84, 96), 6, 8), tiendas, palacio, mayor, prado, correos, atocha, arcada, pizarra, columnas, lambda: piedra(G), lambda: cornisa((222, 214, 196)), alcala]
    h = Image.new('RGB', (7 * 262, 6 * 262), (70, 110, 170)); x = y = 0
    for i, f in enumerate(L):
        for no in (0, 1): a = Image.fromarray(mt.de_noche(f, 3) if no else f()); h.paste(a, (i % 7 * 262, i // 7 * 262 + no * 786), a)
    h.save(sal)


if __name__ == '__main__': import sys; muestra(sys.argv[1])
