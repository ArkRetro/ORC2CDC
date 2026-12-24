"""fuentes.py: las fuentes TrueType de los conversores, sin depender de las del sistema (Rev 3.9.14 (win_fuentes), docs/WINDOWS_FUENTES.md).

Hasta la Rev 3.9.14, tools/matricula.py abria '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', que solo existe
en Linux: en Windows, Pillow fallaba con "OSError: cannot open resource" en el paso 5 de regenera.entrega(), despues
de unas 17 horas de conversion. Ahora las fuentes van en el repositorio y en el paquete de Windows (tools/fuentes/,
con su LICENSE; windows/construye.sh copia la carpeta) y se cargan desde aqui:

 - cargar(nombre, tam): la ImageFont.FreeTypeFont de tools/fuentes/<nombre> a ese tamano. Se lee el fichero entero
   (Path.read_bytes) y Pillow la abre desde un io.BytesIO: no queda ningun descriptor de fichero abierto (en Windows,
   un fichero abierto no se puede borrar ni mover) y la ruta no pasa por FreeType (que en Windows no entiende rutas
   Unicode fuera de la pagina de codigos ANSI). Cache LRU limitada por (fichero, tamano): miles de render reutilizan la
   misma fuente sin crecer en memoria.
 - ruta(nombre): la ruta del fichero (pathlib, respecto a este modulo: vale en el repositorio, en el paquete de
   Windows, que copia tools/ a programa/tools/, y en WSL). Si no esta: FuenteNoEncontrada con la ruta exacta (nada de
   load_default ni de otras fuentes: una fuente distinta cambiaria los bytes de las texturas).
 - sistema(nombre, ...): una fuente del sistema que no se puede redistribuir (la Segoe UI Emoji de Windows del Mod,
   tools/menu_allwant.py): busca en %WINDIR%\\Fonts, en las fuentes del usuario y en /mnt/c/Windows/Fonts (WSL), o en
   la variable de entorno que se le diga; si no esta, FuenteNoEncontrada con todas las rutas probadas.
 - comprueba(): el preflight (windows/outrun2dc.py --solo-preflight): cada fuente del paquete abre y dibuja texto.
OR2_FUENTES=<carpeta>: otra carpeta en vez de tools/fuentes (pruebas)."""
import functools, hashlib, io, os, sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parent / 'fuentes'
# las fuentes que llevan el repositorio y el paquete: nombre -> sha1 (la misma DejaVu Sans Bold 2.37 de
# fonts-dejavu-core con la que se hicieron las matriculas hasta la Rev 3.9.14: mismos bytes en las texturas)
PAQUETE = {'DejaVuSans-Bold.ttf': '0298a9683ea927e703857d9f0359763ba84db137'}
CACHE_MAX = 32                                                   # (fichero, tamano) distintos a la vez


class FuenteNoEncontrada(FileNotFoundError):
    """falta una fuente: el mensaje lleva la ruta exacta (o las rutas probadas)"""


def carpeta():
    d = os.environ.get('OR2_FUENTES')
    return Path(d) if d else CARPETA


def ruta(nombre):
    p = carpeta() / nombre
    if not p.is_file():
        raise FuenteNoEncontrada('falta la fuente %s (tools/fuentes.py): %s no existe; el paquete o el repositorio '
                                 'estan incompletos (tools/fuentes/ tiene que ir junto a tools/fuentes.py)' % (nombre, p))
    return p


@functools.lru_cache(maxsize=CACHE_MAX)
def _datos(p):
    """los bytes del fichero (uno por fichero; read_bytes abre y cierra)"""
    return Path(p).read_bytes()


@functools.lru_cache(maxsize=CACHE_MAX)
def _fuente(p, tam):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(io.BytesIO(_datos(p)), tam)
    except OSError as e:
        raise OSError('%s (fuente %s, tamano %s)' % (e, p, tam)) from e


def cargar(nombre, tam):
    """ImageFont.FreeTypeFont de tools/fuentes/<nombre> a tam puntos (cache LRU por fichero y tamano)"""
    return _fuente(str(ruta(nombre)), int(tam))


def carga_ruta(p, tam):
    """lo mismo con una ruta cualquiera (las fuentes del sistema de sistema())"""
    p = Path(p)
    if not p.is_file(): raise FuenteNoEncontrada('falta la fuente %s' % p)
    return _fuente(str(p), int(tam))


def limpia_cache():
    _fuente.cache_clear(); _datos.cache_clear()


def info_cache():
    return {'fuentes': _fuente.cache_info(), 'datos': _datos.cache_info()}


def sha1(p):
    return hashlib.sha1(Path(p).read_bytes()).hexdigest()


def dirs_sistema():
    """carpetas de fuentes de Windows: %WINDIR%\\Fonts, las del usuario y, en WSL, las del Windows de /mnt/c"""
    ds = []
    for v in ('WINDIR', 'SYSTEMROOT'):
        if os.environ.get(v): ds.append(Path(os.environ[v]) / 'Fonts')
    if os.environ.get('LOCALAPPDATA'): ds.append(Path(os.environ['LOCALAPPDATA']) / 'Microsoft' / 'Windows' / 'Fonts')
    if sys.platform == 'win32': ds.append(Path('C:/Windows/Fonts'))
    ds.append(Path('/mnt/c/Windows/Fonts'))
    vistos, res = set(), []
    for d in ds:
        k = str(d).lower()
        if k not in vistos: vistos.add(k); res.append(d)
    return res


def sistema(nombre, variable=None):
    """ruta de una fuente del sistema que no se puede redistribuir (no va en el paquete); FuenteNoEncontrada con las
    rutas probadas si no esta"""
    probadas = []
    if variable and os.environ.get(variable):
        p = Path(os.environ[variable]); probadas.append(p)
        if p.is_file(): return p
    for d in dirs_sistema():
        for n in (nombre, nombre.lower(), nombre.upper()):
            p = d / n
            if p not in probadas: probadas.append(p)
            if p.is_file(): return p
    raise FuenteNoEncontrada('falta la fuente del sistema %s; probadas: %s%s' % (
        nombre, ', '.join(str(p) for p in probadas), ' (o la variable %s con su ruta)' % variable if variable else ''))


def comprueba(nombres=None, texto='BL-05-TE'):
    """preflight: cada fuente del paquete (o las de nombres) existe, es la esperada (sha1), abre y dibuja texto.
    Devuelve [(nombre, ruta, sha1, ancho x alto del texto)]; lanza FuenteNoEncontrada / OSError / ValueError."""
    from PIL import Image, ImageDraw
    res = []
    for n in (nombres or sorted(PAQUETE)):
        p = ruta(n); h = sha1(p)
        if n in PAQUETE and h != PAQUETE[n]:
            raise ValueError('la fuente %s no es la esperada (sha1 %s, se espera %s)' % (p, h, PAQUETE[n]))
        f = cargar(n, 100)
        bb = f.getbbox(texto)
        im = Image.new('L', (bb[2] + 8, bb[3] + 8)); ImageDraw.Draw(im).text((4, 4), texto, font=f, fill=255)
        if im.getbbox() is None or bb[2] - bb[0] <= 0:
            raise ValueError('la fuente %s no dibuja "%s"' % (p, texto))
        res.append((n, str(p), h, '%dx%d' % (bb[2] - bb[0], bb[3] - bb[1])))
    return res


if __name__ == '__main__':
    for n, p, h, t in comprueba(): print('%s: %s sha1 %s, "BL-05-TE" a 100 pt: %s' % (n, p, h, t))
