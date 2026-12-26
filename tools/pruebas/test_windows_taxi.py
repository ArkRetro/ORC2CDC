"""(winfix) el programa de Windows de RetroCars (windows/outrun_taxi.py), sin Windows ni datos del juego: la tabla de
coches de RetroCars con un disco de antes de la Rev 2.15.40, un disco sin los coches de RetroCars y la consola. Lo
comun con la clasica (preflight, llamadas externas, rutas largas), en test_preflight_windows.py."""
import os, sys, tempfile, unittest
from unittest import mock
import comun
import preflight, retrocars

REPO = comun.TOOLS.parent
sys.path.insert(0, str(REPO / 'windows'))
import outrun_taxi


class TablaCoches(unittest.TestCase):
    def test_con_ferrari(self):
        with tempfile.TemporaryDirectory() as D:
            self.assertTrue(outrun_taxi.con_ferrari(D))                     # sin COCHES.DAT: de antes
            p = os.path.join(D, 'COCHES.DAT')
            with open(p, 'wb') as f: f.write(b'CCH1' + bytes(range(15)))    # el de los 15 coches (2.15.39 o antes)
            self.assertTrue(outrun_taxi.con_ferrari(D))
            with open(p, 'wb') as f: f.write(retrocars.coches_dat())       # el de la tabla (2.15.40 o despues)
            self.assertFalse(outrun_taxi.con_ferrari(D))
            l = []
            self.assertFalse(outrun_taxi.tabla_coches(D, D, l.append))     # y entonces no hace nada
            self.assertEqual(l, [])

    def test_tabla_coches_lanza_retrocars(self):
        """con un disco de antes, retrocars.py con sys.executable y sus ficheros a los datos; si falla, un error claro"""
        with tempfile.TemporaryDirectory() as W:
            D = os.path.join(W, 'datos'); os.makedirs(D); os.makedirs(os.path.join(W, 'registro'))
            llamadas = []
            def run(cmd, **k):
                llamadas.append(cmd)
                for f in outrun_taxi.TABLA:
                    with open(os.path.join(cmd[-1], f), 'wb') as h: h.write(b'nuevo')
                return mock.Mock(returncode=0)
            with mock.patch('subprocess.run', run):
                self.assertTrue(outrun_taxi.tabla_coches(D, W, lambda s: None))
            self.assertEqual(llamadas[0][0], sys.executable)
            self.assertTrue(llamadas[0][1].endswith('retrocars.py'))
            for f in outrun_taxi.TABLA:
                with open(os.path.join(D, f), 'rb') as h: self.assertEqual(h.read(), b'nuevo')
            self.assertTrue(outrun_taxi.con_ferrari(D))                     # ('nuevo' no es un COCHES.DAT de la tabla)
            with mock.patch('subprocess.run', lambda cmd, **k: mock.Mock(returncode=1)):
                with self.assertRaises(SystemExit) as e: outrun_taxi.tabla_coches(D, W, lambda s: None)
            self.assertIn('2.15.31', str(e.exception))

    def test_fotos_de_la_entrada(self):
        """retrocars.graficos con la salida aparte (sin los COCHEnn.DAT): las fotos, de la entrada (antes: FileNotFoundError)"""
        import retrocars_graf as rg
        vistos = []
        class Banco:
            def __init__(self, ruta): pass
            def escribe(self, ruta): pass
        Dm = mock.Mock(); mm = mock.Mock()
        with tempfile.TemporaryDirectory() as ent, tempfile.TemporaryDirectory() as sal, \
             mock.patch.object(rg, 'Banco', Banco), \
             mock.patch.object(rg, 'spfe', lambda B, c, datos, gl, F: vistos.append(datos)), \
             mock.patch.object(rg, 'fichas_resumen', lambda *a: None), \
             mock.patch.object(rg, 'tablero', lambda *a: None), mock.patch.object(rg, 'ranksp', lambda *a: None), \
             mock.patch.object(rg, 'rutasp', lambda B, c, datos: vistos.append(datos)), \
             mock.patch.object(rg, 'salon', lambda B, c, datos, Dm: vistos.append(datos)):
            retrocars.graficos(ent, sal, Dm, mm)
            self.assertEqual(vistos, [ent] * 3)
            for c in retrocars.COCHES:
                with open(os.path.join(sal, 'COCHE%02d.DAT' % c.ficha), 'wb') as f: f.write(b'ORD7')
            vistos.clear(); retrocars.graficos(ent, sal, Dm, mm)
            self.assertEqual(vistos, [sal] * 3)                             # (como lo usa el desarrollo: la de salida)

    def _disco(self, D, coches, ficheros):
        """COCHES.DAT con esas fichas (las demas, 0xFF) y los ficheros dados, cada uno con su nombre dentro"""
        t = bytearray(b'CCH1' + b'\xff' * 16)
        for k in coches: t[4 + k] = k
        with open(os.path.join(D, 'COCHES.DAT'), 'wb') as h: h.write(t)
        for f in ficheros:
            with open(os.path.join(D, f), 'wb') as h: h.write(f.encode())

    def test_disco_al_dia(self):
        """(Rev 2.15.62) BLOSTE-A (13) y la vaina (9) no son Ferrari; un disco con los 15 coches si los tiene"""
        with tempfile.TemporaryDirectory() as D:
            self._disco(D, (7, 9, 10, 11, 12, 13), ('COCHE09.DAT', 'COCHE13.DAT'))
            self.assertFalse(outrun_taxi.con_ferrari(D)); self.assertTrue(outrun_taxi.al_dia(D))
            self.assertFalse(outrun_taxi.ficha_rc(D, 14))
            self._disco(D, (7, 9, 10, 11, 12, 13, 14), ('COCHE09.DAT', 'COCHE13.DAT', 'COCHE14.DAT'))   # (Rev 2.15.69) con Blost-movil
            self.assertFalse(outrun_taxi.con_ferrari(D)); self.assertTrue(outrun_taxi.al_dia(D)); self.assertTrue(outrun_taxi.ficha_rc(D, 14))
            self._disco(D, (7, 9, 10, 11, 12), ())                          # la 2.15.61
            self.assertFalse(outrun_taxi.al_dia(D)); self.assertTrue(outrun_taxi.ficha_rc(D, 9))
            self._disco(D, range(15), ())                                   # antes de la 2.15.40
            self.assertTrue(outrun_taxi.con_ferrari(D)); self.assertFalse(outrun_taxi.al_dia(D)); self.assertFalse(outrun_taxi.ficha_rc(D, 9))

    def test_disco_al_dia_no_cambia_datos(self):
        """con un disco de la 2.15.62, todos los datos llegan iguales al GD-ROM (ni con --iso ni --racer se convierte nada)"""
        fs = ['CURSO.DAT', 'EFECTOS.DAT', 'MENU.DAT', 'SPFE.DAT', 'VSILB.DAT', 'VSFX.DAT', 'COCHE07.DAT'] + \
             ['COCHE%02d%s.DAT' % (k, l) for k in (9, 10, 11, 12, 13) for l in ('', 'L')]
        with tempfile.TemporaryDirectory() as t:
            g = os.path.join(t, 'gd'); os.makedirs(g); self._disco(g, (7, 9, 10, 11, 12, 13), fs)
            for f in ('1ST_READ.BIN', 'IP.BIN'):
                with open(os.path.join(t, f), 'wb') as h: h.write(b'x')
            visto = {}
            def escribe(car, primero, ip, D, **k):
                for f in os.listdir(D):
                    with open(os.path.join(D, f), 'rb') as h: visto[f] = h.read()
            import gdi
            argv = ['outrun_taxi.py', g, os.path.join(t, 'sal'), '--sin-dialogos', '--iso', '/no/hay.iso', '--racer', '/no/hay.cdi',
                    '--bin', os.path.join(t, '1ST_READ.BIN'), '--ip', os.path.join(t, 'IP.BIN')]
            with mock.patch.object(sys, 'argv', argv), mock.patch.object(preflight, 'comprueba', lambda *a, **k: []), \
                 mock.patch.object(gdi, 'escribe', escribe), mock.patch.object(outrun_taxi.o2, 'informe', lambda *a: None):
                outrun_taxi.main()
            self.assertEqual(sorted(visto), sorted(fs + ['COCHES.DAT']))
            for f in visto:
                with open(os.path.join(g, f), 'rb') as h: self.assertEqual(visto[f], h.read(), f)

    def test_turbo_furgoneta(self):
        """(Rev 2.15.66) BARIE.DAT: con un disco que lo lleva, el del turbo (dos muestras, el mismo siempre); sin el, no se crea"""
        with tempfile.TemporaryDirectory() as t:
            D = os.path.join(t, 'd'); os.makedirs(D); os.makedirs(os.path.join(t, 'registro')); f = os.path.join(D, 'BARIE.DAT')
            self.assertFalse(outrun_taxi.turbo_furgoneta(D, t, lambda *a: None)); self.assertFalse(os.path.exists(f))
            r = []
            for _ in range(2):
                with open(f, 'wb') as h: h.write(b'viejo')
                self.assertTrue(outrun_taxi.turbo_furgoneta(D, t, lambda *a: None))
                with open(f, 'rb') as h: r.append(h.read())
            self.assertEqual(r[0], r[1]); self.assertEqual(r[0][:4], b'DLS1'); self.assertEqual(int.from_bytes(r[0][4:8], 'little'), 2)

    def test_disco_sin_coches_de_retrocars(self):
        """un GD-ROM sin el DeLorean, el Ecto-1 o el Firebird: error que lo dice (antes salia un disco que no arrancaba bien)"""
        with tempfile.TemporaryDirectory() as t:
            g = os.path.join(t, 'gd'); os.makedirs(g)
            for f in ('CURSO.DAT', 'COCHE07.DAT', 'EFECTOS.DAT', 'COCHE10.DAT'):
                with open(os.path.join(g, f), 'wb') as h: h.write(b'x')
            for f in ('1ST_READ.BIN', 'IP.BIN'):
                with open(os.path.join(t, f), 'wb') as h: h.write(b'x')
            argv = ['outrun_taxi.py', g, os.path.join(t, 'sal'), '--sin-iso', '--sin-dialogos',
                    '--bin', os.path.join(t, '1ST_READ.BIN'), '--ip', os.path.join(t, 'IP.BIN')]
            with mock.patch.object(sys, 'argv', argv), mock.patch.object(preflight, 'comprueba', lambda *a, **k: []), \
                 mock.patch.object(outrun_taxi.o2, 'informe', lambda *a: None):
                with self.assertRaises(SystemExit) as e: outrun_taxi.main()
            self.assertIn('2.15.31', str(e.exception)); self.assertIn('COCHE11.DAT', str(e.exception))



class LibrosAntes(unittest.TestCase):
    """con un disco que ya lleva los pasos de la entrega, la pasada inicial de libros.py no toca etapas ni uniones (antes
    reducia los libros de las fachadas de PALM nitidas, aligera.ya_hecho dejaba de verlo y la entrega se aplicaba otra
    vez: otro -15 % de decoracion y SEGS.PAK distinto; medido en Linux con el disco de la 2.15.41)"""
    def corre(self, hecho):
        import aligera, regenera
        llamadas = []
        def run(cmd, **k):
            llamadas.append([str(x) for x in cmd]); return mock.Mock(returncode=0, stdout='', stderr='')
        with tempfile.TemporaryDirectory() as t:
            g = os.path.join(t, 'gd'); os.makedirs(g)
            for f in ['CURSO.DAT', 'COCHE07.DAT', 'EFECTOS.DAT'] + outrun_taxi.RETROCARS:
                with open(os.path.join(g, f), 'wb') as h: h.write(b'x')
            with open(os.path.join(g, 'COCHES.DAT'), 'wb') as h: h.write(retrocars.coches_dat())
            for f in ('1ST_READ.BIN', 'IP.BIN'):
                with open(os.path.join(t, f), 'wb') as h: h.write(b'x')
            argv = ['outrun_taxi.py', g, os.path.join(t, 'sal'), '--sin-iso', '--sin-dialogos', '--solo-datos',
                    '--bin', os.path.join(t, '1ST_READ.BIN'), '--ip', os.path.join(t, 'IP.BIN')]
            with mock.patch.object(sys, 'argv', argv), mock.patch.object(preflight, 'comprueba', lambda *a, **k: []), \
                 mock.patch.object(outrun_taxi.o2, 'informe', lambda *a: None), mock.patch('subprocess.run', run), \
                 mock.patch.object(aligera, 'ya_hecho', lambda D: hecho), mock.patch.object(regenera, 'entrega', lambda *a, **k: None), \
                 mock.patch.object(regenera, 'descriptores_rotos', lambda *a: []), mock.patch.object(outrun_taxi, 'espacio_gd', lambda *a: None), mock.patch.object(outrun_taxi, 'vaina', lambda *a: None):
                outrun_taxi.main()
        return [c for c in llamadas if c[1].endswith('libros.py')]

    def test_disco_con_la_entrega(self):
        ls = self.corre(True)
        self.assertEqual(len(ls), 1); self.assertNotIn('--datos', ls[0])

    def test_disco_sin_la_entrega(self):
        ls = self.corre(False)
        self.assertEqual(len(ls), 2); self.assertEqual(ls[0][2], '--datos')


class SueltasAntes(unittest.TestCase):
    def test_sueltas_empaquetadas_antes_de_regenera(self):
        """con un disco de antes de la 2.15.39 (BK498..508 sueltas, ORD7) y la ISO, las uniones van a UNIONES.PAK antes de
        tools/regenera.py, cuya comprobacion pide descriptores PAKD (antes: "datos incompletos" y sin GD-ROM; medido en
        Linux con el disco de la 2.15.38)"""
        import aligera, regenera, test_espacio_gd as eg
        vistos = {}
        def regen(iso, D, W, jobs, **k):
            vistos.update({f: open(os.path.join(D, f), 'rb').read(4) for f in os.listdir(D) if f.startswith('BK')})
        with tempfile.TemporaryDirectory() as t:
            g = os.path.join(t, 'gd'); os.makedirs(g); eg.uniones(g)
            for f in ['CURSO.DAT', 'COCHE07.DAT', 'EFECTOS.DAT'] + outrun_taxi.RETROCARS:
                with open(os.path.join(g, f), 'wb') as h: h.write(b'x')
            with open(os.path.join(g, 'COCHES.DAT'), 'wb') as h: h.write(retrocars.coches_dat())
            for f in ('1ST_READ.BIN', 'IP.BIN', 'or2.iso'):
                with open(os.path.join(t, f), 'wb') as h: h.write(b'x')
            argv = ['outrun_taxi.py', g, os.path.join(t, 'sal'), '--iso', os.path.join(t, 'or2.iso'), '--sin-dialogos',
                    '--solo-datos', '--bin', os.path.join(t, '1ST_READ.BIN'), '--ip', os.path.join(t, 'IP.BIN')]
            with mock.patch.object(sys, 'argv', argv), mock.patch.object(preflight, 'comprueba', lambda *a, **k: []), \
                 mock.patch.object(outrun_taxi.o2, 'informe', lambda *a: None), mock.patch.object(outrun_taxi.o2, 'comprueba_iso', lambda i: {}), \
                 mock.patch('subprocess.run', lambda cmd, **k: mock.Mock(returncode=0, stdout='', stderr='')), \
                 mock.patch.object(aligera, 'ya_hecho', lambda D: True), mock.patch.object(regenera, 'regenera', regen), \
                 mock.patch.object(regenera, 'limpia', lambda W: None), mock.patch.object(outrun_taxi, 'espacio_gd', lambda *a: None), mock.patch.object(outrun_taxi, 'vaina', lambda *a: None):
                outrun_taxi.main()
        self.assertEqual(vistos.get('BK498.DAT'), b'PAKD'); self.assertEqual(vistos.get('BK499.DAT'), b'PAKD')

class Consola(unittest.TestCase):
    def test_consola(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('PYTHONUTF8', None); os.environ.pop('PYTHONIOENCODING', None)
            outrun_taxi.consola()
            self.assertEqual(os.environ['PYTHONUTF8'], '1'); self.assertEqual(os.environ['PYTHONIOENCODING'], 'utf-8')


if __name__ == '__main__':
    unittest.main()
