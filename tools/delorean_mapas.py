"""(ronda 8) La superficie limpia de la carrocería del STL R2 a resolución completa, como mapas de profundidad.

El STL entero (no diezmado: diezmar al 6 % lo destrozaba por las paredes dobles) se muestrea con unos puntos por cada
4 mm2 de cara (semilla fija: repetible) y se proyecta en cuatro mapas ortográficos de 4 mm por píxel: el costado (|x|
en función de y, z; los dos lados, promediados: la carrocería es simétrica), la planta (y en función de x, z), el
frente (z mínima en función de x, y) y la zaga (z máxima). A cada mapa se le hace una apertura morfológica en gris de
7 cm: se van los tubos, cables y cajas adosados (más estrechos que la ventana) y queda la chapa. Las normales salen del
gradiente del mapa abierto y suavizado.

`Mapas.ajusta(P, N)` lleva cada punto (con su normal aproximada) a la superficie limpia por el eje de su normal (como un
"shrinkwrap" por proyección), con un desplazamiento máximo; `Mapas.residuo(P)` dice cuánto sobresale un punto del STL de
la chapa limpia (para sacar el equipo adosado).
"""
import numpy as np
from scipy import ndimage

CELDA = .004
APERTURA = .07
MAXIMO = .07
FRENTE = .12            # (frente y zaga: las esquinas del paragolpes se redondean 10 cm en planta)
LIMITES = {'x': (-1.0, 1.0), 'y': (-.05, 1.45), 'z': (-2.40, 2.25)}


def muestrea(partes, densidad=.003, semilla=1):
    """puntos y normales de las caras de las partes (lista de (V, F) ya en el sistema del coche)"""
    P, N = [], []
    rng = np.random.default_rng(semilla)
    for V, F in partes:
        T = V[F]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        a = np.linalg.norm(n, axis=1)
        n = n / np.maximum(a, 1e-20)[:, None]
        k = np.clip(np.ceil(a / 2 / densidad ** 2), 1, 20000).astype(int)
        i = np.repeat(np.arange(len(F)), k)
        r1, r2 = np.sqrt(rng.random(len(i))), rng.random(len(i))
        P.append((1 - r1)[:, None] * T[i, 0] + (r1 * (1 - r2))[:, None] * T[i, 1] + (r1 * r2)[:, None] * T[i, 2])
        N.append(n[i])
    return np.concatenate(P), np.concatenate(N)


class Mapa:
    """un mapa de altura h(u, v) a lo largo de un eje (con su sentido hacia fuera)"""
    def __init__(self, P, eje, ejes_uv, sentido):
        self.eje, self.uv, self.sentido = eje, ejes_uv, sentido
        lo = np.array([LIMITES['xyz'[e]][0] for e in ejes_uv])
        hi = np.array([LIMITES['xyz'[e]][1] for e in ejes_uv])
        self.lo = lo
        self.dim = np.ceil((hi - lo) / CELDA).astype(int) + 1
        ij = np.floor((P[:, ejes_uv] - lo) / CELDA).astype(int)
        ok = np.all((ij >= 0) & (ij < self.dim), axis=1)
        h = P[ok, eje] * sentido
        m = np.full(self.dim, -np.inf)
        np.maximum.at(m, (ij[ok, 0], ij[ok, 1]), h)
        self.crudo = m
        valido = np.isfinite(m)
        # Lo que tapa la silueta (con los huecos del muestreo cerrados) y todo relleno con el valor válido más cercano
        # antes de abrir (sin escalones contra el vacío en los bordes).
        soporte = ndimage.binary_closing(valido, iterations=3) | valido
        _, (ii, jj) = ndimage.distance_transform_edt(~valido, return_indices=True)
        lleno = m[ii, jj]
        w = int(round(APERTURA / CELDA)) | 1
        # Primero un cierre de 2 cm (tapa los píxeles donde solo cayeron puntos de la pared de dentro), luego la apertura.
        abierto = ndimage.grey_opening(ndimage.grey_closing(lleno, size=(5, 5)), size=(w, w))
        abierto[~soporte] = np.nan
        self.h = abierto
        liso = np.where(np.isnan(abierto), 0, abierto)
        peso = ndimage.gaussian_filter((~np.isnan(abierto)).astype(float), 3)
        self.liso = ndimage.gaussian_filter(liso, 3) / np.maximum(peso, 1e-6)
        self.liso[np.isnan(abierto)] = np.nan
        self.g0, self.g1 = np.gradient(self.liso, CELDA)

    def _muestra(self, A, uv):
        ij = (uv - self.lo) / CELDA
        i0 = np.clip(np.floor(ij).astype(int), 0, self.dim - 2)
        f = np.clip(ij - i0, 0, 1)
        a, b = i0[:, 0], i0[:, 1]
        v = (A[a, b] * (1 - f[:, 0]) * (1 - f[:, 1]) + A[a + 1, b] * f[:, 0] * (1 - f[:, 1])
             + A[a, b + 1] * (1 - f[:, 0]) * f[:, 1] + A[a + 1, b + 1] * f[:, 0] * f[:, 1])
        fuera = np.any((ij < 0) | (ij > self.dim - 1), axis=1)
        return np.where(fuera, np.nan, v)

    def altura(self, uv):
        return self._muestra(self.liso, uv)

    def normal(self, uv):
        """normal hacia fuera de la superficie h = altura(u, v) en el sentido del eje"""
        g0, g1 = self._muestra(self.g0, uv), self._muestra(self.g1, uv)
        n = np.zeros((len(uv), 3))
        n[:, self.eje] = 1.0
        n[:, self.uv[0]] = -g0
        n[:, self.uv[1]] = -g1
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        n[:, self.eje] *= self.sentido
        n[:, self.uv[0]] *= self.sentido
        n[:, self.uv[1]] *= self.sentido
        return n


class Mapas:
    def __init__(self, partes):
        P, _ = muestrea(partes)
        self.n = len(P)
        # El costado: |x| de los dos lados juntos (simetría: lo que falta de un lado lo pone el otro; la apertura
        # quita lo adosado de cada uno).
        Q = P.copy()
        Q[:, 0] = np.abs(Q[:, 0])
        self.costado = Mapa(Q, 0, (1, 2), 1)
        Q = P.copy()
        Q[:, 0] = np.abs(Q[:, 0])
        self.planta = Mapa(np.concatenate((Q, Q * [-1, 1, 1])), 1, (0, 2), 1)
        # (ronda 8b) Los dos costados por separado, en bruto (el máximo de |x| por píxel), y su mínimo: la chapa es
        # simétrica y el equipo no; lo que solo sobresale de un lado se va. Para el ajuste por bandas (delorean_lofting).
        der = P[P[:, 0] > 0]
        izq = P[P[:, 0] < 0] * [-1, 1, 1]
        d, i = Mapa(der, 0, (1, 2), 1).crudo, Mapa(izq, 0, (1, 2), 1).crudo
        d[~np.isfinite(d)] = np.nan
        i[~np.isfinite(i)] = np.nan
        self.costado_sim = np.where(np.isnan(d), i, np.where(np.isnan(i), d, np.minimum(d, i)))
        self.frente = Mapa(P, 2, (0, 1), -1)
        self.zaga = Mapa(P, 2, (0, 1), 1)

    def _mapa(self, N, P):
        """el mapa por el que se ajusta cada punto: el del eje dominante de su normal"""
        a = np.argmax(np.abs(N), axis=1)
        k = np.full(len(N), -1)
        k[a == 0] = 0
        k[(a == 1) & (N[:, 1] > 0)] = 1
        k[(a == 2) & (N[:, 2] < 0)] = 2
        k[(a == 2) & (N[:, 2] > 0)] = 3
        return k

    def ajusta(self, P, N, maximo=MAXIMO):
        """(P ajustados, normales de la superficie o NaN, mascara de ajustados, distancia)"""
        P = np.array(P, float)
        Q = P.copy()
        M = np.full(P.shape, np.nan)
        k = self._mapa(N, P)
        hecho = np.zeros(len(P), bool)
        for c, mapa in enumerate((self.costado, self.planta, self.frente, self.zaga)):
            s = k == c
            if not s.any():
                continue
            R = P[s].copy()
            lado = np.sign(R[:, 0]) if c in (0, 1) else np.ones(len(R))
            lado[lado == 0] = 1
            R[:, 0] = np.abs(R[:, 0]) if c in (0, 1) else R[:, 0]
            h = mapa.altura(R[:, mapa.uv])
            nuevo = h * mapa.sentido
            d = nuevo - R[:, mapa.eje]
            ok = np.isfinite(d) & (np.abs(d) <= (maximo if c < 2 else max(maximo, FRENTE)))
            R[ok, mapa.eje] = nuevo[ok]
            n = mapa.normal(R[:, mapa.uv])
            if c in (0, 1):
                R[:, 0] *= lado
                n[:, 0] *= lado
            Q[np.flatnonzero(s)[ok]] = R[ok]
            M[np.flatnonzero(s)[ok]] = n[ok]
            hecho[np.flatnonzero(s)[ok]] = True
        return Q, M, hecho, np.linalg.norm(Q - P, axis=1)

    def error(self, T):
        """distancia (por el eje del mapa de su normal) de los centros de las caras T (n, 3, 3) a la superficie limpia"""
        C = T.mean(1)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        n *= np.where(np.sum(n * (C - [0, .55, 0]), axis=1) < 0, -1, 1)[:, None]
        Q, _, hecho, d = self.ajusta(C, n)
        return d[hecho], hecho.mean()

    def residuo(self, C):
        """cuánto sobresale cada punto C de la chapa limpia del costado (m; negativo: por dentro)"""
        R = C.copy()
        R[:, 0] = np.abs(R[:, 0])
        h = self.costado.altura(R[:, (1, 2)])
        return R[:, 0] - h
