"""madrid_mon.py: los monumentos de MADRID DREAM, en volumenes propios (nada de modelos ajenos). Cada uno se coloca por su
sitio en el trazado (s, desvio, metros por delante) y devuelve la planta que ocupa."""
import numpy as np
import madrid_tex as mt


def circulo(M, x, z, r, n=12, fase=0.0): return [M.q(x + r * np.cos(a), z + r * np.sin(a)) for a in fase + np.arange(n) * 2 * np.pi / n]
def rect(M, x0, x1, z0, z1): return [M.q(x0, z0), M.q(x1, z0), M.q(x1, z1), M.q(x0, z1)]


def cupula(e, tex, M, x, z, r, y, alto, n=10, pasos=4, mu=4, tono=1.0):
    a = circulo(M, x, z, r, n)
    for i in range(pasos):
        f0, f1 = i / pasos * np.pi / 2, (i + 1) / pasos * np.pi / 2; b = circulo(M, x, z, max(.15, r * np.cos(f1)), n)
        e.prisma(tex, a, M.y + y + alto * np.sin(f0), M.y + y + alto * np.sin(f1), mu, 4, pol2=b, tono=tono * (.85 + .15 * i / pasos)); a = b


def estatua(e, M, x, z, y, h, tex='bronce', ancho=1.0):
    """figura de pie, en cuatro troncos"""
    n = 6
    for r0, r1, a, b in ((.17, .12, 0, .5), (.12, .17, .5, .74), (.17, .05, .74, .84), (.075, .07, .84, 1)):
        e.prisma(tex, circulo(M, x, z, r0 * h * ancho, n), M.y + y + a * h, M.y + y + b * h, 2, 2, pol2=circulo(M, x, z, r1 * h * ancho, n))


def pasillo(t, s0, s1, l0, l1):
    """sitio que se deja libre (vista al monumento)"""
    return [t.p(s, l)[[0, 2]] for s, l in ((s0, l0), (s0, l1), (s1, l1), (s1, l0))]


def alcala(e, t, Marco):
    s = 166; M = Marco(t.p(s, -(46)), t.rumbo(s)); e.nodo(8); W = 22; D = 5
    for z in (-D, D): e.cuadro('alcala', M.p(-W, 0, z), M.p(W, 0, z), 22, (0, 1, 0, 1), (1, .98, .94) if z < 0 else (.72, .73, .78))
    for x in (-21.5, 21.5): e.cuadro('granito', M.p(x, 0, -D), M.p(x, 0, D), 14.6, (0, 2, 0, 3), (.8, .79, .77))
    for cx, r, h in ((-17.3, 1.6, 6.6), (-7.2, 2.15, 7.6), (0, 2.15, 7.9), (7.2, 2.15, 7.6), (17.3, 1.6, 6.6)):   # jambas y techos de los vanos
        for x in (cx - r, cx + r): e.cuadro('granito', M.p(x, 0, -D), M.p(x, 0, D), h, (0, 2, 0, 1.5), (.62, .61, .6))
        e.tira('granito', [M.p(cx - r, h + (2 if r > 2 else 0), -D), M.p(cx - r, h + (2 if r > 2 else 0), D), M.p(cx + r, h + (2 if r > 2 else 0), -D), M.p(cx + r, h + (2 if r > 2 else 0), D)], [(0, 0), (0, 2), (1, 0), (1, 2)], (.5, .49, .48))
    e.tapa('granito', rect(M, -21.5, 21.5, -D, D), M.y + 14.6, 6); e.caja('granito', M, -7.6, 7.6, -D + .1, D - .1, 14.6, 18.6, 6, 6, caras=(1, 3))
    q = [(7.6 * np.sin(a), 18.8 + 2.1 * np.cos(a)) for a in np.linspace(-np.pi / 2, np.pi / 2, 9)]
    e.tira('granito', [M.p(x, y, z) for x, y in q for z in (-D, D)], [(i / 3, k * 2) for i in range(9) for k in (0, 1)], (.95, .93, .88))
    e.nodo(7); e.tapa((0, 4), circulo(M, 0, 0, 27, 14), M.y + .16, 9)
    return [rect(M, -24, 24, -9, 9), pasillo(t, 20, 150, -t.ancho(80) - 3, -62)]


def cibeles(e, t, Marco):
    s = 752; M = Marco(t.p(s, -35), t.rumbo(s)); e.nodo(8); g = 'granito'
    e.prisma(g, circulo(M, 0, 0, 16, 16), M.y, M.y + 1.1, 5, 2); e.tapa('agua', circulo(M, 0, 0, 15.4, 16), M.y + .9, 6); e.tapa((0, 4), circulo(M, 0, 0, 19, 16), M.y + .17, 7)
    e.prisma(g, circulo(M, 0, 0, 6.5, 10), M.y + .9, M.y + 2.6, 4, 2, pol2=circulo(M, 0, 0, 5, 10)); e.tapa(g, circulo(M, 0, 0, 5, 10), M.y + 2.6, 4)
    mar = 'marmol'; e.caja(mar, M, -1.5, 1.5, -.4, 3.2, 2.6, 4.6, 3, 3, techo=mar)               # el carro
    for x in (-1.9, 1.9): e.prisma(mar, [M.q(x - .15, 0), M.q(x + .15, 0), M.q(x + .15, 2.6), M.q(x - .15, 2.6)], M.y + 2.7, M.y + 5, 2, 2)
    e.caja(mar, M, -.8, .8, 1.0, 2.4, 4.6, 6.0, 2, 2); estatua(e, M, 0, 1.4, 5.0, 4.0, mar, 1.15)  # la diosa sentada
    for x in (-1.6, 1.6):                                       # los leones
        e.caja(mar, M, x - .6, x + .6, -4.4, -1.4, 3.2, 4.7, 2, 2, techo=mar); e.prisma(mar, circulo(M, x, -4.5, 1.0, 7), M.y + 3.9, M.y + 5.7, 2, 2, pol2=circulo(M, x, -4.5, .6, 7))
        for z in (-4.2, -1.8): e.caja(mar, M, x - .5, x + .5, z - .25, z + .25, 2.4, 3.3, 2, 2)
    for a in np.arange(8) * np.pi / 4: e.cruz('chorro', M.p(11 * np.cos(a), .9, 11 * np.sin(a)), 1.8, 4.2)
    return [circulo(M, 0, 0, 20, 8), pasillo(t, 690, 800, -t.ancho(752) - 3, -40)]


def palacio_cibeles(e, t, Marco):
    s = 640; M = Marco(t.p(s, -98), t.rumbo(600) + .1); e.nodo(9); p = 'palacio'
    e.caja(p, M, -36, 36, 0, 40, 0, 27, 18, 27, techo='liso')
    for x in (-36, 36): e.caja(p, M, x - 6, x + 6, -3, 10, 0, 38, 12, 19, techo='liso'); e.prisma('liso', circulo(M, x, 3, 4, 8), M.y + 38, M.y + 47, 3, 4, pol2=circulo(M, x, 3, 2.6, 8)); cupula(e, 'pizarraL', M, x, 3, 2.7, 47, 4, 8, 3)
    e.caja(p, M, -11, 11, 6, 26, 27, 48, 11, 21, techo='liso')
    for x in (-10, 10):
        for z in (7, 25): e.prisma('liso', circulo(M, x, z, 1.6, 6), M.y + 44, M.y + 58, 3, 4, pol2=circulo(M, x, z, .5, 6))
    e.prisma(p, circulo(M, 0, 16, 7, 8), M.y + 48, M.y + 60, 6, 12); cupula(e, 'pizarraL', M, 0, 16, 7, 60, 6, 8, 3); return [rect(M, -43, 43, -4, 41)]


def metropolis(e, t, Marco):
    s = 1130; M = Marco(t.p(s) - np.array([np.sin(t.rumbo(s)), 0, np.cos(t.rumbo(s))]) * 100, t.rumbo(s)); e.nodo(9); h = 25; b = 'blanco'
    pol = [M.q(-15, 8)] + [M.q(9 * np.cos(a), 7 + 9 * np.sin(a)) for a in np.radians((200, 230, 255, 285, 310, 340))] + [M.q(15, 8), M.q(19, 40), M.q(-19, 40)]
    e.prisma('tiendas', pol, M.y, M.y + 6, 12, 6, base=.8); e.prisma(b, pol, M.y + 6, M.y + h, 9, 10.5); e.prisma('cornisa', pol, M.y + h, M.y + h + 1.8, 6, 1.8); e.tapa('liso', pol, M.y + h + 1.8)
    e.prisma('columnas', circulo(M, 0, 8, 7.4, 14), M.y + h + 1.8, M.y + h + 7, 3.4, 7.2); e.prisma('cornisa', circulo(M, 0, 8, 7.9, 14), M.y + h + 7, M.y + h + 8.2, 5, 1.2)
    cupula(e, 'pizarraO', M, 0, 8, 7.2, h + 8.2, 7.5, 12, 5, 6); e.prisma('oro', circulo(M, 0, 8, 1.6, 8), M.y + h + 15.6, M.y + h + 17.6, 3, 3); estatua(e, M, 0, 8, h + 17.6, 4.5)
    for sg in (-1, 1): e.tira('bronce', [M.p(0, h + 21.2, 8.3), M.p(sg * .4, h + 19.6, 8.3), M.p(sg * 2.6, h + 22.6, 8.8)], [(0, 0), (1, 0), (1, 1)], (.9, .85, .7))   # las alas
    a = [M.q(-14, 12), M.q(14, 12), M.q(18, 39), M.q(-18, 39)]; c = [M.q(-12, 14), M.q(12, 14), M.q(16, 37), M.q(-16, 37)]; e.prisma('pizarra', a, M.y + h + 1.8, M.y + h + 6.5, 6, 4.7, pol2=c); e.tapa('liso', c, M.y + h + 6.5)
    return [[M.q(-15, -3), M.q(15, -3), M.q(20, 41), M.q(-20, 41)], [M.q(-16, -75), M.q(16, -75), M.q(20, 6), M.q(-24, 6)]]


def capitol(e, t, Marco):
    s = 1895; M = Marco(t.p(s) - np.array([np.sin(t.rumbo(s)), 0, np.cos(t.rumbo(s))]) * 101, t.rumbo(s)); e.nodo(9)
    def planta(r, f, an): return [M.q(-an, f)] + [M.q(r * np.cos(a), r + r * np.sin(a)) for a in np.radians((190, 220, 250, 290, 320, 350))] + [M.q(an, f)]
    p = planta(8.5, 38, 18); e.prisma('tiendas', p, M.y, M.y + 6, 12, 6, base=.8); e.prisma('capitol', p, M.y + 6, M.y + 38, 12, 8); e.prisma('cornisa', p, M.y + 38, M.y + 39.2, 6, 1.2); e.tapa('liso', p, M.y + 39.2)
    q = planta(7.2, 26, 11); e.prisma('capitol', q, M.y + 39.2, M.y + 47, 12, 8); e.tapa('liso', q, M.y + 47); e.prisma('liso', circulo(M, 0, 7.5, 4.6, 10), M.y + 47, M.y + 54, 5, 5); e.tapa('liso', circulo(M, 0, 7.5, 4.6, 10), M.y + 54)
    e.nodo(8); e.cuadro((30, 130), M.p(-5.5, 40.5, -.4), M.p(5.5, 40.5, -.4), 11, (0, 1, 0, 1), (1, 1, 1))   # el rotulo: el del port
    return [[M.q(-10, -2), M.q(10, -2), M.q(20, 39), M.q(-20, 39)], [M.q(-13, -75), M.q(13, -75), M.q(17, 6), M.q(-20, 6)]]


def telefonica(e, t, Marco):
    s = 1600; M = Marco(t.p(s, t.ancho(s) + 11), t.rumbo(s) - np.pi / 2); e.nodo(9); p = 'piedra'
    e.caja('tiendas', M, -20, 20, 0, 26, 0, 6, 14, 6, base=.8); e.caja(p, M, -20, 20, 0, 26, 6, 46, 13, 7.2, techo='liso'); e.caja(p, M, -13, 13, 2, 22, 46, 62, 13, 7.2, techo='liso'); e.caja(p, M, -7, 7, 4, 18, 62, 76, 14, 7.2, techo='liso')
    e.caja('liso', M, -4, 4, 7, 15, 76, 82, 5, 5, techo='liso'); e.prisma('granito', circulo(M, 0, 11, 1, 6), M.y + 82, M.y + 90, 3, 3, pol2=circulo(M, 0, 11, .2, 6)); return [rect(M, -21, 21, -1, 27)]


def espana(e, t, Marco):
    out = []; s = 2690; M = Marco(t.p(s, 42), t.rumbo(s) - np.pi / 2); e.nodo(10); b, o = 'espanab', 'espana'   # piedra blanca con panos ocres
    def cuerpo(W, z0, z1, y0, y1, p):
        """un cuerpo: piedra clara y, en el centro de las cuatro caras, el pano ocre de p de medio ancho"""
        e.caja(b, M, -W, W, z0, z1, y0, y1, 18, 14, techo='liso'); e.caja('cornisa', M, -W - .3, W + .3, z0 - .3, z1 + .3, y1 - 2.4, y1, 6, 2.4)
        if p: e.cuadro(o, M.p(-p, y0, z0 - .25), M.p(p, y0, z0 - .25), y1 - y0 - 4, (0, round(p / 9 * 1.0) or 1, 0, (y1 - y0 - 4) / 14), (.97, .95, .9))
        for x in (-W + 1, W - 1):
            for z in (z0 + 1, z1 - 1): e.prisma('liso', circulo(M, x, z, 1, 5), M.y + y1, M.y + y1 + 4.5, 3, 4, pol2=circulo(M, x, z, .15, 5))
    e.caja('tiendas', M, -40, 40, 0, 44, 0, 6, 14, 6, base=.8); cuerpo(40, 0, 44, 6, 46, 0); cuerpo(26, -3, 40, 6, 78, 13); cuerpo(13, -1, 32, 78, 106, 0)
    for x in (-33, 33): e.cuadro(o, M.p(x - 5, 6, -.25), M.p(x + 5, 6, -.25), 34, (0, 1, 0, 34 / 14), (.97, .95, .9))
    e.caja('liso', M, -5, 5, 8, 20, 106, 117, 5, 5, techo='liso'); e.caja(b, M, -5, 5, -4.5, 0, 0, 20, 10, 14, techo='liso')
    out.append(rect(M, -41, 41, -5, 45)); s = 2580; M = Marco(t.p(s, 42), t.rumbo(s) - np.pi / 2); e.nodo(10); b = 'blanca'
    e.caja('tiendas', M, -18, 18, 0, 34, 0, 5, 14, 5, base=.8); e.caja(b, M, -18, 18, 0, 34, 5, 40, 11, 14, techo='liso'); e.caja(b, M, -9, 18, 2, 32, 40, 62, 11, 14, techo='liso')   # escalonada por un lado
    e.caja(b, M, 0, 18, 1, 25, 5, 118, 9, 14, techo='liso'); e.caja(b, M, 2, 16, 3, 23, 118, 128, 7, 10, techo='liso'); e.prisma('liso', circulo(M, 9, 13, 1.2, 5), M.y + 128, M.y + 142, 3, 4, pol2=circulo(M, 9, 13, .15, 5))
    out.append(rect(M, -19, 19, -1, 35)); return out


def palacio_real(e, t, Marco):
    s = 3095; M = Marco(t.p(s, 42), t.rumbo(s) - np.pi / 2); e.nodo(10); p = 'palacio'; W = 62
    e.caja(p, M, -W, W, 0, 110, 0, 30, 19, 30, techo='liso'); e.caja('balaustre', M, -W, W, 0, 110, 30, 32.4, 4, 2.4)
    for x in (-W, 0, W): e.caja(p, M, x - 11, x + 11, -3, 6, 0, 30, 11, 30, techo='liso'); e.caja('balaustre', M, x - 11, x + 11, -3, 6, 30, 32.4, 4, 2.4)
    e.caja('granito', M, -7, 7, -3.2, 2, 30, 37, 6, 6, techo='granito')
    for x in np.linspace(-W + 4, W - 4, 11): estatua(e, M, x, .4, 32.4, 4.5, 'marmol')
    out = [rect(M, -W - 12, W + 12, -4, 111)]
    s = 3240; M = Marco(t.p(s, 36), t.rumbo(s) - np.pi / 2); e.nodo(10); W = 24
    e.caja(p, M, -W, W, 0, 74, 0, 26, 12, 26, techo='pizarraL')
    for x in (-W + 5, W - 5):                                   # las torres: campanario y chapitel gris
        e.caja(p, M, x - 5, x + 5, -2, 9, 0, 36, 10, 18, techo='liso'); e.caja('columnas', M, x - 4.2, x + 4.2, -1.2, 8.2, 36, 45, 5, 9, techo='liso'); e.prisma('plomo', circulo(M, x, 3.5, 4.4, 8), M.y + 45, M.y + 50, 4, 4, pol2=circulo(M, x, 3.5, 2, 8))
        e.prisma('plomo', circulo(M, x, 3.5, 1.6, 8), M.y + 50, M.y + 60, 4, 4, pol2=circulo(M, x, 3.5, .15, 8))
    e.caja('columnas', M, -9, 9, -1.4, 3, 4, 22, 9, 18); e.tira('granito', [M.p(-10, 22, -1.5), M.p(0, 28, -1.5), M.p(10, 22, -1.5)], [(0, 0), (1, 1), (2, 0)], (.95, .93, .9))
    e.caja(p, M, -9, 9, 12, 70, 26, 34, 12, 16, techo='plomo'); e.prisma('columnas', circulo(M, 0, 44, 10, 12), M.y + 34, M.y + 46, 5, 12); e.prisma('cornisa', circulo(M, 0, 44, 10.6, 12), M.y + 45, M.y + 46.4, 5, 1.4)
    cupula(e, 'plomo', M, 0, 44, 10.2, 46.4, 13, 12, 5); e.prisma('liso', circulo(M, 0, 44, 1.8, 8), M.y + 59, M.y + 64, 3, 3); e.prisma('plomo', circulo(M, 0, 44, 1.9, 6), M.y + 64, M.y + 73, 2, 2, pol2=circulo(M, 0, 44, .12, 6))
    out.append(rect(M, -W - 1, W + 1, -3, 75)); return out


def bernabeu(e, t, Marco):
    s = 4225; c = t.p(s, 118); M = Marco(c, t.rumbo(s)); e.nodo(10); n = 28
    def pl(k, a=88, b=100): return [M.q(k * a * np.sign(np.cos(f)) * abs(np.cos(f)) ** .55, k * b * np.sign(np.sin(f)) * abs(np.sin(f)) ** .55) for f in np.arange(n) * 2 * np.pi / n]
    for k0, k1, y0, y1, tx, m in ((.93, .97, 0, 7, 'vidrio', 10), (.97, 1.02, 7, 22, 'acero', 24), (1.02, 1.0, 22, 40, 'acero', 24), (1.0, .9, 40, 52, 'acero', 24)): e.prisma(tx, pl(k0), M.y + y0, M.y + y1, m, 18, pol2=pl(k1), v0=y0 / 18)
    e.prisma('acero', pl(.9), M.y + 52, M.y + 56, 24, 18, pol2=pl(.62)); e.tapa('liso', pl(.62), M.y + 55.9, 20, .8)
    return [pl(1.03)[::2]]


def kio(e, t, Marco):
    s = 4810; out = []
    for sg in (-1, 1):
        M = Marco(t.p(s, sg * 58), t.rumbo(s)); e.nodo(10); a = 17.5; inc = -sg * 30.4   # 14,3 grados: 30,4 m en 114
        for i in range(6):
            f0, f1 = i / 6, (i + 1) / 6; e.prisma('kio', rect(M, -a + inc * f0, a + inc * f0, -a, a), M.y + 114 * f0, M.y + 114 * f1, 17.5, 19, pol2=rect(M, -a + inc * f1, a + inc * f1, -a, a))
        e.tapa('liso', rect(M, -a + inc, a + inc, -a, a), M.y + 114); out.append(rect(M, -a - 1, a + 1, -a - 1, a + 1))
        for z in (-a - .15, a + .15):                           # el aspa y los marcos de la fachada
            for f in (0, .333, .667, .985): e.cuadro('lama', M.p(-a + inc * f, 114 * f, z), M.p(a + inc * f, 114 * f, z), 1.7, (0, 8, 0, 1), (.98, .98, 1))
            for x in (-a, a - 1.6): e.tira('lama', [M.p(x, 0, z), M.p(x + 1.6, 0, z), M.p(x + inc, 114, z), M.p(x + 1.6 + inc, 114, z)], [(0, 0), (1, 0), (0, 8), (1, 8)], (.98, .98, 1))
            for x0, x1 in ((-a, a), (a, -a)): e.tira('lama', [M.p(x0, 0, z), M.p(x0 + 1.6 * np.sign(x1), 0, z), M.p(x1 + inc, 114, z), M.p(x1 + inc + 1.6 * np.sign(x1) * -1, 114, z)], [(0, 0), (1, 0), (0, 8), (1, 8)], (.92, .92, .95))
    return out


def cuatro_torres(e, t, Marco):
    # presiden la meta (5,4 km): en arco, de la izquierda de la pancarta al frente, que es a donde mira la camara al acabar
    s = 5398; out = []; T = t.rumbo(s); c = t.p(s); f = np.array([-np.sin(T), 0, -np.cos(T)]); r = np.array([np.cos(T), 0, -np.sin(T)])
    for i, (x, z) in enumerate(((-96, 45), (-98, 125), (-78, 205), (-30, 300), (34, 318))):
        M = Marco(c + f * z + r * x, T); e.nodo(11); a = 17
        if i == 0:                                              # la de los dos nucleos y los huecos
            for x in (-a, a - 6): e.caja('oficina', M, x, x + 6, -13, 13, 0, 248, 12, 16, techo='liso')
            for y0, y1 in ((22, 92), (98, 166), (172, 236)): e.caja('vidrio', M, -a + 6, a - 6, -12, 12, y0, y1, 11, 14, techo='liso')
            e.caja('liso', M, -a + 6, a - 6, -13, 13, 240, 248, 11, 8, techo='liso')
        elif i == 1:                                            # triangular de vertices redondos
            p = [M.q(19 * np.cos(q), 19 * np.sin(q)) for q in np.radians((80, 100, 200, 220, 320, 340))]; e.prisma('vidrio', p, M.y, M.y + 236, 12, 16); e.tapa('liso', p, M.y + 236)
        elif i == 2:                                            # la tallada como un cristal
            b = rect(M, -a, a, -a, a); d = [M.q(-a, -a + 9), M.q(a - 9, -a), M.q(a, a - 9), M.q(-a + 9, a)]; e.prisma('cristal', b, M.y, M.y + 120, 12, 16, pol2=[(np.array(u) + np.array(v)) / 2 for u, v in zip(b, d)])
            e.prisma('cristal', [(np.array(u) + np.array(v)) / 2 for u, v in zip(b, d)], M.y + 120, M.y + 249, 12, 16, pol2=d); e.tapa('cristal', d, M.y + 249)
        elif i == 3:                                            # la de arcos que se cruzan: base cuadrada, alto ojival
            b = rect(M, -a, a, -a, a); d = [M.q(0, -a), M.q(a, 0), M.q(0, a), M.q(-a, 0)]
            for y0, y1, u, v in ((0, 90, 0, .35), (90, 170, .35, .75), (170, 224, .75, 1)): e.prisma('oficina', [np.array(m) * (1 - u) + np.array(n) * u for m, n in zip(b, d)], M.y + y0, M.y + y1, 12, 16, pol2=[np.array(m) * (1 - v) + np.array(n) * v for m, n in zip(b, d)])
            e.tapa('liso', d, M.y + 224)
        else:                                                   # Caleido: la T invertida, mas baja
            e.caja('vidrio', M, -20, 20, -24, 24, 0, 16, 12, 16, techo='liso'); e.caja('oficina', M, -8, 8, -21, 21, 16, 181, 14, 16, techo='liso')
        out.append(rect(M, -20, 20, -24, 24))
    return out


def monumentos(e, t, Marco):
    def f(q, g): P[q] = g(), 0; e.noche and P.__setitem__(q + '_n', (mt.de_noche(g, len(P)), 0))
    P = e.prop; P['alcala'] = mt.alcala(), 1; f('palacio', lambda: mt.palacio()); P['acero'] = mt.estadio(), 0; P['agua'] = mt.liso((92, 140, 158), 32, 32, 14), 0; P['marmol'] = mt.liso((226, 222, 212), 32, 32, 7), 0
    P['bronce'] = mt.liso((92, 88, 70), 32, 32, 9), 0; P['oro'] = mt.liso((214, 168, 70), 32, 32, 12), 0; f('capitol', lambda: mt.ladrillo((212, 200, 178), (232, 224, 206), 3, 2, 64, 64))
    f('espana', lambda: mt.ladrillo((178, 146, 108), (226, 220, 206), 5, 4)); f('espanab', lambda: mt.ladrillo((226, 224, 216), (242, 240, 234), 6, 4)); f('blanca', lambda: mt.ladrillo((224, 220, 210), (240, 238, 232), 3, 4)); f('kio', lambda: mt.vidrio((58, 64, 72), (128, 120, 116), 10, 10, 128, 128, semilla=4))
    f('cristal', lambda: mt.vidrio((150, 178, 194), (120, 144, 160), 5, 8))
    im, d = mt.lienzo(64, 64, (196, 188, 172, 255))             # columnata
    mt.R(d, 0, 0, 64, 6, (222, 214, 198, 255)); mt.R(d, 0, 6, 64, 64, (92, 94, 98, 255))
    for i in range(2): x = 6 + i * 32; mt.R(d, x, 6, x + 13, 64, (216, 208, 192, 255)); mt.R(d, x + 9, 10, x + 13, 60, (164, 156, 142, 255)); mt.R(d, x - 2, 6, x + 15, 11, (228, 220, 204, 255)); mt.R(d, x - 2, 59, x + 15, 64, (222, 214, 198, 255))
    P['columnas'] = mt.baja(im, 3), 0
    im, d = mt.lienzo(64, 32); mt.R(d, 0, 0, 64, 6, (222, 214, 198, 255)); mt.R(d, 0, 27, 64, 32, (210, 202, 186, 255)); mt.R(d, 0, 0, 7, 32, (216, 208, 192, 255))
    for i in range(7): x = 10 + i * 8; mt.R(d, x, 6, x + 4, 27, (206, 198, 182, 255)); mt.R(d, x - 1, 14, x + 5, 21, (216, 208, 192, 255))
    b = mt.baja(im); b[..., 3] = np.where(b[..., 3] > 127, 255, 0); P['balaustre'] = b, 1
    a = mt.pizarra(64, 64, False).astype(int); a[:, 28:36, :3] = (206, 162, 66); a[6:12, :, :3] = (206, 162, 66); P['pizarraO'] = a.clip(0, 255).astype(np.uint8), 0
    y, x = np.mgrid[0:64, 0:32]; r = np.random.RandomState(3).rand(64, 32); w = 2 + 9 * np.sin(np.clip((64 - y) / 64, 0, 1) * np.pi * .62); m = (abs(x - 15.5) < w) & (r > .42); a = np.zeros((64, 32, 4), np.uint8); a[..., :3] = 236; a[..., 3] = m * 255; P['chorro'] = a, 1
    P['plomo'] = mt.liso((128, 142, 156), 32, 32, 9), 0; P['lama'] = mt.liso((168, 164, 160), 16, 16, 3), 0
    out = []
    for q, foco in ((alcala, 1), (cibeles, 2), (palacio_cibeles, 1), (metropolis, 1), (capitol, 0), (telefonica, 1), (espana, 1), (palacio_real, 1), (bernabeu, 3), (kio, 0), (cuatro_torres, 0)):
        e.foco = (None, (1.0, .80, .52), (.92, .90, 1.0), (.50, .58, 1.0))[foco] if e.noche else None; out += q(e, t, Marco)      # de noche, con focos
    e.foco = None
    return out
