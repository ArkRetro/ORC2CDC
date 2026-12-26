"""Lo del Ecto-1 que no sale de reducir el kit: ruedas de revolucion con banda blanca, forros de los pasos de rueda y
bajos, rejilla, faros, pilotos y freno, barras de luces azules y balizas animadas (canales KIT1 del escaner), emblema
generico de las puertas, matriculas y la escalera. Todo dibujado aqui (ninguna foto, ningun logotipo de la pelicula).
Ejes del juego (morro en -z), metros."""
import numpy as np

import conv_stl_coche as native
import ecto1_piezas as ep

E = ep.ESCALA
NEGRO = 0xff0b0b0c
AZUL_ON, AZUL_OFF = 0xff78aaff, 0xff0c2466          # la lente de las barras: encendida y apagada
HALO_AZUL = 0xff2858e0
HALO_BARRA = 0xff5a8cff                         # (ronda 3b) la banda de luz de las barras (aditiva)
# canales KIT1 (los del "escaner": una lampara que va y viene por kit_col columnas en kit_periodo s; main.c kit_paso):
# con 4 columnas, la 0 y la 3 se encienden alternas (cada una ~1/3 del periodo) y la 1 y la 2, entre medias
KIT_COLUMNAS, KIT_PERIODO = 4, 0.72
CAN_IZQ, CAN_DER, CAN_BALIZA_A, CAN_BALIZA_B = 0, 3, 1, 2


def zk(y):
    """z del juego de una y del kit"""
    return -(y - ep.YC) * E


def yk(z):
    return (z - ep.SUELO) * E


def xk(x):
    return (x - ep.CX) * E


def _caja(model, x0, x1, y0, y1, z0, z1, color, caras='xXyYzZ', anillo=None, **kw):
    """las caras pedidas de una caja (x: la de x0, X: la de x1...), cada una un cuadrilatero de un tono. anillo: los
    cuatro costados en una tira de un solo tono (None: solo si es oscura)"""
    tonos = {'x': .78, 'X': .78, 'y': .5, 'Y': 1.0, 'z': .88, 'Z': .66}
    q = {'x': [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], 'X': [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
         'y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], 'Y': [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
         'z': [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], 'Z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}
    if (max(color) <= 40 if anillo is None else anillo) and set('xXzZ') <= set(caras):
        # (ronda 3) lo oscuro (almas y zocalos: el tono por cara no se ve) con los cuatro costados en una sola tira de
        # anillo: 10 vertices y una malla en vez de 16 y cuatro (cada malla de mas cuesta 2 vertices en junta_tiras)
        anillo = [(x0, z1), (x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        model.malla(0, -1, [(x, y, z) for x, z in anillo for y in (y0, y1)], native._rgb(color, .78), **kw)
        caras = caras.replace('x', '').replace('X', '').replace('z', '').replace('Z', '')
    for c in caras:
        native._cuad(model, 0, -1, q[c], native._rgb(color, tonos[c]), **kw)


# ------------------------------------------------------------------ ruedas
def textura_rueda(model):
    """la cara de la rueda, 64 x 64 VQ: neumatico negro, banda blanca ancha y tapacubos cromado de plato con su aro y
    el centro (dibujado a 256 y reducido)"""
    import vq
    from PIL import Image
    n = 256
    y, x = (np.mgrid[:n, :n] + .5 - n / 2) / (n / 2)
    r = np.hypot(x, y)
    g = np.full((n, n), 22.0)                                   # el flanco negro
    g = np.where(r < .93, 30 - 10 * (r - .80), g)
    blanca = (r >= .625) & (r < .845)
    g = np.where(blanca, 236 - 14 * np.abs(r - .735) / .11, g)
    plato = r < .60
    brillo = 150 + 70 * (-y) + 26 * np.cos(np.arctan2(y, x) * 2 + .6)       # el cromo: claro arriba, oscuro abajo
    g = np.where(plato, np.clip(brillo, 70, 235), g)
    g = np.where((r >= .52) & (r < .60), np.clip(brillo * .62, 40, 200), g)  # el borde del plato en sombra
    g = np.where((r >= .30) & (r < .335), 62, g)                # la garganta
    g = np.where(r < .30, np.clip(118 + 90 * (-y) - 120 * r, 60, 230), g)   # el cono central
    g = np.where(r < .085, 150, g)
    rgb = np.stack((g, g, g), -1)
    rgb[r < .085] = (170, 26, 30)                               # el medallon
    a = np.full((n, n, 4), 255, np.uint8); a[..., :3] = np.clip(rgb, 0, 255)
    a = np.asarray(Image.fromarray(a).resize((64, 64), Image.Resampling.LANCZOS))
    d, _ = vq.codifica(a, 1, tiempo=float('inf'))
    return model.textura('rueda ecto', 64, 64, (255 << 16) | 0x101, 0, d)


def rueda(model, tex, pieza, lado, radio, ancho, lados, disco=True):
    """una rueda de revolucion alrededor del pivote de su pieza (ANI1): cara de fuera con la textura, hombro, banda de
    rodadura y cara de dentro. lado: +1 derecha, -1 izquierda. disco: (Rev 2.15.41) sin el, la cara de dentro es solo
    el hombro de la goma (el disco del lado del eje queda dentro del paso de rueda: no se ve)"""
    ang = np.linspace(0, 2 * np.pi, lados + 1)
    xf, xi = ancho / 2, -ancho / 2

    def aro(r, x):
        return np.column_stack((np.full(len(ang), lado * x), r * np.sin(ang), r * np.cos(ang)))

    def uv(P):
        return np.column_stack((.5 + .5 * lado * P[:, 2] / radio, .5 - .5 * P[:, 1] / radio)) * (63 / 64.) + .5 / 64

    perfil = [(0, xf - .02), (.60 * radio, xf - .012), (.86 * radio, xf), (radio, xf - .045)]
    for (ra, xa), (rb, xb) in zip(perfil, perfil[1:]):
        P = np.stack((aro(ra, xa), aro(rb, xb)), 1).reshape(-1, 3)
        model.malla(0, tex, P, 0xffffffff, uv=uv(P), pieza=pieza)
    for (ra, xa), (rb, xb), tono in (((radio, xf - .045), (radio, xi + .03), 34), ((radio, xi + .03), (.80 * radio, xi), 24),
                                    ((.80 * radio, xi), (0, xi), 16))[:3 if disco else 2]:
        P = np.stack((aro(ra, xa), aro(rb, xb)), 1).reshape(-1, 3)
        model.malla(0, -1, P, 0xff000000 | tono * 0x010101, pieza=pieza)


def forros(model, ejes, radio, x_dentro=.52, x_fuera=.985, lados=8):
    """el paso de rueda cerrado por dentro: medio cilindro negro sobre cada rueda y su pared de dentro; y los bajos
    (una placa oscura entre las ruedas y otra por el centro de punta a punta)"""
    r = radio * 1.16
    for (x, y, z) in ejes:
        s = 1.0 if x > 0 else -1.0
        ang = np.linspace(-.35, np.pi + .35, lados + 1)
        P = []
        for a in ang:
            P += [(s * x_dentro, y + r * np.sin(a), z + r * np.cos(a)), (s * x_fuera, y + r * np.sin(a), z + r * np.cos(a))]
        model.malla(0, -1, P, NEGRO)
        P = []
        for a in ang:
            P += [(s * x_dentro, y + r * np.sin(a), z + r * np.cos(a)), (s * x_dentro, y - .1, z + r * np.cos(a) * .9)]
        model.malla(0, -1, P, NEGRO)


def bajos(model, z0, z1, ejes, radio, y=.200, x=.985):
    zs = sorted({e[2] for e in ejes})
    r = radio * 1.16
    native._cuad(model, 0, -1, [(-.52, y, z0), (.52, y, z0), (.52, y, z1), (-.52, y, z1)], NEGRO)
    for s in (-1, 1):
        for za, zb in ((z0, zs[0] - r), (zs[0] + r, zs[1] - r), (zs[1] + r, z1)):
            native._cuad(model, 0, -1, [(s * .52, y, za), (s * x, y, za), (s * x, y, zb), (s * .52, y, zb)], NEGRO)


# ------------------------------------------------------------------ rejilla y faros
def textura_rejilla(model):
    """la rejilla de joyas del Cadillac de 1959: tachuelas cromadas en tresbolillo sobre fondo oscuro, 64 x 32 VQ"""
    import vq
    from PIL import Image
    w, h = 256, 128
    y, x = np.mgrid[:h, :w].astype(float)
    g = np.full((h, w), 26.0)
    paso = 16.0
    for fila in range(int(h / paso) + 2):
        for col in range(int(w / paso) + 2):
            cx = col * paso + (paso / 2 if fila % 2 else 0); cy = fila * paso
            d = np.hypot(x - cx, (y - cy) * 1.15)
            g = np.maximum(g, np.clip(238 - 30 * d, 0, 255) * (d < 6.2))
            g = np.where((d >= 6.2) & (d < 7.6), np.minimum(g, 14), g)
    a = np.full((h, w, 4), 255, np.uint8); a[..., :3] = np.clip(g, 0, 255)[..., None] * np.array([.97, .98, 1.0])
    a = np.asarray(Image.fromarray(a).resize((64, 32), Image.Resampling.LANCZOS))
    d, _ = vq.codifica(a, 1, tiempo=float('inf'))
    return model.textura('rejilla ecto', 64, 32, (255 << 16) | 0x101, 0, d)


def rejilla(model, tex):
    """los dos panos de la rejilla (entre las barras cromadas del kit: frontgrill1 y frontgrill2) con su textura"""
    for (x, z0, z1, y, rep) in ((.635, 153.2, 170.4, 976.6, (9, 2.2)), (.83, 144.8, 153.7, 972.4, (12, 1.2))):
        P = [(-x, yk(z1), zk(y)), (x, yk(z1), zk(y)), (x, yk(z0), zk(y)), (-x, yk(z0), zk(y))]
        native._cuad(model, 0, tex, P, 0xffffffff, [(0, 0), (rep[0], 0), (rep[0], rep[1]), (0, rep[1])])
    # el fondo negro detras de las barras (por las rendijas no se ve el vano)
    native._cuad(model, 0, -1, [(-.93, yk(172), zk(968)), (.93, yk(172), zk(968)), (.93, yk(137), zk(968)), (-.93, yk(137), zk(968))], NEGRO)


def textura_faro(model):
    """la lente de un faro, 32 x 32 VQ: reflector claro, estrias verticales y aro"""
    import vq
    n = 32
    y, x = (np.mgrid[:n, :n] + .5 - n / 2) / (n / 2)
    r = np.hypot(x, y)
    g = 200 + 40 * (1 - r) + 14 * np.cos(x * 22)
    g = np.where(r < .22, 250, g)
    g = np.where(r > .90, 90, g)
    a = np.full((n, n, 4), 255, np.uint8); a[..., :3] = np.clip(g, 0, 255)[..., None] * np.array([1.0, 1.0, .96])
    d, _ = vq.codifica(a, 1, tiempo=float('inf'))
    return model.textura('faro ecto', n, n, (255 << 16) | 0x101, 0, d)


FAROS = [(.656, 166.4), (.868, 166.4)]          # x (m) y z del kit de los dos faros de cada lado
Z_FARO = 978.6                                  # y del kit de la lente
R_FARO = 5.9 * E
LENTE_FONDO = .006
UVQ = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)      # un quad con la textura entera (orden de contorno)


def textura_halo(model, n=32):
    """(ronda 3) la luz aditiva radial de todas las luces del coche: disco blanco con caida suave hasta negro en el
    borde (aditiva: el negro no suma), n x n en RGB565. Ningun quad de luz va ya con la textura lisa: sin ella salian
    rectangulos de color alrededor de los pilotos y de las barras"""
    y, x = (np.mgrid[:n, :n] + .5) / n * 2 - 1
    r = np.clip(np.hypot(x, y) / (1 - 1.5 / n), 0, 1)
    v = (1 - r) ** 2 * (1 + 1.2 * np.exp(-(r / .28) ** 2))
    a = np.zeros((n, n, 4), np.uint8); a[..., :3] = np.clip(np.rint(255 * v), 0, 255)[..., None]; a[..., 3] = 255
    return model.textura_rgba('halo radial', a, 2, 1, 0x400)


def _halo(model, luz, c, eu, ev, color, **kw):
    """un disco de luz centrado en c, con los semiejes eu y ev (vectores)"""
    c, eu, ev = (np.asarray(v, float) for v in (c, eu, ev))
    native._cuad(model, 2, luz, [c - eu + ev, c + eu + ev, c + eu - ev, c - eu - ev], color, UVQ, **kw)


def _forma(model, luz, c, a, b, color, p=2.0, n=12, k=.5, **kw):
    """(Rev 2.15.33) la luz DENTRO de una lente, con su forma: la superelipse |x/a|^p + |y/b|^p = 1 (p = 2 elipse,
    p grande rectangulo redondeado) en el plano xy, centrada en c, como una tira aditiva de n vertices con la textura
    radial: el borde de la lente cae en el radio k de la textura (k = .5: el centro lleno y el borde a ~1/4), asi que
    se ve la lente encendida entera con el borde suave y nada fuera de ella"""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / n
    cx, sy = np.cos(t), np.sin(t)
    ex = np.sign(cx) * np.abs(cx) ** (2 / p); ey = np.sign(sy) * np.abs(sy) ** (2 / p)
    o = [0, 1]; i, j = 2, n - 1                                 # orden de tira de un poligono convexo: 0 1 n-1 2 n-2 ...
    while i <= j:
        o.append(j); j -= 1
        if i <= j: o.append(i); i += 1
    c = np.asarray(c, float)
    P = np.stack([c[0] + a * ex, c[1] + b * ey, np.full(n, c[2])], -1)[o]
    uv = np.stack([.5 + .5 * k * ex, .5 - .5 * k * ey], -1)[o]
    model.malla(2, luz, P, color, uv=uv, **kw)


def faros(model, tex, luz, lados=8):
    """los cuatro faros: lente con textura y, de noche con los faros puestos (G_FARO), su luz aditiva"""
    ang = np.linspace(0, 2 * np.pi, lados + 1)
    for s in (-1, 1):
        for x, z in FAROS:
            c = np.array([s * x, yk(z), zk(Z_FARO)])
            # (Rev 2.15.36) la lente un 8 % mayor y 6 mm mas al fondo: el borde, metido en el aro del kit (los de dentro
            # quedaban 1,3 cm sueltos tras reducir el aro)
            cl, rl = c + (0, 0, LENTE_FONDO), R_FARO * 1.08
            P, uv = [], []
            for a in ang:
                P += [cl, cl + (rl * np.cos(a), rl * np.sin(a), 0)]
                uv += [(.5, .5), (.5 + .47 * np.cos(a), .5 - .47 * np.sin(a))]
            model.malla(0, tex, P, 0xffffffff, uv=np.array(uv))
            _halo(model, luz, c + (0, 0, -.012), (1.4 * R_FARO, 0, 0), (0, 1.4 * R_FARO, 0), 0xfffff4d8, grupo=native.G_FARO)
        # la luz de posicion / intermitente del paragolpes: lente ambar y, de noche, encendida (grupo 8)
        x0, x1, y0, y1, z = s * xk(9897.6), s * xk(9908.0), yk(140.6), yk(148.2), zk(979.0)
        q = [(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)]
        native._cuad(model, 0, -1, q, 0xffc8842a)
        _forma(model, luz, ((x0 + x1) / 2, (y0 + y1) / 2, z - .004), abs(x1 - x0) / 2, (y1 - y0) / 2, 0xffd87818, p=4.0, n=8,
               grupo=native.G_NOCHE_SIEMPRE)


# (Rev 2.15.36, maqueta de metal) los antiniebla ambar: en los dos huecos redondos de cada extremo del paragolpes de
# debajo (frontgrill3, cromado), x e y del centro del hueco y z de la cara de delante del paragolpes alli (medidos en el
# kit); la lente, 4 mm por delante de esa cara (asoma, como en la maqueta: metida en el hueco no se veia, la tapaba el
# paragolpes reducido) y con el radio del hueco mas el canto del aro
ANTINIEBLA = ((.624, .343, -2.633), (.900, .341, -2.622))
R_ANTINIEBLA, ASOMA, R_ARO = .050, .004, .060
AMBAR, AMBAR_LUZ = (240, 170, 30), 0xffd88a18


def antiniebla(model, luz, env_cromo, lados=8, carcasa=True, brillo=True):
    """(Rev 2.15.36) los cuatro antiniebla ambar: una lente plana delante de cada hueco del paragolpes de debajo (a
    ASOMA de su cara: toca el cromo, nada flota), con su luz difuminada DENTRO de la lente (_forma, solo con los faros
    puestos: G_FARO) y, con carcasa, el aro cromado alrededor (env_cromo: el mapa de reflejo nitido de los cromos)"""
    t = np.linspace(0, 2 * np.pi, lados, endpoint=False)
    o = [0, 1]; i, j = 2, lados - 1                             # orden de tira de un poligono convexo
    while i <= j:
        o.append(j); j -= 1
        if i <= j: o.append(i); i += 1
    for s in (-1, 1):
        for x, y, zf in ANTINIEBLA:
            c = np.array([s * x, y, zf - ASOMA])
            P = np.stack([c[0] + R_ANTINIEBLA * np.cos(t), c[1] + R_ANTINIEBLA * np.sin(t), np.full(lados, c[2])], -1)[o]
            k = .84 + .24 * np.sin(t[o])                        # la lente, mas clara arriba (el cristal tallado)
            model.malla(0, -1, P, np.array([native._rgb(AMBAR, f) for f in k], np.uint32))
            if brillo:
                _forma(model, luz, c + (0, 0, -.003), R_ANTINIEBLA * .9, R_ANTINIEBLA * .9, AMBAR_LUZ, p=2.0, n=lados,
                       grupo=native.G_FARO)
            if carcasa:
                ang = np.linspace(0, 2 * np.pi, lados + 1)
                Q, N = [], []
                for a in ang:
                    d = np.array([np.cos(a), np.sin(a), 0])
                    Q += [c + d * R_ARO + (0, 0, ASOMA * .5), c + d * R_ANTINIEBLA * .97 + (0, 0, -.002)]
                    N += [d * .5 + (0, 0, -.87)] * 2
                model.malla(0, env_cromo, np.array(Q), 0xfff0f0f0, esp=(2, -1, 0xff6c7076), N=np.array(N))


def pilotos(model, luz):
    """posicion (G_NOCHE) y freno (G_FRENO) en las lentes rojas del kit, vistos desde atras: la bala de cada aleta
    (topfront1: capsula de 15 x 7,1 del kit) y el piloto del paragolpes (tailightbot1: rectangulo redondeado de
    14,9 x 16,7). (Rev 2.15.33) La luz va DENTRO de cada lente, con su forma (_forma), y encima el resplandor del
    freno: un disco de la textura radial centrado en la lente y poco mayor que ella. Antes, cuadros de 1,25 a 1,9
    veces la lente y un plano lateral de 0,3 m que iluminaba la aleta: rectangulos y manchas fuera de las lentes"""
    for s in (-1, 1):
        for (x0, x1, z0, z1, y, p) in ((9774.1, 9789.1, 188.2, 195.3, 510.0, 2.0), (9773.7, 9788.7, 148.8, 165.5, 501.6, 3.5)):
            xa, xb = s * xk(x0), s * xk(x1)
            ya, yb = yk(z0), yk(z1)
            z = zk(y) + .004                                    # (justo detras de la cara trasera: la de la bala; la del
                                                                #  piloto, detras del aro cromado tailightbot, que la tapaba)
            cx, cy = (xa + xb) / 2, (ya + yb) / 2
            w, h = abs(xb - xa) / 2, (yb - ya) / 2
            if p == 2.0:                                        # la capsula: rectangulo de puntas redondas
                _forma(model, luz, (cx, cy, z), w, h, 0xff780a08, p=3.0, n=10, grupo=native.G_NOCHE)
                _forma(model, luz, (cx, cy, z), w, h, 0xffff2414, p=3.0, n=10, grupo=native.G_FRENO)
            else:
                _forma(model, luz, (cx, cy, z), w, h, 0xff780a08, p=p, n=12, grupo=native.G_NOCHE)
                _forma(model, luz, (cx, cy, z), w, h, 0xffff2414, p=p, n=12, grupo=native.G_FRENO)
            # el resplandor del freno: disco radial centrado, 1,3 veces la lente (GUIA_RENDER 3: como mucho 1,3)
            _halo(model, luz, (cx, cy, z + .004), (w * 1.3, 0, 0), (0, h * 1.3, 0), HALO_FRENO, grupo=native.G_FRENO)
            if p == 2.0:                                        # la bala, tambien en 3/4: un plano a 45 grados por fuera,
                d = np.array([s * .7071, 0, .7071]) * w * 1.3   # centrado en la lente y del mismo tamano (sin retraso)
                _halo(model, luz, (cx, cy, z + .004), d, (0, h * 1.3, 0), HALO_FRENO, grupo=native.G_FRENO)


# ------------------------------------------------------------------ luces del techo (KIT1)
def _lente(model, x0, x1, y0, y1, z0, z1, canal, luz=None):
    """un tramo de barra de luces: la lente (caja sin fondo) cuyo color pone la demo con el canal. (Rev 2.15.33) Con
    una fila de vertices en medio de las caras de delante y de detras, mas encendida (ganancia 255) que el borde de
    abajo (110) y el de arriba (215): una banda de luz dentro de la propia lente en vez de un bloque de color liso;
    y sin halo (el de antes, 1,5 veces el alto de la lente por encima y por debajo, se salia de la barra: el halo
    radial queda para los focos redondos, _tambor)"""
    ym = y0 + (y1 - y0) * .45
    P = [(x0, y0, z0), (x1, y0, z0), (x0, ym, z0), (x1, ym, z0), (x0, y1, z0), (x1, y1, z0),
         (x0, y1, z1), (x1, y1, z1), (x0, ym, z1), (x1, ym, z1), (x0, y0, z1), (x1, y0, z1)]
    g = [110, 110, 255, 255, 215, 215, 215, 215, 255, 255, 110, 110]
    model.malla(0, -1, P, AZUL_OFF, kit=([canal] * 12, g, AZUL_ON, AZUL_OFF))
    for x in (x0, x1):
        q = [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)]
        native._cuad(model, 0, -1, q, AZUL_OFF, kit=([canal] * 4, [200] * 4, AZUL_ON, AZUL_OFF))
    if luz is not None:
        _banda(model, luz, x0, x1, y0, y1, z0, z1, canal)


def _banda(model, luz, x0, x1, y0, y1, z0, z1, canal, crece=.30):
    """(ronda 3b, GUIA_RENDER 3: "la barra entera se lee como luz") la luz aditiva de un tramo de barra: una banda con
    la textura radial tomada por su eje (u = 0,5; v de 0 a 1 a traves de la cara), asi que lleva un nucleo brillante a
    lo largo de la barra y bordes que caen a negro; en la cara de delante, en la de arriba y en la de detras, `crece`
    mas alta que la lente (repartido arriba y abajo) y un pelo por fuera. En UNA tira (caras unidas por triangulos
    degenerados: 16 vertices). Apagada, negra (aditiva: no suma)"""
    e = .004
    h = (y1 - y0) * crece / 2; d = (z1 - z0) * crece / 2
    a, b = min(x0, x1) + .01, max(x0, x1) - .01                 # (sin pisar el modulo central ni los focos)
    zf, zt = min(z0, z1) - e, max(z0, z1) + e
    caras = ([(a, y1 + h, zf), (b, y1 + h, zf), (a, y0 - h, zf), (b, y0 - h, zf)],           # delante (z menor)
             [(a, y1 + e, zt + d), (b, y1 + e, zt + d), (a, y1 + e, zf - d), (b, y1 + e, zf - d)],   # arriba
             [(a, y0 - h, zt), (b, y0 - h, zt), (a, y1 + h, zt), (b, y1 + h, zt)])           # detras
    P, uv = [], []
    for k, q in enumerate(caras):
        t = [(.5, 0.0), (.5, 0.0), (.5, 1.0), (.5, 1.0)]
        if k:
            P += [P[-1], q[0]]; uv += [uv[-1], t[0]]
        P += q; uv += t
    n = len(P)
    model.malla(2, luz, P, 0xff000000, uv=np.array(uv), kit=([canal] * n, [255] * n, HALO_BARRA, 0xff000000))


def barras(model, luz, ligero):
    """las dos barras de luces azules (delante y detras del techo): cada mitad con su canal, alternas, y la de detras
    al reves que la de delante; base oscura bajo la lente"""
    for (y0k, y1k, z0k, z1k, ancho, orden) in ((788.6, 805.4, 233.8, 244.0, .70, (CAN_IZQ, CAN_DER)),
                                              (589.0, 611.8, 238.6, 247.0, .68, (CAN_DER, CAN_IZQ))):
        za, zb = zk(y1k), zk(y0k)
        ya, yb = yk(z0k), yk(z1k)
        # (la base, hasta dentro del techo; Rev 2.15.36: hasta debajo de los focos de los extremos, que quedaban 2,5-3,9 cm
        # por fuera de ella, en el aire)
        xb = ancho + BASE_FOCO
        _caja(model, -xb, xb, ya - .13, ya, za - .01, zb + .01, (40, 42, 46), 'xXzZ')
        _caja(model, -.03, .03, ya, yb, za, zb, (210, 212, 216), 'zZY')         # el modulo central claro
        tramos = [(-ancho, -.03, orden[0]), (.03, ancho, orden[1])]
        if not ligero:                                          # cuatro tramos: los de fuera y los de dentro
            m = ancho * .52
            tramos = [(-ancho, -m, orden[0]), (-m, -.03, CAN_BALIZA_A), (.03, m, CAN_BALIZA_B), (m, ancho, orden[1])]
        for x0, x1, canal in tramos:
            _lente(model, x0, x1, ya, yb, za, zb, canal, luz)


BASE_FOCO = .11                     # (Rev 2.15.36) m que la base de cada barra sigue por fuera, bajo el foco del extremo
HALO_FRENO = 0xfff0200c             # (ronda 3b) el resplandor del freno (antes 0x600a08: se veia flojo desde la persecucion)
ROJO_ON, ROJO_OFF, HALO_ROJO = 0xffff5038, 0xff5a0a08, 0xffe02810


def _tambor(model, luz, cx, cz, y0, y1, r, canal, lados, on, off, halo, planos=3):
    ang = np.linspace(0, 2 * np.pi, lados + 1)
    P = []
    for a in ang:
        P += [(cx + r * np.cos(a), y0, cz + r * np.sin(a)), (cx + r * .8 * np.cos(a), y1, cz + r * .8 * np.sin(a))]
    n = len(P)
    model.malla(0, -1, P, off, kit=([canal] * n, [170, 255] * (n // 2), on, off))
    P = []
    for a in ang:
        P += [(cx, y1 + .01, cz), (cx + r * .8 * np.cos(a), y1, cz + r * .8 * np.sin(a))]
    model.malla(0, -1, P, off, kit=([canal] * n, [255] * n, on, off))
    # (Rev 2.15.33, GUIA_RENDER 3) el halo radial del foco, 1,45 veces su radio: tres planos verticales a 0, 60 y 120
    # grados por su eje y un disco horizontal sobre la tapa (la camara alta), en UNA tira (quads unidos por triangulos
    # degenerados: 22 vertices, una malla). Antes dos planos verticales en cruz de 2,4 veces el radio
    yc, w, hv = (y0 + y1) / 2, r * 1.45, (y1 - y0) * .75
    quads = []
    for g in np.arange(planos) * np.pi / planos:      # (Rev 2.15.36: en el ligero, 2 planos a 90 grados)
        e = np.array([np.cos(g), 0, np.sin(g)]) * w; c = np.array([cx, yc, cz]); v = np.array([0, hv, 0])
        quads.append([c - e + v, c + e + v, c + e - v, c - e - v])
    c = np.array([cx, y1 + .012, cz])
    quads.append([c + (-w, 0, -w), c + (w, 0, -w), c + (w, 0, w), c + (-w, 0, w)])
    P, uv = [], []
    for k, q in enumerate(quads):
        o = [q[0], q[1], q[3], q[2]]; t = [UVQ[0], UVQ[1], UVQ[3], UVQ[2]]
        if k: P += [P[-1], o[0]]; uv += [uv[-1], t[0]]
        P += o; uv += t
    n = len(P)
    model.malla(2, luz, P, 0xff000000, uv=np.array(uv), kit=([canal] * n, [255] * n, halo, 0xff000000))


def balizas(model, luz, lados=6, planos=3):
    """(fotos del usuario) los focos azules redondos de los extremos de las dos barras (con el canal de su lado), las
    dos luces rojas giratorias sobre la baca (alternas, entre los destellos azules) y la luz azul pequena de cada
    aleta delantera, junto al parabrisas"""
    for (yk_, z0, z1, x, orden) in ((797.0, 232.0, 245.5, .80, (CAN_IZQ, CAN_DER)), (600.4, 236.6, 248.5, .78, (CAN_DER, CAN_IZQ))):
        for s, canal in zip((-1, 1), orden):
            _tambor(model, luz, s * x, zk(yk_), yk(z0), yk(z1), .075, canal, lados, AZUL_ON, AZUL_OFF, HALO_AZUL, planos)
    for x, yk_, canal in ((-.30, 770.0, CAN_BALIZA_A), (.34, 752.0, CAN_BALIZA_B)):
        _tambor(model, luz, x, zk(yk_), yk(262.0), yk(276.0), .085, canal, lados, ROJO_ON, ROJO_OFF, HALO_ROJO, planos)
    for s, canal in ((-1, CAN_IZQ), (1, CAN_DER)):
        _tambor(model, luz, s * abs(xk(9785.3)), zk(853.5), yk(190.0), yk(198.5), .05, canal, max(4, lados - 2), AZUL_ON, AZUL_OFF, HALO_AZUL, planos)


# ------------------------------------------------------------------ emblema y matriculas
EMBLEMAS = ('generico', 'aro', 'ninguno')


def emblema_rgba(tipo='generico', n=64):
    """el emblema generico, dibujado aqui: aro rojo con su barra diagonal sobre un circulo blanco ('aro': sin la
    barra). RGBA (n, n, 4), transparente fuera. El emblema del usuario entra como PNG: emblema_png()."""
    from PIL import Image, ImageDraw
    m = n * 8
    u = m / 100.0
    im = Image.new('RGBA', (m, m), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((4 * u, 4 * u, 96 * u, 96 * u), fill=(246, 246, 242, 255))
    mask = Image.new('L', (m, m), 0); dm = ImageDraw.Draw(mask)
    dm.ellipse((3 * u, 3 * u, 97 * u, 97 * u), fill=255)
    dm.ellipse((15 * u, 15 * u, 85 * u, 85 * u), fill=0)
    if tipo == 'generico':
        dm.line((22 * u, 22 * u, 78 * u, 78 * u), fill=255, width=int(11 * u))
    im.paste((206, 20, 26, 255), (0, 0), mask)
    return np.asarray(im.resize((n, n), Image.Resampling.LANCZOS))


def emblema_png(ruta, n=128):
    """el emblema del usuario (su logotipo: un PNG que no va al repositorio, como el de las vallas) preparado para el
    coche: fuera el fondo blanco de alrededor (relleno desde los bordes de la imagen: el blanco de dentro del aro y el
    del personaje se conservan), recorte a su caja, cuadrado y reduccion a n x n con el alfa premultiplicado (sin halo
    blanco en el borde; el contorno negro aguanta). RGBA (n, n, 4)"""
    from PIL import Image
    from scipy import ndimage
    a = np.asarray(Image.open(ruta).convert('RGBA')).astype(np.float64)
    claro = (a[..., :3].min(-1) > 236) | (a[..., 3] < 16)
    lab, _ = ndimage.label(claro)
    borde = np.unique(np.concatenate((lab[0], lab[-1], lab[:, 0], lab[:, -1])))
    fondo = np.isin(lab, borde[borde > 0])
    fondo = ndimage.binary_dilation(fondo, iterations=2)       # (el filo claro del antialias del contorno)
    alfa = np.where(fondo, 0.0, a[..., 3])
    ys, xs = np.nonzero(alfa > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    lado = max(y1 - y0, x1 - x0) + 8
    pm = np.zeros((lado, lado, 4))
    oy, ox = (lado - (y1 - y0)) // 2, (lado - (x1 - x0)) // 2
    pm[oy:oy + y1 - y0, ox:ox + x1 - x0, 3] = alfa[y0:y1, x0:x1]
    pm[oy:oy + y1 - y0, ox:ox + x1 - x0, :3] = a[y0:y1, x0:x1, :3] * (alfa[y0:y1, x0:x1, None] / 255.0)
    canales = [np.asarray(Image.fromarray(pm[..., k].astype(np.float32), 'F').resize((n, n), Image.Resampling.LANCZOS)) for k in range(4)]
    al = np.clip(canales[3], 0, 255)
    rgb = np.stack(canales[:3], -1) / np.maximum(al[..., None] / 255.0, 1e-3)
    return np.dstack((np.clip(rgb, 0, 255), al)).round().astype(np.uint8)


EMBLEMA_SOBRE = .003


def chapa_x(model, y, z, lado, puerta=None):
    """(Rev 2.15.36) la x de la cara mas de fuera (lado +-1) de la pieza 0 y la puerta (pieza 2, en su sitio con el
    pivote `puerta`) del modelo en construccion en la recta horizontal (y, z); None si no hay"""
    T = []
    for m in model.mallas:
        p = m['nodo'] >> 8
        if p not in (0, 2) or len(m['v']) < 3 or m['lista'] == 2 or m['kit'] is not None:
            continue
        v = m['v']; P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
        if p == 2:
            if puerta is None:
                continue
            P = P + puerta
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
    T = np.concatenate(T)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    n = np.cross(b - a, c - a)
    d1 = (b[:, 1] - a[:, 1]) * (z - a[:, 2]) - (b[:, 2] - a[:, 2]) * (y - a[:, 1])
    d2 = (c[:, 1] - b[:, 1]) * (z - b[:, 2]) - (c[:, 2] - b[:, 2]) * (y - b[:, 1])
    d3 = (a[:, 1] - c[:, 1]) * (z - c[:, 2]) - (a[:, 2] - c[:, 2]) * (y - c[:, 1])
    ok = (((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))) & (np.abs(n[:, 0]) > 1e-12)
    if not ok.any():
        return None
    xs = a[ok, 0] - (n[ok, 1] * (y - a[ok, 1]) + n[ok, 2] * (z - a[ok, 2])) / n[ok, 0]
    xs = xs[xs * lado > .5]
    return float((xs * lado).max() * lado) if len(xs) else None


def emblemas(model, rgba, puerta=None):
    """el emblema (RGBA con alfa; None: ninguno) en las dos puertas delanteras (donde el kit trae el relieve 'sign') y,
    mas grande, en el porton trasero, a la izquierda (fotos del usuario). Una sola textura con alfa para los tres; en
    cada lado se lee al derecho (no en espejo), con lo de arriba arriba."""
    if rgba is None:
        return
    tex = model.textura_rgba('emblema', rgba, 2, 2)
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    d = 16.0 * E
    cy, cz = yk(163.6), zk(812.6)
    for s in (-1, 1):
        # (Rev 2.15.36, "nada flotante") una rejilla de 3 x 3 puntos pegada a la chapa de la puerta reducida (EMBLEMA_SOBRE
        # por fuera de ella, medido con rectas horizontales contra el modelo en construccion; la puerta derecha, en su
        # pieza 2). Antes un cuadro plano en el x del relieve del kit, hasta 4 cm por fuera de la chapa reducida
        x0 = s * (abs(xk(9775.1)) + .012)
        ys, zs = np.linspace(cy + d, cy - d, 3), np.linspace(cz + s * d, cz - s * d, 3)
        G = np.zeros((3, 3, 3)); UV = np.zeros((3, 3, 2))
        for i, y in enumerate(ys):
            for j, z in enumerate(zs):
                xc = chapa_x(model, y, z, s, puerta)
                G[i, j] = (x0 if xc is None else xc, y, z)
                UV[i, j] = (j / 2, i / 2)
        # lo que la chapa asoma entre los puntos (7 x 7 muestras contra la interpolacion de la rejilla): la rejilla, por
        # encima de todo con EMBLEMA_SOBRE de margen (si no, la chapa tapaba trozos del emblema)
        asoma = 0.0
        for u in np.linspace(0, 1, 7):
            for w in np.linspace(0, 1, 7):
                y, z = ys[0] + (ys[-1] - ys[0]) * u, zs[0] + (zs[-1] - zs[0]) * w
                xc = chapa_x(model, y, z, s, puerta)
                if xc is None:
                    continue
                fi, fj = u * 2, w * 2; i0, j0 = min(int(fi), 1), min(int(fj), 1); a, b = fi - i0, fj - j0
                xg = (G[i0, j0, 0] * (1 - a) * (1 - b) + G[i0 + 1, j0, 0] * a * (1 - b) + G[i0, j0 + 1, 0] * (1 - a) * b +
                      G[i0 + 1, j0 + 1, 0] * a * b)
                asoma = max(asoma, (xc - xg) * s)
        G[..., 0] += s * (asoma + EMBLEMA_SOBRE)
        for i in range(2):
            P = np.stack((G[i + 1], G[i]), 1).reshape(-1, 3); T = np.stack((UV[i + 1], UV[i]), 1).reshape(-1, 2)
            if puerta is not None and s > 0:                    # el de la puerta derecha, con ella (pieza 2)
                model.malla(2, tex, P - puerta, 0xffffffff, uv=T, pieza=2)
            else:
                model.malla(2, tex, P, 0xffffffff, uv=T)
    d = 20.0 * E
    cy, z = yk(170.0), zk(519.6) + .012
    q = [(-.27 - d, cy + d, z), (-.27 + d, cy + d, z), (-.27 + d, cy - d, z), (-.27 - d, cy - d, z)]
    native._cuad(model, 2, tex, q, 0xffffffff, uv)


def matricula_rgba(texto='BLOSTE-1', w=128, h=32):
    """la matricula, dibujada aqui: placa naranja con borde y letras azul oscuro (128 x 32: la placa es de 2:1 y cada
    texel queda el doble de alto)"""
    from PIL import Image, ImageDraw
    import fuentes
    e = 4
    im = Image.new('RGBA', (256 * e, 128 * e), '#eda321')
    dib = ImageDraw.Draw(im)
    dib.rounded_rectangle((5 * e, 5 * e, 251 * e, 123 * e), radius=10 * e, outline='#1b2a5c', width=3 * e)
    f = fuentes.cargar('DejaVuSans-Bold.ttf', 60 * e)
    l, t, r, b = f.getbbox(texto)
    masc = Image.new('L', (r - l, b - t)); ImageDraw.Draw(masc).text((-l, -t), texto, font=f, fill=255)
    masc = masc.resize((226 * e, 74 * e), Image.Resampling.LANCZOS)
    im.paste('#1b2a5c', (15 * e, 27 * e), masc)
    return np.asarray(im.resize((w, h), Image.Resampling.LANCZOS))


def matriculas(model, texto):
    """delante (en el sitio del portamatriculas del kit, 'np') y detras (centrada en el paragolpes)"""
    tex = model.textura_rgba('matricula ' + texto, matricula_rgba(texto), 0, 1)
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    a, h = .1525, .076
    cy, z = yk(143.7), zk(982.6) - .006
    native._cuad(model, 0, tex, [(a, cy + h, z), (-a, cy + h, z), (-a, cy - h, z), (a, cy - h, z)], 0xffffffff, uv)
    cy, z = yk(146.0), zk(503.3) + .008
    native._cuad(model, 0, tex, [(-a, cy + h, z), (a, cy + h, z), (a, cy - h, z), (-a, cy - h, z)], 0xffffffff, uv)


# ------------------------------------------------------------------ la escalera y las mangueras, pegadas al costado
# el costado tras la puerta central (semiancho en unidades del kit, z del kit), del estribo al techo: medido en topback
PERFIL = [(81.6, 140.0), (83.6, 156.0), (82.6, 179.0), (80.2, 187.0), (70.2, 195.0), (66.0, 218.0), (65.0, 227.0),
          (57.6, 235.2), (46.0, 238.6)]


def _camino(lado, y, fuera, z0=140.0, z1=238.6):
    """el perfil del costado (lado +-1) en la y del kit, `fuera` m por fuera de la chapa, entre dos alturas del kit"""
    pts = [(dx, z) for dx, z in PERFIL if z0 <= z <= z1]
    P = np.array([(lado * (dx * E), yk(z), zk(y)) for dx, z in pts])
    # la normal hacia fuera en el plano x-y
    t = np.gradient(P[:, :2], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.column_stack((t[:, 1], -t[:, 0])) * lado
    n[n[:, 0] * lado < 0] *= -1
    P[:, :2] += n * fuera
    return P


def _alma(model, P, lado, hondo=.07):
    """una cinta oscura del eje de un tubo pegado al costado hacia dentro de la chapa: entre el tubo y la chapa no se
    ve el fondo desde ninguna vista"""
    Q = P.copy(); Q[:, 0] -= lado * hondo
    model.malla(0, -1, np.stack((P, Q), 1).reshape(-1, 3), NEGRO)


def _tubo(model, P, radio, lados, color, tex=-1, paso=None):
    """un tubo de `lados` caras a lo largo del camino P, con la luz por caras. tex/paso: (Rev 2.15.35) una textura que
    se repite cada `paso` m a lo largo del camino (v = largo / paso; u en medio): el corrugado de las mangueras sin un
    vertice mas"""
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = np.cross(t, [0, 0, 1.0]); u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9)
    w = np.cross(t, u)
    ang = np.linspace(0, 2 * np.pi, lados + 1)
    for j in range(lados):
        na = u * np.cos(ang[j]) + w * np.sin(ang[j]); nb = u * np.cos(ang[j + 1]) + w * np.sin(ang[j + 1])
        cols = []
        for nn in (na, nb):
            l = np.clip(.60 + .40 * (nn @ native.LUZ), .3, 1.1)
            c = np.clip(np.rint(l[:, None] * np.asarray(color, float)), 0, 255).astype(np.uint32)
            cols.append(0xff000000 | (c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2])
        Q = np.stack((P + radio * na, P + radio * nb), 1).reshape(-1, 3)
        if tex >= 0:
            v = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)))) / paso
            uv = np.stack((np.column_stack((np.full(len(P), .25), v)), np.column_stack((np.full(len(P), .75), v))), 1).reshape(-1, 2)
            model.malla(0, tex, Q, np.stack(cols, 1).reshape(-1), uv=uv)
        else:
            model.malla(0, -1, Q, np.stack(cols, 1).reshape(-1))


def escalera(model, ligero):
    """la escalera en el lado DERECHO, tras la puerta central, del estribo a la baca (fotos del usuario: negra). El kit
    la trae en el izquierdo, separada del costado; aqui va pegada al costado y al techo (hundida 1 cm: entre ella y la
    chapa no se ve el fondo): dos largueros y los peldanos"""
    col = (62, 64, 68)                                          # (Rev 2.15.35) gris metal oscuro: en negro era un agujero
    g = .014
    rails = [_camino(1, y, g - .01) for y in (648.2, 670.6)]
    for P in rails:
        _tubo(model, P, g, 4, col)
    for P in rails:
        _alma(model, P, 1)
    A, B = rails
    L = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))))
    for s in (np.linspace(.06, .80, 5) if ligero else np.linspace(.05, .82, 7)):
        k = np.searchsorted(L, s * L[-1]) - 1; f = (s * L[-1] - L[k]) / (L[k + 1] - L[k])
        a = A[k] + (A[k + 1] - A[k]) * f; b = B[k] + (B[k + 1] - B[k]) * f
        d = (A[k + 1] - A[k]) / np.linalg.norm(A[k + 1] - A[k]) * g * .8
        fuera, dentro = np.array((.012, 0, 0)), np.array((-.06, 0, 0))
        # el peldano: su frente y su huella (hasta dentro de la chapa: desde arriba no queda hueco entre largueros)
        native._cuad(model, 0, -1, [a - d + fuera, b - d + fuera, b + d + fuera, a + d + fuera], native._rgb(col, 1.3))
        native._cuad(model, 0, -1, [a + fuera, b + fuera, b + dentro, a + dentro], native._rgb(col, 1.0))


AZUL_MANGUERA = (52, 112, 222)                  # (Rev 2.15.35) el azul vivo de la maqueta (antes 36, 70, 170)
PASO_CORRUGADO = .042                           # m entre dos anillos del corrugado (la maqueta: unos 30 en la manguera)


def textura_corrugado(model):
    """(Rev 2.15.35) un anillo del corrugado de las mangueras: 8 x 16 RGB565, claro en la cresta y oscuro en el valle
    (el color lo pone el vertice: MODULATE); se repite a lo largo del tubo (_tubo, paso)"""
    v = (np.arange(16) + .5) / 16
    g = 150 + 105 * np.cos(2 * np.pi * (v - .5)) ** 2
    g = np.where(np.abs(v - .5) >= .35, 112, g)
    a = np.full((16, 8, 4), 255, np.uint8); a[..., :3] = np.clip(g, 0, 255)[:, None, None]
    return model.textura_rgba('corrugado ecto', a, 0, 1)


def mangueras(model, ligero):
    """(fotos del usuario) las dos mangueras azules que bajan del techo por el costado izquierdo y la gris del derecho,
    junto a la escalera; pegadas a la chapa (el kit las trae colgando, separadas). (Rev 2.15.35) Las azules, corrugadas
    (textura_corrugado) y del azul de la maqueta"""
    lados = 4 if ligero else 5
    tex = textura_corrugado(model)
    for y in (619.0, 631.5):
        P = _camino(-1, y, .030, z0=166.0)
        _tubo(model, P, .045, lados, AZUL_MANGUERA, tex, PASO_CORRUGADO); _alma(model, P, -1)
    P = _camino(-1, 625.2, .03, z0=150.0, z1=180.0)
    _caja(model, P[:, 0].min() - .02, P[:, 0].max() + .09, yk(158.0), yk(167.0), zk(634.5), zk(616.0), (150, 152, 156), 'xYyzZ')
    P = _camino(1, 638.0, .020, z0=150.0)
    _tubo(model, P, .034, lados, (150, 152, 156)); _alma(model, P, 1)


# (Rev 2.15.35) el alma bajo la baca y los zocalos bajo los aparatos (pedestales) sin negro: el alma, en el gris oscuro de
# la baca (de lado se veia una franja negra bajo la plataforma) y los zocalos, en el aluminio del equipo (el bloque negro
# entre los dos tubos rojos era el de tub6)
ALMA_BACA = (48, 50, 54)


def alma_baca(model):
    """el alma oscura bajo la baca (del techo a la plataforma): entre las patas y los largueros no se ve el fondo"""
    _caja(model, -31.5 * E, 31.5 * E, yk(231.0), yk(241.0), zk(771.0), zk(619.5), ALMA_BACA, 'xXYzZ', anillo=True)


def pedestales(model, carpeta, nombres, y_base):
    """bajo cada aparato de la baca que el kit deja en el aire (sobre patas finas), un zocalo oscuro hasta la
    plataforma: entre el aparato y la baca no se ve el fondo"""
    for n in nombres:
        T = ep.lee(carpeta, n).reshape(-1, 3)
        lo, hi = T.min(0), T.max(0)
        if lo[1] <= y_base + .01:
            lo = lo.copy(); lo[1] = y_base + .011
        c, h = (lo + hi) / 2, (hi - lo) * .32
        _caja(model, c[0] - h[0], c[0] + h[0], y_base, c[1], c[2] - h[2], c[2] + h[2], ALMA_EQUIPO, 'xXzZ', anillo=True)


# (Rev 2.15.34, "sombra en el techo") los zocalos del equipo asoman por encima de la plataforma (hasta 13 cm) y por los
# lados: en negro eran los bloques oscuros de detras de las barras. Del gris del aluminio del equipo (a la sombra: el
# anillo lleva un solo tono), con la misma tira de 10 vertices
ALMA_EQUIPO = (176, 180, 184)


def alma_equipo(model):
    """zocalos dentro del equipo de la baca (bajo el plato, el cajon del mastil y las sirenas): no se ve el fondo"""
    for (x0, x1, y0, y1, z0, z1) in ((9848, 9879, 707, 747, 240, 272), (9831, 9874, 628, 653, 240, 280), (9829, 9879, 745, 772, 240, 263),
                                    (9857, 9879, 612, 640, 240, 268), (9825, 9838, 764, 776, 240, 264),
                                    (9826, 9842, 688, 698, 240, 284)):
        _caja(model, xk(x0), xk(x1), yk(z0), yk(z1), zk(y1), zk(y0), ALMA_EQUIPO, 'xXYzZ', anillo=True)


FORRO_HONDO = .035          # m: (Rev 2.15.41) el forro oscuro del habitaculo, por dentro del casco de chapa


def casco(model, V, z_cab0, z_cab1, y_alf, paso=.30, juntas=(865.7, 769.5, 677.9), env=None):
    """el casco interior: por estaciones a lo largo, la envolvente de la carroceria (V: sus vertices, las dos mitades)
    3 cm hacia dentro, del estribo al alfeizar (en el morro y la zaga, hasta arriba y con tapa; en el habitaculo, abierto
    por arriba). Por las juntas entre piezas de la chapa reducida se ve este casco, nunca el fondo.
    (Rev 2.15.41) Con env (la textura del reflejo de la pintura), el casco es CHAPA: la pintura blanca con sus normales
    hacia fuera, como la carroceria. Antes era gris casi negro (30, 31, 34) y, como la envolvente es convexa y la chapa
    reducida no (la cintura, el estribo), por las juntas y donde asomaba por la chapa se veian manchas negras de hasta
    9 dm2 en las puertas y las aletas («huecos negros mal ensamblados»). En el habitaculo, el forro oscuro de antes va
    FORRO_HONDO mas adentro: por los cristales se sigue viendo oscuro; desde fuera, por una junta, se ve la chapa."""
    from scipy.spatial import ConvexHull
    zs = np.arange(zk(962.0), zk(548.0), paso)             # (de detras de la rejilla a delante del porton)
    filas = []
    for z in zs:
        S = V[np.abs(V[:, 2] - z) < paso * .75]
        cab = z_cab0 < z < z_cab1
        centro = S[np.abs(S[:, 0]) < .30]                       # (el capo va mas bajo en el centro que las aletas)
        tope = y_alf - .03 if cab else min(centro[:, 1].max() - .07, y_alf - .03)
        S = S[(S[:, 1] <= tope + .05)]
        H = S[ConvexHull(S[:, :2]).vertices][:, :2]

        def ancho(h):                                           # semiancho de la envolvente a la altura h
            w = 0.0
            for (a, b) in zip(H, np.roll(H, -1, axis=0)):
                if (a[1] - h) * (b[1] - h) <= 0 and a[1] != b[1]:
                    w = max(w, abs(a[0] + (b[0] - a[0]) * (h - a[1]) / (b[1] - a[1])))
            return max(w - (.03 if cab else .07), .05)
        hs = [tope, (tope + .26) / 2, .26]
        fila = [(-ancho(h), h, z) for h in hs] + [(ancho(h), h, z) for h in hs[::-1]]
        filas.append((fila, cab))
    def chapa(P, N):
        if env is None:
            model.malla(0, -1, P, native._rgb((30, 31, 34), 1.0))
        else:
            model.malla(0, env, P, 0xffffffff, esp=(2, 0, 0), N=N)

    def normal(p, tapa=False):
        if tapa:
            return (0.0, 1.0, 0.0)
        n = np.array([np.sign(p[0]), -.35 if p[1] < .30 else 0.0, 0.0])
        return tuple(n / np.linalg.norm(n))
    for (a, ca), (b, cb) in zip(filas, filas[1:]):
        P = [p for q in zip(a, b) for p in q]
        chapa(P, [normal(p) for p in P])
        if env is not None and ca and cb:
            # el forro del habitaculo: el mismo perfil, FORRO_HONDO hacia dentro (y por encima del suelo del casco)
            def dentro(p):
                return (p[0] - np.sign(p[0]) * FORRO_HONDO, max(p[1], .26 + FORRO_HONDO), p[2])
            model.malla(0, -1, [dentro(p) for p in P], native._rgb((30, 31, 34), 1.0))
            model.mallas[-1]['interior'] = True             # (fuera de la prueba de la cascara: conv_ecto1.export)
        if not (ca and cb):                                     # la tapa, fuera del habitaculo
            Q = [a[0], a[-1], b[-1], b[0]]
            if env is None:
                native._cuad(model, 0, -1, Q, NEGRO)
            else:
                native._cuad(model, 0, env, Q, 0xffffffff, esp=(2, 0, 0), N=[normal(p, True) for p in Q])
    for fila, nz in ((filas[0][0], -1.0), (filas[-1][0], 1.0)):    # los extremos
        P = [fila[0], fila[5], fila[1], fila[4], fila[2], fila[3]]
        if env is None:
            model.malla(0, -1, P, NEGRO)
        else:                                                   # (Rev 2.15.41: por el labio del capo se veia negro)
            model.malla(0, env, P, 0xffffffff, esp=(2, 0, 0), N=[(0.0, 0.0, nz)] * 6)
    # las juntas de las puertas: una costilla oscura a 6 mm por dentro de la envolvente, del estribo al alfeizar.
    # (Rev 2.15.41) Con el casco de chapa, sin costillas: eran franjas negras de 3 a 5 cm (hasta 11 dm2 vistas de lado)
    # donde la chapa reducida de las puertas no casa; por esas juntas se ve ahora el casco blanco
    for yj in (juntas if env is None else ()):
        z = zk(yj)
        S = V[np.abs(V[:, 2] - z) < .12]
        S = S[S[:, 1] <= y_alf + .02]
        H = S[ConvexHull(S[:, :2]).vertices][:, :2]
        for s in (-1, 1):
            L = H[H[:, 0] * s > .5]
            L = L[np.argsort(L[:, 1])]
            P = []
            for x, y in L:
                P += [(x - s * .006, y, z - .035), (x - s * .006, y, z + .035)]
            if len(P) >= 4:
                model.malla(0, -1, P, native._rgb((20, 20, 22), 1.0))


Y_BANDEJA_DELANTE = .280


def bandejas(model):
    """entre cada paragolpes (que el kit separa de la carroceria) y la chapa, una bandeja oscura: desde arriba no se ve
    el suelo por la rendija"""
    # (Rev 2.15.36) la de delante, por debajo de los antiniebla (a 0,37 m tapaba su mitad de arriba desde cualquier vista
    # alta: solo asomaban dos rayas ambar)
    for ya, yb, y in ((987.0, 958.0, Y_BANDEJA_DELANTE), (546.0, 501.0, yk(147.0))):
        native._cuad(model, 0, -1, [(-.99, y, zk(ya)), (.99, y, zk(ya)), (.99, y, zk(yb)), (-.99, y, zk(yb))], NEGRO)


# (Rev 2.15.35) la baliza blanca de detras, a la izquierda (tub1a del kit; fotos 01 y 03 y la maqueta): cilindro blanco
# con una franja roja y la lampara roja arriba, con su tapa. De abajo arriba: (fraccion del alto, color)
BALIZA = ((.46, (236, 236, 230)), (.60, (214, 32, 30)), (.80, (236, 236, 230)), (1.0, (222, 40, 34)))


def baliza_trasera(model, carpeta, lados=8):
    """(Rev 2.15.35) la baliza de detras de revolucion en el sitio de tub1a (ya apoyada: ep.ASIENTA): su eje y su radio,
    los del cuerpo del kit (sin la placa de la base); un tramo de tubo por color y la tapa roja"""
    T = ep.lee(carpeta, 'tub1a').reshape(-1, 3)
    lo, hi = T.min(0), T.max(0)
    cuerpo = T[T[:, 1] > lo[1] + .25 * (hi[1] - lo[1])]
    cx, cz = (cuerpo[:, 0].min() + cuerpo[:, 0].max()) / 2, (cuerpo[:, 2].min() + cuerpo[:, 2].max()) / 2
    r = min(cuerpo[:, 0].max() - cuerpo[:, 0].min(), cuerpo[:, 2].max() - cuerpo[:, 2].min()) / 2
    y0, y1 = lo[1], hi[1] - .02
    ang = np.linspace(0, 2 * np.pi, lados + 1)
    n = np.column_stack((np.cos(ang), np.zeros_like(ang), np.sin(ang)))
    ya = y0
    for f, col in BALIZA:
        yb = y0 + f * (y1 - y0)
        P = []
        for a in ang:
            P += [(cx + r * np.cos(a), ya, cz + r * np.sin(a)), (cx + r * np.cos(a), yb, cz + r * np.sin(a))]
        c = _liso_tono(np.repeat(n, 2, axis=0), col)
        model.malla(0, -1, P, c)
        ya = yb
    P = []                                                      # la tapa: un cono bajo hasta el centro
    for a in ang:
        P += [(cx + r * np.cos(a), y1, cz + r * np.sin(a)), (cx, y1 + .02, cz)]
    model.malla(0, -1, P, native._rgb(BALIZA[-1][1], 1.0))
    # (Rev 2.15.36, "nada flotante") el pie: un zocalo de aluminio casi del ancho de la baliza, de dentro de ella a dentro
    # de lo que tiene debajo (la cubierta de lamas, tub1, reducida queda hasta 12 cm por debajo). Un mastil fino dejaba
    # ventanas de fondo entre la baliza, el mastil y la plataforma, y la prueba de huecos las tapaba con parches negros
    yb = suelo_bajo(model, cx, cz, y0, r * .6)
    if yb is not None and yb < y0 - .004:
        h = r * .85
        _caja(model, cx - h, cx + h, yb - .012, y0 + .03, cz - h, cz + h, ALU_MASTIL, 'xXzZ', anillo=True)
    return cx, cz, r, y1 + .02


MASTIL_R, ALU_MASTIL = .016, (170, 174, 178)


def _tris_modelo(model, solo_opaco=True):
    """los triangulos de la pieza 0 del modelo en construccion (sin lo translucido ni lo aditivo ni lo animado)"""
    T = []
    for m in model.mallas:
        if (m['nodo'] >> 8) != 0 or len(m['v']) < 3 or (solo_opaco and (m['lista'] == 2 or m['kit'] is not None)):
            continue
        v = m['v']; P = np.column_stack((v['x'], v['y'], v['z'])).astype(float)
        T.append(np.stack((P[:-2], P[1:-1], P[2:]), axis=1))
    return np.concatenate(T)


def suelo_bajo(model, x, z, y, r=0.0):
    """(Rev 2.15.36) la y de la cara mas alta del modelo en construccion por debajo de y en la vertical de (x, z) (y de
    cuatro puntos a r alrededor: la mas alta de las cinco); None si no hay nada debajo"""
    T = _tris_modelo(model)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    n = np.cross(b - a, c - a)
    mejor = None
    for dx, dz in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
        px, pz = x + dx, z + dz
        d1 = (b[:, 0] - a[:, 0]) * (pz - a[:, 2]) - (b[:, 2] - a[:, 2]) * (px - a[:, 0])
        d2 = (c[:, 0] - b[:, 0]) * (pz - b[:, 2]) - (c[:, 2] - b[:, 2]) * (px - b[:, 0])
        d3 = (a[:, 0] - c[:, 0]) * (pz - c[:, 2]) - (a[:, 2] - c[:, 2]) * (px - c[:, 0])
        ok = (((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))) & (np.abs(n[:, 1]) > 1e-12)
        if not ok.any():
            continue
        yy = a[ok, 1] - (n[ok, 0] * (px - a[ok, 0]) + n[ok, 2] * (pz - a[ok, 2])) / n[ok, 1]
        yy = yy[yy < y - 1e-4]
        if len(yy) and (mejor is None or yy.max() > mejor):
            mejor = float(yy.max())
    return mejor


def mastil(model, x, z, y0, y1, r, lados, color, pie=0.0):
    """(Rev 2.15.36) un tubo vertical de y0 (arriba) a y1 (abajo) con la luz por caras y, con pie, una placa cuadrada de
    medio lado `pie` y 1 cm de alto en su base (los cuatro costados en una tira y la tapa)"""
    ang = np.linspace(0, 2 * np.pi, lados + 1)
    P, N = [], []
    for a in ang:
        P += [(x + r * np.cos(a), y0, z + r * np.sin(a)), (x + r * np.cos(a), y1, z + r * np.sin(a))]
        N += [(np.cos(a), 0, np.sin(a))] * 2
    model.malla(0, -1, P, _liso_tono(np.array(N), color))
    if pie:
        _caja(model, x - pie, x + pie, y1, y1 + .022, z - pie, z + pie, color, 'xXzZY', anillo=True)


def soportes(model, carpeta, nombre, desde=.10, hasta=.90, ancho=.55, color=ALU_MASTIL):
    """(Rev 2.15.36) la cuna de un aparato del techo que el kit deja colgado al lado de la baca (el deposito amarillo,
    baggage6: 4-5 cm de hueco en horizontal hasta la baca y 7 cm por encima del techo): un zocalo macizo de aluminio de
    `ancho` veces el del aparato y de `desde` a `hasta` de su largo, de dentro de el al techo. Con dos patas finas se
    cerraba una ventana de fondo bajo el deposito y la prueba de huecos la tapaba con un parche negro de 26 cm"""
    T = ep.lee(carpeta, nombre).reshape(-1, 3)
    lo, hi = T.min(0), T.max(0)
    c = (lo + hi) / 2
    if (hi[2] - lo[2]) >= (hi[0] - lo[0]):
        x0, x1 = c[0] - ancho * (hi[0] - lo[0]) / 2, c[0] + ancho * (hi[0] - lo[0]) / 2
        z0, z1 = lo[2] + desde * (hi[2] - lo[2]), lo[2] + hasta * (hi[2] - lo[2])
    else:
        z0, z1 = c[2] - ancho * (hi[2] - lo[2]) / 2, c[2] + ancho * (hi[2] - lo[2]) / 2
        x0, x1 = lo[0] + desde * (hi[0] - lo[0]), lo[0] + hasta * (hi[0] - lo[0])
    ys = [suelo_bajo(model, x, z, lo[1] - .003) for x in (x0, x1) for z in (z0, z1)]
    ys = [y for y in ys if y is not None]
    if ys:
        _caja(model, x0, x1, min(ys) - .012, lo[1] + .3 * (hi[1] - lo[1]), z0, z1, color, 'xXzZ', anillo=True)


def _liso_tono(N, rgb):
    """el color con la luz por la normal (como conv_ecto1._liso)"""
    luz = np.clip(.62 + .38 * (N @ native.LUZ), .25, 1)
    c = np.clip(np.rint(luz[:, None] * np.asarray(rgb, float)), 0, 255).astype(np.uint32)
    return 0xff000000 | (c[:, 0] << 16) | (c[:, 1] << 8) | c[:, 2]


CAN_SIRENA = 5          # canal KIT1 de la sirena de arriba: lo enciende demo/main.c solo en el premio de la caza


def sirena(model, luz, sobre=None):
    """la luz de la sirena superior: apagada salvo en el premio de la caza (canal 5). (Rev 2.15.36, "en el techo debes
    unir la sirena con el techo") sobre: (x, z, radio, y de arriba) de la baliza de detras (baliza_trasera); la sirena va
    encima de ella, en su eje y metida 1 cm en su tapa (antes, en el sitio de la antena del kit: 36 cm por encima del
    resto y 5,5 por encima de la baliza, en el aire)"""
    if sobre is None:
        _tambor(model, luz, xk(9827.5), zk(632.2), yk(318.6), yk(327.0), .075, CAN_SIRENA, 6, 0xffff4028, 0xff500a08, 0xffff3010)
        return
    x, z, r, y = sobre
    h = (327.0 - 318.6) * E
    _tambor(model, luz, x, z, y - .012, y - .012 + h, min(.075, r * 1.05), CAN_SIRENA, 6, 0xffff4028, 0xff500a08, 0xffff3010)


def asiento_caza(model, pivots, pieza, asiento, dz=0.0, y_suelo=None, pieza_arma=None):
    """(ronda 3) el asiento del copiloto que sale por el hueco de la puerta de la caza (pieza 3; la demo lo desliza 0,70 m
    a la derecha con la copiloto del juego sentada encima, y lo encoge a un punto con la puerta cerrada): cojin,
    respaldo y el rail que lo saca. El pivote es el sitio de la copiloto (su asiento de la tabla ASNT del modelo mas el
    de la cola KT2, y dz m mas atras: la plaza de atras, junto a la puerta corredera; la demo la lleva alli solo en la
    caza, ECTO_COPILOTO_DZ). y_suelo: el rail baja hasta el suelo de la zona de carga (nada flotante).
    (Rev 2.15.37, la foto 10 del usuario) el asiento es NEGRO, con cojin y respaldo de volumen (cada cara con su tono) y
    un canto gris en el frente del cojin y arriba del respaldo para que se lea de lejos. pieza_arma: el arma
    simplificada (arma()) va en esa pieza con el mismo pivote; la demo la ensena solo con el asiento saliendo o fuera"""
    c = np.array([.33 - asiento[0], .51 + asiento[1], .33 + asiento[2] + dz])
    pivots[pieza, :3] = c
    negro, canto, metal = (46, 46, 50), (92, 92, 98), (96, 98, 102)
    kw = dict(pieza=pieza)
    _caja(model, -.24, .24, -.27, -.15, -.30, .14, negro, 'xXYzZ', anillo=False, **kw)      # el cojin (12 cm)
    _caja(model, -.24, .24, -.15, .36, .11, .21, negro, 'xXYzZ', anillo=False, **kw)       # el respaldo (10 cm de grueso)
    native._cuad(model, 0, -1, [(-.24, -.15, -.302), (.24, -.15, -.302), (.24, -.17, -.302), (-.24, -.17, -.302)], native._rgb(canto), **kw)
    native._cuad(model, 0, -1, [(-.24, .362, .11), (.24, .362, .11), (.24, .362, .13), (-.24, .362, .13)], native._rgb(canto), **kw)
    yr = -.31 if y_suelo is None else min(-.31, y_suelo - .01 - c[1])
    _caja(model, -.95, .10, yr, -.27, -.05, .05, metal, 'XYyzZ', **kw)            # el rail (queda dentro del coche, sobre el suelo)
    if pieza_arma is not None:
        pivots[pieza_arma, :3] = c
        arma(model, pieza_arma)


# (Rev 2.15.37) el arma de la caza, simplificada y generica (nada de la pelicula ni logotipos), relativa al pivote de la
# copiloto: una varita corta en sus manos, a la derecha y por delante del pecho, apuntando adelante; un pie del cojin a la
# empunadura (apoyada: nunca en el aire) y una manguera hasta una caja pequena pegada a la espalda del respaldo. Gris y
# negro, con un detalle ambar en la punta y en la caja
ARMA_PUNTA = (.08, .23, -.66)                   # la punta de la varita: de ahi nace el rayo (demo/main.c ECTO_ARMA_X/Y/Z)


def arma(model, pieza):
    kw = dict(pieza=pieza)
    gris, negro, oscuro, ambar = (118, 120, 126), (40, 40, 44), (64, 66, 70), (214, 150, 40)
    px, py, pz = ARMA_PUNTA
    _caja(model, px - .03, px + .03, py - .03, py + .03, pz + .04, -.20, gris, 'xXYyz', **kw)          # la varita (42 cm)
    _caja(model, px - .02, px + .02, py - .02, py + .02, pz, pz + .04, ambar, 'xXYyz', **kw)            # su punta
    _caja(model, px - .015, px + .015, .09, py - .029, -.31, -.26, negro, 'xXzZ', anillo=True, **kw)    # la empunadura
    _caja(model, px - .01, px + .01, -.16, .091, -.295, -.275, oscuro, 'xXzZ', anillo=True, **kw)      # el pie, del cojin a ella
    _caja(model, -.13, .13, -.08, .24, .209, .31, oscuro, 'xXYzZ', **kw)           # la caja, pegada a la espalda del respaldo
    native._cuad(model, 0, -1, [(.131, .14, .24), (.131, .20, .24), (.131, .20, .28), (.131, .14, .28)], native._rgb(ambar), **kw)
    # la manguera: una cinta de 3 cm de la caja, por fuera del cojin, a la cola de la varita (sin culling: los dos lados)
    P = np.array([(.12, .02, .26), (.27, -.06, .12), (.27, -.06, -.12), (px + .02, py - .02, -.205)])
    h = np.array((0, .015, 0))
    model.malla(0, -1, [q for p in P for q in (p - h, p + h)], native._rgb(negro, 1.2), **kw)
