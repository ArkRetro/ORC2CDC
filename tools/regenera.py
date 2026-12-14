#!/usr/bin/env python3
"""regenera.py <iso> <datos/> [trabajo/] [--jobs N] [--gdi salida/ --bin 1ST_READ.BIN --ip IP.BIN]: rehace desde tu ISO
(OutRun 2006 C2C, PS2 PAL SLES-53998 v1.02) la carpeta de datos entera de la demo con los conversores del
repositorio, como hacia tools/regenera_datos.sh (que ahora solo llama a este), en Python para que funcione igual en
Linux y en Windows (el programa de windows/): mismos pasos, mismas salidas.
 - Idempotente: lo que ya esta en datos/ (o en trabajo/) no se rehace; si se corta, se vuelve a llamar y sigue.
 - En paralelo: --jobs pasos a la vez (por defecto JOBS o 4), cada uno un proceso de Python con un hilo (los dos
   largos que no se reparten, con dos); los registros de cada paso en trabajo/registro/<paso>.txt.
 - trabajo/ (por defecto /dev/shm/or2_regenera en Linux, si no datos/../trabajo): intermedios (uniones sueltas,
   ~350 MB) y registros. --limpia: al acabar bien, borra los intermedios de trabajo/ (no los registros).
 - --gdi: despues, el GD-ROM (disc.gdi y las tres pistas) en esa carpeta con tools/gdi.py (sin herramientas externas).
Lo que sale del disco no va al repositorio. Tiempo: unas horas en 4 nucleos (la visibilidad PVS de cada etapa y union
es lo que mas tarda). Sale con error si falla cualquier paso.
Las partes en C (tools/c: musica, pvs, visible) y ffmpeg: tools/nativo.py (en Windows, ya compiladas: OR2_NATIVO).
 - Paso OPCIONAL (--extras DIR; por defecto la carpeta extras/ al lado de datos/): si alli estan
   splash_wave_remaster.mp3 y supneo.jpg (los de tu disco no: los pones tu), tools/menu_musica.py anade al selector
   de musica la tarjeta SPLASH WAVE REMASTER (MENU.DAT parcheado, MUS70.ADP y MUS71.ADP) y tools/fsp_musica.py la fila
   de mas en "Elige la musica" de OUTRUN2SP (SPFE.DAT parcheado). Sin ellos no hace nada.
 - --logo logo.png (Rev 3.9.7): el logo del usuario en las vallas de AMD (tools/vallas.py; sin el, solo se quitan las
   vallas de Vodafone, Shell, Bridgestone y Olympus). El logo es del usuario: no va en el repositorio."""
import struct, glob, os, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
ARBOLES = '1,' + ','.join(str(i) for i in range(100, 194))       # OUTRUN2SP y los cursos de Races.bin (100 + registro)
# CURSO.DAT lleva ademas el arbol 302, el campeonato de Holly de COAST 2 COAST (Req_Course_MIX_PS2, conv_union.ARBOLES_REQ),
# con sus 11 uniones nuevas BK498..508 (conv_union.BK_REQ) al final de UNIONES.PAK (pak_union.AL_FINAL)
ARBOLES_CURSO = ARBOLES + ',302'
# CONTRARRELOJ (tableros de cursos, conv_union.arbol_ta): los arboles 200 + codigo (0..0x53) en CURSOTA.DAT y sus
# uniones nuevas (BK262.. en UNIONESTA.PAK; las de los arboles de arriba conservan su numero)
# y (revision 44) los cursos seguidos del OUTRUN de la consola (tablero 0x24, juegos 2 / 3: csc_data_2_ren_course y
# csc_data_cvt_ren_course, conv_union.ARBOLES_REN): los arboles 290 / 291 en CURSOTA.DAT y sus 28 uniones (BK470..497,
# los carteles con los dos destinos iguales) en UNIONESR.PAK, aparte para no cambiar UNIONESTA.PAK
ARBOLES_TA = ARBOLES + ',' + ','.join(str(200 + c) for c in range(0x54)) + ',290,291'
UNIONES_TA = ['UNIONESTA.PAK', 'CURSOTA.DAT']
UNIONES_REN = ['UNIONESR.PAK']
BK_REN = 470                                                     # la primera union de los arboles 290 / 291
NBK = 509                                                        # descriptores BK0..508: 262 + 11 (BK498..508) de UNIONES.PAK, 208 de UNIONESTA.PAK y 28 de UNIONESR.PAK
# temas, resultados de OUTRUN2SP (28), menu, avances y metas (sin la 64: no la usa la meta)
MUSICA = list(range(0, 29)) + [30] + list(range(33, 61)) + [61, 62, 63, 65, 66]
PARTES = 4                                                       # conv_union.py --parte=k/n (al menos; o --jobs)
SP = ['CARGASP%d.DAT' % k for k in range(4)] + ['GOVSP.DAT', 'SPFE.DAT', 'RUTASP.DAT', 'RANKSP.DAT', 'NOMTX.DAT'] + \
     ['NOM5%s.DAT' % x for x in 'ABCDE']                       # (los de conv_sp.py)
FINAL = ['FINAL.DAT', 'FINPROP.DAT', 'STAFF.DAT'] + ['FINE%d.DAT' % k for k in range(10)] + \
        ['FINSKY%d.DAT' % k for k in range(5, 10)] + ['FINCHR%02X.DAT' % g for g in (0xb, 0xd, 0xe, 0xf, 0x11, 0x2a, 0x2c, 0x2d, 0x2e, 0x37)]   # (conv_final.py)
UNIONES = ['UNIONES.PAK', 'CURSO.DAT', 'COLLR.DAT', 'COLBK.DAT', 'BKD.DAT', 'SOL.DAT']
# los demas ficheros con numero que salen de la ISO PAL v1.02 (para la comprobacion final; auditoria de la revision 42
# contra la carpeta de datos completa): TRAF0..8 (conv_trafico.MODELOS, 9 modelos), BOnn de los conjuntos de objetos
# usados (conv_bo.py), COLBKkk de las uniones del modo OutRun con colision propia (conv_coli.py via conv_union.py)
TRAF = ['TRAF%d.DAT' % n for n in range(9)]
BO = ['BO%02d.DAT' % c for c in range(14)]   # (filas 1 y 6 de 0x35a738: OutRun y misiones de C2C, conv_bo.py)
COLBK = ['COLBK%02d.DAT' % k for k in (10, 11, 12, 13, 14, 25, 26, 27, 28, 29)]
FIN = ['FIN.DAT', 'GOVER.DAT', 'FINC2C.DAT', 'GOALT.DAT']       # (conv_fin.py; FINC2C: el modo 35 de una mision de C2C; GOALT: la tabla de la meta)
INFARTO = ['INFARTO.DAT', 'INFARTOP.DAT', 'INFARTOX.DAT', 'CHRH.DAT', 'HAOSO.DAT', 'HAOBJ.DAT', 'HAHUD.DAT', 'VOCESH.DAT', 'VOCESHC.DAT']
# (y los HAMpqq.DAT, los carriles pintados de las misiones de los tipos 8 / 23: su numero sale del ELF, conv_infarto.metas)
C2CHUD = ['C2CHUD.DAT', 'C2CH1.DAT', 'C2CH23.DAT', 'C2CH6.DAT']   # (conv_hud.py --c2c: el HUD y lo de cada tipo, aparte)
CAMP = ['CAMP.DAT', 'CAMPHUD.DAT', 'CAMPOBJ.DAT', 'VOCESM.DAT', 'MJHUD.DAT']   # (conv_camp.py; MJHUD: los minijuegos, c2c16)
BK_REQ = 498                                                     # la primera del arbol 302 (conv_union.BK_REQ)
BK_ULTIMA = 'BK508.DAT'                                          # la ultima de UNIONES.PAK (el arbol 302, AL_FINAL de pak_union.py)
# Rev 2.9.9.d (agente win): la revision de los datos (trabajo/revision.txt al acabar bien). Con datos de antes (sin la
# marca, o los de un GD-ROM: windows/outrun_taxi.py) se rehacen los pasos cuyos ficheros cambiaron sin que se note en
# su contenido (minutos); las uniones (BK_ULTIMA) y los mipmaps (remipado) se miran en los propios ficheros
# Rev 3.4 (agente win2): CAMP.DAT / VOCESM / MJHUD de c2c8..c2c10 (conv_camp.py) y la ganancia nueva de SPLASH WAVE
# REMASTER (menu_musica.py, c2c10: con datos de antes el paso de extras se repite)
REVISION = '3.4'
CAMBIADOS = ['sp', 'mision', 'rivales', 'c2chud', 'camp', 'infarto']   # (RUTASP, MISION, RCnn, C2CHUD, CAMP*, HAHUD / VOCESH)
# segundos aproximados de cada paso en un nucleo (para el porcentaje y el tiempo que queda; medidos en Linux)
PESO = {'union': 4500, 'unionta': 3000, 'unionren': 600, 'curso': 650, 'seg': 450, 'video_ts': 150, 'video_attr': 450, 'mus': 20, 'coche': 15,
        'menu': 40, 'trafico': 30, 'camiones': 25}
PESO_FIN = 300                                                   # empaquetado, revq y comprobacion (al final)

def peso(n):
    for k in sorted(PESO, key=len, reverse=True):
        if n.startswith(k): return PESO[k]
    return 5

# ---------------------------------------------------------------- utilidades
def py(*a): return [sys.executable, '-u'] + [str(x) for x in a]

def voces_163(D):
    """Rev 2.9.3: VOCES.DAT con la voz 0x163 (la respuesta a la bocina, de HC.PAK); los de antes se rehacen"""
    try:
        d = lee(os.path.join(D, 'VOCES.DAT')); n, om = struct.unpack_from('<2I', d, 4)
        return any(struct.unpack_from('<H', d, om + 20 * k)[0] == 0x163 for k in range(n))
    except (OSError, struct.error): return False

def tiene(D, f, marca):
    """Rev 2.9.4: el fichero f de D lleva la marca (los de antes se rehacen: GOALT.DAT sin T_MEJOR, TABLERO.DAT sin LST1)"""
    try: return marca in lee(os.path.join(D, f))
    except OSError: return False

def coches_rebajados(D):
    """Rev 2.9.6: COCHE00.DAT (el 360 Spider) sin la 512x256 del salpicadero = convertido con --rebaja; los de antes se
    rehacen (el unico coche con una textura de ese tamano es ese)"""
    try:
        b = lee(os.path.join(D, 'COCHE00.DAT'))
        if b[:4] != b'ORD7': return True
        import pvs
        d = pvs.lee(os.path.join(D, 'COCHE00.DAT'))
        return not any(struct.unpack_from('<2I', d['texs'], 24 * i) == (512, 256) for i in range(len(d['texs']) // 24))
    except Exception: return True

def coches_visibles(D):
    """Rev 2.9.7: los coches ligeros de la carrera (COCHEnnL.DAT de conv_coche.py --visible, C2: el 360 Spider con unos
    8900 vertices en el fichero; el completo COCHEnn.DAT, 12307): sin ellos (datos de antes) se rehacen los coches"""
    try:
        with open(os.path.join(D, 'COCHE00L.DAT'), 'rb') as f: b = f.read(12)
        return b[:4] == b'ORD7' and struct.unpack_from('<I', b, 8)[0] < 10500
    except (OSError, struct.error): return False

def cielo_liso(D, f):
    """Rev 2.9.9.c: el ORD7 f de D (suelto o descriptor PAKD de SEGS.PAK / UNIONES.PAK) tiene en el cielo (lista 3) alguna
    malla con textura y todas las UV a 0: es de antes del arreglo de ps2/vif.py (tiras con las UV en varios UNPACK: la
    cupula del fundido del cielo salia a franjas de un color en los cambios de etapa). None si no se puede leer"""
    try:
        import numpy as np, pak_union
        b = lee(os.path.join(D, f))
        if b[:4] == b'PAKD':
            b = pak_union.recompone(b, lee(os.path.join(D, b[20:36].rstrip(b'\0').decode())))
        if b[:4] != b'ORD7': return None
        h = struct.unpack_from('<13I', b, 4); nm, nv, nt = h[0], h[1], h[4]; c0, c1 = h[8], h[9]
        M = np.frombuffer(b, np.dtype([('c', '<f4', 4), ('v0', '<u4'), ('n', '<u4'), ('t', '<i4'), ('nodo', '<i4')]), nm, 56 + 24 * nt)
        V = np.frombuffer(b, '<f4', nv * 6, 56 + 24 * nt + 32 * nm).reshape(nv, 6)
        return any(m['t'] >= 0 and m['n'] >= 3 and not V[m['v0']:m['v0'] + m['n'], 3:5].any() for m in M[c0:c1])
    except Exception: return None

def cielos_viejos(D):
    """Rev 2.9.9.c: (etapas, uniones) de D hechas con el conversor de antes: cielo_liso en la etapa y en la union de PALM,
    cuya cupula del fundido era la que salia a franjas"""
    return cielo_liso(D, 'SEG00.DAT') is True, cielo_liso(D, 'BK00.DAT') is True

def quita_viejos(D, W, segs, uniones, informe=print):
    """quita de D y de trabajo/ las etapas o las uniones viejas para que sus pasos vuelvan a la lista (horas: la PVS)"""
    n = 0
    if segs:
        informe('AVISO: las etapas (SEGnn.DAT) son de antes del arreglo de las UV del cielo (franjas en los cambios de etapa): se rehacen')
        for f in glob.glob(os.path.join(D, 'SEG[0-9]*.DAT')) + [os.path.join(D, x) for x in ('SEGS.PAK', 'VISO.DAT', 'REPSEC.DAT')]:
            if os.path.isfile(f): os.remove(f); n += 1
    if uniones:
        informe('AVISO: las uniones (BKnn.DAT) son de antes del arreglo de las UV del cielo (franjas en los cambios de etapa): se rehacen')
        fs = glob.glob(os.path.join(D, 'BK[0-9]*.DAT')) + [os.path.join(D, x) for x in ('UNIONES.PAK', 'UNIONESTA.PAK', 'UNIONESR.PAK')]
        for d in ('u', 'u0', 'uta', 'uren'): fs += glob.glob(os.path.join(W, d, 'BK[0-9]*.DAT')) + [os.path.join(W, d, '.hecho')]
        for f in fs:
            if os.path.isfile(f): os.remove(f); n += 1
    return n

def remipado(D, f):
    """el ORD7 f de D (suelto o descriptor) ya pasado por tools/remip.py: alguna textura con el D adjust (bits 24-27 del
    formato) que solo pone remip.py (las rectangulares estiradas); SEG00 y BK00 llevan varias. None si no se puede leer"""
    try:
        import remip
        b = remip.lee(os.path.join(D, f)); n = struct.unpack_from('<13I', b, 4)[4]
        return any(struct.unpack_from('<6I', b, 56 + 24 * i)[2] >> 24 & 15 for i in range(n))
    except Exception: return None

def recupera_uniones(D, W, informe=print):
    """Rev 2.9.9.d: datos de antes con UNIONES.PAK pero sin las uniones nuevas (BK_ULTIMA: el arbol 302): las de antes,
    recompuestas de sus descriptores, a trabajo/u0 (BK00..14, con BKD, SOL y las COLBK: el paso curso ya hecho) y
    trabajo/u (BK15.., COLLR y COLBK), para que conv_union.py solo haga las que faltan (las ya hechas se quedan) y
    pak_union.py las reempaquete todas. Solo si no han pasado por el remip (si lo hubieran hecho, se rehacen todas)"""
    import pak_union, mmap
    if not os.path.isfile(os.path.join(D, 'UNIONES.PAK')) or remipado(D, 'BK00.DAT') is not False: return 0
    if not all(os.path.isfile(os.path.join(D, f)) for f in ('BKD.DAT', 'SOL.DAT', 'COLLR.DAT')): return 0
    u0, u = os.path.join(W, 'u0'), os.path.join(W, 'u'); os.makedirs(u0, exist_ok=True); os.makedirs(u, exist_ok=True)
    n = 0
    with open(os.path.join(D, 'UNIONES.PAK'), 'rb') as fp:
        P = mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ)
        for f in sorted(os.listdir(D)):
            if not (f.startswith('BK') and f[2:-4].isdigit() and f.endswith('.DAT')): continue
            b = lee(os.path.join(D, f))
            if b[:4] != b'PAKD' or b[20:36].rstrip(b'\0') != b'UNIONES.PAK': continue
            dst = os.path.join(u0 if int(f[2:-4]) < 15 else u, f)
            if not os.path.isfile(dst):
                with open(dst + '.tmp', 'wb') as o: o.write(pak_union.recompone(b, P))
                os.replace(dst + '.tmp', dst); n += 1
        P.close()
    for f in os.listdir(D):
        if f.startswith('COLBK') or f == 'COLLR.DAT':
            for d in (u0, u): shutil.copy2(os.path.join(D, f), d)
    for f in ('BKD.DAT', 'SOL.DAT'): shutil.copy2(os.path.join(D, f), u0)
    open(os.path.join(u0, '.hecho'), 'w').close()
    informe('AVISO: las uniones son de antes del arbol 302 (sin %s): %d de antes recuperadas de UNIONES.PAK, se hacen solo las nuevas' % (BK_ULTIMA, n))
    return n

def descriptores_rotos(D, informe=print):
    """Rev 3.4: quita de D los BKnn.DAT descriptores PAKD que no caben en su paquete (el Mod de antes: BK498..508 con
    los del UNIONES.PAK de la clasica, docs/PARIDAD.md "Cielos de las uniones"); sin ellos, sus uniones se rehacen"""
    rotos = []; tam = {}
    for f in sorted(os.listdir(D)):
        if not (f.startswith('BK') and f[2:-4].isdigit() and f.endswith('.DAT')): continue
        with open(os.path.join(D, f), 'rb') as h: b = h.read(36)
        if b[:4] != b'PAKD' or len(b) < 36: continue
        n = b[20:36].rstrip(b'\0').decode('latin1')
        if n not in tam: tam[n] = os.path.getsize(os.path.join(D, n)) if os.path.isfile(os.path.join(D, n)) else -1
        nops = struct.unpack_from('<I', b, 8)[0]
        with open(os.path.join(D, f), 'rb') as h: d = h.read()
        fin = max([struct.unpack_from('<2I', d, 36 + 12 * k)[0] + struct.unpack_from('<2I', d, 36 + 12 * k)[1] for k in range(nops)] or [0])
        if tam[n] < 0 or fin > tam[n] or len(d) < 36 + 12 * nops: rotos.append(f)
    for f in rotos: os.remove(os.path.join(D, f))
    if rotos: informe('AVISO: %d uniones con descriptores que no caben en su paquete (%s): se rehacen' % (len(rotos), ' '.join(rotos)))
    return rotos

def hay(D, *fs): return all(os.path.isfile(os.path.join(D, f)) and os.path.getsize(os.path.join(D, f)) > 0 for f in fs)

CONSERVA = set()                                                 # (regenera(conserva=...): los ficheros propios de D que no se cambian)

def mueve(D, *rutas):
    """a datos/ (solo cuando el paso ha acabado bien); con patrones. Los de CONSERVA que ya estan en D se quedan (el
    Mod: windows/outrun_taxi.py, los que no salen de la ISO)"""
    for r in rutas:
        fs = sorted(glob.glob(r)) if any(c in r for c in '*?[') else [r]
        if not fs: raise RuntimeError('no se ha hecho %s' % r)
        for f in fs:
            if os.path.basename(f) in CONSERVA and os.path.isfile(os.path.join(D, os.path.basename(f))): os.remove(f)
            else: os.replace(f, os.path.join(D, os.path.basename(f)))

def enlaza(src, dst):
    if os.path.exists(dst): os.remove(dst)
    try: os.link(src, dst)
    except OSError: shutil.copy2(src, dst)

def borra(d):
    if os.path.isdir(d): shutil.rmtree(d)

def hms(s):
    s = int(s); return '%d:%02d:%02d' % (s // 3600, s // 60 % 60, s % 60)

class Fallo(Exception): pass

class Contexto:
    def __init__(self, iso, D, W, jobs):
        self.iso, self.D, self.W, self.jobs = iso, D, W, jobs
        self.env = dict(os.environ)
        # un hilo por paso: numpy / scipy (OMP, OpenBLAS, MKL) y os.cpu_count() de Python 3.13 (hilos de pvs.py, Pool
        # de conv_video.py)
        self.env.update(OR2_ISO=iso, TOOLS=TOOLS, PYTHONDONTWRITEBYTECODE='1', OMP_NUM_THREADS='1',
                        OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', PYTHON_CPU_COUNT='1', PYTHONIOENCODING='utf-8', PYTHONUTF8='1',
                        PYTHONHASHSEED='0')               # (conv_sp.py recorre conjuntos de cadenas: sin esto cambia
                                                          # de una vez a otra; con 0, los mismos bytes en Linux y Windows)
        self.env.setdefault('OR2_CACHE', os.path.join(W, 'cache'))

    def ejecuta(self, cmd, log, env=None):
        log.write('$ %s\n' % ' '.join(cmd)); log.flush()
        r = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env or self.env, cwd=self.W)
        if r.returncode: raise Fallo('%s: salida %d' % (os.path.basename(cmd[2]) if len(cmd) > 2 else cmd[0], r.returncode))

    def saca(self, cmd):
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=self.env, cwd=self.W)
        if r.returncode: raise Fallo('%s\n%s' % (' '.join(cmd), r.stdout + r.stderr))
        return r.stdout

# ---------------------------------------------------------------- un paso
def paso(C, n, log):
    D, W, ISO = C.D, C.W, C.iso
    t = os.path.join(W, 'tmp', n); borra(t); os.makedirs(t)
    env = dict(C.env)
    if n == 'curso' or n.startswith('video_'): env['PYTHON_CPU_COUNT'] = '2'   # (los dos pasos largos que no se reparten)
    ej = lambda *a: C.ejecuta(py(*a), log, env)
    T = lambda x: os.path.join(TOOLS, x)
    tj = lambda *x: os.path.join(t, *x)
    prev = lambda x: os.path.join(W, 'previas', x)
    if n.startswith('unionta'):                          # los de la Contrarreloj (CURSOTA.DAT, BK262..469); antes que 'union'
        ej(T('conv_union.py'), ISO, os.path.join(W, 'uta'), '--arboles=' + ARBOLES_TA, '--bk-desde=262', '--bk-hasta=%d' % BK_REN,
           '--curso=CURSOTA.DAT', '--parte=%s/%d' % (n[7:], C.partes))
    elif n.startswith('unionren'):                       # los cursos seguidos del OUTRUN (BK470..497 y CURSOTA.DAT)
        ej(T('conv_union.py'), ISO, os.path.join(W, 'uren'), '--arboles=' + ARBOLES_TA, '--bk-desde=%d' % BK_REN, '--curso=CURSOTA.DAT',
           '--parte=%s/%d' % (n[8:], C.partes))
    elif n.startswith('union'):
        ej(T('conv_union.py'), ISO, os.path.join(W, 'u'), '--arboles=' + ARBOLES_CURSO, '--parte=%s/%d' % (n[5:], C.partes))
    elif n == 'curso':                                   # BK00..14, BKD, SOL, COLBK*, CURSO del modo
        ej(T('conv_union.py'), ISO, t, '--sin-tramos')
        u0 = os.path.join(W, 'u0'); os.makedirs(u0, exist_ok=True)
        for f in os.listdir(t): os.replace(tj(f), os.path.join(u0, f))
        open(os.path.join(u0, '.hecho'), 'w').close()
    elif n.startswith('seg'):
        ej(T('regenera.py'), '--interno', 'seg', ISO, t, n[3:]); mueve(D, tj('SEG*.DAT'), tj('COL*.DAT'))
    elif n.startswith('mus'):
        k = n[3:]
        ej(T('regenera.py'), '--interno', 'mus', ISO, tj('in.ps2'), k)
        C.ejecuta([C.musica, tj('in.ps2'), tj('MUS%s.ADP' % k), '-', '0', '0x2000'], log, env)
        mueve(D, tj('MUS%s.ADP' % k))
    elif n.startswith('video_'):
        ej(T('conv_video.py'), ISO, t, '--hz', '50', '--solo', n[6:]); mueve(D, tj('*.VQV'))
    elif n == 'sonido':
        ej(T('conv_sonido.py'), ISO, t, '--idioma', 'SPANISH'); mueve(D, tj('SFX.DAT'), tj('VOCES.DAT'), tj('VOCESC.DAT'))
    elif n == 'menu': ej(T('conv_menu.py'), ISO, t, prev('menu')); mueve(D, tj('MENU.DAT'))
    elif n == 'hud': ej(T('conv_hud.py'), ISO, t, prev('hud'), prev('hud')); mueve(D, tj('HUD.DAT'))
    elif n == 'vmu': ej(T('conv_vmu.py'), ISO, t, prev('vmu')); mueve(D, tj('VMU.DAT'))
    elif n == 'modov': ej(T('conv_modo_video.py'), ISO, t, prev('modov')); mueve(D, tj('MODOV.DAT'))
    elif n == 'efectos': ej(T('conv_efectos.py'), ISO, tj('EFECTOS.DAT')); mueve(D, tj('EFECTOS.DAT'))
    elif n == 'faros': ej(T('conv_faros.py'), ISO, tj('FAROS.DAT')); mueve(D, tj('FAROS.DAT'))   # luz de los faros (0x106a98)
    elif n == 'chr': ej(T('conv_chr.py'), ISO, t, '--pares'); mueve(D, tj('CHR*.DAT'))   # CHRPAR y una CHRppaa por pareja
    elif n == 'band':
        ej(T('conv_chr.py'), ISO, tj('BAND.DAT'), '--banderero'); mueve(D, tj('BAND.DAT'))
        ej(T('conv_chr.py'), ISO, tj('BAND1.DAT'), '--banderero-sp'); mueve(D, tj('BAND1.DAT'))
    elif n == 'param': ej(T('conv_param.py'), ISO, tj('PARAM.DAT')); mueve(D, tj('PARAM.DAT'))
    elif n == 'meta': ej(T('conv_meta.py'), ISO, t); mueve(D, tj('META.DAT'))
    elif n == 'salida': ej(T('conv_salida.py'), ISO, t); mueve(D, tj('SALIDA.DAT'))
    elif n == 'infarto':
        ej(T('conv_infarto.py'), ISO, t); ej(T('conv_chr.py'), ISO, tj('CHRH.DAT'), '--infarto')
        mueve(D, *[tj(f) for f in INFARTO], tj('HAM[0-9]*.DAT'))
    elif n == 'fin': ej(T('conv_fin.py'), ISO, t, prev('fin')); mueve(D, *[tj(f) for f in FIN])
    elif n == 'sp':
        ej(T('conv_sp.py'), ISO, t, prev('sp'))
        mueve(D, tj('CARGASP?.DAT'), tj('GOVSP.DAT'), tj('SPFE.DAT'), tj('RUTASP.DAT'), tj('RANKSP.DAT'), tj('NOM5?.DAT'),
              tj('NOMTX.DAT'))
    elif n == 'final':                                   # el final de recreativa de OUTRUN2SP (modo 24, demo/final.c)
        ej(T('conv_final.py'), ISO, t); mueve(D, *[tj(f) for f in FINAL])
    elif n == 'bo': ej(T('conv_bo.py'), ISO, t); mueve(D, tj('BO*.DAT'))
    elif n == 'trafico': ej(T('conv_trafico.py'), ISO, t, '--ligero'); mueve(D, tj('TRAF*.DAT'), tj('TAPD.DAT'))   # (trafico -10 %: docs/PARIDAD.md)
    elif n == 'rivales':                                 # COAST 2 COAST: los coches de carreras (obj_rc, modelos 0..29)
        ej(T('conv_trafico.py'), ISO, t, '--rivales=' + ','.join(str(k) for k in range(30)), '--ligero'); mueve(D, tj('RC*.DAT'))
    elif n == 'mision': ej(T('conv_mision.py'), ISO, t); mueve(D, tj('MISION.DAT'))   # Races.bin y tablas de 47CF40
    elif n == 'c2chud': ej(T('conv_hud.py'), ISO, t, '--c2c'); mueve(D, *[tj(f) for f in C2CHUD])   # HUD de las misiones de C2C
    elif n == 'c2c': ej(T('conv_c2c.py'), ISO, t); mueve(D, tj('C2C.DAT'))   # pantallas de C2C (banco 0x44, menu.c)
    elif n == 'camp': ej(T('conv_camp.py'), ISO, t); mueve(D, *[tj(f) for f in CAMP])   # campeonatos de C2C (campeonato.c)
    elif n == 'salon': ej(T('conv_salon.py'), ISO, t); mueve(D, tj('SALON.DAT'))   # el SALON (showroom, banco 0x44, menu.c)
    elif n == 'tablero': ej(T('conv_tablero.py'), ISO, t); mueve(D, tj('TABLERO.DAT'))   # tableros de cursos (banco 0x44, menu.c)
    elif n == 'camiones':                                        # los camiones con remolque de OUTRUN2SP (39/40, 41, 43)
        ej(T('conv_trafico.py'), ISO, t, '--camiones'); mueve(D, tj('TRAFK0.DAT'), tj('TRAFK1.DAT'), tj('TRAFK2.DAT'))
    elif n.startswith('coche'):
        ej(T('conv_coche.py'), ISO, '--todos', t, '--fichas', n[5:], '--visible')   # (Rev 2.9.7: COCHEnn.DAT con --rebaja y el ligero COCHEnnL.DAT, C2)
        c = os.path.join(W, 'coche'); os.makedirs(c, exist_ok=True)
        for f in glob.glob(tj('COCHE[0-9]*.DAT')): os.replace(f, os.path.join(c, os.path.basename(f)))
    else: raise Fallo('paso desconocido: %s' % n)
    borra(t)

# ---------------------------------------------------------------- lo que se hace dentro de un proceso aparte
def interno(a):
    from ps2.assets import Assets
    if a[0] == 'seg':                                    # seg <iso> <dir> <ti>: SEGnn.DAT y COLnn.DAT de la etapa ti
        import conv_union as U
        U.etapa_ficheros(Assets(a[1]), int(a[3]), a[2])
    elif a[0] == 'mus':                                  # mus <iso> <salida> <k>: la pista k de MUSIC.PS2
        A = Assets(a[1])
        with open(a[2], 'wb') as f: f.write(A.datos(A.entrada('MUSIC.PS2', '\\%02d.ps2' % int(a[3]))))
    elif a[0] == 'prepara':                              # prepara <iso>: nombres de los paquetes y pvs.c compilado
        import pvs
        A = Assets(a[1]); A.resolver(); pvs.lib()
    elif a[0] == 'segs':                                 # segs <iso>: ti:segmento de las etapas de todos los arboles
        import conv_union as U
        A = Assets(a[1]); E = A.elf; base, nprim, base2 = U.tablas(A)
        ts = {r[1] for r in U.arbol(A, 0)} | {r[1] for r in U.arbol(A, 0, 'csc_data_cvt.bin')}
        for i in range(94): ts |= {r[1] for r in U.arbol_mision(A, i)}
        for ti in sorted(ts): print('%d:%d' % (ti, U.segmento_de(A, U.cadena(E, U.u32(E, base + 4 * ti) + 0x0c))))
    elif a[0] == 'grupos':                               # grupos <datos/> [trabajo/]: los grupos de nodos (revision 44)
        import grupos_nodos                              # en una carpeta de datos ya hecha (las conversiones de ahora ya
        W = a[2] if len(a) > 2 else os.path.join(a[1], '..', 'trabajo_grupos')   # los ponen: conv_tramo / conv_union)
        os.makedirs(W, exist_ok=True); grupos_nodos.datos(a[1], W)
    elif a[0] == 'cielo':                                # cielo <iso> <datos/> [trabajo/]: cielos tramados (revision 44)
        import cielo_tramado, grupos_nodos               # en una carpeta de datos ya hecha (modelo.py de ahora ya lo hace)
        W = a[3] if len(a) > 3 else os.path.join(a[2], '..', 'trabajo_cielo'); os.makedirs(W, exist_ok=True)
        grupos_nodos.datos(a[2], W, lambda b: cielo_tramado.aplica_bytes(b, a[1])[0])
    elif a[0] == 'lodveg':                               # lodveg <datos/> [trabajo/]: version lejana de la vegetacion
        import lod_veg, grupos_nodos                     # (revision 46) en una carpeta de datos ya hecha (conv_tramo y
        W = a[2] if len(a) > 2 else os.path.join(a[1], '..', 'trabajo_lodveg'); os.makedirs(W, exist_ok=True)   # conv_union
        grupos_nodos.datos(a[1], W, lod_veg.aplica_bytes)   # de ahora ya lo hacen): SEG / BK sueltos y los paquetes,
                                                         # reempaquetados (PYTHONHASHSEED=0, como todos los pasos)
    elif a[0] == 'lodgrande':                            # lodgrande <datos/> [trabajo/]: version lejana lowpoly de lo grande
        import lod_grande, grupos_nodos                  # (Rev 2.9.2.d; conv_tramo y conv_union ya lo hacen: aqui para las
        W = a[2] if len(a) > 2 else os.path.join(a[1], '..', 'trabajo_lodgrande'); os.makedirs(W, exist_ok=True)   # hechas
        grupos_nodos.datos(a[1], W, lod_grande.aplica_bytes)   # antes; idempotente)
    elif a[0] == 'revq':                                 # revq <patron>...: tools/revq.py con los ficheros de los patrones
        import revq
        sys.argv = ['revq.py'] + sorted(f for p in a[1:] for f in glob.glob(p)); revq.main()
    else: raise SystemExit('interno: %s' % a[0])

# ---------------------------------------------------------------- principal
MATRICULA = 'BL-05-TE'                                            # (tools/matricula.py; DESVIACION pedida)

def lee(p):
    """los bytes de un fichero, cerrado al volver (Rev 3.9.14 (win_fuentes): en el proceso de 17 h, nada de open().read() sueltos)"""
    with open(p, 'rb') as f: return f.read()

def iguales(a, b):
    return os.path.isfile(a) and os.path.isfile(b) and os.path.getsize(a) == os.path.getsize(b) and lee(a) == lee(b)

def registra_fallo(W, nombre, cmd, reg, informe=print, extra=''):
    """Rev 3.9.14 (win_fuentes): un paso que falla queda en trabajo/registro/errores.txt y en el informe con el script, el paso, su
    registro y el final del error (el traceback del subproceso, con el recurso que procesaba: el fichero, la textura o,
    si es una fuente, su ruta exacta)"""
    script = next((os.path.basename(x) for x in cmd if str(x).endswith('.py')), os.path.basename(str(cmd[0])) if cmd else '?')
    try:
        with open(reg, encoding='utf-8', errors='replace') as f: ls = f.read().splitlines()
    except OSError: ls = []
    i = max((k for k, l in enumerate(ls) if l.startswith('Traceback')), default=max(0, len(ls) - 15))
    cola = [l for l in ls[i:] if l.strip()][-40:]
    texto = ['%s FALLO del paso %s (script %s)' % (time.strftime('%Y-%m-%d %H:%M:%S'), nombre, script),
             '  orden: %s' % ' '.join(str(x) for x in cmd), '  registro: %s' % reg] + (['  ' + extra] if extra else []) + \
            ['  | ' + l for l in cola]
    try:
        os.makedirs(os.path.join(W, 'registro'), exist_ok=True)
        with open(os.path.join(W, 'registro', 'errores.txt'), 'a', encoding='utf-8') as f: f.write('\n'.join(texto) + '\n\n')
    except OSError: pass
    for l in texto[:1] + texto[2:3] + texto[-12:] if len(texto) > 3 else texto: informe(l)

def ejecuta_post(W, env, nombre, cmd, informe, ultimas=1):
    """un paso de despues (entrega, menu_config): su registro en trabajo/registro/<nombre>.txt; si falla, registra_fallo y
    SystemExit con el script, el paso y el registro"""
    reg = os.path.join(W, 'registro', nombre + '.txt'); os.makedirs(os.path.dirname(reg), exist_ok=True)
    with open(reg, 'w', encoding='utf-8', errors='replace') as log:
        log.write('$ %s\n' % ' '.join(str(x) for x in cmd)); log.flush()
        rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, cwd=W).returncode
        if rc: log.write('\nFALLO: %s salida %d\n' % (os.path.basename(str(cmd[2])) if len(cmd) > 2 else cmd[0], rc))
    if rc:
        registra_fallo(W, nombre, cmd, reg, informe)
        raise SystemExit('FALLO %s (%s; ver %s y %s)' % (nombre, next((os.path.basename(x) for x in cmd if str(x).endswith('.py')), cmd[0]),
                                                       reg, os.path.join(W, 'registro', 'errores.txt')))
    with open(reg, encoding='utf-8', errors='replace') as f: ls = f.read().splitlines()
    for l in ls[len(ls) - ultimas:] if ultimas else []: informe(l)

# los modulos de tools/ que usan los pasos de la entrega (su sha1 va en la version de cada marca: trabajo/marcas/)
COMUNES = ['remip.py', 'vq.py', 'aligera.py', 'pak_union.py', 'modelo.py', 'vram.py', 'marcas.py']

def entrega(D, W, jobs=4, informe=print, post=None, env=None, logo=None):
    """Rev 3.4 (agente win2): los pasos de la entrega sobre una carpeta de datos ya hecha (despues de remip.py), en su
    orden (docs/PARIDAD.md, 2026-11-28). No necesitan la ISO (windows/outrun_taxi.py los pasa tambien sin ella). Cada
    uno mira su marca en los propios ficheros: pasados otra vez sobre unos datos ya hechos, no cambian nada.
    Rev 3.9.14 (win_fuentes) (docs/WINDOWS_FUENTES.md): ademas, checkpoints (tools/marcas.py): cada paso acabado bien deja su marca en
    trabajo/marcas/ con la version de su script y de sus entradas y la huella de los datos antes y despues; al volver a
    lanzar con la misma carpeta se sigue desde el primer paso que no esta hecho.
    1. tools/aligera.py: decoracion -15 %, fachadas de PALM nitidas (aligera.PALM_NITIDAS, por defecto), carteles de la
       carretera y farolas de las bifurcaciones -50 % y muros de las bifurcaciones a 32x32.
    2. tools/cielos_bk.py: los cielos de las uniones de mas de 64 a 64x32 VQ (los tres paquetes de uniones).
    3. tools/pvs_nodo_entero.py sobre SEG29 (MAYA: la piramide entera); SEG29 queda suelto (ORD7), como en la entrega.
    4. tools/vallas.py (Rev 3.9.7): fuera las vallas de Vodafone, Shell, Bridgestone y Olympus con sus soportes y, con
       logo, el logo del usuario en las de AMD (repetible: con los datos ya hechos sale lo mismo).
    5. tools/matricula.py --texto MATRICULA (Rev 3.9.7): la matricula en los coches del jugador (en el Mod tambien el
       taxi, solo sus texeles); un coche que ya la lleva no se toca. La fuente, la del paquete (tools/fuentes.py).
    6. tools/conv_cascadas.py: CASCADAS.DAT (agua que corre: las UV de las cascadas de NIAG...), con la ISO de OR2_ISO.
    7. tools/pvs_original.py (Rev 3.9.11), con la ISO: EAST y EAST_R (SEG33, SEG65 sueltos), MAYA y MAYA_R (SEG29,
       SEG61) y MACH y su variante de mision (SEG27, SEG59; Rev 3.9.13), con los fondos grandes solo en las secciones
       del original y sus entradas de VISO.DAT con los nodos de ahora; en MAYA / MAYA_R tambien la piramide del cerro y
       el cerro (pvs_original.GRUPOS, Rev 3.9.14).
    8. tools/sombra_ruta.py (Rev 3.9.12): SOMBRA.DAT, la sombra del sol horneada en la ruta de cada etapa de OUTRUN2SP
       (y sus variantes de mision), contra la geometria ya hecha (por eso la ultima: despues de las vallas y de EAST).
    9. tools/luz_horneada.py (fx_tex), con la ISO: la luz horneada de las etapas (SEGnn) con las normales de los nodos
       con escala bien llevadas (matas de NIAG en negro) y la emision del material sumada al color de los vertices
       (neones de LASV en negro). Solo cambia colores de vertices; una malla ya corregida no se toca.
    10. tools/lamparas_tunel.py (rama lamp2; antes Rev 3.9.13, solo la s de cada lampara de 4 zonas, y era el paso 9):
       LAMPARAS.DAT ('LMP2'), los tuneles iluminados de TODAS las etapas (techo sobre la ruta con emisores dentro) y
       cada emisor de luz (s, lado, alto, color, tamano e intensidad) sacado de las mallas que emiten. El ultimo: mira
       la geometria ya hecha y los colores de los vertices con la emision ya horneada (paso 9).
    11. tools/edificios.py (2026-12-13), con la ISO: los edificios de cerca (sin la caja de lejos delante, que el original
       solo dibuja de lejos, y con UV en los cristales). Solo PVS y UV de las etapas; el ultimo.
    (La PAUSA de CONFIGURACION y CONTROLES en MENU.DAT necesita la ISO: va en regenera(), despues de la tarjeta.)"""
    import marcas
    os.makedirs(os.path.join(W, 'registro'), exist_ok=True)
    if env is None:
        env = dict(os.environ); env.update(PYTHONDONTWRITEBYTECODE='1', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
                                           MKL_NUM_THREADS='1', PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONHASHSEED='0')
    if post is None:
        def post(nombre, cmd, ultimas=1): ejecuta_post(W, env, nombre, cmd, informe, ultimas)
    T = lambda x: os.path.join(TOOLS, x)
    iso = env.get('OR2_ISO') or os.environ.get('OR2_ISO')
    con_iso = bool(iso and os.path.isfile(iso))
    def saca(t):                                         # lo de t/ (o t/sal/) a D
        if os.path.isdir(t):
            for f in os.listdir(t): os.replace(os.path.join(t, f), os.path.join(D, f))

    # 1. fps3 + recorte (tools/aligera.py): decoracion -15 %, fachadas de PALM nitidas (aligera.PALM_NITIDAS, por
    #    defecto), carteles de la carretera y farolas de las bifurcaciones -50 % y muros de las bifurcaciones a 32x32
    def aligerado():
        informe('== aligerado: decoracion -15 %, fachadas de PALM nitidas, carteles y farolas -50 %, muros a 32x32 (tools/aligera.py)')
        post('aligera', py(T('aligera.py'), '--datos', D, D, os.path.join(W, 'aligera')), 2)
        borra(os.path.join(W, 'aligera'))
    # 2. los cielos de las uniones de mas de 64 a 64x32 VQ (tools/cielos_bk.py: los tres paquetes de uniones)
    def cielos():
        informe('== cielos de las uniones a 64x32 VQ (tools/cielos_bk.py)')
        t = os.path.join(W, 'cielos'); borra(t)
        cpu = env.get('PYTHON_CPU_COUNT'); env['PYTHON_CPU_COUNT'] = str(jobs)
        try: post('cielos', py(T('cielos_bk.py'), D, os.path.join(t, 'sal'), os.path.join(t, 'tmp')), 1)
        finally:
            if cpu is None: env.pop('PYTHON_CPU_COUNT', None)
            else: env['PYTHON_CPU_COUNT'] = cpu
        saca(os.path.join(t, 'sal')); borra(t)
    # 3. MAYA (SEG29): la piramide entera (tools/pvs_nodo_entero.py, Rev 2.9.9.e); SEG29 queda suelto (ORD7), como en
    #    la entrega; si ya estaba hecho, el fichero sale igual y no se cambia
    def maya():
        informe('== MAYA: la piramide entera en la PVS de SEG29 (tools/pvs_nodo_entero.py)')
        t = os.path.join(W, 'maya'); borra(t); os.makedirs(t)
        import pak_union
        b = lee(os.path.join(D, 'SEG29.DAT'))
        if b[:4] == b'PAKD': b = pak_union.recompone(b, lee(os.path.join(D, b[20:36].rstrip(b'\0').decode())))
        with open(os.path.join(t, 'SEG29.DAT'), 'wb') as f: f.write(b)
        post('maya', py(T('pvs_nodo_entero.py'), os.path.join(t, 'SEG29.DAT'), os.path.join(t, 'SEG29N.DAT')), 1)
        n2 = lee(os.path.join(t, 'SEG29N.DAT'))
        if n2 != b or lee(os.path.join(D, 'SEG29.DAT'))[:4] != b'ORD7':
            os.replace(os.path.join(t, 'SEG29N.DAT'), os.path.join(D, 'SEG29.DAT'))
        else: informe('  ya estaba')
        borra(t)
    # 4. vallas de patrocinadores (tools/vallas.py, DESVIACION pedida por el usuario): solo los ficheros que cambian
    def vallas():
        informe('== vallas: fuera Vodafone, Shell, Bridgestone y Olympus; %s (tools/vallas.py)' %
                ('el logo del usuario en las de AMD' if logo else 'sin logo: las de AMD se quedan'))
        t = os.path.join(W, 'vallas'); borra(t)
        post('vallas', py(T('vallas.py'), D, os.path.join(t, 'sal'), os.path.join(t, 'tmp'),
                          *(['--logo', os.path.abspath(logo)] if logo else [])), 2)
        saca(os.path.join(t, 'sal')); borra(t)
    # 5. la matricula en los coches del jugador (tools/matricula.py, DESVIACION pedida por el usuario); Rev 3.9.14 (win_fuentes): con
    #    la fuente del paquete (tools/fuentes.py; antes la de /usr/share/fonts, que en Windows no esta)
    def matricula():
        informe('== matricula %s en los coches del jugador (tools/matricula.py)' % MATRICULA)
        t = os.path.join(W, 'matricula'); borra(t)
        post('matricula', py(T('matricula.py'), D, t, '--texto', MATRICULA), 0)
        n = len(os.listdir(t)) if os.path.isdir(t) else 0
        saca(t); informe('  %d coches cambian' % n); borra(t)
    # 6. agua que corre (tools/conv_cascadas.py): CASCADAS.DAT, las UV animadas de las cascadas de NIAG y el agua de
    #    LASV, AMAZ y SEG30 (animacion 48 del original), sobre las etapas ya hechas de D; necesita la ISO (OR2_ISO)
    def cascadas():
        if not con_iso: informe('AVISO: sin la ISO (OR2_ISO) no se hace CASCADAS.DAT: el agua de las etapas queda quieta'); return
        informe('== agua que corre: CASCADAS.DAT (tools/conv_cascadas.py)')
        t = os.path.join(W, 'cascadas'); borra(t)
        post('cascadas', py(T('conv_cascadas.py'), iso, D, t), 1)
        if os.path.isfile(os.path.join(t, 'CASCADAS.DAT')): os.replace(os.path.join(t, 'CASCADAS.DAT'), os.path.join(D, 'CASCADAS.DAT'))
        borra(t)
    # 7. EAST y EAST_R (SEG33, SEG65; Rev 3.9.11), MAYA y MAYA_R (SEG29, SEG61) y MACH y su variante (SEG27, SEG59;
    #    Rev 3.9.13): los fondos de mas de 200 m de radio solo en las secciones en las que los dibuja el original y
    #    VISO.DAT de esas etapas con los nodos de ahora (tools/pvs_original.py; las losas de EAST, las estructuras sueltas
    #    a la entrada de MAYA y los cilindros azules del cielo de MACH). Despues del paso 3 (la piramide de SEG29).
    #    Rev 3.9.14: tambien la piramide del cerro y el cerro de MAYA / MAYA_R (pvs_original.GRUPOS), que el original no
    #    dibuja desde la entrada: sin la piramide flotando con huecos de cielo debajo
    #    Repetible: sobre datos ya hechos sale lo mismo; necesita la ISO
    def east():
        if not con_iso: informe('AVISO: sin la ISO (OR2_ISO) EAST, MAYA y MACH siguen con fondos que no tocan (tools/pvs_original.py)'); return
        informe('== EAST, MAYA y MACH: fondos y VISO.DAT con las mascaras del original (tools/pvs_original.py)')
        t = os.path.join(W, 'east'); borra(t)
        post('east', py(T('pvs_original.py'), iso, D, t, '33', '65', '29', '61', '27', '59'), 4)
        saca(t); borra(t)
    # 8. la sombra horneada (tools/sombra_ruta.py, Rev 3.9.12; DESVIACION pedida, docs/PARIDAD.md "Sombra horneada en la
    #    ruta"): SOMBRA.DAT con la luz del sol en la ruta de cada etapa de OUTRUN2SP contra su geometria opaca y de recorte;
    #    la ultima, porque mira la geometria ya hecha. Repetible: con los mismos datos sale el mismo fichero
    def una(nombre, script, sal, *args):
        t = os.path.join(W, nombre); borra(t)
        post(nombre, py(T(script), D, t, *args), 1)
        if os.path.isfile(os.path.join(t, sal)):
            if iguales(os.path.join(D, sal), os.path.join(t, sal)): informe('  ya estaba')
            else: os.replace(os.path.join(t, sal), os.path.join(D, sal))
        borra(t)
    def sombra():
        informe('== sombra del sol horneada en la ruta de OUTRUN2SP: SOMBRA.DAT (tools/sombra_ruta.py)')
        una('sombra', 'sombra_ruta.py', 'SOMBRA.DAT', '--jobs', max(1, jobs))
    # 10. los emisores de luz de los tuneles (tools/lamparas_tunel.py, rama lamp2; el ultimo paso: tras la luz horneada; DESVIACION pedida, docs/PARIDAD.md
    #    "Emisores de luz de los tuneles sobre el coche"): LAMPARAS.DAT ('LMP2') con los tuneles iluminados de cada etapa y
    #    cada emisor (s, lado, alto, color, tamano, intensidad). Repetible: con los mismos datos, el mismo fichero
    def lamparas():
        informe('== emisores de luz de los tuneles: LAMPARAS.DAT (tools/lamparas_tunel.py)')
        una('lamparas', 'lamparas_tunel.py', 'LAMPARAS.DAT')
    # 9. la luz horneada (tools/luz_horneada.py; docs/PARIDAD.md "Mallas en negro: luz horneada"): colores de los
    #     vertices de las etapas (escala de los nodos y emision del material). Repetible: lo ya corregido no cambia
    def luzhorneada():
        if not con_iso: informe('AVISO: sin la ISO (OR2_ISO) las matas de NIAG y los neones de LASV siguen en negro (tools/luz_horneada.py)'); return
        informe('== luz horneada de las etapas: escala de los nodos y emision del material (tools/luz_horneada.py)')
        t = os.path.join(W, 'luzhorneada'); borra(t)
        post('luzhorneada', py(T('luz_horneada.py'), iso, D, '--umbral', '24', '--trabajo', t), 1); borra(t)
    # 11. los edificios de cerca (tools/edificios.py; docs/DREAMCAST.md "Edificios de cerca: la caja de lejos y los
    #     cristales"), con la ISO: fuera de la PVS la caja de lejos donde el original no la dibuja (tapaba la torre de cerca)
    #     y UV para los cristales. Solo PVS y UV: el ultimo, sobre los datos ya hechos (como se verifico). Repetible
    def edificios():
        if not con_iso: informe('AVISO: sin la ISO (OR2_ISO) los edificios de cerca siguen tapados por su caja de lejos (tools/edificios.py)'); return
        informe('== edificios de cerca: sin la caja de lejos delante y con sus cristales (tools/edificios.py)')
        t = os.path.join(W, 'edificios'); borra(t)
        post('edificios', py(T('edificios.py'), '--datos', iso, D, D, t), 1); borra(t)
    import fuentes
    v_iso = marcas.version_fichero(iso) if con_iso else 'sin iso'
    V = lambda scripts, *x: marcas.version(scripts + COMUNES + ['regenera.py'], *x)
    pasos = [('aligera', V(['aligera.py', 'decor_tabla.h']), aligerado),
             ('cielos', V(['cielos_bk.py']), cielos),
             ('maya', V(['pvs_nodo_entero.py', 'pvs.py']), maya),
             ('vallas', V(['vallas.py'], marcas.version_fichero(logo)), vallas),
             ('matricula', V(['matricula.py', 'fuentes.py', str(fuentes.CARPETA / 'DejaVuSans-Bold.ttf')], MATRICULA), matricula),
             ('cascadas', V(['conv_cascadas.py'], v_iso), cascadas),
             ('east', V(['pvs_original.py', 'pvs.py'], v_iso), east),
             ('sombra', V(['sombra_ruta.py']), sombra),
             ('luzhorneada', V(['luz_horneada.py', 'grupos_nodos.py'], v_iso), luzhorneada),
             ('lamparas', V(['lamparas_tunel.py', 'sombra_ruta.py']), lamparas),
             ('edificios', V(['edificios.py', 'pvs_original.py'], v_iso), edificios)]
    marcas.Marcas(D, W, 'entrega', informe).ejecuta(pasos)

def menu_config(iso, D, W, informe=print, post=None):
    """Rev 3.9.7: la pantalla PAUSA con CONFIGURACION y CONTROLES y sus textos en el MENU.DAT de D (tools/menu_config.py,
    con un MENU.DAT recien convertido de la ISO por tools/conv_menu.py; lo demas del de D, la tarjeta de la musica
    incluida, se queda). Repetible: con la PAUSA ya puesta sale el mismo fichero. Rev 3.9.14 (win_fuentes): con checkpoint
    (tools/marcas.py, grupo 'menu')."""
    if not os.path.isfile(os.path.join(D, 'MENU.DAT')): return
    import marcas
    if post is None:
        env = dict(os.environ); env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONHASHSEED='0')
        def post(nombre, cmd, ultimas=1): ejecuta_post(W, env, nombre, cmd, informe, ultimas)
    def config():
        informe('== CONFIGURACION y CONTROLES: la PAUSA nueva en MENU.DAT (tools/conv_menu.py y tools/menu_config.py)')
        t = os.path.join(W, 'config'); borra(t)
        try: post('config_menu', py(os.path.join(TOOLS, 'conv_menu.py'), iso, os.path.join(t, 'conv')), 0)
        except SystemExit as e:                          # (el MENU.DAT de los datos se queda como estaba; el fallo, con su
            informe('AVISO: %s; MENU.DAT sin la PAUSA nueva' % e); borra(t)   # traceback, en registro/errores.txt)
            raise _SinPausa()
        post('config', py(os.path.join(TOOLS, 'menu_config.py'), os.path.join(D, 'MENU.DAT'),
                          os.path.join(t, 'conv', 'MENU.DAT'), os.path.join(t, 'MENU.DAT')), 0)
        if iguales(os.path.join(t, 'MENU.DAT'), os.path.join(D, 'MENU.DAT')): informe('  ya estaba')
        else: os.replace(os.path.join(t, 'MENU.DAT'), os.path.join(D, 'MENU.DAT'))
        borra(t)
    ver = marcas.version(['conv_menu.py', 'menu_config.py', 'conv_hud.py', 'nativo.py', 'regenera.py', 'marcas.py'] +
                         [os.path.basename(f) for f in glob.glob(os.path.join(TOOLS, 'menu_*.py'))], marcas.version_fichero(iso))
    try: marcas.Marcas(D, W, 'menu', informe).ejecuta([('config', ver, config)])
    except _SinPausa: pass                               # (sin marca: la proxima vez se intenta otra vez)

class _SinPausa(Exception): pass


def extras_hechos(D, fs):
    """la tarjeta de menu_musica.py ya esta en D y es de estos ficheros (no mas viejos que ellos)"""
    import menu_musica
    sal = [os.path.join(D, f) for f in ('MUS%d.ADP' % menu_musica.PISTA, 'MUS%d.ADP' % menu_musica.PISTA_AVANCE)]
    if not all(os.path.isfile(f) for f in sal) or not menu_musica.tiene(os.path.join(D, 'MENU.DAT')): return False
    import fsp_musica
    if os.path.isfile(os.path.join(D, 'SPFE.DAT')) and not fsp_musica.tiene(os.path.join(D, 'SPFE.DAT')): return False
    return min(os.path.getmtime(f) for f in sal) >= max(os.path.getmtime(f) for f in fs)

def regenera(iso, D, W, jobs=4, informe=print, extras=None, conserva=(), sin=(), mipmaps=True, logo=None):
    """rehace lo que falta en D; devuelve True si los datos estan completos. conserva: ficheros de D que los pasos no
    cambian si ya estan (los propios del Mod, windows/outrun_taxi.py: el taxi en COCHE07.DAT); sin: ficheros que no
    deben quedar en D ni se piden en la comprobacion (el Mod: COCHE07L.DAT, el ligero del F50). mipmaps=False (el Mod,
    que va sin los mipmaps de remip.py en sus etapas y uniones, docs/PARIDAD.md "Mod taxi con todo lo de la clasica"):
    remip.py solo sobre las uniones nuevas del arbol 302 (BK498..508) que no los lleven, como en la entrega (alli son
    las de la clasica)"""
    CONSERVA.clear(); CONSERVA.update(conserva)
    iso = os.path.abspath(iso)
    if not os.path.isfile(iso): raise SystemExit('no esta la ISO: %s' % iso)
    os.makedirs(D, exist_ok=True); os.makedirs(W, exist_ok=True)
    D, W = os.path.abspath(D), os.path.abspath(W)
    C = Contexto(iso, D, W, jobs)
    C.partes = max(PARTES, jobs)                         # (las uniones son independientes: f_bk % partes)
    for x in ('u', 'uta', 'uren', 'tmp', 'previas', 'registro'): os.makedirs(os.path.join(W, x), exist_ok=True)
    reg = lambda x: os.path.join(W, 'registro', x)
    t0 = time.time()

    informe('== preparacion (nombres de los paquetes, pvs.c, musica.c, ffmpeg)')
    import nativo
    try:
        subprocess.run([nativo.ffmpeg(), '-version'], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit('no se encuentra ffmpeg (%s)' % nativo.ffmpeg())
    with open(reg('preparacion.txt'), 'w') as log:
        try:
            C.ejecuta(py(os.path.join(TOOLS, 'regenera.py'), '--interno', 'prepara', iso), log)
        except Fallo:
            raise SystemExit('FALLO la preparacion (ver %s): la ISO tiene que ser la PAL SLES-53998 v1.02' % reg('preparacion.txt'))
    os.environ.setdefault('OR2_CACHE', C.env['OR2_CACHE'])
    C.musica = nativo.programa('musica')

    # Rev 2.9.9.c: las etapas y uniones del conversor de antes (cupula del cielo con UV a 0) se quitan y se rehacen
    sv, uv = cielos_viejos(D)
    if sv or uv: quita_viejos(D, W, sv, uv, informe)
    descriptores_rotos(D, informe)
    # Rev 2.9.9.d: las uniones de antes del arbol 302 (sin BK_ULTIMA): se aprovechan las que ya estan
    uniones_ok = hay(D, *UNIONES) and hay(D, BK_ULTIMA)
    if not uniones_ok: recupera_uniones(D, W, informe)
    try: rev = open(os.path.join(W, 'revision.txt')).read().strip()
    except OSError: rev = ''
    antes = rev != REVISION and any(f.endswith('.DAT') for f in os.listdir(D))
    if not antes and rev != REVISION:                    # (datos/ vacia: todo de esta revision; si se corta, sigue sin rehacer)
        with open(os.path.join(W, 'revision.txt'), 'w') as f: f.write(REVISION + '\n')
    if antes: informe('AVISO: datos de antes de la revision %s: se rehacen %s' % (REVISION, ' '.join(CAMBIADOS)))
    # lista de pasos que faltan (lo hecho no se repite)
    falta = []
    if not uniones_ok:                             # (conv_union.py no rehace las uniones sueltas que ya estan)
        if not os.path.isfile(os.path.join(W, 'u0', '.hecho')): falta.append('curso')
        falta += ['union%d' % k for k in range(C.partes)]
    if not hay(D, *UNIONES_TA): falta += ['unionta%d' % k for k in range(C.partes)]
    if not hay(D, *UNIONES_REN): falta += ['unionren%d' % k for k in range(C.partes)]
    # primero lo que hace falta para arrancar y correr (coches, HUD, menus, sonido, musica, etapas); las peliculas al final
    viejos = hay(D, 'COCHE00.DAT') and not (coches_rebajados(D) and coches_visibles(D))
    if viejos:                                           # (las copias intermedias de antes no valen; las de D se cambian al acabar)
        for k in range(15):
            for f in ('COCHE%02d.DAT' % k, 'COCHE%02dL.DAT' % k):
                if os.path.isfile(os.path.join(W, 'coche', f)): os.remove(os.path.join(W, 'coche', f))
    for k in range(15):
        if 'COCHE%02d.DAT' % k in CONSERVA and hay(D, 'COCHE%02d.DAT' % k): continue   # (el Mod: la ficha 7 es el taxi)
        if 'COCHE%02d.DAT' % k in sin: continue          # (Mod 2.15.40: los Ferrari no van en el disco)
        if (viejos or not hay(D, 'COCHES.DAT')) and not hay(os.path.join(W, 'coche'), 'COCHE%02d.DAT' % k, 'COCHE%02dL.DAT' % k):
            falta.append('coche%d' % k)
    for f, n in (('MENU.DAT', 'menu'), ('HUD.DAT', 'hud'), ('VMU.DAT', 'vmu'), ('MODOV.DAT', 'modov')):
        if not hay(D, f): falta.append(n)
    if not hay(D, 'SFX.DAT', 'VOCES.DAT', 'VOCESC.DAT') or not voces_163(D): falta.append('sonido')
    falta += ['mus%d' % k for k in MUSICA if not hay(D, 'MUS%d.ADP' % k)]
    for l in C.saca(py(os.path.join(TOOLS, 'regenera.py'), '--interno', 'segs', iso)).split():
        ti, n = l.split(':')
        if not hay(D, 'SEG%02d.DAT' % int(n), 'COL%02d.DAT' % int(n)): falta.append('seg' + ti)
    chrs = C.saca(py(os.path.join(TOOLS, 'conv_chr.py'), iso, '--lista')).split()   # CHRPAR y las parejas
    for fs, n in ((['EFECTOS.DAT'], 'efectos'), (['FAROS.DAT'], 'faros'), (chrs, 'chr'), (['BAND.DAT', 'BAND1.DAT'], 'band'), (['PARAM.DAT'], 'param'),
                  (['META.DAT'], 'meta'), (FIN, 'fin'),
                  (SP, 'sp'), (FINAL, 'final'),
                  (['SALIDA.DAT'], 'salida'), (INFARTO, 'infarto'), (['BO.DAT'] + BO, 'bo'),
                  (['TRAFC.DAT', 'TAPD.DAT'] + TRAF, 'trafico'), (['TRAFK0.DAT', 'TRAFK1.DAT', 'TRAFK2.DAT'], 'camiones'),
                  (['MVTS.VQV'], 'video_ts'), (['MVATTR.VQV'], 'video_attr'),
                  (['RC%02d.DAT' % k for k in range(30)], 'rivales'), (['MISION.DAT'], 'mision'), (C2CHUD, 'c2chud'),
                  (['C2C.DAT'], 'c2c'), (CAMP, 'camp'), (['SALON.DAT'], 'salon'), (['TABLERO.DAT'], 'tablero')):
        if not hay(D, *fs) or (antes and n in CAMBIADOS): falta.append(n)
    if 'infarto' not in falta and not glob.glob(os.path.join(D, 'HAM[0-9]*.DAT')): falta.append('infarto')
    if 'fin' not in falta and hay(D, 'GOALT.DAT') and not tiene(D, 'GOALT.DAT', b'T_MEJOR'): falta.append('fin')
    if 'tablero' not in falta and hay(D, 'TABLERO.DAT') and not tiene(D, 'TABLERO.DAT', b'LST1'): falta.append('tablero')

    informe('== %d pasos en %d a la vez (registros en %s)' % (len(falta), jobs, os.path.join(W, 'registro')))
    total = sum(peso(n) for n in falta) + PESO_FIN; hecho = [0.0]; t1 = time.time(); mal = []
    cerrojo = threading.Lock(); en_marcha = {}; acabado = threading.Event()
    def avance():
        """fraccion hecha: los pasos acabados y lo que llevan los que estan en marcha (por su tiempo, hasta el 90 %)"""
        ahora = time.time()
        f = (hecho[0] + sum(min(ahora - t, 0.9 * peso(n)) for n, t in en_marcha.items())) / total
        tr = ahora - t1
        return f, ' quedan ~%s' % hms(tr * (1 - f) / f) if f > 0.01 and tr > 120 else ''
    def uno(n):
        with cerrojo: en_marcha[n] = time.time()
        ok = True
        try:
            with open(reg(n + '.txt'), 'w', encoding='utf-8', errors='replace') as log:
                try: paso(C, n, log)
                except Exception as e:
                    ok = False; log.write('\nFALLO: %s: %s\n' % (type(e).__name__, e))
            if not ok: registra_fallo(W, n, ['paso', n], reg(n + '.txt'), informe)
        finally:
            with cerrojo:
                del en_marcha[n]; hecho[0] += peso(n)
                if not ok: mal.append(n)
                f, queda = avance()
                informe('  [%3d %%] %s %s  (%s%s)%s' % (int(100 * f), 'hecho' if ok else 'FALLO', n, hms(time.time() - t0), queda,
                        '' if ok else '  ver ' + reg(n + '.txt')))
    def latido():                                        # cada 5 min, lo que esta en marcha (los pasos largos tardan ~1 h)
        while not acabado.wait(300):
            with cerrojo:
                f, queda = avance()
                informe('  [%3d %%] en marcha: %s  (%s%s)' % (int(100 * f), ' '.join(sorted(en_marcha)), hms(time.time() - t0), queda))
    threading.Thread(target=latido, daemon=True).start()
    try:
        with ThreadPoolExecutor(max_workers=jobs) as ex:
            list(ex.map(uno, falta))
    finally:
        acabado.set()
    if mal: raise SystemExit('fallo algun paso: %s (registros en %s)' % (' '.join(mal), os.path.join(W, 'registro')))

    def post(nombre, cmd, ultimas=1): ejecuta_post(W, C.env, nombre, cmd, informe, ultimas)
    informe('== uniones: UNIONES.PAK y descriptores (pak_union.py)')
    if not uniones_ok:
        bk, pak = os.path.join(W, 'bk'), os.path.join(W, 'pak')
        borra(bk); borra(pak); os.makedirs(bk); os.makedirs(pak)
        for f in glob.glob(os.path.join(W, 'u0', 'BK[0-9]*.DAT')) + glob.glob(os.path.join(W, 'u', 'BK[0-9]*.DAT')):
            enlaza(f, os.path.join(bk, os.path.basename(f)))
        # segunda pasada de la VQ (tools/revq.py; sin nada que hacer si las uniones se convirtieron con el modelo.py de ahora)
        post('revq_bk', py(os.path.join(TOOLS, 'regenera.py'), '--interno', 'revq', os.path.join(bk, 'BK[0-9]*.DAT')))
        # libros VQ reducidos de las texturas pequenas (tools/libros.py, con pvrtex; Rev 2.2)
        post('libros_bk', py(os.path.join(TOOLS, 'libros.py'), os.path.join(bk, 'BK[0-9]*.DAT')))
        C.env['PYTHON_CPU_COUNT'] = str(jobs)
        try: post('pak', py(os.path.join(TOOLS, 'pak_union.py'), bk, pak), 3)
        finally: C.env['PYTHON_CPU_COUNT'] = '1'
        for f in glob.glob(os.path.join(W, 'u0', 'COLBK*.DAT')) + glob.glob(os.path.join(W, 'u', 'COLBK*.DAT')) + \
                 [os.path.join(W, 'u', 'COLLR.DAT')]:
            shutil.copy2(f, D)
        for f in os.listdir(pak): os.replace(os.path.join(pak, f), os.path.join(D, f))
        for f in (os.path.join(W, 'u0', 'BKD.DAT'), os.path.join(W, 'u0', 'SOL.DAT'), os.path.join(W, 'u', 'CURSO.DAT')):
            shutil.copy2(f, D)                           # (CURSO.DAT: el de todos los arboles)
    informe('== uniones de la Contrarreloj: UNIONESTA.PAK y descriptores (pak_union.py --pak=UNIONESTA.PAK)')
    if not hay(D, *UNIONES_TA):
        bk, pak = os.path.join(W, 'bkta'), os.path.join(W, 'pakta')
        borra(bk); borra(pak); os.makedirs(bk); os.makedirs(pak)
        for f in glob.glob(os.path.join(W, 'uta', 'BK[0-9]*.DAT')): enlaza(f, os.path.join(bk, os.path.basename(f)))
        post('libros_ta', py(os.path.join(TOOLS, 'libros.py'), os.path.join(bk, 'BK[0-9]*.DAT')))
        C.env['PYTHON_CPU_COUNT'] = str(jobs)
        try: post('pakta', py(os.path.join(TOOLS, 'pak_union.py'), bk, pak, '--pak=UNIONESTA.PAK'), 3)
        finally: C.env['PYTHON_CPU_COUNT'] = '1'
        for f in glob.glob(os.path.join(W, 'uta', 'COLBK*.DAT')):
            if not os.path.exists(os.path.join(D, os.path.basename(f))): shutil.copy2(f, D)
        for f in os.listdir(pak): os.replace(os.path.join(pak, f), os.path.join(D, f))
        shutil.copy2(os.path.join(W, 'uta', 'CURSOTA.DAT'), D)
    informe('== uniones de los cursos seguidos del OUTRUN: UNIONESR.PAK y descriptores (pak_union.py --pak=UNIONESR.PAK)')
    if not hay(D, *UNIONES_REN):
        bk, pak = os.path.join(W, 'bkren'), os.path.join(W, 'pakren')
        borra(bk); borra(pak); os.makedirs(bk); os.makedirs(pak)
        for f in glob.glob(os.path.join(W, 'uren', 'BK[0-9]*.DAT')): enlaza(f, os.path.join(bk, os.path.basename(f)))
        post('libros_ren', py(os.path.join(TOOLS, 'libros.py'), os.path.join(bk, 'BK[0-9]*.DAT')))
        C.env['PYTHON_CPU_COUNT'] = str(jobs)
        try: post('pakren', py(os.path.join(TOOLS, 'pak_union.py'), bk, pak, '--pak=UNIONESR.PAK'), 3)
        finally: C.env['PYTHON_CPU_COUNT'] = '1'
        for f in os.listdir(pak): os.replace(os.path.join(pak, f), os.path.join(D, f))
        shutil.copy2(os.path.join(W, 'uren', 'CURSOTA.DAT'), D)   # (el mismo que el de uta, con los arboles 290 / 291)
    informe('== etapas: SEGS.PAK y descriptores (pak_union.py --prefijo=SEG; tope = HUECO_ETAPA_MAX de demo/main.c)')
    if not hay(D, 'SEGS.PAK'):
        seg, segpak = os.path.join(W, 'seg'), os.path.join(W, 'segpak')
        borra(seg); borra(segpak); os.makedirs(seg); os.makedirs(segpak)
        for f in glob.glob(os.path.join(D, 'SEG[0-9]*.DAT')): enlaza(f, os.path.join(seg, os.path.basename(f)))
        post('revq_seg', py(os.path.join(TOOLS, 'regenera.py'), '--interno', 'revq', os.path.join(seg, 'SEG[0-9]*.DAT')))
        post('libros_seg', py(os.path.join(TOOLS, 'libros.py'), os.path.join(seg, 'SEG[0-9]*.DAT')))
        post('segpak', py(os.path.join(TOOLS, 'pak_union.py'), seg, segpak, '--pak=SEGS.PAK', '--prefijo=SEG', '--tope=7842'))
        for f in os.listdir(segpak): os.replace(os.path.join(segpak, f), os.path.join(D, f))
    if not hay(D, 'VISO.DAT'):                           # nodos del original en la seccion 0 y la ultima de cada etapa
        post('viso', py(os.path.join(TOOLS, 'conv_viso.py'), iso, D))   # (conv_viso.py: lee SEGnn.DAT y SEGS.PAK)
    if not hay(D, 'REPSEC.DAT'):                         # Rev 2.9.8 P2: corte del reparto del TA por seccion de la PVS
        # (lee SEGnn.DAT y SEGS.PAK; opcional en la demo: por defecto, con REPARTO_SEC y LEJ_SEC a 0, ni se lee. Si
        #  falla no para la conversion: sin el fichero la demo hace lo de siempre; fuera el temporal, que iria al GD-ROM)
        try: post('repsec', py(os.path.join(TOOLS, 'reparto_sec.py'), D))
        except SystemExit as e:
            if os.path.isfile(os.path.join(D, 'REPSEC.DAT.tmp')): os.remove(os.path.join(D, 'REPSEC.DAT.tmp'))
            informe('AVISO: %s; sigue sin REPSEC.DAT (opcional)' % e)
    # (Rev 2.7: sin REFLEJO.DAT: el reflejo del entorno se quito, daba tirones de noche; tools/conv_reflejo.py lo sigue
    #  haciendo a mano para -DCON_REFLEJO)
    # (los coches nuevos de los pasos cocheN; antes solo sin COCHES.DAT: con unos de antes, se quedaban los viejos)
    for f in glob.glob(os.path.join(W, 'coche', 'COCHE[0-9]*.DAT')):
        n = os.path.basename(f)
        if (n in CONSERVA and hay(D, n)) or n in sin: os.remove(f)
        else: os.replace(f, os.path.join(D, n))
    if not hay(D, 'COCHES.DAT'):
        post('coches', py(os.path.join(TOOLS, 'conv_coche.py'), iso, '--todos', D, '--fichas', '99'), 0)   # solo COCHES.DAT

    informe('== segunda pasada de la VQ en los modelos sueltos (revq.py: trafico, personajes, banderero, objetos; no los coches)')
    post('revq', py(os.path.join(TOOLS, 'regenera.py'), '--interno', 'revq', *(os.path.join(D, p) for p in
                    ('TRAF[0-9]*.DAT', 'CHR[0-9]*.DAT', 'BAND*.DAT', 'BO[0-9]*.DAT'))))
    post('libros', py(os.path.join(TOOLS, 'libros.py'), *(os.path.join(D, p) for p in
                      ('TRAF*.DAT', 'CHR[0-9]*.DAT', 'BAND*.DAT', 'BO[0-9]*.DAT'))))
    informe('== version lejana lowpoly de lo grande (tools/lod_grande.py; lo ya hecho no cambia)')
    post('lodgrande', py(os.path.join(TOOLS, 'regenera.py'), '--interno', 'lodgrande', D, os.path.join(W, 'lodgrande')))
    # mipmaps en lo lejano (tools/remip.py, docs/PARIDAD.md): sobre las etapas y uniones ya hechas, una vez (no es
    # idempotente por si solo: cada pasada gastaria otra vez lo minimo de cada fichero). Rev 2.9.9.d: se mira en los
    # ficheros (remipado de SEG00 y BK00), no con una marca en trabajo/ (con etapas o uniones rehechas despues, o los
    # datos de un GD-ROM de antes, la marca mentia); si solo falta una clase, --solo con esa
    rs, rb = remipado(D, 'SEG00.DAT'), remipado(D, 'BK00.DAT')
    if not mipmaps:
        nuevas = ['BK%d' % k for k in range(BK_REQ, NBK) if remipado(D, 'BK%d.DAT' % k) is False]
        if nuevas:
            informe('== mipmaps en las uniones nuevas del arbol 302 (tools/remip.py --solo %s..%s; el resto sin mipmaps)' % (nuevas[0], nuevas[-1]))
            post('remip', py(os.path.join(TOOLS, 'remip.py'), '--datos', D, D, os.path.join(W, 'remip'), '--solo', ','.join(nuevas)))
            borra(os.path.join(W, 'remip'))
    elif not (rs and rb):
        informe('== mipmaps en lo lejano (tools/remip.py)')
        solo = []
        if rs or rb:
            pre = 'BK' if rs else 'SEG'
            solo = ['--solo', ','.join(sorted(f[:-4] for f in os.listdir(D) if f.startswith(pre) and f[len(pre):-4].isdigit() and f.endswith('.DAT')))]
        post('remip', py(os.path.join(TOOLS, 'remip.py'), '--datos', D, D, os.path.join(W, 'remip'), *solo))
        borra(os.path.join(W, 'remip'))
    entrega(D, W, jobs, informe, post, C.env, logo)

    # paso opcional: la tarjeta SPLASH WAVE REMASTER del selector de musica, solo con sus ficheros en extras/
    # (tools/menu_musica.py: parche del MENU.DAT de D, que no se puede rehacer desde cero, y MUS70 / MUS71.ADP)
    import menu_musica
    E = os.path.abspath(extras or os.path.join(os.path.dirname(D), 'extras'))
    fs = [os.path.join(E, f) for f in menu_musica.EXTRAS]
    if all(os.path.isfile(f) for f in fs) and hay(D, 'MENU.DAT'):
        informe('== extras: tarjeta SPLASH WAVE REMASTER en el selector de musica (menu_musica.py, %s)' % E)
        if extras_hechos(D, fs) and not antes: informe('  ya estaba')   # (datos de antes: la ganancia de c2c10, +5 dB)
        else:
            t = os.path.join(W, 'extras'); borra(t)
            post('extras', py(os.path.join(TOOLS, 'menu_musica.py'), os.path.join(D, 'MENU.DAT'), fs[0], fs[1], t), 3)
            for f in ('MUS%d.ADP' % menu_musica.PISTA, 'MUS%d.ADP' % menu_musica.PISTA_AVANCE, 'MENU.DAT'):
                os.replace(os.path.join(t, f), os.path.join(D, f))
            borra(t)
            if hay(D, 'SPFE.DAT'):                       # la fila de mas en "Elige la musica" de OUTRUN2SP (fsp_musica.py)
                post('extras_fsp', py(os.path.join(TOOLS, 'fsp_musica.py'), os.path.join(D, 'SPFE.DAT'),
                                      os.path.join(D, 'MENU.DAT'), fs[1], t), 1)
                os.replace(os.path.join(t, 'SPFE.DAT'), os.path.join(D, 'SPFE.DAT'))
                borra(t)
    else: informe('== extras: sin %s (paso opcional: no se anade la tarjeta SPLASH WAVE REMASTER)' % ' / '.join(fs))
    menu_config(iso, D, W, informe, post)

    # ------------------------------------------------------------ comprobacion
    informe('== comprobacion de %s' % D)
    ok = True
    nec = ['BAND.DAT', 'BAND1.DAT', 'BKD.DAT', 'BO.DAT'] + chrs + \
          'COCHES.DAT COLBK.DAT COLLR.DAT CURSO.DAT EFECTOS.DAT FAROS.DAT FIN.DAT GOVER.DAT HAHUD.DAT HUD.DAT INFARTO.DAT MENU.DAT META.DAT MODOV.DAT MVATTR.VQV MVTS.VQV PARAM.DAT SFX.DAT SEGS.PAK SOL.DAT TAPD.DAT TRAFC.DAT UNIONES.PAK VMU.DAT VOCES.DAT VOCESH.DAT VOCESC.DAT MISION.DAT C2CHUD.DAT C2C.DAT CAMP.DAT CAMPHUD.DAT VOCESM.DAT MJHUD.DAT SALON.DAT TABLERO.DAT CURSOTA.DAT UNIONESTA.PAK UNIONESR.PAK'.split() + ['RC%02d.DAT' % k for k in range(30)] + \
          ['COCHE%02d.DAT' % k for k in range(15)] + ['COCHE%02dL.DAT' % k for k in range(15)] + ['MUS%d.ADP' % k for k in MUSICA] + SP + FINAL + \
          ['TRAFK%d.DAT' % k for k in range(3)] + FIN + TRAF + BO + COLBK + ['SALIDA.DAT', 'CHRPAR.DAT', 'VISO.DAT'] + INFARTO + C2CHUD + CAMP + [BK_ULTIMA]
    for f in sin:
        if os.path.isfile(os.path.join(D, f)): os.remove(os.path.join(D, f))
    for f in nec:
        if f not in sin and not hay(D, f): informe('FALTA %s' % f); ok = False
    if not glob.glob(os.path.join(D, 'HAM[0-9]*.DAT')): informe('FALTA HAMpqq.DAT'); ok = False
    if mipmaps and (remipado(D, 'SEG00.DAT') is not True or remipado(D, 'BK00.DAT') is not True): informe('SIN los mipmaps de remip.py'); ok = False
    ls = sorted(os.listdir(D))
    nseg = sum(1 for f in ls if f.startswith('SEG') and f[3:-4].isdigit() and f.endswith('.DAT'))
    nbk = sum(1 for f in ls if f.startswith('BK') and f[2:-4].isdigit() and f.endswith('.DAT'))
    if nseg != 62: informe('SEG: %d etapas (se esperan 62)' % nseg); ok = False
    if nbk != NBK: informe('BK: %d uniones (se esperan %d)' % (nbk, NBK)); ok = False
    for f in ls:
        if f.startswith('BK') and f[2:-4].isdigit() and f.endswith('.DAT'):
            with open(os.path.join(D, f), 'rb') as h:
                if h.read(4) != b'PAKD': informe('%s no es un descriptor PAKD' % f); ok = False
    grupos = {}
    for f in ls:
        g = f.rsplit('.', 1)[0].rstrip('0123456789'); x = grupos.setdefault(g, [0, 0])
        x[0] += 1; x[1] += os.path.getsize(os.path.join(D, f))
    for g in sorted(grupos): informe('  %-10s %4d ficheros %10.1f MiB' % (g, grupos[g][0], grupos[g][1] / 1048576))
    b = sum(x[1] for x in grupos.values())
    informe('== %d ficheros, %d bytes (%.1f MiB); SEG %d, BK %d; %s' % (len(ls), b, b / 1048576, nseg, nbk, hms(time.time() - t0)))
    if not ok: raise SystemExit('datos incompletos')
    with open(os.path.join(W, 'revision.txt'), 'w') as f: f.write(REVISION + '\n')
    return True

def limpia(W):
    """los intermedios de trabajo/ (no los registros ni la cache)"""
    for x in ('u', 'u0', 'uta', 'bk', 'pak', 'bkta', 'pakta', 'uren', 'bkren', 'pakren', 'seg', 'segpak', 'coche', 'tmp', 'previas'): borra(os.path.join(W, x))

def main():
    a = sys.argv[1:]
    if a and a[0] == '--interno': return interno(a[1:])
    op = {}; pos = []; i = 0
    while i < len(a):
        if a[i] in ('--jobs', '--gdi', '--bin', '--ip', '--extras', '--logo'): op[a[i][2:]] = a[i + 1]; i += 2
        elif a[i] == '--limpia': op['limpia'] = True; i += 1
        else: pos.append(a[i]); i += 1
    if len(pos) < 2: raise SystemExit(__doc__)
    iso, D = pos[0], pos[1]
    W = pos[2] if len(pos) > 2 else ('/dev/shm/or2_regenera' if os.path.isdir('/dev/shm') else
                                      os.path.join(os.path.dirname(os.path.abspath(D)), 'trabajo'))
    jobs = int(op.get('jobs') or os.environ.get('JOBS') or 4)
    regenera(iso, D, W, jobs, extras=op.get('extras'), logo=op.get('logo'))
    if op.get('limpia'): limpia(W)
    if op.get('gdi'):
        import gdi
        if not (op.get('bin') and op.get('ip')): raise SystemExit('--gdi necesita --bin 1ST_READ.BIN y --ip IP.BIN')
        gdi.escribe(op['gdi'], op['bin'], op['ip'], D)

if __name__ == '__main__':
    main()
