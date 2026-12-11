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
Z_LUNA, Z_C = -.950, .620             # base de la luna y montante C (la zona del habitáculo)
Y_ESTRIBO, Y_BAJO, Y_MOLD0, Y_MOLD1 = .170, .220, .515, .545   # (6b: acero hasta .22; moldura de 3 cm)
X_ALFEIZAR, Y_ALFEIZAR = .800, .800   # la base de las ventanillas (delorean_exterior.side_glass)
LUNA = ((.725, .825, -.950), (.518, 1.062, -.240))   # la luna: medio ancho, y, z abajo y arriba (un plano)
TECHO_Y, TECHO_X, TECHO_Z = 1.112, .548, (-.243, .585)
ACERO_ESP = 0xffffffff      # el especular de la pintura (el de los Ferrari del juego: blanco)
NEGRO, JUNTA = 34, 22


def planta(z):
    """semiancho del costado bajo: recto entre los chaflanes del morro y de la zaga"""
    return np.interp(z, [Z_MORRO, -1.95, 1.80, Z_COLA], [.840, W, W, .860])


def cintura(z):
    """la y de la arista de cintura: una recta del morro a la zaga (la cuña)"""
    return np.interp(z, [Z_MORRO, Z_COLA], [.655, .790])


def arista(z):
    """el punto (x, y) de la arista de cintura"""
    y = cintura(z)
    return planta(z) - K * (y - Y_MOLD1), y


def capo(z):
    """la y del capó (un plano en cuña) y el x de su canto contra las aletas (recto, casi constante)"""
    return np.interp(z, [Z_CAPO, Z_LUNA], [.670, .825]), np.interp(z, [Z_CAPO, Z_LUNA], [.800, LUNA[0][0]])


BISEL = .015                # (ronda 7) el bisel del hombro: 1,5 cm a cada lado de la arista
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
    n = 13 if ratio == 1 else 9
    z = [Z_MORRO, -1.95, -1.86, Z_LUNA, Z_C, 1.52, 1.80, Z_COLA]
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
    """emite tiras: acero (la pintura de la ranura 0 con el reflejo del mapa), negro o juntas; una normal por tira.
    Guarda los triángulos (para las sombras y el fantasma)."""
    def __init__(self, model, mapa, filas=4):
        self.model, self.mapa, self.tri, self.acero, self.filas = model, mapa, [], [], filas

    def tira(self, puntos, tipo, fuera, tono=None):
        P = np.asarray(puntos, float).reshape(-1, 3)
        if len(P) < 3:
            return
        contorno = np.concatenate((P[0::2], P[1::2][::-1]))
        q = P - P.mean(0)
        if 3 < len(P) <= 6 and np.linalg.svd(q, compute_uv=False)[-1] > .004:
            for i in range(len(P) - 2):             # (no es un plano: cada triángulo con su normal)
                self.tira(P[i:i + 3], tipo, fuera, tono)
            return
        n = _normal(contorno, fuera)
        self.tri.extend(P[i:i + 3] for i in range(len(P) - 2))
        for a in range(0, len(P) - 2, 254):               # (la demo no dibuja más de 256 vértices por tira)
            trozo = P[a:a + 256]
            if tipo in ('acero', 'bisel'):      # (se emite al cerrar, con las normales suavizadas)
                self.acero.append((trozo, n, tipo == 'bisel'))
            else:
                luz = np.clip(.62 + .38 * (n @ native.LUZ), .35, 1.)
                if tipo in ('ambar', 'mate', 'rojo'):   # (de frente al morro la luz casi no llega: que no salgan negros)
                    luz = .78 + .22 * abs(n @ native.LUZ)
                if tipo in ('ambar', 'rojo'):   # (intermitentes y catadióptricos: un color, sin textura)
                    rgb = (230, 140, 30) if tipo == 'ambar' else (170, 20, 16)
                    self.model.malla(0, -1, trozo, 0xff000000 | int(rgb[0] * luz) << 16 | int(rgb[1] * luz) << 8 | int(rgb[2] * luz))
                    continue
                base = {'negro': NEGRO, 'junta': JUNTA}.get(tipo, NEGRO) if tono is None else tono
                c = int(round(base * luz))
                if tipo == 'mate':              # (plata mate de los paragolpes: un punto azulado, como la chapa)
                    self.model.malla(0, -1, trozo, 0xff000000 | c << 16 | min(255, c + 6) << 8 | min(255, c + 10))
                else:
                    self.model.malla(0, -1, trozo, 0xff000000 | c * 0x010101)

    def cuad(self, a, b, c, d, tipo, fuera, tono=None):
        """un cuadrilátero a b c d (en orden de contorno)"""
        self.tira([a, b, d, c], tipo, fuera, tono)

    def banda(self, fila0, fila1, tipo, fuera, tono=None):
        """la banda entre dos filas de puntos (misma longitud): una tira en zigzag"""
        P = np.stack((np.asarray(fila0, float), np.asarray(fila1, float)), axis=1).reshape(-1, 3)
        self.tira(P, tipo, fuera, tono)

    def cierra(self):
        """(ronda 7) emite el acero con las normales suavizadas como en los Ferrari: por vértice, la media ponderada por
        el área de las caras de todas las tiras de acero que tocan esa posición y no se apartan más de SUAVE grados de
        la cara propia. Los planos grandes pesan más: siguen de un tono y la luz rueda en los biseles."""
        caras = {}
        tri_n = []
        for P, n, _ in self.acero:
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
        for (P, n, bisel), ns in zip(self.acero, tri_n):
            N = []
            for i, q in enumerate(P):
                propias = [ns[j] for j in range(max(0, i - 2), min(len(ns), i + 1)) if ns[j] is not None]
                ref = np.mean(propias, axis=0) if propias else n
                ref = ref / np.linalg.norm(ref)
                acc = sum((m * area for m, area in caras.get(tuple(np.round(q, 3)), []) if m @ ref >= lim), np.zeros(3))
                N.append(acc / np.linalg.norm(acc) if np.linalg.norm(acc) > 1e-9 else ref)
            self._emite(P, np.array(N), bisel)
        self.acero = []

    def _especular(self, P, N, bisel):
        """(ronda 7) el especular horneado por vértice: en los costados, más claro arriba junto al hombro y más oscuro
        hacia la moldura y el estribo; en lo de arriba, casi entero; el bisel del hombro, entero (la banda clara de las
        aristas del F430). Rango moderado; la oclusión se aplica después (delorean_luz)."""
        if bisel:
            f = np.ones(len(P))
        else:
            lado = np.abs(N[:, 1]) < .6
            f = np.where(lado, .80 + .17 * np.clip((P[:, 1] - .20) / .58, 0, 1), .95)
        g = np.clip(np.rint(255 * f), 0, 255).astype(np.uint32)
        return 0xff000000 | g * 0x010101

    def _emite(self, P, N, bisel=False):
        """(ronda 7) los paneles anchos se parten en filas (para que la luz horneada y el reflejo varíen dentro del
        panel, como en la chapa curva de los Ferrari) y sus normales llevan un abombado leve (unos 7 grados de lado a
        lado y 5 de punta a punta): la geometría sigue plana y recta, pero el reflejo corre por el panel como en un
        coche de verdad. Los biseles y las piezas pequeñas, tal cual."""
        if len(P) < 4 or len(P) % 2:
            self.model.malla(0, self.mapa, P, self._especular(P, N, bisel), esp=(2, 0, 0), N=N)
            return
        A, B, NA, NB = P[0::2], P[1::2], N[0::2], N[1::2]
        ancho = float(np.mean(np.linalg.norm(B - A, axis=1)))
        tramos = np.linalg.norm(np.diff(A, axis=0), axis=1)
        largo = float(tramos.sum())
        if ancho < .06 and largo < .5 or bisel:
            self.model.malla(0, self.mapa, P, self._especular(P, N, bisel), esp=(2, 0, 0), N=N)
            return
        k = int(np.clip(np.ceil(ancho / .22), 1, self.filas))
        s = np.r_[0, np.cumsum(tramos)] / max(largo, 1e-9)
        cruz = (B - A) / np.maximum(np.linalg.norm(B - A, axis=1, keepdims=True), 1e-9)
        lon = np.gradient(A, axis=0)
        lon /= np.maximum(np.linalg.norm(lon, axis=1, keepdims=True), 1e-9)
        c_cruz = .12 if ancho >= .06 else 0.0
        c_lon = .09 if largo >= .5 else 0.0

        def fila(t):
            Q = A + (B - A) * t
            M = NA * (1 - t) + NB * t + c_cruz * (t - .5) * cruz + c_lon * (s[:, None] - .5) * lon
            return Q, M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)
        for j in range(k):
            Q0, M0 = fila(j / k)
            Q1, M1 = fila((j + 1) / k)
            Pj = np.stack((Q0, Q1), axis=1).reshape(-1, 3)
            Nj = np.stack((M0, M1), axis=1).reshape(-1, 3)
            for a in range(0, len(Pj) - 2, 254):
                self.model.malla(0, self.mapa, Pj[a:a + 256], self._especular(Pj[a:a + 256], Nj[a:a + 256], False),
                                 esp=(2, 0, 0), N=Nj[a:a + 256])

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
    filas = [np.column_stack((w - .045, np.maximum(Y_ESTRIBO, yr), z)),
             np.column_stack((w, np.maximum(Y_BAJO, yr), z)),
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
            if a < Z_COLA - 1e-6:           # el bisel del hombro (de la fila 4 a la de arriba)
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
                 'acero', (lado, 1, 0))
        # El pie del montante A: el triángulo entre la aleta, el alféizar y la base de la luna.
        xa, ya = arista_arriba(Z_LUNA)
        ch.tira(_e([(xa, ya, Z_LUNA), (X_ALFEIZAR, Y_ALFEIZAR, Z_LUNA), (LUNA[0][0], LUNA[0][1], Z_LUNA)], lado), 'acero', (lado, 1, -1))
    return filas


def arcos(ch, ratio):
    """el labio plano de cada paso de rueda (a ras del costado) y el pase de rueda oscuro hacia dentro"""
    n = 13 if ratio == 1 else 9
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
            ch.banda(_e(borde, lado), _e(dentro, lado), 'negro', (0, -1, 0), tono=20)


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
        rx = planta(rz) - np.where(ry > Y_MOLD1, K * (ry - Y_MOLD1), 0) + .011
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
        ch.cuad(_e((x0 - .005, y0 + .002, Z_CAPO), lado), _e((x0 + .005, y0 + .002, Z_CAPO), lado),
                _e((x1 + .005, y1 + .002, Z_LUNA), lado), _e((x1 - .005, y1 + .002, Z_LUNA), lado), 'junta', (0, 1, 0))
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
    for ya_, za, yb_, zb_, tipo, tono in ((.520, Z_MORRO, .515, zb, 'mate', 128), (.515, zb, .270, zb, 'mate', 118),
                                         (.270, zb, .200, zb + .02, 'negro', 30), (.200, zb + .02, .170, -2.16, 'negro', 22)):
        ch.cuad((-w0 + .01, ya_, za), (w0 - .01, ya_, za), (w0 - .03, yb_, zb_), (-w0 + .03, yb_, zb_), tipo, (0, .2, -1), tono)
    for lado in (-1, 1):
        ch.cuad(_e((w0 - .01, .515, zb), lado), _e((w0, .52, Z_MORRO), lado),
                _e((w0, .27, Z_MORRO), lado), _e((w0 - .01, .27, zb), lado), 'mate', (lado, 0, -1), 118)
        ch.cuad(_e((w0 - .01, .27, zb), lado), _e((w0, .27, Z_MORRO), lado),
                _e((w0 - .045, .17, Z_MORRO), lado), _e((w0 - .03, .17, -2.16), lado), 'negro', (lado, 0, -1))
        ch.cuad(_e((w0 - .19, .455, zb - .003), lado), _e((w0 - .035, .455, zb - .003), lado),
                _e((w0 - .035, .405, zb - .003), lado), _e((w0 - .19, .405, zb - .003), lado), 'ambar', (0, 0, -1))
        ch.cuad(_e((w0 + .002, .455, zb + .004), lado), _e((w0 + .002, .455, Z_MORRO + .05), lado),
                _e((w0 + .002, .405, Z_MORRO + .05), lado), _e((w0 + .002, .405, zb + .004), lado), 'ambar', (lado, 0, 0))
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
    ch.cuad((-xl1, yl1, zl1), (xl1, yl1, zl1), (TECHO_X, TECHO_Y - .02, zt0), (-TECHO_X, TECHO_Y - .02, zt0), 'negro', (0, 1, -.5), 30)
    for lado in (-1, 1):
        ch.cuad(_e((.154, TECHO_Y + .002, zt0), lado), _e((.166, TECHO_Y + .002, zt0), lado),
                _e((.166, TECHO_Y + .002, zt1), lado), _e((.154, TECHO_Y + .002, zt1), lado), 'junta', (0, 1, 0))
        # Canto del techo sobre la ventanilla (su borde de arriba: delorean_exterior.side_glass).
        sec = [(-.12, 1.048), (.47, 1.065), (.585, 1.044)]
        borde = [(.801 - .81 * (y - .79), y, z) for z, y in sec]
        arriba = [(TECHO_X, TECHO_Y - .02, min(max(z, zt0), zt1)) for z, _ in sec]
        ch.banda(_e(borde, lado), _e(arriba, lado), 'acero', (lado, 1, 0))
        # Montante A (negro, estrecho): entre el borde de la luna y el de la ventanilla, del alféizar al techo.
        ch.tira(_e([(X_ALFEIZAR, Y_ALFEIZAR, Z_LUNA), (xl0, yl0, zl0), (X_ALFEIZAR - .003, .806, -.88),
                    (xl1, yl1, zl1), (.801 - .81 * (1.048 - .79), 1.048, -.12), (TECHO_X, TECHO_Y - .02, zt0)], lado),
                'negro', (lado, .6, -.6), 30)
        # Montante C: entre el canto trasero de la ventanilla y el contrafuerte.
        ch.tira(_e([(X_ALFEIZAR, Y_ALFEIZAR + .006, Z_C), (.801 - .81 * (1.005 - .79), 1.005, .623),
                    (.585 - .0, 1.044, .62), (TECHO_X, TECHO_Y - .02, zt1)], lado), 'acero', (lado, .6, .3))
        # Juntas verticales de las puertas (delante, tras la rueda; detrás, en el montante B) del estribo a la arista.
        for zj in (-.739, .739):
            xa, ya = arista_bajo(zj)
            yy = np.array([Y_BAJO, Y_MOLD0, Y_MOLD1, ya, Y_ALFEIZAR])
            xs = np.array([W, W, W, xa, X_ALFEIZAR]) + .003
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
        B, T, I = (X_ALFEIZAR, Y_ALFEIZAR + .006, Z_C), (xa1 - .03, ya1 + .012, zt), (.62, .868, zt)
        ch.tira(_e([B, techo, T, I], lado), 'acero', (lado * .4, 1, .3))
        # Su pared interior, del borde del contrafuerte a la cubierta del equipo.
        ch.tira(_e([techo, (TECHO_X, .905, .64), I, (.62, .868, zt)], lado), 'acero', (-lado, .3, 0))
    ch.cuad((-TECHO_X, techo[1], techo[2]), (TECHO_X, techo[1], techo[2]), (TECHO_X, .905, .64), (-TECHO_X, .905, .64), 'acero', (0, .4, 1))
    # La zaga: un plano casi vertical de la cintura a los paragolpes, y la tapa entre los contrafuertes.
    wz = planta(Z_COLA)
    xt, yt = xa1 - .03, ya1 + .012
    pie = Z_COLA - .012
    ch.cuad((-xt, yt, zt), (xt, yt, zt), (wz, .600, pie), (-wz, .600, pie), 'acero', (0, .1, 1))
    ch.cuad((-.62, .868, zt), (.62, .868, zt), (xt, yt, zt), (-xt, yt, zt), 'acero', (0, 1, .2))
    for lado in (-1, 1):            # la esquina de la zaga
        xm, ym = arista_bajo(Z_COLA)
        ch.tira(_e([(wz, Y_MOLD1, Z_COLA), (xm, ym, Z_COLA), (wz, .600, pie), (xa1, ya1, Z_COLA), (xt, yt, zt)], lado), 'acero', (lado, .2, 1))
    # Paragolpes trasero (ronda 7, foto 01): gris oscuro en dos escalones, canto de abajo recto y el hueco debajo; en el
    # escalón de arriba, el rótulo en relieve (letras propias dibujadas aquí, claras sobre gris oscuro).
    zp = Z_COLA + .040
    perfil = [(.600, pie), (.588, zp), (.450, zp), (.440, zp - .022), (.290, zp - .022), (.270, zp - .040),
              (.270, Z_COLA - .05)]
    tonos = (70, 64, 44, 58, 36, 20)
    for (ya_, za), (yb_, zb), tono in zip(perfil, perfil[1:], tonos):
        ch.cuad((-wz, ya_, za), (wz, ya_, za), (wz, yb_, zb), (-wz, yb_, zb), 'mate', (0, .1 if za == zb else .6, 1), tono)
    for lado in (-1, 1):            # los dos costados del paragolpes: el mismo perfil hasta el fondo
        lat = []
        for ya_, za in perfil:
            lat += [(wz, ya_, za), (wz, ya_, min(za, Z_COLA - .05))]
        ch.tira(_e(lat, lado), 'mate', (lado, 0, 0), 46)
    # El fondo del hueco bajo el paragolpes, en sombra (cierra el canto de abajo: sin dientes).
    ch.cuad((-wz, .270, Z_COLA - .05), (wz, .270, Z_COLA - .05), (wz - .045, Y_ESTRIBO, Z_COLA - .05), (-wz + .045, Y_ESTRIBO, Z_COLA - .05), 'negro', (0, 0, 1), 14)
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
    w = planta(np.array([-2.16, 1.80])) - .05
    ch.cuad((-w[0], Y_ESTRIBO - .005, -2.16), (w[0], Y_ESTRIBO - .005, -2.16), (w[1], Y_ESTRIBO - .005, 1.80),
            (-w[1], Y_ESTRIBO - .005, 1.80), 'negro', (0, -1, 0), 16)


def construye(model, mapa, ratio):
    """toda la chapa; devuelve los anclajes (la z de la zaga por y, la cara del morro) y la malla (V, F)"""
    ch = Chapa(model, mapa, 4 if ratio == 1 else 2)
    costados(ch, ratio)
    arcos(ch, ratio)
    cara = frontal(ch)
    cabina(ch)
    prof_zaga = zaga(ch)
    retrovisores(ch)
    mazo(ch, ratio)
    detalles(ch)
    suelo(ch)
    ch.cierra()
    return {'zaga': prof_zaga, 'morro': cara}, ch.malla()


def mapa_ferrari(model, ruta):
    """(ronda 6) el material de los Ferrari grises del juego, del F430 (COCHE05.DAT, modelo 5; ronda 7: en la ronda 6 se tomó por error el COCHE13.DAT, el Dino 246, con la misma paleta): su mapa de reflejo propio (la textura
    de sus mallas de pintura, CEX2 tipo 2 ranura 0) y su gris metalizado (juego 0, color 5: la plata del juego). Se lee
    de los datos del usuario al convertir y solo va al COCHE10*.DAT. Devuelve (textura, color)."""
    from collections import Counter
    R = native.lee_ord7(ruta)
    usos = Counter(R['mall'][k][6] for k, (tipo, ranura, _, _) in R['esp'].items() if tipo == 2 and ranura == 0)
    t = usos.most_common(1)[0][0]
    w, h, fmt, lista, ofs, tam = R['tex'][t]
    c = int(R['col'][0][4])
    # (6b) Más clara que la del juego (ronda 7: +20 +16 +12, por la luz horneada): en vuelo, de lado y desde abajo, salía
    # gris oscuro.
    c = 0xff000000 | min(255, ((c >> 16) & 255) + 20) << 16 | min(255, ((c >> 8) & 255) + 16) << 8 | min(255, (c & 255) + 12)
    return model.textura('reflejo F430', w, h, fmt, lista, bytes(R['blob'][ofs:ofs + tam])), c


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
