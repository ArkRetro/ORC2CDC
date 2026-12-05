"""marcas.py: checkpoints de los pasos de regenera.entrega() y regenera.menu_config() (Rev 3.9.14 (win_fuentes),
docs/WINDOWS_FUENTES.md "Checkpoints").

Cada paso acabado bien deja trabajo/marcas/<grupo>_<n>_<paso>.json con:
 - version: sha1 del script del paso y de los modulos que usa (y de lo que mas le entra: el logo, el texto de la
   matricula, la fuente, el tamano de la ISO...): si cambia el programa o una entrada, el paso se repite;
 - entrada / salida: la huella de la carpeta de datos antes y despues del paso (sha1 del contenido de cada fichero,
   con una cache por tamano y fecha en trabajo/marcas/huellas.json para no releer lo que no cambia).
Se escribe solo al acabar bien (fichero temporal y os.replace). Al relanzar, con la misma carpeta, se busca la cadena de
marcas (version igual, la entrada de cada una = la salida de la anterior) cuya ultima salida es la huella de los datos
de ahora: esos pasos estan hechos y se sigue desde el primero que no. Si los datos han cambiado por otro lado (otra
conversion, ficheros quitados), las marcas no casan y se repiten los pasos (son repetibles: sobre datos ya hechos no
cambian nada)."""
import hashlib, json, os, time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def sha1_fichero(p, trozo=1 << 22):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        while True:
            b = f.read(trozo)
            if not b: break
            h.update(b)
    return h.hexdigest()


def version(scripts, *extra):
    """sha1 de los scripts (nombres en tools/ o rutas) y de los textos extra"""
    h = hashlib.sha1()
    for s in scripts:
        p = Path(s) if os.path.isabs(str(s)) else TOOLS / s
        h.update(p.name.encode() + b'\0')
        h.update(p.read_bytes() if p.is_file() else b'<falta>')
    for x in extra: h.update(b'\0' + str(x).encode('utf-8'))
    return h.hexdigest()


def version_fichero(p):
    """lo que entra de un fichero externo (el logo, la ISO): su sha1 si es pequeno; si no, nombre, tamano y fecha"""
    if not p: return 'ninguno'
    p = Path(p)
    if not p.is_file(): return 'falta:%s' % p
    st = p.stat()
    if st.st_size <= (64 << 20): return 'sha1:' + sha1_fichero(p)
    return 'st:%s:%d:%d' % (p.name, st.st_size, st.st_mtime_ns)


class Marcas:
    def __init__(self, D, W, grupo, informe=print):
        self.D, self.grupo, self.informe = Path(D), grupo, informe
        self.dir = Path(W) / 'marcas'; self.dir.mkdir(parents=True, exist_ok=True)
        self._cache_p = self.dir / 'huellas.json'
        try: self._cache = json.loads(self._cache_p.read_text(encoding='utf-8'))
        except (OSError, ValueError): self._cache = {}

    def huella(self):
        """sha1 de la carpeta de datos: nombre, tamano y sha1 de cada fichero (cache por tamano y fecha)"""
        h = hashlib.sha1(); nueva = {}
        for e in sorted(os.scandir(self.D), key=lambda e: e.name):
            if not e.is_file(): continue
            st = e.stat(); c = self._cache.get(e.name)
            if c and c[0] == st.st_size and c[1] == st.st_mtime_ns: s = c[2]
            else: s = sha1_fichero(e.path)
            nueva[e.name] = [st.st_size, st.st_mtime_ns, s]
            h.update(('%s\0%d\0%s\n' % (e.name, st.st_size, s)).encode('utf-8'))
        self._cache = nueva
        tmp = self._cache_p.with_name(self._cache_p.name + '.tmp')
        tmp.write_text(json.dumps(nueva), encoding='utf-8'); os.replace(tmp, self._cache_p)
        return h.hexdigest()

    def ruta(self, i, nombre):
        return self.dir / ('%s_%02d_%s.json' % (self.grupo, i, nombre))

    def lee(self, i, nombre):
        try: return json.loads(self.ruta(i, nombre).read_text(encoding='utf-8'))
        except (OSError, ValueError): return None

    def escribe(self, i, nombre, ver, entrada, salida, t):
        m = {'grupo': self.grupo, 'paso': nombre, 'orden': i, 'version': ver, 'entrada': entrada, 'salida': salida,
             'segundos': round(t, 1), 'fecha': time.strftime('%Y-%m-%d %H:%M:%S')}
        p = self.ruta(i, nombre); tmp = p.with_name(p.name + '.tmp')
        tmp.write_text(json.dumps(m, indent=1), encoding='utf-8'); os.replace(tmp, p)

    def quita(self, i, nombre):
        try: self.ruta(i, nombre).unlink()
        except FileNotFoundError: pass

    def hechos(self, pasos, ahora):
        """cuantos de los primeros pasos [(nombre, version)] estan hechos sobre los datos de ahora (huella ahora): la
        cadena de marcas seguidas (la entrada de cada una = la salida de la anterior) tiene que acabar en los datos de
        ahora (si no, los datos han cambiado por otro lado: no vale ninguna); de ella, valen las primeras con la version
        de ahora (un paso con otro script o con otras entradas se repite, y los de detras tambien)"""
        cadena, prev = [], None
        for i, (n, v) in enumerate(pasos):
            m = self.lee(i, n)
            if not m or (prev is not None and m.get('entrada') != prev): break
            cadena.append(m.get('version') == v); prev = m.get('salida')
        if not cadena or prev != ahora: return 0
        k = 0
        while k < len(cadena) and cadena[k]: k += 1
        return k

    def ejecuta(self, pasos):
        """pasos: [(nombre, version, funcion)]: hace los que faltan, en orden, y deja su marca al acabar cada uno"""
        ahora = self.huella()
        k = self.hechos([(n, v) for n, v, _ in pasos], ahora)
        if k: self.informe('== %s: %d de %d pasos ya hechos (marcas en %s): %s; %s' % (
            self.grupo, k, len(pasos), self.dir, ' '.join(n for n, _, _ in pasos[:k]), 'sigue en ' + pasos[k][0] if k < len(pasos) else 'todos hechos'))
        for i, (n, v, fn) in enumerate(pasos):
            if i < k: continue
            self.quita(i, n)
            t0 = time.time(); fn(); t = time.time() - t0
            despues = self.huella()
            self.escribe(i, n, v, ahora, despues, t); ahora = despues
        return k
