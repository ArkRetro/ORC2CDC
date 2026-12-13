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
def rejilla_franja(V, F, nx, nz, z_fin=None, x_dentro=None, z_ini=None):
    """(Rev 2.15.35, GUIA_RENDER 5: "aletas delanteras") la cara de arriba de una pieza que no toca el plano de simetria
    (la aleta delantera de la mitad x >= 0) como rejilla de nx (a lo ancho) x nz (a lo largo) puntos: por cada fila a lo
    largo, el ancho de la cara de arriba por biseccion hacia dentro y hacia fuera desde su centro; alturas con rayos
    verticales contra el kit sin reducir, como el capo. z_ini / z_fin: la rejilla empieza / acaba ahi (lo de delante, la
    ceja del faro, y lo de detras, con su curva, se quedan como salen de reducir). Devuelve G (nx, nz, 3) o None"""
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
        xl = _borde(T, Nt, xc, xmin, 0, z) + DENTRO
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
