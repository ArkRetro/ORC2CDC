"""(ronda 6) Carrocería de superficie dura del DMC-12: pocos planos rectos definidos por puntos clave.

Sustituye a la chapa por secciones (delorean_panels) y al vóxel suavizado (delorean_shell) del STL R2, una malla de
impresión con facetas torcidas y paredes dobles. Cotas en m, en el sistema del STL ya girado (x a la derecha, y arriba,
el morro en -z), medidas en sus secciones (centroides de cara en bandas de 4 cm: el techo a 1,13 casa con el 1,140
real, sin escalar) y comprobadas con las fotos de perfil, frente, zaga y techo (solo referencia). Medio coche (x > 0) y su
espejo. Cada banda es un plano con una sola normal (un plano, un tono); las juntas son tiras oscuras finas sobre la
chapa, nunca huecos.

  costado bajo vertical a W hasta la moldura negra; costado alto inclinado hacia dentro (x = W - K (y - .545)) hasta la
  arista de cintura, recta del morro a la zaga (es un plano: la arista es una recta); estribo negro debajo;
  aletas delanteras planas con canto vivo contra el capó, que es un solo plano en cuña (.670 en el morro a .825 en la
  base de la luna, unos 6,7 grados); luna plana; techo plano con las juntas de las alas de gaviota paralelas al eje;
  contrafuerte trasero plano del techo a la zaga, que es vertical; pasos de rueda circulares concéntricos a los ejes
  con su labio plano.
"""
import numpy as np
import conv_stl_coche as native

W = .910                    # semiancho del costado bajo (vertical) en el tramo recto
K = .450                    # inclinación del costado alto: de W en la moldura a ~.82 en la cintura
EJES = ((-1.425, .330, .350), (1.080, .330, .365))   # (ronda 7: el arco delantero bajo la arista)   # z del eje, y del centro, radio del paso de rueda
Z_MORRO, Z_COLA = -2.300, 2.000       # los extremos de los costados (la cara del morro y la zaga van aparte)
Z_CAPO = -2.255                       # borde delantero del capó
Z_LUNA, Z_C = -.800, .620             # base de la luna y montante C (la zona del habitáculo)
Y_ESTRIBO, Y_BAJO, Y_MOLD0, Y_MOLD1 = .170, .220, .515, .545   # (6b: acero hasta .22; moldura de 3 cm)
X_ALFEIZAR, Y_ALFEIZAR = .800, .800   # la base de las ventanillas (delorean_exterior.side_glass)
LUNA = ((.725, .818, -.800), (.530, 1.100, -.130))   # (ronda 9: medida en la silueta del STL)   # la luna: medio ancho, y, z abajo y arriba (un plano)
TECHO_Y, TECHO_X, TECHO_Z = 1.130, .548, (-.133, .585)
ACERO_ESP = 0xffffffff      # el especular de la pintura (el de los Ferrari del juego: blanco)
NEGRO, JUNTA = 34, 22


def estribo(z):
    """(ronda 8) el canto de abajo del costado, medido en el STL: 0,13 entre los ejes, 0,17 delante y detrás de las
    ruedas y subiendo en los voladizos (0,34 en el morro, 0,44 en la zaga)"""
    return np.interp(z, [Z_MORRO, -2.16, -2.08, -1.80, -1.05, .70, 1.48, 1.70, 1.84, 1.92, Z_COLA],
                     [.350, .340, .175, .175, .130, .135, .170, .175, .260, .360, .440])


_PLANTA = None              # (ronda 8) la planta medida en el STL: (z, semiancho)


def planta(z):
    """semiancho del costado bajo: recto entre los chaflanes del morro y de la zaga; (ronda 8) con el STL, la medida"""
    if _PLANTA is not None:
        return np.interp(z, *_PLANTA)
    return np.interp(z, [Z_MORRO, -1.95, 1.80, Z_COLA], [.840, W, W, .860])


def mide_planta_lofting(lof):
    """(ronda 8b) la planta: el semiancho de la chapa suave a la altura de la moldura"""
    global _PLANTA
    zs = np.arange(Z_MORRO, Z_COLA + 1e-6, .05)
    w = lof.costado(np.full(len(zs), (Y_MOLD0 + Y_MOLD1) / 2), zs)
    ok = np.isfinite(w) & (w > .70)
    _PLANTA = (zs[ok], w[ok])


def mide_planta(mapas):
    """(ronda 8) el semiancho del costado a la altura de la moldura (0,40-0,52) en la superficie limpia, cada 5 cm;
    en los pasos de rueda (donde el mapa ve el fondo del paso) interpolado entre sus bordes y suavizado"""
    global _PLANTA
    zs = np.arange(Z_MORRO, Z_COLA + 1e-6, .05)
    ys = np.arange(.40, .521, .02)
    U = np.array([(y, z) for z in zs for y in ys])
    h = mapas.costado.altura(U).reshape(len(zs), len(ys))
    w = np.nanmax(np.where(np.isfinite(h), h, -1), axis=1)
    malo = (w < .74) | ((arco(zs) > .40))
    w[malo] = np.interp(zs[malo], zs[~malo], w[~malo])
    w = np.convolve(np.pad(w, 2, mode='edge'), np.ones(5) / 5, mode='valid')
    _PLANTA = (zs, w)


def cintura(z):
    """la y de la arista de cintura: una recta del morro a la zaga (la cuña)"""
    return np.interp(z, [Z_MORRO, Z_COLA], [.655, .790])


def arista(z):
    """el punto (x, y) de la arista de cintura"""
    y = cintura(z)
    return planta(z) - K * (y - Y_MOLD1), y


def capo(z):
    """la y del capó (un plano en cuña) y el x de su canto contra las aletas (recto, casi constante)"""
    return np.interp(z, [Z_CAPO, Z_LUNA], [.670, .818]), np.interp(z, [Z_CAPO, Z_LUNA], [.800, LUNA[0][0]])


BISEL = 0.0                 # (ronda 8: sin bisel; el canto lo da la superficie del STL. En la ronda 7, 1,5 cm)
SUAVE = 45.0                # ángulo de arista (grados) del suavizado de las normales, como en los Ferrari


def arista_bajo(z):
    """el borde de abajo del bisel del hombro: 1,5 cm por debajo de la arista, en el costado inclinado"""
    x, y = arista(z)
    d = np.array([K, -1.0]) / np.hypot(K, 1.0)
    return x + BISEL * d[0], y + BISEL * d[1]


def arista_arriba(z):
    """el borde de arriba del bisel: 1,5 cm hacia dentro y arriba, ya en la aleta, el alféizar o el contrafuerte"""
    x, y = arista(z)
    return x - BISEL * .85, y + BISEL * .55


def costado_x(y, z):
    """la x del costado en (y, z): vertical hasta la moldura, inclinado por encima"""
    return planta(z) - K * np.maximum(np.asarray(y, float) - Y_MOLD1, 0)


def arco(z):
    """la y del borde del paso de rueda en z (o 0 lejos de las ruedas)"""
    y = np.zeros_like(np.asarray(z, float))
    for z0, y0, r in EJES:
        d = np.abs(z - z0)
        y = np.where(d < r, np.maximum(y, y0 + np.sqrt(np.maximum(r * r - d * d, 0))), y)
    return y


def estaciones(ratio, z0=Z_MORRO, z1=Z_COLA):
    """las z de las secciones: los quiebros de la planta y de los colores y los puntos de los arcos"""
    n = 13                          # (ronda 10: también 13 en el ligero; con 9, las cuerdas del arco dejaban asomar la rueda)
    z = [Z_MORRO, -2.16, -2.08, -1.95, -1.86, Z_LUNA, Z_C, 1.52, 1.70, 1.80, 1.84, 1.92, Z_COLA]
    for e, _, r in EJES:
        z += list(e - r * np.cos(np.linspace(0, np.pi, n)))
    z = np.unique(np.round(z, 4))
    return z[(z >= z0 - 1e-6) & (z <= z1 + 1e-6)]


def _normal(P, fuera):
    """la normal de un plano por sus puntos (Newell), hacia el lado de `fuera`"""
    P = np.asarray(P, float)
    Q = np.roll(P, -1, axis=0)
    n = np.array([np.sum((P[:, 1] - Q[:, 1]) * (P[:, 2] + Q[:, 2])),
                  np.sum((P[:, 2] - Q[:, 2]) * (P[:, 0] + Q[:, 0])),
                  np.sum((P[:, 0] - Q[:, 0]) * (P[:, 1] + Q[:, 1]))])
    l = np.linalg.norm(n)
    if l < 1e-12:
        return np.asarray(fuera, float) / np.linalg.norm(fuera)
    n /= l
    return n if n @ fuera >= 0 else -n


class Chapa:
    """las tiras de la carrocería. (ronda 8) Se guardan todas y al cerrar: se subdividen en una rejilla regular, se
    ajustan a la superficie limpia del STL (delorean_mapas: por el eje de la normal, con las posiciones compartidas
    soldadas), y se emiten: el acero con las normales de la superficie (las de la nube, o las de la jaula donde la arista
    es viva), lo demás con su color por la luz. Guarda los triángulos (para las sombras y el fantasma)."""
    def __init__(self, model, mapa, ratio=1.0, mapas=None):
        self.model, self.mapa, self.mapas, self.tri, self.cola = model, mapa, mapas, [], []
        self.paso = (.19, .15) if ratio == 1 else (.32, .26)      # lado de la rejilla: a lo largo y a lo ancho (m)
        self.error = None
        self.horneado = False       # (ronda 10) el rótulo de la zaga sale horneado del STL (conv_delorean.zaga_horneada)

    def tira(self, puntos, tipo, fuera, tono=None, fija=False):
        P = np.asarray(puntos, float).reshape(-1, 3)
        if len(P) >= 3:
            self.cola.append((P, tipo, np.asarray(fuera, float), tono, fija))

    def cuad(self, a, b, c, d, tipo, fuera, tono=None, fija=False):
        """un cuadrilátero a b c d (en orden de contorno)"""
        self.tira([a, b, d, c], tipo, fuera, tono, fija)

    def banda(self, fila0, fila1, tipo, fuera, tono=None, fija=False):
        """la banda entre dos filas de puntos (misma longitud): una tira en zigzag"""
        P = np.stack((np.asarray(fila0, float), np.asarray(fila1, float)), axis=1).reshape(-1, 3)
        self.tira(P, tipo, fuera, tono, fija)

    def _rejilla(self, P, tipo='acero'):
        """una tira en zigzag (dos filas) partida en una rejilla de filas; devuelve la lista de filas (cada una (m, 3))"""
        if len(P) < 4 or len(P) % 2:
            return None
        A, B = P[0::2], P[1::2]
        la, lb = self.paso
        filas_a, filas_b = [A[0]], [B[0]]
        a_lo_largo = np.all(np.abs(np.diff(A[:, 2])) >= .5 * np.linalg.norm(np.diff(A, axis=0), axis=1) - 1e-9)
        for k in range(1, len(A)):
            # Las tiras a lo largo del coche (costados, aletas, capó) se parten por la z de sus estaciones, igual en todas:
            # las filas que comparten dos tiras quedan con los mismos vértices (sin juntas en T).
            if a_lo_largo:
                n = int(max(1, np.ceil(abs(A[k, 2] - A[k - 1, 2]) / la - 1e-9)))
            else:
                n = int(max(1, np.ceil(max(np.linalg.norm(A[k] - A[k - 1]), np.linalg.norm(B[k] - B[k - 1])) / la)))
            for t in np.arange(1, n + 1) / n:
                filas_a.append(A[k - 1] + (A[k] - A[k - 1]) * t)
                filas_b.append(B[k - 1] + (B[k] - B[k - 1]) * t)
        A, B = np.array(filas_a), np.array(filas_b)
        if tipo != 'acero':                     # (lo negro y las juntas: menos filas a lo ancho; a lo largo, las mismas)
            lb = max(lb, .30) if tipo != 'suelo' else 9.0
        m = int(max(1, np.ceil(np.max(np.linalg.norm(B - A, axis=1)) / lb)))
        return [A + (B - A) * (j / m) for j in range(m + 1)]

    def cierra(self):
        # 1. La rejilla: cada tira, en filas.
        piezas = []
        for P, tipo, fuera, tono, fija in self.cola:
            filas = self._rejilla(P, tipo) if self.mapas is not None and fija != 3 else None   # (3: por dentro, sin rejilla)
            piezas.append([P, tipo, fuera, tono, fija, filas])
        # 2. El ajuste: posiciones soldadas (al mm), normal media de las tiras que las tocan, al mapa de su eje.
        if self.mapas is not None:
            clave, normales, posiciones = {}, [], []
            for p in piezas:
                P, tipo, fuera, tono, fija, filas = p
                if fija:
                    continue
                pts = np.concatenate(filas) if filas is not None else P
                n = _normal(np.concatenate((P[0::2], P[1::2][::-1])), fuera)
                for q in pts:
                    k = tuple(np.round(q, 3))
                    if k not in clave:
                        clave[k] = len(posiciones)
                        posiciones.append(q)
                        normales.append(np.zeros(3))
                    normales[clave[k]] += n
            Pq = np.array(posiciones)
            ejes = [set() for _ in posiciones]
            for p in piezas:
                P, tipo, fuera, tono, fija, filas = p[:6]
                if fija:
                    continue
                n = _normal(np.concatenate((P[0::2], P[1::2][::-1])), fuera)
                a = int(np.argmax(np.abs(n)))
                e = 'x' if a == 0 else ('y' if n[1] > 0 else None) if a == 1 else ('-z' if n[2] < 0 else '+z')
                if e is None:
                    continue
                for q in (np.concatenate(filas) if filas is not None else P):
                    ejes[clave[tuple(np.round(q, 3))]].add(e)
            # (ronda 8b) A las superficies suaves ajustadas (delorean_lofting): por el eje de cada tira que toca la
            # posición; en las aristas, por turnos en las dos.
            Q, hecho = self.mapas.evalua(Pq, ejes)
            self.ajuste = (Pq, ejes, hecho, np.linalg.norm(Q - Pq, axis=1))
            vec = [set() for _ in range(len(Pq))]
            for p in piezas:
                if p[4]:
                    continue
                filas = p[5] if p[5] is not None else [p[0][0::2], p[0][1::2]]
                ids = [[clave[tuple(np.round(q, 3))] for q in fila] for fila in filas]
                for f0, f1 in zip(ids, ids[1:]):
                    for k in range(min(len(f0), len(f1))):
                        for a_, b_ in ((f0[k], f1[k]), (f0[k], f0[k + 1] if k + 1 < len(f0) else f0[k]),
                                       (f1[k], f1[k + 1] if k + 1 < len(f1) else f1[k])):
                            if a_ != b_:
                                vec[a_].add(b_); vec[b_].add(a_)
            # Los que no tocan ninguna superficie (marcos, alféizar, bordes) siguen a sus vecinos: sin escalones.
            D = np.where(hecho[:, None], Q - Pq, 0.0)
            libre = ~hecho
            for it in range(40):
                media = np.array([D[list(v)].mean(0) if v else D[i] for i, v in enumerate(vec)])
                D = np.where(libre[:, None], media, D)
            Q = Pq + D
            # (ronda 9) El campo de desplazamiento de la chapa (media ponderada de los 6 vértices ajustados más cercanos, a
            # menos de 12 cm): lo siguen los marcos de los cristales, los montantes y los propios cristales, sin rendijas.
            from scipy.spatial import cKDTree
            arbol, Dq = cKDTree(Pq), Q - Pq
            def campo(P):
                P = np.asarray(P, float).reshape(-1, 3)
                d, i = arbol.query(P, k=6, distance_upper_bound=.12)
                ok = np.isfinite(d)
                w = np.where(ok, 1.0 / np.maximum(d, .005), 0.0)
                i = np.where(ok, i, 0)
                tot = w.sum(1, keepdims=True)
                return np.where(tot > 0, (w[..., None] * Dq[i]).sum(1) / np.maximum(tot, 1e-12), 0.0)
            self.campo = campo
            for p in piezas:
                if p[4] == 2:                   # (siguen el campo)
                    p[0] = p[0] + campo(p[0])
                    continue
                if p[4]:                        # (las fijas siguen a las ajustadas en los vértices que comparten)
                    p[0] = np.array([Q[clave[tuple(np.round(q, 3))]] if tuple(np.round(q, 3)) in clave else q for q in p[0]])
                    continue
                if p[5] is not None:
                    p[5] = [np.array([Q[clave[tuple(np.round(q, 3))]] for q in fila]) for fila in p[5]]
                else:
                    p[0] = np.array([Q[clave[tuple(np.round(q, 3))]] for q in p[0]])
            # Normales analíticas (gradiente de la superficie) donde la posición es de una sola superficie.
            self._superficie = {}
            for e in ('x', 'y', '-z', '+z'):
                s_ = np.array([hecho[i] and ejes[i] == {e} for i in range(len(Q))])
                if s_.any():
                    nn = self.mapas.normal(Q[s_], e)
                    for i, m in zip(np.flatnonzero(s_), nn):
                        if np.all(np.isfinite(m)):
                            self._superficie[tuple(np.round(Q[i], 3))] = m
        else:
            self._superficie = {}
        # 3. Las tiras definitivas (una por banda de la rejilla) y su emisión.
        tiras = []
        for p in piezas:
            P, tipo, fuera, tono, fija, filas = p[:6]
            if filas is None:
                tiras.append((P, tipo, fuera, tono))
            else:
                for f0, f1 in zip(filas, filas[1:]):
                    tiras.append((np.stack((f0, f1), axis=1).reshape(-1, 3), tipo, fuera, tono))
        acero = []
        for P, tipo, fuera, tono in tiras:
            self.tri.extend(P[i:i + 3] for i in range(len(P) - 2))
            if tipo == 'acero':
                acero.append((P, _normal(np.concatenate((P[0::2], P[1::2][::-1])), fuera)))
            else:
                self._color(P, tipo, fuera, tono)
        self._acero(acero)
        self.cola = []

    def _color(self, P, tipo, fuera, tono):
        n = _normal(np.concatenate((P[0::2], P[1::2][::-1])), fuera)
        luz = np.clip(.62 + .38 * (n @ native.LUZ), .35, 1.)
        if tipo in ('ambar', 'mate', 'rojo'):     # (de frente al morro la luz casi no llega: que no salgan negros)
            luz = .78 + .22 * abs(n @ native.LUZ)
        if tipo in ('ambar', 'rojo'):             # (intermitentes y catadióptricos: un color, sin textura)
            rgb = (230, 140, 30) if tipo == 'ambar' else (170, 20, 16)
            c = 0xff000000 | int(rgb[0] * luz) << 16 | int(rgb[1] * luz) << 8 | int(rgb[2] * luz)
        else:
            base = {'negro': NEGRO, 'junta': JUNTA, 'suelo': 16}.get(tipo, NEGRO) if tono is None else tono
            g = int(round(base * luz))
            c = 0xff000000 | g << 16 | min(255, g + 6) << 8 | min(255, g + 10) if tipo == 'mate' else 0xff000000 | g * 0x010101
        for a in range(0, len(P) - 2, 254):
            self.model.malla(0, -1, P[a:a + 256], c)

    def _acero(self, acero):
        """el acero: la normal de la superficie del STL (la del mapa) donde no se aparta más de SUAVE grados de la cara
        de la jaula; si no, la media por área de las caras de la jaula a menos de SUAVE grados (arista viva)."""
        caras = {}
        tri_n = []
        for P, n in acero:
            ns = []
            for i in range(len(P) - 2):
                a, b, c = P[i:i + 3]
                m = np.cross(b - a, c - a)
                area = np.linalg.norm(m) / 2
                if area < 1e-9:
                    ns.append(None)
                    continue
                m = m / (2 * area)
                if m @ n < 0:
                    m = -m
                ns.append(m)
                for q in (a, b, c):
                    caras.setdefault(tuple(np.round(q, 3)), []).append((m, area))
            tri_n.append(ns)
        lim = np.cos(np.radians(SUAVE))
        for (P, n), ns in zip(acero, tri_n):
            N = []
            for i, q in enumerate(P):
                propias = [ns[j] for j in range(max(0, i - 2), min(len(ns), i + 1)) if ns[j] is not None]
                ref = np.mean(propias, axis=0) if propias else n
                ref = ref / np.linalg.norm(ref)
                sup = self._superficie.get(tuple(np.round(q, 3)))
                if sup is not None and np.all(np.isfinite(sup)) and sup @ ref >= lim:
                    N.append(sup)
                    continue
                acc = sum((m * area for m, area in caras.get(tuple(np.round(q, 3)), []) if m @ ref >= lim), np.zeros(3))
                N.append(acc / np.linalg.norm(acc) if np.linalg.norm(acc) > 1e-9 else ref)
            N = np.array(N)
            for a in range(0, len(P) - 2, 254):
                self.model.malla(0, self.mapa, P[a:a + 256], self._especular(P[a:a + 256], N[a:a + 256]), esp=(2, 0, 0),
                                 N=N[a:a + 256])

    def _especular(self, P, N):
        """el especular horneado por vértice: en los costados, algo más claro arriba junto al hombro y más oscuro hacia
        la moldura y el estribo; arriba, casi entero. Rango moderado; la oclusión se aplica después (delorean_luz)."""
        lado = np.abs(N[:, 1]) < .6
        f = np.where(lado, .82 + .15 * np.clip((P[:, 1] - .20) / .58, 0, 1), .96)
        # (ronda 14, referencia del usuario: "fijate en el capo") el capo, acero cepillado mas oscuro que los costados:
        # menos especular (menos reflejo del cielo) en sus vertices
        capo_ = ~lado & (P[:, 2] < Z_LUNA + .01) & (P[:, 2] > Z_CAPO - .01) & (np.abs(P[:, 0]) < .815) & (P[:, 1] > .6)
        f = np.where(capo_, .74, f)
        g = np.clip(np.rint(255 * f), 0, 255).astype(np.uint32)
        return 0xff000000 | g * 0x010101

    def malla(self):
        """(V, F) de todo lo emitido"""
        T = np.array(self.tri).reshape(-1, 3)
        return T, np.arange(len(T)).reshape(-1, 3)


def _e(P, lado):
    P = np.array(P, float)
    P[..., 0] *= lado
    return P


def costados(ch, ratio):
    """estribo, chapa baja, moldura y chapa alta del morro a la zaga, recortados por los pasos de rueda, y por encima de
    la arista: la aleta delantera, el alféizar de las puertas y el arranque del contrafuerte trasero"""
    z = estaciones(ratio)
    w = planta(z)
    xa, ya = arista(z)
    yr = arco(z)
    ye = estribo(z)
    filas = [np.column_stack((w - .045, np.maximum(ye, yr), z)),
             np.column_stack((w, np.maximum(np.minimum(ye + .05, Y_MOLD0 - .02), yr), z)),
             np.column_stack((w, np.maximum(Y_MOLD0, yr), z)),
             np.column_stack((w, np.maximum(Y_MOLD1, yr), z)),
             np.column_stack((*arista_bajo(z), z))]
    # Por encima de la moldura el arco recorta el plano inclinado: sus puntos siguen en ese plano.
    filas[3][:, 0] = np.minimum(filas[3][:, 0], costado_x(filas[3][:, 1], z))
    bisel = np.column_stack((*arista_arriba(z), z))
    # Cortes: los quiebros de la planta (cada tramo, un plano) y el negro de los paragolpes que envuelven las esquinas.
    cortes = [Z_MORRO, -1.95, -1.86, 1.52, 1.80, Z_COLA]
    for lado in (-1, 1):
        for banda in range(4):
            for a, b in zip(cortes, cortes[1:]):
                sel = (z >= a - 1e-6) & (z <= b + 1e-6)
                negro = banda in (0, 2)          # (6b: solo el estribo y la moldura)
                ch.banda(_e(filas[banda][sel], lado), _e(filas[banda + 1][sel], lado), 'negro' if negro else 'acero',
                         (lado, .25 if banda < 3 else 1, 0))
            if BISEL > 0 and a < Z_COLA - 1e-6:   # el bisel del hombro (de la fila 4 a la de arriba)
                ch.banda(_e(filas[4][sel], lado), _e(bisel[sel], lado), 'bisel', (lado, 1.2, 0))
        # Por encima de la arista. Delante: la aleta plana hasta el canto del capó.
        for a, b in ((Z_CAPO, -1.95), (-1.95, Z_LUNA)):
            zz = estaciones(ratio, a, b)
            if zz[0] > a + 1e-6:
                zz = np.r_[a, zz]
            xa, ya = arista_arriba(zz)
            yc, xc = capo(zz)
            ch.banda(_e(np.column_stack((xa, ya, zz)), lado), _e(np.column_stack((xc, yc, zz)), lado), 'acero', (lado * .3, 1, 0))
        # En las puertas: el alféizar (de la arista a la base de las ventanillas).
        zz = np.array([Z_LUNA, Z_C])
        xa, ya = arista_arriba(zz)
        ch.banda(_e(np.column_stack((xa, ya, zz)), lado), _e([(X_ALFEIZAR, Y_ALFEIZAR, Z_LUNA), (X_ALFEIZAR, Y_ALFEIZAR + .006, Z_C)], lado),
                 'acero', (lado, 1, 0), fija=True)
        # El pie del montante A: el triángulo entre la aleta, el alféizar y la base de la luna.
        xa, ya = arista_arriba(Z_LUNA)
        ch.tira(_e([(xa, ya, Z_LUNA), (X_ALFEIZAR, Y_ALFEIZAR, Z_LUNA), (LUNA[0][0], LUNA[0][1], Z_LUNA)], lado), 'acero', (lado, 1, -1),
                fija=True)
    return filas


def arcos(ch, ratio):
    """el labio plano de cada paso de rueda (a ras del costado) y el pase de rueda oscuro hacia dentro"""
    n = 13                          # (ronda 10: como en estaciones)
    for z0, y0, r in EJES:
        t = np.linspace(0, np.pi, n)
        zz = z0 - r * np.cos(t)
        w = planta(zz)
        yb, yl = y0 + r * np.sin(t), y0 + (r + .028) * np.sin(t)
        zl = z0 - (r + .028) * np.cos(t)
        borde = np.column_stack((costado_x(yb, zz) + .001, yb, zz))
        labio = np.column_stack((costado_x(yl, zl) + .010, yl, zl))
        dentro = np.column_stack((w - .16, y0 + (r + .01) * np.sin(t), z0 - (r + .01) * np.cos(t)))
        alto = np.flatnonzero(yb > Y_MOLD1)
        tramos = [(0, alto[0]), (alto[0], alto[-1]), (alto[-1], n - 1)] if len(alto) else [(0, n - 1)]
        for lado in (-1, 1):
            for a, b in tramos:             # (el labio sigue al costado: vertical abajo, inclinado arriba)
                ch.banda(_e(borde[a:b + 1], lado), _e(labio[a:b + 1], lado), 'acero', (lado, .2, 0))
            ch.banda(_e(borde, lado), _e(dentro, lado), 'negro', (0, -1, 0), tono=20, fija=True)
            # (ronda 8) El paso de rueda cerrado por dentro: la pared interior (media luna hasta la altura del eje).
            fondo = np.column_stack((dentro[:, 0], np.full(n, y0), dentro[:, 2]))
            ch.banda(_e(dentro, lado), _e(fondo, lado), 'negro', (-lado, 0, 0), tono=14, fija=True)


def mazo(ch, ratio):
    """el mazo de cables del equipo por el costado: sobre el arco delantero, por el estribo y hacia la cubierta"""
    n = 13 if ratio == 1 else 9
    front, _, r = EJES[0]
    for lado in (-1, 1):
        ang = np.linspace(np.pi, 0, n)
        ruta = [(-2.17, .423), (-2.03, .449), (-1.86, .447)]
        ruta.extend(zip(front + (r + .032) * np.cos(ang), .33 + (r + .032) * np.sin(ang)))
        ruta.extend([(-1.01, .26), (-.90, .206), (-.66, .196), (.43, .198), (.55, .224), (.63, .352), (.68, .537)])
        rz, ry = np.array(ruta).T
        t = np.linspace(0, len(rz) - 1, 3 * len(rz) - 2)        # (ronda 10: más denso, para que siga la planta)
        rz, ry = np.interp(t, np.arange(len(rz)), rz), np.interp(t, np.arange(len(ry)), ry)
        # (ronda 10: a 4 mm de la chapa, antes 11: entre la cinta y el costado se veía el fondo desde arriba)
        rx = planta(rz) - np.where(ry > Y_MOLD1, K * (ry - Y_MOLD1), 0) + .004
        path = np.column_stack((lado * rx, ry, rz))
        tangente = np.gradient(path, axis=0)
        tangente /= np.linalg.norm(tangente, axis=1, keepdims=True)
        cruz = np.cross(tangente, [lado, 0, 0])
        cruz /= np.linalg.norm(cruz, axis=1, keepdims=True)
        # (ronda 7) Una cinta oscura fina pegada a la chapa (antes un tubo gordo): el cableado de la foto 05.
        P = np.stack((path + .007 * cruz, path - .007 * cruz), axis=1).reshape(-1, 3)
        ch.model.malla(0, -1, P, 0xff2c2630)


def frontal(ch):
    """capó plano, cara del morro (la calandra y los faros: delorean_exterior.calandra), paragolpes negro vertical y
    faldón. Devuelve la cara: [abajo izq, abajo der, arriba der, arriba izq]"""
    y0, x0 = capo(Z_CAPO)
    y1, x1 = capo(Z_LUNA)
    ch.cuad((-x0, y0, Z_CAPO), (x0, y0, Z_CAPO), (x1, y1, Z_LUNA), (-x1, y1, Z_LUNA), 'acero', (0, 1, -.1))
    for lado in (-1, 1):            # el canto del capó contra la aleta: una tira fina oscura
        # (ronda 10: acaba 2 cm antes de la luna; su punta, 2 mm sobre el capó, cerraba una rendija contra el montante)
        zf = Z_LUNA - .02
        yf, xf = capo(zf)
        ch.cuad(_e((x0 - .005, y0 + .002, Z_CAPO), lado), _e((x0 + .005, y0 + .002, Z_CAPO), lado),
                _e((xf + .005, yf + .002, zf), lado), _e((xf - .005, yf + .002, zf), lado), 'junta', (0, 1, 0))
    w0 = planta(Z_MORRO)
    cara = [(-w0, .520, Z_MORRO), (w0, .520, Z_MORRO), (x0, y0, Z_CAPO), (-x0, y0, Z_CAPO)]
    ch.cuad(*cara, 'acero', (0, .4, -1))
    for lado in (-1, 1):
        # La esquina: de la arista del costado y la aleta a la cara del morro.
        xa, ya = arista_arriba(Z_MORRO)
        xb, yb = arista_arriba(Z_CAPO)
        xm, ym = arista_bajo(Z_MORRO)
        ch.tira(_e([(w0, .520, Z_MORRO), (xa, ya, Z_MORRO), (x0, y0, Z_CAPO), (xb, yb, Z_CAPO)], lado), 'acero', (lado, .3, -1))
        ch.tira(_e([(w0, Y_MOLD1, Z_MORRO), (w0, .520, Z_MORRO), (xm, ym, Z_MORRO), (xa, ya, Z_MORRO)], lado), 'acero', (lado, 0, -.2))
    # Paragolpes (6b, foto 06): plata mate algo más oscuro que la chapa, con un labio negro abajo; su vuelta a la
    # esquina hasta el costado; intermitentes ámbar en las esquinas.
    zb = Z_MORRO - .006               # (ronda 7: a ras de la cara; antes sobresalía 3 cm)
    for ya_, za, yb_, zb_, tipo, tono in ((.520, Z_MORRO, .515, zb, 'mate', 128), (.515, zb, .380, zb, 'mate', 118),
                                         (.380, zb, .345, -2.16, 'negro', 26)):
        ch.cuad((-w0 + .01, ya_, za), (w0 - .01, ya_, za), (w0 - .03, yb_, zb_), (-w0 + .03, yb_, zb_), tipo, (0, .2, -1), tono)
    for lado in (-1, 1):
        ch.cuad(_e((w0 - .01, .515, zb), lado), _e((w0, .52, Z_MORRO), lado),
                _e((w0, .38, Z_MORRO), lado), _e((w0 - .01, .38, zb), lado), 'mate', (lado, 0, -1), 118)
        ch.cuad(_e((w0 - .01, .38, zb), lado), _e((w0, .38, Z_MORRO), lado),
                _e((w0 - .045, .35, Z_MORRO), lado), _e((w0 - .045, .345, -2.16), lado), 'negro', (lado, 0, -1))
        ch.cuad(_e((w0 - .19, .455, zb - .003), lado), _e((w0 - .035, .455, zb - .003), lado),
                _e((w0 - .035, .405, zb - .003), lado), _e((w0 - .19, .405, zb - .003), lado), 'ambar', (0, 0, -1))
        ch.cuad(_e((w0 + .002, .455, zb + .004), lado), _e((w0 + .002, .455, Z_MORRO + .05), lado),
                _e((w0 + .002, .405, Z_MORRO + .05), lado), _e((w0 + .002, .405, zb + .004), lado), 'ambar', (lado, 0, 0))
    # (ronda 14) Detalle del capo: dos nervios a lo largo (tiras finas de gris mate, a 0,24 del centro), la tapa de llenado (a la
    # derecha, delante) y el canto delantero oscuro sobre la calandra; en las aletas, junto a los faros, las cajas del
    # equipo con su cable hacia el estribo.
    for xn in (-.24, .24):
        za, zb = Z_CAPO + .06, Z_LUNA - .06
        (ya, _), (yb, _) = capo(za), capo(zb)
        ch.cuad((xn - .004, ya + .002, za), (xn + .004, ya + .002, za), (xn + .004, yb + .002, zb), (xn - .004, yb + .002, zb), 'mate', (0, 1, 0), 92)
    zt = -1.70
    yt, _ = capo(zt)
    ch.cuad((.30, yt + .002, zt - .05), (.42, yt + .002, zt - .05), (.42, yt + .003, zt + .05), (.30, yt + .003, zt + .05), 'mate', (0, 1, 0), 96)
    ch.cuad((-x0, y0 + .001, Z_CAPO - .001), (x0, y0 + .001, Z_CAPO - .001), (x0, y0 - .014, Z_CAPO - .005), (-x0, y0 - .014, Z_CAPO - .005),
            'negro', (0, .3, -1), 40)
    for lado in (-1, 1):
        w = float(planta(-2.02))
        x1, x2, ya_, yb_, za, zb = w + .004, w + .045, .555, .625, -2.10, -1.96
        caja = np.array([(x1, ya_, za), (x2, ya_, za), (x2, yb_, za), (x1, yb_, za), (x1, ya_, zb), (x2, ya_, zb), (x2, yb_, zb), (x1, yb_, zb)])
        for f_, tono, fuera in (((0, 1, 2, 3), 30, (0, 0, -1)), ((1, 5, 6, 2), 44, (1, 0, 0)), ((3, 2, 6, 7), 52, (0, 1, 0)), ((4, 5, 6, 7), 36, (0, 0, 1)),
                                ((0, 1, 5, 4), 26, (0, -1, 0))):
            ch.cuad(*_e(caja[list(f_)], lado), 'negro', (lado * fuera[0], fuera[1], fuera[2]), tono)
    return cara


def cabina(ch):
    """montantes A, canto del techo sobre las ventanillas, techo plano con las juntas de las alas de gaviota, montante C
    y las juntas verticales de las puertas"""
    zt0, zt1 = TECHO_Z
    (xl0, yl0, zl0), (xl1, yl1, zl1) = LUNA
    for x0, x1 in ((-.16, .16), (.16, TECHO_X), (-TECHO_X, -.16)):
        ch.cuad((x0, TECHO_Y, zt0), (x1, TECHO_Y - (.02 if abs(x1) > .5 else 0), zt0),
                (x1, TECHO_Y - (.02 if abs(x1) > .5 else 0), zt1), (x0, TECHO_Y, zt1), 'acero', (0, 1, 0))
    # La moldura de la luna contra el techo.
    ch.cuad((-xl1, yl1, zl1), (xl1, yl1, zl1), (TECHO_X, TECHO_Y - .02, zt0), (-TECHO_X, TECHO_Y - .02, zt0), 'negro', (0, 1, -.5), 30,
            fija=True)          # (ronda 9: lo que toca un cristal se queda en su sitio; lo que comparte con la chapa la sigue)
    for lado in (-1, 1):
        ch.cuad(_e((.154, TECHO_Y + .002, zt0), lado), _e((.166, TECHO_Y + .002, zt0), lado),
                _e((.166, TECHO_Y + .002, zt1), lado), _e((.154, TECHO_Y + .002, zt1), lado), 'junta', (0, 1, 0))
        # Canto del techo sobre la ventanilla (su borde de arriba: delorean_exterior.side_glass).
        sec = [(-.08, 1.075), (.47, 1.090), (.585, 1.065)]
        borde = [(.801 - .81 * (y - .79), y, z) for z, y in sec]
        arriba = [(TECHO_X, TECHO_Y - .02, min(max(z, zt0), zt1)) for z, _ in sec]
        ch.banda(_e(borde, lado), _e(arriba, lado), 'acero', (lado, 1, 0), fija=True)
        # (ronda 10) La esquina entre el montante A y ese canto, bajo el borde del techo: sin rendija.
        ch.tira(_e([borde[0], (TECHO_X, TECHO_Y - .02, zt0), arriba[0]], lado), 'acero', (lado, 1, 0), fija=True)
        # Montante A (negro, estrecho): entre el borde de la luna y el de la ventanilla, del alféizar al techo.
        ch.tira(_e([(X_ALFEIZAR, Y_ALFEIZAR, Z_LUNA), (xl0, yl0, zl0), (X_ALFEIZAR - .003, .806, -.74),
                    (xl1, yl1, zl1), (.801 - .81 * (1.075 - .79), 1.075, -.08), (TECHO_X, TECHO_Y - .02, zt0)], lado),
                'negro', (lado, .6, -.6), 30, fija=True)
        # Montante C: entre el canto trasero de la ventanilla y el contrafuerte.
        ch.tira(_e([(X_ALFEIZAR, Y_ALFEIZAR + .006, Z_C), (.801 - .81 * (1.025 - .79), 1.025, .623),
                    (.585 - .0, 1.065, .62), (TECHO_X, TECHO_Y - .02, zt1)], lado), 'acero', (lado, .6, .3), fija=True)
        # Juntas verticales de las puertas (delante, tras la rueda; detrás, en el montante B) del estribo a la arista.
        for zj in (-.739, .739):
            xa, ya = arista_bajo(zj)
            yy = np.array([Y_BAJO - .02, Y_MOLD0, Y_MOLD1, ya, Y_ALFEIZAR])   # (ronda 10: hasta el cableado, sin rendija)
            xs = np.array([float(planta(zj))] * 3 + [xa, X_ALFEIZAR]) + .003   # (ronda 10: sobre la planta, no a W)
            ch.banda(_e(np.column_stack((xs, yy, np.full(5, zj - .005))), lado),
                     _e(np.column_stack((xs, yy, np.full(5, zj + .005))), lado), 'junta', (lado, 0, 0))


def zaga(ch):
    """contrafuertes planos del techo a la zaga a los lados del equipo, mampara tras el techo, zaga vertical (pilotos y
    placa encima: delorean_exterior) y paragolpes negro nervado. Devuelve la z de la zaga en función de y."""
    techo = (TECHO_X, TECHO_Y - .02, TECHO_Z[1])
    zt = Z_COLA - .03
    xa1, ya1 = arista_arriba(zt)
    for lado in (-1, 1):
        # Del alféizar a la arista detrás de la puerta, y el contrafuerte: un plano del techo a la zaga.
        zz = np.array([Z_C, zt])
        xa, ya = arista_arriba(zz)
        ch.banda(_e(np.column_stack((xa, ya, zz)), lado), _e([(X_ALFEIZAR, Y_ALFEIZAR + .006, Z_C), (xa1 - .03, ya1 + .012, zt)], lado),
                 'acero', (lado, 1, 0))
        B, T, I = (X_ALFEIZAR, Y_ALFEIZAR + .006, Z_C), (xa1 - .03, ya1 + .012, zt), (.62, .98, zt)   # (ronda 9: el contrafuerte, a la altura del STL)
        ch.tira(_e([B, techo, T, I], lado), 'acero', (lado * .4, 1, .3))
        # Su pared interior, del borde del contrafuerte a la cubierta del equipo.
        ch.tira(_e([techo, (TECHO_X, .905, .64), I, (.62, .868, zt)], lado), 'acero', (-lado, .3, 0), fija=True)
    ch.cuad((-TECHO_X, techo[1], techo[2]), (TECHO_X, techo[1], techo[2]), (TECHO_X, .905, .64), (-TECHO_X, .905, .64), 'acero', (0, .4, 1),
            fija=True)
    # La zaga: un plano casi vertical de la cintura a los paragolpes, y la tapa entre los contrafuertes.
    wz = planta(Z_COLA)
    xt, yt = xa1 - .03, ya1 + .012
    pie = Z_COLA - .012
    ch.cuad((-xt, yt, zt), (xt, yt, zt), (wz, .600, pie), (-wz, .600, pie), 'acero', (0, .1, 1))
    ch.cuad((-.62, .868, zt), (.62, .868, zt), (xt, yt, zt), (-xt, yt, zt), 'acero', (0, 1, .2))
    # (ronda 8) La cubierta entre el equipo y la zaga (bajo los conductos traseros), cerrada: sin ver el fondo.
    ch.cuad((-.63, .855, 1.74), (.63, .855, 1.74), (.63, .866, zt + .005), (-.63, .866, zt + .005), 'negro', (0, 1, 0), 36, fija=True)
    for lado in (-1, 1):            # la esquina de la zaga
        xm, ym = arista_bajo(Z_COLA)
        ch.tira(_e([(wz, Y_MOLD1, Z_COLA), (xm, ym, Z_COLA), (wz, .600, pie), (xa1, ya1, Z_COLA), (xt, yt, zt)], lado), 'acero', (lado, .2, 1))
    # Paragolpes trasero (ronda 7, foto 01): gris oscuro en dos escalones, canto de abajo recto y el hueco debajo; en el
    # escalón de arriba, el rótulo en relieve (letras propias dibujadas aquí, claras sobre gris oscuro).
    zp = Z_COLA + .040
    perfil = [(.600, pie), (.588, zp), (.450, zp), (.440, zp - .022), (.375, zp - .022), (.360, zp - .040),
              (.360, Z_COLA - .05)]   # (ronda 9: el canto de abajo a la altura del STL)
    tonos = (70, 64, 44, 58, 36, 20)
    for (ya_, za), (yb_, zb), tono in zip(perfil, perfil[1:], tonos):
        ch.cuad((-wz, ya_, za), (wz, ya_, za), (wz, yb_, zb), (-wz, yb_, zb), 'mate', (0, .1 if za == zb else .6, 1), tono)
    for lado in (-1, 1):            # los dos costados del paragolpes: el mismo perfil hasta el fondo
        lat = []
        for ya_, za in perfil:
            lat += [(wz, ya_, za), (wz, ya_, min(za, Z_COLA - .05))]
        ch.tira(_e(lat, lado), 'mate', (lado, 0, 0), 46)
    # El fondo del hueco bajo el paragolpes, en sombra (cierra el canto de abajo: sin dientes).
    ch.cuad((-wz, .360, Z_COLA - .05), (wz, .360, Z_COLA - .05), (wz - .045, Y_ESTRIBO, Z_COLA - .05), (-wz + .045, Y_ESTRIBO, Z_COLA - .05), 'negro', (0, 0, 1), 14)
    if ch.mapas is not None or ch.horneado:   # (ronda 9: el paragolpes con el rótulo, horneado del STL en conv_delorean)
        return lambda y: zt + (pie - zt) * (yt - y) / (yt - .600)
    rotulo = _rotulo(ch.model)
    yr0, yr1, xr = .468, .572, .30
    ch.model.malla(0, rotulo, [(-xr, yr1, zp + .003), (xr, yr1, zp + .003), (-xr, yr0, zp + .003), (xr, yr0, zp + .003)],
                   0xffffffff, uv=[(.5 / 128, .5 / 16), (127.5 / 128, .5 / 16), (.5 / 128, 15.5 / 16), (127.5 / 128, 15.5 / 16)])
    return lambda y: zt + (pie - zt) * (yt - y) / (yt - .600)


def _rotulo(model):
    """el rótulo del paragolpes trasero: 128 x 16 VQ, letras claras con su sombra sobre el gris oscuro del paragolpes
    (fuente del paquete, tools/fuentes.py; no es una foto)"""
    from PIL import Image, ImageDraw
    import fuentes, vq
    esc = 4
    im = Image.new('RGB', (128 * esc, 16 * esc), (66, 68, 70))
    d = ImageDraw.Draw(im)
    fuente = fuentes.cargar('DejaVuSans-Bold.ttf', 11 * esc)
    d.text((64 * esc + esc, 8 * esc + esc), 'DELOREAN', font=fuente, anchor='mm', fill=(30, 31, 32))   # la sombra
    d.text((64 * esc, 8 * esc), 'DELOREAN', font=fuente, anchor='mm', fill=(176, 178, 176))
    a = np.asarray(im.resize((128, 16), Image.Resampling.LANCZOS).convert('RGBA'))
    datos, _ = vq.codifica(a, 1, tiempo=float('inf'))
    return model.textura('rotulo zaga', 128, 16, (255 << 16) | 0x101, 0, datos)


def retrovisores(ch):
    """los dos retrovisores: una caja negra sobre un pie, en la puerta junto al montante A"""
    for lado in (-1, 1):
        x0, x1, y0, y1, za, zb = .90, 1.02, .845, .935, -.60, -.50
        caja = np.array([(x0, y0, za), (x1, y0 + .01, za + .01), (x1, y1 - .01, za + .01), (x0, y1, za),
                         (x0, y0, zb), (x1, y0 + .01, zb), (x1, y1 - .01, zb), (x0, y1, zb)])
        for cara, tono, fuera in (((0, 1, 2, 3), 22, (0, 0, -1)), ((4, 5, 6, 7), 46, (0, 0, 1)), ((1, 5, 6, 2), 40, (1, 0, 0)),
                                  ((3, 2, 6, 7), 44, (0, 1, 0)), ((0, 1, 5, 4), 30, (0, -1, 0))):
            ch.cuad(*_e(caja[list(cara)], lado), 'negro', (lado * fuera[0], fuera[1], fuera[2]), tono)
        ch.cuad(*_e([(.80, .80, -.60), (.90, .85, -.585), (.90, .87, -.53), (.80, .82, -.55)], lado), 'negro', (lado, 1, 0), 30)


def detalles(ch):
    """(ronda 7) manetas de las puertas (la barra negra bajo la ventanilla, atrás) y catadióptricos rojos de la zaga
    en los costados; baratos: un quad de color cada uno. (La boca del depósito del DMC-12 va bajo el capó.)"""
    for lado in (-1, 1):
        for y0, y1, z0, z1, tipo, tono in ((.690, .712, .40, .56, 'negro', 14), (.430, .470, 1.80, 1.90, 'rojo', 0)):
            x = lambda y: float(costado_x(y, (z0 + z1) / 2)) + .004
            ch.cuad(_e((x(y1), y1, z0), lado), _e((x(y1), y1, z1), lado), _e((x(y0), y0, z1), lado), _e((x(y0), y0, z0), lado),
                    tipo, (lado, 0, 0), tono)


def suelo(ch):
    """(6b) los bajos: un suelo plano oscuro a la altura del canto del estribo (antes el suelo del STL bajaba casi al
    suelo y tapaba el hueco bajo el coche en el perfil)"""
    # (ronda 8) Los bajos, cerrados: un suelo a la altura del canto más bajo del estribo, de lado a lado por las mismas
    # estaciones que el faldón de cada costado (del canto del estribo al suelo, fuera de los pasos de rueda): el borde
    # del suelo y el pie del faldón son los mismos vértices (soldados), sin rendija por la que se vea el fondo.
    y = float(np.min(estribo(np.linspace(Z_MORRO, Z_COLA, 200)))) - .006
    z = np.linspace(-2.16, 1.95, 36)
    pie = np.column_stack((planta(z) - .05, np.full(len(z), y), z))
    ch.banda(_e(pie, -1), pie, 'suelo', (0, -1, 0), 16)
    zl = z[arco(z) == 0]
    for zz in np.split(zl, np.flatnonzero(np.diff(zl) > .1) + 1):
        if len(zz) < 2:
            continue
        for lado in (-1, 1):
            canto = np.column_stack((planta(zz) - .045, estribo(zz), zz))
            p = np.column_stack((planta(zz) - .05, np.full(len(zz), y), zz))
            ch.banda(_e(canto, lado), _e(p, lado), 'negro', (lado, -.3, 0), 18)
    for zc, yt in ((-2.16, float(estribo(-2.16))), (1.95, .36)):
        wc = float(planta(zc)) - .045
        ch.cuad((-wc, yt, zc), (wc, yt, zc), (wc, y, zc), (-wc, y, zc), 'negro', (0, 0, np.sign(zc)), 14, fija=True)


def casco(ch):
    """(ronda 9) un casco interior oscuro, 5 cm por dentro de la chapa y por debajo de la cintura (el habitáculo queda
    libre: se ve por las ventanillas): por cualquier rendija entre piezas se ve oscuro, nunca el fondo"""
    z = np.unique(np.r_[np.linspace(-2.10, 1.90, 17), [e + s * (r + .06) for e, _, r in EJES for s in (-1, 1)]])
    # (en los pasos de rueda, por dentro de las ruedas: las ruedas se ven enteras)
    cerca = np.array([min(abs(zz - e) - r for e, _, r in EJES) < .055 for zz in z])
    w = np.where(cerca, .58, planta(z) - .035)
    yb = float(np.min(estribo(np.linspace(Z_MORRO, Z_COLA, 200)))) + .005
    yt = np.minimum(cintura(z) - .02, np.where(z < Z_LUNA, capo(z)[0] - .03, 9))
    # (ronda 11: en el habitáculo, la tapa del casco baja al suelo: antes, a 0,75, tapaba el interior y por los cristales
    # se veía negro)
    yt = np.where((z > Z_LUNA - .05) & (z < Z_C + .05), np.minimum(yt, .215), yt)
    yt = np.where(cerca, np.minimum(cintura(z) - .01, capo(z)[0] - .03 if False else cintura(z) - .01), yt)   # (sobre los pasos)
    # (siempre por dentro de la chapa: 4 cm por dentro del costado ajustado en lo alto y en lo bajo de cada estación)
    if ch.mapas is not None:
        wt = np.where(cerca, .58, np.fmin(ch.mapas.costado(yt, z), planta(z)) - .04)
        wb = np.where(cerca, .58, np.fmin(ch.mapas.costado(np.full(len(z), .25), z), planta(z)) - .05)
    else:                           # (ronda 10: con la chapa de planos, 4 cm por dentro del costado inclinado a esa altura)
        wt = np.where(cerca, .58, np.minimum(costado_x(yt, z), planta(z)) - .04)
        wb = np.where(cerca, .58, planta(z) - .05)
    wt = np.where(np.isfinite(wt), wt, w - .05)
    wb = np.where(np.isfinite(wb), wb, w - .05)
    for lado in (-1, 1):
        ch.banda(np.column_stack((lado * wb, np.full(len(z), yb), z)), np.column_stack((lado * wt, yt, z)), 'negro', (lado, 0, 0), 10,
                 fija=3)
    w = wt
    ch.banda(np.column_stack((-w, yt, z)), np.column_stack((w, yt, z)), 'negro', (0, 1, 0), 10, fija=3)
    for k, sg in ((0, -1), (-1, 1)):
        ch.cuad((-w[k], yb, z[k]), (w[k], yb, z[k]), (w[k], yt[k], z[k]), (-w[k], yt[k], z[k]), 'negro', (0, 0, sg), 10, fija=3)


def forro(ch):
    """(ronda 9) el forro del techo: oscuro, 3 cm por debajo, de montante a montante (por las rendijas del canto del
    techo se ve el forro, no el fondo; por las ventanillas, como en un coche de verdad)"""
    zt0, zt1 = TECHO_Z
    y = TECHO_Y - .045
    xf = TECHO_X + .015             # (ronda 10: hasta el borde de arriba de las ventanillas; con TECHO_X quedaba una rendija)
    ch.cuad((-xf, y, zt0 - .05), (xf, y, zt0 - .05), (xf, y, zt1 + .03), (-xf, y, zt1 + .03), 'negro', (0, -1, 0), 40,
            fija=3)
    # (ronda 10) Bajo las juntas que se ven de canto (base de la luna contra el capó, borde trasero del techo), un
    # respaldo oscuro por dentro: en las vistas rasantes, entre dos caras que comparten arista se colaba el fondo.
    ch.cuad((-TECHO_X, TECHO_Y - .005, zt1 - .01), (TECHO_X, TECHO_Y - .005, zt1 - .01), (TECHO_X, y, zt1 - .01), (-TECHO_X, y, zt1 - .01),
            'negro', (0, 0, 1), 30, fija=3)
    (xl0, yl0, zl0) = LUNA[0]
    xr = X_ALFEIZAR - .002
    ch.cuad((-xr, yl0 - .003, zl0 + .012), (xr, yl0 - .003, zl0 + .012), (xr, yl0 - .08, zl0 + .012),
            (-xr, yl0 - .08, zl0 + .012), 'negro', (0, 0, -1), 20, fija=3)


def chapa_delante(T, x0=-1.0, x1=1.0, y0=.30, y1=.85, z_max=-1.9, paso=.005):
    """(ronda 9) z de lo más adelantado de la chapa (triángulos T, (n, 3, 3)) del morro en (x, y): la cara sobre la que
    se apoya la calandra; NaN donde no hay chapa"""
    T = T[(T[:, :, 2] < z_max).all(1)]
    nx, ny = int(round((x1 - x0) / paso)) + 1, int(round((y1 - y0) / paso)) + 1
    Z = np.full((ny, nx), np.inf)
    for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in T:
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        i0 = max(int(np.floor((min(ax, bx, cx) - x0) / paso)), 0); i1 = min(int(np.ceil((max(ax, bx, cx) - x0) / paso)), nx - 1)
        j0 = max(int(np.floor((min(ay, by, cy) - y0) / paso)), 0); j1 = min(int(np.ceil((max(ay, by, cy) - y0) / paso)), ny - 1)
        if i1 < i0 or j1 < j0:
            continue
        yy, xx = np.mgrid[j0:j1 + 1, i0:i1 + 1].astype(float)
        xx = x0 + xx * paso; yy = y0 + yy * paso
        l0 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / den
        l1 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / den
        l2 = 1 - l0 - l1
        e = -1e-6
        dentro = (l0 >= e) & (l1 >= e) & (l2 >= e)
        zz = np.where(dentro, l0 * az + l1 * bz + l2 * cz, np.inf)
        sub = Z[j0:j1 + 1, i0:i1 + 1]
        np.copyto(sub, np.minimum(sub, zz))

    def f(x, y):
        i = int(round((min(max(x, x0), x1) - x0) / paso)); j = int(round((min(max(y, y0), y1) - y0) / paso))
        v = Z[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2].min()          # lo más adelantado de la vecindad (3 x 3)
        return float(v) if np.isfinite(v) else float('nan')
    return f


def construye(model, mapa, ratio, mapas=None, horneado=False):
    """toda la chapa; devuelve los anclajes (la z de la zaga por y, la cara del morro) y la malla (V, F)"""
    ch = Chapa(model, mapa, ratio, mapas)
    ch.horneado = horneado
    costados(ch, ratio)
    arcos(ch, ratio)
    cara = frontal(ch)
    cabina(ch)
    prof_zaga = zaga(ch)
    if mapas is None:               # (ronda 8: con el STL, retrovisores y cableado salen de él: equipo de conv_delorean)
        retrovisores(ch)
        mazo(ch, ratio)
    detalles(ch)
    suelo(ch)
    casco(ch)
    forro(ch)
    ch.cierra()
    if mapas is not None:           # (ronda 8) los anclajes sobre la superficie del STL: z en función de (x, y)
        zaga2 = lambda x, y: float(mapas.extremo('zaga', np.array([x]), np.array([y]))[0])
        crudo = lambda x, y: float(mapas.extremo('frente', np.array([x]), np.array([y]))[0])
        delante = chapa_delante(ch.malla()[0].reshape(-1, 3, 3))
        # (ronda 9, aviso del usuario: la chapa tapaba los faros) la calandra va sobre la cara del STL, pero nunca
        # detrás de la chapa ajustada: donde el STL se retranquea (los faros de los lados), sobre la chapa.
        frente2 = lambda x, y: min(crudo(x, y), delante(x, y)) if np.isfinite(crudo(x, y)) else delante(x, y)
    else:
        zaga2 = lambda x, y: prof_zaga(y)
        frente2 = None
    return {'zaga': zaga2, 'morro': cara, 'frente': frente2, 'campo': getattr(ch, 'campo', None)}, ch.malla()


# (ronda 10) Con el gris metalizado oscuro de los Ferrari (0x676D73), el reflejo difuminado no puede lavarlo: su media
# queda como la del mapa nítido del F430 (35 de 255; con 34 y 1,0 era 65 y la chapa salía plata en la selección).
# (ronda 13, pedido del usuario: "la paleta de color metalizado con brillo" del 365 GTS/4 Daytona) el primer color de
# la pagina COLORES DEL COCHE del Salon: SALON.DAT, la primera fila visible es el registro 1 (modelo 1, ficha 0:
# COCHE00.DAT, el Daytona) con el color 4; coche_color(4) toma cex_col[8 x ranura + 3]: la pintura del Daytona (CEX2
# tipo 2) es la ranura 0, juego 0, color 4: 0xEBEBEB (la plata clara; la del juego 1, 0x808080, va en sus mallas de
# tipo 1). Con el mapa de reflejo propio del Daytona, sin levantar ni bajar (SUELO 0, GANA 1).
COLOR = (0, 3)          # (juego, indice 0..7 de la paleta CEX2 del coche de --ferrari)
REFLEJO_SUELO = 0.      # lo más oscuro del reflejo (de 255)
ACLARA = (0, 0, 0)      # (ronda 9: sin aclarar)
REFLEJO_GANA = 1.0     # y su ganancia
REFLEJO_VARIANTE = 'nitido' # (ronda 13: por defecto, el mas parecido al Daytona) 'nitido' (el mapa tal cual), 'leve' (gaussiana de 5 / 256) o 'difuso' (14 / 256)
DIFUMINADO = {'leve': 5, 'difuso': 14}


def mapa_ferrari(model, ruta):
    """(ronda 6) el material de un Ferrari del juego (ronda 13: el 365 GTS/4 Daytona, COCHE00.DAT; antes el F430,
    COCHE05.DAT): su mapa de reflejo propio (la textura de sus mallas de pintura, CEX2 tipo 2 ranura 0) y el color
    COLOR de su paleta. Se lee de los datos del usuario al convertir y solo va al COCHE10*.DAT. Devuelve (textura del
    reflejo de la pintura, color, textura nítida para los cristales)."""
    from collections import Counter
    R = native.lee_ord7(ruta)
    usos = Counter(R['mall'][k][6] for k, (tipo, ranura, _, _) in R['esp'].items() if tipo == 2 and ranura == 0)
    t = usos.most_common(1)[0][0]
    w, h, fmt, lista, ofs, tam = R['tex'][t]
    c = int(R['col'][COLOR[0]][COLOR[1]])
    c = 0xff000000 | min(255, ((c >> 16) & 255) + ACLARA[0]) << 16 | min(255, ((c >> 8) & 255) + ACLARA[1]) << 8 | min(255, (c & 255) + ACLARA[2])
    import vq
    from PIL import Image, ImageFilter
    nitido = model.textura('reflejo ferrari', w, h, fmt, lista, bytes(R['blob'][ofs:ofs + tam]))
    if REFLEJO_VARIANTE == 'nitido':
        return nitido, c, nitido
    # (ronda 9) En paneles planos el mapa nítido se amplía y sale a manchas: difuminado (gaussiana de DIFUMINADO de
    # 256 píxeles), a 128 x 128 (6 KB).
    a = np.asarray(vq.decodifica(bytes(R['blob'][ofs:ofs + tam]), w, h, fmt & 255, ((fmt >> 16) & 255) + 1), np.uint8)
    b = Image.fromarray(a[..., :3]).filter(ImageFilter.GaussianBlur(DIFUMINADO[REFLEJO_VARIANTE] * w / 256))
    b = np.asarray(b.resize((128, 128), Image.Resampling.BOX), float)
    b = REFLEJO_SUELO + (255 - REFLEJO_SUELO) * (b / 255.) * REFLEJO_GANA
    b = np.dstack((np.clip(np.rint(b), 0, 255).astype(np.uint8), np.full((128, 128), 255, np.uint8)))
    d, _ = vq.codifica(b, 1, tiempo=float('inf'))
    return model.textura('reflejo acero', 128, 128, (255 << 16) | 0x101, lista, d), c, nitido


def mapa_cristal(model, tex):
    """(ronda 7) el reflejo de los cristales: el mismo mapa del F430 a 128 x 128 (6 KB) en la lista translúcida, como
    los Ferrari, que llevan el suyo aparte"""
    import vq
    w, h, fmt, _, datos = model.tex[tex]
    a = vq.decodifica(datos, w, h, fmt & 255, ((fmt >> 16) & 255) + 1)
    from PIL import Image
    b = np.asarray(Image.fromarray(np.asarray(a, np.uint8)).resize((128, 128), Image.Resampling.BOX))
    d, _ = vq.codifica(b, 1, tiempo=float('inf'))
    return model.textura('reflejo cristal', 128, 128, (255 << 16) | 0x101, 2, d)
