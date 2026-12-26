"""madrid_mon2.py: los monumentos de los kilometros nuevos de MADRID DREAM (Rev 2.15.83): el paseo del Prado, Atocha, el Madrid
de los Austrias y el de alrededor de la plaza de Espana. Volumenes propios, como los de madrid_mon.py."""
import numpy as np
from madrid_mon import circulo, rect, cupula, estatua, pasillo


def al_lado(t, Marco, s, sg, d):
    """marco de un edificio a d m de la acera del lado sg, mirando a la calle"""
    return Marco(t.p(s, sg * (t.ancho(s) + 2.1 + d)), t.rumbo(s) - sg * np.pi / 2)


def de_frente(t, Marco, s, f, l=0.0):
    """marco de un edificio que se ve de frente: f m por delante del punto s, y l a la derecha"""
    a = t.rumbo(s); return Marco(t.p(s) + np.array([-np.sin(a), 0, -np.cos(a)]) * f + np.array([np.cos(a), 0, -np.sin(a)]) * l, a)


def fronton(e, tex, M, x0, x1, y, alto, z, fondo=1.0):
    c = (x0 + x1) / 2; e.tira(tex, [M.p(x0, y, z), M.p(c, y + alto, z), M.p(x1, y, z)], [(0, 0), ((x1 - x0) / 6, alto / 3), ((x1 - x0) / 3, 0)], (.95, .93, .9))
    for a, b in ((x0, c), (c, x1)):
        ya, yb = (y, y + alto) if a == x0 else (y + alto, y); e.tira(tex, [M.p(a, ya, z), M.p(a, ya, z + fondo), M.p(b, yb, z), M.p(b, yb, z + fondo)], [(0, 0), (0, 1), (2, 0), (2, 1)], (.8, .8, .8))


def tejado(e, tex, M, x0, x1, z0, z1, y, alto, vuelo=.6):
    """a cuatro aguas"""
    x0, x1, z0, z1 = x0 - vuelo, x1 + vuelo, z0 - vuelo, z1 + vuelo; q = min(x1 - x0, z1 - z0) / 2 * .96
    e.prisma(tex, rect(M, x0, x1, z0, z1), M.y + y, M.y + y + alto, 6, 6, pol2=rect(M, x0 + q, x1 - q, z0 + q, z1 - q))


def fuente(e, M, r, y=0.0, chorros=6, h=3.4):
    e.fuentes.append((*M.p(0, y + .8, 0), r * .68, h))           # (el motor les pone gotas: fuentes_pide en demo/main.c)
    e.prisma('granito', circulo(M, 0, 0, r, 14), M.y + y, M.y + y + 1, 5, 2); e.tapa('agua', circulo(M, 0, 0, r - .5, 14), M.y + y + .8, 6)
    for a in np.arange(chorros) * 2 * np.pi / max(1, chorros): e.cruz('chorro', M.p(r * .68 * np.cos(a), y + .8, r * .68 * np.sin(a)), h * .42, h)


def glorieta(e, t, Marco):
    """la isla de la Puerta de Alcala: cesped, parterres de flores, bordillo de granito, farolas y la Puerta en el centro"""
    import madrid_mon
    s = 673; R = 95.0; M = Marco(t.p(s, -R), 0.0); ri = R - t.ancho(s) - 2.1; e.nodo(9)
    for r0, r1, tx, h in ((0, 30, (30, 65), .2), (30, ri - 4, (0, 4), .17), (ri - 4, ri + .4, (30, 65), .15)):
        n = 40; P = []; UV = []
        for i in range(n + 1):
            a = i * 2 * np.pi / n
            for r in (r0, r1): P.append(M.p(r * np.cos(a), h, r * np.sin(a))); UV.append((r * np.cos(a) / 9, r * np.sin(a) / 9))
        e.tira(tx, P, UV, (1, 1, .98))
    for i in range(12):                                         # parterres en corona, con su bordillo
        if i % 3 == 0: e.nodo(8)
        a = (i + .5) * np.pi / 6; q = [(r * np.cos(a + u), r * np.sin(a + u)) for r, u in ((44, -.17), (54, -.15), (54, .15), (44, .17))]; q = [M.q(*v) for v in q]
        e.prisma('granito', q, M.y + .15, M.y + .5, 5, 2); e.tapa('flores', q, M.y + .5, 6)
    for i in range(16):
        if i % 4 == 0: e.nodo(8)
        a = (i + .5) * np.pi / 8; p = M.p(35 * np.cos(a), .15, 35 * np.sin(a)); e.cruz('farola', p, 2.1, 8.4, 1, a, uno=True)
        if e.noche: e.cruz('halo', p + [0, 5.1, 0], 4.6, 4.6, 1, a, uno=True)
    f = e.foco; e.foco = (1.0, .80, .52) if e.noche else None; madrid_mon.alcala_en(e, M, 1.3); e.foco = f
    return [circulo(M, 0, 0, ri, 16)]


def retiro(e, t, Marco):
    """la puerta de la Independencia y la verja del Retiro, a la izquierda de la salida"""
    M = al_lado(t, Marco, 205, -1, 9); e.nodo(8)
    for x in (-15, -8, 8, 15): e.caja('granito', M, x - 1.1, x + 1.1, -1, 1.2, 0, 7.4, 3, 3); e.caja('cornisa', M, x - 1.4, x + 1.4, -1.3, 1.5, 7.4, 8.2, 3, .8, techo='liso'); e.prisma('marmol', circulo(M, x, 0, .75, 6), M.y + 8.2, M.y + 10, 2, 2, pol2=circulo(M, x, 0, .3, 6))
    for a, b, h in ((-14, -9, 5), (-7, 0, 5.6), (0, 7, 5.6), (9, 14, 5)): e.cuadro('reja', M.p(a, 0, 0), M.p(b, 0, 0), h, (0, 2, 0, 1), (.9, .9, .9))
    for s0 in range(-130, 290, 60):
        e.nodo(7)
        for q in range(s0, s0 + 60, 12):
            if 180 < q < 226: continue
            f = lambda s: -(t.ancho(s) + 11.2); e.cuadro('reja', t.p(q, f(q), .1), t.p(q + 12, f(q + 12), .1), 3.0, (0, 5, 0, 1), (.9, .9, .9))
    return [rect(M, -17, 17, -2, 3)]


def neptuno(e, t, Marco):
    s = 1915; M = de_frente(t, Marco, s, 55, -55); M = Marco(M.p(0, 0, 0), t.rumbo(1850)); e.nodo(8); e.claro = (1.7, 1.65, 1.55); fuente(e, M, 13, chorros=8, h=3.6); e.tapa((0, 4), circulo(M, 0, 0, 18, 14), M.y + .16, 7); m = 'marmol'
    e.prisma('granito', circulo(M, 0, 0, 4.4, 10), M.y + .8, M.y + 2.4, 4, 2, pol2=circulo(M, 0, 0, 3.6, 10)); e.tapa('granito', circulo(M, 0, 0, 3.6, 10), M.y + 2.4, 4)
    e.prisma(m, circulo(M, 0, 0, 2.4, 9), M.y + 2.4, M.y + 3.6, 2, 2, pol2=circulo(M, 0, 0, 1.9, 9)); e.tapa(m, circulo(M, 0, 0, 1.9, 9), M.y + 3.6, 2); estatua(e, M, 0, 0, 3.6, 4.8, m)
    e.prisma('bronce', circulo(M, 1.2, -.2, .09, 4), M.y + 4.2, M.y + 9.2, 2, 2)                 # el tridente
    for x in (-.45, 0, .45): e.prisma('bronce', circulo(M, 1.2 + x, -.2, .08, 4), M.y + 9, M.y + 10, 2, 2)
    e.caja('bronce', M, .7, 1.7, -.28, -.12, 8.85, 9.05, 2, 2)
    for x in (-1.9, 1.9):                                       # los hipocampos
        e.prisma(m, [M.q(x - .5, -4), M.q(x + .5, -4), M.q(x + .5, -1.6), M.q(x - .5, -1.6)], M.y + 2.1, M.y + 3.7, 2, 2, pol2=[M.q(x - .4, -4.6), M.q(x + .4, -4.6), M.q(x + .4, -2), M.q(x - .4, -2)]); e.prisma(m, circulo(M, x, -4.4, .45, 6), M.y + 3.5, M.y + 5.1, 2, 2, pol2=circulo(M, x, -5.0, .3, 6))
    e.claro = None
    return [circulo(M, 0, 0, 18, 8), pasillo(t, 1850, 1960, -t.ancho(s) - 3, -50)]


def hoteles(e, t, Marco):
    out = []; M = al_lado(t, Marco, 1968, 1, 13); e.nodo(9); W = 34; p = [M.q(-W, 6)] + [M.q(-W + 7 - 7 * np.cos(a), 7 - 7 * np.sin(a)) for a in np.radians((25, 50, 75))] + [M.q(W - 7 + 7 * np.sin(a), 7 - 7 * np.cos(a)) for a in np.radians((15, 40, 65))] + [M.q(W, 7), M.q(W, 38), M.q(-W, 38)]
    e.prisma('arcada', p, M.y, M.y + 6.5, 22, 6.5); e.prisma('blanco', p, M.y + 6.5, M.y + 27.5, 11, 7.0); e.prisma('cornisa', p, M.y + 27.5, M.y + 29, 6, 1.5); e.tapa('liso', p, M.y + 29)          # el Palace
    q = rect(M, -W + 3, W - 3, 5, 36); e.prisma('pizarra', q, M.y + 29, M.y + 33.4, 6, 4.4, pol2=rect(M, -W + 5, W - 5, 7, 34)); e.tapa('liso', rect(M, -W + 5, W - 5, 7, 34), M.y + 33.4)
    for x in (-W + 7, W - 7): e.prisma('blanco', circulo(M, x, 8, 5, 10), M.y + 29, M.y + 35, 8, 7); cupula(e, 'pizarraL', M, x, 8, 5.3, 35, 5, 10, 3); e.prisma('oro', circulo(M, x, 8, .25, 4), M.y + 40, M.y + 43, 2, 2)
    out.append(rect(M, -W - 1, W + 1, -1, 39))
    M = al_lado(t, Marco, 2128, -1, 16); e.nodo(9); W = 26; b = 'blanco'                         # el Ritz: blanco, con torreon redondo y mansarda
    e.caja('arcada', M, -W, W, 0, 34, 0, 6, 20, 6); e.caja(b, M, -W, W, 0, 34, 6, 20.4, 10.4, 7.2); e.caja('cornisa', M, -W - .5, W + .5, -.5, 34.5, 20.4, 21.8, 6, 1.4, techo='liso'); e.prisma('pizarra', rect(M, -W, W, 0, 34), M.y + 21.8, M.y + 27, 6, 5.2, pol2=rect(M, -W + 3, W - 3, 3, 31)); e.tapa('liso', rect(M, -W + 3, W - 3, 3, 31), M.y + 27)
    e.prisma('arcada', circulo(M, W, 2, 6, 12), M.y, M.y + 6, 9.4, 6); e.prisma(b, circulo(M, W, 2, 6, 12), M.y + 6, M.y + 23, 9.4, 7.2); e.prisma('cornisa', circulo(M, W, 2, 6.5, 12), M.y + 22, M.y + 23.4, 6, 1.4); cupula(e, 'pizarraL', M, W, 2, 6.2, 23.4, 7, 12, 4); e.prisma('liso', circulo(M, W, 2, .9, 6), M.y + 30, M.y + 33.5, 2, 2, pol2=circulo(M, W, 2, .1, 6))
    out.append(rect(M, -W - 1, W + 7, -5, 35)); return out


def prado(e, t, Marco):
    M = al_lado(t, Marco, 2336, -1, 24); e.nodo(10); p = 'prado'; W = 82
    e.caja(p, M, -W + 14, W - 14, 3, 26, 0, 17, 21, 17); tejado(e, 'plomo', M, -W + 14, W - 14, 3, 26, 17, 3.4); 
    for x in (-W + 7, W - 7): e.caja(p, M, x - 12, x + 12, -2, 36, 0, 19, 24, 19); e.caja('cornisa', M, x - 12.4, x + 12.4, -2.4, 36.4, 19, 20.4, 6, 1.4); tejado(e, 'plomo', M, x - 12, x + 12, -2, 36, 20.4, 4)
    e.caja('granito', M, -14, 14, -7, 4, 0, 1.2, 6, 2, techo='granito'); e.caja('columnas', M, -13, 13, -4, 4, 1.2, 16, 7, 14.8); e.caja('granito', M, -13.6, 13.6, -4.8, 26, 16, 21.5, 7, 6, techo='liso')        # el portico de Velazquez
    e.nodo(7); e.caja('granito', M, -1.7, 1.7, -15, -11.6, 0, 3, 3, 3, techo='granito'); e.caja('bronce', M, -.9, .9, -14, -12.4, 3, 4.3, 2, 2, techo='bronce'); estatua(e, M, 0, -13.2, 4, 2.6)               # su estatua, sentado
    for x0, x1 in ((-60, -20), (20, 60)): e.caja('seto', M, x0, x1, -15, -12.6, 0, 1.1, 4, 2, techo='seto'); e.tapa('flores', rect(M, x0, x1, -12.4, -8), M.y + .2, 6)
    return [rect(M, -W - 6, W + 6, -9, 37), rect(M, -5, 5, -18, -8)]


def botanico(e, t, Marco):
    M = al_lado(t, Marco, 2612, -1, 9); e.nodo(8)                # la puerta de Murillo: columnas y fronton
    for x in (-8, -3.6, 3.6, 8): e.caja('granito', M, x - .9, x + .9, -.9, .9, 0, 7.5, 3, 4)
    e.caja('cornisa', M, -9.4, 9.4, -1.2, 1.2, 7.5, 9, 6, 1.5, techo='granito'); fronton(e, 'granito', M, -5, 5, 9, 2.4, -1.1, 2.2); e.cuadro('reja', M.p(-3, 0, 0), M.p(3, 0, 0), 5.6, (0, 2, 0, 1), (.9, .9, .9))
    out = [rect(M, -10, 10, -2, 2)]
    for s0 in range(2470, 2760, 48):
        e.nodo(7); f = lambda s: -(t.ancho(s) + 11.4)
        for q in range(s0, min(s0 + 48, 2770), 12):
            if 2596 < q + 6 < 2628: continue
            e.cuadro('granito', t.p(q, f(q), .1), t.p(q + 12, f(q + 12), .1), .8, (0, 3, 0, .4), (.8, .8, .78)); e.cuadro('reja', t.p(q, f(q), .9), t.p(q + 12, f(q + 12), .9), 2.6, (0, 5, 0, 1), (.9, .9, .9))
        N = al_lado(t, Marco, s0 + 22, -1, 14); e.tapa('flores', rect(N, -9, 9, 0, 7), N.y + .2, 6)
        for a in ((-9, 9, -.8, 0), (-9, 9, 7, 7.8)): e.caja('seto', N, *a, 0, 1.0, 4, 2, techo='seto')
    N = al_lado(t, Marco, 2688, -1, 26); e.nodo(8); e.caja('hierro', N, -18, 18, 0, 11, 0, 7, 14, 7); tejado(e, 'chapa', N, -18, 18, 0, 11, 7, 3); out.append(rect(N, -19, 19, -1, 12)); return out      # el invernadero


def atocha(e, t, Marco):
    """la estacion, de frente al llegar por el paseo: la gran marquesina de hierro y cristal entre dos cuerpos de ladrillo"""
    M = de_frente(t, Marco, 2790, 142, -8); e.nodo(11); p = 'atocha'; r = 25.0; n = 14; an = np.linspace(np.pi, 0, n + 1); y0 = 6.0; L = 88
    e.caja(p, M, -r, r, -.5, 3, 0, y0, 14, 14); e.cuadro('abanico', M.p(-r, y0, -.6), M.p(r, y0, -.6), r, (0, 1, 0, 1), (1, 1, 1))
    for z0, z1 in ((0, 44), (44, L)):                           # la boveda de chapa
        for k0 in (0, 7): e.tira('chapa', [M.p(r * np.cos(a), y0 + r * np.sin(a), z) for a in an[k0:k0 + 8] for z in (z0, z1)], [(z / 11, i * .5) for i in range(8) for z in (z0, z1)], (.92, .93, .95) if k0 else (.74, .76, .8))
    for i in range(n): a, b = an[i], an[i + 1]; e.tira('granito', [M.p(q * np.cos(c), y0 + q * np.sin(c), -.8) for c in (a, b) for q in (r, r + 1.6)], [(i, 0), (i, .5), (i + 1, 0), (i + 1, .5)], (.95, .92, .86))
    e.cuadro('reloj', M.p(-2.6, y0 + r - 1, -1.1), M.p(2.6, y0 + r - 1, -1.1), 5.2, (0, 1, 0, 1), (1, 1, 1))
    for sg in (-1, 1):
        a, b = sorted((sg * r, sg * (r + 9))); e.caja(p, M, a, b, -2, 10, 0, 26, 9, 13); e.caja('cornisa', M, a - .4, b + .4, -2.4, 10.4, 26, 27.6, 6, 1.6); tejado(e, 'pizarraL', M, a, b, -2, 10, 27.6, 5)
        a, b = sorted((sg * (r + 9), sg * (r + 38))); e.caja(p, M, a, b, 0, 26, 0, 14, 14.5, 14); e.caja('balaustre', M, a, b, 0, 26, 14, 15.6, 4, 1.6); e.tapa('liso', rect(M, a, b, 0, 26), M.y + 14.2)
    return [rect(M, -r - 39, r + 39, -4, 27), rect(M, -r - 2, r + 2, 20, L + 1), pasillo(t, 2700, 2850, -10, 10), rect(M, -66, 40, -66, 0)]


def reina_sofia(e, t, Marco):
    M = al_lado(t, Marco, 3142, 1, 12); e.nodo(10); W = 36; e.caja('piedra', M, -W, W, 0, 30, 0, 25, 13, 8.4); e.caja('cornisa', M, -W - .5, W + .5, -.5, 30.5, 25, 26.4, 6, 1.4); tejado(e, 'pizarraR', M, -W, W, 0, 30, 26.4, 4.5)
    e.caja('granito', M, -3, 3, -.5, .5, 0, 7, 3, 3, techo='granito')
    for x in (-17, 17): e.caja('vidrio', M, x - 2.6, x + 2.6, -5.6, -.1, 0, 28, 5.2, 7, techo='lama'); [e.caja('lama', M, x + q - .16, x + q + .16, -5.9, -5.5, 0, 29, 1, 6) for q in (-2.7, 2.7)]                 # las torres de los ascensores
    return [rect(M, -W - 1, W + 1, -7, 31)]


def sol(e, t, Marco):
    out = []; M = al_lado(t, Marco, 3606, -1, 11); e.nodo(9); W = 28; c = 'correos'               # la Real Casa de Correos
    e.caja('arcada', M, -W, W, 0, 40, 0, 5.4, 20, 5.4); e.caja(c, M, -W, W, 0, 40, 5.4, 19.4, 14, 14); e.caja('cornisa', M, -W - .5, W + .5, -.5, 40.5, 19.4, 21, 6, 1.6); e.caja('balaustre', M, -W, W, 0, 40, 21, 22.4, 4, 1.4); e.tapa('liso', rect(M, -W, W, 0, 40), M.y + 21)
    e.caja('granito', M, -7, 7, -.8, 1, 5.4, 19.4, 7, 7); fronton(e, 'granito', M, -8, 8, 21, 4, -.9, 6); e.caja('granito', M, -3, 3, 2, 8, 21, 31, 6, 6)
    for z, q in ((1.9, 0), (8.1, 1)): e.cuadro('reloj', M.p(-2.4, 25.6, z), M.p(2.4, 25.6, z), 4.8, (0, 1, 0, 1), (1, 1, 1))
    for x, sg in ((-3.1, 1), (3.1, -1)): e.cuadro('reloj', M.p(x, 25.6, 5 + 2.4 * sg), M.p(x, 25.6, 5 - 2.4 * sg), 4.8, (0, 1, 0, 1), (.9, .9, .9))
    e.caja('cornisa', M, -3.4, 3.4, 1.6, 8.4, 31, 32, 6, 1, techo='liso')
    for x in (-2.4, 2.4): [e.caja('liso', M, x - .4, x + .4, z - .4, z + .4, 32, 36, 2, 4) for z in (2.8, 7.2)]
    e.prisma('plomo', rect(M, -3.2, 3.2, 1.8, 8.2), M.y + 36, M.y + 39.5, 4, 4, pol2=rect(M, -.4, .4, 4.6, 5.4)); e.prisma('oro', circulo(M, 0, 5, .5, 6), M.y + 39.5, M.y + 40.6, 2, 2)
    for x, u in ((-5, 1), (5, 0)): bandera(e, M, x, 0, 21, u, 5)
    out.append(rect(M, -W - 1, W + 1, -2, 41))
    M = de_frente(t, Marco, 3440, 128, 34); e.nodo(9); W = 13                                      # la casa del cartel, al fondo de la plaza
    e.caja('tiendas', M, -W, W, 0, 20, 0, 5.5, 13, 5.5, base=.8); e.caja('cremaA', M, -W, W, 0, 20, 5.5, 27, 13, 7.2); e.caja('cornisa', M, -W - .5, W + .5, -.5, 20.5, 27, 28.6, 6, 1.6, techo='liso')
    e.nodo(11); f = e.foco; e.foco = None; e.cuadro('tiopepe', M.p(-4.4, 28.8, 2), M.p(4.4, 28.8, 2), 17.6, (0, 1, 0, 1), (1, 1, 1)); e.foco = f
    for x in (-3, 3): e.caja('lama', M, x - .15, x + .15, 2.3, 2.6, 28.6, 40, 1, 6)
    out.append(rect(M, -W - 1, W + 1, -1, 21)); out.append(rect(M, -20, 14, -60, 0))
    M = al_lado(t, Marco, 3578, 1, 7); M = type(M)(M.p(0, 0, 0), t.rumbo(3520)); e.nodo(7); g = 'granito'                              # el Oso y el Madrono
    e.caja(g, M, -2.2, 2.2, -1.5, 1.5, 0, 2.4, 3, 2.4, techo=g); e.prisma('bronce', circulo(M, .9, 0, .22, 6), M.y + 2.4, M.y + 4.9, 2, 2, pol2=circulo(M, 1.0, 0, .16, 6))
    for x, y, r in ((1.0, 5.3, 1.05), (.4, 5.0, .6), (1.7, 5.0, .6)): cupula(e, 'bronce', M, x, 0, r, y, r * .9, 7, 2); e.prisma('bronce', circulo(M, x, 0, r * .6, 7), M.y + y - r * .5, M.y + y, 2, 2, pol2=circulo(M, x, 0, r, 7))
    e.prisma('bronce', circulo(M, -.95, 0, .52, 7), M.y + 2.7, M.y + 4.4, 2, 2, pol2=circulo(M, -.55, 0, .44, 7)); e.prisma('bronce', circulo(M, -.55, 0, .44, 7), M.y + 4.4, M.y + 4.9, 2, 2, pol2=circulo(M, -.4, 0, .26, 7)); cupula(e, 'bronce', M, -.32, 0, .34, 4.85, .4, 6, 2)      # el oso, de pie
    for z in (-.26, .26): e.prisma('bronce', circulo(M, -1.05, z, .2, 5), M.y + 2.4, M.y + 3.1, 2, 2); e.tira('bronce', [M.p(-.6, 4.3, z), M.p(-.6, 4.55, z), M.p(.85, 4.25, z * .6), M.p(.85, 4.45, z * .6)], [(0, 0), (0, 1), (1, 0), (1, 1)], (.7, .7, .7))
    out.append(rect(M, -3, 3, -2, 2)); M = al_lado(t, Marco, 3662, 1, 9); e.nodo(8); r = 5.0                                       # la boca de cristal de la estacion
    cupula(e, 'cristal', M, 0, 3, r, 0, 5.6, 12, 4, 3); out.append(circulo(M, 0, 3, r + .5, 8)); return out


def bandera(e, M, x, z, y0, cual, h=9.0):
    """asta y bandera (cual 0: Espana, 1: Comunidad de Madrid)"""
    e.cuadro((30, 125), M.p(x - .09, y0, z), M.p(x + .09, y0, z), h, (0, .2, 0, 1), (.9, .9, .9)); v = (.52, .98) if cual == 0 else (.02, .48); w = 3.0; a = h * .97; b = a - 2.0
    e.tira('bandera', [M.p(x + .1 + w * q, y0 + yy + .16 * np.sin(q * 5), z + .3 * np.sin(q * 6)) for q in (0, .25, .5, .75, 1) for yy in (b, a)], [(q, vv) for q in (0, .25, .5, .75, 1) for vv in v], (1, 1, 1))


def plaza_mayor(e, t, Marco):
    """la carrera cruza la plaza: fachadas rojas con soportales a los dos lados, la Casa de la Panaderia, la estatua ecuestre y
    los dos arcos por los que se entra y se sale"""
    s0, s1 = 3935, 4105; out = []; D1, D0 = 27.0, 17.0
    def cuerpo(M, x0, x1, fondo=14):
        e.caja('arcada', M, x0, x1, 0, fondo, 0, 5.2, 16, 5.2); e.caja('mayor', M, x0, x1, 0, fondo, 5.2, 17.2, 13, 8.0); e.caja('cornisa', M, x0 - .4, x1 + .4, -.4, fondo, 17.2, 18.4, 6, 1.2); e.prisma('pizarra', rect(M, x0, x1, 0, fondo), M.y + 18.4, M.y + 22.4, 6, 4, pol2=rect(M, x0 + .2, x1 - .2, 3.4, fondo - 3.4)); e.tapa('pizarraL', rect(M, x0 + .2, x1 - .2, 3.4, fondo - 3.4), M.y + 22.4)
    for sg, D in ((1, D1), (-1, D0)):
        M = al_lado(t, Marco, (s0 + s1) / 2, sg, D); H = (s1 - s0) / 2
        for a, b in ((-H, -28), (-28, 0), (0, 28), (28, H)) if sg < 0 else ((-H, -44), (-44, -16), (16, 44), (44, H)): e.nodo(9); cuerpo(M, a, b)
        out.append(rect(M, -H, H, -.2, 15))
        if sg > 0:                                              # la Casa de la Panaderia
            e.nodo(9); e.caja('arcada', M, -16, 16, -1, 16, 0, 5.2, 16, 5.2); e.caja('salmon', M, -16, 16, -1, 16, 5.2, 20, 10.6, 7.4); e.caja('cornisa', M, -16.5, 16.5, -1.5, 16.5, 20, 21.4, 6, 1.4, techo='liso'); e.prisma('pizarra', rect(M, -10, 10, -1, 16), M.y + 21.4, M.y + 26, 6, 4.6, pol2=rect(M, -9, 9, 3, 12))
            for x in (-13, 13): e.caja('salmon', M, x - 3, x + 3, -1.2, 5, 21.4, 28, 6, 6.6); e.prisma('pizarraL', rect(M, x - 3.4, x + 3.4, -1.6, 5.4), M.y + 28, M.y + 32, 4, 4, pol2=rect(M, x - .9, x + .9, 1, 2.8)); e.prisma('pizarraL', rect(M, x - .9, x + .9, 1, 2.8), M.y + 32, M.y + 40, 4, 4, pol2=rect(M, x - .08, x + .08, 1.8, 2))
            N = type(M)(M.p(0, 0, -15.5), M.ang); e.nodo(8); g = 'granito'; b = 'bronce'                 # Felipe III a caballo
            e.caja(g, N, -1.5, 1.5, -3, 3, 0, 4.4, 3, 4.4, techo=g); e.caja('cornisa', N, -1.8, 1.8, -3.3, 3.3, 4.2, 4.8, 3, .6, techo=g)
            e.prisma(b, circulo(N, 0, -.9, .8, 7), N.y + 6.2, N.y + 7.8, 2, 2); e.caja(b, N, -.62, .62, -1.5, 1.6, 6.3, 7.7, 2, 2, techo=b); e.prisma(b, rect(N, -.36, .36, -2.3, -1.3), N.y + 7.0, N.y + 9.0, 2, 2, pol2=rect(N, -.24, .24, -2.9, -2.2)); e.caja(b, N, -.24, .24, -3.5, -2.3, 8.5, 9.0, 2, 2, techo=b)
            for x, z, y in ((-.42, -1.3, 4.8), (.42, -1.3, 5.3), (-.42, 1.4, 4.8), (.42, 1.4, 4.8)): e.caja(b, N, x - .15, x + .15, z - .16, z + .16, y, 6.5, 2, 2)
            estatua(e, N, 0, .1, 7.2, 2.7, b, 1.1); out.append(rect(N, -3, 3, -4, 4))
    for s, d in ((s0 - 6, 1), (s1 + 6, -1)):                     # los arcos: cuerpo rojo sobre un hueco para toda la calzada
        M = Marco(t.p(s), t.rumbo(s)); a = t.ancho(s) + 2.3; L, Rr = -a - D0 - 13, a + D1 + 13; hb = 8.4
        for x0, x1 in ((L, -a), (a, Rr)): e.nodo(9); e.caja('arcada', M, x0, x1, -6, 6, 0, 5.2, 16, 5.2); e.caja('mayor', M, x0, x1, -6, 6, 5.2, 17.2, 13, 8); out.append(rect(M, x0, x1, -6, 6))
        e.nodo(9)
        for z in (-6, 6): e.cuadro('mayor', M.p(-a, hb + 1, z), M.p(a, hb + 1, z), 17.2 - hb - 1, (0, round(2 * a / 13), .44, 1), (.96, .94, .9)); e.cuadro('granito', M.p(-a, hb, z), M.p(a, hb, z), 1.0, (0, 6, 0, .5), (1, .98, .94))
        e.tira('granito', [M.p(-a, hb, -6), M.p(-a, hb, 6), M.p(a, hb, -6), M.p(a, hb, 6)], [(0, 0), (0, 3), (5, 0), (5, 3)], (.5, .48, .45))
        for z in (-6, 6):                                       # las ensenanzas del arco
            q = [(a - (a * 1.0) * .0, 0)]; an = np.linspace(0, np.pi / 2, 5)
            for sg in (-1, 1): e.tira('granito', [M.p(*v, z) for w in an for v in ((sg * a, hb), (sg * (a - 5 + 5 * np.cos(w)), hb - 3.4 + 3.4 * np.sin(w)))], [(i * .5, k) for i in range(5) for k in (0, 1)], (.94, .92, .88))
        e.caja('cornisa', M, L, Rr, -6.4, 6.4, 17.2, 18.4, 6, 1.2); e.prisma('pizarra', rect(M, L, Rr, -6, 6), M.y + 18.4, M.y + 22.4, 6, 4, pol2=rect(M, L, Rr, -1, 1)); e.tapa('pizarraL', rect(M, L, Rr, -1, 1), M.y + 22.4)
    return out + [pasillo(t, s0, s1, -t.ancho(s0) - D0, t.ancho(s0) + D1)]


def austrias(e, t, Marco):
    out = []; M = al_lado(t, Marco, 4206, -1, 10); e.nodo(8); W = 21; e.caja('granito', M, -W, W, 0, 26, 0, .8, 5, 2); e.caja('hierro', M, -W, W, 0, 26, .8, 8, 14, 7.2); e.caja('cornisa', M, -W - .8, W + .8, -.8, 26.8, 8, 9, 6, 1); tejado(e, 'pizarraR', M, -W, W, 0, 26, 9, 2.8, 1.2)   # San Miguel
    e.caja('hierro', M, -W + 7, W - 7, 8, 18, 10.6, 13, 14, 2.4); tejado(e, 'pizarraR', M, -W + 7, W - 7, 8, 18, 13, 1.8, .8); out.append(rect(M, -W - 1, W + 1, -1, 27))
    M = al_lado(t, Marco, 4392, -1, 14); e.nodo(9); W = 28; c = 'piedra'                          # el Teatro Real
    e.caja('arcada', M, -W, W, 0, 50, 0, 6.6, 20, 6.6); e.caja(c, M, -W, W, 0, 50, 6.6, 21, 11, 7.2); e.caja('cornisa', M, -W - .5, W + .5, -.5, 50.5, 21, 22.6, 6, 1.6, techo='liso'); e.caja('arcada', M, -14, 14, -5, 1, 0, 6.6, 18.7, 6.6, techo='granito'); e.caja('balaustre', M, -14, 14, -5, 0, 6.6, 7.8, 4, 1.2); e.caja('columnas', M, -14, 14, -.6, 2, 7, 18, 9, 11)
    e.caja(c, M, -17, 17, 3, 44, 22.6, 30, 11, 7.2); e.caja('cornisa', M, -17.4, 17.4, 2.6, 44.4, 30, 31.2, 6, 1.2); fronton(e, 'granito', M, -12, 12, 22.6, 4, -.6, 3); tejado(e, 'plomo', M, -17, 17, 3, 44, 31.2, 5)
    for x in (-20, 20): bandera(e, M, x, 1, 22.6, int(x > 0), 7)
    out.append(rect(M, -W - 1, W + 1, -6, 51)); return out


def cervantes(e, t, Marco):
    """el estanque y el monumento, con Don Quijote y Sancho delante, dentro de la curva de la plaza de Espana"""
    s = 6000; M = de_frente(t, Marco, s, 130, -75); M = Marco(M.p(0, 0, 0), t.rumbo(s) + .3); e.nodo(9); g = 'granito'; b = 'bronce'
    e.caja(g, M, -13, 13, -20, -5, 0, .9, 5, 2); e.tapa('agua', rect(M, -12.4, 12.4, -19.4, -5.6), M.y + .8, 6); e.caja(g, M, -9, 9, -4, 10, 0, 1.6, 5, 3, techo=g); e.caja(g, M, -4.5, 4.5, 0, 8, 1.6, 6.4, 5, 4, techo=g)
    e.prisma(g, rect(M, -2.7, 2.7, 1.4, 6.8), M.y + 6.4, M.y + 29, 5, 5, pol2=rect(M, -1.7, 1.7, 2.4, 5.8)); e.caja(g, M, -2.4, 2.4, 1.8, 6.4, 29, 30.2, 4, 2, techo=g); cupula(e, g, M, 0, 4.1, 1.6, 30.2, 2.6, 8, 3); e.caja('marmol', M, -1.2, 1.2, -1.4, .2, 1.6, 4.4, 2, 2, techo='marmol'); estatua(e, M, 0, -.6, 4.2, 3.0, 'marmol')
    for x, h, k in ((-2.4, 1.0, 1), (2.6, .82, 0)):             # el hidalgo en Rocinante; el escudero en el rucio
        z = -3.6; y = 1.2; e.caja(g, M, x - 1, x + 1, z - 2.2, z + 2, 0, y, 3, 2, techo=g); e.caja(b, M, x - .42 * h, x + .42 * h, z - 1.3 * h, z + 1.3 * h, y + 1.4 * h, y + 2.4 * h, 2, 2, techo=b); e.prisma(b, rect(M, x - .24, x + .24, z - 1.6 * h, z - .9 * h), M.y + y + 2 * h, M.y + y + 3.3 * h, 2, 2, pol2=rect(M, x - .18, x + .18, z - 2.1 * h, z - 1.5 * h)); e.caja(b, M, x - .17, x + .17, z - 2.5 * h, z - 1.6 * h, y + 3 * h, y + 3.4 * h, 2, 2)
        for dx in (-.28, .28): [e.caja(b, M, x + dx - .1, x + dx + .1, z + dz - .12, z + dz + .12, y, y + 1.5 * h, 2, 2) for dz in (-1.1 * h, 1.1 * h)]
        estatua(e, M, x, z, y + 1.9 * h, 2.9 if k else 2.0, b, .9 if k else 1.5)
        if k: e.prisma(b, circulo(M, x + .75, z - .3, .06, 4), M.y + y + 1.6, M.y + y + 7.2, 2, 2)      # la lanza
    e.nodo(8)
    for x in np.arange(-15, 16, 6): e.caja('seto', M, x - 2, x + 2, 12, 13.4, 0, 1.2, 4, 2, techo='seto')
    return [rect(M, -14, 14, -21, 14), pasillo(t, 5960, 6110, -t.ancho(s) - 3, -60)]


def debod(e, t, Marco):
    """el templo, en su loma y al fondo del estanque: la nave y las dos puertas en linea"""
    M = al_lado(t, Marco, 6378, -1, 26); e.nodo(10); h = 5.0; a = rect(M, -44, 44, 0, 52); b = rect(M, -36, 36, 8, 48); e.prisma((0, 4), a, M.y, M.y + h, 12, 12, pol2=b); e.tapa((30, 65), b, M.y + h, 6); Q = type(M)(M.p(0, h, 0), M.ang); c = 'arenisca'
    e.caja('granito', Q, -11, 11, 9, 40, 0, .6, 5, 2); e.tapa('agua', rect(Q, -10.4, 10.4, 9.6, 39.4), Q.y + .56, 6)
    def puerta(z, w, H):                                       # pilono suelto: jambas en talud, dintel y gola
        for sg in (-1, 1): x0, x1 = sorted((sg * 1.7, sg * w)); e.prisma(c, rect(Q, x0, x1, z, z + 2.4), Q.y + .6, Q.y + H, 4, 4, pol2=rect(Q, x0 + (0 if sg > 0 else .5), x1 - (.5 if sg > 0 else 0), z + .2, z + 2.2))
        e.caja(c, Q, -w + .5, w - .5, z + .2, z + 2.2, H - 1.6, H, 4, 4); e.prisma(c, rect(Q, -w + .4, w - .4, z + .1, z + 2.3), Q.y + H, Q.y + H + .9, 4, 4, pol2=rect(Q, -w - .1, w + .1, z - .4, z + 2.8)); e.tapa(c, rect(Q, -w - .1, w + .1, z - .4, z + 2.8), Q.y + H + .9, 4)
    puerta(13, 4.0, 7.4); puerta(23, 3.8, 7.0)
    e.prisma(c, rect(Q, -7.5, 7.5, 33, 46), Q.y, Q.y + 6.4, 5, 5, pol2=rect(Q, -7.1, 7.1, 33.4, 45.6)); e.prisma(c, rect(Q, -7.1, 7.1, 33.4, 45.6), Q.y + 6.4, Q.y + 7.2, 5, 5, pol2=rect(Q, -7.7, 7.7, 32.8, 46.2)); e.tapa(c, rect(Q, -7.7, 7.7, 32.8, 46.2), Q.y + 7.2, 5); e.cuadro('columnas', Q.p(-4.5, .2, 32.9), Q.p(4.5, .2, 32.9), 5.4, (0, 1, 0, 1), (1, .93, .8))
    return [a, pasillo(t, 6290, 6420, -t.ancho(6378) - 26, -t.ancho(6378) - 3)]


def san_vicente(e, t, Marco):
    M = al_lado(t, Marco, 6548, 1, 7); M = type(M)(M.p(0, 0, 9), t.rumbo(6470)); e.nodo(8); g = 'granito'; W = 12.5; z0, z1 = -1.8, 1.8
    for x0, x1, H in ((-W, -8.4, 11), (-6.0, -2.9, 14), (2.9, 6.0, 14), (8.4, W, 11)): e.caja(g, M, x0, x1, z0, z1, 0, H, 5, 5)
    for x0, x1, y0, y1 in ((-8.4, -6.0, 5.2, 11), (6.0, 8.4, 5.2, 11), (-2.9, 2.9, 9.6, 14)): e.caja(g, M, x0, x1, z0, z1, y0, y1, 5, 5); e.tira(g, [M.p(x0, y0, z0), M.p(x0, y0, z1), M.p(x1, y0, z0), M.p(x1, y0, z1)], [(0, 0), (0, 1), (1, 0), (1, 1)], (.55, .54, .52))
    e.caja('cornisa', M, -W - .3, W + .3, z0 - .3, z1 + .3, 11, 11.9, 6, .9, techo=g); e.caja('cornisa', M, -6.4, 6.4, z0 - .4, z1 + .4, 14, 15.1, 6, 1.1, techo=g); fronton(e, g, M, -6.4, 6.4, 15.1, 2.6, z0 - .4, 4.4); fronton(e, g, M, -6.4, 6.4, 15.1, 2.6, z1 + .4, .01)
    for x in (-4.4, 4.4): [e.prisma('marmol', circulo(M, x, z, .55, 7), M.y + .8, M.y + 12.6, 3, 6) for z in (z0 - .5, z1 + .5)]
    for x in (-10.4, 10.4): e.prisma('marmol', circulo(M, x, 0, .7, 6), M.y + 11.9, M.y + 14.2, 2, 2, pol2=circulo(M, x, 0, .35, 6))
    return [rect(M, -W - 1, W + 1, -3, 3)]


def sabatini(e, t, Marco):
    """los jardines al pie del palacio: setos en laberinto, estanque y cipreses"""
    M = de_frente(t, Marco, 6760, 186, 26); out = [rect(M, -34, 50, -1, 8)]
    e.nodo(8); e.caja('granito', M, -9, 9, -18, -8, 0, .7, 5, 2); e.tapa('agua', rect(M, -8.4, 8.4, -17.4, -8.6), M.y + .6, 6); [e.cruz('chorro', M.p(x, .6, -13), 1.4, 3.2) for x in (-5, 5)]
    for x0 in (13, 29): 
        e.nodo(8); q = (x0, x0 + 13, -20, -7)
        for a in ((q[0], q[1], q[2], q[2] + 1), (q[0], q[1], q[3] - 1, q[3]), (q[0], q[0] + 1, q[2], q[3]), (q[1] - 1, q[1], q[2], q[3]), (q[0] + 4, q[1] - 4, q[2] + 4, q[3] - 4)): e.caja('seto', M, *a, 0, 1.3, 4, 2, techo='seto')
        e.tapa('flores', rect(M, q[0] + 1, q[1] - 1, q[2] + 1, q[3] - 1), M.y + .2, 6)
    e.nodo(8)
    for x in np.arange(-26, 48, 7.0): e.cruz('cipres', M.p(x, 0, -3), 2.4, 9.5 + (x % 3))
    return out + [rect(M, -12, 46, -24, -4)]


TODOS = ((retiro, 0), (glorieta, 0), (neptuno, 2), (hoteles, 1), (prado, 1), (botanico, 0), (atocha, 1), (reina_sofia, 1), (sol, 1), (plaza_mayor, 1), (austrias, 1), (cervantes, 1), (debod, 1), (san_vicente, 1), (sabatini, 0))
