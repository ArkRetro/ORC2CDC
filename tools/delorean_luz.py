"""(ronda 7) Oclusión ambiental horneada en los colores de vértice del DeLorean, como la luz horneada de los Ferrari.

Los Ferrari del juego llevan la luz en los colores de vértice (en el F430, COCHE05.DAT: de 185 a 249 de 255, mediana 217,
en lo que no es pintura; lo oscuro de verdad va en las texturas) y, en la pintura, el color especular (el que
multiplica el reflejo) oscurecido en los huecos (el 5 % por debajo de 52). Aquí se calcula de verdad: el coche entero (chapa, equipo,
ruedas en su sitio, interior) en una rejilla de vóxeles de 2,5 cm más el suelo, y por cada vértice un abanico de rayos
por su hemisferio (coseno). Más oscuro en los pasos de rueda, bajo el hombro, en los bajos, en las juntas y bajo el
equipo de la cubierta; arriba, a cielo abierto, casi 1.
"""
import numpy as np

CELDA = .025
RAYOS = 160            # (ronda 9: con 40 el horneado salía a manchas en los paneles lisos)
ALCANCE = .70
MINIMO = .22            # el factor más oscuro en la pintura (el especular del F430: el 5 % por debajo de 52 / 255)
MINIMO_COLOR = .70      # y en lo demás (sus colores de vértice no bajan de 185 / 255 = 0,73)


def _direcciones(n):
    i = np.arange(n) + .5
    phi = np.arccos(1 - 2 * i / n)
    th = np.pi * (1 + 5 ** .5) * i
    return np.column_stack((np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)))


def _puntos(mallas, pz):
    """las posiciones (con el pivote de su pieza) de las tiras de cada malla"""
    for m in mallas:
        v = m['v']
        P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
        p = m['nodo'] >> 8
        if 0 < p < 12:
            P = P + pz[p, :3]
        yield m, P


def _rejilla(mallas, pz):
    """vóxeles ocupados por las caras de todas las mallas opacas (listas 0 y 1)"""
    tris = []
    for m, P in _puntos(mallas, pz):
        if m['lista'] == 2 or len(P) < 3:
            continue
        tris.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
    T = np.concatenate(tris)
    lo = T.reshape(-1, 3).min(0) - .3
    hi = T.reshape(-1, 3).max(0) + .3
    dims = np.ceil((hi - lo) / CELDA).astype(int) + 1
    occ = np.zeros(dims, bool)
    # Muestras de cada cara a menos de media celda (u, v en una rejilla triangular).
    lados = np.maximum(np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 0], axis=1))
    for k in np.unique(np.clip(np.ceil(lados / (CELDA * .5)).astype(int), 1, 80)):
        sel = T[np.clip(np.ceil(lados / (CELDA * .5)).astype(int), 1, 80) == k]
        u, w = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
        ok = u + w <= k
        u, w = u[ok] / k, w[ok] / k
        Q = sel[:, 0, None] + (sel[:, 1] - sel[:, 0])[:, None] * u[None, :, None] + (sel[:, 2] - sel[:, 0])[:, None] * w[None, :, None]
        idx = np.floor((Q.reshape(-1, 3) - lo) / CELDA).astype(int)
        occ[idx[:, 0], idx[:, 1], idx[:, 2]] = True
    return occ, lo


def oclusion(P, N, occ, lo):
    """el factor de oclusión (0 a 1, 1 a cielo abierto) de cada punto P con normal N"""
    D = _direcciones(RAYOS)
    cos = N @ D.T                                   # (n, rayos)
    peso = np.where(cos > .25, cos, 0)              # (ronda 9: sin rayos rasantes, que chocan con los vóxeles de su propio panel)
    libre = np.ones(cos.shape)
    for s in np.arange(.065, ALCANCE, CELDA):
        Q = P[:, None, :] + N[:, None, :] * .03 + D[None] * s
        idx = np.floor((Q - lo) / CELDA).astype(int)
        dentro = np.all((idx >= 0) & (idx < occ.shape), axis=2)
        idx = np.clip(idx, 0, np.array(occ.shape) - 1)
        golpe = dentro & occ[idx[..., 0], idx[..., 1], idx[..., 2]]
        libre = np.where(golpe, 0., libre)
        libre = np.where(Q[..., 1] < 0, np.minimum(libre, .5), libre)   # el suelo, a medias (el coche también vuela)
    tot = peso.sum(1)
    return np.where(tot > 0, (peso * libre).sum(1) / np.maximum(tot, 1e-9), 1.)


def _normales_tira(P, centro):
    """normal de vértice de una tira sin normales guardadas: media de sus caras, hacia fuera del eje del coche"""
    N = np.zeros_like(P)
    for i in range(len(P) - 2):
        n = np.cross(P[i + 1] - P[i], P[i + 2] - P[i])
        N[i:i + 3] += n if i % 2 == 0 else -n
    fuera = P - np.column_stack((np.zeros(len(P)), np.full(len(P), centro[1]), np.clip(P[:, 2], -1.6, 1.4)))
    s = np.sign(np.sum(N * fuera, axis=1))
    N *= np.where(s == 0, 1, s)[:, None]
    l = np.linalg.norm(N, axis=1, keepdims=True)
    return np.where(l > 1e-9, N / np.maximum(l, 1e-9), [0, 1, 0])


def hornea(model, pz, aditivas, dentro=None):
    """multiplica por la oclusión los colores de vértice de la pieza 0 (pintura: el especular y la luz de CEX2; lo demás:
    el color). Fuera: las ruedas (giran), el habitáculo, lo translúcido, lo aditivo y lo animado (KIT1)."""
    occ, lo = _rejilla(model.mallas, pz)
    for m, P in _puntos(model.mallas, pz):
        if (m['nodo'] >> 8) != 0 or m['lista'] == 2 or m['kit'] is not None or m['tex'] in aditivas or len(P) < 3:
            continue
        if m['esp'] is not None and m['vd'] is not None:
            vd = np.asarray(m['vd'], np.uint32)
            N = -np.column_stack([((vd >> s) & 255).astype(np.uint8).view(np.int8) for s in (0, 8, 16)]) / 127.
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        else:
            vd, N = None, _normales_tira(P, (0, .55, 0))
        ao = oclusion(P, N, occ, lo)
        if vd is not None:
            # (ronda 9) La pintura, como la del F430 medido (COCHE05.DAT: luz de 180 a 253 con desviación 6-7 en los paneles
            # lisos y especular blanco salvo en los huecos): a cielo abierto no se toca; la luz baja como mucho a 0,82 y
            # el especular solo se oscurece en los huecos de verdad. Antes (f = 0,22 + 0,78 ao en las dos cosas) los
            # paneles lisos salían a manchas: luz de 127 a 241 y especular de 136 a 245 en el capó.
            g = np.clip((ao - .30) / .50, 0, 1); g = g * g * (3 - 2 * g)
            f_luz = .82 + .18 * g
            f = MINIMO + (1 - MINIMO) * np.clip(ao / .30, 0, 1)
        else:
            f = MINIMO_COLOR + (1 - MINIMO_COLOR) * ao
            # (ronda 12) El habitáculo es un hueco cerrado: la oclusión lo dejaba casi negro y desde fuera no se veía.
            # Dentro (asientos, salpicadero, consola, túnel), como mucho un 20 % más oscuro.
            # (Ecto-1) `dentro`: la caja del habitáculo de otro coche (x, y0, y1, z0, z1); sin ella, la del DeLorean.
            x_, y0_, y1_, z0_, z1_ = dentro or (.70, .20, .95, -.90, .72)
            en = (np.abs(P[:, 0]) < x_) & (P[:, 1] > y0_) & (P[:, 1] < y1_) & (P[:, 2] > z0_) & (P[:, 2] < z1_)
            f = np.where(en, np.maximum(f, .80), f)
        c = m['v']['c'].astype(np.uint32)
        rgb = np.column_stack([(c >> s) & 255 for s in (16, 8, 0)]) * f[:, None]
        rgb = np.clip(np.rint(rgb), 0, 255).astype(np.uint32)
        m['v']['c'] = (c & 0xff000000) | (rgb[:, 0] << 16) | (rgb[:, 1] << 8) | rgb[:, 2]
        if vd is not None:
            luz = np.clip(np.rint(((vd >> 24) & 255) * f_luz), 0, 255).astype(np.uint32)
            m['vd'] = (vd & 0xffffff) | (luz << 24)
