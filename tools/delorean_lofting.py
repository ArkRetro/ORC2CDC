"""(ronda 8b) Superficies suaves de la carrocería ajustadas al STL con robustez (lofting por bandas).

Los paneles de un coche son superficies suaves de poca curvatura y todo el equipo de la película sobresale hacia fuera:
la chapa es la envolvente de dentro. Así que nada de llevar cada vértice al punto más cercano de la nube (copia el
ruido: restos de equipo, juntas, bordes de huecos). En su lugar:

  costado, x = S(z, y): por bandas entre las líneas de carácter (estribo → moldura, moldura → hombro), en cada estación
    z (cada 2,4 cm), una recta x(y) por mínimos cuadrados reponderados que descartan lo que sobresale (residuos hacia
    fuera de más de 3 mm), sobre el mapa simetrizado (el mínimo de los dos costados); los coeficientes, suavizados a lo
    largo de z (gaussiana de 9 cm) por tramos (morro, entre ejes, zaga);
  planta, y = T(x, z): parches cuadráticos (capó, aletas, techo, contrafuertes) por el mismo ajuste robusto;
  morro y zaga, z = F(x, y): por bandas (faldón, paragolpes, cara de los faros; paragolpes y panel de pilotos).

Los vértices de la jaula se evalúan sobre estas superficies (en las aristas, proyectando por turnos en las dos) y sus
normales salen del gradiente de la superficie.
"""
import numpy as np
from scipy import ndimage

PASO_Z = .024
SIGMA_Z = .18
FUERA = .003


def robusta(X, y, fuera_positivo=True, iter=8, simetrica=False):
    """mínimos cuadrados reponderados: los residuos hacia fuera de más de FUERA pesan casi nada (la envolvente de
    dentro). X: (n, k) diseño, y: (n,). Devuelve los coeficientes (o None)."""
    if len(y) < X.shape[1] + 3:
        return None
    w = np.ones(len(y))
    c = None
    for _ in range(iter):
        sw = np.sqrt(w)
        c, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
        r = y - X @ c
        if not fuera_positivo:
            r = -r
        w = np.where(np.abs(r) > .01, .05, 1.0) if simetrica else np.where(r > FUERA, .02, 1.0)
    return c


GRADO = (6, 3)          # (ronda 9) grado del polinomio a lo largo de z: del término constante y de la pendiente en y


def _suaviza(zs, C, cortes):
    """(ronda 9) cada columna de C (coeficientes por estación) pasa a ser un polinomio de Chebyshev a lo largo de z,
    por tramos, ajustado con robustez (Huber): la chapa no ondula. Antes era una gaussiana de 18 cm sobre los
    coeficientes de cada estación, que dejaba ondas de unos 30 cm (visibles en el reflejo, junto a los pasos de rueda,
    donde faltan estaciones). Los tramos cortos (menos de 12 estaciones), con la gaussiana de antes."""
    C = C.copy()
    s = SIGMA_Z / PASO_Z
    tramo = np.searchsorted(cortes, zs)
    for t in np.unique(tramo):
        sel = tramo == t
        z = zs[sel]
        for k in range(C.shape[1]):
            v = C[sel, k]
            ok = np.isfinite(v)
            if not ok.any():
                continue
            if ok.sum() >= 12:
                g = min(GRADO[min(k, 1)], ok.sum() // 4)
                w = np.ones(ok.sum())
                for _ in range(8):
                    pol = np.polynomial.Chebyshev.fit(z[ok], v[ok], g, w=w, domain=[z[0], z[-1]])
                    r = np.abs(v[ok] - pol(z[ok]))
                    e = max(1.4826 * np.median(r), 1e-5)
                    w = np.where(r > 1.5 * e, 1.5 * e / np.maximum(r, 1e-12), 1.0)
                C[sel, k] = pol(z)
                continue
            num = ndimage.gaussian_filter1d(np.where(ok, v, 0), s, mode='nearest')
            den = ndimage.gaussian_filter1d(ok.astype(float), s, mode='nearest')
            C[sel, k] = num / np.maximum(den, 1e-6)
    return C


class Lofting:
    def __init__(self, mapas, L):
        """mapas: delorean_mapas.Mapas; L: el módulo de las líneas de carácter (delorean_carroceria)"""
        self.L, self.mapas = L, mapas
        c = mapas.costado
        self.lo_c = c.lo
        # Los píxeles donde solo cayeron puntos de la pared de dentro (motas bajas) se tapan con un cierre de 2 cm antes
        # del ajuste: la envolvente de dentro es la de la chapa, no la de las motas.
        sim = mapas.costado_sim
        lleno = np.where(np.isnan(sim), -9.0, sim)
        sim = np.where(np.isnan(sim), np.nan, ndimage.grey_closing(lleno, size=(5, 5)))
        ys = c.lo[0] + np.arange(c.dim[0]) * .004
        zs_px = c.lo[1] + np.arange(c.dim[1]) * .004
        self.zs = np.arange(L.Z_MORRO, L.Z_COLA + 1e-6, PASO_Z)
        bajo = np.full((len(self.zs), 2), np.nan)
        alto = np.full((len(self.zs), 2), np.nan)
        for k, z in enumerate(self.zs):
            cols = np.flatnonzero(np.abs(zs_px - z) <= PASO_Z / 2)
            if not len(cols):
                continue
            Y = np.repeat(ys[:, None], len(cols), 1).ravel()
            Xv = sim[:, cols].ravel()
            ok = np.isfinite(Xv) & (Xv > float(L.planta(np.array([z]))[0]) - .12)   # (fuera, el interior y los pasos)
            ok &= Y > L.arco(np.array([z]))[0] + .012          # fuera del paso de rueda
            e = L.estribo(np.array([z]))[0]
            ya = float(L.cintura(np.array([z]))[0])
            for banda, (y0, y1) in ((bajo, (e + .02, L.Y_MOLD0 - .008)), (alto, (L.Y_MOLD1 + .008, ya - .008))):
                s = ok & (Y >= y0) & (Y <= y1)
                if s.sum() < 10 or np.ptp(Y[s]) < .04:
                    continue
                cf = robusta(np.column_stack((np.ones(s.sum()), Y[s])), Xv[s])
                if cf is not None:
                    banda[k] = cf
        cortes = np.array([-2.10, 1.85])
        self.bajo = _suaviza(self.zs, bajo, cortes)
        self.alto = _suaviza(self.zs, alto, cortes)
        self._parches(mapas)
        self._frentes(mapas)

    # ---------------------------------------------------------------- costado
    def costado(self, y, z):
        """x de la chapa (|x|) en (y, z)"""
        y, z = np.asarray(y, float), np.asarray(z, float)
        def ev(C):
            a = np.interp(z, self.zs, C[:, 0])
            b = np.interp(z, self.zs, C[:, 1])
            return a + b * y
        xb, xa = ev(self.bajo), ev(self.alto)
        m0, m1 = self.L.Y_MOLD0, self.L.Y_MOLD1
        yb = np.minimum(y, m0)
        xb = np.interp(z, self.zs, self.bajo[:, 0]) + np.interp(z, self.zs, self.bajo[:, 1]) * yb
        ya = np.maximum(y, m1)
        xa = np.interp(z, self.zs, self.alto[:, 0]) + np.interp(z, self.zs, self.alto[:, 1]) * ya
        t = np.clip((y - m0) / (m1 - m0), 0, 1)
        return np.where(y <= m0, xb, np.where(y >= m1, xa, xb * (1 - t) + xa * t))

    # ---------------------------------------------------------------- planta
    def _parches(self, mapas):
        p = mapas.planta
        xs = p.lo[0] + np.arange(p.dim[0]) * .004
        zs = p.lo[1] + np.arange(p.dim[1]) * .004
        X, Z = np.meshgrid(xs, zs, indexing='ij')
        H = p.crudo.copy()
        ok = np.isfinite(H) & (X >= 0)
        L = self.L
        cx = L.capo(Z)[1]
        ax = L.arista(Z)[0]
        regiones = {
            'capo': ok & (Z > L.Z_CAPO + .02) & (Z < L.Z_LUNA - .02) & (X < cx - .015),
            'aleta': ok & (Z > L.Z_CAPO + .02) & (Z < L.Z_LUNA - .02) & (X > cx + .015) & (X < ax - .01),
            'techo': ok & (Z > L.TECHO_Z[0] + .02) & (Z < L.TECHO_Z[1] - .02) & (X < L.TECHO_X - .02),
            'contrafuerte': ok & (Z > L.Z_C + .05) & (Z < L.Z_COLA - .06) & (X > .63) & (X < ax - .01),
            'alfeizar': ok & (Z > L.Z_LUNA + .03) & (Z < L.Z_C - .03) & (X > L.X_ALFEIZAR - .01) & (X < ax - .01),
        }
        self.parches = {}
        for nom, s in regiones.items():
            x, z, h = X[s], Z[s], H[s]
            D = np.column_stack((np.ones_like(x), z, z * z, x * x, x * x * z, x))
            if nom in ('capo', 'techo'):
                D = D[:, :5]                                   # simétrico en x
            elif nom in ('aleta', 'alfeizar'):
                D = D[:, [0, 1, 2, 5]]                         # franjas estrechas: plano en x, parábola en z (estable)
            self.parches[nom] = robusta(D, h)

    def planta(self, x, z):
        """y de la chapa en (|x|, z), del parche que toca (o NaN)"""
        x, z = np.abs(np.asarray(x, float)), np.asarray(z, float)
        L = self.L
        y = np.full(np.broadcast(x, z).shape, np.nan)
        cx = L.capo(z)[1]
        ax = L.arista(z)[0]
        def val(nom, xx, zz):
            c = self.parches.get(nom)
            if c is None:
                return np.full(len(xx), np.nan)
            D = np.column_stack((np.ones(len(xx)), zz, zz ** 2, xx ** 2, xx ** 2 * zz, xx))
            D = D[:, [0, 1, 2, 5]] if nom in ('aleta', 'alfeizar') else D[:, :len(c)]
            return D @ c

        def ev(nom, s):
            if not s.any():
                return
            if nom == 'aleta':          # (ronda 9) continua con el capó en su canto: sin escalón ni rendija entre los dos
                y[s] = val('capo', cx[s], z[s]) + val('aleta', x[s], z[s]) - val('aleta', cx[s], z[s])
            else:
                y[s] = val(nom, x[s], z[s])
        frente = (z >= L.Z_CAPO - .01) & (z <= L.Z_LUNA + .01)
        ev('capo', frente & (x <= cx + .002))
        ev('aleta', frente & (x > cx + .002))
        ev('techo', (z >= L.TECHO_Z[0] - .01) & (z <= L.TECHO_Z[1] + .01) & (x <= L.TECHO_X + .01))
        ev('contrafuerte', (z >= L.Z_C - .01) & (z <= L.Z_COLA) & (x >= .60) & (x <= ax + .02))
        ev('alfeizar', (z > L.Z_LUNA + .01) & (z < L.Z_C - .01) & (x >= L.X_ALFEIZAR - .02) & (x <= ax + .02))
        return y

    # ---------------------------------------------------------------- morro y zaga
    def _frentes(self, mapas):
        self.bandas = {}
        for nom, mapa, sentido, bandas in (
                ('frente', mapas.frente, -1, ((.20, .37), (.37, .53), (.53, .70))),
                ('zaga', mapas.zaga, 1, ((.25, .60), (.60, .80)))):
            xs = mapa.lo[0] + np.arange(mapa.dim[0]) * .004
            ys = mapa.lo[1] + np.arange(mapa.dim[1]) * .004
            X, Y = np.meshgrid(xs, ys, indexing='ij')
            H = mapa.crudo * sentido                           # la z de verdad
            ok = np.isfinite(H) & (np.abs(X) < .74)
            ok &= (H < -2.0) if sentido < 0 else (H > 1.85)          # solo la cara del extremo (no lo de dentro)
            lista = []
            for y0, y1 in bandas:
                s = ok & (Y >= y0) & (Y <= y1)
                x, y, h = X[s], Y[s], H[s]
                D = np.column_stack((np.ones_like(x), y, x * x))
                # Lo que sobresale va hacia fuera: hacia -z delante, hacia +z detrás.
                # (en los extremos apenas hay equipo y sí huecos hacia dentro: ajuste robusto simétrico, no envolvente)
                c = robusta(D, h, fuera_positivo=(sentido > 0), simetrica=True)
                lista.append((y0, y1, c))
            self.bandas[nom] = lista

    def extremo(self, nom, x, y):
        """z de la cara del morro ('frente') o de la zaga ('zaga') en (x, y) (o NaN)"""
        x, y = np.abs(np.asarray(x, float)), np.asarray(y, float)
        z = np.full(np.broadcast(x, y).shape, np.nan)
        for y0, y1, c, holgura in [(a, b, c, h) for h in (0, .005) for a, b, c in self.bandas[nom]]:
            if c is None:
                continue
            # (primero la banda que contiene y, con su borde de abajo: el borde entre dos bandas es de la de arriba)
            s = ((y >= y0) & (y < y1) if holgura == 0 else (y >= y0 - holgura) & (y <= y1 + holgura)) & np.isnan(z)
            D = np.column_stack((np.ones(s.sum()), y[s], x[s] ** 2))
            z[s] = D @ c
        return z

    # ---------------------------------------------------------------- la jaula
    def evalua(self, P, ejes, maximo=.10):
        """lleva los puntos P a las superficies de sus ejes (lista de conjuntos de 'x', 'y', '-z', '+z' por punto):
        uno solo, por ese eje; varios (aristas), por turnos. Devuelve (Q, hecho)"""
        Q = np.array(P, float)
        hecho = np.zeros(len(Q), bool)
        for it in range(5):
            for eje in ('x', 'y', '-z', '+z'):
                s = np.array([eje in e for e in ejes])
                if not s.any():
                    continue
                R = Q[s]
                if eje == 'x':
                    v = self.costado(R[:, 1], R[:, 2]) * np.sign(np.where(R[:, 0] == 0, 1, R[:, 0]))
                    k = 0
                elif eje == 'y':
                    v, k = self.planta(R[:, 0], R[:, 2]), 1
                else:
                    v, k = self.extremo('frente' if eje == '-z' else 'zaga', R[:, 0], R[:, 1]), 2
                ok = np.isfinite(v) & (np.abs(v - np.asarray(P)[s][:, k]) <= maximo)
                idx = np.flatnonzero(s)[ok]
                Q[idx, k] = v[ok]
                hecho[idx] = True
        return Q, hecho

    def normal(self, P, eje):
        """normal hacia fuera de la superficie de un eje en los puntos P (gradiente numérico)"""
        P = np.asarray(P, float)
        h = .01
        if eje == 'x':
            s = np.sign(np.where(P[:, 0] == 0, 1, P[:, 0]))
            dy = (self.costado(P[:, 1] + h, P[:, 2]) - self.costado(P[:, 1] - h, P[:, 2])) / (2 * h)
            dz = (self.costado(P[:, 1], P[:, 2] + h) - self.costado(P[:, 1], P[:, 2] - h)) / (2 * h)
            n = np.column_stack((s, -dy, -dz))
        elif eje == 'y':
            dx = (self.planta(np.abs(P[:, 0]) + h, P[:, 2]) - self.planta(np.abs(P[:, 0]) - h, P[:, 2])) / (2 * h)
            dz = (self.planta(P[:, 0], P[:, 2] + h) - self.planta(P[:, 0], P[:, 2] - h)) / (2 * h)
            n = np.column_stack((-dx * np.sign(np.where(P[:, 0] == 0, 1, P[:, 0])), np.ones(len(P)), -dz))
        else:
            nom, sg = ('frente', -1) if eje == '-z' else ('zaga', 1)
            dx = (self.extremo(nom, np.abs(P[:, 0]) + h, P[:, 1]) - self.extremo(nom, np.abs(P[:, 0]) - h, P[:, 1])) / (2 * h)
            dy = (self.extremo(nom, P[:, 0], P[:, 1] + h) - self.extremo(nom, P[:, 0], P[:, 1] - h)) / (2 * h)
            n = sg * np.column_stack((-dx * np.sign(np.where(P[:, 0] == 0, 1, P[:, 0])), -dy, np.ones(len(P))))
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    def residuo(self, C):
        """cuánto sobresale cada punto C de la chapa suave del costado (m)"""
        return np.abs(C[:, 0]) - self.costado(C[:, 1], C[:, 2])
