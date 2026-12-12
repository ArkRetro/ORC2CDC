"""tools/conv_ecto1.py y compania sin el kit (material del usuario) ni datos del juego: el emblema (generico y el PNG
del usuario preparado), la matricula, las pruebas de huecos sin los triangulos de las uniones de tiras, los parches, la
tabla del SALON de la ficha 11, la camara de PARAM.DAT y la tabla de piezas. Con ECTO1_DAT apuntando a un COCHE11.DAT
generado (y el COCHE11L.DAT al lado; los datos no van al repositorio), ademas: presupuestos (vertices, mallas, tiras,
texturas, bloque fijo), cero huecos en el normal y en el ligero, cabina cerrada y banderas de KIT1."""
import os, struct, tempfile, unittest
from pathlib import Path
import numpy as np
import comun
import conv_stl_coche as native
import delorean_huecos as dh
import ecto1_cabina as cab
import ecto1_camara as cam
import ecto1_extras as ex
import ecto1_huecos as eh
import ecto1_piezas as ep
import salon_coche as sc
from stl_interior import CAM_BYTES
from test_delorean import caja


class Ecto1(unittest.TestCase):
    def test_emblema_generico(self):
        a = ex.emblema_rgba('generico', 64)
        self.assertEqual(a.shape, (64, 64, 4))
        self.assertEqual(int(a[0, 0, 3]), 0)                    # transparente fuera del circulo
        self.assertGreater(int(a[32, 6, 0]), 150); self.assertLess(int(a[32, 6, 1]), 80)    # el aro, rojo
        self.assertTrue(all(int(c) > 180 for c in a[20, 44, :3]))                           # dentro, blanco
        self.assertGreater(int(a[32, 32, 0]) - int(a[32, 32, 1]), 100)                      # la barra pasa por el centro
        b = ex.emblema_rgba('aro', 64)
        self.assertTrue(all(int(c) > 180 for c in b[32, 32, :3]))                           # sin barra

    def test_emblema_png(self):
        # un logotipo de prueba: fondo blanco, aro rojo, blanco dentro, algo verde que sobresale por arriba
        from PIL import Image, ImageDraw
        im = Image.new('RGB', (400, 440), 'white'); d = ImageDraw.Draw(im)
        d.ellipse((40, 80, 360, 400), fill=(230, 0, 0), outline=(0, 0, 0), width=6)
        d.ellipse((90, 130, 310, 350), fill='white', outline=(0, 0, 0), width=6)
        d.polygon([(170, 100), (200, 10), (230, 100)], fill=(60, 180, 40), outline=(0, 0, 0))
        with tempfile.TemporaryDirectory() as t:
            ruta = os.path.join(t, 'logo.png'); im.save(ruta)
            a = ex.emblema_png(ruta, 128)
        self.assertEqual(a.shape, (128, 128, 4))
        self.assertEqual(int(a[2, 2, 3]), 0)                    # el blanco de fuera, transparente
        self.assertEqual(int(a[125, 2, 3]), 0)
        c = a[75, 64]                                           # el blanco de dentro del aro se conserva
        self.assertTrue(int(c[3]) > 240 and all(int(x) > 220 for x in c[:3]), c)
        self.assertGreater(int(a[8, 64, 3]), 200)               # lo que sobresale del circulo, tambien
        self.assertGreater(int(a[8, 64, 1]), int(a[8, 64, 0]))
        opaco = a[..., 3] > 128                                 # sin halo blanco en el borde
        borde = opaco & ~np.roll(opaco, 1, axis=1)
        self.assertLess(a[borde][:, :3].mean(), 150)

    def test_matricula(self):
        a = ex.matricula_rgba('BLOSTE-1')
        self.assertEqual(a.shape, (32, 128, 4))
        self.assertGreater(int(a[4, 30, 0]), 200); self.assertLess(int(a[4, 30, 2]), 90)    # placa naranja
        self.assertLess(a[8:26, 10:118, 0].min(), 90)           # con letras oscuras

    def test_huecos_sin_uniones(self):
        # una union de tiras (dos triangulos sin area de punta a punta) no tapa un hueco ni lo crea
        T = caja(True)
        union = np.array([[[-.5, -.3, -.3], [-.5, -.3, -.3], [-.5, .3, .3]], [[-.5, -.3, -.3], [-.5, .3, .3], [-.5, .3, .3]]])
        self.assertEqual(len(eh.con_area(np.concatenate((T, union)))), len(T))
        self.assertTrue(any(n > 0 for _, n, _ in dh.revisa(eh.con_area(T), 32)))
        self.assertTrue(all(n == 0 for _, n, _ in dh.revisa(eh.con_area(caja()), 16)))

    def test_parches(self):
        # los parches tapan una rendija (aqui, un agujero pasante de 60 cm en una caja); una caja cerrada no lleva
        self.assertEqual(eh.parches(caja(), 16), [])
        T = caja(True)
        for _ in range(4):
            Q = eh.parches(T)
            if not Q:
                break
            T = np.concatenate([T] + [np.array([q[[0, 1, 2]], q[[0, 2, 3]]]) for q in Q])
        self.assertTrue(all(n == 0 for _, n, _ in dh.revisa(T, 32)))

    def test_salon_512bb(self):
        t = sc.TABLA['512 BB']
        self.assertEqual([c for _, _, c in t], ['logo', 'lista', 'lista'])
        self.assertEqual(sc.SIN_COLOR['512 BB'], (3, 18))
        self.assertEqual(sc.TABLA['328 GTS'][0][1], (375, 71, 508, 98))     # (las de los otros dos, como estaban)
        self.assertEqual(sc.TABLA['550 BARCHETTA'][0][1], (0, 0, 282, 29))

    def test_camara(self):
        # un PARAM.DAT de prueba: 'CAM1' + tablas + 'TIM1'; solo cambian las filas del modelo 3
        t = np.zeros(CAM_BYTES // 4, '<f4')
        base = 31 * 13
        for v in range(20):
            for m in range(30):
                t[base + 9 * (v * 30 + m):base + 9 * (v * 30 + m) + 9] = (0, 22 if v == 1 else 2.0, 6.4, 0, 1.75, 0, 1, 15, 0)
        datos = b'xxxxCAM1' + t.tobytes() + b'TIM1' + bytes(16)
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / 'a.DAT', Path(d) / 'b.DAT'
            a.write_bytes(datos); cam.ajustar(a, b, 3)
            n = np.frombuffer(b.read_bytes()[8:8 + CAM_BYTES], '<f4')
            with self.assertRaises(FileExistsError): cam.ajustar(a, b, 3)       # no sobrescribe
        dif = np.flatnonzero(n != t)
        fila = lambda v, m: n[base + 9 * (v * 30 + m):base + 9 * (v * 30 + m) + 9]
        self.assertAlmostEqual(float(fila(0, 3)[2]), 6.4 + cam.ATRAS, 5)
        self.assertAlmostEqual(float(fila(0, 3)[1]), 2.0 + cam.ARRIBA, 5)
        self.assertAlmostEqual(float(fila(1, 3)[1]), 22.0, 5)                   # la cenital, como estaba
        self.assertTrue(np.allclose(n[base + 9 * (600 + 3):base + 9 * (600 + 3) + 3], cab.OJO))
        for i in dif:                                                           # nada de otro modelo
            k = (i - base) // 9
            self.assertEqual(k % 30 if k < 600 else k - 600, 3)

    def test_piezas(self):
        self.assertFalse(set(ep.SIMETRICAS) & set(ep.SUELTAS))
        self.assertFalse((set(ep.SIMETRICAS) | set(ep.SUELTAS)) & set(ep.FUERA))
        self.assertTrue(all(l in ('I', 'D', 'M') for _, l, _ in ep.SIMETRICAS.values()))
        # la escala: el ancho de las aletas del kit (154,8) a 2,03 m; y los ejes del kit en el marco del juego
        self.assertAlmostEqual(154.8 * ep.ESCALA, 2.03, 2)
        z = [float(ep.a_juego(np.array([[[ep.CX, y, ep.SUELO]] * 3]))[0, 0, 2]) for y in (ep.EJE_DELANTE, ep.EJE_DETRAS)]
        self.assertAlmostEqual((z[0] + z[1]) / 2, ep.Z_EJES, 5)
        self.assertLess(z[0], z[1])                                             # el morro, en -z
        # un giro, sin espejo: la derecha del kit (+x) es la derecha del juego (+x)
        self.assertGreater(float(ep.a_juego(np.array([[[ep.CX + 10, 700, 150]] * 3]))[0, 0, 0]), 0)

    def test_generado(self):
        ruta = os.environ.get('ECTO1_DAT')
        if not ruta:
            self.skipTest('sin ECTO1_DAT (los datos no van al repositorio)')
        for r, vmax, mmax in ((ruta, 10500, 1100), (ruta[:-4] + 'L.DAT', 8000, 1000)):
            m = native.lee_ord7(r)
            tam = os.path.getsize(r)
            tex = sum(t[5] for t in m['tex'])
            self.assertLessEqual(len(m['v']), vmax, r)
            self.assertLessEqual(len(m['mall']), mmax, r)
            self.assertLessEqual(max(x[5] for x in m['mall']), 256, r)          # tiras de 256 vertices como mucho
            self.assertLessEqual(tex, 100 * 1024, r)
            self.assertLessEqual(tam - tex + 4 * len(m['v']), 507904, r)        # el bloque fijo del coche
            res = eh.revisa(m)
            malas = sum(1 for _, n, _ in res if n)
            print('ecto1', os.path.basename(r), len(m['v']), 'vertices', len(m['mall']), 'mallas', tex, 'B de texturas; huecos:', malas, 'vistas de', len(res))
            self.assertEqual(malas, 0, r)
            with open(r, 'rb') as f: b = f.read()
            i = b.index(b'KIT1'); ban, nm, nv, per, col = struct.unpack_from('<3IfI', b, i + 8)
            self.assertEqual(ban & (native.KIT_SALTO | native.KIT_TURBO | native.KIT_DELOREAN | native.KIT_OCULTA), 0)   # sin mecanicas
            self.assertTrue(ban & native.KIT_COLOR_FIJO)
            self.assertEqual(col, ex.KIT_COLUMNAS)
        fuera = eh.cabina(native.lee_ord7(ruta[:-4] + 'L.DAT'))
        print('ecto1 cabina:', len(fuera), 'rayos sin cristal')
        self.assertEqual(len(fuera), 0)


if __name__ == '__main__':
    unittest.main()
