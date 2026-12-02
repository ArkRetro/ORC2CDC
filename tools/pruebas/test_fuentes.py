"""pruebas de tools/fuentes.py: carga, cache LRU, errores claros y estres (miles de render sin fugas)"""
import gc, hashlib, io, os, tempfile, unittest
from pathlib import Path
import comun
import fuentes


class Fuentes(unittest.TestCase):
    def test_import_es_el_modulo(self):
        # tools/fuentes.py y la carpeta tools/fuentes/ conviven: import fuentes tiene que dar el modulo
        self.assertTrue(fuentes.__file__.endswith('fuentes.py'))
        self.assertTrue(fuentes.CARPETA.is_dir())

    def test_la_misma_fuente_que_antes(self):
        p = fuentes.ruta('DejaVuSans-Bold.ttf')
        self.assertEqual(hashlib.sha1(p.read_bytes()).hexdigest(), fuentes.PAQUETE['DejaVuSans-Bold.ttf'])
        self.assertTrue((fuentes.CARPETA / 'LICENSE').is_file())
        sist = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
        if sist.is_file():                           # (en el Linux donde se hicieron las entregas: el mismo fichero)
            self.assertEqual(hashlib.sha1(sist.read_bytes()).hexdigest(), fuentes.PAQUETE['DejaVuSans-Bold.ttf'])

    def test_render_igual_que_por_ruta(self):
        # desde BytesIO dibuja lo mismo que abriendo el fichero por su ruta (lo de antes)
        from PIL import Image, ImageDraw, ImageFont
        a = fuentes.cargar('DejaVuSans-Bold.ttf', 100)
        b = ImageFont.truetype(str(fuentes.ruta('DejaVuSans-Bold.ttf')), 100)
        for f in (a, b): self.assertEqual(f.getbbox('BL-05-TE'), a.getbbox('BL-05-TE'))
        ims = []
        for f in (a, b):
            im = Image.new('L', (520, 120)); ImageDraw.Draw(im).text((4, 4), 'BL-05-TE', font=f, fill=255); ims.append(im.tobytes())
        self.assertEqual(ims[0], ims[1])

    def test_cache(self):
        fuentes.limpia_cache()
        a = fuentes.cargar('DejaVuSans-Bold.ttf', 100); b = fuentes.cargar('DejaVuSans-Bold.ttf', 100)
        self.assertIs(a, b)
        self.assertIsNot(a, fuentes.cargar('DejaVuSans-Bold.ttf', 50))
        for t in range(fuentes.CACHE_MAX * 3): fuentes.cargar('DejaVuSans-Bold.ttf', 8 + t)
        self.assertLessEqual(fuentes.info_cache()['fuentes'].currsize, fuentes.CACHE_MAX)

    def test_sin_descriptores_abiertos(self):
        if comun.fds() is None: self.skipTest('sin /proc/self/fd')
        fuentes.limpia_cache(); gc.collect(); n0 = comun.fds()
        f = fuentes.cargar('DejaVuSans-Bold.ttf', 77)
        self.assertEqual(comun.fds(), n0)       # (BytesIO: el .ttf no queda abierto; por ruta, FreeType lo tendria)
        # y la carpeta se puede renombrar con la fuente cargada (en Windows, un fichero abierto no se mueve)
        with tempfile.TemporaryDirectory() as d:
            q = Path(d) / 'a.ttf'; q.write_bytes(fuentes.ruta('DejaVuSans-Bold.ttf').read_bytes())
            g = fuentes.carga_ruta(q, 30); os.replace(q, Path(d) / 'b.ttf'); g.getbbox('x')

    def test_falta_fuente_error_claro(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ['OR2_FUENTES'] = os.path.join(d, 'no hay ñ')
            try:
                with self.assertRaises(fuentes.FuenteNoEncontrada) as e: fuentes.cargar('DejaVuSans-Bold.ttf', 100)
                self.assertIn(os.path.join(d, 'no hay ñ', 'DejaVuSans-Bold.ttf'), str(e.exception))
                with self.assertRaises(fuentes.FuenteNoEncontrada): fuentes.comprueba()
            finally: del os.environ['OR2_FUENTES']
        self.assertTrue(issubclass(fuentes.FuenteNoEncontrada, OSError))

    def test_fuente_rota(self):
        with tempfile.TemporaryDirectory() as d:
            q = Path(d) / 'rota.ttf'; q.write_bytes(b'esto no es una fuente' * 10)
            with self.assertRaises(OSError) as e: fuentes.carga_ruta(q, 20)
            self.assertIn(str(q), str(e.exception))

    def test_sistema_error_con_rutas(self):
        with self.assertRaises(fuentes.FuenteNoEncontrada) as e: fuentes.sistema('no-existe-zz.ttf', 'OR2_PRUEBA_NO')
        self.assertIn('no-existe-zz.ttf', str(e.exception)); self.assertIn('OR2_PRUEBA_NO', str(e.exception))
        with tempfile.TemporaryDirectory() as d:
            q = Path(d) / 'x.ttf'; q.write_bytes(b'0')
            os.environ['OR2_PRUEBA_SI'] = str(q)
            try: self.assertEqual(fuentes.sistema('no-existe-zz.ttf', 'OR2_PRUEBA_SI'), q)
            finally: del os.environ['OR2_PRUEBA_SI']

    def test_comprueba(self):
        r = fuentes.comprueba()
        self.assertEqual([x[0] for x in r], sorted(fuentes.PAQUETE))


class Estres(unittest.TestCase):
    N = int(os.environ.get('OR2_ESTRES', '20000'))

    def test_miles_de_render(self):
        """N llamadas a fuentes.cargar + render (como la matricula: 100 pt y otros tamanos), con descriptores y memoria
        estables"""
        from PIL import Image, ImageDraw
        fuentes.limpia_cache(); gc.collect()
        f0, r0 = comun.fds(), comun.rss_kb()
        medidas = []
        for i in range(self.N):
            f = fuentes.cargar('DejaVuSans-Bold.ttf', (100, 64, 16, 32 + i % 40)[i % 4])
            bb = f.getbbox('BL-05-TE')
            im = Image.new('L', (bb[2] + 8, bb[3] + 8)); ImageDraw.Draw(im).text((4, 4), 'BL-05-TE', font=f, fill=255)
            im = im.resize((40, 10), Image.LANCZOS); im.close()
            if i == self.N // 10: f1, r1 = comun.fds(), comun.rss_kb()
            if i % (self.N // 10) == 0: medidas.append((i, comun.fds(), comun.rss_kb()))
        gc.collect(); f2, r2 = comun.fds(), comun.rss_kb()
        info = fuentes.info_cache()['fuentes']
        print('\n  estres %d render: fd %s -> %s -> %s; RSS %s -> %s -> %s kB; cache %s' % (self.N, f0, f1, f2, r0, r1, r2, info))
        print('  (i, fd, RSS kB): %s' % medidas)
        if f0 is not None: self.assertEqual(f2, f1); self.assertLessEqual(f2, f0 + 1)
        if r1 is not None: self.assertLess(r2 - r1, 8 * 1024)        # (sin crecer: menos de 8 MB despues del calentamiento)
        self.assertLessEqual(info.currsize, fuentes.CACHE_MAX)


if __name__ == '__main__':
    unittest.main()
