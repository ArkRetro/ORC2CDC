"""(winfix) riesgos de Windows de los programas de windows/ (outrun2dc.py y, en el Mod, outrun_taxi.py) y de lo que
lanzan, sin Windows ni datos del juego: el preflight cubre todos los scripts que se usan (el cierre de sus imports), solo
dependencias del paquete, nada de shell=True, /dev/null, 'python3' o 'ffmpeg' a pelo, multiprocessing con su guarda y
las rutas largas. Vale igual en la rama integra (clasica) y en mod-integra."""
import ast, os, re, sys, tempfile, unittest
from unittest import mock
import comun
import preflight

REPO = comun.TOOLS.parent
PROGRAMAS = [p for p in (REPO / 'windows' / 'outrun2dc.py', REPO / 'windows' / 'outrun_taxi.py') if p.is_file()]


def locales():
    """{modulo: fichero} de tools/ y tools/ps2/"""
    T = comun.TOOLS
    r = {f[:-3]: T / f for f in os.listdir(T) if f.endswith('.py')}
    r.update({'ps2.' + f[:-3]: T / 'ps2' / f for f in os.listdir(T / 'ps2') if f.endswith('.py')})
    return r


def cierre():
    """los modulos de tools/ que pueden usar los programas de Windows: los scripts que lanzan regenera.py y los
    programas de windows/ ('x.py' en su codigo), los que importan estos, y todo lo que importan"""
    loc = locales()
    ent = {m for m in ('regenera', 'gdi', 'preflight', 'pak_union', 'musica_frec', 'retrocars') if m in loc}
    for f in [comun.TOOLS / 'regenera.py'] + PROGRAMAS:
        s = f.read_text(encoding='utf-8')
        ent |= {m for m in re.findall(r"'([a-z_0-9]+)\.py'", s) if m in loc}
        ent |= {m for m in re.findall(r'^\s*import ([a-z_0-9]+)', s, re.M) if m in loc}
    vis, pila = set(), list(ent)
    while pila:
        m = pila.pop()
        if m in vis: continue
        vis.add(m)
        for n in ast.walk(ast.parse(loc[m].read_text(encoding='utf-8'))):
            if isinstance(n, ast.Import): pila += [a.name for a in n.names if a.name in loc]
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                pila += [x for x in [n.module] + [n.module + '.' + a.name for a in n.names] if x in loc]
    return {m: loc[m] for m in vis}


class Paquete(unittest.TestCase):
    def test_preflight_cubre_el_cierre(self):
        """si falta un script que se importa a las horas, el preflight lo dice en segundos (antes faltaban edificios.py,
        retrocars.py, retrocars_graf.py y lo que importan)"""
        rel = {os.path.relpath(f, comun.TOOLS).replace(os.sep, '/') for f in cierre().values()}
        self.assertEqual(sorted(rel - set(preflight.SCRIPTS)), [])

    def test_dependencias(self):
        """solo la biblioteca estandar, numpy, scipy, Pillow e imageio-ffmpeg (lo que lleva el paquete)"""
        ok = set(sys.stdlib_module_names) | {'numpy', 'scipy', 'PIL', 'imageio_ffmpeg'} | {m.split('.')[0] for m in locales()}
        mal = []
        for m, f in cierre().items():
            t = ast.parse(f.read_text(encoding='utf-8'))
            opcional = set()                                 # (los de un try con except ImportError: si no estan, nada)
            for n in ast.walk(t):
                if isinstance(n, ast.Try) and any(isinstance(h.type, ast.Name) and h.type.id in ('ImportError', 'ModuleNotFoundError')
                                                  for h in n.handlers):
                    opcional |= {id(x) for b in n.body for x in ast.walk(b)}
            for n in ast.walk(t):
                if id(n) in opcional: continue
                ms = [a.name for a in n.names] if isinstance(n, ast.Import) else \
                     [n.module] if isinstance(n, ast.ImportFrom) and n.module and n.level == 0 else []
                mal += ['%s: %s' % (f.name, x) for x in ms if x.split('.')[0] not in ok]
        # (Rev 2.15.77) solo al fabricar el modelo del DeLorean (ya hecho, en el paquete cifrado): lo importan sus funciones al
        # llamarlas, nunca el modulo, y el programa de Windows no las llama
        dl = ast.parse((comun.TOOLS / 'conv_delorean.py').read_text(encoding='utf-8'))
        self.assertNotIn('fast_simplification', [a.name for n in dl.body if isinstance(n, ast.Import) for a in n.names])
        mal = [x for x in mal if x != 'conv_delorean.py: fast_simplification']
        self.assertEqual(mal, [])

    def test_llamadas_externas(self):
        """nada de shell=True, /dev/null, 'python3' ni 'ffmpeg' / 'cc' a pelo en lo que corre en Windows (sys.executable,
        nativo.ffmpeg(), nativo.programa(); 'cc' solo en nativo.py, que en Windows no compila)"""
        mal = []
        fs = list(cierre().values()) + PROGRAMAS
        for f in fs:
            for i, l in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
                c = l.split('#', 1)[0]
                if 'shell=True' in c or "'/dev/null'" in c or re.search(r"""\[\s*['"]python3?['"]""", c) or \
                   re.search(r"""\[\s*['"]ffmpeg['"]""", c) or (re.search(r"""\[\s*['"]cc['"]""", c) and f.name != 'nativo.py'):
                    mal.append('%s:%d: %s' % (f.name, i, l.strip()))
        self.assertEqual(mal, [])

    def test_multiprocessing_con_guarda(self):
        """en Windows los procesos de multiprocessing arrancan de cero (spawn): el script que los crea tiene que llevar
        la guarda if __name__ == '__main__'"""
        mal = []
        for m, f in cierre().items():
            s = f.read_text(encoding='utf-8')
            if re.search(r'\bPool\(|ProcessPoolExecutor\(', s) and "if __name__ == '__main__'" not in s: mal.append(f.name)
        self.assertEqual(mal, [])


class Rutas(unittest.TestCase):
    def test_ruta_larga(self):
        corta = 'C:\\OutRun\\OutRunMod_Taxi'
        larga = 'C:\\' + '\\'.join(['carpeta con un nombre muy largo %02d' % k for k in range(6)]) + '\\OutRunMod_Taxi'
        self.assertIsNone(preflight.ruta_larga(corta, win=True))
        self.assertIn('demasiado larga', preflight.ruta_larga(larga, win=True))
        self.assertIsNone(preflight.ruta_larga(larga, win=False))       # (en Linux no hay limite)

    def test_ruta_larga_en_el_preflight(self):
        c = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(preflight, 'WIN', True), \
             mock.patch.object(preflight, 'ruta_larga', lambda car, win=True, que='x': 'demasiado larga %s' % que):
            with mock.patch.object(preflight, '_escritura', lambda *a: None): preflight.carpeta(c, d, 0)
        self.assertTrue(any(e == 'MAL' and 'demasiado larga' in t for e, t in c), c)


if __name__ == '__main__':
    unittest.main()
