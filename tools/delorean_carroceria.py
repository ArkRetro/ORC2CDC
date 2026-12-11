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
EJES = ((-1.425, .330, .378), (1.080, .330, .388))   # z del eje, y del centro, radio del paso de rueda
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
    def __init__(self, model, mapa):
        self.model, self.mapa, self.tri = model, mapa, []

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
            if tipo == 'acero':
                self.model.malla(0, self.mapa, trozo, ACERO_ESP, esp=(2, 0, 0), N=np.tile(n, (len(trozo), 1)))
            else:
                luz = np.clip(.62 + .38 * (n @ native.LUZ), .35, 1.)
                if tipo in ('ambar', 'mate'):   # (de frente al morro la luz casi no llega: que no salgan negros)
                    luz = .78 + .22 * abs(n @ native.LUZ)
                if tipo == 'ambar':             # (los intermitentes: un color, sin textura)
                    self.model.malla(0, -1, trozo, 0xff000000 | int(230 * luz) << 16 | int(140 * luz) << 8 | int(30 * luz))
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
             np.column_stack((xa, np.maximum(ya, yr), z))]
    # Por encima de la moldura el arco recorta el plano inclinado: sus puntos siguen en ese plano.
    for k in (3, 4):
        filas[k][:, 0] = np.minimum(filas[k][:, 0], costado_x(filas[k][:, 1], z))
    # Cortes: los quiebros de la planta (cada tramo, un plano) y el negro de los paragolpes que envuelven las esquinas.
    cortes = [Z_MORRO, -1.95, -1.86, 1.52, 1.80, Z_COLA]
    for lado in (-1, 1):
        for banda in range(4):
            for a, b in zip(cortes, cortes[1:]):
                sel = (z >= a - 1e-6) & (z <= b + 1e-6)
                negro = banda in (0, 2)          # (6b: solo el estribo y la moldura)
                ch.banda(_e(filas[banda][sel], lado), _e(filas[banda + 1][sel], lado), 'negro' if negro else 'acero',
                         (lado, .25 if banda < 3 else 1, 0))
        # Por encima de la arista. Delante: la aleta plana hasta el canto del capó.
        for a, b in ((Z_CAPO, -1.95), (-1.95, Z_LUNA)):
            zz = estaciones(ratio, a, b)
            if zz[0] > a + 1e-6:
                zz = np.r_[a, zz]
            xa, ya = arista(zz)
            yc, xc = capo(zz)
            ch.banda(_e(np.column_stack((xa, ya, zz)), lado), _e(np.column_stack((xc, yc, zz)), lado), 'acero', (lado * .3, 1, 0))
        # En las puertas: el alféizar (de la arista a la base de las ventanillas).
        zz = np.array([Z_LUNA, Z_C])
        xa, ya = arista(zz)
        ch.banda(_e(np.column_stack((xa, ya, zz)), lado), _e([(X_ALFEIZAR, Y_ALFEIZAR, Z_LUNA), (X_ALFEIZAR, Y_ALFEIZAR + .006, Z_C)], lado),
                 'acero', (lado, 1, 0))
        # El pie del montante A: el triángulo entre la aleta, el alféizar y la base de la luna.
        xa, ya = arista(Z_LUNA)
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
        rx = planta(rz) - np.where(ry > Y_MOLD1, K * (ry - Y_MOLD1), 0) + .012
        path = np.column_stack((lado * rx, ry, rz))
        tangente = np.gradient(path, axis=0)
        tangente /= np.linalg.norm(tangente, axis=1, keepdims=True)
        cruz = np.cross(tangente, [lado, 0, 0])
        cruz /= np.linalg.norm(cruz, axis=1, keepdims=True)
        fuera = np.cross(cruz, tangente)
        lados = 4 if ratio == 1 else 3
        anillos = [path + .011 * (fuera * np.cos(t) + cruz * np.sin(t)) for t in np.linspace(0, 2 * np.pi, lados + 1) + .5]
        for j in range(lados):
            P = np.stack(anillos[j:j + 2], axis=1).reshape(-1, 3)
            ch.model.malla(0, -1, P, 0xff000000 | (65, 48, 41, 70)[j] * 0x010101)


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
        xa, ya = arista(Z_MORRO)
        xb, yb = arista(Z_CAPO)
        ch.tira(_e([(w0, .520, Z_MORRO), (xa, ya, Z_MORRO), (x0, y0, Z_CAPO), (xb, yb, Z_CAPO)], lado), 'acero', (lado, .3, -1))
        ch.tira(_e([(w0, Y_MOLD1, Z_MORRO), (w0, .520, Z_MORRO), (xa, ya, Z_MORRO)], lado), 'acero', (lado, 0, -.2))
    # Paragolpes (6b, foto 06): plata mate algo más oscuro que la chapa, con un labio negro abajo; su vuelta a la
    # esquina hasta el costado; intermitentes ámbar en las esquinas.
    zb = Z_MORRO - .030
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
            xa, ya = arista(zj)
            yy = np.array([Y_BAJO, Y_MOLD0, Y_MOLD1, ya, Y_ALFEIZAR])
            xs = np.array([W, W, W, xa, X_ALFEIZAR]) + .003
            ch.banda(_e(np.column_stack((xs, yy, np.full(5, zj - .005))), lado),
                     _e(np.column_stack((xs, yy, np.full(5, zj + .005))), lado), 'junta', (lado, 0, 0))


def zaga(ch):
    """contrafuertes planos del techo a la zaga a los lados del equipo, mampara tras el techo, zaga vertical (pilotos y
    placa encima: delorean_exterior) y paragolpes negro nervado. Devuelve la z de la zaga en función de y."""
    techo = (TECHO_X, TECHO_Y - .02, TECHO_Z[1])
    zt = Z_COLA - .03
    xa1, ya1 = arista(zt)
    for lado in (-1, 1):
        # Del alféizar a la arista detrás de la puerta, y el contrafuerte: un plano del techo a la zaga.
        zz = np.array([Z_C, zt])
        xa, ya = arista(zz)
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
    ch.cuad((-xt, yt, zt), (xt, yt, zt), (wz, .600, pie), (-wz, .560, pie), 'acero', (0, .1, 1))
    ch.cuad((-.62, .868, zt), (.62, .868, zt), (xt, yt, zt), (-xt, yt, zt), 'acero', (0, 1, .2))
    for lado in (-1, 1):            # la esquina de la zaga
        ch.tira(_e([(wz, Y_MOLD1, Z_COLA), (xa1, ya1, Z_COLA), (wz, .600, pie), (xt, yt, zt)], lado), 'acero', (lado, .2, 1))
    # Paragolpes trasero (6b, foto 01): gris oscuro nervado de bajo los pilotos a .25; debajo, el hueco (los bajos
    # retroceden hasta el suelo plano).
    zp = Z_COLA + .040
    perfil = [(.600, pie), (.585, zp), (.53, zp), (.52, zp - .012), (.47, zp - .012), (.46, zp), (.36, zp),
              (.35, zp - .012), (.30, zp - .012), (.29, zp), (.25, zp - .02)]
    for (ya_, za), (yb_, zb) in zip(perfil, perfil[1:]):
        ch.cuad((-wz, ya_, za), (wz, ya_, za), (wz, yb_, zb), (-wz, yb_, zb), 'negro', (0, .2, 1), 46 if za == zb else 30)
    ch.cuad((-wz + .03, .25, zp - .02), (wz - .03, .25, zp - .02), (wz - .05, .18, 1.80), (-wz + .05, .18, 1.80), 'negro', (0, -1, .3), 18)
    for lado in (-1, 1):
        ch.tira(_e([(wz, .60, pie), (wz, .60, Z_COLA - .05), (wz, .25, zp - .02), (wz, .25, Z_COLA - .05)], lado), 'negro', (lado, 0, 0), 38)
        ch.tira(_e([(wz, Y_MOLD1, Z_COLA), (wz, .600, pie), (wz, Y_ESTRIBO + .02, Z_COLA - .05), (wz, .25, Z_COLA - .05)], lado), 'acero', (lado, 0, .2))
    return lambda y: zt + (pie - zt) * (yt - y) / (yt - .600)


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


def suelo(ch):
    """(6b) los bajos: un suelo plano oscuro a la altura del canto del estribo (antes el suelo del STL bajaba casi al
    suelo y tapaba el hueco bajo el coche en el perfil)"""
    w = planta(np.array([-2.16, 1.80])) - .05
    ch.cuad((-w[0], Y_ESTRIBO - .005, -2.16), (w[0], Y_ESTRIBO - .005, -2.16), (w[1], Y_ESTRIBO - .005, 1.80),
            (-w[1], Y_ESTRIBO - .005, 1.80), 'negro', (0, -1, 0), 16)


def construye(model, mapa, ratio):
    """toda la chapa; devuelve los anclajes (la z de la zaga por y, la cara del morro) y la malla (V, F)"""
    ch = Chapa(model, mapa)
    costados(ch, ratio)
    arcos(ch, ratio)
    cara = frontal(ch)
    cabina(ch)
    prof_zaga = zaga(ch)
    retrovisores(ch)
    mazo(ch, ratio)
    suelo(ch)
    return {'zaga': prof_zaga, 'morro': cara}, ch.malla()


def mapa_ferrari(model, ruta):
    """(ronda 6) el material de los Ferrari grises del juego, del F430 (ficha 13): su mapa de reflejo propio (la textura
    de sus mallas de pintura, CEX2 tipo 2 ranura 0) y su gris metalizado (juego 0, color 5: la plata del juego). Se lee
    de los datos del usuario al convertir y solo va al COCHE10*.DAT. Devuelve (textura, color)."""
    from collections import Counter
    R = native.lee_ord7(ruta)
    usos = Counter(R['mall'][k][6] for k, (tipo, ranura, _, _) in R['esp'].items() if tipo == 2 and ranura == 0)
    t = usos.most_common(1)[0][0]
    w, h, fmt, lista, ofs, tam = R['tex'][t]
    c = int(R['col'][0][4])
    # (6b) Un punto más clara que la del juego (+12 +8 +6): en vuelo, de lado y desde abajo, salía gris oscuro.
    c = 0xff000000 | min(255, ((c >> 16) & 255) + 12) << 16 | min(255, ((c >> 8) & 255) + 8) << 8 | min(255, (c & 255) + 6)
    return model.textura('reflejo F430', w, h, fmt, lista, bytes(R['blob'][ofs:ofs + tam])), c
