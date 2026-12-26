"""madrid_traza.py: el eje de la etapa propia MADRID DREAM: curvas por tramos (km donde empieza, giro en grados con + a la
izquierda, radio), perfil de alturas y anchos de calzada. En el marco del juego: la etapa empieza en el origen hacia -z, x a la
derecha, y arriba. Rev 2.15.83 (R06 del autor del port): 10,5 km, con la rotonda de 270 grados de la Puerta de Alcala y el
paseo del Prado, Sol y la Plaza Mayor entre Cibeles y Metropolis. TUNEL_PALM: el tunel de la union con PALM (madrid_union.py)."""
import numpy as np

LARGO = 10500                                                   # m
ATRAS = 160                                                     # m de decorado por detras de la salida
CONTROL = 5150                                                  # m del control intermedio (demo/main.c MADRID_CONTROL)
TUNEL = (7300, 8100)
CURVAS = [(0.300, -90, 95), (None, 270, 95), (None, -90, 95),    # la rotonda de la Puerta de Alcala (en el centro)
          (1.230, -36, 110), (None, 126, 115),                   # Cibeles (la fuente a la izquierda)
          (1.850, -30, 125), (None, 60, 125), (None, -30, 125),  # Neptuno
          (2.300, 12, 420), (None, -12, 420),                    # Museo del Prado y Botanico
          (2.790, -104, 112),                                    # Atocha: a la derecha
          (3.080, 24, 230), (3.230, -34, 210),                   # calle de Atocha
          (3.440, 58, 120), (3.600, -64, 130),                   # la Puerta del Sol
          (3.830, 26, 170),                                      # la Plaza Mayor (recta, 3.93 a 4.09)
          (4.150, -58, 110), (4.330, -30, 170),
          (4.640, -52, 105),                                     # Metropolis: a la derecha, a Gran Via
          (4.800, 30, 230), (None, -22, 230), (None, 42, 200),   # Gran Via
          (5.405, 80, 80), (5.545, -72, 150), (5.790, -28, 240),  # Callao y la bajada
          (6.000, 46, 250),                                      # Plaza de Espana
          (6.290, -40, 200), (None, 40, 200),                    # Templo de Debod
          (6.760, 74, 165),                                      # Palacio Real y la Almudena
          (7.330, -40, 380), (None, 30, 380), (None, -36, 380),   # tunel de la M-30
          (8.180, 32, 190), (8.440, -88, 150),                   # Bernabeu, y el giro detras del estadio
          (8.880, 24, 300), (None, -24, 300),                    # Castellana
          (9.700, 36, 220), (None, -36, 220),                    # plaza de Castilla
          (10.060, -20, 260), (None, 34, 260), (None, -14, 260)]  # Castellana norte
ALTURA = [(0, 0), (200, 0), (420, 2), (930, 2), (1050, 0), (1290, -7), (1520, -10), (1980, -13), (2400, -15), (2800, -15), (3000, -12), (3400, 2), (3560, 5),
          (3760, 4), (3900, 6), (4110, 6), (4300, 1), (4500, -3), (4640, 0), (5000, 10), (5360, 19), (5490, 20), (5590, 17), (5900, -5.5), (6060, -8),
          (6300, -3), (6500, 5), (6700, 2), (6960, -4), (7180, -5), (7450, -15), (7930, -15), (8160, -4), (8340, 2), (8660, 7), (9000, 11), (9600, 13), (10000, 17), (10300, 14), (10500, 14)]
ANCHO = [(0, 24), (280, 24), (360, 21), (980, 21), (1060, 24), (1230, 25), (1560, 25), (1700, 23), (2740, 24), (2960, 21), (3080, 18), (3400, 18), (3480, 25), (3700, 24), (3800, 17),
         (4140, 17), (4300, 19), (4600, 23), (4730, 19), (5400, 19), (5500, 21), (5950, 20), (6100, 24), (6300, 21), (6700, 20), (7250, 18), (7320, 16), (8080, 16), (8200, 20), (8660, 24),
         (10350, 25), (10420, 22), (10500, 17)]
# el tunel de la union (en su marco: del final de la etapa a PALM)
U_LARGO = 1560                                                  # (que de tiempo a leer SEG00 sin parar, tambien con turbo)
U_TUNEL = (150, 1536)
U_CURVAS = [(0.120, 44, 440), (None, -88, 440), (None, 44, 440)]
U_ALTURA = [(0, 0), (20, 0), (150, -12), (1380, -12), (1526, 0), (1560, 0)]
U_ANCHO = [(0, 17), (40, 16), (1500, 16), (1560, 17)]


def suave(v, sig):
    r = int(4 * sig + 0.5); g = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); g /= g.sum()
    return np.convolve(np.pad(v, r, mode='edge'), g, mode='valid')


def pchip(xp, yp, x):
    """cubica monotona (Fritsch-Carlson, la de scipy PchipInterpolator)"""
    xp = np.asarray(xp, float); yp = np.asarray(yp, float); h = np.diff(xp); d = np.diff(yp) / h; m = np.zeros(len(xp))
    for i in range(1, len(xp) - 1):
        if d[i - 1] * d[i] > 0:
            a = 2 * h[i] + h[i - 1]; b = h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(xp, x, side='right') - 1, 0, len(h) - 1); t = (x - xp[i]) / h[i]
    return ((1 + 2 * t) * (1 - t) ** 2 * yp[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * yp[i + 1]
            + t * t * (t - 1) * h[i] * m[i + 1])


class Traza:
    """s en metros, de -atras a largo (1 m); lat + a la derecha"""
    def __init__(t, curvas=CURVAS, altura=ALTURA, ancho=ANCHO, largo=LARGO, atras=ATRAS):
        s = np.arange(0, largo + 1.0); k = np.zeros(len(s)); fin = 0; t.largo = largo; t.atras = atras; t.tramos = []
        for ini, g, r in curvas:
            a = fin if ini is None else ini * 1000; assert a >= fin - 1e-6, (ini, fin); fin = a + abs(np.radians(g)) * r; t.tramos.append((a, fin, g, r))
            m = (s >= a) & (s < fin); k[m] += np.radians(g) / m.sum()
        k = suave(k, 9); a = np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)]; am = (a[1:] + a[:-1]) / 2
        x = np.r_[0, np.cumsum(-np.sin(am))]; z = np.r_[0, np.cumsum(-np.cos(am))]
        y = suave(pchip([q[0] for q in altura], [q[1] for q in altura], s), 22); y -= y[0]
        w = np.interp(s, *zip(*ancho)); n = atras
        t.s = np.arange(-n, largo + 1.0); t.k = np.r_[np.zeros(n), k]; t.a = np.r_[np.zeros(n), a]
        t.x = np.r_[np.zeros(n), x]; t.z = np.r_[np.arange(n, 0, -1.0), z]; t.y = np.r_[np.zeros(n), y]; t.w = np.r_[np.full(n, w[0]), w]

    def en(t, s, q): return np.interp(s, t.s, q)
    def rumbo(t, s): return float(t.en(s, t.a))
    def p(t, s, lat=0.0, h=0.0):
        a = t.en(s, t.a)
        return np.array([t.en(s, t.x) + lat * np.cos(a), t.en(s, t.y) + h, t.en(s, t.z) - lat * np.sin(a)], float)
    def ancho(t, s): return float(t.en(s, t.w)) / 2
    def hueco(t, s, lat):
        """el desvio lat, sin pasar del 60 % del radio por dentro de la curva"""
        k = float(t.en(s, suave_k(t)))
        if k * -lat > 0 and abs(k * lat) > 0.6: lat = np.sign(lat) * 0.6 / abs(k)
        i = min(len(t.lim) - 1, max(0, int(round((s + t.atras) / 8)))); m = t.lim[i][int(lat > 0)]
        return np.sign(lat) * min(abs(lat), m)
    @property
    def lim(t):
        """cada 8 m, hasta donde llega el terreno de cada lado: a medio camino de otro tramo de la ruta (la rotonda, la vuelta de Atocha)"""
        if not hasattr(t, '_lim'):
            q = np.arange(-t.atras, t.largo + 1, 8.0); X = np.stack([t.x, t.z], 1)[::8]; S = t.s[::8]; L = np.full((len(q), 2), 400.0)
            for i, s in enumerate(q):
                a = float(t.en(s, t.a)); o = np.array([t.en(s, t.x), t.en(s, t.z)]); r = np.array([np.cos(a), -np.sin(a)]); lejos = np.abs(S - s) > 130
                for j, sg in enumerate((-1, 1)):
                    for d in np.arange(16, 200, 4.0):
                        w = np.hypot(*(X[lejos] - (o + r * sg * d)).T).min()
                        if w < d: L[i, j] = d - 2; break
            t._lim = np.minimum(np.minimum(L, np.r_[L[1:], L[-1:]]), np.r_[L[:1], L[:-1]])
        return t._lim


def suave_k(t):
    if not hasattr(t, '_k2'): t._k2 = suave(t.k, 12)
    return t._k2
