"""madrid_calle.py: la vida de la calle de MADRID DREAM (Rev 2.15.83): arboles, farolas, publico, senales, porticos, autobuses y
coches parados, bocas de metro, marquesinas, quioscos, terrazas, semaforos y banderas. Todo lo pequeno, agrupado por tramos."""
import numpy as np
import madrid, madrid_traza
from madrid import Marco, PASOS, SOL
from madrid_mon import rect, circulo
from madrid_mon2 import al_lado, bandera


def zona(s, sg):
    for a, b, l, z in madrid.ZONAS:
        if a <= s < b and l in (0, sg): return z
    return 'nada'


def fuera_del_tunel(s, m=14): return not (madrid_traza.TUNEL[0] - m < s < madrid_traza.TUNEL[1] + m)


def arboles(e, t, libre):
    r = np.random.RandomState(7); n = 0
    for s in range(-150, t.largo - 4, 12):
        if not fuera_del_tunel(s): continue
        for sg in (-1, 1):
            z = zona(s, sg); d = [4.2] if z in ('media', 'plaza') and s % 24 == 6 else [5] + [14] * (s % 48 < 12) if z == 'norte' and s // 12 % 2 else []
            if z == 'paseo': d = [5, 13] if s // 12 % 2 else [9]
            if 1560 < s < 2790 and z == 'media' and s // 12 % 2: d = [4.2]                       # el paseo del Prado: hilera seguida
            if z == 'parque': d = [4 + r.uniform(0, 3), 15 + r.uniform(0, 9)] + [30 + r.uniform(0, 16)] * (s // 12 % 2)
            if z in ('ronda', 'anillo') and sg > 0 and (s > 420 or s < 200): d = [6 + r.uniform(0, 4), 19 + r.uniform(0, 9)]
            if z == 'jardin' and s % 36 < 12: d = [34, 40]
            for q in d:
                w = sg * (t.ancho(s) + 2.1 + q); lat = t.hueco(s, w)
                if abs(lat) < abs(w) - 6: continue
                p = t.p(s + r.uniform(-3, 3), lat, .1); c = [p[[0, 2]] + np.array(v) * 1.6 for v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if not libre(c): continue
                e.grupo(('a', s // 36, sg, q > 12)); al = r.uniform(8.5, 12) * (1.15 if z == 'parque' else 1); e.cruz((30, 116) if r.rand() < .7 else (0, 107), p, al * .95, al, r.uniform(.82, 1), r.uniform(0, 1.5)); n += 1
                if not e.noche and q < 8:                       # su sombra, hacia donde no da el sol
                    o = p + np.array([-SOL[0], 0, -SOL[2]]) * al * .30 + [0, .05, 0]; w = al * .42; e.tira('sombra', [o + v for v in ((-w, 0, -w), (-w, 0, w), (w, 0, -w), (w, 0, w))], [(0, 0), (0, 1), (1, 0), (1, 1)], (1, 1, 1))
    return n


def farolas(e, t):
    """cada 32 m por acera, alternadas cada 16 (las de la R05 del autor)"""
    for s in range(-140, t.largo - 16, 32):
        for sg, q in ((-1, s), (1, s + 16)):
            if not fuera_del_tunel(q, 6): continue
            e.grupo(('f', s // 64, sg)); e.cruz('farola', t.p(q, sg * (t.ancho(q) + 3.0), .1), 2.1, 8.4, 1, t.rumbo(q))
            if e.noche: e.cruz('halo', t.p(q, sg * (t.ancho(q) + 3.0), 5.2), 4.6, 4.6, 1, t.rumbo(q), uno=True)


PUBLICO = ((-60, 150, 1), (-60, 4, -1), (1110, 1190, -1), (1250, 1300, 1), (1890, 1960, -1), (2290, 2390, -1), (3440, 3560, 1), (3565, 3660, -1), (3950, 4090, 1), (3950, 4090, -1), (4500, 4630, 1), (5160, 5300, -1), (5410, 5530, 1), (6040, 6160, 1), (8450, 8640, -1), (9500, 9600, 1), (10350, 10490, -1), (10350, 10490, 1))
def publico(e, t):
    r = np.random.RandomState(11)
    for a, b, sg in PUBLICO:
        for s in np.arange(a, b, 7.0):                          # detras de la valla
            e.grupo(('p', int(s) // 40, sg)); u = r.randint(4) * .25; v = r.randint(2) * .5; l = sg * (t.ancho(s) + 3.4)
            e.cuadro((30, 119) if r.rand() < .6 else (30, 120), t.p(s, l, .12), t.p(s + 6, sg * (t.ancho(s + 6) + 3.4), .12), 1.95, (u, u + .75, v + .01, v + .49), (.95, .94, .9))


def senales(e, t):
    """antes de cada curva; la rotonda, con las suyas"""
    k = madrid_traza.suave_k(t); ini = None; L = t.largo
    def par(q, tx, u, h=2.6, w=1.1):
        for sg in (-1, 1):
            e.nodo(7); M = Marco(t.p(q, sg * (t.ancho(q) + 2.9)), t.rumbo(q)); e.cuadro(tx, M.p(-w, 2.0, 0), M.p(w, 2.0, 0), h, (u[0], u[1], 0, 1), (1, 1, 1))
            for x in (-.6, .6): e.cuadro((30, 125), M.p(x - .07, 0, .05), M.p(x + .07, 0, .05), 2.3, (0, .2, 0, 1), (.8, .8, .8))
    for q in (120, 215): par(q, 'glorieta', (0, 1), 2.6, 1.3)
    for s in range(20, L - 60, 4):
        kk = float(t.en(s, k))
        if abs(kk) > 1 / 185.0 and ini != np.sign(kk):
            nuevo = ini is None; ini = np.sign(kk); q = max(4, s - 62)
            if not nuevo or not fuera_del_tunel(q, 40) or 200 < q < 460: continue
            ese = float(np.sign(t.en(min(s + 130, L), k))) == -ini and abs(float(t.en(min(s + 110, L), k))) > 1 / 200.0; par(q, (30, 133) if ese else (30, 134), (.5, 1) if ini > 0 else (1, .5))
        elif abs(kk) < 1 / 500.0: ini = None


def portico(e, t, s, tx, filas, n, ancho=6.0, alto=1.5, media=False):
    """portico de senales sobre la calzada: filas (de n) de la textura tx, de arriba abajo"""
    e.nodo(8); a = t.ancho(s) + 2.7; M = Marco(t.p(s), t.rumbo(s)); f = e.foco; h = 6.2; e.foco = None
    for x in ((-a, a) if not media else (a,)): e.prisma('lama', rect(M, x - .16, x + .16, .1, .42), M.y, M.y + h + 2.2, 1, 8)
    x0 = -a if not media else 0; e.caja('lama', M, x0, a, .12, .38, h + .2, h + .5, 8, 1); e.caja('lama', M, x0, a, .12, .38, h + 1.6, h + 1.9, 8, 1)
    for i, q in enumerate(filas): x = (i - (len(filas) - 1) / 2) * (ancho + .5) + (a / 2 if media else 0); e.cuadro(tx, M.p(x - ancho / 2, h, 0), M.p(x + ancho / 2, h, 0), alto * (1.25 if n > 1 else 1), (0, 1, 1 - (q + 1) / n, 1 - q / n), (1, 1, 1))
    e.foco = f


def coche(e, t, s, sg, d, tx):
    """un turismo parado junto a la acera: caja, cabina ahusada y lunas"""
    o = t.p(s, sg * (t.ancho(s) + 2.1 + d), .14); M = Marco(o, t.rumbo(s) - np.pi / 2); L, W = 2.25, .88; e.grupo(('c', int(s) // 30, sg)); f = lambda x0, x1, z0, z1: rect(M, x0, x1, z0, z1)
    e.prisma(tx, f(-L, L, -W, W), M.y + .22, M.y + .92, 4.5, 1.4, v0=.5, caras=(0, 2)); e.cuadro(tx, M.p(L, .22, -W), M.p(L, .22, W), .7, (0, .5, 0, .45), (.92, .92, .92)); e.cuadro(tx, M.p(-L, .22, W), M.p(-L, .22, -W), .7, (.5, 1, 0, .45), (.85, .85, .85)); e.tapa('liso', f(-L, L, -W, W), M.y + .92, 4, 1.05)
    e.prisma('lunas', f(-1.75, .95, -W + .04, W - .04), M.y + .92, M.y + 1.46, 2.4, .54, pol2=f(-1.25, .25, -W + .2, W - .2)); e.tapa('liso', f(-1.25, .25, -W + .2, W - .2), M.y + 1.46, 4, 1.08)
    if tx == 'policia': e.caja('agua', M, -.75, -.45, -.55, .55, 1.46, 1.6, 1, 1, techo='agua')
    e.tapa('nicho', f(-L + .1, L - .1, -W, W), M.y + .03, 4, .4)


def autobus(e, t, s, sg, d):
    M = Marco(t.p(s, sg * (t.ancho(s) + 2.1 + d), .14), t.rumbo(s) - np.pi / 2); L, W, H = 6.0, 1.25, 3.1; e.nodo(8)
    e.prisma('autobus', rect(M, -L, L, -W, W), M.y + .16, M.y + H, 12, (H - .16) * 2, v0=.5, caras=(0, 2)); e.cuadro('autobus', M.p(L, .16, -W), M.p(L, .16, W), H - .16, (0, .5, 0, .5), (.95, .95, .95)); e.cuadro('autobus', M.p(-L, .16, W), M.p(-L, .16, -W), H - .16, (.5, 1, 0, .5), (.88, .88, .88)); e.tapa('liso', rect(M, -L, L, -W, W), M.y + H, 6)


def marquesina(e, t, s, sg):
    M = al_lado(t, Marco, s, sg, 4.6); e.grupo(('m', int(s) // 40, sg)); e.cuadro('parada', M.p(-2.4, .1, 1.3), M.p(2.4, .1, 1.3), 2.5, (0, 1, 0, 1), (1, 1, 1))
    for x in (-2.4, 2.4): e.cuadro('parada', M.p(x, .1, .1), M.p(x, .1, 1.3), 2.5, (.1, .5, .1, .9), (.85, .87, .9))
    e.tapa('lama', rect(M, -2.6, 2.6, -.2, 1.5), M.y + 2.6, 3)


def boca_metro(e, t, s, sg):
    M = al_lado(t, Marco, s, sg, 5); e.grupo(('b', int(s) // 40, sg))
    for a in ((-2.6, 2.6, 2.6, 2.9), (-2.6, -2.3, 0, 2.9), (2.3, 2.6, 0, 2.9)): e.caja('granito', M, *a, .1, 1.15, 3, 2, techo='granito')
    e.tapa('nicho', rect(M, -2.3, 2.3, 0, 2.6), M.y + .2, 3, .5); e.cuadro((30, 125), M.p(-.08, .1, 2.7), M.p(.08, .1, 2.7), 3.4, (0, .2, 0, 1), (.8, .8, .8)); N = Marco(M.p(0, 3.3, 2.6), t.rumbo(s)); e.cuadro('metro', N.p(-1, 0, 0), N.p(1, 0, 0), 2, (0, 1, 0, 1), (1, 1, 1))


def quiosco(e, t, s, sg):
    M = al_lado(t, Marco, s, sg, 5.4); e.grupo(('b', int(s) // 40, sg)); p = circulo(M, 0, 1.6, 1.7, 6, np.pi / 6); e.prisma('kiosco', p, M.y + .1, M.y + 2.7, 1.7, 2.6); q = circulo(M, 0, 1.6, 2.2, 6, np.pi / 6); e.prisma('plomo', q, M.y + 2.7, M.y + 3.7, 2, 2, pol2=circulo(M, 0, 1.6, .2, 6, np.pi / 6))


def terraza(e, t, s, sg, n=4, d=5.5):
    for i in range(n):
        x = s + i * 4.2; M = al_lado(t, Marco, x, sg, d + (i % 2) * 2.4); e.grupo(('t', int(s) // 40, sg)); e.prisma('sombrilla', circulo(M, 0, 0, 1.7, 8), M.y + 2.2, M.y + 2.95, 1.3, .75, pol2=circulo(M, 0, 0, .1, 8)); e.cuadro((30, 125), M.p(-.05, .1, 0), M.p(.05, .1, 0), 2.6, (0, .2, 0, 1), (.8, .8, .8)); e.prisma('liso', circulo(M, 0, 0, .55, 6), M.y + .75, M.y + .82, 2, 2); e.tapa('liso', circulo(M, 0, 0, .55, 6), M.y + .82, 2)
        for u in (-.95, .95): e.caja('bronce', M, u - .22, u + .22, -.22, .22, .1, .5, 1, 1, techo='bronce'); e.cuadro('bronce', M.p(u * 1.24, .5, -.22), M.p(u * 1.24, .5, .22), .5, (0, 1, 0, 1), (.7, .7, .7))


def todo(e, t, libre):
    puestos = []
    def cabe(s, sg, d, L=3.0, w=1.6):
        c = [t.p(s + a, sg * (t.ancho(s) + 2.1 + b))[[0, 2]] for a, b in ((-L, d - w), (-L, d + w), (L, d + w), (L, d - w))]
        if not libre(c, via=False) or any(madrid.cruzan(c, q) for q in puestos): return False
        puestos.append(c); return True
    na = 0
    for s, sg in ((-90, 1), (1080, 1), (1620, -1), (2240, 1), (2690, 1), (3064, 1), (4470, 1), (5190, 1), (8780, 1), (9230, -1), (9760, 1), (10180, 1)):     # EMT: parada y autobus
        if cabe(s + 13, sg, 1.9, 6.2, 1.35): autobus(e, t, s + 13, sg, 1.9); na += 1
        if cabe(s, sg, 5.4, 2.7, 1): marquesina(e, t, s, sg)
    for s, sg, tx in ((-120, 1, 'taxiP'), (1110, 1, 'taxiP'), (1118, 1, 'taxiP'), (1218, -1, 'policia'), (1730, 1, 'taxiP'), (1738, 1, 'taxiP'), (1880, 1, 'policia'), (2730, 1, 'taxiP'), (3052, -1, 'taxiP'), (3060, -1, 'taxiP'), (3420, 1, 'policia'), (3750, -1, 'policia'), (4480, -1, 'taxiP'), (4600, -1, 'policia'), (4930, -1, 'taxiP'), (4938, -1, 'taxiP'), (5345, 1, 'policia'), (5990, 1, 'taxiP'), (6700, 1, 'policia'), (8420, 1, 'policia'), (8720, -1, 'taxiP'), (8728, -1, 'taxiP'), (9470, 1, 'taxiP'), (9900, -1, 'taxiP'), (10290, -1, 'policia')):
        if cabe(s, sg, 1.6, 2.4, 1): coche(e, t, s, sg, 1.6, tx); na += 1
    for s, sg in ((1212, 1), (1590, 1), (2756, 1), (3040, 1), (3672, 1), (4668, 1), (5130, -1), (5330, -1), (5975, 1), (8700, 1), (9560, -1), (10060, 1)):
        if cabe(s, sg, 6.4, 2.8, 1.8): boca_metro(e, t, s, sg)
    for s, sg in ((1070, -1), (1650, 1), (2210, 1), (3436, -1), (4510, 1), (5215, -1), (5290, 1), (8810, 1), (9350, -1)):
        if cabe(s, sg, 7, 2.3, 2): quiosco(e, t, s, sg)
    for s, sg, n, d in ((1180, 1, 3, 6), (2280, 1, 4, 5.5), (3180, 1, 4, 3), (3770, -1, 4, 3), (3955, -1, 6, 8), (4040, -1, 6, 8), (3955, 1, 5, 7), (4300, 1, 4, 3), (4445, 1, 4, 6), (8900, 1, 4, 7), (9820, 1, 4, 7)):
        if cabe(s + n * 2, sg, d + 1, n * 2.2 + 1, 2.6): terraza(e, t, s, sg, n, d)
    for a, b in PASOS:                                          # semaforos en los pasos de cebra
        for sg in (-1, 1): e.grupo(('p', a // 40, sg)); e.cruz('semaforo', t.p(a - 1, sg * (t.ancho(a) + 2.7), .1), 1.0, 4.0, 1, t.rumbo(a), uno=True)
    for s, sg, c in ((60, -1, 0), (90, -1, 1), (1060, 1, 0), (1072, 1, 1), (1950, -1, 0), (3690, 1, 0), (3702, 1, 1), (6010, 1, 0), (6240, -1, 1), (7010, 1, 0), (7022, 1, 1), (8690, 1, 0), (9540, -1, 1), (9552, -1, 0), (10410, 1, 0), (10422, 1, 1)):
        if cabe(s, sg, 6.5, .8, .8): M = Marco(t.p(s, sg * (t.ancho(s) + 8.6)), t.rumbo(s)); e.nodo(8); bandera(e, M, 0, 0, .1, c)
    for s, tx, f, n, w in ((262, 'rotA', (0, 1), 4, 6), (1096, 'rotA', (0, 1), 4, 6), (2700, 'rotA', (2, 3), 4, 6), (4580, 'rotB', (0, 1), 4, 6), (5900, 'rotB', (1,), 4, 7), (7120, 'rotM', (0,), 2, 7), (7232, 'elec', (0,), 1, 7.5), (8160, 'rotB', (2,), 4, 7), (9420, 'rotB', (2, 3), 4, 6), (10320, 'rotB', (3,), 4, 7)): portico(e, t, s, tx, f, n, w, 1.7)
    farolas(e, t); publico(e, t); senales(e, t); print('arboles %d, vehiculos parados %d' % (arboles(e, t, libre), na))
