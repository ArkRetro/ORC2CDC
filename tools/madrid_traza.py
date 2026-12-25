"""madrid_traza.py: el eje de la etapa propia MADRID DREAM (plano v2 del autor del port): curvas por tramos (km donde
empieza, giro en grados con + a la izquierda, radio), perfil de alturas y anchos de calzada. En el marco del juego: la
etapa empieza en el origen hacia -z, x a la derecha, y arriba."""
import numpy as np

LARGO = 5400                                                    # m
ATRAS = 160                                                     # m de decorado por detras de la salida
TUNEL = (3450, 4000)
CURVAS = [(0.090, -18, 120), (None, 36, 120), (None, -18, 120),  # rodea la Puerta de Alcala (a la izquierda)
          (0.640, -42, 100), (None, 42, 105), (None, -44, 100),  # chicane de Cibeles (la fuente a la izquierda)
          (1.140, -52, 105),                                     # Metropolis: a la derecha, a Gran Via
          (1.300, 30, 230), (None, -22, 230), (None, 42, 200),   # Gran Via
          (1.905, 80, 80), (2.045, -72, 150), (2.290, -28, 240),  # Callao y la bajada
          (2.500, 46, 250),                                      # Plaza de Espana
          (3.010, 92, 165),                                      # Palacio Real
          (3.470, 24, 380), (3.640, -46, 380),                   # tunel
          (4.075, 32, 190), (4.330, -88, 150),                   # Bernabeu, y el giro detras del estadio
          (4.900, -20, 260), (None, 38, 260), (None, -18, 260)]  # Castellana norte
ALTURA = [(0, 0), (200, 0), (560, -7), (748, -10), (860, -8.5), (1140, 1), (1500, 10), (1860, 19), (1990, 20), (2090, 17),
          (2400, -5.5), (2560, -8), (2900, -6), (3180, -4), (3330, -5), (3600, -15), (3830, -15), (4060, -4), (4230, 2),
          (4550, 7), (4850, 11), (5150, 13), (5400, 13)]
ANCHO = [(0, 24), (560, 24), (660, 26), (860, 26), (1100, 24), (1230, 19), (1900, 19), (2000, 21), (2450, 20), (2600, 24),
         (2900, 20), (3400, 18), (3470, 15), (3980, 15), (4100, 20), (4550, 24), (5250, 25), (5400, 25)]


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
    """s en metros, de -ATRAS a LARGO (1 m); lat + a la derecha"""
    def __init__(t):
        s = np.arange(0, LARGO + 1.0); k = np.zeros(len(s)); fin = 0
        for ini, g, r in CURVAS:
            a = fin if ini is None else ini * 1000; fin = a + abs(np.radians(g)) * r
            m = (s >= a) & (s < fin); k[m] += np.radians(g) / m.sum()
        k = suave(k, 9); a = np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)]; am = (a[1:] + a[:-1]) / 2
        x = np.r_[0, np.cumsum(-np.sin(am))]; z = np.r_[0, np.cumsum(-np.cos(am))]
        y = suave(pchip([q[0] for q in ALTURA], [q[1] for q in ALTURA], s), 22); y -= y[0]
        w = np.interp(s, *zip(*ANCHO)); n = ATRAS
        t.s = np.arange(-n, LARGO + 1.0); t.k = np.r_[np.zeros(n), k]; t.a = np.r_[np.zeros(n), a]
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
        if k * -lat > 0 and abs(k * lat) > 0.6: return np.sign(lat) * 0.6 / abs(k)
        return lat


def suave_k(t):
    if not hasattr(t, '_k2'): t._k2 = suave(t.k, 12)
    return t._k2
