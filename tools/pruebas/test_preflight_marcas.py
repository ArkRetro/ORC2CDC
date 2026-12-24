"""pruebas del preflight (tools/preflight.py) y de los checkpoints (tools/marcas.py)"""
import os, tempfile, time, unittest
from pathlib import Path
import comun
import preflight, marcas

ISO = os.environ.get('OR2_ISO_PRUEBA')                   # (la ISO de verdad, si se quiere probar SYSTEM.CNF)


class Preflight(unittest.TestCase):
    def test_carpeta_unicode_y_espacios(self):
        with tempfile.TemporaryDirectory() as d:
            car = Path(d) / 'prueba ruta ñandú' / 'datos con espacios'
            c = preflight.comprueba(None, car, None, necesita_gb=0.001, informe=lambda *a: None)
            self.assertFalse([t for e, t in c if e == 'MAL'], c)
            self.assertTrue(any('nombres Unicode' in t for e, t in c))
            self.assertEqual(list((car / 'trabajo').iterdir()), [])      # (no deja nada)

    def test_falla_rapido_y_claro(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ['OR2_FUENTES'] = os.path.join(d, 'sin fuentes')
            t0 = time.time()
            try:
                with self.assertRaises(preflight.Preflight) as e:
                    preflight.comprueba(os.path.join(d, 'no.iso'), Path(d) / 'sal', os.path.join(d, 'logo.png'),
                                        necesita_gb=1e6, informe=lambda *a: None, ficheros=[os.path.join(d, '1ST_READ.BIN')])
            finally: del os.environ['OR2_FUENTES']
            self.assertLess(time.time() - t0, 30)
            m = str(e.exception)
            for x in ('DejaVuSans-Bold.ttf', os.path.join(d, 'sin fuentes'), 'no esta la ISO', 'logo.png', 'GB libres', '1ST_READ.BIN'):
                self.assertIn(x, m)

    def test_nativos_del_paquete(self):
        with tempfile.TemporaryDirectory() as d:
            for n in preflight.NATIVOS[:-1]: (Path(d) / n).write_bytes(b'MZ' + b'\0' * 64)
            c = []; preflight.nativos(c, d)
            self.assertEqual([t for e, t in c if e == 'MAL'], ['falta %s (paquete incompleto)' % (Path(d) / preflight.NATIVOS[-1])])

    def test_iso(self):
        if not ISO or not os.path.isfile(ISO): self.skipTest('sin OR2_ISO_PRUEBA')
        d, fich = preflight.system_cnf(ISO)
        self.assertIn('SLES_539.98', d['BOOT2']); self.assertEqual(d['VER'], '1.02'); self.assertEqual(d['VMODE'], 'PAL')
        c = []; preflight.iso(c, ISO); self.assertEqual(c[0][0], 'ok'); self.assertIn('VER = 1.02', c[0][1])


class Marcas(unittest.TestCase):
    def test_reanuda_desde_el_primero_no_hecho(self):
        with tempfile.TemporaryDirectory() as d:
            D, W = Path(d) / 'datos ñ', Path(d) / 'trabajo'; D.mkdir()
            (D / 'A.DAT').write_bytes(b'a')
            hechos = []
            def paso(n, falla=False):
                def f():
                    if falla: raise RuntimeError('falla %s' % n)
                    hechos.append(n); (D / ('%s.DAT' % n)).write_bytes(n.encode() * 3)
                return f
            pasos = lambda falla2: [('uno', 'v1', paso('uno')), ('dos', 'v1', paso('dos', falla2)), ('tres', 'v1', paso('tres'))]
            with self.assertRaises(RuntimeError): marcas.Marcas(D, W, 'g', lambda *a: None).ejecuta(pasos(True))
            self.assertEqual(hechos, ['uno'])
            k = marcas.Marcas(D, W, 'g', lambda *a: None).ejecuta(pasos(False))      # (relanzar: sigue en 'dos')
            self.assertEqual(k, 1); self.assertEqual(hechos, ['uno', 'dos', 'tres'])
            k = marcas.Marcas(D, W, 'g', lambda *a: None).ejecuta(pasos(False))      # (todo hecho: nada)
            self.assertEqual(k, 3); self.assertEqual(hechos, ['uno', 'dos', 'tres'])
            p2 = pasos(False); p2[1] = ('dos', 'v2', p2[1][2])                        # (otra version de 'dos')
            k = marcas.Marcas(D, W, 'g', lambda *a: None).ejecuta(p2)
            self.assertEqual(k, 1); self.assertEqual(hechos, ['uno', 'dos', 'tres', 'dos', 'tres'])
            (D / 'A.DAT').write_bytes(b'otro')                                        # (datos cambiados por fuera)
            k = marcas.Marcas(D, W, 'g', lambda *a: None).ejecuta(p2)
            self.assertEqual(k, 0)

    def test_version(self):
        a = marcas.version(['marcas.py'], 'x'); self.assertEqual(a, marcas.version(['marcas.py'], 'x'))
        self.assertNotEqual(a, marcas.version(['marcas.py'], 'y'))
        self.assertNotEqual(a, marcas.version(['fuentes.py'], 'x'))


if __name__ == '__main__':
    unittest.main()
