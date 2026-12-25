"""outrun_taxi.py: el programa de Windows de OutRun Mod (la version con el taxi de Crazy Taxi; OR_RetroCars.bat lo lanza
con el Python del paquete; tambien funciona en Linux con python3).

(Rev 2.15.75) Con --iso <tu.iso> --taxi <.gdi de Crazy Taxi o de RetroCars> <carpeta>, o eligiendo la ISO en la primera ventana, hace el disco
desde la ISO de PS2: main_iso / desde_iso, docs/RETROCARS.md "RetroCars desde la ISO de PS2". Lo que sigue es el modo de siempre.

El taxi, Axel y sus canciones no estan en la ISO de PS2 (salen de Crazy Taxi de Dreamcast): este programa no los hace,
los toma de TU GD-ROM de OutRun para Dreamcast que ya los lleva (el disc.gdi con sus pistas). Hace un GD-ROM nuevo con
los ficheros de ese disco y el programa de la Dreamcast de este paquete (programa/dc: 1ST_READ.BIN e IP.BIN).
Con tu ISO de PS2 (SLES-53998; Rev 2.9.9.d, agente win): sobre los ficheros de tu disco, tools/regenera.py rehace desde
la ISO lo que falta o es de antes (como en el programa de la version clasica, windows/outrun2dc.py, con los mismos
pasos): los campeonatos de COAST 2 COAST (CAMP*, VOCESM, MISION, RCnn, C2CHUD / C2CHn), el INFARTO (HAOBJ, HAOSO,
INFARTOX, CHRH, HAHUD, HAMpqq, VOCESH / VOCESHC), los recorridos de OUTRUN2SP (RUTASP), las 11 uniones del campeonato
de Holly (BK498..508 en UNIONES.PAK y CURSO.DAT: solo esas, las demas se sacan de tu disco), el agua de las ruedas
(EFECTOS.DAT), los coches (el Mod va SIN los mipmaps de tools/remip.py: solo los llevan las 11 uniones nuevas), y despues los pasos de la entrega de la
Rev 2.10 (regenera.entrega: decoracion -15 %, fachadas de PALM nitidas, carteles y farolas -50 %, muros de las
bifurcaciones a 32x32, cielos de las uniones a 64x32 VQ, la piramide de MAYA; Rev 2.15.7: las vallas con el logo del
usuario de programa/logo/, la matricula BL-05-TE tambien en el taxi y, con la ISO, la PAUSA de CONFIGURACION y
CONTROLES en MENU.DAT) y lo de antes; los propios del Mod (MOD_PROPIOS:
el taxi, ALL I WANT, MENU / SPFE / C2C / PARAM / SALON del Mod) se quedan los de tu disco. Opcional, como en la
clasica: con <carpeta>/OR_RetroCars/extras/splash_wave_remaster.mp3 y supneo.jpg, la tarjeta SPLASH WAVE REMASTER
detras de ALL I WANT (tools/menu_musica.py y tools/fsp_musica.py, desde regenera.py; MUS70 / MUS71).
Sin la ISO: solo los libros VQ reducidos (tools/libros.py), la version lejana de lo grande (tools/lod_grande.py) y los
pasos de regenera.entrega sobre los ficheros de tu disco; los datos nuevos no se hacen (AVISO). El REFLEJO.DAT de tu disco se quita (Mod 2.3).
Uso: outrun_taxi.py [disc.gdi] [carpeta] [--iso tu.iso | --sin-iso] [--jobs N] [--extras DIR] [--bin 1ST_READ.BIN
     --ip IP.BIN] [--sin-dialogos] [--solo-datos] [--solo-preflight] [--racer tu.cdi] [--vaina-audio audio.mp3] [--vaina-silbidos silbidos.mp3] [--voltea-taxi-sp] [--spfe-original SPFE.DAT] [--logo tu.png] [--musica-rc cancion.mp3]
Antes de nada, el preflight (tools/preflight.py, segundos; Mod 2.15.14): modulos, ffmpeg, las fuentes del paquete y,
con la ISO, la Segoe UI Emoji de Windows (ALL I WANT, tools/menu_allwant.py), las partes nativas, los scripts, el logo,
la ISO (SYSTEM.CNF) y la carpeta (espacio, escritura, nombres Unicode). --solo-preflight: solo eso.
En vez del disc.gdi, una carpeta con los ficheros del GD-ROM (pruebas en Linux). Sin el disc.gdi o la carpeta, los pide con los dialogos de Windows (PowerShell) o, si no hay, por teclado.
--solo-datos: deja los datos en <carpeta>/OR_RetroCars/trabajo/datos sin hacer el GD-ROM (para comprobarlos)."""
import os, shutil, struct, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import outrun2dc as o2                                          # dialogos, informe y la comprobacion de la ISO

SUB = 'OR_RetroCars'
NO_COPIA = {'1ST_READ.BIN', '0.0'}                              # el programa (va el del paquete) y el relleno del disco
# los ficheros del Mod que no salen de la ISO (o salen distintos): los de tu disco se quedan aunque regenera.py rehaga
# su paso (COCHE07 el taxi de la ficha 7: nunca desde la ISO, el F50 de Mod 2.5.1..2.5.9; COCHE15 el taxi en esos
# discos; MUS67 ALL I WANT; MENU / SPFE con sus tarjetas, C2C / PARAM / SALON con el taxi)
# (Rev 2.15.40, tools/retrocars.py) sin los Ferrari del jugador: sus 22 COCHEnn / COCHEnnL y COCHE15 (copia del taxi)
# fuera del disco, tambien del de tu disco sin la ISO; COCHES.DAT (0xFF en sus fichas) es del Mod
FERRARI = [0, 1, 2, 3, 4, 5, 6, 8, 9, 13, 14]
MOD_SIN = ['COCHE07L.DAT'] + ['COCHE%02d%s.DAT' % (k, l) for k in FERRARI for l in ('', 'L')] + ['COCHE15.DAT']
MOD_PROPIOS = ['COCHE07.DAT', 'COCHES.DAT', 'MUS67.ADP', 'MENU.DAT', 'SPFE.DAT', 'C2C.DAT', 'PARAM.DAT', 'SALON.DAT',
               # (Mod 2.15.31) el DeLorean (ficha 10) y el Pontiac Firebird (ficha 12): no salen de la ISO (alli son el
               # 328 GTS y otro Ferrari). SALTO.DAT, VUELO.DAT, DLSFX.DAT y MUS72..77 tampoco: ningun paso los hace y
               # se quedan los de tu disco (MUS76 / MUS77: la tarjeta GHOSTBUSTERS (REMIX) del Ecto-1, Mod 2.15.32).
               'COCHE10.DAT', 'COCHE10L.DAT', 'COCHE12.DAT', 'COCHE12L.DAT',
               # el Ecto-1 (ficha 11; alli es el 512 BB) y su caja de choque. ECSFX.DAT (el sonido del rayo) tampoco
               # sale de ningun paso: se queda el de tu disco.
               'COCHE11.DAT', 'COCHE11L.DAT', 'TRAFC.DAT',
               # (Mod 2.15.38) las voces de KITT del Firebird (tools/kitt_voces.py, las pone el usuario): no salen de la
               # ISO ni de ningun paso (el paso del sonido rehace VOCES.DAT: por eso van aparte); se queda el de tu disco.
               'KITT.DAT',
               # (Mod 2.15.41, tools/retrocars.py) los rotulos de los records (TABLERO / RANKSP) y el coche del mapa de la
               # ruta (RUTASP) con los coches de RetroCars: los de la ISO llevan los Ferrari; se quedan los de tu disco.
               'TABLERO.DAT', 'RANKSP.DAT', 'RUTASP.DAT',
               # (Mod 2.15.43, tools/titulo_retrocars.py) la pelicula del titulo con el logotipo "OutRun2026 RetroCars"
               # del usuario (el quieto va en MENU.DAT): la de la ISO lleva el de siempre; se queda la de tu disco.
               'MVTS.VQV',
               # (Mod 2.15.46, tools/vaina_sonido.py) el sonido propio de la vaina (arranque, motor, aceleracion y frenada)
               # cortado de un audio tuyo (--vaina-audio): no sale de la ISO ni de ningun paso; se queda el de tu disco.
               'VSFX.DAT',
               # (Mod 2.15.58, tools/vaina_silbidos.py) el claxon de la vaina: cortado de un audio tuyo (--vaina-silbidos) o, sin el,
               # los silbidos sintetizados de la herramienta
               'VSILB.DAT',
               # (Mod 2.15.60, tools/vaina_despegue.py) el despegue de la vaina con tus dos audios (--vaina-audio y --vaina-silbidos)
               'VDESP.DAT']

# (winfix) los coches propios de RetroCars: sin ellos el 1ST_READ.BIN de ahora no arranca bien (la presentacion es el
# Firebird, retrocars.FICHA_PRESENTACION) y retrocars.py no puede hacer la tabla
RETROCARS = ['COCHE10.DAT', 'COCHE10L.DAT', 'COCHE11.DAT', 'COCHE11L.DAT', 'COCHE12.DAT', 'COCHE12L.DAT']
# lo que escribe tools/retrocars.py (la tabla unica de coches, Rev 2.15.40 / 2.15.41)
TABLA = ['MENU.DAT', 'COCHES.DAT', 'SALON.DAT', 'SPFE.DAT', 'TABLERO.DAT', 'RANKSP.DAT', 'RUTASP.DAT']

def con_ferrari(D):
    """(winfix) el disco es de antes de la Rev 2.15.40: su COCHES.DAT tiene alguna ficha de un Ferrari con coche (en los
    de la 2.15.40 o posteriores, 0xFF: tools/retrocars.coches_dat) o no lo tiene"""
    try:
        with open(os.path.join(D, 'COCHES.DAT'), 'rb') as f: b = f.read()
    except OSError: return True
    return b[:4] != b'CCH1' or any(4 + k < len(b) and b[4 + k] != 0xFF for k in FERRARI + [15] if k not in (8, 9, 13, 14))   # (la 8, BlostKira Bike, 2.15.79) (la 9, la vaina, Rev 2.15.45; la 13, BLOSTE-A, 2.15.62; la 14, Blost-movil, 2.15.69)

def ficha_rc(D, k):
    """la ficha k (9 la vaina, 13 BLOSTE-A: las dos eran de un Ferrari) es del disco de RetroCars que hay en D: su
    COCHEnn.DAT esta, COCHES.DAT le da coche y en esa tabla ya no quedan Ferrari"""
    if con_ferrari(D) or not os.path.isfile(os.path.join(D, 'COCHE%02d.DAT' % k)): return False
    with open(os.path.join(D, 'COCHES.DAT'), 'rb') as f: b = f.read()
    return 4 + k < len(b) and b[4 + k] != 0xFF

def al_dia(D):
    """(Rev 2.15.62) el disco ya es de la 2.15.62 o posterior (lleva la vaina y BLOSTE-A): sus datos estan completos y no
    se convierte nada, solo se cambia el programa de la Dreamcast. Antes, BLOSTE-A se tomaba por un Ferrari y se quitaba,
    y la vaina volvia a ser la de serie"""
    return ficha_rc(D, 9) and ficha_rc(D, 13)

def tabla_coches(D, W, informe):
    """(winfix) con un disco de RetroCars de la 2.15.31 a la 2.15.39 (ELEGIR COCHE con los 15 coches, los Ferrari
    incluidos) la tabla de coches de ahora con tools/retrocars.py: MENU / COCHES / SALON / SPFE / TABLERO / RANKSP /
    RUTASP como los del disco de la 2.15.41 (mismos bytes, con los mismos COCHEnn.DAT). Sin esto se quedaban el menu y
    el COCHES.DAT de los 15 coches con los Ferrari ya fuera del disco (MOD_SIN): elegir un Ferrari no tenia coche.
    Con uno de la 2.15.40 o posterior no hace nada (retrocars.py no vale sobre un MENU.DAT ya compactado)"""
    if not con_ferrari(D): return False
    informe('== tabla de coches de RetroCars (tools/retrocars.py): tu disco es de antes de la Rev 2.15.40 (con los Ferrari)')
    import subprocess
    t = os.path.join(W, 'retrocars')
    if os.path.isdir(t): shutil.rmtree(t)
    os.makedirs(t)
    reg = os.path.join(W, 'registro', 'retrocars.txt')
    with open(reg, 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'retrocars.py'), D, t], stdout=log, stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit('fallo tools/retrocars.py (la tabla de coches de RetroCars desde el MENU.DAT de tu disco; ver %s).\n'
                         'Parte de un GD-ROM de RetroCars de la Rev 2.15.31 o posterior.' % reg)
    for f in TABLA: os.replace(os.path.join(t, f), os.path.join(D, f))
    shutil.rmtree(t, ignore_errors=True)
    informe('  %s rehechos' % ', '.join(TABLA))
    return True

VAINA = ['COCHE09.DAT', 'COCHE09L.DAT']                         # (Rev 2.15.45) la vaina de carreras (ficha 9)

LOGO = None


def musica_rc(D, W, cancion, informe):
    """(Rev 2.15.52, docs/VAINA.md) tu cancion (--musica-rc) como tema 33 en la seccion RETROCARS del selector de musica:
    tools/menu_tema.py --sitio 17 (la tarjeta 18, con tu logo de --logo en la caratula) sobre el MENU.DAT de los datos, y
    MUS78.ADP / MUS79.ADP (el tema y su avance). Tu cancion y tu logo no van en el paquete"""
    import subprocess
    t = os.path.join(W, 'musica_rc')
    if os.path.isdir(t): shutil.rmtree(t)
    os.makedirs(t)
    informe('== tu cancion en la seccion RETROCARS del selector de musica (tools/menu_tema.py --sitio 17): %s' % cancion)
    cmd = [sys.executable, os.path.join(o2.TOOLS, 'menu_tema.py'), os.path.join(D, 'MENU.DAT'), t, '--sitio', '17', '--cancion', cancion] + (['--caratula', LOGO] if LOGO else [])
    with open(os.path.join(W, 'registro', 'musica_rc.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit('fallo tools/menu_tema.py --sitio 17 (ver registro/musica_rc.txt)')
    for f in ('MENU.DAT', 'MUS78.ADP', 'MUS79.ADP'): os.replace(os.path.join(t, f), os.path.join(D, f))
    shutil.rmtree(t, ignore_errors=True)
    informe('  MENU.DAT, MUS78.ADP y MUS79.ADP')


def vaina(D, W, racer, informe):
    """(Rev 2.15.45, docs/VAINA.md) la vaina de carreras en la ficha 9: con --racer (tu disco de Star Wars Episode I
    Racer para Dreamcast: el .cdi, una ISO de su pista de datos o la carpeta con sus ficheros) la de tu disco
    (tools/conv_vaina.py, aqui, en tu PC: no va en el paquete); sin el, la de serie (tools/vaina_serie.py, original). Despues,
    si ELEGIR COCHE aun no la tiene (COCHES.DAT con 0xFF en la ficha 9), tools/retrocars.py la anade al MENU.DAT"""
    import subprocess
    if not racer and ficha_rc(D, 9):                                # (Rev 2.15.62) la de tu disco no se cambia por la de serie
        informe('== vaina de carreras: se queda la de tu disco de RetroCars'); return
    don = os.path.join(D, 'COCHE12.DAT')
    reg = os.path.join(W, 'registro', 'vaina.txt')
    if racer:
        informe('== vaina de carreras de tu disco de Star Wars Episode I Racer (tools/conv_vaina.py): %s' % racer)
        cmd = [sys.executable, os.path.join(o2.TOOLS, 'conv_vaina.py'), racer, D] + (['--donante', don] if os.path.isfile(don) else [])
    else:
        informe('== vaina de carreras de serie (tools/vaina_serie.py; --racer <disco> para la de tu disco de Racer)')
        cmd = [sys.executable, os.path.join(o2.TOOLS, 'vaina_serie.py'), D] + (['--donante', don] if os.path.isfile(don) else [])
    with open(reg, 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode or not all(os.path.isfile(os.path.join(D, f)) for f in VAINA):
        raise SystemExit('fallo la vaina (%s; ver %s)' % (os.path.basename(cmd[1]), reg))
    informe('  %s' % ', '.join('%s %d KB' % (f, os.path.getsize(os.path.join(D, f)) >> 10) for f in VAINA))
    with open(os.path.join(D, 'COCHES.DAT'), 'rb') as f: cc = f.read()
    if len(cc) > 4 + 9 and cc[4 + 9] != 0xFF:
        informe('  ELEGIR COCHE ya la tiene'); return
    t = os.path.join(W, 'retrocars_vaina')
    if os.path.isdir(t): shutil.rmtree(t)
    os.makedirs(t)
    with open(os.path.join(W, 'registro', 'retrocars_vaina.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'retrocars.py'), D, t] + (['--vaina-disco', '--emblema'] + ([LOGO] if LOGO else []) if racer else []),
                           stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit('fallo tools/retrocars.py al anadir la vaina a ELEGIR COCHE (ver registro/retrocars_vaina.txt)')
    for f in ('MENU.DAT', 'COCHES.DAT', 'TABLERO.DAT'):            # (Rev 2.15.48: y su rotulo en los records; la del disco, VAINA)
        if os.path.isfile(os.path.join(t, f)): os.replace(os.path.join(t, f), os.path.join(D, f))
    shutil.rmtree(t, ignore_errors=True)
    informe('  la vaina, en ELEGIR COCHE (MENU.DAT y COCHES.DAT)')

def sueltas_a_pak(D, informe):
    """(1) de espacio_gd: las uniones del campeonato de Holly sueltas (BK498..508, ORD7) al final de UNIONES.PAK. (winfix)
    Tambien antes de tools/regenera.py: su comprobacion final pide descriptores PAKD en todas las BKnn.DAT y, con un disco
    de antes de la Rev 2.15.39 y la ISO, acababa en "datos incompletos" sin hacer el GD-ROM. Sin sueltas, nada"""
    import pak_union
    try: pak_union.anade_sueltas(D, informe=lambda l: informe('  ' + l))
    except (RuntimeError, AssertionError, OSError) as e:
        informe('AVISO: las uniones sueltas se quedan sueltas (%s)' % e)

def espacio_gd(D, informe):
    """Mod 2.15.39: que el disco quepa en el GD-ROM (docs/DREAMCAST.md "Espacio del GD-ROM"; sin esto RetroCars pasaba
    de 1 008 236 KB y GDEMU no lo arrancaba). Con los ficheros de un disco de antes: (1) las uniones del campeonato de
    Holly (BK498..508) sueltas (ORD7 enteras, ~15 MB) van al final de UNIONES.PAK (tools/pak_union.py, anade_sueltas;
    con la ISO ya salen dentro); (2) las canciones propias del Mod (MUS67, MUS72..77) sin remuestrear pasan a 22 050 Hz
    (tools/musica_frec.py, ~33 MB menos; comun/musica.c las toca a su frecuencia). Si aun asi no cabe, tools/gdi.py
    falla diciendo cuantos KB sobran (no escribe una imagen que no arranca)."""
    import musica_frec
    informe('== espacio del GD-ROM: uniones sueltas a UNIONES.PAK y canciones del Mod a %d Hz' % musica_frec.FREC)
    sueltas_a_pak(D, informe)
    try: kb = musica_frec.datos(D, informe=informe)
    except (OSError, SystemExit, subprocess.SubprocessError) as e:     # (winfix: sin traceback; si no cabe, gdi.py lo dice)
        informe('AVISO: las canciones del Mod se quedan a 44 100 Hz (tools/musica_frec.py: %s)' % e); kb = 0
    if kb: informe('  canciones del Mod remuestreadas: %d KB menos' % kb)

def elige_gdi():
    r = o2.powershell(o2.DIALOGO + """$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'Elige el disc.gdi de tu GD-ROM de OutRun para Dreamcast con el taxi'
$d.Filter = 'GD-ROM (*.gdi)|*.gdi|Todos los ficheros (*.*)|*.*'
if ($d.ShowDialog($f) -eq 'OK') { Write-Output $d.FileName }""")
    return r or o2.pregunta('Ruta del disc.gdi de tu OutRun de Dreamcast con el taxi: ')

def elige_iso_opcional():
    r = o2.powershell(o2.DIALOGO + """$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'Tu ISO de PS2 (SLES-53998) para los datos nuevos (campeonatos, INFARTO, OUTRUN2SP). Cancelar = sin ellos'
$d.Filter = 'Imagen ISO (*.iso)|*.iso|Todos los ficheros (*.*)|*.*'
if ($d.ShowDialog($f) -eq 'OK') { Write-Output $d.FileName }""")
    if r or o2.WIN: return r
    try: r = input('Ruta de tu ISO de PS2 para los datos nuevos (Intro: sin ella): ').strip().strip('"')
    except EOFError: r = ''
    return r or None

def vaina_sonido(D, W, audio, informe):
    """(Rev 2.15.46, docs/VAINA.md "Sonido") VSFX.DAT: el sonido propio de la vaina cortado de un audio tuyo
    (tools/vaina_sonido.py, aqui, en tu PC: ni el audio ni VSFX.DAT van en el paquete). Sin el, la vaina suena como antes"""
    if not os.path.isfile(audio): raise SystemExit('no esta el audio de la vaina: %s' % audio)
    informe('== sonido de la vaina (tools/vaina_sonido.py): %s' % audio)
    with open(os.path.join(W, 'registro', 'vaina_sonido.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'vaina_sonido.py'), audio, D], stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit('fallo el sonido de la vaina (ver registro/vaina_sonido.txt; hace falta ffmpeg)')
    informe('  VSFX.DAT en los datos')


def vaina_silbidos(D, W, audio, informe):
    """(Rev 2.15.58, docs/VAINA.md) VSILB.DAT, el claxon de la vaina: cortado de un audio tuyo (tools/vaina_silbidos.py --audio, aqui,
    en tu PC: ni el audio ni el fichero van en el paquete) o, sin audio, los silbidos sintetizados de la herramienta"""
    if audio and not os.path.isfile(audio): raise SystemExit('no esta el audio de los silbidos: %s' % audio)
    if not audio and os.path.isfile(os.path.join(D, 'VSILB.DAT')):   # (Rev 2.15.62) el de tu disco (cortado de tu audio) no se pisa
        informe('== claxon de la vaina: se queda el de tu disco'); return
    informe('== claxon de la vaina (tools/vaina_silbidos.py): %s' % (audio or 'sintetizado'))
    with open(os.path.join(W, 'registro', 'vaina_silbidos.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'vaina_silbidos.py'), D] + (['--audio', audio] if audio else []),
                           stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit('fallo el claxon de la vaina (ver registro/vaina_silbidos.txt; con audio hace falta ffmpeg)')
    informe('  VSILB.DAT en los datos')


def vaina_despegue(D, W, motor, silbidos, informe):
    """(Rev 2.15.60, docs/VAINA.md) VDESP.DAT: el despegue de la vaina hecho con tu grabacion del motor y tus silbidos
    (tools/vaina_despegue.py, aqui, en tu PC: ni los audios ni el fichero van en el paquete)"""
    informe('== despegue de la vaina (tools/vaina_despegue.py)')
    with open(os.path.join(W, 'registro', 'vaina_despegue.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'vaina_despegue.py'), D, '--motor', motor, '--silbidos', silbidos],
                           stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit('fallo el despegue de la vaina (ver registro/vaina_despegue.txt; hace falta ffmpeg)')
    informe('  VDESP.DAT en los datos')


def voltea_taxi_sp(D, W, informe):
    """(Rev 2.15.60) la tarjeta del taxi en OUTRUN2SP con el coche mirando a la izquierda (tools/sp_tarjetas.py --voltea-taxi). Solo
    una vez, con un disco de antes de la 2.15.60: sobre uno ya volteado lo volveria a poner como estaba"""
    informe('== tarjeta del taxi en OUTRUN2SP (tools/sp_tarjetas.py --voltea-taxi)')
    sp = os.path.join(D, 'SPFE.DAT')
    with open(os.path.join(W, 'registro', 'sp_tarjetas.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'sp_tarjetas.py'), sp, sp, '--voltea-taxi'], stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit('fallo la tarjeta del taxi (ver registro/sp_tarjetas.txt)')


def fichas_sp(D, W, informe):
    """(Rev 2.15.63) con un disco de la 2.15.62: la ficha pequena del coche elegido en OUTRUN2SP con el nombre de cada coche en vez del
    Ferrari de su hueco (tools/sp_tarjetas.py --fichas; con uno que ya los lleva no cambia nada). Solo toca SPFE.DAT, y si
    falla se queda el del disco"""
    sp = os.path.join(D, 'SPFE.DAT'); n = sp + '.nuevo'; mn = os.path.join(D, 'MENU.DAT')
    if not os.path.isfile(sp) or not os.path.isfile(mn): return False
    informe('== nombres de las fichas de OUTRUN2SP (tools/sp_tarjetas.py --fichas)')
    with open(os.path.join(W, 'registro', 'sp_fichas.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'sp_tarjetas.py'), sp, n, '--fichas', '--blostkira' if ficha_rc(D, 8) else '--blost-movil' if ficha_rc(D, 14) else '--bloste-a', '--menu', mn], stdout=log, stderr=subprocess.STDOUT)
    if r.returncode or not os.path.isfile(n):
        if os.path.isfile(n): os.remove(n)
        informe('  AVISO: no se pudieron cambiar (ver registro/sp_fichas.txt): se queda el SPFE.DAT de tu disco'); return False
    os.replace(n, sp); return True


def turbo_furgoneta(D, W, informe):
    """(Rev 2.15.66) con un disco 2.15.62 a 2.15.66: BARIE.DAT, los sonidos del MODO ARIETE de la furgoneta: el turbo en vez de la bocina y (Rev 2.15.67) el golpe
    (sintetizado aqui: tools/v8_sintetico.py --solo-ariete; no sale de ningun juego). Con uno de la 2.15.67 sale el mismo"""
    if not os.path.isfile(os.path.join(D, 'BARIE.DAT')): return False
    informe('== sonido del turbo de la furgoneta (tools/v8_sintetico.py)')
    with open(os.path.join(W, 'registro', 'barie.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'v8_sintetico.py'), D, '--solo-ariete'], stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: informe('  AVISO: no se pudo hacer (ver registro/barie.txt): se queda el de tu disco')
    return not r.returncode


def sp_cinco(D, W, original, informe):
    """(Rev 2.15.61) las tarjetas de OUTRUN2SP desde el SPFE.DAT ORIGINAL (con las de los Ferrari): las 5 de RetroCars con la misma
    plantilla (taxi, DeLorean, Firebird, Ecto-1 y la vaina: tools/sp_tarjetas.py --desde-original; siempre desde el original, se
    puede repetir) y el coche del mapa de la ruta y los rotulos de los records de cada una (RUTASP y RANKSP). Sin el original,
    se queda el SPFE.DAT de 4 tarjetas y la vaina no sale en OUTRUN2SP"""
    if not original or not os.path.isfile(original):
        informe('== AVISO: sin el SPFE.DAT original (--spfe-original o %s): OUTRUN2SP sigue con 4 coches (sin la vaina)' % os.path.join(W, 'spfe_original', 'SPFE.DAT'))
        return False
    informe('== OUTRUN2SP con 5 coches (tools/sp_tarjetas.py --desde-original): %s' % original)
    with open(os.path.join(W, 'registro', 'sp_tarjetas.txt'), 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'sp_tarjetas.py'), original, os.path.join(D, 'SPFE.DAT'), '--desde-original',
                            '--datos', D, '--menu', os.path.join(D, 'MENU.DAT'), '--mapa-y-records'], stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit('fallo las tarjetas de OUTRUN2SP (ver registro/sp_tarjetas.txt)')
    informe('  SPFE.DAT (5 tarjetas), RUTASP.DAT y RANKSP.DAT en los datos'); return True


def elige_racer_opcional():
    """(Rev 2.15.45) tu disco de Star Wars Episode I Racer para Dreamcast (opcional): la vaina de carreras de tu disco"""
    r = o2.powershell(o2.DIALOGO + """$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'Tu disco de Star Wars Episode I Racer de Dreamcast (.cdi) para la vaina de carreras. Cancelar = la vaina de serie'
$d.Filter = 'Imagen de disco (*.cdi;*.iso)|*.cdi;*.iso|Todos los ficheros (*.*)|*.*'
if ($d.ShowDialog($f) -eq 'OK') { Write-Output $d.FileName }""")
    if r or o2.WIN: return r
    try: r = input('Ruta de tu disco de Star Wars Episode I Racer (.cdi) para la vaina (Intro: la de serie): ').strip().strip('"')
    except EOFError: r = ''
    return r or None

def elige_carpeta():
    r = o2.powershell(o2.DIALOGO + """$d = New-Object System.Windows.Forms.FolderBrowserDialog
$d.Description = 'Carpeta donde se crea el GD-ROM nuevo (unos 2 GB libres). Dentro se crea OR_RetroCars.'
$d.ShowNewFolderButton = $true
if ($d.ShowDialog($f) -eq 'OK') { Write-Output $d.SelectedPath }""")
    return r or o2.pregunta('Carpeta de salida (se crea dentro %s): ' % SUB)

def pista_datos(gdi):
    """(fichero, LBA de inicio, tamano de sector) de la pista de datos del GD (la ultima pista de datos, la 3)"""
    lin = [l.split() for l in open(gdi, encoding='latin1').read().splitlines() if l.strip()]
    pistas = []
    for l in lin[1:]:
        if len(l) < 5: continue
        nombre = ' '.join(l[4:-1]).strip('"') if len(l) > 5 else l[4]
        pistas.append((int(l[0]), int(l[1]), int(l[2]), int(l[3]), nombre))
    datos = [p for p in pistas if p[2] == 4 and p[1] >= 45000]
    if not datos: raise SystemExit('%s: no tiene la pista de datos del GD-ROM (la de la LBA 45000)' % gdi)
    _, lba, _, tam, nombre = datos[0]
    f = os.path.join(os.path.dirname(os.path.abspath(gdi)), nombre)
    if not os.path.isfile(f): raise SystemExit('falta la pista %s' % f)
    if tam not in (2048, 2352): raise SystemExit('%s: sectores de %d bytes (se esperan 2048 o 2352)' % (nombre, tam))
    return f, lba, tam

def extrae(pista, base, tam, salida, informe, solo=None):
    """los ficheros del ISO 9660 de la pista (sin carpetas: el disco de OutRun los tiene todos en la raiz); con solo, esos"""
    f = open(pista, 'rb'); off = 16 if tam == 2352 else 0
    def sec(lba, n=1):
        out = bytearray()
        for k in range(n):
            f.seek((lba + k - base) * tam + off); out += f.read(2048)
        return bytes(out)
    pvd = sec(base + 16)
    if pvd[1:6] != b'CD001': raise SystemExit('%s: no es un ISO 9660 en la LBA %d' % (pista, base))
    raiz = pvd[156:190]; e, = struct.unpack('<I', raiz[2:6]); s, = struct.unpack('<I', raiz[10:14])
    d = sec(e, (s + 2047) // 2048)[:s]; i = 0; n = 0; total = 0
    while i < len(d):
        l = d[i]
        if l == 0: i = (i // 2048 + 1) * 2048; continue
        r = d[i:i + l]; i += l
        nom = r[33:33 + r[32]]
        if nom in (b'\0', b'\1') or r[25] & 2: continue
        nom = nom.decode('latin1').split(';')[0]
        if nom.upper() in NO_COPIA or (solo and nom.upper() not in solo): continue
        ex, = struct.unpack('<I', r[2:6]); ta, = struct.unpack('<I', r[10:14])
        with open(os.path.join(salida, nom), 'wb') as o:
            k = ex; queda = ta
            while queda:
                if tam == 2048:
                    f.seek((k - base) * 2048); b = f.read(min(queda, 1 << 22)); k += (len(b) + 2047) // 2048
                else:
                    b = sec(k)[:min(queda, 2048)]; k += 1
                if not b: raise SystemExit('%s: la pista se acaba antes que %s' % (pista, nom))
                o.write(b); queda -= len(b)
        n += 1; total += ta
    f.close()
    informe('  %d ficheros (%.0f MB)' % (n, total / 1048576))
    return n

def consola():
    """(winfix) en Windows, con la salida redirigida (a un fichero o un tubo), print usa la pagina de codigos ANSI: un
    caracter que no esta en ella (una ruta con otros alfabetos) daba UnicodeEncodeError. Y los subprocesos de Python
    (libros.py, retrocars.py, lod_grande) escriben en UTF-8, como los de regenera.py, para leerlos bien"""
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(errors='replace')
        except (AttributeError, ValueError): pass
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8'); os.environ.setdefault('PYTHONUTF8', '1')

def convierte(D, W, car, iso, racer, logo, op, informe):
    """los datos de un disco de antes de la Rev 2.15.62, puestos al dia en D (tabla de coches, ISO, vaina, sonidos)"""
    tabla_coches(D, W, informe)                                     # (antes de quitar los Ferrari: lee el MENU.DAT de 15)
    if os.path.isfile(os.path.join(D, 'REFLEJO.DAT')): os.remove(os.path.join(D, 'REFLEJO.DAT'))   # (Mod 2.3: sin reflejo)
    import regenera
    if os.path.isfile(os.path.join(D, 'COCHE15.DAT')) and not regenera.iguales(os.path.join(D, 'COCHE15.DAT'), os.path.join(D, 'COCHE07.DAT')):
        # (Mod 2.5.1..2.5.9 dejaban el F50 en la ficha 7 y el taxi en COCHE15; en RetroCars COCHE15 es una copia del taxi)
        shutil.copyfile(os.path.join(D, 'COCHE15.DAT'), os.path.join(D, 'COCHE07.DAT'))   # taxi en COCHE15: vuelve a la 7)
        informe('  el taxi de COCHE15.DAT vuelve a la ficha 7 (COCHE07.DAT)')
    vaina_rc = ficha_rc(D, 9)                                       # (Rev 2.15.62) la vaina de tu disco (Rev 2.15.45 o posterior) no es un Ferrari
    fuera = [f for f in MOD_SIN if not (vaina_rc and f in VAINA)]
    for f in fuera:                                                 # (el ligero de la 7 era del F50; los Ferrari, fuera)
        if os.path.isfile(os.path.join(D, f)): os.remove(os.path.join(D, f))
    sueltas_a_pak(D, informe)                                       # (winfix: antes de regenera.py, ver sueltas_a_pak)
    os.environ.setdefault('OR2_CACHE', os.path.join(W, 'cache'))
    import subprocess
    informe('== libros VQ reducidos de las texturas pequenas (tools/libros.py con pvrtex; si ya lo estan, sin cambios)')
    # (winfix) las etapas y uniones solo si tu disco no lleva ya los pasos de la entrega (aligera.ya_hecho: las fachadas
    # de PALM nitidas, VQ con el libro de 256). Despues de ellos libros.py reducia esos libros, aligera.ya_hecho dejaba
    # de verlo y la entrega se aplicaba otra vez: otro -15 % de decoracion y las fachadas emborronadas en cada pasada
    # (en la conversion desde la ISO, libros.py va antes de aligera.py y no despues)
    import aligera
    pasadas = [[os.path.join(D, p) for p in ('TRAF*.DAT', 'CHR[0-9]*.DAT', 'BAND*.DAT', 'BO[0-9]*.DAT')]]
    if aligera.ya_hecho(D): informe('  etapas y uniones: ya llevan los pasos de la entrega (no se tocan)')
    else: pasadas.insert(0, ['--datos', D, os.path.join(W, 'libros')])
    for args in pasadas:
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'libros.py')] + args, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode: raise SystemExit('fallo tools/libros.py:\n' + (r.stderr or r.stdout)[-2000:])
        for l in r.stdout.splitlines()[-4:]: informe('  ' + l)
    shutil.rmtree(os.path.join(W, 'libros'), ignore_errors=True)
    if iso:
        # Rev 2.9.9.d: lo que falta o es de antes, desde la ISO, con los pasos de la clasica (tools/regenera.py); los
        # ficheros de tu disco no se sabe de que revision son: fuera la marca de la ultima vez (revision.txt) y el
        # EFECTOS.DAT (el agua de las ruedas, segundos), y los de MOD_PROPIOS se quedan
        import regenera
        for f in (os.path.join(W, 'revision.txt'), os.path.join(D, 'EFECTOS.DAT')):
            if os.path.isfile(f): os.remove(f)
        cpus = os.cpu_count() or 2
        jobs = int(op.get('jobs') or max(1, min(cpus, int(o2.ram_gb() // 1.5), 16)))
        informe('== datos desde la ISO (tools/regenera.py, %d pasos a la vez; las uniones nuevas y los mipmaps son lo mas largo)' % jobs)
        regenera.regenera(iso, D, W, jobs, informe=informe, extras=op.get('extras') or os.path.join(car, 'extras'),
                          conserva=MOD_PROPIOS + (VAINA if vaina_rc else []), sin=fuera, mipmaps=False, logo=logo)   # (el Mod va sin mipmaps)
        regenera.limpia(W)
    else:
        informe('== version lejana lowpoly de lo grande (tools/lod_grande.py, Mod 2.5.2.d; lo ya hecho no cambia; unos minutos)')
        r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'regenera.py'), '--interno', 'lodgrande', D, os.path.join(W, 'lodgrande')],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode: raise SystemExit('fallo tools/lod_grande.py:\n' + (r.stderr or r.stdout)[-2000:])
        informe('  ' + (r.stdout.strip().splitlines() or ['hecho'])[-1])
        # Rev 3.4: sin la ISO, los pasos de la entrega que solo miran los datos (aligerado y recorte, cielos de las
        # uniones, la piramide de MAYA: regenera.entrega; con la ISO los hace regenera.regenera). Las uniones de las
        # misiones de C2C (BK498..508) no se pueden hacer sin la ISO: si tu disco las tiene rotas (descriptores del
        # UNIONES.PAK de la clasica), se quitan y esas misiones quedan sin union (AVISO)
        import regenera
        regenera.descriptores_rotos(D, informe)
        try: regenera.entrega(D, W, int(op.get('jobs') or 2), informe, logo=logo)
        except SystemExit as e: informe('AVISO: %s (se quedan los ficheros de tu disco)' % e)
    global LOGO
    LOGO = os.path.abspath(op['logo']) if op.get('logo') else None   # (Rev 2.15.52) tu logo (PNG): la tarjeta de la vaina y la de tu cancion
    vaina(D, W, racer, informe)                                     # (Rev 2.15.45) la vaina de carreras
    if op.get('musica-rc'): musica_rc(D, W, os.path.abspath(op['musica-rc']), informe)   # (Rev 2.15.52) la seccion RETROCARS
    if op.get('vaina-audio'): vaina_sonido(D, W, os.path.abspath(op['vaina-audio']), informe)   # (Rev 2.15.46) su sonido
    vaina_silbidos(D, W, os.path.abspath(op['vaina-silbidos']) if op.get('vaina-silbidos') else None, informe)   # (Rev 2.15.58) el claxon
    if op.get('vaina-audio') and op.get('vaina-silbidos'):                  # (Rev 2.15.60) el despegue, con los dos audios
        vaina_despegue(D, W, os.path.abspath(op['vaina-audio']), os.path.abspath(op['vaina-silbidos']), informe)
    if op.get('voltea-taxi-sp'): voltea_taxi_sp(D, W, informe)
    sp_cinco(D, W, op.get('spfe-original') or os.path.join(W, 'spfe_original', 'SPFE.DAT'), informe)   # (Rev 2.15.61) la vaina en OUTRUN2SP
    espacio_gd(D, informe)

PAQUETE = os.path.join(AQUI, 'paquete', 'retrocars.orc')         # (Rev 2.15.75) lo propio de RetroCars, cifrado: solo lo abre tu ISO
# en el modo desde la ISO, los Ferrari que no se convierten: todos menos las fichas de los coches de RetroCars
ISO_SIN = ['COCHE07L.DAT', 'COCHE08L.DAT', 'COCHE15.DAT'] + ['COCHE%02d%s.DAT' % (k, l) for k in (0, 1, 2, 3, 4, 5, 6) for l in ('', 'L')]
TERCEROS = ['MUS%d.ADP' % k for k in range(72, 78)]             # KNIGHT RIDER, POWER OF LOVE y GHOSTBUSTERS: del disco del usuario


def elige_iso_retrocars():
    r = o2.powershell(o2.DIALOGO + """$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'Tu ISO de PS2 de OutRun 2006 Coast 2 Coast (PAL SLES-53998). Cancelar = solo poner al dia un GD-ROM de RetroCars'
$d.Filter = 'Imagen ISO (*.iso)|*.iso|Todos los ficheros (*.*)|*.*'
if ($d.ShowDialog($f) -eq 'OK') { Write-Output $d.FileName }""")
    if r or o2.WIN: return r
    try: r = input('Ruta de tu ISO de PS2 (Intro: solo poner al dia un GD-ROM de RetroCars): ').strip().strip('"')
    except EOFError: r = ''
    return r or None


def elige_canciones(falta):
    """(Rev 2.15.77) avisa de las canciones que faltan y deja elegir su carpeta; None: seguir sin ellas"""
    lin = ['Faltan canciones:', ''] + falta + ['', 'Elegir ahora la carpeta donde las tienes?', '(No = seguir sin ellas: no saldran en el selector de musica)']
    r = o2.powershell(o2.DIALOGO + '$m = @(%s) -join [Environment]::NewLine\n' % ', '.join("'%s'" % x for x in lin) + """if ([System.Windows.Forms.MessageBox]::Show($f, $m, 'Outrun RetroCars', 'YesNo', 'Warning') -eq 'Yes') {
$d = New-Object System.Windows.Forms.FolderBrowserDialog
$d.Description = 'Carpeta con tus canciones'
if ($d.ShowDialog($f) -eq 'OK') { Write-Output $d.SelectedPath } }""")
    if r or o2.WIN: return r
    try: r = input('Faltan canciones (%s). Su carpeta (Intro: seguir sin ellas): ' % ', '.join(falta)).strip().strip('"')
    except EOFError: r = ''
    return r or None


def carpeta_canciones(car, op, informe):
    """(Rev 2.15.77) la carpeta de las canciones del usuario, antes de empezar: --canciones, o la mas completa entre OR_RetroCars/extras y
    canciones/ (al lado de OR_RetroCars.bat); si falta alguna se avisa y se pide"""
    import retrocars_iso as ri
    cs = [op['canciones']] if op.get('canciones') else [os.path.join(car, 'extras'), os.path.join(os.path.dirname(AQUI), 'canciones')]
    can = min(cs, key=lambda c: len(ri.faltan(c)))                  # (a igualdad, la primera)
    while ri.faltan(can) and not op.get('sin') and not op.get('canciones'):
        r = elige_canciones(ri.faltan(can))
        if not r: break
        can = os.path.abspath(r)
    f = ri.faltan(can)
    if f: informe('AVISO: faltan canciones y no saldran en el selector de musica: %s' % ', '.join(f))
    else: informe('Canciones: estan todas (%s)' % can)
    return can


def elige_gdi_taxi():
    r = o2.powershell(o2.DIALOGO + """$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'Tu disco de Crazy Taxi de Dreamcast (.gdi, version americana). Tambien vale el disc.gdi de un RetroCars tuyo'
$d.Filter = 'GD-ROM (*.gdi)|*.gdi|Todos los ficheros (*.*)|*.*'
if ($d.ShowDialog($f) -eq 'OK') { Write-Output $d.FileName }""")
    return r or o2.pregunta('Ruta del .gdi de tu Crazy Taxi de Dreamcast (o del disc.gdi de un RetroCars tuyo): ')


def crazy_taxi(g, S, informe):
    """el taxi y ALL I WANT en S desde tu disco de Crazy Taxi; False si g no es ese juego (sera un GD-ROM de RetroCars)"""
    import crazytaxi_lee as ct
    if os.path.isdir(g): return False
    try: ct.Disco(g).cierra()
    except (ct.Fallo, struct.error, OSError): return False
    informe('== de tu disco de Crazy Taxi (tools/crazytaxi_lee.py): el taxi con Axel y ALL I WANT')
    t = S + '_ct'
    for x in (S, t):
        if os.path.isdir(x): shutil.rmtree(x)
    try: ct.taxi(g, S, t)
    except ct.Fallo as e: raise SystemExit(str(e))
    finally: shutil.rmtree(t, ignore_errors=True)
    return True


def del_disco(g, S, informe):
    """(Rev 2.15.75) de tu GD-ROM de RetroCars (disc.gdi o la carpeta con sus ficheros) en S, solo lo que es de otros juegos o de
    terceros: el taxi, ALL I WANT, la vaina del disco de Racer y las canciones de TERCEROS que lleve"""
    if os.path.isdir(S): shutil.rmtree(S)
    os.makedirs(S)
    q = ['COCHE07.DAT', 'COCHE15.DAT', 'MUS67.ADP'] + VAINA + TERCEROS
    if os.path.isdir(g):
        for f in q:
            if os.path.isfile(os.path.join(g, f)): shutil.copyfile(os.path.join(g, f), os.path.join(S, f))
        for f in ('COCHES.DAT',):
            if os.path.isfile(os.path.join(g, f)): shutil.copyfile(os.path.join(g, f), os.path.join(S, f))
    else:
        pista, base, tam = pista_datos(g); extrae(pista, base, tam, S, informe, solo=q + ['COCHES.DAT'])
    if not os.path.isfile(os.path.join(S, 'MUS67.ADP')) or not os.path.isfile(os.path.join(S, 'COCHE07.DAT')):
        raise SystemExit('ese GD-ROM no lleva el taxi (COCHE07.DAT y MUS67.ADP, ALL I WANT): hace falta Crazy Taxi de Dreamcast (version americana) o un disco de RetroCars, no uno de la version clasica')
    import regenera
    c15 = os.path.join(S, 'COCHE15.DAT')
    if os.path.isfile(c15):                                         # (Mod 2.5.1..2.5.9: el taxi en COCHE15 y el F50 en la 7)
        if not regenera.iguales(c15, os.path.join(S, 'COCHE07.DAT')): shutil.copyfile(c15, os.path.join(S, 'COCHE07.DAT'))
        os.remove(c15)
    if not ficha_rc(S, 9):                                          # (de antes de la Rev 2.15.45: la ficha 9 era un Ferrari)
        for f in VAINA:
            if os.path.isfile(os.path.join(S, f)): os.remove(os.path.join(S, f))
    if os.path.isfile(os.path.join(S, 'COCHES.DAT')): os.remove(os.path.join(S, 'COCHES.DAT'))
    return sorted(os.listdir(S))


def vaina_iso(D, W, S, racer, informe):
    """COCHE09 en D: la de tu disco de Racer, la de tu GD-ROM de RetroCars o la de serie. True si lleva la del disco (rotulo y emblema)"""
    don = os.path.join(D, 'COCHE12.DAT')
    def serie(t):
        os.makedirs(t, exist_ok=True)
        with open(os.path.join(W, 'registro', 'vaina.txt'), 'w', encoding='utf-8', errors='replace') as log:
            r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'vaina_serie.py'), t, '--donante', don], stdout=log, stderr=subprocess.STDOUT)
        if r.returncode: raise SystemExit('fallo la vaina de serie (ver registro/vaina.txt)')
    if racer:
        informe('== vaina de carreras de tu disco de Star Wars Episode I Racer (tools/conv_vaina.py): %s' % racer)
        with open(os.path.join(W, 'registro', 'vaina.txt'), 'w', encoding='utf-8', errors='replace') as log:
            r = subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'conv_vaina.py'), racer, D, '--donante', don], stdout=log, stderr=subprocess.STDOUT)
        if r.returncode or not all(os.path.isfile(os.path.join(D, f)) for f in VAINA): raise SystemExit('fallo la vaina de tu disco de Racer (ver registro/vaina.txt)')
        return True
    t = os.path.join(W, 'vaina_serie'); serie(t)
    if S and all(os.path.isfile(os.path.join(S, f)) for f in VAINA):
        import regenera
        suya = regenera.iguales(os.path.join(S, VAINA[0]), os.path.join(t, VAINA[0]))
        for f in VAINA: shutil.copyfile(os.path.join(S, f), os.path.join(D, f))
        informe('== vaina de carreras: la de tu GD-ROM de RetroCars'); shutil.rmtree(t, ignore_errors=True); return not suya
    informe('== vaina de carreras de serie (sin tu disco de Star Wars Episode I Racer)')
    for f in VAINA: os.replace(os.path.join(t, f), os.path.join(D, f))
    shutil.rmtree(t, ignore_errors=True); return False


def desde_iso(D, W, car, iso, taxi, racer, op, informe):
    """(Rev 2.15.75, docs/RETROCARS.md "RetroCars desde la ISO de PS2") los datos de RetroCars en D desde tu ISO de PS2: lo propio, del
    paquete cifrado (tools/paquete_rc.py, con la clave de tu ISO); lo de los otros juegos, de tus discos; lo demas, tools/regenera.py
    como en la version clasica y al final tools/retrocars_iso.py. Se puede cortar y volver a lanzar: sigue donde iba"""
    import paquete_rc, regenera, retrocars_iso as ri
    B = os.path.join(W, 'base'); R = os.path.join(W, 'recursos')
    if os.path.isdir(B):                                            # (cortado despues de regenera.py: los de la ISO, a su sitio)
        for f in ri.BASE:
            if os.path.isfile(os.path.join(B, f)): os.replace(os.path.join(B, f), os.path.join(D, f))
        shutil.rmtree(B)
    cpus = os.cpu_count() or 2; jobs = int(op.get('jobs') or max(1, min(cpus, int(o2.ram_gb() // 1.5), 16)))
    informe('== lo propio de RetroCars: el paquete cifrado se abre con tu ISO (tools/paquete_rc.py)')
    try: propios = paquete_rc.abre(op.get('paquete') or PAQUETE, iso, D, R, W, informe, jobs)
    except paquete_rc.Fallo as e: raise SystemExit(str(e))
    S = os.path.join(W, 'disco')
    if crazy_taxi(taxi, S, informe): suyos = sorted(os.listdir(S))
    else:
        informe('== de tu GD-ROM de RetroCars: el taxi y ALL I WANT (Crazy Taxi): %s' % taxi)
        suyos = del_disco(taxi, S, informe)
    for f in suyos:
        if f not in VAINA: shutil.copyfile(os.path.join(S, f), os.path.join(D, f))
    vd = vaina_iso(D, W, S, racer, informe)
    can = op['canciones']
    hechas = ri.canciones(D, W, can, informe)
    if hechas: informe('  canciones tuyas: %s' % ', '.join('MUS%d' % k for k in hechas))
    logo = os.path.join(R, 'logo.png')
    informe('== datos desde la ISO (tools/regenera.py, %d pasos a la vez): unas horas; se puede cortar y volver a lanzar, sigue donde iba' % jobs)
    regenera.regenera(iso, D, W, jobs, informe=informe, extras=can, conserva=propios + ['COCHE07.DAT', 'MUS67.ADP'] + VAINA + TERCEROS,
                      sin=ISO_SIN, mipmaps=False, logo=logo)
    if os.path.isfile(os.path.join(D, 'REFLEJO.DAT')): os.remove(os.path.join(D, 'REFLEJO.DAT'))
    try: ri.monta(D, W, R, informe=informe, vaina_disco=vd)
    except ri.Fallo as e: raise SystemExit(str(e))
    espacio_gd(D, informe)
    for x in (R, S, os.path.join(W, 'donantes'), os.path.join(W, 'llaves')): shutil.rmtree(x, ignore_errors=True)   # (lo propio no se queda suelto)
    regenera.limpia(W)


def logo_paquete(iso, W, informe):
    """el logo de las vallas, del paquete cifrado, en el modo de siempre con la ISO; None (solo se quitan las vallas) si no se abre"""
    import paquete_rc
    try: fs = paquete_rc.contenido(PAQUETE, paquete_rc.llaves(iso, os.path.join(W, 'llaves')))[1]
    except paquete_rc.Fallo as e: informe('AVISO: %s (las vallas, sin tu logo)' % e); return None
    p = os.path.join(W, 'logo.png')
    with open(p, 'wb') as f: f.write(fs['logo.png'][1])
    return p


def main_iso(op, pos, informe):
    """el programa en el modo desde la ISO de PS2 (el de siempre, sobre un GD-ROM de RetroCars, si la primera ventana se cancela)"""
    iso = os.path.abspath(op['iso'])
    if not os.path.isfile(iso): raise SystemExit('no esta la ISO: %s' % iso)
    informe('RetroCars desde tu ISO de PS2: %s' % iso); o2.comprueba_iso(iso)
    if not os.path.isfile(op.get('paquete') or PAQUETE): raise SystemExit('falta programa/paquete/retrocars.orc: descomprime otra vez el programa entero')
    taxi = op.get('taxi') or (o2.pregunta('Ruta del .gdi de tu Crazy Taxi (o del disc.gdi de un RetroCars tuyo): ') if op.get('sin') else elige_gdi_taxi())
    taxi = os.path.abspath(taxi)
    if not os.path.exists(taxi): raise SystemExit('no esta el disco del taxi: %s' % taxi)
    racer = op.get('racer') or (None if op.get('sin') else elige_racer_opcional())
    if racer:
        racer = os.path.abspath(racer)
        if not os.path.exists(racer): raise SystemExit('no esta el disco de Star Wars Episode I Racer: %s' % racer)
    car = os.path.abspath(pos[0] if pos else (o2.pregunta('Carpeta de salida: ') if op.get('sin') else elige_carpeta()))
    if os.path.basename(car) != SUB: car = os.path.join(car, SUB)
    if os.path.normcase(taxi if os.path.isdir(taxi) else os.path.dirname(taxi)) == os.path.normcase(car): raise SystemExit('la carpeta de salida no puede ser la del GD-ROM del taxi')
    W = os.path.join(car, 'trabajo_iso'); D = os.path.join(W, 'datos')   # (aparte de trabajo/: los datos del otro modo no valen aqui)
    os.makedirs(os.path.join(W, 'registro'), exist_ok=True); os.makedirs(D, exist_ok=True)
    o2._log[0] = os.path.join(W, 'registro', 'programa.txt')
    informe('Carpeta: %s' % car); o2.comprueba_iso(iso)
    primero = op.get('bin') or os.path.join(AQUI, 'dc', '1ST_READ.BIN'); ip = op.get('ip') or os.path.join(AQUI, 'dc', 'IP.BIN')
    if os.path.isdir(os.path.join(AQUI, 'nativo')): os.environ.setdefault('OR2_NATIVO', os.path.join(AQUI, 'nativo'))
    os.environ.setdefault('OR2_CACHE', os.path.join(W, 'cache'))
    import preflight
    preflight.comprueba(iso, car, None, mod=True, necesita_gb=4, informe=informe, ficheros=(primero, ip, op.get('paquete') or PAQUETE))
    if op.get('solo_preflight'): informe('preflight correcto (--solo-preflight: no se convierte nada)'); return
    op['canciones'] = carpeta_canciones(car, op, informe)
    t0 = time.time()
    madrid_quita(D); desde_iso(D, W, car, iso, taxi, racer, op, informe); madrid_al_disco(D, W, informe)
    if op.get('solo_datos'): informe('LISTO (solo los datos) en %.0f s: %s' % (time.time() - t0, D)); return
    graba(car, primero, ip, D, t0, informe)


def coches_al_dia(D, informe):
    """(Rev 2.15.78) los coches propios de esta revision en un disco de RetroCars reciente (tools/paquete_rc.py pon_al_dia)"""
    import paquete_rc
    if not os.path.isfile(PAQUETE): return
    try: h = paquete_rc.pon_al_dia(PAQUETE, D, informe)
    except paquete_rc.Fallo as e: informe('AVISO: %s (se quedan los coches de tu disco)' % e); return
    informe('  coches de RetroCars: %s' % (('puestos al dia ' + ', '.join(x[:-4] for x in h)) if h else 'ya eran los de esta revision'))


MOTO = ['COCHE08.DAT', 'KSFX.DAT', 'KTURB.DAT']
CANCION = ['MUS84.ADP', 'MUS85.ADP']


def moto_al_disco(D, W, informe):
    """(Rev 2.15.79) BlostKira Bike en un disco de RetroCars de la 2.15.69 a la 2.15.78: su coche y sus sonidos (del paquete cifrado, con las llaves
    del propio disco), su sitio en ELEGIR COCHE y los records (tools/retrocars.py) y su tarjeta de OUTRUN2SP (tools/sp_tarjetas.py
    --anade-moto). Se hace aparte y solo si todo sale bien pasa al disco"""
    if not os.path.isfile(PAQUETE): return False
    if not ficha_rc(D, 14):
        informe('AVISO: BlostKira Bike necesita un disco de la Rev 2.15.69 o posterior (con Blost-movil), o el modo desde la ISO: no se anade'); return False
    import paquete_rc
    if ficha_rc(D, 8):
        try: paquete_rc.saca(PAQUETE, D, MOTO); informe('  BlostKira Bike: su modelo y sus sonidos, los de esta revision')
        except paquete_rc.Fallo as e: informe('AVISO: %s (se queda la moto de tu disco)' % e)
        return True
    informe('== BlostKira Bike: el octavo coche (tools/retrocars.py y tools/sp_tarjetas.py)')
    t = os.path.join(W, 'moto'); s = os.path.join(t, 's')
    if os.path.isdir(t): shutil.rmtree(t)
    os.makedirs(s)
    for f in os.listdir(D):
        if f in TABLA or f in [c[0] for c in paquete_rc.CERRADURAS] or (f.startswith('COCHE') and f != 'COCHES.DAT'): shutil.copyfile(os.path.join(D, f), os.path.join(t, f))
    try: paquete_rc.saca(PAQUETE, t, MOTO + ['logo.png'])          # (el logo: el de la tarjeta de la vaina, que se rehace con las demas)
    except paquete_rc.Fallo as e: informe('AVISO: %s (tu disco se queda sin la moto)' % e); shutil.rmtree(t); return False
    with open(os.path.join(W, 'registro', 'moto.txt'), 'w', encoding='utf-8', errors='replace') as log:
        def ej(*a):
            log.write('$ %s\n' % ' '.join(a)); log.flush()
            return not subprocess.run([sys.executable, os.path.join(o2.TOOLS, a[0])] + list(a[1:]), stdout=log, stderr=subprocess.STDOUT).returncode
        bien = ej('retrocars.py', t, s, '--vaina-disco', '--emblema', os.path.join(t, 'logo.png'), '--blostkira')
        if bien:
            for f in os.listdir(s): os.replace(os.path.join(s, f), os.path.join(t, f))
            bien = ej('sp_tarjetas.py', os.path.join(t, 'SPFE.DAT'), os.path.join(t, 'SPFE.DAT'), '--anade-moto', '--datos', t, '--menu', os.path.join(t, 'MENU.DAT'))
    if bien:
        for f in TABLA + MOTO: os.replace(os.path.join(t, f), os.path.join(D, f))
        informe('  en ELEGIR COCHE, OUTRUN2SP, los records y el Salon')
    else: informe('AVISO: no se pudo anadir (ver registro/moto.txt): tu disco se queda con los siete coches de antes')
    shutil.rmtree(t, ignore_errors=True); return bien


def cancion_al_disco(D, W, informe):
    """(Rev 2.15.79) KANEDABLOST, la cancion de BlostKira Bike (del autor, en el paquete cifrado), en un disco de RetroCars con la seccion de
    canciones de la 2.15.71 (siete tarjetas): su tarjeta en MENU.DAT (tools/menu_tema.py --sitio 20) y MUS84 / MUS85. Todo o nada"""
    if not os.path.isfile(PAQUETE): return False
    import menu_musica, menu_tema, paquete_rc, retrocars_iso
    m = os.path.join(D, 'MENU.DAT'); M = menu_musica.Dat(m); q = M.pan[M.p('MUSICA1')]
    puesta = q[11] == menu_tema.MARCA_20
    if q[10] != menu_tema.MARCA_19: return False              # (sin las otras tarjetas no hay donde ponerla)
    if puesta and all(os.path.isfile(os.path.join(D, f)) for f in CANCION): return True
    t = os.path.join(W, 'cancion')
    if os.path.isdir(t): shutil.rmtree(t)
    os.makedirs(t)
    for c in paquete_rc.CERRADURAS:
        if os.path.isfile(os.path.join(D, c[0])): shutil.copyfile(os.path.join(D, c[0]), os.path.join(t, c[0]))
    try: paquete_rc.saca(PAQUETE, t, CANCION + ['caratula20.png'])
    except paquete_rc.Fallo as e: informe('AVISO: %s (tu disco se queda sin KANEDABLOST)' % e); shutil.rmtree(t); return False
    bien = True
    if not puesta:
        with open(os.path.join(W, 'registro', 'cancion.txt'), 'w', encoding='utf-8', errors='replace') as log:
            bien = not subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'menu_tema.py'), m, t, '--sitio', '20', '--caratula', os.path.join(t, 'caratula20.png')],
                                      stdout=log, stderr=subprocess.STDOUT).returncode
    if bien:
        for f in CANCION + ([] if puesta else ['MENU.DAT']): os.replace(os.path.join(t, f), os.path.join(D, f))
        retrocars_iso.carrusel(m, D, informe)                 # (hecho desde la ISO: solo las canciones que haya)
        informe('== KANEDABLOST, la cancion de BlostKira Bike, en la seccion RETROCARS')
    else: informe('AVISO: no se pudo anadir KANEDABLOST (ver registro/cancion.txt): la seccion se queda como estaba')
    shutil.rmtree(t, ignore_errors=True); return bien


MADRID = ['SEG66.DAT', 'SEG67.DAT', 'BK900.DAT', 'BK901.DAT', 'COL66.DAT', 'MADCART.DAT', 'MADTAXI.DAT', 'CTAXI.DAT']   # y CURSO / TAPD
MADRID_ZDEF = ['FINE1.DAT', 'FINE5.DAT', 'FINE6.DAT', 'FINE9.DAT']   # comprimidos, sin perdida, para hacerle sitio


def madrid_quita(D):
    """(Rev 2.15.82) lo que dejo madrid_al_disco en unos datos cortados a medias: tools/regenera.py no lo entiende"""
    import zdef
    for f in MADRID:
        if os.path.isfile(os.path.join(D, f)): os.remove(os.path.join(D, f))
    for f in [os.path.join(D, x) for x in MADRID_ZDEF]:
        if not os.path.isfile(f): continue
        with open(f, 'rb') as q: b = q.read()
        if b[:4] == b'ZDEF':
            with open(f, 'wb') as q: q.write(zdef.expande(b))


def madrid_al_disco(D, W, informe):
    """(Rev 2.15.82) MADRID DREAM, la etapa propia (docs/MADRID_DREAM.md): tools/madrid.py la hace aqui, con las texturas de los datos
    de D, aparte (W/madrid), y solo si todo sale bien pasa al disco. Si ya esta la de esta revision, nada"""
    import madrid, zdef
    if madrid.version_de(D) == madrid.VERSION and all(os.path.isfile(os.path.join(D, f)) for f in MADRID): informe('  MADRID DREAM: ya es la de esta revision'); return True
    informe('== MADRID DREAM, de dia y de noche (tools/madrid.py): se calcula lo que se ve desde cada punto; unos minutos')
    t = os.path.join(W, 'madrid')
    if os.path.isdir(t): shutil.rmtree(t)
    os.makedirs(t); reg = os.path.join(W, 'registro', 'madrid.txt'); t0 = time.time()
    with open(reg, 'w', encoding='utf-8', errors='replace') as log:
        bien = not subprocess.run([sys.executable, os.path.join(o2.TOOLS, 'madrid.py'), D, t], stdout=log, stderr=subprocess.STDOUT).returncode
    hechos = MADRID + ['CURSO.DAT', 'TAPD.DAT']
    if bien and all(os.path.isfile(os.path.join(t, f)) for f in hechos):
        for f in hechos: os.replace(os.path.join(t, f), os.path.join(D, f))
        zdef.carpeta(D, [f for f in MADRID_ZDEF if os.path.isfile(os.path.join(D, f))], informe=lambda l: informe('  ' + l))
        informe('  en OUTRUN, CONTRARRELOJ y OUTRUN2SP (%.0f s)' % (time.time() - t0))
    else: bien = False; informe('AVISO: no se pudo hacer (ver registro/madrid.txt): tu disco se queda sin la etapa')
    shutil.rmtree(t, ignore_errors=True); return bien


def graba(car, primero, ip, D, t0, informe):
    import gdi
    informe('== GD-ROM en %s' % car)
    ultimo = [-1]
    def progreso(n, total):
        p = 100 * n // max(total, 1)
        if p >= ultimo[0] + 10: ultimo[0] = p; informe('  track03: %d %%' % p)
    import musica_frec
    # (Rev 2.15.79) con la moto y su cancion, los discos con todas las canciones se pasan unos 4,3 MB: solo si no cabe, y en este orden
    for apuro in (musica_frec.silencios, musica_frec.remaster, None):
        try: gdi.escribe(car, primero, ip, D, progreso=progreso, informe=informe); break
        except gdi.NoCabe as e:
            if apuro is None: raise
            informe('  %s' % str(e).split(';')[0]); apuro(D, informe); ultimo[0] = -1
    shutil.rmtree(D, ignore_errors=True)
    informe('')
    informe('LISTO en %.0f s: %s' % (time.time() - t0, os.path.join(car, 'disc.gdi')))
    informe('Abre disc.gdi con Flycast, o copia disc.gdi y las tres pistas (track01.iso, track02.raw, track03.iso)')
    informe('a una carpeta de la tarjeta SD del GDEMU.')


def main():
    consola()
    a = sys.argv[1:]; op = {}; pos = []; k = 0
    while k < len(a):
        if a[k] in ('--iso', '--bin', '--ip', '--jobs', '--extras', '--racer', '--vaina-audio', '--vaina-silbidos', '--spfe-original', '--logo', '--musica-rc', '--taxi', '--canciones', '--paquete'): op[a[k][2:]] = a[k + 1]; k += 2
        elif a[k] == '--sin-iso': op['sin_iso'] = True; k += 1
        elif a[k] == '--solo-datos': op['solo_datos'] = True; k += 1
        elif a[k] == '--sin-dialogos': op['sin'] = True; k += 1
        elif a[k] == '--solo-preflight': op['solo_preflight'] = True; k += 1
        elif a[k] == '--voltea-taxi-sp': op['voltea-taxi-sp'] = True; k += 1   # (Rev 2.15.60)
        else: pos.append(a[k]); k += 1
    informe = o2.informe
    informe('Outrun RetroCars para Dreamcast (orc2cdc)')
    informe('')
    if pos and pos[0].lower().endswith('.iso'): op.setdefault('iso', pos.pop(0))   # (la ISO arrastrada encima de OR_RetroCars.bat)
    if not pos and not op.get('iso') and not op.get('sin') and not op.get('sin_iso'):   # (Rev 2.15.75) doble clic: primero, la ISO de PS2
        op['iso'] = elige_iso_retrocars()
    if op.get('taxi') or (op.get('iso') and not (pos and (pos[0].lower().endswith('.gdi') or os.path.isfile(os.path.join(pos[0], 'CURSO.DAT'))))):
        return main_iso(op, pos, informe)
    if not pos: op['sin_iso'] = not op.get('iso')
    g = pos[0] if pos else (o2.pregunta('Ruta de tu disc.gdi con el taxi: ') if op.get('sin') else elige_gdi())
    g = os.path.abspath(g)
    carpeta_gd = os.path.isdir(g)                       # (pruebas: una carpeta con los ficheros del GD-ROM en vez del disc.gdi)
    if not carpeta_gd and not os.path.isfile(g): raise SystemExit('no esta el GD-ROM: %s' % g)
    if carpeta_gd: informe('Ficheros del GD-ROM: %s' % g)
    else:
        pista, base, tam = pista_datos(g)
        informe('GD-ROM: %s (%s, sectores de %d)' % (g, os.path.basename(pista), tam))
    if carpeta_gd: hecho = al_dia(g)
    else:                                               # (Rev 2.15.62: antes de pedir la ISO y el disco de Racer, por si no hacen falta)
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            extrae(pista, base, tam, t, lambda *x: None, solo=('COCHES.DAT', 'COCHE09.DAT', 'COCHE13.DAT')); hecho = al_dia(t)
    if hecho:
        informe('Tu disco ya es de la Rev 2.15.62 o posterior: tus sonidos y musica se quedan como estan. Se cambian el')
        informe('programa de la Dreamcast, los coches propios de RetroCars y los nombres de las fichas de OUTRUN2SP. No hacen falta la ISO de PS2 ni el disco de Racer.')
        sobra = [x for x in ('iso', 'extras', 'racer', 'vaina-audio', 'vaina-silbidos', 'spfe-original', 'logo', 'musica-rc', 'voltea-taxi-sp') if op.pop(x, None)]
        if sobra: informe('AVISO: con este disco no se usan: %s' % ', '.join('--' + x for x in sobra))
        op['sin_iso'] = True
    iso = None
    if not op.get('sin_iso'):
        iso = op.get('iso') or (None if op.get('sin') else elige_iso_opcional())
    if iso:
        iso = os.path.abspath(iso)
        if not os.path.isfile(iso): raise SystemExit('no esta la ISO: %s' % iso)
        o2.comprueba_iso(iso); informe('ISO de PS2 (para los datos nuevos): %s' % iso)
    elif not hecho:
        informe('AVISO: sin ISO de PS2 no se hacen los datos nuevos (campeonatos de COAST 2 COAST, INFARTO, recorridos de')
        informe('OUTRUN2SP, mipmaps, el agua de las ruedas): se quedan los ficheros de tu disco tal cual')
    racer = op.get('racer') or (None if op.get('sin') or hecho else elige_racer_opcional())   # (Rev 2.15.45) la vaina de tu disco
    if racer:
        racer = os.path.abspath(racer)
        if not os.path.exists(racer): raise SystemExit('no esta el disco de Star Wars Episode I Racer: %s' % racer)
        informe('Disco de Star Wars Episode I Racer (la vaina de carreras): %s' % racer)
    elif not hecho: informe('Sin disco de Star Wars Episode I Racer: la vaina de tu disco o, si no la tiene, la de serie')
    car = pos[1] if len(pos) > 1 else (o2.pregunta('Carpeta de salida: ') if op.get('sin') else elige_carpeta())
    car = os.path.abspath(car)
    if os.path.basename(car) != SUB: car = os.path.join(car, SUB)
    if os.path.normcase(os.path.abspath(g if carpeta_gd else os.path.dirname(g))) == os.path.normcase(car): raise SystemExit('la carpeta de salida no puede ser la del GD-ROM de entrada')
    W = os.path.join(car, 'trabajo'); D = os.path.join(W, 'datos')
    os.makedirs(os.path.join(W, 'registro'), exist_ok=True)
    o2._log[0] = os.path.join(W, 'registro', 'programa.txt')
    informe('Carpeta: %s' % car)
    if iso: o2.comprueba_iso(iso)                           # (ya con el registro: BOOT2 / VER / VMODE en programa.txt)
    primero = op.get('bin') or os.path.join(AQUI, 'dc', '1ST_READ.BIN')
    ip = op.get('ip') or os.path.join(AQUI, 'dc', 'IP.BIN')
    logo = o2.logo_usuario()                                # (Rev 2.15.7: el logo de las vallas de AMD, programa/logo/)
    if iso and not logo and os.path.isfile(PAQUETE): logo = logo_paquete(iso, W, informe)   # (Rev 2.15.75: va en el paquete cifrado)
    if os.path.isdir(os.path.join(AQUI, 'nativo')): os.environ.setdefault('OR2_NATIVO', os.path.join(AQUI, 'nativo'))
    import preflight                                        # (Mod 2.15.14: segundos, antes de las horas)
    if os.path.isdir(D): shutil.rmtree(D)                   # (los datos se rehacen siempre desde el GD-ROM: no cuentan)
    preflight.comprueba(iso, car, logo, mod=True, necesita_gb=3 if iso else 2.2, informe=informe, ficheros=(primero, ip))
    if op.get('solo_preflight'): informe('preflight correcto (--solo-preflight: no se convierte nada)'); return
    os.makedirs(D)
    informe('Logo de las vallas de AMD: %s' % (logo or 'ninguno (solo se quitan las vallas)'))
    t0 = time.time()
    informe('== ficheros de tu GD-ROM')
    if carpeta_gd:                                      # (copias: los pasos cambian ficheros en su sitio)
        for f in sorted(os.listdir(g)):
            if os.path.isfile(os.path.join(g, f)) and f.upper() not in NO_COPIA: shutil.copyfile(os.path.join(g, f), os.path.join(D, f))
        informe('  %d ficheros' % len(os.listdir(D)))
    else: extrae(pista, base, tam, D, informe)
    for x in ('CURSO.DAT', 'COCHE07.DAT', 'EFECTOS.DAT'):
        if not os.path.isfile(os.path.join(D, x)): raise SystemExit('el GD-ROM no es de OutRun para Dreamcast (falta %s)' % x)
    falta = [x for x in RETROCARS if not os.path.isfile(os.path.join(D, x))]
    if falta:                                                       # (winfix: antes salia un disco que no arrancaba bien)
        raise SystemExit('tu GD-ROM no es de Outrun RetroCars de la Rev 2.15.31 o posterior (le falta %s: el DeLorean, el '
                         'Ecto-1 y el Pontiac Firebird no salen de la ISO). Parte de un GD-ROM de RetroCars' % ', '.join(falta))
    if hecho:
        informe('== datos: los %d ficheros de tu disco' % len(os.listdir(D))); fichas_sp(D, W, informe); turbo_furgoneta(D, W, informe); coches_al_dia(D, informe); moto_al_disco(D, W, informe); cancion_al_disco(D, W, informe)
    else: convierte(D, W, car, iso, racer, logo, op, informe)
    madrid_al_disco(D, W, informe)
    if op.get('solo_datos'):
        informe('LISTO (solo los datos) en %.0f s: %s' % (time.time() - t0, D)); return
    graba(car, primero, ip, D, t0, informe)

if __name__ == '__main__':
    try: main()
    except KeyboardInterrupt: raise SystemExit('cortado')
    except PermissionError as e:                            # (winfix: en Windows, un fichero abierto por otro programa)
        o2.informe('\nERROR: no se puede escribir o reemplazar %s (%s). Si lo tiene abierto otro programa (Flycast, el '
                   'explorador, un antivirus, otra copia de este programa), cierralo y vuelve a lanzarlo: sigue donde se '
                   'quedo.' % (e.filename or '', e.strerror or e)); sys.exit(1)
    except SystemExit as e:                                 # (Mod 2.15.14: el error tambien en programa.txt)
        if e.code not in (None, 0):
            o2.informe('\nERROR: %s' % e.code if isinstance(e.code, str) else '\nERROR (%s)' % e.code); sys.exit(1)
    except Exception:
        import traceback
        o2.informe('\nERROR inesperado:\n' + traceback.format_exc()); sys.exit(1)
