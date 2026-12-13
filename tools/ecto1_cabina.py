"""Interior del Ecto-1: lo que se ve desde fuera por los cristales (pieza 0: banqueta, salpicadero, volante, suelo,
forro oscuro de las puertas y el equipo de la zona de carga, que son las cajas del kit) y la vista 1 (pieza 13; solo en
el modelo de carrera). (Rev 2.15.36) La vista 1 es una camara de capo (capo_vista: solo el capo y las aletas); la
cabina de antes (cabina(): pieza 13 y el volante movil, pieza 1) ya no se usa: salpicadero con su cuadro, montantes,
cabecero, techo, puertas cerradas hasta las ventanillas, cristales, suelo y el capo que se ve por la luna.
Hecho aqui con las medidas del kit (ejes del juego, morro en -z). La cabina es cerrada: desde el ojo no sale ningun
rayo sin atravesar un cristal (tools/delorean_huecos.py rayos_cabina; tools/pruebas/test_ecto1.py)."""
import numpy as np

import conv_stl_coche as native
import ecto1_piezas as ep
from ecto1_extras import xk, yk, zk, _caja

E = ep.ESCALA
CABINA, VOLANTE = 13, 1
# el ojo de la vista 1 (PARAM.DAT, tools/ecto1_camara.py). (Rev 2.15.36, "que solo se vea el capo") la camara de capo:
# en el centro, 33 cm por delante de la base de la luna y 28 cm por encima del capo de alli; mira al frente, asi que con
# el campo de la vista 1 (85 grados) el borde de delante del capo cae unos 17 grados por debajo del centro y el capo
# ocupa mas o menos el cuarto de abajo de la pantalla. Antes, la cabeza del conductor (-0,385, 1,17, -0,20)
OJO = (0.0, 1.20, -1.25)
OJO_CABINA = (-.385, 1.17, -.20)
# el eje del volante (centro del aro del kit, 'stw') y su inclinacion (rad, giro en x de la pieza 1)
EJE_VOLANTE = np.array([xk(9824.5), yk(184.6), zk(829.6) + .04])
INCLINA = -.62
R_VOLANTE = .195
# el asiento: los ocupantes del 512 BB (modelo 3; tabla ASNT: -0,35 / 0,51 / 0,30 y 0,33 / 0,51 / 0,33) llevados a la
# banqueta delantera del Cadillac (KT2: x hacia fuera de cada uno, y, z)
ASIENTO = (-.035, .24, -.50, 1.0)
TAPIZ = (126, 118, 104)
SALPICADERO = (54, 56, 60)
FORRO = (36, 37, 40)
SUELO = (30, 31, 33)
# cotas (m): alfeizar de las ventanillas, techo por dentro, medio ancho del habitaculo, mampara y fin de la cabina
Y_ALF, Y_TECHO, X_INT, Z_MAMP, Z_FIN = yk(189.8), yk(221.0), .835, zk(848.0), .62
Y_SUELO = yk(150.5)


def _q(model, P4, color, pieza=0, tono=1.0, **kw):
    native._cuad(model, 0, -1, P4, native._rgb(color, tono), pieza=pieza, **kw)


def _aro(model, pieza, centro, radio, grosor, lados, color, inclina=0.0):
    """el aro del volante (una cinta doble: por delante y por el canto), dos radios y el cubo. En la pieza 1 va en el
    marco de su pivote (sin inclinar: la inclina la demo); en la pieza 0, ya inclinado"""
    ang = np.linspace(0, 2 * np.pi, lados + 1)
    c, s = np.cos(inclina), np.sin(inclina)

    def pone(P):
        P = np.asarray(P, float)
        return np.column_stack((P[:, 0], P[:, 1] * c - P[:, 2] * s, P[:, 1] * s + P[:, 2] * c)) + centro

    ext = [(radio * np.cos(a), radio * np.sin(a), 0) for a in ang]
    inte = [((radio - grosor) * np.cos(a), (radio - grosor) * np.sin(a), 0) for a in ang]
    canto = [(radio * np.cos(a), radio * np.sin(a), -grosor) for a in ang]
    model.malla(0, -1, pone([p for q in zip(ext, inte) for p in q]), native._rgb(color, 1.0), pieza=pieza)
    model.malla(0, -1, pone([p for q in zip(ext, canto) for p in q]), native._rgb(color, .7), pieza=pieza)
    g = grosor * .8
    for a in (np.radians(200), np.radians(-20)):
        d = np.array([np.cos(a), np.sin(a), 0]); n = np.array([-d[1], d[0], 0]) * g
        P = [d * .03 - n, d * .03 + n, d * (radio - grosor) + n, d * (radio - grosor) - n]
        native._cuad(model, 0, -1, pone(P), native._rgb(color, .9), pieza=pieza)
    P = [(-.05, .05, .004), (.05, .05, .004), (.05, -.05, .004), (-.05, -.05, .004)]
    native._cuad(model, 0, -1, pone(P), native._rgb((150, 152, 156), 1.0), pieza=pieza)


def _banqueta(model):
    """la banqueta delantera corrida del kit ('frontseat'): cojin y respaldo algo tumbado"""
    x = abs(xk(9792.2)) - .02
    y0, y1, y2 = yk(139.0), yk(162.0), yk(194.6)
    z0, z1, z2 = zk(817.0), zk(781.0), zk(770.0)
    _q(model, [(-x, y1, z0), (x, y1, z0), (x, y1 + .02, z1 - .06), (-x, y1 + .02, z1 - .06)], TAPIZ, tono=1.0)      # el cojin
    _q(model, [(-x, y0, z0 - .01), (x, y0, z0 - .01), (x, y1, z0), (-x, y1, z0)], TAPIZ, tono=.62)                 # su frente
    _q(model, [(-x, y1, z1 - .07), (x, y1, z1 - .07), (x, y2, z1 + .03), (-x, y2, z1 + .03)], TAPIZ, tono=.86)     # el respaldo
    _q(model, [(-x, y2, z1 + .03), (x, y2, z1 + .03), (x, y2 - .02, z2), (-x, y2 - .02, z2)], TAPIZ, tono=1.05)    # su canto
    _q(model, [(-x, y2 - .02, z2), (x, y2 - .02, z2), (x, y0, z2), (-x, y0, z2)], TAPIZ, tono=.55)                 # la espalda
    for s in (-1, 1):
        _q(model, [(s * x, y0, z0), (s * x, y1, z0), (s * x, y1, z2), (s * x, y0, z2)], TAPIZ, tono=.7)
        _q(model, [(s * x, y1, z1 - .07), (s * x, y2, z1 + .03), (s * x, y2 - .02, z2), (s * x, y1, z2)], TAPIZ, tono=.7)


def _perfil_salpicadero():
    """(y, z) del salpicadero de delante (bajo la luna) atras y abajo: tablero, visera, frente y bajo"""
    return [(yk(189.6), zk(866.0)), (yk(194.2), zk(848.0)), (yk(195.6), zk(834.0)), (yk(191.0), zk(831.8)),
            (yk(178.0), zk(835.0)), (yk(158.0), zk(846.0))]


def _salpicadero(model, pieza, x=.80, cuadro=None):
    tonos = (.95, 1.1, .8, .62, .45)
    pf = _perfil_salpicadero()
    for ((ya, za), (yb, zb)), t in zip(zip(pf, pf[1:]), tonos):
        _q(model, [(-x, ya, za), (x, ya, za), (x, yb, zb), (-x, yb, zb)], SALPICADERO, pieza=pieza, tono=t)
    if cuadro is not None:                                      # el cuadro, delante del conductor, sobre el frente
        (ya, za), (yb, zb) = pf[3], pf[4]
        ya, za, yb, zb = ya - .012, za + .002 - .004, yb + .03, zb - .012
        cx = EJE_VOLANTE[0]
        P = [(cx - .23, ya, za), (cx + .23, ya, za), (cx + .23, yb, zb), (cx - .23, yb, zb)]
        native._cuad(model, 0, cuadro, [(a, b, c + .004) for a, b, c in P], 0xffffffff, [(0, 0), (1, 0), (1, 1), (0, 1)], pieza=pieza)


def textura_cuadro(model):
    """el cuadro del Cadillac de 1959, dibujado aqui: velocimetro de cinta horizontal con sus cifras, dos relojes
    pequenos y marco cromado; 128 x 32 (16 bits, 8 KB)"""
    from PIL import Image, ImageDraw
    import fuentes
    e = 4
    im = Image.new('RGBA', (128 * e, 32 * e), '#17181b')
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2 * e, 2 * e, 126 * e, 30 * e), radius=5 * e, outline='#b9bcc2', width=e)
    d.rectangle((26 * e, 7 * e, 102 * e, 17 * e), fill='#0b0c0e', outline='#8d9096')
    f = fuentes.cargar('DejaVuSans-Bold.ttf', 5 * e)
    for k in range(13):
        x = (29 + k * 5.9) * e
        d.line((x, 8 * e, x, (12 if k % 2 == 0 else 10) * e), fill='#e8e6dc', width=max(1, e // 2))
        if k % 2 == 0:
            t = str(k * 10)
            d.text((x - d.textlength(t, font=f) / 2, 11.5 * e), t, font=f, fill='#e8e6dc')
    d.rectangle((29 * e, 18.5 * e, 58 * e, 20 * e), fill='#d8401c')
    for cx in (14, 114):
        d.ellipse(((cx - 8) * e, 7 * e, (cx + 8) * e, 23 * e), fill='#0b0c0e', outline='#b9bcc2', width=e)
        d.line((cx * e, 15 * e, (cx + 4) * e, 10 * e), fill='#e04020', width=e)
    for k in range(5):
        d.rectangle(((40 + 10 * k) * e, 23 * e, (46 + 10 * k) * e, 27 * e), fill='#3a3c40', outline='#8d9096')
    a = np.asarray(im.resize((128, 32), Image.Resampling.LANCZOS))
    return model.textura_rgba('cuadro ecto', a, 0, 1)


def equipo(model, carpeta, ligero):
    """el equipo de la zona de carga: las cajas y mesas del kit, cada una como su caja orientada sin fondo"""
    piezas = [('rtvcase', (72, 74, 80)), ('righttable3', (58, 60, 66)), ('lefttable1', (96, 98, 92)), ('swingch4', (110, 104, 92)),
              ('righttable1', (120, 60, 40)), ('lefttable2', (64, 80, 110)), ('righttable2', (84, 86, 90)),
              ('lefttable3a', (150, 130, 60)), ('pp', (140, 142, 146)), ('backseats1', (150, 70, 40))]
    for nombre, color in piezas[:4 if ligero else 6]:          # (Rev 2.15.36: el normal, 6 de 10)
        T = ep.lee(carpeta, nombre).reshape(-1, 3)
        lo, hi = T.min(0), T.max(0)
        # (Rev 2.15.36) hasta el suelo de la zona de carga (alguna caja del kit va sobre patas: 3,3 cm en el aire)
        _caja(model, lo[0], hi[0], min(lo[1], Y_SUELO - .01), hi[1], lo[2], hi[2], color, 'xXYzZ')


def fuera(model, carpeta, ligero):
    """lo que se ve desde fuera por los cristales (pieza 0)"""
    y0 = Y_SUELO
    z0, z1 = Z_MAMP - .02, zk(552.0)                   # (la puerta trasera va tumbada: el forro, por delante de ella)
    x = X_INT + .03
    _q(model, [(-x, y0, z0), (x, y0, z0), (x, y0, z1), (-x, y0, z1)], SUELO)
    # el forro oscuro de dentro, del suelo al alfeizar: costados, mampara y trasera (por dentro de la chapa)
    _q(model, [(-x, y0, z0), (x, y0, z0), (x, Y_ALF - .02, z0), (-x, Y_ALF - .02, z0)], FORRO)
    _q(model, [(-x, y0, z1), (x, y0, z1), (x, Y_ALF - .02, z1), (-x, Y_ALF - .02, z1)], FORRO)
    _banqueta(model)
    _salpicadero(model, 0)
    _aro(model, 0, EJE_VOLANTE, R_VOLANTE, .028, 6 if ligero else 8, (38, 38, 42), INCLINA)
    equipo(model, carpeta, ligero)


# (Rev 2.15.36) la vista de capo: una rejilla de puntos a lo ancho (las dos aletas y el capo) x a lo largo, de delante
# del capo a la base de la luna, con las alturas del kit sin reducir (como ecto1_capo.rejilla)
CAPO_VISTA_PUNTOS, CAPO_VISTA_X, CAPO_VISTA_Z = (9, 7), .96, (-2.54, -1.12)
CAPO_VISTA_COLOR = (244, 244, 238)


def capo_vista(model, carpeta, env):
    """(Rev 2.15.36, "vamos a eliminar la vision interior en el Ecto-1, que solo se vea el capo") lo unico que dibuja
    la vista 1 (pieza 13; la demo no dibuja en ella la carroceria, la puerta ni las ruedas): el capo y las aletas
    delanteras, una rejilla de CAPO_VISTA_PUNTOS sobre las caras de arriba del kit sin reducir (hood y frontwingleft, las
    dos), en color liso con la luz por la normal (normales por las tangentes de la rejilla). Sin cabina, volante,
    salpicadero, montantes ni copiloto. Desde la camara de capo el capo se ve rasante: no hace falta la rejilla de
    fuera (con el labio, que no se ve desde detras, costaba 444 vertices en vez de 160)"""
    import ecto1_capo as ec
    T = []
    for n in ('hood', 'frontwingleft'):
        V, F = ep.solido(ep.lee(carpeta, n))
        T.append(V[F]); T.append((V * [-1.0, 1, 1])[F[:, ::-1]])
    T = np.concatenate(T)
    Nt = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); Nt /= np.maximum(np.linalg.norm(Nt, axis=1), 1e-30)[:, None]
    nx, nz = CAPO_VISTA_PUNTOS
    xs = np.linspace(-CAPO_VISTA_X, CAPO_VISTA_X, nx); zs = np.linspace(*CAPO_VISTA_Z, nz)
    G = np.zeros((nx, nz, 3))
    for j, z in enumerate(zs):
        Y = ec._alturas(T, Nt, xs, np.full(nx, z))
        ok = ~np.isnan(Y)
        Y = np.interp(xs, xs[ok], Y[ok])               # (las esquinas de delante de las cejas: de la vecina)
        G[:, j, 0], G[:, j, 1], G[:, j, 2] = xs, Y, z
    # el borde de delante sin ondas: las dos filas de delante, suavizadas a lo ancho (1 2 1)
    for j in (0, 1):
        y = G[:, j, 1].copy()
        G[1:-1, j, 1] = (y[:-2] + 2 * y[1:-1] + y[2:]) / 4
    N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    N[N[..., 1] < 0] *= -1
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    # color liso con la luz por la normal y un reflejo del cielo que cae hacia los lados y hacia delante (la pintura con
    # el mapa de entorno, vista rasante desde el ojo, salia blanca y plana: una mancha sin forma)
    L = np.array([.25, .85, .45]); L /= np.linalg.norm(L)
    f = np.clip(.50 + .42 * (N @ L) + .10 * N[..., 1] ** 8, .35, 1.0)
    f *= 1.0 - .10 * np.abs(G[..., 0] / CAPO_VISTA_X) ** 2
    f *= .90 + .10 * (G[..., 2] - G[..., 2].min()) / np.ptp(G[..., 2])
    C = np.vectorize(lambda k: native._rgb(CAPO_VISTA_COLOR, k), otypes=[np.uint32])(f)
    for i in range(nx - 1):                             # una tira por columna (de delante a detras)
        P = np.stack((G[i + 1], G[i]), 1).reshape(-1, 3)
        c = np.stack((C[i + 1], C[i]), 1).reshape(-1)
        model.malla(0, -1, P, c, pieza=CABINA)


def cabina(model, pivots, luna, tex_cristal, cristal_esp, cristal_fijo):
    """la cabina de la vista interior (pieza 13) y el volante movil (pieza 1). luna: la rejilla del cristal de la luna
    (media, x >= 0) de conv_ecto1.cristales"""
    pz = CABINA
    x = X_INT
    yt = Y_TECHO
    blanco, gris = (226, 226, 220), (150, 152, 150)
    _salpicadero(model, pz, x + .03, textura_cuadro(model))
    # mampara bajo el salpicadero y suelo
    pf = _perfil_salpicadero()
    _q(model, [(-x - .03, pf[-1][0] + .05, pf[-1][1] - .03), (x + .03, pf[-1][0] + .05, pf[-1][1] - .03), (x + .03, Y_SUELO - .1, Z_MAMP), (-x - .03, Y_SUELO - .1, Z_MAMP)], FORRO, pz)
    _q(model, [(-x - .03, Y_SUELO - .1, Z_MAMP - .05), (x + .03, Y_SUELO - .1, Z_MAMP - .05), (x + .03, Y_SUELO - .1, Z_FIN), (-x - .03, Y_SUELO - .1, Z_FIN)], SUELO, pz)
    # el capo y las aletas que se ven por la luna (en la vista interior no se dibuja la carroceria)
    zc, zn = zk(866.0), zk(980.0)
    yc, yn = yk(188.9), yk(184.0)
    _q(model, [(-.99, yc, zc + .25), (.99, yc, zc + .25), (.99, yn, zn), (-.99, yn, zn)], blanco, pz, tono=1.0)
    _q(model, [(-.99, yn, zn), (.99, yn, zn), (.99, yn - .25, zn - .05), (-.99, yn - .25, zn - .05)], blanco, pz, tono=.8)
    _q(model, [(-.012, yc + .012, zc), (.012, yc + .012, zc), (.012, yn + .014, zn), (-.012, yn + .014, zn)], gris, pz, tono=1.25)   # el nervio central
    # la luna (cristal translucido con reflejo), las dos mitades, y su tapa oscura sobre el tablero
    n1 = luna.shape[0]
    for s in (1.0, -1.0):
        P = (luna * [s, 1, 1]).reshape(-1, 3)
        N = np.tile((0, .7, -.7), (len(P), 1))
        model.malla(2, tex_cristal, P, cristal_esp, esp=(2, -1, cristal_fijo), N=N, pieza=pz)
        # montante A: de la esquina de la luna a la ventanilla, del alfeizar al techo (por dentro)
        a, b = luna[-1, 0] * [s, 1, 1], luna[-1, 1] * [s, 1, 1]
        _q(model, [(a[0] - s * .06, a[1] - .06, a[2] - .04), (s * (x + .02), a[1] - .06, a[2] + .09), (s * (x + .02), yt + .03, b[2] + .09), (b[0] - s * .09, yt + .03, b[2] - .05)], blanco, pz, tono=.82)
        # puerta cerrada: panel hasta el alfeizar, ventanilla y marco de arriba
        zp = a[2] + .05
        _q(model, [(s * x, Y_SUELO - .1, zp - .12), (s * x, Y_ALF, zp - .12), (s * x, Y_ALF, Z_FIN), (s * x, Y_SUELO - .1, Z_FIN)], (70, 72, 78), pz, tono=1.0)
        _q(model, [(s * x, Y_ALF - .035, zp - .1), (s * (x - .05), Y_ALF - .035, zp - .1), (s * (x - .05), Y_ALF - .035, Z_FIN), (s * x, Y_ALF - .035, Z_FIN)], (104, 106, 110), pz, tono=1.0)   # el reposabrazos
        G = [(s * x, Y_ALF - .01, zp - .12), (s * x, yt + .03, zp - .12), (s * x, Y_ALF - .01, Z_FIN), (s * x, yt + .03, Z_FIN)]
        model.malla(2, tex_cristal, G, cristal_esp, esp=(2, -1, cristal_fijo), N=np.tile((s, .1, 0), (4, 1)), pieza=pz)
        zb = zk(771.0)                                         # el montante B, entre la puerta delantera y la central
        _q(model, [(s * x, Y_ALF, zb - .03), (s * x, yt, zb - .03), (s * x, yt, zb + .03), (s * x, Y_ALF, zb + .03)], blanco, pz, tono=.8)
    # cabecero y forro del techo, de lado a lado, hasta detras de la cabeza
    zt = luna[0, 1][2]
    _q(model, [(-x - .03, yt - .09, zt - .10), (x + .03, yt - .09, zt - .10), (x + .03, yt + .02, zt + .08), (-x - .03, yt + .02, zt + .08)], gris, pz, tono=.9)
    _q(model, [(-x - .03, yt + .02, zt + .06), (x + .03, yt + .02, zt + .06), (x + .03, yt + .02, Z_FIN), (-x - .03, yt + .02, Z_FIN)], blanco, pz, tono=.72)
    # el retrovisor, colgado del cabecero
    _q(model, [(-.11, yt - .04, zt + .09), (.11, yt - .04, zt + .09), (.11, yt - .11, zt + .1), (-.11, yt - .11, zt + .1)], (60, 62, 66), pz)
    # la columna del volante y el volante (pieza 1, gira con la direccion)
    c = EJE_VOLANTE
    d = np.array([0, np.sin(INCLINA), -np.cos(INCLINA)])       # hacia el salpicadero
    P = [c + (-.025, 0, 0), c + (.025, 0, 0), c + d * .30 + (.025, 0, 0), c + d * .30 + (-.025, 0, 0)]
    _q(model, P, (60, 62, 66), pz)
    pivots[VOLANTE, :3] = c
    pivots[VOLANTE, 3] = INCLINA
    _aro(model, VOLANTE, np.zeros(3), R_VOLANTE, .028, 10, (38, 38, 42))
