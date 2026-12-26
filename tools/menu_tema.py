#!/usr/bin/env python3
"""menu_tema.py: la tarjeta 15 de la lista 2 del selector de musica del Mod (tema 30: MUS72.ADP y su avance
MUS73.ADP), con una cancion del usuario. DESVIACION pedida: docs/PARIDAD.md "Tarjeta KNIGHT RIDER".

Uso: python3 -I tools/menu_tema.py <MENU.DAT de entrada> <dir de salida> [--cancion fichero.mp3|.wav|...]
                                   [--nombre "KNIGHT RIDER"] [--etiqueta "SYNTHWAVE REMIX"] [--artista "REBORN SYNTH"]
                                   [--avance-ini 40] [--maqueta fichero.png] [--quita]
  Escribe <dir de salida>/MENU.DAT (el de entrada no se toca; la salida tiene que ser otra carpeta) y, con --cancion,
  <dir de salida>/MUS72.ADP (el tema entero) y MUS73.ADP (el avance del selector: 26 s desde --avance-ini con fundidos
  de 1,5 s), ADPCM de Yamaha estereo a 44,1 kHz con tools/c/musica.c y la ganancia de tools/menu_musica.py (la cancion
  a -13,6 dBFS RMS sin pasar el pico de -0,5). --quita: solo quita la tarjeta (el MENU.DAT de antes).

Es un parche de MENU.DAT como tools/menu_musica.py (SPLASH WAVE REMASTER, la tarjeta 14) y usa su lector / escritor:
el MENU.DAT de entrada tiene que llevar ya esa tarjeta (marca 'SWR2'), porque esta va detras. Orden con los otros
parches de MENU.DAT: menu_musica.py antes que este (y no despues: menu_musica.py se niega si ya esta esta tarjeta; se
quita con --quita, se pasa menu_musica.py y se vuelve a poner); menu_coche.py (el nombre de una ficha de coche: redibuja
sprites en su sitio) antes o despues, da el mismo fichero. Repetible: si la tarjeta ya esta, se quita y se pone de
nuevo (dos pasadas, el mismo fichero byte a byte).

Que anade (nada mas cambia; los indices de sprites, grupos y usos que habia se quedan igual, y las texturas de las
pantallas de detras de MUSICA2 se corren dos sitios):
  - dos texturas al final de las de MUSICA2: un atlas de 512 x 64 en 16 bits con los textos (64 KB) y la caratula de
    64 x 64 (8 KB), y sus siete sprites al final de la tabla;
  - las piezas de los cuadros 579 y 580 del carrusel MUSICA_L2 y 1540..1704 del titulo MUSICA_T2;
  - los tramos TEMA14 (580, quieto; titulo 1540..1704 en bucle) y MUEVE1314 (579 -> 580);
  - la marca 'TM15' en el segundo campo libre de la pantalla MUSICA2 de MNU1 (comun/musica.h MUSICA_MARCA_EXTRA2): el
    menu solo ofrece la tarjeta con ella (y con la 'SWR2' de la 14 en el primero).

El arte se compone aqui, sin imagenes de fuera: rotulo, etiqueta, visor de la radio (nombre / etiqueta / artista) y
tira con la fuente 14 del propio MENU.DAT (como menu_musica.py); la caratula es la caja de CD de la del tema 11 (el
sprite del original, tal cual) con un dibujo procedural encima: fondo negro y una barra roja de escaner con su estela.
El icono y el rotulo de la lista son los de la lista 2, y los puntos de la lista los del tema 11 mas tres (15), con el
encendido en el ultimo.

--sitio 15..20: las tarjetas de detras (configura()); la 17, la 18 y la 19 (Rev 2.15.52, 2.15.64 y 2.15.71) son las canciones del usuario en la
seccion RETROCARS, con su imagen en --caratula.

La cancion es del usuario: no va al repositorio."""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import menu_musica as mm

TEMA = 14                                 # sitio en la lista 2 (0..11 los del original, 12 ALL I WANT, 13 SPLASH WAVE)
CUADRO = 20 + 40 * TEMA                   # 580: el cuadro quieto del carrusel
C0 = CUADRO - 1                           # 579: MUEVE1314 va del 579 al 580 (un movimiento de 0 cuadros no acaba)
TITULO = 110 * TEMA                       # 1540: el primer cuadro del titulo de la radio
T_TEXTO = 55                              # cuadros de cada texto del visor (como los del original)
C_REF = mm.C_REF                          # 460: el cuadro del tema 11 (rotulo de la lista, icono, caja de CD, puntos)
MARCA = 0x35314D54                        # 'TM15' (comun/musica.h MUSICA_MARCA_EXTRA2), en pan[MUSICA2]._r[1]
PISTA, PISTA_AVANCE = 72, 73              # MUS72.ADP / MUS73.ADP (MUSICA_PISTA_EXTRA2 / MUSICA_AVANCE_EXTRA2)
AVANCE_INI, AVANCE_S, FUNDIDO_S = 40.0, 26.0, 1.5
NOMBRE, ETIQUETA, ARTISTA = 'KNIGHT RIDER', 'SYNTHWAVE REMIX', 'REBORN SYNTH'
COL_TAG = (204, 24, 32, 255)              # la pastilla de la etiqueta (rojo, como la del genero de otras del original)
ARTE = 64                                 # la caratula: textura de ARTE x ARTE, dibujada en el hueco de la caja de CD
CARATULA_PNG = None                       # --caratula: un PNG del usuario para la caratula (sitio 16: su logotipo)
CAMPO, PREVIA = 9, None                   # pan[MUSICA2][CAMPO] lleva la marca; PREVIA: (campo, marca) de la anterior
PANT_MARCA = 'MUSICA2'                    # (Rev 2.15.52) la pantalla cuyo campo lleva la marca (la 18: MUSICA1)
ROTULO_RC = b'MUSICA DE FONDO: RETROCARS'  # (Rev 2.15.52) el rotulo de la lista 3 (la seccion RETROCARS)
COL_RC = (30, 200, 120, 255)
# (Rev 2.15.55) el rotulo de la seccion RETROCARS legible (--rotulo-rc): 'original' (por defecto) con las letras de los rotulos
# de las listas del original (la fuente estrecha de MUSICA DE FONDO: OUTRUN2, con su Ú, sin contorno como ellos), sacadas del
# propio MENU.DAT al generarlo, en verde oscuro (contraste ~5:1 sobre el blanco y el gris); 'contorno' lo mismo en un verde mas
# claro con contorno oscuro; 'verde' el de la 2.15.52-54 (la fuente 14 ensanchada, verde claro: poco legible)
ROTULO_ESTILO = 'original'
COL_RC2 = (0, 120, 56)
COL_RC2_CLARO, COL_RC2_CONTORNO = (0, 150, 70), (0, 45, 20)
DIBUJO = 'escaner'
MARCA_19 = 0x35334352                     # (Rev 2.15.71) 'RC35' (MUSICA_MARCA_RC3), campo 10 de MUSICA1
MARCA_20 = 0x36334352                     # (Rev 2.15.79) 'RC36' (MUSICA_MARCA_RC4), campo 11 de MUSICA1: el ultimo libre
MARCA_17, MARCA_18 = 0x33334352, 0x34334352   # 'RC33' y 'RC34' (comun/musica.h MUSICA_MARCA_RC / RC2), campos 8 y 9 de MUSICA1
# (Rev 2.15.64) las tarjetas 18 y 19 con el visor y el rotulo de la seccion en VQ, cada uno con su libro: con otras dos texturas sin
# comprimir (28 KB) la lista no cabia en la VRAM del selector (comun/menu.c MUSICA_VRAM_MAX). False: como en la 2.15.52-63
VISOR_VQ = True
ERR_VQ = 9.0


def configura(sitio):
    """--sitio 15 (la tarjeta 16 de la lista 2: tema 31, MUS74 / MUS75, marca 'TM16' en el tercer campo libre;
    el DeLorean, docs/DELOREAN.md "Musica"), detras de la 15"""
    global TEMA, CUADRO, C0, TITULO, MARCA, PISTA, PISTA_AVANCE, CAMPO, PREVIA, NOMBRE, ETIQUETA, ARTISTA, DIBUJO, COL_TAG
    global PANT_MARCA
    if sitio == 14: return
    if sitio == 17:     # (Rev 2.15.52) la tarjeta 18 de la lista 2: tema 33, MUS78 / MUS79; la seccion RETROCARS del selector
        # (comun/menu.c MUSICA_RETROCARS: la lista 3, que reune los temas de los coches de RetroCars y este). La marca 'RC33'
        # va en el primer campo libre de MUSICA1 (MUSICA2 ya tiene los cuatro); detras de la 17. Ademas pone el rotulo de la
        # lista 3 (MUSICA_LISTA, cuadro 3: MUSICA DE FONDO: RETROCARS)
        TEMA = 17; CUADRO = 20 + 40 * TEMA; C0 = CUADRO - 1; TITULO = 110 * 14 + 9 * T_TEXTO
        MARCA = 0x33334352; CAMPO = 8; PREVIA = (11, 0x37314D54); PANT_MARCA = 'MUSICA1'
        PISTA, PISTA_AVANCE = 78, 79
        NOMBRE, ETIQUETA, ARTISTA, DIBUJO = 'NEON COAST OVERDRIVE', 'REMIX', 'ARKRETRO', 'png'
        COL_TAG = (20, 150, 210, 255)
        return
    if sitio == 18:     # (Rev 2.15.64) la tarjeta 19: tema 34, MUS80 / MUS81, marca 'RC34' en el segundo campo libre de MUSICA1, detras de
        # la 18: la sexta de la seccion RETROCARS (COASTAL DRIVE-A, cancion e imagen del usuario). La caratula, la imagen entera
        TEMA = 18; CUADRO = 20 + 40 * TEMA; C0 = CUADRO - 1; TITULO = 110 * 14 + 12 * T_TEXTO
        MARCA = MARCA_18; CAMPO = 9; PREVIA = (11, 0x37314D54); PANT_MARCA = 'MUSICA1'
        PISTA, PISTA_AVANCE = 80, 81
        NOMBRE, ETIQUETA, ARTISTA, DIBUJO = 'COASTAL DRIVE-A', 'INSTRUMENTAL', 'ARKRETRO', 'imagen'
        COL_TAG = (236, 60, 130, 255)
        return
    if sitio == 19:     # (Rev 2.15.71) la tarjeta 20: tema 35, MUS82 / MUS83, marca 'RC35' en el tercer campo libre de MUSICA1: la septima
        # de la seccion RETROCARS (PULSE BLOSTE KNIGHT, cancion e imagen del usuario)
        TEMA = 19; CUADRO = 20 + 40 * TEMA; C0 = CUADRO - 1; TITULO = 110 * 14 + 15 * T_TEXTO
        MARCA = MARCA_19; CAMPO = 10; PREVIA = (11, 0x37314D54); PANT_MARCA = 'MUSICA1'
        PISTA, PISTA_AVANCE = 82, 83
        NOMBRE, ETIQUETA, ARTISTA, DIBUJO = 'PULSE BLOSTE KNIGHT', 'REMIX', 'ARKRETRO', 'imagen'
        COL_TAG = (226, 40, 160, 255)
        return
    if sitio == 20:     # (Rev 2.15.79) la tarjeta 21: tema 36, MUS84 / MUS85, marca 'RC36' en el cuarto campo libre de MUSICA1 (no queda
        # otro): la octava de la seccion RETROCARS (KANEDABLOST, la de BlostKira Bike, cancion e imagen del usuario)
        TEMA = 20; CUADRO = 20 + 40 * TEMA; C0 = CUADRO - 1; TITULO = 110 * 14 + 18 * T_TEXTO
        MARCA = MARCA_20; CAMPO = 11; PREVIA = (11, 0x37314D54); PANT_MARCA = 'MUSICA1'
        PISTA, PISTA_AVANCE = 84, 85
        NOMBRE, ETIQUETA, ARTISTA, DIBUJO = 'KANEDABLOST', 'ORIGINAL', 'ARKRETRO', 'imagen'
        COL_TAG = (235, 92, 30, 255)
        return
    if sitio == 16:     # (Ecto-1, ronda 2) la tarjeta 17: tema 32, MUS76 / MUS77, marca 'TM17' en el cuarto campo; detras de la 16
        TEMA = 16; CUADRO = 20 + 40 * TEMA; C0 = CUADRO - 1; TITULO = 110 * 14 + 6 * T_TEXTO
        MARCA = 0x37314D54; CAMPO = 11; PREVIA = (10, 0x36314D54)
        PISTA, PISTA_AVANCE = 76, 77
        NOMBRE, ETIQUETA, ARTISTA, DIBUJO = 'GHOSTBUSTERS (REMIX)', 'REMIX', 'ECTO', 'png'
        COL_TAG = (206, 20, 26, 255)
        return
    if sitio != 15: raise SystemExit('--sitio: 14 a 20')
    TEMA = 15; CUADRO = 20 + 40 * TEMA; C0 = CUADRO - 1; TITULO = 110 * 14 + 3 * T_TEXTO   # (detras del titulo de la 15: 1705)
    MARCA = 0x36314D54; CAMPO = 10; PREVIA = (9, 0x35314D54)  # 'TM16' (comun/musica.h MUSICA_MARCA_EXTRA3); detras de 'TM15'
    PISTA, PISTA_AVANCE = 74, 75
    NOMBRE, ETIQUETA, ARTISTA, DIBUJO = 'POWER OF LOVE (REMIX)', 'REMIX', 'POL', 'energia'
    COL_TAG = (40, 120, 220, 255)


# ---------------------------------------------------------------- el arte
def _logo(gl, F, nombre):
    from PIL import Image
    im = Image.new('RGBA', (234, 31), (0, 0, 0, 0))
    t = mm.texto_rgba(nombre, 1.75, mm.COL_ROTULO, gl, F, contorno=0, bold=0.75, track=1.5)
    im.alpha_composite(mm._ajusta(t, 234), (0, (31 - t.height) // 2 + 1))
    return im


def _tag(gl, F, etiqueta):
    from PIL import Image, ImageDraw
    t = mm.texto_rgba(etiqueta, 0.8, mm.BLANCO, gl, F, contorno=0, bold=0.3, track=1.0)
    w = min(mm.TAG_MAX, t.width + 10)
    im = Image.new('RGBA', (w, 19), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 1, w - 1, 17], radius=8, fill=COL_TAG)
    t = mm._ajusta(t, w - 8)
    im.alpha_composite(t, ((w - t.width) // 2, (19 - t.height) // 2))
    return im


def _tira(gl, F, nombre, artista):
    from PIL import Image
    im = Image.new('RGBA', (271, 18), (0, 0, 0, 0))
    a = mm.texto_rgba(nombre, 1.1, mm.COL_TIRA, gl, F, contorno=0, bold=0.5, track=1.0)
    b = mm.texto_rgba(b' - ' + artista + b' -', 0.75, mm.COL_TIRA, gl, F, contorno=0, bold=0.3, track=1.0)
    im.alpha_composite(a, (0, 18 - a.height + 1 if a.height < 19 else 0)); x = a.width - 6
    b = mm._ajusta(b, 271 - x)
    im.alpha_composite(b, (x, 18 - b.height))
    return im


def caratula(n=ARTE):
    """fondo negro y la barra roja de un escaner con su estela (procedural; siempre el mismo dibujo)"""
    y, x = np.mgrid[:n, :n].astype(np.float64) / (n - 1)            # 0..1
    a = np.zeros((n, n, 3))
    yc, alto = 0.50, 0.075                                          # la ranura del escaner
    x0, x1 = 0.06, 0.94
    dentro = np.clip(np.minimum(x - x0, x1 - x) / 0.02, 0, 1)
    banda = np.exp(-((y - yc) / alto) ** 4)                         # (de borde firme)
    a[..., 0] += 0.26 * banda * dentro                              # los segmentos apagados (rojo oscuro)
    cab = 0.72                                                      # la luz, y su estela hacia la izquierda
    luz = np.where(x <= cab, np.exp(-(cab - x) / 0.30), np.exp(-((x - cab) / 0.05) ** 2)) * dentro
    a[..., 0] += 1.2 * luz * banda
    a[..., 1] += 0.75 * luz ** 2.5 * banda                          # el centro, casi blanco
    a[..., 2] += 0.55 * luz ** 2.5 * banda
    a[..., 0] += 0.60 * luz * np.exp(-((y - yc) / 0.22) ** 2)       # el resplandor alrededor
    a[..., 0] += 0.22 * luz * np.exp(-((y - 0.86) / 0.07) ** 2)     # y su reflejo abajo
    seg = np.abs(((x - x0) / (x1 - x0) * 8) % 1.0 - 0.5) > 0.42     # las juntas de los 8 segmentos
    a *= np.where(seg & (np.abs(y - yc) < 1.1 * alto), 0.35, 1.0)[..., None]
    o = np.zeros((n, n, 4), np.uint8)
    o[..., :3] = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8); o[..., 3] = 255
    return o


def caratula_energia(n=ARTE):
    """(sitio 15) dibujo propio, procedural: tres haces de luz blanco azulada que convergen en un nucleo brillante
    sobre azul noche, con un anillo tenue; ni fotos ni capturas"""
    y, x = np.mgrid[:n, :n].astype(np.float64) / (n - 1) * 2 - 1    # -1..1
    a = np.zeros((n, n, 3)); a[..., 2] += 0.10 + 0.10 * (1 - y) / 2; a[..., 1] += 0.03
    r = np.hypot(x, y); ang = np.arctan2(y, x)
    for d in (np.pi / 2, np.pi / 2 + 2 * np.pi / 3, np.pi / 2 - 2 * np.pi / 3):
        dist = np.abs(np.sin(ang - d)) * r                         # distancia al haz
        haz = np.exp(-(dist / 0.05) ** 2) * (np.cos(ang - d) > 0) * np.clip(1.0 - r / 1.05, 0, 1)
        a += haz[..., None] * np.array([0.55, 0.80, 1.0])
    a += (np.exp(-(r / 0.16) ** 2))[..., None] * np.array([1.0, 1.0, 1.0])
    a += (0.35 * np.exp(-((r - 0.78) / 0.04) ** 2))[..., None] * np.array([0.3, 0.55, 0.9])
    o = np.zeros((n, n, 4), np.uint8)
    o[..., :3] = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8); o[..., 3] = 255
    return o


def caratula_png(ruta, n=ARTE):
    """(sitio 16) la caratula con el logotipo del usuario (un PNG suyo, no del repositorio): recortado (sin su fondo
    blanco de fuera, ecto1_extras.emblema_png) y centrado sobre un fondo oscuro como el de las otras caratulas"""
    import ecto1_extras
    e = ecto1_extras.emblema_png(ruta, n - 6).astype(np.float64)
    y, x = np.mgrid[:n, :n].astype(np.float64) / (n - 1)
    o = np.zeros((n, n, 4)); o[..., 0] = 14 + 10 * y; o[..., 1] = 16 + 14 * y; o[..., 2] = 34 + 30 * (1 - y); o[..., 3] = 255
    a = e[..., 3:4] / 255.0
    o[3:n - 3, 3:n - 3, :3] = o[3:n - 3, 3:n - 3, :3] * (1 - a) + e[..., :3] * a
    return np.clip(np.rint(o), 0, 255).astype(np.uint8)


def caratula_imagen(ruta, n=128):
    """(sitio 18) la imagen del usuario (cuadrada, no va al repositorio) llenando la caratula"""
    from PIL import Image
    im = Image.open(ruta).convert('RGB'); l = min(im.size); x, y = (im.width - l) // 2, (im.height - l) // 2
    return np.dstack([np.asarray(im.crop((x, y, x + l, y + l)).resize((n, n), Image.LANCZOS)), np.full((n, n), 255, np.uint8)])


def genera(D, nombre, etiqueta, artista):
    from PIL import Image
    if DIBUJO == 'imagen':
        if not CARATULA_PNG: raise SystemExit('--sitio %d pide --caratula <imagen>' % TEMA)
        arte = caratula_imagen(CARATULA_PNG)
    elif DIBUJO == 'png':
        if not CARATULA_PNG: raise SystemExit('--sitio 16 pide --caratula <logo.png>')
        arte = caratula_png(CARATULA_PNG)
    else: arte = caratula_energia() if DIBUJO == 'energia' else caratula()
    F = D.fuente(); gl = mm.glifos(D, F)
    return {'logo': _logo(gl, F, nombre), 'tag': _tag(gl, F, etiqueta), 'tira': _tira(gl, F, nombre, artista),
            'lcd': mm._lcd(gl, F, nombre), 'lcd2': mm._lcd(gl, F, b'(' + etiqueta + b')'), 'lcd3': mm._lcd(gl, F, artista),
            'arte': Image.fromarray(arte, 'RGBA')}


# ---------------------------------------------------------------- el parche
def _es_mia(D, p):
    g_l2, g_t2 = D.g('MUSICA_L2'), D.g('MUSICA_T2')
    return (p[0] == g_l2 and p[1] >= C0) or (p[0] == g_t2 and p[1] >= TITULO)


def quita(D):
    """quita la tarjeta si esta (la marca): piezas, tramos, texturas (las de MUSICA2 que solo usan sus piezas) y sus
    sprites, que tienen que seguir al final de la tabla. Devuelve las texturas quitadas"""
    pm = D.p('MUSICA2'); pmm = D.p(PANT_MARCA)
    if TEMA == 17 and D.pan[pmm][9] == MARCA_18: raise SystemExit('el MENU.DAT lleva la tarjeta 19 (--sitio 18), que va detras: antes --sitio 18 --quita')
    if TEMA == 18 and D.pan[pmm][10] == MARCA_19: raise SystemExit('el MENU.DAT lleva la tarjeta 20 (--sitio 19), que va detras: antes --sitio 19 --quita')
    if TEMA == 19 and D.pan[pmm][11] == MARCA_20: raise SystemExit('el MENU.DAT lleva la tarjeta 21 (--sitio 20), que va detras: antes --sitio 20 --quita')
    if D.pan[pmm][CAMPO] != MARCA: return []
    if TEMA >= 18: quita_l3(D)                              # (la seccion, otra vez con las cinco de antes: quien llama la rehace)
    g_l2, g_t2 = D.g('MUSICA_L2'), D.g('MUSICA_T2'); u_l2, u_t2 = D.u('MUSICA_L2'), D.u('MUSICA_T2')
    if TEMA == 17:
        quita_l3(D)
        g = D.lay[D.u('MUSICA_LISTA')][1]
        if ROTULO_MOVIDAS and D.grp[g][1] >= 4:
            si_rc = next(p[2] for p in D.pie if p[0] == g and p[1] == 3)
            rotulo_movidas(D, si_rc, deshaz=True)
        quita_rotulo(D)
    t0, nt = D.pan[pm][5], D.pan[pm][6]
    suyas = {D.spr[p[2]][0] for p in D.pie if _es_mia(D, p)}
    otras = {D.spr[p[2]][0] for p in D.pie if not _es_mia(D, p)}
    ts = sorted(t for t in suyas - otras if t0 <= t < t0 + nt)
    if TEMA == 17:                                           # (y la del rotulo de la lista 3, que ya no usa nadie)
        usadas = {D.spr[p[2]][0] for p in D.pie if not _es_mia(D, p)}
        ts = sorted(set(ts) | {t for t in range(max(t0, t0 + nt - 4), t0 + nt) if t not in usadas})
    D.pie = [p for p in D.pie if not _es_mia(D, p)]
    D.grp[g_l2][1] = CUADRO - 40 + 1; D.grp[g_t2][1] = TITULO
    fuera = {b'TEMA%d' % TEMA, b'MUEVE%d%d' % (TEMA - 1, TEMA)}
    D.tra = [t for t in D.tra if not (t[1] in (u_l2, u_t2) and t[0].rstrip(b'\0') in fuera)]
    mm._reordena(D)
    for t in reversed(ts): mm._quita_tex(D, t)
    D.pan[pmm][CAMPO] = 0
    vram_real(D)
    return ts


def _rotulo_original(D, g):
    """(Rev 2.15.55) MUSICA DE FONDO:RETROCARS con las letras del rotulo de la lista 2 (cuadro 2 de MUSICA_LISTA, 134 x 17,
    MUSICA DE FONDO:OUTRUN2): el principio tal cual (con su Ú) y RETROCARS con las R, E, T, O, C, A y S del mismo rotulo, a 1
    pixel como las suyas; solo su alfa, en COL_RC2 (o COL_RC2_CLARO con contorno). None si el sprite no es el esperado"""
    from PIL import Image, ImageFilter
    si = next(p[2] for p in D.pie if p[0] == g and p[1] == 2 and p[2] != 228)
    if tuple(D.spr[si][1:3]) != (134, 17): return None
    V = mm.Vista(D); ti, (l, t, r, b), w, h = V.spr[si]
    a = V.tex[ti][int(round(t)):int(round(b)), int(round(l)):int(round(r)), 3].astype(np.float32) / 255.0
    if a.shape != (17, 134): return None
    col = a.sum(0); filas = np.nonzero(a[:, 108:114].sum(1) > 0.05)[0]   # (las filas de la R: sin el punto suelto bajo la C)
    def letra(x0, x1):
        while x0 < x1 and col[x0] < 0.8: x0 += 1
        while x1 > x0 and col[x1 - 1] < 0.8: x1 -= 1
        c = np.zeros((17, x1 - x0), np.float32); c[filas[0]:filas[-1] + 1] = a[filas[0]:filas[-1] + 1, x0:x1]; return c
    L = {'R': letra(108, 114), 'E': letra(46, 52), 'T': letra(102, 108), 'O': letra(90, 96), 'C': letra(24, 30),
         'A': letra(30, 36), 'S': letra(14, 20)}
    partes = [a[:, :90]]                                    # MUSICA DE FONDO: (y el hueco de despues de los dos puntos)
    for i, c in enumerate('RETROCARS'):
        if i: partes.append(np.zeros((17, 1), np.float32))
        partes.append(L[c])
    al = np.concatenate(partes, 1); H, W = al.shape
    out = np.zeros((H, W + 2, 4), np.float32); A = np.zeros((H, W + 2), np.float32); A[:, 1:W + 1] = al
    if ROTULO_ESTILO == 'contorno':
        m = np.array(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))).astype(np.float32) / 255.0 * 0.45
        fc = COL_RC2_CLARO; out[..., :3] = COL_RC2_CONTORNO; out[..., 3] = m
    else: fc = COL_RC2
    o = out[..., 3].copy(); na = A + o * (1.0 - A)
    for k in range(3): out[..., k] = np.where(na > 0, (fc[k] * A + out[..., k] * o * (1.0 - A)) / np.maximum(na, 1e-6), 0.0)
    out[..., 3] = na * 255.0
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')


def pon_rotulo(D):
    """(Rev 2.15.52) el rotulo de la lista 3 (la seccion RETROCARS): un cuadro mas (3) en el grupo de MUSICA_LISTA con
    el texto en la fuente 14 del MENU.DAT, en una textura de 256 x 32 al final de las de MUSICA2 (solo se ve con la lista
    3, que usa esa pantalla); el boton R1 (sprite 228) se alarga a los cuatro cuadros"""
    from PIL import Image
    F = D.fuente(); gl = mm.glifos(D, F); u = D.lay[D.u('MUSICA_LISTA')]; g = u[1]
    ref = next(p for p in D.pie if p[0] == g and p[1] == 2 and p[2] != 228)
    w0, h0 = D.spr[ref[2]][1:3]
    t = _rotulo_original(D, g) if ROTULO_ESTILO != 'verde' else None
    if t is not None: w = t.width
    else:                               # (Rev 2.15.52-54: la fuente 14 en verde, ensanchada al alto del rotulo; poco legible)
        t = mm.texto_rgba(ROTULO_RC, 1.0, COL_RC, gl, F, contorno=0, bold=0.6)
        t = t.crop(t.getbbox()); w = min(250, max(1, int(round(t.width * h0 / float(t.height))))); t = t.resize((w, h0), Image.LANCZOS)
    a = np.zeros((32, 256, 4), np.uint8); a[:h0, :w] = np.array(t)
    ti = _pon_tex(D, a, 2, VISOR_VQ); si = len(D.spr)
    D.spr.append((ti, w, h0, 0, 0.0, 0.0, w / 256.0, h0 / 32.0))
    D.pie = [p if not (p[0] == g and p[2] == 228) else p[:3] + ((p[3] & 15) | 4 << 4,) + p[4:] for p in D.pie]
    D.pie.append((g, 3, si, (ref[3] & 15) | 1 << 4, ref[4] + (w - w0) * 0.5, ref[5], ref[6] + (w - w0) * 0.5, ref[7], ref[8], ref[9], ref[10], ref[11]))
    D.grp[g][1] = 4
    mm._reordena(D)
    return si


ROTULO_MOVIDAS = True               # (Rev 2.15.53) las cuatro tarjetas que pasan a la seccion RETROCARS, con su rotulo
MOVIDAS = (12, 14, 15, 16)          # ALL I WANT, KNIGHT RIDER, POWER OF LOVE, GHOSTBUSTERS (sitios de la lista 2)


def _rotulo_l2(D):
    """el sprite del rotulo pequeno de la lista 2 (el de la tarjeta del tema 11, 126 x 17 en y = 350)"""
    g_l2 = D.g('MUSICA_L2'); en = lambda p, c: p[1] <= c < p[1] + max(1, p[3] >> 4)
    return next(p[2] for p in D.pie if p[0] == g_l2 and en(p, C_REF) and abs(p[5] - 350.0) < 0.3 and tuple(D.spr[p[2]][1:3]) == (126, 17))


def rotulo_movidas(D, si_rc, deshaz=False):
    """(Rev 2.15.53) en las tarjetas de MOVIDAS (sus cuadros quieto y de llegada) el rotulo pequeno de la lista 2 pasa a ser el de
    la seccion RETROCARS (si_rc), centrado igual; deshaz: al reves (quita)"""
    g_l2 = D.g('MUSICA_L2'); de, a = (si_rc, _rotulo_l2(D)) if deshaz else (_rotulo_l2(D), si_rc)
    dw = (D.spr[a][1] - D.spr[de][1]) * 0.5; out = []
    for p in D.pie:
        if p[0] == g_l2 and p[2] == de and abs(p[5] - 350.0) < 0.3 and any(20 + 40 * k - 1 <= p[1] <= 20 + 40 * k for k in MOVIDAS):
            p = p[:2] + (a,) + p[3:4] + (p[4] + dw,) + p[5:6] + (p[6] + dw,) + p[7:]
        out.append(p)
    D.pie = out


RC_TARJETAS = (12, 14, 15, 16, 17)  # (Rev 2.15.54) las tarjetas de la lista 2 de los temas de la seccion RETROCARS (28, 30-33)
L3_CARRUSEL = True                  # (Rev 2.15.54) el carrusel propio de la seccion (MUSICA_L3 / MUSICA_T3): solo sus cinco


def pon_l3(D, RC_TARJETAS=RC_TARJETAS):
    """(Rev 2.15.54) el carrusel y la radio propios de la lista 3 (seccion RETROCARS), con solo sus cinco tarjetas: los
    grupos y usos MUSICA_L3 / MUSICA_T3 (copias de los de la lista 2), la tarjeta j en el cuadro 20 + j (copia de las piezas
    quietas de la tarjeta RC_TARJETAS[j] de la lista 2, sin sus puntos), cinco puntos con el encendido en el j, ENTRA (la
    tarjeta 0 quieta del 0 al 19), TEMAj y MUEVEj(j+1) (del cuadro 20 + j al 21 + j: un salto, sin tarjetas de otras
    listas por medio); la radio: los textos de cada tema seguidos (TEMAj en bucle, como en la 2)"""
    g2, gt2 = D.g('MUSICA_L2'), D.g('MUSICA_T2'); u2, ut2 = D.u('MUSICA_L2'), D.u('MUSICA_T2')
    en = lambda p, c: p[1] <= c < p[1] + max(1, p[3] >> 4)
    D.grp.append(['MUSICA_L3', 20 + len(RC_TARJETAS), D.grp[g2][2], 0, D.grp[g2][4]]); g3 = len(D.grp) - 1
    D.grp.append(['MUSICA_T3', 1, D.grp[gt2][2], 0, D.grp[gt2][4]]); gt3 = len(D.grp) - 1
    l2, lt2 = D.lay[u2], D.lay[ut2]
    D.lay.append((b'MUSICA_L3'.ljust(16, b'\0'), g3) + tuple(l2[2:])); u3 = len(D.lay) - 1
    D.lay.append((b'MUSICA_T3'.ljust(16, b'\0'), gt3) + tuple(lt2[2:])); ut3 = len(D.lay) - 1
    # los puntos de la lista (y = 391,5): el apagado y el encendido, del cuadro del tema 11
    pts = [p for p in D.pie if p[0] == g2 and en(p, C_REF) and abs(p[5] - 391.5) < 0.3 and p[11] > 0.5]
    from collections import Counter
    cnt = Counter(p[2] for p in pts); apagado = max(cnt, key=cnt.get)
    enc = [p for p in pts if p[2] != apagado][0]; apag = sorted((p for p in pts if p[2] == apagado), key=lambda p: p[4])
    paso = (apag[-1][4] - apag[0][4]) / max(1, len(apag) - 1); q = apag[0]
    nuevas = []
    for j, k in enumerate(RC_TARJETAS):
        cq = 20 + 40 * k
        mias = [p for p in D.pie if p[0] == g2 and en(p, cq) and not abs(p[5] - 391.5) < 0.3]
        for p in mias:
            nuevas.append((g3, 20 + j, p[2], (p[3] & 15) | 1 << 4) + tuple(p[4:]))
            if j == 0: nuevas.append((g3, 0, p[2], (p[3] & 15) | 20 << 4) + tuple(p[4:]))
        for i in range(len(RC_TARJETAS)):
            nuevas.append((g3, 20 + j, apagado, (q[3] & 15) | 1 << 4, q[4] + paso * i) + tuple(q[5:]))
            if j == 0: nuevas.append((g3, 0, apagado, (q[3] & 15) | 20 << 4, q[4] + paso * i) + tuple(q[5:]))
        nuevas.append((g3, 20 + j, enc[2], (enc[3] & 15) | 1 << 4, q[4] + paso * j) + tuple(enc[5:]))
        if j == 0: nuevas.append((g3, 0, enc[2], (enc[3] & 15) | 20 << 4, q[4] + paso * j) + tuple(enc[5:]))
    # la radio: los cuadros del tramo TEMAk de la T2 de cada uno, seguidos
    t = 0; tram = []
    for j, k in enumerate(RC_TARJETAS):
        tk = next(x for x in D.tra if x[1] == ut2 and x[0].rstrip(b'\0') == b'TEMA%d' % k)
        a, b = tk[2], tk[3]
        for p in D.pie:
            if p[0] == gt2 and a <= p[1] <= b: nuevas.append((gt3, p[1] - a + t) + tuple(p[2:]))
        tram.append([b'TEMA%d' % j, ut3, t, t + (b - a), tk[4], 0, 0]); t += b - a + 1
    D.grp[gt3][1] = t
    D.pie += nuevas
    mm._reordena(D)
    D.tra.append([b'ENTRA', u3, 0, 20, 0, 0, 0])
    for j in range(len(RC_TARJETAS)):
        D.tra.append([b'TEMA%d' % j, u3, 20 + j, 20 + j, 2, 0, 0])
        if j + 1 < len(RC_TARJETAS): D.tra.append([b'MUEVE%d%d' % (j, j + 1), u3, 20 + j, 21 + j, 0, 0, 0])
    D.tra += tram


def quita_l3(D):
    """(Rev 2.15.54) quita el carrusel y la radio de la lista 3 si estan (van al final de los grupos y de los usos)"""
    try: u3, ut3 = D.u('MUSICA_L3'), D.u('MUSICA_T3'); g3, gt3 = D.g('MUSICA_L3'), D.g('MUSICA_T3')
    except StopIteration: return
    D.pie = [p for p in D.pie if p[0] not in (g3, gt3)]
    D.tra = [t for t in D.tra if t[1] not in (u3, ut3)]
    for i in sorted((g3, gt3), reverse=True): del D.grp[i]
    for i in sorted((u3, ut3), reverse=True): del D.lay[i]
    mm._reordena(D)


def quita_rotulo(D):
    """(Rev 2.15.52) quita el cuadro 3 de MUSICA_LISTA si esta (su textura la quita quita() con las de la tarjeta)"""
    g = D.lay[D.u('MUSICA_LISTA')][1]
    if D.grp[g][1] < 4: return
    D.pie = [p for p in D.pie if not (p[0] == g and p[1] == 3)]
    D.pie = [p if not (p[0] == g and p[2] == 228) else p[:3] + ((p[3] & 15) | 3 << 4,) + p[4:] for p in D.pie]
    D.grp[g][1] = 3


def vram_real(D):
    """(Rev 2.15.33) la VRAM de MUSICA2 en la cabecera (pan[][7]), la suma real de sus texturas: la del original ya
    se quedaba 162 KB corta (1080 KB de cabecera para 1242 KB de texturas en la 2.15.31) y comun/menu.c (asegura,
    HOLGURA) decide con ella si echa otra pantalla antes de subir esta"""
    pm = D.p('MUSICA2'); t0, nt = D.pan[pm][5], D.pan[pm][6]
    D.pan[pm][7] = sum(len(D.tex[i][4]) for i in range(t0, t0 + nt))


def _pon_tex(D, rgba, fmt=None, comprime=False, limite=ERR_VQ):
    """una textura mas al final de las de MUSICA2 (las de detras se corren); devuelve su indice. comprime: en VQ
    (formato | 0x100, libro de 256 entradas, tools/vq.py)"""
    from modelo import textura_dc, codifica16
    pm = D.p('MUSICA2'); ti = D.pan[pm][5] + D.pan[pm][6]
    if fmt is None: fmt, li, datos = textura_dc(rgba)
    elif comprime:
        import vq
        li = {0: 1, 1: 0, 2: 2}[fmt]; datos, err = vq.codifica(rgba, fmt, 256); fmt |= 0x100
        assert err < limite, 'VQ con error %.1f' % err
        print('textura %dx%d en VQ: error %.2f' % (rgba.shape[1], rgba.shape[0], err))
    else: li, datos = {0: 1, 1: 0, 2: 2}[fmt], codifica16(rgba, fmt)
    H, W = rgba.shape[:2]
    D.tex.insert(ti, (W, H, fmt, li, bytes(datos)))
    D.spr = [tuple([s[0] + 1 if s[0] >= ti else s[0]] + list(s[1:])) for s in D.spr]
    for i, p in enumerate(D.pan):
        if i != pm and p[5] >= ti: p[5] += 1
    D.pan[pm][6] += 1; D.pan[pm][7] += len(datos)
    return ti


def visores_vq(D, sitios=(15, 16)):
    """(Rev 2.15.71) los visores de la radio de esas tarjetas (512 x 16 ARGB4444 sin comprimir, 16 KB cada uno), en VQ como los de
    la 17 a la 19 (4 KB): con la tarjeta 20 el selector pasaba 15 KB del margen de VRAM (MUSICA_VRAM_MAX). El que ya lo esta, igual"""
    import vq
    u = D.u('MUSICA_T2'); g = D.lay[u][1]; V = mm.Vista(D); n = 0
    for k in sitios:
        t = next(x for x in D.tra if x[1] == u and x[0].rstrip(b'\0') == b'TEMA%d' % k)
        for ti in {D.spr[p[2]][0] for p in D.pie if p[0] == g and t[2] <= p[1] <= t[3]}:
            if tuple(D.tex[ti][:3]) != (512, 16, 2): continue
            datos, err = vq.codifica(np.array(V.tex[ti]), 2, 256); assert err < ERR_VQ, 'VQ con error %.1f' % err
            D.tex[ti] = (512, 16, 2 | 0x100, 2, bytes(datos)); n += 1
            print('visor de la tarjeta %d en VQ: error %.2f' % (k + 1, err))
    if n: vram_real(D)
    return n


def anade(D, nombre=NOMBRE, etiqueta=ETIQUETA, artista=ARTISTA):
    """anade la tarjeta al MENU.DAT leido; devuelve el arte y la VRAM de MUSICA2 (antes, despues)"""
    pm = D.p('MUSICA2')
    if D.pan[pm][8] != mm.MARCA_13:
        raise SystemExit('el MENU.DAT no lleva la tarjeta 14 de la lista 2 (marca SWR2 de tools/menu_musica.py): esta va detras')
    if PREVIA and D.pan[pm][PREVIA[0]] != PREVIA[1]:
        raise SystemExit('el MENU.DAT no lleva la tarjeta anterior (tools/menu_tema.py sin --sitio): esta va detras')
    if TEMA == 18 and D.pan[D.p('MUSICA1')][8] != MARCA_17: raise SystemExit('el MENU.DAT no lleva la tarjeta 18 (--sitio 17): esta va detras')
    if TEMA == 19 and D.pan[D.p('MUSICA1')][9] != MARCA_18: raise SystemExit('el MENU.DAT no lleva la tarjeta 19 (--sitio 18): esta va detras')
    if TEMA == 20 and D.pan[D.p('MUSICA1')][10] != MARCA_19: raise SystemExit('el MENU.DAT no lleva la tarjeta 20 (--sitio 19): esta va detras')
    if TEMA == 18 and D.pan[D.p('MUSICA1')][10] == MARCA_19: quita(D)   # (lo dice y no sigue)
    if TEMA == 19 and D.pan[D.p('MUSICA1')][11] == MARCA_20: quita(D)
    if TEMA >= 18: quita_l3(D)
    quita(D)
    vram0 = D.pan[pm][7]
    if TEMA == 19: visores_vq(D)
    if TEMA == 20: visores_vq(D, (14, 15, 16))           # (Rev 2.15.79) y el de la 15: con la tarjeta 21 pasaba 11 KB
    g_l2, g_t2 = D.g('MUSICA_L2'), D.g('MUSICA_T2')
    if D.grp[g_l2][1] != CUADRO - 40 + 1 or D.grp[g_t2][1] != TITULO:
        raise SystemExit('lista 2 con %d / %d cuadros: se esperaban %d / %d (%d tarjetas)' % (
            D.grp[g_l2][1], D.grp[g_t2][1], CUADRO - 40 + 1, TITULO, TEMA))
    art = genera(D, nombre.encode('ascii'), etiqueta.encode('ascii'), artista.encode('ascii'))
    # (Rev 2.15.33) los textos en dos texturas: el rotulo, la etiqueta y la tira (letras grandes) en un atlas de
    # 512 x 64 ARGB4444 comprimido en VQ (10 KB, como el atlas 0x102 de los textos de las tarjetas del original), y los
    # tres textos del visor (la fuente 14 de 15 px, que la VQ emborrona) en una tira de 512 x 16 ARGB4444 sin
    # comprimir (16 KB). Antes un solo atlas de 512 x 64 en 16 bits (64 KB): con la tarjeta 17 la lista 2 del selector
    # se quedaba a 1 KB de la VRAM libre del menu y no subia (docs/ECTO1.md "Selector de musica")
    spr = {}
    for W, H, pos, vq_ in ((512, 64, {'logo': (0, 0), 'tag': (234, 0), 'tira': (0, 31)}, True),
                           (512, 16, None, VISOR_VQ and TEMA >= 17)):
        if pos is None:
            pos = {}; x = 0
            for k in ('lcd', 'lcd2', 'lcd3'): pos[k] = (x, 0); x += art[k].size[0] + 2
        atlas = np.zeros((H, W, 4), np.uint8)
        for k, (x, y) in pos.items():
            w, h = art[k].size; assert x + w <= W and y + h <= H, k
            atlas[y:y + h, x:x + w] = np.array(art[k])
        ti = _pon_tex(D, atlas, 2, vq_)
        for k, (x, y) in pos.items():
            w, h = art[k].size; spr[k] = len(D.spr)
            D.spr.append((ti, w, h, 0, x / W, y / H, (x + w) / W, (y + h) / H))
    ta = _pon_tex(D, np.array(art['arte']), 0, DIBUJO == 'imagen', 20.0)   # (la imagen a 128 x 128 en VQ, 6 KB: mas nitida que una de 64 x 64 sin comprimir, 8 KB)
    x0, y0, x1, y1 = mm.PORTADA_DIBUJO; spr['arte'] = len(D.spr)   # (medio texel dentro: sin el borde del filtro)
    D.spr.append((ta, x1 - x0, y1 - y0, 0, 0.5 / art['arte'].width, 0.5 / art['arte'].width, 1 - 0.5 / art['arte'].width, 1 - 0.5 / art['arte'].width))
    D.pan[D.p(PANT_MARCA)][CAMPO] = MARCA
    si_rc = pon_rotulo(D) if TEMA == 17 else None
    if si_rc is not None and ROTULO_MOVIDAS: rotulo_movidas(D, si_rc)
    if TEMA >= 18:                                           # (el rotulo de la seccion, el que ya puso la 18)
        g = D.lay[D.u('MUSICA_LISTA')][1]; si_rc = next(p[2] for p in D.pie if p[0] == g and p[1] == 3)
    # del cuadro del tema 11: el rotulo de la lista (126x17 en y = 350), el icono de la lista 2 (83, 118), la caja de
    # CD de la caratula (136x126 en 507, 265) y los 12 puntos apagados de la lista (y = 391,5) con el encendido
    en = lambda p, c: p[1] <= c < p[1] + max(1, p[3] >> 4)
    puntos = []; caja = 0
    for p in list(D.pie):
        if p[0] != g_l2 or not en(p, C_REF): continue
        _, fr, si, fl, x, y, ax, ay, ang, sx, sy, al = p
        w, h = D.spr[si][1:3]
        if abs(y - 391.5) < 0.3 and al > 0.5: puntos.append(p)
        elif (abs(y - 350.0) < 0.3 and (w, h) == (126, 17)) or (abs(x - 83.0) < 0.3 and abs(y - 118.0) < 0.3) \
                or ((w, h) == (136, 126) and abs(x - 507.0) < 0.5 and abs(y - 265.0) < 0.5):
            caja += (w, h) == (136, 126)
            if si_rc is not None and abs(y - 350.0) < 0.3 and (w, h) == (126, 17):   # (la 18: el rotulo de su seccion, RETROCARS)
                si, w2 = si_rc, D.spr[si_rc][1]; x += (w2 - w) * 0.5; ax += (w2 - w) * 0.5
            D.pie.append((g_l2, C0, si, (fl & 15) | 2 << 4, x, y, ax, ay, ang, sx, sy, al))
    assert caja == 1, 'la caja de CD del tema 11: %d piezas' % caja
    from collections import Counter
    cnt = Counter(p[2] for p in puntos); apagado = max(cnt, key=cnt.get)
    enc = [p for p in puntos if p[2] != apagado]; apag = sorted((p for p in puntos if p[2] == apagado), key=lambda p: p[4])
    assert len(apag) == 12 and len(enc) == 1, 'puntos de la lista: %d apagados, %d encendidos' % (len(apag), len(enc))
    paso = (apag[-1][4] - apag[0][4]) / 11; q = apag[0]
    for k in range(TEMA + 1):
        D.pie.append((g_l2, C0, apagado, (q[3] & 15) | 2 << 4, q[4] + paso * k) + tuple(q[5:]))
    e = enc[0]
    D.pie.append((g_l2, C0, e[2], (e[3] & 15) | 2 << 4, q[4] + paso * TEMA) + tuple(e[5:]))
    for k, w, h, x, y, ax, ay in mm.PIEZAS:
        if k == 'portada':                                   # el dibujo, encima de la caja (507 - 68 + 13, 265 - 63 + 3)
            mm._pon(D, g_l2, C0, spr['arte'], x - ax + x0, y - ay + y0, 0.0, 0.0, dura=2)
        else: mm._pon(D, g_l2, C0, spr[k], x, y, ax, ay, dura=2)
    k, w, h, x, y, ax, ay = mm.LCD
    for i, n in enumerate(('lcd', 'lcd2', 'lcd3')):
        D.pie.append((g_t2, TITULO + T_TEXTO * i, spr[n], T_TEXTO << 4, x, y, ax, ay, 0.0, 1.0, 1.0, 1.0))
    D.grp[g_l2][1] = CUADRO + 1; D.grp[g_t2][1] = TITULO + 3 * T_TEXTO
    mm._reordena(D)
    u_l2, u_t2 = D.u('MUSICA_L2'), D.u('MUSICA_T2')
    for n, u, a, b, modo in (('TEMA%d' % TEMA, u_l2, CUADRO, CUADRO, 2),
                             ('MUEVE%d%d' % (TEMA - 1, TEMA), u_l2, C0, CUADRO, 0),
                             ('TEMA%d' % TEMA, u_t2, TITULO, TITULO + 3 * T_TEXTO - 1, 1)):
        D.tra.append([n.encode(), u, a, b, modo, 0, 0])
    if TEMA == 17 and L3_CARRUSEL: pon_l3(D)
    if TEMA >= 18 and L3_CARRUSEL: pon_l3(D, RC_TARJETAS + tuple(range(18, TEMA + 1)))
    vram_real(D)
    return art, (vram0, D.pan[pm][7])


def tiene(ruta):
    try: D = mm.Dat(ruta); return D.pan[D.p(PANT_MARCA)][CAMPO] == MARCA
    except (OSError, AssertionError, StopIteration): return False


def maqueta(D, ruta, texto=0):
    """la pantalla MUSICA2 con la tarjeta (texto: cual de los tres del visor)"""
    from PIL import Image
    from conv_hud import dibuja_grupo
    V = mm.Vista(D); img = Image.new('RGBA', (640, 480), (54, 62, 74, 255))
    lst = [('FONDO', 0), ('CABECERA_MUSICA', 90), ('MUSICA_RADIO', 25), ('MUSICA_AYUDA', 35),
           ('MUSICA_L2', CUADRO), ('MUSICA_T2', TITULO + T_TEXTO * texto), ('MUSICA_LISTA', 0), ('AYUDA_MUSICA', 0)]
    lay = {u[0].rstrip(b'\0').decode(): u for u in D.lay}
    for n, c in sorted(lst, key=lambda x: lay[x[0]][6]):
        u = lay[n]; G = V.grp[u[1]]; dibuja_grupo(img, V, u[1], min(c, G['n'] - 1), u[3], u[4])
    img.save(ruta)


def audio(cancion, sal, ini=AVANCE_INI, frec=44100, frec_avance=44100):
    g = mm.ganancia(cancion)
    print('cancion: ganancia %.2f (%+.1f dB) hasta %.1f dBFS RMS' % (g, 20 * np.log10(g), mm.NIVEL_DBFS))
    mm.adp(cancion, os.path.join(sal, 'MUS%d.ADP' % PISTA), gan=g, frec=frec)
    mm.adp(cancion, os.path.join(sal, 'MUS%d.ADP' % PISTA_AVANCE), ini, AVANCE_S, FUNDIDO_S, gan=g, frec=frec_avance)
    for k, fr in ((PISTA, frec), (PISTA_AVANCE, frec_avance)):
        f = os.path.join(sal, 'MUS%d.ADP' % k)
        print('MUS%d.ADP: %d bytes (%.1f s a %d Hz)' % (k, os.path.getsize(f), os.path.getsize(f) / fr, fr))


def main():
    global ROTULO_ESTILO
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('menu'); ap.add_argument('salida'); ap.add_argument('--sitio', type=int, default=14)
    ap.add_argument('--cancion'); ap.add_argument('--nombre', default=NOMBRE); ap.add_argument('--etiqueta', default=ETIQUETA)
    ap.add_argument('--artista', default=ARTISTA); ap.add_argument('--avance-ini', type=float, default=AVANCE_INI)
    ap.add_argument('--maqueta'); ap.add_argument('--quita', action='store_true'); ap.add_argument('--caratula')
    ap.add_argument('--frec', type=int, default=44100, help='(Rev 2.15.71) la frecuencia de la cancion (tools/musica_frec.py)')
    ap.add_argument('--frec-avance', type=int, default=44100)
    ap.add_argument('--rotulo-rc', choices=('original', 'contorno', 'verde'), default=ROTULO_ESTILO,
                    help='(Rev 2.15.55) el rotulo de la seccion RETROCARS: original (letras de los rotulos de las listas, verde '
                         'oscuro), contorno (verde con contorno oscuro) o verde (el de la 2.15.52-54)')
    pre = ap.parse_known_args()[0]; configura(pre.sitio)
    global CARATULA_PNG
    CARATULA_PNG = pre.caratula; ROTULO_ESTILO = pre.rotulo_rc
    for act in ap._actions:                                   # (los textos por defecto, los del sitio)
        if act.dest == 'nombre': act.default = NOMBRE
        if act.dest == 'etiqueta': act.default = ETIQUETA
        if act.dest == 'artista': act.default = ARTISTA
    a = ap.parse_args()
    dest = os.path.join(a.salida, 'MENU.DAT')
    if os.path.exists(dest) and os.path.samefile(a.menu, dest): raise SystemExit('la salida es el MENU.DAT de entrada: otra carpeta')
    os.makedirs(a.salida, exist_ok=True)
    D = mm.Dat(a.menu)
    if a.quita:
        ts = quita(D)
        if ts and TEMA >= 18 and L3_CARRUSEL: pon_l3(D, RC_TARJETAS + tuple(range(18, TEMA)))
        n = D.escribe(dest)
        print('MENU.DAT: %d bytes; tarjeta 15 quitada (texturas %s)' % (n, ts)); return
    art, (v0, v1) = anade(D, a.nombre, a.etiqueta, a.artista)
    n = D.escribe(dest)
    print('MENU.DAT: %d bytes; tarjeta en el sitio %d de la lista 2 (tema %d); MUSICA2 VRAM %d -> %d KB' % (
        n, TEMA, 16 + TEMA, v0 // 1024, v1 // 1024))
    if a.maqueta: maqueta(mm.Dat(dest), a.maqueta)
    if a.cancion: audio(a.cancion, a.salida, a.avance_ini, a.frec, a.frec_avance)


if __name__ == '__main__':
    main()
