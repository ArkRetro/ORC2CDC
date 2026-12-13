"""(GUIA_RENDER 5) el capo del Ecto-1 re-mallado en rejilla regular sobre la superficie EXACTA del kit.

La pintura es de tipo 2 (mapa de entorno con la U y la V de la normal de cada vertice, interpoladas en lineal): con un
capo curvo de triangulos largos y finos (los de la reduccion), cada triangulo mostraba un trozo distinto del reflejo y
se veian facetas. Aqui la cara de arriba del capo (la mitad x >= 0) se rehace como un campo de alturas: rayos
verticales contra los triangulos ORIGINALES del STL, en una rejilla de NX x NZ puntos con celdas de proporcion menor de
2:1, cuyo borde sigue el contorno de la cara de arriba (busqueda por biseccion en cada columna y en cada fila). Lo que
no es la cara de arriba (el labio de delante, los cantos) se queda como salio de la reduccion. Sin material del
usuario en el repositorio: el kit se lee al convertir.
"""
import numpy as np

NX, NZ = 7, 11                      # puntos de la rejilla: a lo ancho (media, x >= 0) y a lo largo
ARRIBA = .55                        # la cara de arriba: normal con y mayor que esto
DENTRO = .004                       # m: el borde de la rejilla, un pelo dentro del contorno


def _alturas(T, Nt, X, Z):
    """y del triangulo mas alto (de los que miran arriba) bajo cada (x, z); nan si no hay. T (n, 3, 3)"""
    X = np.atleast_1d(np.asarray(X, float)); Z = np.atleast_1d(np.asarray(Z, float))
    Y = np.full(len(X), np.nan)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    arriba = Nt[:, 1] > ARRIBA
    for i, (x, z) in enumerate(zip(X, Z)):
        d1 = (b[:, 0] - a[:, 0]) * (z - a[:, 2]) - (b[:, 2] - a[:, 2]) * (x - a[:, 0])
        d2 = (c[:, 0] - b[:, 0]) * (z - b[:, 2]) - (c[:, 2] - b[:, 2]) * (x - b[:, 0])
        d3 = (a[:, 0] - c[:, 0]) * (z - c[:, 2]) - (a[:, 2] - c[:, 2]) * (x - c[:, 0])
        ok = (((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))) & (np.abs(Nt[:, 1]) > 1e-6)
        if not ok.any():
            continue
        n = Nt[ok]; p = a[ok]
        y = p[:, 1] - (n[:, 0] * (x - p[:, 0]) + n[:, 2] * (z - p[:, 2])) / n[:, 1]
        k = int(np.argmax(y))
        if arriba[ok][k]:                   # el mas alto ha de ser la cara de arriba (no el labio ni la piel de abajo)
            Y[i] = y[k]
    return Y


def _borde(T, Nt, dentro, fuera, eje, fijo, vueltas=22):
    """biseccion entre un punto con altura (dentro) y uno sin ella (fuera) a lo largo de `eje` (0: x, 2: z)"""
    a, b = float(dentro), float(fuera)
    for _ in range(vueltas):
        m = (a + b) / 2
        X, Z = (m, fijo) if eje == 0 else (fijo, m)
        if np.isnan(_alturas(T, Nt, [X], [Z])[0]):
            b = m
        else:
            a = m
    return a


def rejilla(V, F, nx=NX, nz=NZ):
    """la cara de arriba de la media del capo (V, F de la mitad x >= 0, en los ejes del juego) como rejilla.
    Devuelve (G (nx, nz, 3), dominio (x maximo por fila, z delante y detras por columna)) o None"""
    T = V[F]
    Nt = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); Nt /= np.maximum(np.linalg.norm(Nt, axis=1), 1e-30)[:, None]
    up = Nt[:, 1] > ARRIBA
    if not up.any():
        return None
    Tu = T[up]
    zc, xc = np.median(Tu[:, :, 2]), np.median(Tu[:, :, 0])
    zmin, zmax = V[:, 2].min() - .01, V[:, 2].max() + .01
    xmax = V[:, 0].max() + .01
    # ancho: en el centro del capo, por filas
    xe = _borde(T, Nt, 0.0, xmax, 0, zc) - DENTRO
    G = np.zeros((nx, nz, 3))
    for i, u in enumerate(np.linspace(0.0, 1.0, nx)):
        x = xe * u
        zf = _borde(T, Nt, zc, zmin, 2, x) + DENTRO
        zb = _borde(T, Nt, zc, zmax, 2, x) - DENTRO
        Z = np.linspace(zf, zb, nz)
        Y = _alturas(T, Nt, np.full(nz, x), Z)
        if np.isnan(Y).any():               # (un agujero en la columna: lo rellena de sus vecinos)
            ok = ~np.isnan(Y)
            if ok.sum() < 2:
                return None
            Y = np.interp(Z, Z[ok], Y[ok])
        G[i, :, 0], G[i, :, 1], G[i, :, 2] = x, Y, Z
    return G


def malla(G):
    """(P, Fn) de la rejilla, caras hacia arriba (y > 0)"""
    n1, n2 = G.shape[:2]
    P = G.reshape(-1, 3).copy()
    F = []
    for i in range(n1 - 1):
        for j in range(n2 - 1):
            a, b, c, d = i * n2 + j, i * n2 + j + 1, (i + 1) * n2 + j + 1, (i + 1) * n2 + j
            # la diagonal mas corta (celdas casi planas: menos pliegue)
            if np.linalg.norm(P[a] - P[c]) <= np.linalg.norm(P[b] - P[d]):
                F += [(a, b, c), (a, c, d)]
            else:
                F += [(a, b, d), (b, c, d)]
    F = np.array(F)
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    F[n[:, 1] < 0] = F[n[:, 1] < 0][:, ::-1]
    return P, F


def normales_rejilla(G):
    """normal de cada punto de la rejilla por diferencias centradas del campo de alturas (continua: el brillo no salta)"""
    dx = np.gradient(G[..., 1], axis=0) / np.maximum(np.gradient(G[..., 0], axis=0), 1e-6)
    dz = np.gradient(G[..., 1], axis=1) / np.maximum(np.gradient(G[..., 2], axis=1), 1e-6)
    N = np.dstack((-dx, np.ones_like(dx), -dz))
    N[0, :, 0] = 0.0                        # el plano de simetria
    return (N / np.linalg.norm(N, axis=2, keepdims=True)).reshape(-1, 3)


def quita_arriba(P, Fn, G, margen=.012):
    """los triangulos de la pieza reducida que tapa la rejilla: miran arriba y su centro cae en el dominio"""
    n = np.cross(P[Fn[:, 1]] - P[Fn[:, 0]], P[Fn[:, 2]] - P[Fn[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    c = P[Fn].mean(1)
    xe = G[-1, :, 0].max()
    zf = np.interp(c[:, 0], G[:, 0, 0], G[:, 0, 2]); zb = np.interp(c[:, 0], G[:, -1, 0], G[:, -1, 2])
    dentro = (c[:, 0] <= xe + margen) & (c[:, 2] >= zf - margen) & (c[:, 2] <= zb + margen) & (np.abs(n[:, 1]) > ARRIBA)
    return Fn[~dentro]


def desvio(P, Fn, N):
    """grados entre la normal geometrica de cada triangulo y la media de las de sus vertices (la medida de la guia)"""
    n = np.cross(P[Fn[:, 1]] - P[Fn[:, 0]], P[Fn[:, 2]] - P[Fn[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    m = N[Fn].sum(1); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-30)[:, None]
    return np.degrees(np.arccos(np.clip(np.abs((n * m).sum(1)), -1, 1)))


# ------------------------------------------------------------------ (Rev 2.15.35) las aletas delanteras
def rejilla_franja(V, F, nx, nz, z_fin=None, x_dentro=None, z_ini=None, salto=None):
    """(Rev 2.15.35, GUIA_RENDER 5: "aletas delanteras") la cara de arriba de una pieza que no toca el plano de simetria
    (la aleta delantera de la mitad x >= 0) como rejilla de nx (a lo ancho) x nz (a lo largo) puntos: por cada fila a lo
    largo, el ancho de la cara de arriba por biseccion hacia dentro y hacia fuera desde su centro; alturas con rayos
    verticales contra el kit sin reducir, como el capo. z_ini / z_fin: la rejilla empieza / acaba ahi (lo de delante, la
    ceja del faro, y lo de detras, con su curva, se quedan como salen de reducir). salto: (Rev 2.15.36) por dentro, la
    rejilla acaba donde la cara de arriba baja mas de `salto` m respecto a su centro (el escalon de la aleta junto al capo:
    sin el, la columna de dentro cruzaba los 7 cm del escalon en una celda y salia una cuesta oscura). Devuelve G
    (nx, nz, 3) o None"""
    T = V[F]
    Nt = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); Nt /= np.maximum(np.linalg.norm(Nt, axis=1), 1e-30)[:, None]
    up = Nt[:, 1] > ARRIBA
    if not up.any():
        return None
    Tu = T[up].reshape(-1, 3)
    xc = np.median(Tu[:, 0]) if x_dentro is None else x_dentro
    zc = np.median(Tu[:, 2])
    xmin, xmax = V[:, 0].min() - .01, V[:, 0].max() + .01
    zf = _borde(T, Nt, zc, V[:, 2].min() - .01, 2, xc) + DENTRO
    zb = _borde(T, Nt, zc, V[:, 2].max() + .01, 2, xc) - DENTRO
    if z_fin is not None:
        zb = min(zb, z_fin)
    if z_ini is not None:
        zf = max(zf, z_ini)
    G = np.zeros((nx, nz, 3))
    for j, z in enumerate(np.linspace(zf, zb, nz)):
        if np.isnan(_alturas(T, Nt, [xc], [z])[0]):
            return None
        if salto is None:
            xl = _borde(T, Nt, xc, xmin, 0, z) + DENTRO
        else:
            y_c = _alturas(T, Nt, [xc], [z])[0]
            a, b = xc, xmin
            for _ in range(22):
                m = (a + b) / 2
                y = _alturas(T, Nt, [m], [z])[0]
                if np.isnan(y) or y < y_c - salto:
                    b = m
                else:
                    a = m
            xl = a + DENTRO
        xr = _borde(T, Nt, xc, xmax, 0, z) - DENTRO
        X = np.linspace(xl, xr, nx)
        Y = _alturas(T, Nt, X, np.full(nx, z))
        if np.isnan(Y).any():                   # (un surco del kit en la fila: de sus vecinos)
            ok = ~np.isnan(Y)
            if ok.sum() < 2:
                return None
            Y = np.interp(X, X[ok], Y[ok])
        G[:, j, 0], G[:, j, 1], G[:, j, 2] = X, Y, z
    return G


def normales_franja(G):
    """normal de cada punto por el producto de las tangentes de la rejilla (las filas no van a x fijo), hacia arriba"""
    N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    N[N[..., 1] < 0] *= -1
    return (N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)).reshape(-1, 3)


def quita_arriba_franja(P, Fn, G, margen=.012):
    """como quita_arriba, para la rejilla de rejilla_franja (dominio: por cada z, de G[0] a G[-1] en x)"""
    n = np.cross(P[Fn[:, 1]] - P[Fn[:, 0]], P[Fn[:, 2]] - P[Fn[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    c = P[Fn].mean(1)
    zs = G[0, :, 2]
    xl = np.interp(c[:, 2], zs, G[0, :, 0]); xr = np.interp(c[:, 2], zs, G[-1, :, 0])
    dentro = ((c[:, 2] >= zs[0] - margen) & (c[:, 2] <= zs[-1] + margen) & (c[:, 0] >= xl - margen) &
              (c[:, 0] <= xr + margen) & (np.abs(n[:, 1]) > ARRIBA))
    return Fn[~dentro]


# ------------------------------------------------------------------ (Rev 2.15.36) el labio de delante, en la misma rejilla
FRENTE = .20                        # la cara de delante: normal con -z mayor que esto


def _frentes(T, Nt, X, Y, z_cerca=None, hondo=.12):
    """z del triangulo mas adelantado (el de z menor, de los que miran adelante) que cruza cada recta horizontal (x, y)
    a lo largo de z; nan si no hay. z_cerca: solo los que quedan a menos de `hondo` por detras de el (la cara de delante
    del labio, no la de detras del panel)"""
    X = np.atleast_1d(np.asarray(X, float)); Y = np.atleast_1d(np.asarray(Y, float))
    Z = np.full(len(X), np.nan)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    fr = -Nt[:, 2] > FRENTE
    for i, (x, y) in enumerate(zip(X, Y)):
        d1 = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])
        d2 = (c[:, 0] - b[:, 0]) * (y - b[:, 1]) - (c[:, 1] - b[:, 1]) * (x - b[:, 0])
        d3 = (a[:, 0] - c[:, 0]) * (y - c[:, 1]) - (a[:, 1] - c[:, 1]) * (x - c[:, 0])
        ok = (((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))) & fr
        if not ok.any():
            continue
        n = Nt[ok]; p = a[ok]
        z = p[:, 2] - (n[:, 0] * (x - p[:, 0]) + n[:, 1] * (y - p[:, 1])) / n[:, 2]
        if z_cerca is not None:
            z = z[(z > z_cerca - hondo) & (z < z_cerca + hondo)]
            if not len(z):
                continue
        Z[i] = z.min()
    return Z


def labio(V, F, G, nl, y_min=None):
    """(Rev 2.15.36, "el frente del capo") el labio de delante de una pieza cuya cara de arriba ya es la rejilla G
    (nx, nz, 3; G[:, 0] la fila de delante): por cada columna, de la fila de delante de la rejilla hacia abajo por la
    cara de delante del kit sin reducir (rectas horizontales contra los triangulos que miran adelante), hasta el canto
    de abajo del labio (biseccion). Devuelve la rejilla entera (nx, nl + nz, 3): las nl filas del labio (de abajo
    arriba) y luego G, con la fila de delante de G compartida (sin junta entre la cara de arriba y el labio)"""
    T = V[F]
    Nt = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); Nt /= np.maximum(np.linalg.norm(Nt, axis=1), 1e-30)[:, None]
    lo = V[:, 1].min() - .005 if y_min is None else y_min
    L = np.zeros((G.shape[0], nl, 3))
    for i in range(G.shape[0]):
        x, y0, z0 = G[i, 0]
        a, b = y0 - .002, lo                    # biseccion: a con cara de delante, b sin ella
        if np.isnan(_frentes(T, Nt, [x], [a], z0)[0]):
            return None
        for _ in range(22):
            m = (a + b) / 2
            if np.isnan(_frentes(T, Nt, [x], [m], z0)[0]):
                b = m
            else:
                a = m
        ys = np.linspace(y0, a + DENTRO * .5, nl + 1)[1:]
        zs = _frentes(T, Nt, np.full(nl, x), ys, z0)
        if np.isnan(zs).any():
            ok = ~np.isnan(zs)
            if not ok.any():
                return None
            zs = np.interp(ys, ys[ok][::-1], zs[ok][::-1])
        L[i, :, 0], L[i, :, 1], L[i, :, 2] = x, ys, zs
    return np.concatenate((L[:, ::-1], G), axis=1)


def normales_superficie(G, arriba_desde=0, simetria=False):
    """normal de cada punto de una rejilla cualquiera (la del capo con su labio: no es un campo de alturas) por el producto
    de sus tangentes; hacia fuera: la cara de arriba (filas desde arriba_desde) mirando arriba"""
    N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    if N[:, arriba_desde:, 1].sum() < 0:
        N = -N
    if simetria:
        N[0, :, 0] = 0.0
    return (N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)).reshape(-1, 3)


def malla_orientada(G, N):
    """(P, Fn) de la rejilla con cada triangulo del lado de las normales N de sus vertices (diagonal mas corta)"""
    n1, n2 = G.shape[:2]
    P = G.reshape(-1, 3).copy()
    F = []
    for i in range(n1 - 1):
        for j in range(n2 - 1):
            a, b, c, d = i * n2 + j, i * n2 + j + 1, (i + 1) * n2 + j + 1, (i + 1) * n2 + j
            if np.linalg.norm(P[a] - P[c]) <= np.linalg.norm(P[b] - P[d]):
                F += [(a, b, c), (a, c, d)]
            else:
                F += [(a, b, d), (b, c, d)]
    F = np.array(F)
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    al = (n * N[F].sum(1)).sum(1) < 0
    F[al] = F[al][:, ::-1]
    # sin triangulos sin area (dos puntos del canto en el mismo sitio)
    a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
    return P, F[a > 1e-10]


def quita_cubiertos(P, Fn, G, x_lado, margen=.012, lado_x=None):
    """los triangulos de la pieza reducida que tapa la rejilla con su labio: su centro cae en el dominio de la rejilla
    (en x hasta x_lado; en z de la fila mas adelantada a la de detras) y por encima del canto de abajo del labio,
    miren a donde miren (las paredes de los relieves del kit tambien: eran las esquirlas). Los cantos de los lados (x
    mas alla de x_lado) se quedan"""
    c = P[Fn].mean(1)
    zf = G[:, :, 2].min() - margen
    zb = np.interp(c[:, 0], G[:, -1, 0], G[:, -1, 2]) + margen
    yb = G[:, 0, 1].min() - margen
    dentro = (c[:, 0] <= x_lado) & (c[:, 2] >= zf) & (c[:, 2] <= zb) & (c[:, 1] >= yb)
    if lado_x is not None:
        dentro &= c[:, 0] >= lado_x
    return Fn[~dentro]


def quita_labio(P, Fn, L, margen=.012):
    """los triangulos de la pieza reducida que miran adelante y caen delante de la rejilla del labio L (nx, k, 3: sus
    filas de abajo arriba): en x entre sus columnas, en y entre su canto de abajo y su fila de arriba, en z cerca"""
    n = np.cross(P[Fn[:, 1]] - P[Fn[:, 0]], P[Fn[:, 2]] - P[Fn[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    c = P[Fn].mean(1)
    x0, x1 = L[:, :, 0].min(), L[:, :, 0].max()
    y0, y1 = L[:, :, 1].min(), L[:, :, 1].max()
    z0, z1 = L[:, :, 2].min(), L[:, :, 2].max()
    dentro = ((c[:, 0] >= x0 - margen) & (c[:, 0] <= x1 + margen) & (c[:, 1] >= y0 - margen) & (c[:, 1] <= y1 + margen) &
              (c[:, 2] >= z0 - 2 * margen) & (c[:, 2] <= z1 + 2 * margen) & (-n[:, 2] > FRENTE))
    return Fn[~dentro]
