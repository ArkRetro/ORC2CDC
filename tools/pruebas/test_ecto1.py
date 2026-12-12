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


RAIZ = comun.TOOLS.parent
BIN = None


def setUpModule():
    global BIN, _tmp
    import shutil, subprocess
    if not shutil.which('gcc'): return
    _tmp = tempfile.mkdtemp(); BIN = os.path.join(_tmp, 'prueba_ecto')
    subprocess.run(['gcc', '-O2', '-std=gnu99', '-Wall', '-Werror', '-I' + str(RAIZ / 'comun'), str(RAIZ / 'tools' / 'c' / 'prueba_ecto.c'),
                    str(RAIZ / 'comun' / 'ecto.c'), str(RAIZ / 'comun' / 'turbo_taxi.c'), '-lm', '-o', BIN], check=True)


def tearDownModule():
    import shutil
    if BIN: shutil.rmtree(os.path.dirname(BIN), ignore_errors=True)


def corre(*a, entrada=None):
    import subprocess
    r = subprocess.run([BIN] + [str(x) for x in a], input=entrada, capture_output=True, text=True, check=True)
    return [[float(x) for x in l.split()] for l in r.stdout.strip().split('\n') if l.strip()]


class Caza(unittest.TestCase):
    """comun/ecto.c (la ley de la caza) y turbo_taxi_dispara, compilados en el anfitrion (tools/c/prueba_ecto.c)"""
    def setUp(self):
        if not BIN: self.skipTest('sin gcc')

    def test_objetivo(self):
        def elige(cands): return int(corre('elige', entrada=''.join('%f %f %d\n' % c for c in cands))[0][0])
        self.assertEqual(elige([(0, 40, 1), (1, 20, 1), (0, 10, 0)]), 1)        # el mas cercano que vale
        self.assertEqual(elige([(0, -10, 1), (0, 500, 1)]), -1)                  # detras o fuera de alcance (480 m)
        self.assertEqual(elige([(0, 85, 1)]), 0)                                 # (ronda 3) a 85 m, si
        self.assertEqual(elige([(0, 420, 1), (-4, 450, 1)]), 0)                  # (ronda 3b) donde nace el trafico de PALM, el mas cercano
        tr = [float(corre('trayo', d)[0][0]) for d in (10, 90, 285, 480, 900)]
        self.assertEqual(tr[:2], [1.0, 1.0]); self.assertAlmostEqual(tr[2], 1.75, delta=.01)
        self.assertEqual(tr[3:], [2.5, 2.5])                                     # el rayo de lejos dura mas, con tope
        self.assertEqual(elige([(12, 20, 1)]), -1)                               # fuera del cono de 25 grados (31)
        self.assertEqual(elige([(8, 20, 1)]), 0)                                 # dentro (21,8 grados)
        self.assertEqual(elige([(0, 2, 1)]), -1)                                 # encima (menos de 3 m)
        self.assertEqual(elige([]), -1)

    def test_secuencia(self):
        """(ronda 3) orden estricto: puerta (0,25 s), asiento fuera (0,3), rayo (1), asiento dentro (0,3), puerta (0,25) y
        solo entonces el aceleron y el premio de 10 s"""
        dt = 1 / 60
        f = corre('caza', dt, 18, 1.0, 99, 99)       # claxon cada segundo: la primera caza al segundo 1
        fases = [int(l[1]) for l in f]
        orden = [a for a, b in zip(fases, fases[1:] + [None]) if a != b]
        self.assertEqual(orden[:7], [0, 1, 2, 3, 4, 5, 0])
        t = {k: next(l[0] for l in f if l[1] == k) for k in (1, 2, 3, 4, 5)}
        t_caza = next(l[0] for l in f if l[5] == 1); t_ac = next(l[0] for l in f if l[8] == 1)
        for a, b, d in ((1, 2, .25), (2, 3, .30), (3, 4, 1.0), (4, 5, .30)):
            self.assertAlmostEqual(t[b] - t[a], d, delta=2 * dt)
        self.assertAlmostEqual(t_ac - t[5], .25, delta=2 * dt)
        self.assertAlmostEqual(t_ac - t_caza, .55, delta=3 * dt)                 # el aceleron, al cerrar la puerta: no al cazar
        self.assertTrue(all(l[4] == 0 for l in f if l[0] < t_ac))                # sin premio hasta entonces
        self.assertTrue(all(0 <= l[2] <= 1 and 0 <= l[3] <= 1 and 0 <= l[7] <= 1 for l in f))
        for l in f:                                                              # el asiento solo sale con la puerta abierta del todo
            if l[7] > 0: self.assertEqual(l[2], 1.0)
            if l[1] == 3: self.assertEqual(l[7], 1.0)                            # y el rayo, con el asiento fuera del todo
        arr = [l[3] for l in f if l[1] == 3 and l[0] < t_caza]
        self.assertTrue(all(b >= a for a, b in zip(arr, arr[1:])))               # el arrastre no retrocede
        acs = [l[0] for l in f if l[8] == 1]
        self.assertEqual(len(acs), 2)                                            # la segunda, pasado el premio de 10 s
        self.assertGreaterEqual(acs[1] - acs[0], 10.0 + 2.05)
        self.assertLess(acs[1] - acs[0], 10.0 + 1.0 + 2.1 + 0.1)
        self.assertTrue(all(l[4] > 0 for l in f if acs[0] < l[0] < acs[0] + 9.9))

    def test_pausa(self):
        dt = 1 / 60
        a = corre('caza', dt, 6, 1.0, 99, 99); b = corre('caza', dt, 9, 1.0, 1.9, 4.9)   # 3 s de pausa en pleno rayo
        ca = next(l[0] for l in a if l[5] == 1); cb = next(l[0] for l in b if l[5] == 1)
        self.assertAlmostEqual(cb - ca, 3.0, delta=3 * dt)
        en_pausa = [l for l in b if 1.9 <= l[0] < 4.9]
        self.assertEqual(len({(l[1], l[2], l[3], l[4], l[7]) for l in en_pausa}), 1)   # todo quieto

    def test_objetivo_perdido(self):
        for t_pierde, dura in ((1.1, 1.95), (1.4, 1.95), (1.9, 2.95)):   # con la puerta abriendose, el asiento saliendo y en pleno rayo
            f = corre('caza', 1 / 60, dura, 1.0, 99, 99, t_pierde)       # (el claxon vuelve a sonar cada segundo)
            self.assertEqual(sum(l[5] for l in f), 0); self.assertEqual(sum(l[8] for l in f), 0)   # ni cazado ni aceleron
            self.assertTrue(all(l[4] == 0 for l in f))                           # sin premio
            fin = f[-1]
            self.assertEqual((fin[1], fin[2], fin[7]), (0, 0, 0))                # asiento dentro y puerta cerrada
            vuelta = [l for l in f if l[0] > t_pierde + .05 and l[1] != 0]
            self.assertTrue(all(l[1] in (4, 5) for l in vuelta))                 # primero el asiento, luego la puerta
            self.assertTrue(all(l[7] == 0 for l in vuelta if l[1] == 5))

    def test_aceleron(self):
        punta, objetivo = 83.0, 111.0
        f = corre('aceleron', punta, objetivo, 50.0, 1 / 60)
        self.assertEqual(f[0][1], 2); self.assertEqual(f[0][4], 1)               # empuja desde el primer paso
        self.assertGreater(max(l[5] for l in f), objetivo * 0.97)                # llega al tope del aceleron
        self.assertLess(f[-1][5], punta + 0.5)                                   # y vuelve a la punta normal
        self.assertEqual(f[-1][4], 0)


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
            self.assertEqual(ban & (native.KIT_SALTO | native.KIT_TURBO | native.KIT_DELOREAN | native.KIT_OCULTA), 0)   # ni salto ni aceleron del taxi
            self.assertTrue(ban & 128)                                          # la caza (KIT_ECTO)
            self.assertTrue(ban & native.KIT_COLOR_FIJO)
            self.assertEqual(col, ex.KIT_COLUMNAS)
        fuera = eh.cabina(native.lee_ord7(ruta[:-4] + 'L.DAT'))
        print('ecto1 cabina:', len(fuera), 'rayos sin cristal')
        self.assertEqual(len(fuera), 0)


if __name__ == '__main__':
    unittest.main()
