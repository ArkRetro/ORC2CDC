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
    """freno (G_FRENO) y noche (G_NOCHE) sobre las celdas rojas de los pilotos traseros, celda a celda (ronda 5: antes
    dos bloques lisos): la misma tira y las mismas coordenadas de textura que los pilotos (delorean_exterior.rear_lights),
    con la mascara de celdas; las columnas 1..6 son las rojas (la 0, la de marcha atras, y la 7, el intermitente ambar)"""
    m = mascara_celdas(model)
    for puntos, uv in tiras:
        p = np.asarray(puntos, float)[2:14] + (0, 0, .002); t = np.asarray(uv, float)[2:14]
        for col, gr in ((0xffd00a06, native.G_FRENO), (0xff600a05, native.G_NOCHE), (0xff600a05, native.G_FRENO)):
            model.malla(2, m, p, col, t, grupo=gr)


def faros(model, tex, centros):
    """los cuatro faros cuadrados (G_FARO): centros = [(x, y, z, medio ancho, medio alto)] ya sobre la carrocería"""
    for x, y, z, a, h in centros:
        q = [(x - a, y + h, z), (x + a, y + h, z), (x + a, y - h, z), (x - a, y - h, z)]
        native._cuad(model, 2, tex, q, 0xfffff0d0, np.zeros((4, 2)), grupo=native.G_FARO)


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
    aditiva(model, tex, p, CIAN, pieza=pieza, canal=VUELO, ganancia=[200, 0] * len(inner))
