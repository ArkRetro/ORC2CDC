"""preflight.py: comprobaciones de segundos antes de las horas de conversion (Rev 3.9.14 (win_fuentes), docs/WINDOWS_FUENTES.md).

windows/outrun2dc.py (y windows/outrun_taxi.py en el Mod) lo llaman antes de tools/regenera.py; con --solo-preflight
solo esto. Cada comprobacion devuelve una linea; si alguna falla, comprueba() lanza Preflight con TODAS las que
fallan (que, donde y por que), sin empezar la conversion:
 - Python y modulos: numpy, scipy, Pillow (con FreeType), imageio-ffmpeg y su ffmpeg (que arranca: -version);
 - las fuentes del paquete (tools/fuentes.py: existen, son las esperadas por sha1, abren y dibujan texto) y, en el
   Mod con la ISO, la del sistema que no se puede llevar (Segoe UI Emoji de tools/menu_allwant.py);
 - las partes nativas: con OR2_NATIVO (el paquete de Windows) pvs.dll, visible.dll, reflejo.dll, musica.exe y
   pvrtex.exe (en Windows se cargan las dll y se lanzan los exe); sin el, los .c de tools/c y un compilador (cc);
 - los recursos de tools/: los scripts de los pasos (que compilan), ps2/, decor_tabla.h;
 - el logo de las vallas (si lo hay): un PNG que se abre;
 - la ISO: SLES_539.98 y SYSTEM.CNF (BOOT2, VER, VMODE; se registran; VER distinta de 1.02 o VMODE distinto de PAL,
   AVISO);
 - la carpeta de salida: espacio libre (unos 4 GB, menos lo ya convertido), que admite escritura, nombres con espacios
   y Unicode, y renombrar (os.replace) encima de un fichero; la carpeta temporal del sistema, igual. En Windows, que la
   ruta se pueda escribir en la pagina de codigos ANSI (los .exe de mingw, musica y pvrtex, reciben las rutas asi)."""
import os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
WIN = sys.platform == 'win32'
GB = 1 << 30
NATIVOS = ['pvs.dll', 'visible.dll', 'reflejo.dll', 'musica.exe', 'pvrtex.exe']
# los scripts que lanzan regenera.regenera() / entrega() / menu_config() (si falta uno, se sabria a las horas)
SCRIPTS = ['regenera.py', 'gdi.py', 'nativo.py', 'fuentes.py', 'marcas.py', 'conv_union.py', 'conv_coche.py', 'conv_menu.py',
           'conv_hud.py', 'conv_vmu.py', 'conv_modo_video.py', 'conv_sonido.py', 'conv_video.py', 'conv_efectos.py',
           'conv_faros.py', 'conv_chr.py', 'conv_param.py', 'conv_meta.py', 'conv_salida.py', 'conv_infarto.py',
           'conv_fin.py', 'conv_sp.py', 'conv_final.py', 'conv_bo.py', 'conv_trafico.py', 'conv_mision.py', 'conv_c2c.py',
           'conv_camp.py', 'conv_salon.py', 'conv_tablero.py', 'conv_viso.py', 'reparto_sec.py', 'pak_union.py', 'revq.py',
           'libros.py', 'lod_grande.py', 'remip.py', 'aligera.py', 'cielos_bk.py', 'pvs_nodo_entero.py', 'vallas.py',
           'matricula.py', 'conv_cascadas.py', 'pvs_original.py', 'sombra_ruta.py', 'lamparas_tunel.py', 'luz_horneada.py', 'menu_musica.py',
           'fsp_musica.py', 'musica_frec.py', 'menu_config.py', 'vq.py', 'modelo.py', 'pvs.py', 'vram.py', 'ps2/iso.py', 'ps2/assets.py',
           # (winfix) el resto de lo que importan (tools/pruebas/test_preflight_windows.py comprueba el cierre) y los pasos
           # nuevos: edificios.py (paso 11 de regenera.entrega) y la tabla de coches de RetroCars (windows/outrun_taxi.py)
           # (Rev 2.15.82) MADRID DREAM
           'madrid.py', 'madrid_traza.py', 'madrid_mon.py', 'madrid_mon2.py', 'madrid_calle.py', 'madrid_union.py', 'madrid_tex.py', 'madrid_tex2.py', 'madrid_tex3.py', 'zdef.py', 'grupos_nodos.py', 'conv_tramo.py',
           'edificios.py', 'retrocars.py', 'retrocars_graf.py', 'titulo_retrocars.py', 'menu_coche.py', 'menu_allwant.py',
           'salon_coche.py',
           # (Rev 2.15.45) la vaina de carreras (windows/outrun_taxi.py vaina): la de serie y el conversor del disco de Racer
           'vaina_comun.py', 'vaina_serie.py', 'conv_vaina.py',
           # (Rev 2.15.46) el sonido de la vaina (--vaina-audio): VSFX.DAT de un audio del usuario
           'vaina_sonido.py', 'vaina_silbidos.py', 'vaina_despegue.py', 'sp_tarjetas.py', 'vaina_niveles.py', 'v8_sintetico.py', 'delorean_sonido.py', 'vaina_emblema.py', 'menu_tema.py', 'ecto1_extras.py', 'ecto1_piezas.py',
           'conv_stl_coche.py', 'visor_coche_ord7.py', 'stl_malla.py', 'stl_interior.py', 'cielo_tramado.py', 'conv_coli.py',
           'conv_sprani.py', 'conv_tramo.py', 'grupos_nodos.py', 'lod_veg.py', 'rehace_pvs.py', 'preflight.py',
           # (Rev 2.15.75) RetroCars desde la ISO de PS2: el paquete cifrado y el montaje
           'paquete_rc.py', 'retrocars_iso.py', 'conv_crazytaxi.py', 'crazytaxi_lee.py', 'conv_axel.py', 'delorean_camara.py', 'ecto1_camara.py', 'ecto1_caja.py',
           'conv_bloste.py', 'movil_cabina.py',
           'bloste_cabina.py', 'conv_delorean.py', 'delorean_atlas.py', 'delorean_cabina.py', 'delorean_carroceria.py', 'delorean_exterior.py',
           'delorean_lofting.py', 'delorean_luces.py', 'delorean_luz.py', 'delorean_mapas.py', 'ecto1_cabina.py', 'ecto1_capo.py',
           'ps2/gs.py', 'ps2/mips.py', 'ps2/stage.py', 'ps2/tex.py', 'ps2/vif.py']
RECURSOS = ['decor_tabla.h', 'madrid_vis.bin']
NOMBRE_PRUEBA = 'prueba ñandú €  日本 (preflight).tmp'
# (winfix) lo mas largo que se escribe dentro de la carpeta de salida (<carpeta>/OutRunMod_Taxi o OutRun2DC), medido en
# la conversion entera con margen: trabajo/marcas/<grupo>_NN_<paso>.json, trabajo/registro/<paso>.txt, los temporales
# de los pasos (trabajo/<paso>/ent_UNIONESTA.PAK/BKnnn.DAT.tmp) y la cache
RUTA_DENTRO = 100
MAX_PATH = 260                                           # (Windows sin LongPathsEnabled; los .exe de mingw, siempre)


class Preflight(SystemExit):
    pass


def _ok(c, txt): c.append(('ok', txt))
def _mal(c, txt): c.append(('MAL', txt))
def _aviso(c, txt): c.append(('AVISO', txt))


def modulos(c):
    _ok(c, 'Python %s (%s)' % (sys.version.split()[0], sys.executable))
    for m in ('numpy', 'scipy', 'PIL', 'imageio_ffmpeg'):
        try:
            mod = __import__(m); _ok(c, '%s %s' % (m, getattr(mod, '__version__', '?')))
        except Exception as e:                           # (imageio-ffmpeg: obligatorio en el paquete de Windows; en Linux
            if m == 'imageio_ffmpeg' and not (WIN or os.environ.get('OR2_NATIVO')):   # vale el ffmpeg del sistema)
                _aviso(c, 'sin el modulo imageio_ffmpeg: se usa el ffmpeg del sistema')
            else: _mal(c, 'falta el modulo %s: %s' % (m, e))
    try:
        from PIL import features
        if features.check('freetype2'): _ok(c, 'Pillow con FreeType %s' % features.version('freetype2'))
        else: _mal(c, 'Pillow sin FreeType: no puede dibujar las fuentes TrueType (tools/fuentes.py)')
    except Exception as e: _mal(c, 'Pillow: %s' % e)
    try:
        import nativo
        ff = nativo.ffmpeg()
        r = subprocess.run([ff, '-version'], capture_output=True, timeout=60)
        if r.returncode: _mal(c, 'ffmpeg (%s) no arranca: salida %d' % (ff, r.returncode))
        else: _ok(c, 'ffmpeg: %s (%s)' % (ff, r.stdout.decode('utf-8', 'replace').split('\n')[0][:60]))
    except Exception as e: _mal(c, 'ffmpeg: %s' % e)


def fuentes_paquete(c, mod=False, con_iso=True):
    try:
        import fuentes
        for n, p, h, t in fuentes.comprueba(): _ok(c, 'fuente %s (%s, sha1 %s..., texto %s)' % (n, p, h[:10], t))
    except Exception as e: _mal(c, 'fuente: %s: %s' % (type(e).__name__, e))
    if mod and con_iso:
        try:
            import menu_allwant
            p = menu_allwant.ruta_emoji(); f = fuentes.carga_ruta(p, 64)
            if not f.getbbox('\U0001F695'): raise ValueError('no dibuja el taxi')
            _ok(c, 'fuente del sistema del Mod (ALL I WANT, tools/menu_allwant.py): %s' % p)
        except ImportError: pass
        except Exception as e:                           # (en Windows tiene que estar; fuera, la PAUSA no se pondria)
            (_mal if WIN else _aviso)(c, 'fuente del sistema del Mod (Segoe UI Emoji, ALL I WANT de tools/menu_allwant.py, '
                                         'que usa la PAUSA de tools/menu_config.py): %s' % e)


def nativos(c, d=None):
    d = d or os.environ.get('OR2_NATIVO')
    if d:
        for n in NATIVOS:
            p = Path(d) / n
            if not p.is_file(): _mal(c, 'falta %s (paquete incompleto)' % p); continue
            with open(p, 'rb') as f: cab = f.read(2)
            if cab != b'MZ': _mal(c, '%s no es un ejecutable de Windows' % p); continue
            if WIN and n.endswith('.dll'):
                try:
                    import ctypes; ctypes.CDLL(str(p)); _ok(c, '%s (se carga)' % p)
                except OSError as e: _mal(c, '%s no se carga: %s' % (p, e))
            elif WIN and n.endswith('.exe'):
                try:
                    subprocess.run([str(p)], capture_output=True, timeout=60); _ok(c, '%s (arranca)' % p)
                except Exception as e: _mal(c, '%s no arranca: %s' % (p, e))
            else: _ok(c, '%s (%d KB; en Windows se carga)' % (p, p.stat().st_size // 1024))
    else:
        for n in ('pvs.c', 'visible.c', 'musica.c', 'reflejo.c'):
            p = TOOLS / 'c' / n
            (_ok if p.is_file() else _mal)(c, ('%s' if p.is_file() else 'falta %s') % p)
        cc = shutil.which('cc')
        (_ok if cc else _mal)(c, 'compilador de C: %s' % cc if cc else 'sin compilador de C (cc) ni OR2_NATIVO')


def recursos(c):
    mal = []
    for s in SCRIPTS:
        p = TOOLS / s
        if not p.is_file(): mal.append('falta %s' % p); continue
        try: compile(p.read_bytes(), str(p), 'exec')
        except SyntaxError as e: mal.append('%s: %s' % (p, e))
    for r in RECURSOS:                                   # (en el paquete, en tools/; en el repositorio, en demo/)
        if not ((TOOLS / r).is_file() or (TOOLS.parent / 'demo' / r).is_file()): mal.append('falta %s' % (TOOLS / r))
    if mal:
        for m in mal: _mal(c, m)
    else: _ok(c, 'tools/: %d scripts y %d recursos (%s)' % (len(SCRIPTS), len(RECURSOS), TOOLS))


def logo(c, ruta):
    if not ruta: _ok(c, 'logo de las vallas: ninguno (solo se quitan las vallas)'); return
    try:
        from PIL import Image
        with Image.open(ruta) as im: im.load(); _ok(c, 'logo %s (%dx%d %s)' % (ruta, im.size[0], im.size[1], im.mode))
    except Exception as e: _mal(c, 'el logo %s no se abre: %s' % (ruta, e))


def system_cnf(iso):
    """{'BOOT2':..., 'VER':..., 'VMODE':...} del SYSTEM.CNF de la ISO, y la lista de ficheros de la raiz"""
    from ps2.iso import Iso
    i = Iso(iso)
    try:
        fich = set(i.fich)
        if 'SYSTEM.CNF' not in i.fich: return None, fich
        o, s = i.fich['SYSTEM.CNF']; cnf = bytes(i.m[o:o + s]).decode('latin1')
    finally:
        i.m.close(); i.f.close()
    d = {}
    for l in cnf.splitlines():
        if '=' in l: k, v = l.split('=', 1); d[k.strip().upper()] = v.strip()
    return d, fich


def iso(c, ruta):
    if not ruta: return
    if not os.path.isfile(ruta): _mal(c, 'no esta la ISO: %s' % ruta); return
    try: d, fich = system_cnf(ruta)
    except Exception as e: _mal(c, 'no se puede leer la ISO %s: %s' % (ruta, e)); return
    if d is None or 'SLES_539.98' not in fich:
        _mal(c, 'la ISO %s no es OutRun 2006 Coast 2 Coast PAL (SLES-53998): %s' % (ruta, 'sin SYSTEM.CNF' if d is None else 'sin SLES_539.98')); return
    txt = 'BOOT2 = %s, VER = %s, VMODE = %s' % (d.get('BOOT2', '?'), d.get('VER', '?'), d.get('VMODE', '?'))
    if 'SLES_539.98' not in d.get('BOOT2', ''): _mal(c, 'ISO %s: SYSTEM.CNF no arranca SLES_539.98 (%s)' % (ruta, txt)); return
    _ok(c, 'ISO %s (%.2f GB): SYSTEM.CNF %s' % (ruta, os.path.getsize(ruta) / GB, txt))
    if d.get('VER') != '1.02': _aviso(c, 'la ISO no es la version 1.02 (VER = %s); los conversores estan hechos para la 1.02' % d.get('VER'))
    if d.get('VMODE', 'PAL') != 'PAL': _aviso(c, 'la ISO no es PAL (VMODE = %s)' % d.get('VMODE'))


def _escritura(c, d, que):
    try:
        d = Path(d); d.mkdir(parents=True, exist_ok=True)
        sub = d / ('preflight con espacios ñ %d' % os.getpid()); sub.mkdir(exist_ok=True)
        p = sub / NOMBRE_PRUEBA; q = sub / (NOMBRE_PRUEBA + '.2')
        datos = os.urandom(1 << 16)
        p.write_bytes(datos); q.write_bytes(b'x'); os.replace(p, q)
        if q.read_bytes() != datos: raise OSError('lo leido no es lo escrito')
        if NOMBRE_PRUEBA + '.2' not in os.listdir(sub): raise OSError('el nombre Unicode no vuelve igual de os.listdir')
        q.unlink(); sub.rmdir()
        _ok(c, '%s %s: escritura, os.replace y nombres Unicode con espacios' % (que, d))
    except Exception as e: _mal(c, '%s %s: no admite escritura o nombres Unicode: %s: %s' % (que, d, type(e).__name__, e))
    if WIN:
        try: str(d).encode('mbcs', 'strict')
        except UnicodeEncodeError:
            _mal(c, '%s %s: la ruta tiene caracteres fuera de la pagina de codigos de Windows; los programas nativos '
                 '(musica.exe, pvrtex.exe) no la abririan: elige una carpeta con otro nombre' % (que, d))


def ruta_larga(car, win=WIN, que='la carpeta de salida'):
    """(winfix) el texto del problema si en Windows las rutas de dentro de car pasarian de MAX_PATH (los programas
    nativos, musica.exe y pvrtex.exe de mingw, no abren rutas mas largas aunque Windows tenga LongPathsEnabled); None
    si no"""
    n = len(os.path.abspath(str(car))) + 1 + RUTA_DENTRO
    if win and n >= MAX_PATH:
        return ('la ruta de %s es demasiado larga (%d caracteres): con lo que se crea dentro pasaria de los %d de '
                'Windows; elige una carpeta mas corta (por ejemplo C:\\OutRun)' % (que, len(os.path.abspath(str(car))), MAX_PATH))
    return None


def carpeta(c, car, necesita_gb=4.0):
    if not car: return
    larga = ruta_larga(car)
    if larga: _mal(c, larga)
    car = Path(car); car.mkdir(parents=True, exist_ok=True)
    libre = shutil.disk_usage(car).free / GB
    D = car / 'trabajo' / 'datos'
    hecho = sum(f.stat().st_size for f in D.iterdir() if f.is_file()) / GB if D.is_dir() else 0
    if libre + hecho < necesita_gb:
        _mal(c, 'solo hay %.1f GB libres en %s (y %.1f GB ya convertidos); hacen falta unos %.0f GB' % (libre, car, hecho, necesita_gb))
    else: _ok(c, 'espacio: %.1f GB libres en %s (%.1f GB ya convertidos)' % (libre, car, hecho))
    _escritura(c, car / 'trabajo', 'carpeta de trabajo')
    _escritura(c, tempfile.gettempdir(), 'carpeta temporal')
    larga = ruta_larga(Path(tempfile.gettempdir()) / ('x' * 20), que='la carpeta temporal (TEMP)')   # (libros.py, musica_frec.py)
    if larga: _mal(c, larga)


def comprueba(iso_=None, car=None, logo_=None, nativo=None, mod=False, necesita_gb=4.0, informe=print, ficheros=()):
    """todas las comprobaciones; lanza Preflight si alguna falla. Devuelve [(estado, texto)]. ficheros: otros que
    tienen que estar (el 1ST_READ.BIN y el IP.BIN del paquete)"""
    t0 = time.time(); c = []
    for f in ficheros:
        if os.path.isfile(f) and os.path.getsize(f) > 0: _ok(c, '%s (%d KB)' % (f, os.path.getsize(f) // 1024))
        else: _mal(c, 'falta %s (paquete incompleto)' % f)
    modulos(c); fuentes_paquete(c, mod, bool(iso_)); nativos(c, nativo); recursos(c); logo(c, logo_); iso(c, iso_)
    carpeta(c, car, necesita_gb)
    informe('== preflight (%.1f s)' % (time.time() - t0))
    for e, t in c: informe('  [%s] %s' % (e, t))
    mal = [t for e, t in c if e == 'MAL']
    if mal:
        raise Preflight('el preflight ha encontrado %d problema(s); no se empieza la conversion:\n  - %s' % (len(mal), '\n  - '.join(mal)))
    return c


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='preflight de la conversion (sin convertir nada)')
    ap.add_argument('--iso'); ap.add_argument('--carpeta'); ap.add_argument('--logo'); ap.add_argument('--mod', action='store_true')
    a = ap.parse_args()
    comprueba(a.iso, a.carpeta, a.logo, mod=a.mod)
