"""(Rev 2.15.61) las tarjetas de OUTRUN2SP desde el SPFE.DAT original (tools/sp_tarjetas.py --desde-original): con un SPFE.DAT de
RetroCars ya compactado (datos del usuario: SPFE_RC = su ruta; los COCHEnn.DAT y MENU.DAT en DATOS_RC) se hace uno "original" de
prueba (tools/prueba/sp_original_sintetico.py: 10 tarjetas) y de el las 5 (taxi, DeLorean, Firebird, Ecto-1 y vaina): cada una
en su sitio del atlas y sin pisarse, el mismo resultado dos veces (idempotente) y, sin el original, el paso del programa de
Windows deja el de 4. Sin esos datos, se salta (no van en el repositorio)."""
import hashlib, os, subprocess, sys, tempfile, unittest
from pathlib import Path
import comun

TOOLS = comun.TOOLS
SPFE = Path(os.environ.get('SPFE_RC', '/dev/shm/swr2/fs43/SPFE.DAT'))
DATOS = Path(os.environ.get('DATOS_RC', '/tmp/claude-0/s/366134611502/scratchpad/vaina/datos_disco11'))


def _corre(*a):
    r = subprocess.run([sys.executable, '-I'] + [str(x) for x in a], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


@unittest.skipUnless(SPFE.is_file() and (DATOS / 'COCHE09.DAT').is_file() and (DATOS / 'MENU.DAT').is_file(), 'sin los datos del usuario')
class Tarjetas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory(); d = Path(cls.t.name)
        cls.orig = d / 'SPFE_orig.DAT'
        _corre(TOOLS / 'prueba' / 'sp_original_sintetico.py', SPFE, cls.orig)
        cls.cinco = d / 'SPFE5.DAT'; cls.otra = d / 'SPFE5b.DAT'
        for s in (cls.cinco, cls.otra):
            _corre(TOOLS / 'sp_tarjetas.py', cls.orig, s, '--desde-original', '--datos', DATOS, '--menu', DATOS / 'MENU.DAT')

    @classmethod
    def tearDownClass(cls): cls.t.cleanup()

    def test_cinco_en_su_sitio(self):
        sys.path.insert(0, str(TOOLS))
        import retrocars_graf as rg, sp_tarjetas as st, retrocars as rc
        B = rg.Banco(str(self.cinco)); T = st.tarjetas(B, 10)
        self.assertEqual(len(T), 5)
        cajas = []
        for d in T:
            for c in ('peq', 'gra'):
                ti, (x0, y0, x1, y1) = B.rect(d[c]); self.assertGreater(x1 - x0, 40); self.assertGreater(y1 - y0, 40)
                cajas.append((ti, x0, y0, x1, y1))
        for i, a in enumerate(cajas):                            # ninguna pisa a otra
            for b in cajas[i + 1:]:
                if a[0] == b[0]: self.assertTrue(a[3] <= b[1] or b[3] <= a[1] or a[4] <= b[2] or b[4] <= a[2], (a, b))
        b = self.cinco.read_bytes(); o = b.find(b'FSP1') + 4 + 564 * 12 + 4 * 10 + 4 * 64 + 4 * 16 * 6
        modelos = [int.from_bytes(b[o + 40 * k:o + 40 * k + 4], 'little') for k in range(10)]
        self.assertEqual(modelos[:5], [c.modelo for c in sorted([c for c in rc.COCHES if c.sp is not None], key=lambda c: c.sp)])
        self.assertEqual(modelos[5:], [0xFF] * 5)

    def test_idempotente(self):
        self.assertEqual(hashlib.md5(self.cinco.read_bytes()).hexdigest(), hashlib.md5(self.otra.read_bytes()).hexdigest())

    def test_sin_original_se_queda_en_cuatro(self):
        sys.path.insert(0, str(TOOLS.parent / 'windows'))
        import outrun_taxi as ot
        with tempfile.TemporaryDirectory() as w:
            avisos = []
            self.assertFalse(ot.sp_cinco(w, w, os.path.join(w, 'no_esta', 'SPFE.DAT'), avisos.append))
            self.assertTrue(any('AVISO' in a for a in avisos))


DATOS13 = Path(os.environ.get('DATOS_RC13', '/tmp/claude-0/s/366134611502/scratchpad/vaina/datos_disco13'))
SPFE5 = Path(os.environ.get('SPFE_RC5', '/tmp/claude-0/s/366134611502/scratchpad/vaina/datos_disco12/SPFE.DAT'))


@unittest.skipUnless(SPFE.is_file() and SPFE5.is_file() and (DATOS13 / 'COCHE13.DAT').is_file(), 'sin los datos del usuario')
class Seis(unittest.TestCase):
    def test_bloste_a(self):
        """(Rev 2.15.62) --bloste-a --conserva-de: seis tarjetas, las cinco de antes sin un pixel cambiado y la sexta con su coche"""
        sys.path.insert(0, str(TOOLS))
        import numpy as np, retrocars_graf as rg, sp_tarjetas as st
        with tempfile.TemporaryDirectory() as t:
            o, s = Path(t) / 'o.DAT', Path(t) / 's.DAT'
            _corre(TOOLS / 'prueba' / 'sp_original_sintetico.py', SPFE, o)
            _corre(TOOLS / 'sp_tarjetas.py', o, s, '--desde-original', '--vaina-disco', '--bloste-a', '--conserva-de', SPFE5,
                   '--datos', DATOS13, '--menu', DATOS13 / 'MENU.DAT')
            B, V = rg.Banco(str(s)), rg.Banco(str(SPFE5)); T, W = st.tarjetas(B, 10), st.tarjetas(V, 10)
            self.assertEqual((len(T), len(W)), (6, 5))
            for k in range(5):
                for c in ('peq', 'gra', 'nom', 'logo'): self.assertTrue(np.array_equal(B.imagen(T[k][c]), V.imagen(W[k][c])), (k, c))
            g = B.imagen(T[5]['gra']).astype(int); h = g.shape[0]; ab = g[int(h * 0.42):]
            self.assertGreater(((ab[..., 3] > 200) & (ab[..., :3].sum(-1) < 160)).sum(), 400)   # (la furgoneta negra)
            # (Rev 2.15.63) las fichas pequenas: los seis nombres; --fichas sobre un disco ya hecho no toca otro sprite y, repetido, nada
            FB, FV = rg.fondo_resumen(B)[0], rg.fondo_resumen(V)[0]
            for k in range(6): self.assertGreater(np.abs(B.imagen(FB[k]).astype(int) - V.imagen(FV[k])).sum(), 5000, k)
            f, r = Path(t) / 'f.DAT', Path(t) / 'r.DAT'
            for a_, b_ in ((SPFE5, f), (f, r)): _corre(TOOLS / 'sp_tarjetas.py', a_, b_, '--fichas', '--menu', DATOS13 / 'MENU.DAT')
            self.assertEqual(f.read_bytes(), r.read_bytes()); N = rg.Banco(str(f))
            for s_ in range(V.ns):
                try: x = V.imagen(s_)
                except (IndexError, ValueError): continue
                self.assertEqual(np.array_equal(x, N.imagen(s_)), s_ not in FV[:5], s_)


if __name__ == '__main__':
    unittest.main()
