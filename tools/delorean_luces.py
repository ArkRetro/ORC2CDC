"""Luces del DeLorean: freno, noche y faros (grupos CEX2 como en los Ferrari y el Firebird) y los brillos de la
Hover Conversion (canal KIT1 127: tiras cian de los bajos, conducto lateral e impulsores bajo las ruedas plegadas).

Todo aditivo (lista translúcida con la textura blanca de mezcla aditiva 0x400): apagado no suma nada. Coordenadas del
motor (morro en -Z). Las fotos del usuario solo se han mirado: aquí no hay ni un píxel de ellas."""
import numpy as np
import conv_stl_coche as native

VUELO = 127                      # canal KIT1 del vuelo (demo/main.c kit_paso: 255 x el pliegue de las ruedas)
CIAN = 0xff38d8ff                # impulsores y tiras en vuelo
AZUL_NOCHE = 0xff10304a          # el conducto lateral de noche o en túnel (aditivo tenue)


def textura(model):
    """la textura blanca de 8x8 de las luces aditivas (la misma idea que la 'luz' de tools/conv_stl_coche.py)"""
    a = np.full((8, 8, 4), 255, np.uint8)
    return model.textura_rgba('luz aditiva', a, 2, 1, 0x400)


def aditiva(model, tex, puntos, color, grupo=0, pieza=0, canal=None, ganancia=None):
    """una tira aditiva; con canal, la enciende KIT1 (apagada: negro, no suma)"""
    puntos = np.asarray(puntos, float)
    kit = None
    if canal is not None:
        g = [255] * len(puntos) if ganancia is None else list(ganancia)
        kit = ([canal] * len(puntos), g, color, 0xff000000)
        color = 0xff000000
    model.malla(2, tex, puntos, color, np.zeros((len(puntos), 2)), pieza=pieza, grupo=grupo, kit=kit)


def mascara_celdas(model):
    """(ronda 5) la mascara de las celdas de los pilotos: 64 x 16, blanco en el interior de cada cuadrado de la rejilla de
    la textura de los pilotos (8 x 2 celdas) y negro en las juntas; aditiva (sin la junta no suma nada)"""
    yy, xx = np.mgrid[:16, :64]
    dentro = (xx % 8 > 0) & (xx % 8 < 7) & (yy % 8 > 0) & (yy % 8 < 7)
    a = np.zeros((16, 64, 4), np.uint8); a[..., 3] = 255; a[dentro, :3] = 255
    return model.textura_rgba('celdas pilotos', a, 2, 1, 0x400)


def pilotos(model, tex, tiras):
    """(ronda 11, pedido del usuario: "cada cuadro deberá iluminarse de forma independiente") freno y posición celda a
    celda: cada celda roja de los pilotos (columnas 1..6 de la textura de delorean_exterior.rear_lights, dos filas) es
    su propio quad aditivo, recortado al interior de la celda (la junta oscura de 3 píxeles de textura queda siempre
    a la vista). Freno (G_FRENO) intenso; posición (G_NOCHE) tenue. La de marcha atrás (columna 0, blanca, la de
    dentro) y el intermitente (7, ámbar, la de fuera) no se encienden con el freno. Devuelve las celdas
    (lado, columna, fila) en el orden de dentro hacia fuera."""
    celdas = []
    for puntos, uv in tiras:
        P = np.asarray(puntos, float).reshape(9, 2, 3)          # (columna 0..8, arriba / abajo)

        def en(u, t):                                           # el punto de la tira en (u de 0 a 8 columnas, t de 0 a 1)
            c = min(int(u), 7); f = u - c
            arriba = P[c, 0] + (P[c + 1, 0] - P[c, 0]) * f
            abajo = P[c, 1] + (P[c + 1, 1] - P[c, 1]) * f
            return arriba + (abajo - arriba) * t + (0, 0, .003)
        for col in range(1, 7):
            for fila in range(2):
                # el interior de la celda: 16 px por celda, junta en 0-1 y 15. (ronda 12) El quad encendido, medio píxel
                # más adentro por cada lado (de 2.5 a 14.5): a distancia de carrera el filtrado no empasta la junta.
                u0, u1 = col + 2.5 / 16, col + 14.5 / 16
                t0, t1 = (fila * 16 + 2.5) / 32, (fila * 16 + 14.5) / 32
                q = [en(u0, t0), en(u1, t0), en(u1, t1), en(u0, t1)]
                native._cuad(model, 2, tex, q, 0xffd80c06, np.zeros((4, 2)), grupo=native.G_FRENO)
                native._cuad(model, 2, tex, q, 0xff580904, np.zeros((4, 2)), grupo=native.G_NOCHE)
                celdas.append((np.sign(P[0, 0, 0]), col, fila))
    return celdas


def faros(model, tex, centros):
    """los cuatro faros cuadrados (G_FARO): centros = [(x, y, z, medio ancho, medio alto)] ya sobre la carrocería"""
    for x, y, z, a, h in centros:
        q = [(x - a, y + h, z), (x + a, y + h, z), (x + a, y - h, z), (x - a, y - h, z)]
        native._cuad(model, 2, tex, q, 0xffe4eeff, np.zeros((4, 2)), grupo=native.G_FARO)   # (ronda 14: blancos y frios)


def tiras_bajos(model, tex, z0=-1.02, z1=.66, y=.125, x=.86):
    """las tiras cian de los bajos, bajo el estribo de cada lado y bajo los paragolpes (en vuelo)"""
    for lado in (-1, 1):
        zs = np.linspace(z0, z1, 6)
        p = []
        for z in zs:
            p += [(lado * x, y + .03, z), (lado * (x - .05), y - .005, z)]
        aditiva(model, tex, p, CIAN, canal=VUELO)
    for z, w in ((-2.20, .66), (1.95, .70)):                             # delante y detrás
        p = []
        for xx in np.linspace(-w, w, 5):
            p += [(xx, .19, z), (xx, .14, z + (.03 if z > 0 else -.03))]
        aditiva(model, tex, p, CIAN, canal=VUELO)


def conducto(model, tex, ruta, radio, lados=6, tubo=True):
    """el conducto plateado que baja de la cubierta al paso de rueda trasero (fotos 04, 05 y 10), por lado, y su brillo:
    cian en vuelo y azul tenue de noche (foto 04). Devuelve los vértices usados"""
    n = 0
    for lado in (-1, 1):
        path = np.array([(lado * x, y, z) for x, y, z in ruta], float)
        t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
        u = np.cross(t, [0, 0, 1.0]); u[np.linalg.norm(u, axis=1) < 1e-3] = (1, 0, 0)
        u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(t, u)
        ang = np.linspace(0, 2 * np.pi, lados + 1)
        for j in range(lados if tubo else 0):
            a, b = ang[j], ang[j + 1]
            na = u * np.cos(a) + w * np.sin(a); nb = u * np.cos(b) + w * np.sin(b)
            pa, pb = path + radio * na, path + radio * nb
            # (ronda 7) metal oscuro con degradado: claro arriba, oscuro abajo (por vértice, según su normal)
            tonos = []
            for nn in (na, nb):
                tonos.append(np.clip(52 + 70 * (.5 + .5 * nn[:, 1]) + 18 * (nn @ native.LUZ), 30, 150).astype(np.uint32))
            c = 0xff000000 | (np.stack(tonos, 1).reshape(-1) * 0x010101)
            model.malla(0, -1, np.stack((pa, pb), 1).reshape(-1, 3), c)
            n += 2 * len(path)
        if tex is None: continue
        halo = [p for q in zip(path + (radio * 1.5) * u, path - (radio * 1.5) * u) for p in q]
        aditiva(model, tex, halo, CIAN, canal=VUELO)
        aditiva(model, tex, halo, AZUL_NOCHE, grupo=native.G_NOCHE_SIEMPRE)
        n += 2 * len(halo)
    return n


TURBINA = 104                   # canal KIT1 de las turbinas de la zaga (demo/main.c kit_paso: revoluciones y parpadeo)


def turbinas(model, tex):
    """(ronda 5) el resplandor de las dos salidas de la zaga en vuelo (el video: ambar intenso en las rejillas): un
    cuadrilatero en el fondo de cada boca y un halo mayor en su borde que se apaga hacia fuera"""
    for lado in (-1, 1):
        x0, x1 = lado * .215, lado * .505
        fondo = [(x0, 1.02, 1.79), (x1, 1.02, 1.79), (x0, .79, 1.79), (x1, .79, 1.79)]
        aditiva(model, tex, fondo, 0xffffa640, canal=TURBINA)
        cx, cy, z = lado * .36, .90, 2.10
        anillo = []
        for a in np.linspace(0, 2 * np.pi, 7):
            anillo += [(cx + .15 * np.cos(a), cy + .13 * np.sin(a), z), (cx + .30 * np.cos(a), cy + .26 * np.sin(a), z + .03)]
        aditiva(model, tex, anillo, 0xffff8a20, canal=TURBINA, ganancia=[170, 0] * 7)


def textura_llama(model):
    """(ronda 11) la llama de las turbinas, 32 x 64, dibujada aquí: núcleo blanco amarillento en la raíz (arriba), cuerpo
    naranja y punta rojiza que se apaga; los bordes, a negro (aditiva: el negro no suma)"""
    yy, xx = np.mgrid[:64, :32].astype(float)
    t = yy / 63.0                                        # 0 en la boca, 1 en la punta
    ancho = .95 - .75 * t
    r = np.abs(xx - 15.5) / 15.5 / np.maximum(ancho, .05)
    cuerpo = np.clip(1 - r, 0, 1) ** 1.2 * np.clip(1.15 - t, 0, 1)
    nucleo = np.clip(1 - r / .45, 0, 1) * np.clip(1 - t / .45, 0, 1)
    rgb = np.stack((255 * cuerpo, 255 * cuerpo * (.62 - .35 * t), 255 * cuerpo * (.22 - .15 * t) + 40 * cuerpo * t), -1)
    rgb += nucleo[..., None] * np.array([0, 140, 170])
    a = np.zeros((64, 32, 4), np.uint8); a[..., :3] = np.clip(rgb, 0, 255); a[..., 3] = 255
    return model.textura_rgba('llama turbinas', a, 2, 1, 0x400)


def llamas(model, tex, largo=.95, luz=None):
    """(ronda 11, pedido del usuario: "el fuego que sueltan las turbinas al volar"; ronda 12: que se lea desde la
    cámara de persecución) en cada salida de la zaga, la llama con su textura (núcleo blanco amarillento, cuerpo naranja,
    punta rojiza) en dos planos que se cruzan a lo largo de un eje que sale hacia atrás y algo hacia abajo (32 grados):
    el plano ancho, casi horizontal, es el que se ve desde arriba y detrás; el otro, de lado. Cinco filas; la ganancia
    baja hacia la punta: con poco gas el canal TURBINA (revoluciones y ruido cada 50 ms, main.c) sube poco y solo se ve
    el principio (corta); a fondo, 0,6-0,9 m. En la boca, el núcleo y un halo ancho y tenue."""
    luz_blanca = luz if luz is not None else textura(model)
    eje = np.array([0, -np.sin(np.radians(32)), np.cos(np.radians(32))])
    for lado in (-1, 1):
        cx, cy, z0 = lado * .36, .90, 2.13
        for d, ancho in ((np.array([1.0, 0, 0]), .20), (np.cross(eje, [1.0, 0, 0]), .14)):
            P, uv, g = [], [], []
            for t in np.linspace(0, 1, 5):
                c = np.array([cx, cy, z0]) + eje * largo * t
                w = ancho * (1 - .65 * t)
                for s_ in (-1, 1):
                    P.append(tuple(c + s_ * w * d)); uv.append(((s_ + 1) / 2 * 31 / 32 + .5 / 32, t * 63 / 64 + .5 / 64))
                    g.append(int(255 * (1 - .5 * t) ** 1.2))
            model.malla(2, tex, P, 0xff000000, np.array(uv), kit=([TURBINA] * len(P), g, 0xffffffff, 0xff000000))
        for dz, r, on, g0 in ((.01, .15, 0xfffff0b0, 255), (.03, .34, 0xff7a3410, 140)):   # núcleo y halo ancho tenue
            ang = np.linspace(0, 2 * np.pi, 7)
            P = []
            for a_ in ang:
                P += [(cx, cy, z0 + dz), (cx + r * np.cos(a_), cy + r * .9 * np.sin(a_), z0 + dz)]
            aditiva(model, luz_blanca, P, on, canal=TURBINA, ganancia=[g0, 0] * len(ang))


def impulsor(model, tex, pieza, lado, x_fuera, radio, lados=10):
    """el resplandor del impulsor en la cara de fuera de la rueda (pieza de la rueda: gira con el plegado y queda hacia
    abajo en vuelo, foto 08): un disco y un aro mayor que se apaga hacia fuera"""
    ang = np.linspace(0, 2 * np.pi, lados + 1)
    x = lado * (x_fuera + .02)
    ring = lambda r, dx=0.0: [(x + lado * dx, r * np.sin(a), r * np.cos(a)) for a in ang]
    centro = (x, 0.0, 0.0)
    p = []
    for q in ring(radio * .75):
        p += [centro, q]
    aditiva(model, tex, p, CIAN, pieza=pieza, canal=VUELO)
    inner, outer = ring(radio * .75), ring(radio * 1.25, .10)
    p = [v for pair in zip(inner, outer) for v in pair]
    aditiva(model, tex, p, CIAN, pieza=pieza, canal=VUELO, ganancia=[230, 0] * len(inner))
    # (ronda 11) Más brillo: un núcleo blanco azulado en el centro y un cono corto de luz hacia fuera de la rueda (hacia
    # abajo con la rueda plegada).
    if lados >= 10:                 # (el núcleo, solo en el normal; en el ligero el disco ya es más intenso)
        p = []
        for q in ring(radio * .35):
            p += [centro, q]
        aditiva(model, tex, p, 0xffc8f4ff, pieza=pieza, canal=VUELO)
    base, punta = ring(radio * .70, .01), ring(radio * .95, .32)
    p = [v for pair in zip(base, punta) for v in pair]
    aditiva(model, tex, p, 0xff3aa8d8, pieza=pieza, canal=VUELO, ganancia=[170, 0] * len(base))
