"""el entorno de Windows simulado: /usr/share/fonts no existe. Con la matricula de la Rev 3.9.14 (FUENTE en
/usr/share/fonts) sale el mismo error de las 17 h ("OSError: cannot open resource"); con la de ahora, no."""
import os, subprocess, sys, unittest, importlib.util, tempfile
from pathlib import Path
from unittest import mock
import comun

REPO = comun.TOOLS.parent
VIEJA = '8a419b0'                                        # integra, Rev 3.9.14 (la del paquete que fallo era la 3.9.7)


def sin_usr_share():
    """parches: FreeType no puede abrir nada bajo /usr/share/fonts (como en Windows, donde esa ruta no existe) y
    os.path tampoco lo ve"""
    from PIL import ImageFont
    real = ImageFont.core.getfont
    def getfont(fuente, *a, **k):
        if isinstance(fuente, (str, bytes, os.PathLike)) and os.fsdecode(fuente).replace('\\', '/').startswith('/usr/share/fonts'):
            raise OSError('cannot open resource')
        return real(fuente, *a, **k)
    ex, isf = os.path.exists, os.path.isfile
    no = lambda p: str(p).replace('\\', '/').startswith('/usr/share/fonts')
    return [mock.patch.object(ImageFont.core, 'getfont', getfont),
            mock.patch('os.path.exists', lambda p: False if no(p) else ex(p)),
            mock.patch('os.path.isfile', lambda p: False if no(p) else isf(p))]


def carga(nombre, fuente):
    spec = importlib.util.spec_from_file_location(nombre, fuente)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


class Windows(unittest.TestCase):
    def setUp(self):
        self.parches = sin_usr_share()
        for p in self.parches: p.start()

    def tearDown(self):
        for p in self.parches: p.stop()

    def test_antes_falla(self):
        try:
            src = subprocess.run(['git', '-C', str(REPO), 'show', '%s:tools/matricula.py' % VIEJA], capture_output=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError): self.skipTest('sin git o sin el commit %s' % VIEJA)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'matricula_vieja.py'; f.write_bytes(src)
            vieja = carga('matricula_vieja', f)
        self.assertTrue(vieja.FUENTE.startswith('/usr/share/fonts'))
        with self.assertRaises(OSError) as e: vieja.pinta(comun.matricula_sintetica(), 'BL-05-TE')
        self.assertIn('cannot open resource', str(e.exception))       # (el error de los dos usuarios)

    def test_ahora_no_falla(self):
        import matricula
        a = comun.matricula_sintetica()
        b = matricula.pinta(a, 'BL-05-TE')
        self.assertIsNotNone(b); self.assertEqual(b.shape, a.shape); self.assertTrue((b != a).any())
        self.assertFalse(os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))   # (el parche funciona)

    def test_sombra_sin_fallback(self):
        src = (comun.TOOLS / 'sombra_ruta.py').read_text(encoding='utf-8')
        self.assertNotIn('/usr/share/fonts', src)
        self.assertNotIn('except Exception: fnt', src)

    def test_ninguna_ruta_de_fuentes_del_sistema(self):
        # en tools/ ningun script abre fuentes por una ruta fija de Linux o de Windows (salvo fuentes.py, que busca la
        # que no se puede redistribuir en %WINDIR%\\Fonts)
        import io, tokenize
        malas = []
        for p in sorted(comun.TOOLS.glob('*.py')):
            if p.name == 'fuentes.py': continue
            with open(p, 'rb') as f: toks = list(tokenize.tokenize(f.readline))
            codigo = [t.string for t in toks if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE)]
            cad = ' '.join(t.string for t in toks if t.type == tokenize.STRING)
            for x in ('/usr/share/fonts', 'Windows\\Fonts', 'Windows/Fonts'):
                if x in cad: malas.append('%s: %s' % (p.name, x))
            if any(a == 'truetype' and b == '(' for a, b in zip(codigo, codigo[1:])): malas.append('%s: truetype(' % p.name)
        self.assertEqual(malas, [])


if __name__ == '__main__':
    unittest.main()
