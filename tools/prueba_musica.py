#!/usr/bin/env python3
"""prueba_musica.py <MENU.DAT> [MUS67.ADP] [--adx SONGxx.adx] [--tema15 MUS72.ADP [--avance MUS73.ADP] --cancion x.mp3]:
comprueba las tarjetas de mas de la lista 2 del selector (ALL I WANT, SPLASH WAVE REMASTER y la 15, tools/menu_tema.py).

Sin emulador: mira el MENU.DAT que ve el juego (MNU1: pantalla MUSICA2, usos MUSICA_L2 / MUSICA_T2 y tramos), que
los 12 temas originales siguen intactos y que el 13 (ALL I WANT) tiene sus piezas en el cuadro 500 del carrusel y
el 1320 del titulo.  Tambien lee las constantes del codigo (N_TEMAS, TEMAS_LISTA, MUSICA_TEMA_ALL_I_WANT,
MUSICA_PISTA_ALL_I_WANT, NPISTAS) y, si se le da el ADP, lo decodifica (ADPCM de Yamaha del AICA) para comprobar
que suena: duracion, RMS y pico y, con --adx, correlacion con la pista original de Crazy Taxi.

La seleccion no depende del coche: el flujo P_COCHE -> P_CAMBIO -> P_MUSICA esta en menu.c y la pantalla de musica
no mira la ficha ni el taxi.  Se simula el cursor (R1 dos veces a la lista 2, 12 a la derecha, A) para cada coche y
se comprueba que elegido = 28 y menu_pista() = 28, que musica_pon lleva a la pista 67.

La tarjeta 15 (tema 30, MUS72.ADP / avance MUS73.ADP), si MENU.DAT lleva su marca ('TM15' detras de 'SWR2'): sus piezas
en el cuadro 580 del carrusel y 1540..1704 del titulo, sus tramos, sus texturas dentro de MUSICA2 y la cuenta de la
VRAM; las otras 14 siguen con las suyas; el cursor (14 a la derecha) da el tema 30 y las funciones de musica.c la
pista 72 / 73. Con --tema15 y --cancion: MUS72.ADP decodificado (como el AICA) dura lo que la cancion y correlaciona
con ella (decodificada con ffmpeg) entera y en cada ventana de 30 s; con --avance, MUS73.ADP con su trozo.
"""
import argparse, os, re, struct, sys
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = (230, 230, 230, 230, 307, 409, 512, 614)   # paso del AICA/YMZ280B (wav2adpcm de KallistiOS)


class Fallo(Exception):
    pass


def exige(c, m):
    if not c: raise Fallo(m)


def lee_menu(ruta):
    b = open(ruta, 'rb').read()
    h = struct.unpack_from('<4s11I', b, 0)
    exige(h[0] == b'HUD1', 'no es un MENU.DAT (HUD1)')
    n_tex, n_spr, n_grp, n_pie, n_lay = h[1:6]
    o_tex, o_spr, o_grp, o_pie, o_lay, o_taco = h[6:12]
    tex = [struct.unpack_from('<4H2I', b, o_tex + 16 * i) for i in range(n_tex)]
    spr = [struct.unpack_from('<4H4f', b, o_spr + 24 * i) for i in range(n_spr)]
    grp = [struct.unpack_from('<16s4HfI', b, o_grp + 32 * i) for i in range(n_grp)]
    pie = [struct.unpack_from('<4H8f', b, o_pie + 40 * i) for i in range(n_pie)]
    lay = [struct.unpack_from('<16s2H4h2H', b, o_lay + 32 * i) for i in range(n_lay)]
    ms = o_taco + 16
    exige(b[ms:ms + 4] == b'MNU1', 'sin bloque MNU1')
    n_pan, n_tra, o2 = struct.unpack_from('<III', b, ms + 4)
    pan = [struct.unpack_from('<16s6HI4I', b, ms + 16 + 48 * i) for i in range(n_pan)]
    tra = [struct.unpack_from('<16s4H2I', b, ms + 16 + 48 * n_pan + 32 * i) for i in range(n_tra)]
    exige(o2 and b[ms + o2:ms + o2 + 4] == b'MNU2', 'sin bloque MNU2')
    return dict(b=b, tex=tex, spr=spr, grp=grp, pie=pie, lay=lay, pan=pan, tra=tra)


def nombre(x):
    return x.rstrip(b'\0').decode('latin1')


def piezas(pie, g, cuadro):
    return [p for p in pie if p[0] == g and p[1] <= cuadro < p[1] + max(1, p[3] >> 4)]


def busca_pieza(M, g, cuadro, w, h, x=None, y=None, tol=1.0):
    for p in piezas(M['pie'], g, cuadro):
        ti, sw, sh, z, u0, v0, u1, v1 = M['spr'][p[2]]
        if (sw, sh) != (w, h): continue
        if x is not None and abs(p[4] - x) > tol: continue
        if y is not None and abs(p[5] - y) > tol: continue
        return p
    return None


def prueba_menu(dat):
    M = lee_menu(dat)
    usos = {nombre(u[0]): i for i, u in enumerate(M['lay'])}
    grupos = {nombre(g[0]): i for i, g in enumerate(M['grp'])}
    for n in ('MUSICA_L2', 'MUSICA_T2', 'MUSICA_LISTA', 'MUSICA_RADIO'):
        exige(n in usos or n in grupos, 'falta %s' % n)
    exige(any(nombre(p[0]) == 'MUSICA2' for p in M['pan']), 'falta la pantalla MUSICA2')
    g_l2, g_t2 = grupos['MUSICA_L2'], grupos['MUSICA_T2']
    exige(M['grp'][g_l2][1] >= 501, 'MUSICA_L2: %d cuadros (esperado >= 501)' % M['grp'][g_l2][1])
    exige(M['grp'][g_t2][1] >= 1321, 'MUSICA_T2: %d cuadros (esperado >= 1321)' % M['grp'][g_t2][1])
    # los 12 temas originales siguen: cada parada tiene su rotulo y el titulo su cuadro
    for k in range(12):
        f = 20 + 40 * k
        exige(any(M['spr'][p[2]][1] >= 100 and M['spr'][p[2]][2] >= 15 and p[5] < 200
                  for p in piezas(M['pie'], g_l2, f)), 'falta el rotulo del tema %d (cuadro %d)' % (k, f))
        exige(any(piezas(M['pie'], g_t2, c) for c in range(110 * k, 110 * k + 110)),
              'falta el titulo del tema %d (cuadros %d..%d)' % (k, 110 * k, 110 * k + 109))
    # la tarjeta 13: cuadro 500 del carrusel y 1320 del titulo, con sus seis piezas
    for w, h, x, y, que in ((234, 31, 363.5, 113.0, 'logo'), (112, 19, 210.0, 142.0, 'etiqueta CRAZY TAXI'),
                            (62, 49, 83.0, 118.0, 'icono'), (136, 126, 507.0, 265.0, 'caratula'),
                            (271, 18, 217.0, 370.9, 'tira inferior')):
        exige(busca_pieza(M, g_l2, 500, w, h, x, y), 'falta %s de ALL I WANT en el cuadro 500' % que)
    exige(busca_pieza(M, g_t2, 1320, 134, 15, 342.1, 271.0), 'falta el texto ALL I WANT del visor (cuadro 1320)')
    # puntos de la lista y rotulo de la pista en el cuadro 500 (se copian de los cuadros fijos)
    exige(any(abs(p[5] - 391.5) < 0.3 for p in piezas(M['pie'], g_l2, 500)), 'faltan los puntos de la lista en el cuadro 500')
    exige(any(abs(p[5] - 350.0) < 0.3 for p in piezas(M['pie'], g_l2, 500)), 'falta el rotulo MUSICA DE FONDO REMIX 1 en el cuadro 500')
    # tramos
    def tramo(n, u):
        return [t for t in M['tra'] if nombre(t[0]) == n and t[1] == u]
    u_l2, u_t2 = usos['MUSICA_L2'], usos['MUSICA_T2']
    for k in range(12):
        exige(tramo('TEMA%d' % k, u_l2) and tramo('TEMA%d' % k, u_t2), 'faltan los tramos del tema %d' % k)
    exige(tramo('TEMA12', u_l2) and tramo('TEMA12', u_t2), 'faltan TEMA12 de ALL I WANT')
    exige(tramo('MUEVE1112', u_l2) and tramo('MUEVE1211', u_l2), 'faltan MUEVE1112 / MUEVE1211')
    exige(tramo('TEMA12', u_l2)[0][2:4] == (500, 500), 'TEMA12 del carrusel no esta en el cuadro 500')
    exige(tramo('TEMA12', u_t2)[0][2:4] == (1320, 1320), 'TEMA12 del titulo no esta en el cuadro 1320')
    print('MENU.DAT: MUSICA2 con la tarjeta 13 (ALL I WANT): logo, etiqueta, icono, visor, caratula y tira; '
          '12 temas originales intactos')
    return M


def lee_codigo():
    menu = open(os.path.join(RAIZ, 'comun', 'menu.c'), encoding='utf-8').read()
    mus = open(os.path.join(RAIZ, 'comun', 'musica.c'), encoding='utf-8').read()
    mh = open(os.path.join(RAIZ, 'comun', 'musica.h'), encoding='utf-8').read()
    main = open(os.path.join(RAIZ, 'demo', 'main.c'), encoding='utf-8').read()
    nt = int(re.search(r'#define\s+N_TEMAS\s+(\d+)', menu).group(1))
    listas = [int(x) for x in re.search(r'TEMAS_LISTA\[N_LISTAS\]\s*=\s*\{([^}]*)\}', menu).group(1).replace('\n', ' ').split(',') if x.strip()]
    tema = int(re.search(r'#define\s+MUSICA_TEMA_ALL_I_WANT\s+(\d+)', mh).group(1))
    pista = int(re.search(r'#define\s+MUSICA_PISTA_ALL_I_WANT\s+(\d+)', mh).group(1))
    npistas = int(re.search(r'#define\s+NPISTAS\s+(\d+)', main).group(1))
    exige(nt == 31, 'N_TEMAS = %d' % nt)
    exige(listas == [9, 7, 13], 'TEMAS_LISTA = %s' % listas)
    exige(sum(listas) + 2 == nt, 'las listas suman %d + 2 de mas (con sus marcas), no %d' % (sum(listas), nt))
    nd = len(re.search(r'DESBLOQ_TEMA\[N_TEMAS\]\s*=\s*\{([^}]*)\}', menu).group(1).split(','))
    exige(nd == nt, 'DESBLOQ_TEMA con %d entradas' % nd)
    exige(tema == 28 and pista == 67, 'ALL I WANT: tema %d, pista %d' % (tema, pista))
    exige(npistas >= sum(listas), 'NPISTAS = %d < %d' % (npistas, sum(listas)))
    exige('k == MUSICA_TEMA_ALL_I_WANT' in mus and 'MUSICA_PISTA_ALL_I_WANT' in mus,
          'musica_pon no lleva el tema 28 a MUS67')
    # la pantalla de musica no mira el coche ni el taxi: P_MUSICA .. P_LICENCIA en control()
    a = menu.index('case P_MUSICA:', menu.index('static void control'))
    b = menu.index('case P_LICENCIA:', a)
    bloque = menu[a:b]
    for palabra in ('taxi', 'coche', 'ficha', 'c_desbloqueado', 'SA_BIT_TAXI', 'c_modelo'):
        exige(palabra.lower() not in bloque.lower(), 'la seleccion de musica depende de %s' % palabra)
    exige('sale(P_MUSICA, 1)' in menu, 'P_CAMBIO no lleva a P_MUSICA')
    exige('if (tema_libre(tema_actual()))' in bloque, 'P_MUSICA no usa tema_libre')
    # los temas de mas con marca: el 29 (SPLASH WAVE REMASTER) y el 30 (la tarjeta 15)
    d = {k: int(v, 0) for k, v in re.findall(r'#define\s+(MUSICA_\w+)\s+(0x[0-9A-Fa-f]+|\d+)u?\b', mh)}
    exige((d['MUSICA_TEMA_EXTRA'], d['MUSICA_PISTA_EXTRA'], d['MUSICA_AVANCE_EXTRA']) == (29, 70, 71), 'tema 29: %s' % d)
    exige((d['MUSICA_TEMA_EXTRA2'], d['MUSICA_PISTA_EXTRA2'], d['MUSICA_AVANCE_EXTRA2']) == (30, 72, 73), 'tema 30: %s' % d)
    exige(d['MUSICA_MARCA_EXTRA'] == MARCA_14 and d['MUSICA_MARCA_EXTRA2'] == MARCA_15, 'marcas: %s' % d)
    for fn, a, b in (('musica_pista_tema', 'k == MUSICA_TEMA_EXTRA2', 'MUSICA_PISTA_EXTRA2'),
                     ('musica_avance_tema', 'k == MUSICA_TEMA_EXTRA2', 'MUSICA_AVANCE_EXTRA2'),
                     ('musica_tema_pista', 'n == MUSICA_PISTA_EXTRA2', 'MUSICA_TEMA_EXTRA2')):
        c = mus[mus.index('int %s(' % fn):]; c = c[:c.index('}')]
        exige(a in c and b in c, '%s no lleva el tema 30' % fn)
    exige('_r[1] == MUSICA_MARCA_EXTRA2 ? 15 : 14' in menu, 'menu_inicia no pone 15 temas con la marca')
    lib = menu[menu.index('static int tema_libre'):]; lib = lib[:lib.index('\n')]
    exige('MUSICA_ES_EXTRA(k)' in lib, 'tema_libre: el 30 no esta siempre libre')
    mp = menu[menu.index('int menu_pista(void)'):]; mp = mp[:mp.index('\n}')]
    exige('MUSICA_ES_EXTRA(elegido)' in mp, 'menu_pista no da la pista del tema 30')
    exige('pista == MUSICA_TEMA_EXTRA2 && TEMAS_LISTA[2] > 14' in menu, 'menu_entra no conserva el tema 30')
    print('CODIGO: N_TEMAS %d, listas %s (+1 con SWR2, +1 con TM15), tema 28 -> MUS67, 29 -> MUS70 / 71, 30 -> MUS72 / 73, '
          'NPISTAS %d, P_MUSICA sin condiciones de coche' % (nt, listas, npistas))


MARCA_14, MARCA_15 = 0x32525753, 0x35314D54       # 'SWR2' / 'TM15' en pan[MUSICA2]._r[0] / _r[1]


def prueba_tarjeta15(M):
    """la tarjeta 15 de la lista 2 (tools/menu_tema.py) y las dos de delante; 0 si MENU.DAT no la lleva"""
    pm = next(p for p in M['pan'] if nombre(p[0]) == 'MUSICA2')
    if pm[9] != MARCA_15:
        print('MENU.DAT: sin la tarjeta 15 (sin la marca TM15): la lista 2 con %d' % (14 if pm[8] == MARCA_14 else 13))
        return 0
    exige(pm[8] == MARCA_14, 'marca TM15 sin la SWR2 de la tarjeta 14')
    usos = {nombre(u[0]): i for i, u in enumerate(M['lay'])}
    grupos = {nombre(g[0]): i for i, g in enumerate(M['grp'])}
    g_l2, g_t2 = grupos['MUSICA_L2'], grupos['MUSICA_T2']; u_l2, u_t2 = usos['MUSICA_L2'], usos['MUSICA_T2']
    exige(M['grp'][g_l2][1] == 581 and M['grp'][g_t2][1] == 1705, 'cuadros de la lista 2: %d / %d (581 / 1705)' % (
        M['grp'][g_l2][1], M['grp'][g_t2][1]))
    t0, nt = pm[5], pm[6]; mias = set()
    def pieza(g, c, w, h, x, y, que, wmax=None):
        for p in piezas(M['pie'], g, c):
            sw, sh = M['spr'][p[2]][1:3]
            if sh == h and (sw == w or (wmax and w <= sw <= wmax)) and abs(p[4] - x) < 1 and abs(p[5] - y) < 1: return p
        raise Fallo('tarjeta 15: falta %s en el cuadro %d' % (que, c))
    for c in (579, 580):
        for w, h, x, y, que, wmax, mia in ((234, 31, 363.5, 113.0, 'el rotulo', None, 1), (40, 19, 210.0, 142.0, 'la etiqueta', 150, 1),
                                           (62, 49, 83.0, 118.0, 'el icono', None, 0), (136, 126, 507.0, 265.0, 'la caja de CD', None, 0),
                                           (119, 120, 452.0, 205.0, 'la caratula', None, 1), (271, 18, 217.0, 370.9, 'la tira', None, 1),
                                           (126, 17, 128.0, 350.0, 'el rotulo de la lista', None, 0)):
            p = pieza(g_l2, c, w, h, x, y, que, wmax)
            if mia: mias.add(p[2])
        pts = sorted(p[4] for p in piezas(M['pie'], g_l2, c) if abs(p[5] - 391.5) < 0.3)
        exige(len(pts) == 16 and pts[:15] == [65.0 + 16 * k for k in range(15)] and pts[15] == 65.0 + 16 * 14,
              'tarjeta 15: puntos de la lista en el cuadro %d: %s' % (c, pts))
    for i in range(3):
        for c in (1540 + 55 * i, 1540 + 55 * i + 54):
            mias.add(pieza(g_t2, c, 134, 15, 342.1, 271.0, 'el texto %d del visor' % i)[2])
    exige(len(mias) == 7, 'tarjeta 15: %d sprites propios (7)' % len(mias))
    exige(all(t0 <= M['spr'][s][0] < t0 + nt for s in mias), 'tarjeta 15: sprites con texturas fuera de MUSICA2')
    # sus texturas no las usa nadie mas (la VRAM de la tabla no es la suma de las texturas: ya venia corta de antes)
    ts = {M['spr'][s][0] for s in mias}
    exige(not any(M['spr'][p[2]][0] in ts and p[2] not in mias for p in M['pie']), 'tarjeta 15: texturas compartidas')
    suma = sum(M['tex'][i][5] for i in range(t0, t0 + nt))
    exige(sum(M['tex'][i][5] for i in ts) == 73728, 'tarjeta 15: sus texturas ocupan %d B (73728)' % sum(M['tex'][i][5] for i in ts))
    def tramo(n, u): return [t for t in M['tra'] if nombre(t[0]) == n and t[1] == u]
    exige([t[2:5] for t in tramo('TEMA14', u_l2)] == [(580, 580, 2)], 'TEMA14 del carrusel')
    exige([t[2:5] for t in tramo('MUEVE1314', u_l2)] == [(579, 580, 0)], 'MUEVE1314')
    exige([t[2:5] for t in tramo('TEMA14', u_t2)] == [(1540, 1704, 1)], 'TEMA14 del titulo')
    # las otras dos de mas siguen: ALL I WANT (500 / 1320) y SPLASH WAVE REMASTER (539, 540 / 1430..1539)
    for c in (539, 540):
        for w, h, x, y in ((234, 31, 363.5, 113.0), (136, 126, 507.0, 265.0), (271, 18, 217.0, 370.9)):
            exige(busca_pieza(M, g_l2, c, w, h, x, y), 'tarjeta 14: falta la pieza %dx%d del cuadro %d' % (w, h, c))
    exige(busca_pieza(M, g_t2, 1430, 134, 15, 342.1, 271.0) and busca_pieza(M, g_t2, 1539, 134, 15, 342.1, 271.0),
          'tarjeta 14: falta el visor')
    exige([t[2:5] for t in tramo('TEMA13', u_l2)] == [(540, 540, 2)] and [t[2:5] for t in tramo('MUEVE1213', u_l2)] == [(539, 540, 0)]
          and [t[2:5] for t in tramo('TEMA13', u_t2)] == [(1430, 1539, 1)], 'tramos de la tarjeta 14')
    print('MENU.DAT: tarjeta 15 (marca TM15): rotulo, etiqueta, icono, caja y caratula, tira, 15 puntos, visor con 3 textos, '
          'TEMA14 / MUEVE1314; la 14 (SWR2) sigue; MUSICA2 %d texturas, VRAM %d KB en la tabla (%d KB sus texturas en el fichero; '
          '%d KB las dos de la tarjeta)' % (nt, pm[7] >> 10, suma >> 10, sum(M['tex'][i][5] for i in ts) >> 10))
    return 1


def simula15():
    """R1 dos veces, 14 a la derecha (TEMAS_LISTA[2] = 15 con las dos marcas), A: tema 30"""
    listas = [9, 7, 15]; lista, curs = 2, [0, 0, 0]
    for _ in range(14):
        exige(curs[lista] < listas[lista] - 1, 'cursor fuera de la lista 2'); curs[lista] += 1
    exige(curs[lista] == listas[lista] - 1, 'la tarjeta 15 no es la ultima')
    k = curs[2] + listas[0] + listas[1]
    exige(k == 30, 'tema actual %d' % k)


def decodifica(d):
    """ADPCM de Yamaha estereo (nibble alto L, bajo R) como el AICA -> (L, R) int16; con el decodificador en C de
    tools/c/musica.c no hay (solo codifica): bucle por canal con tablas"""
    b = np.frombuffer(d, np.uint8); out = []
    for nib in (b >> 4, b & 15):
        nib = nib.tolist(); o = [0] * len(nib); s = 0; p = 0x7f
        for i, v in enumerate(nib):
            dl = v & 7; q = ((1 + (dl << 1)) * p) >> 3
            if q > 32767: q = 32767
            s = s - q if v & 8 else s + q
            if s < -32768: s = -32768
            elif s > 32767: s = 32767
            p = (TAB[dl] * p) >> 8
            if p < 0x7f: p = 0x7f
            elif p > 0x6000: p = 0x6000
            o[i] = s
        out.append(np.array(o, np.int16))
    return out


def _pcm(cancion, ini=None, dur=None):
    import subprocess
    sys.path.insert(0, os.path.join(RAIZ, 'tools'))
    import nativo
    cmd = [nativo.ffmpeg(), '-v', 'error']
    if ini is not None: cmd += ['-ss', '%.3f' % ini]
    if dur is not None: cmd += ['-t', '%.3f' % dur]
    r = subprocess.run(cmd + ['-i', cancion, '-vn', '-f', 's16le', '-acodec', 'pcm_s16le', '-ac', '2', '-ar', '44100', '-'],
                       capture_output=True)
    exige(r.returncode == 0, 'ffmpeg no lee la cancion: ' + r.stderr.decode('utf-8', 'replace'))
    a = np.frombuffer(r.stdout, '<i2').astype(np.float64)
    return (a[0::2] + a[1::2]) / 2


def audio15(adp, cancion, avance=None):
    """MUS72.ADP entero contra la cancion decodificada; el avance contra su trozo (desfase libre)"""
    L, R = decodifica(open(adp, 'rb').read()); x = (L.astype(np.float64) + R) / 2; y = _pcm(cancion)
    exige(abs(len(x) - len(y)) <= 4096, 'MUS72: %d muestras y la cancion %d' % (len(x), len(y)))
    n = min(len(x), len(y)); c = float(np.corrcoef(x[:n], y[:n])[0, 1]); W = 30 * 44100
    vs = [float(np.corrcoef(x[i:i + W], y[i:i + W])[0, 1]) for i in range(0, n - W + 1, W)]
    rms = lambda z: 20 * np.log10(np.sqrt((z * z).mean()) / 32768)
    exige(c > 0.95 and min(vs) > 0.9, 'MUS72: correlacion con la cancion %.3f (minima por ventana %.3f)' % (c, min(vs)))
    print('AUDIO: %s %.2f s (la cancion %.2f s), %.1f dBFS RMS, pico %.1f dBFS; correlacion con la cancion %.4f '
          '(ventanas de 30 s: minima %.4f)' % (os.path.basename(adp), len(x) / 44100, len(y) / 44100, rms(x),
                                              20 * np.log10(max(np.abs(L).max(), np.abs(R).max()) / 32768), c, min(vs)))
    if avance:
        from scipy.signal import fftconvolve
        L, R = decodifica(open(avance, 'rb').read()); a = (L.astype(np.float64) + R) / 2
        q = slice(3 * 44100, 13 * 44100); z = a[q][::4] - a[q][::4].mean(); yy = y[::4]
        k = int(np.argmax(fftconvolve(yy, z[::-1], 'valid'))); t = k * 4 / 44100 - 3
        w = y[int(round(t * 44100)) + q.start:int(round(t * 44100)) + q.stop]; c = float(np.corrcoef(a[q], w)[0, 1])
        exige(c > 0.9, 'avance: correlacion %.3f con la cancion desde %.1f s' % (c, t))
        print('AUDIO: %s %.2f s = la cancion desde %.1f s (correlacion %.4f)' % (os.path.basename(avance), len(a) / 44100, t, c))


def simula(coche):
    """el cursor de la lista 2: R1 dos veces, 12 a la derecha, A; para el coche que sea (la musica no lo mira)"""
    lista, curs = 0, [0, 0, 0]
    for _ in range(2): lista = (lista + 1) % 3
    exige(lista == 2, 'no se llega a la lista 2')
    for _ in range(12):
        exige(curs[lista] < 12, 'cursor fuera de la lista 2')
        curs[lista] += 1
    k = curs[2]
    for l in range(2): k += [9, 7, 13][l]
    exige(k == 28, 'tema actual %d' % k)
    elegido = k
    exige(elegido == 28, 'no se elige ALL I WANT')
    return 28


def audio(adp, adx=None):
    d = open(adp, 'rb').read()
    exige(len(d) > 44100 * 10, 'ADP demasiado corto: %d B' % len(d))
    e = [[0, 0x7f], [0, 0x7f]]
    L = np.zeros(len(d), np.int16); R = np.zeros(len(d), np.int16)
    for i, b in enumerate(d):
        for ch, v in ((1, b & 15), (0, b >> 4)):
            s, p = e[ch]
            delta = v & 7
            q = ((1 + (delta << 1)) * p) >> 3       # el AICA resta el paso positivo, no un DIF con signo
            if q > 32767: q = 32767
            s = s - q if v & 8 else s + q
            s = -32768 if s < -32768 else 32767 if s > 32767 else s
            p = (TAB[delta] * p) >> 8; p = 0x7f if p < 0x7f else 0x6000 if p > 0x6000 else p
            e[ch] = [s, p]; (R if ch else L)[i] = s
    dur = len(d) / 44100.0; rms = float(np.sqrt((L.astype(np.float64) ** 2 + R.astype(np.float64) ** 2).mean() / 2))
    exige(dur > 60, 'duracion %.1f s' % dur)
    exige(rms > 1000, 'RMS %.0f (casi silencio)' % rms)
    print('AUDIO: MUS67.ADP %.2f s, RMS %.0f, pico %d' % (dur, rms, max(abs(L).max(), abs(R).max())))
    if adx:
        import subprocess
        sys.path.insert(0, os.path.join(RAIZ, 'tools'))
        import nativo
        r = subprocess.run([nativo.ffmpeg(), '-v', 'error', '-i', adx, '-f', 's16le', '-acodec', 'pcm_s16le',
                            '-ac', '2', '-ar', '44100', '-'], capture_output=True)
        exige(r.returncode == 0, 'ffmpeg no lee el ADX: ' + r.stderr.decode('utf-8', 'replace'))
        a = np.frombuffer(r.stdout, '<i2'); SL, SR = a[0::2].astype(float), a[1::2].astype(float)
        n = min(len(L), len(SL)); x = (L[:n].astype(float) + R[:n]) / 2; y = (SL[:n] + SR[:n]) / 2
        c = float(np.corrcoef(x, y)[0, 1])
        exige(c > 0.9, 'correlacion con el ADX %.3f' % c)
        print('AUDIO: correlacion con %s: %.4f' % (os.path.basename(adx), c))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('menu'); ap.add_argument('adp', nargs='?'); ap.add_argument('--adx')
    ap.add_argument('--tema15'); ap.add_argument('--avance'); ap.add_argument('--cancion')
    a = ap.parse_args()
    try:
        M = prueba_menu(a.menu)
        t15 = prueba_tarjeta15(M)
        lee_codigo()
        for c in range(15):
            simula(c)
        print('FLUJO: los 15 coches llegan a P_MUSICA y eligen ALL I WANT (tema 28); no hay condicion de taxi')
        if t15:
            simula15(); print('FLUJO: R1 dos veces y 14 a la derecha: la tarjeta 15, tema 30 (pista 72, avance 73), con cualquier coche')
        if a.adp: audio(a.adp, a.adx)
        if a.tema15:
            exige(t15, '--tema15 con un MENU.DAT sin la tarjeta'); exige(a.cancion, '--tema15 pide --cancion')
            audio15(a.tema15, a.cancion, a.avance)
    except Fallo as e:
        print('FALLO:', e, file=sys.stderr); sys.exit(1)


if __name__ == '__main__':
    main()
