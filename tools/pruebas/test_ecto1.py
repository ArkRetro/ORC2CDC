"""tools/conv_ecto1.py y compania sin el kit (material del usuario) ni datos del juego: el emblema (generico y el PNG
del usuario preparado), la matricula, las pruebas de huecos sin los triangulos de las uniones de tiras, los parches, la
tabla del SALON de la ficha 11, la camara de PARAM.DAT y la tabla de piezas. Con ECTO1_DAT apuntando a un COCHE11.DAT
generado (y el COCHE11L.DAT al lado; los datos no van al repositorio), ademas: presupuestos (vertices, mallas, tiras,
texturas, bloque fijo), cero huecos en el normal y en el ligero, la vista 1 de capo (Rev 2.15.36), banderas de KIT1 y
ninguna pieza flotante (tools/ecto1_flotantes.py)."""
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

    def test_tramo(self):
        """(Rev 2.15.37) los dos tramos de la puerta corredera (comun/ecto.c ecto_tramo, ECTO_PUERTA_U1 = 0,4): sale y la
        copiloto pasa atras hasta 0,4; luego se desliza. Igual que tools/ecto1_flotantes.py tramo"""
        import ecto1_flotantes as ef
        for u, a, b in ((0, 0, .4), (.1, 0, .4), (.2, 0, .4), (.4, 0, .4), (.7, 0, .4), (.3, .4, 1), (.55, .4, 1), (.7, .4, 1), (1, .4, 1)):
            self.assertAlmostEqual(float(corre('tramo', u, a, b)[0][0]), ef.tramo(u, a, b), delta=1e-5)
        self.assertEqual(float(corre('tramo', -1, 0, .4)[0][0]), 0.0)
        self.assertEqual(float(corre('tramo', 2, .4, 1)[0][0]), 1.0)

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


class Guia(unittest.TestCase):
    """(Rev 2.15.34) la guia del aceleron de la caza (comun/ecto.c ecto_guia_*): "que con la aceleracion el ecto 1 no se
    salga de pista como ocurre con el Pontiac firebird"; tools/c/prueba_ecto.c guia"""
    LAT, COR, ZONA, T_SUELTA = 4.0, 8.0, 0.20, 0.75

    def setUp(self):
        if not BIN: self.skipTest('sin gcc')

    def guia(self, x, a, d, giro, lo, hi, v=157.0, dt=1 / 60, t_on=6.0, t=7.0, libre=None):
        extra = [] if libre is None else list(libre)
        return corre('guia', x, a, d, giro, lo, hi, v, dt, t_on, t, *extra)

    def test_volante_a_fondo_no_sale(self):
        """a 157 m/s (355 km/h de velocimetro), con el morro 0,2 rad hacia fuera, deriva de 0,3 y el volante a fondo hacia
        el mismo lado: nunca pasa del pasillo y el rumbo y la deriva se van a la carretera"""
        for giro in (1.0, -1.0):
            f = self.guia(0.0, 0.2 * giro, 0.3 * giro, giro, -2.0, 2.0)
            self.assertTrue(all(-2.0 - 1e-4 <= l[2] <= 2.0 + 1e-4 for l in f))
            self.assertAlmostEqual(f[int(5.9 * 60)][2], 2.0 * giro, delta=1e-3)    # pegado al borde de su lado
            g = [l for l in f if l[0] > 2.0]
            self.assertTrue(all(abs(l[3]) < 1e-3 and abs(l[4]) < 1e-3 for l in g))
            self.assertLess(abs(f[30][3]), abs(0.2 * .3))                           # 0,5 s: menos de un 30 %

    def test_volante_limitado(self):
        """el volante solo mueve de lado ECTO_GUIA_LATERAL m/s (con el rumbo ya enderezado), con zona muerta"""
        f = self.guia(-10.0, 0.0, 0.0, 1.0, -20.0, 20.0, t_on=3.0, t=3.0)
        vel = [(b[2] - a[2]) * 60 for a, b in zip(f, f[1:])]
        self.assertAlmostEqual(max(vel), self.LAT, delta=1e-3)
        self.assertAlmostEqual(min(vel), self.LAT, delta=1e-3)
        f = self.guia(0.0, 0.0, 0.0, self.ZONA - .01, -20.0, 20.0, t=2.0)
        self.assertTrue(all(abs(l[2]) < 1e-6 for l in f))                          # el ruido del mando no lo mueve
        f = self.guia(0.0, 0.0, 0.0, 0.6, -20.0, 20.0, t_on=1.0, t=1.0)
        self.assertAlmostEqual((f[-1][2] - f[0][2]) / (f[-1][0] - f[0][0]), self.LAT * .5, delta=1e-2)

    def test_lateral_del_ariete(self):
        """(Rev 2.15.66) con lateral puesto (el MODO ARIETE, 7 m/s) el volante mueve eso, tambien sin pasarse del pasillo"""
        f = self.guia(-10.0, 0.0, 0.0, 1.0, -20.0, 20.0, t_on=3.0, t=3.0, libre=(0.0, 0.0, 7.0))
        for a, b in zip(f, f[1:]): self.assertAlmostEqual((b[2] - a[2]) * 60, 7.0, delta=1e-2)
        f = self.guia(0.0, 0.0, 0.0, 1.0, -3.0, 3.0, t_on=3.0, t=3.0, libre=(0.0, 0.0, 7.0))
        self.assertAlmostEqual(max(l[2] for l in f), 3.0, delta=1e-3)

    def test_vuelve_al_pasillo(self):
        """fuera del pasillo (p. ej. en el arcen al disparar el aceleron), vuelve hacia dentro a ECTO_GUIA_CORRIGE m/s como
        mucho, aunque el volante empuje hacia fuera, y no se pasa del borde"""
        f = self.guia(5.0, 0.0, 0.0, 1.0, -2.0, 2.0, t=2.0)
        vel = [(b[2] - a[2]) * 60 for a, b in zip(f, f[1:])]
        self.assertTrue(all(v_ >= -self.COR - 1e-3 and v_ <= 1e-6 for v_ in vel))
        self.assertAlmostEqual(f[-1][2], 2.0, delta=1e-4)
        f = self.guia(-5.0, 0.0, 0.0, -1.0, -2.0, 2.0, t=2.0)
        self.assertAlmostEqual(f[-1][2], -2.0, delta=1e-4)

    def test_suelta_sin_tiron(self):
        """al acabar: el peso baja de 1 a 0 en ECTO_GUIA_T_SUELTA s, sin saltos; durante la mezcla el rumbo va de el de la
        guia (0) al de la fisica libre, poco a poco; con peso 0, la fisica tal cual"""
        f = self.guia(0.0, 0.0, 0.0, 0.0, -2.0, 2.0, t_on=1.0, t=2.5, libre=(0.05, 0.02))
        p = [l[1] for l in f]
        self.assertEqual(p[0], 1.0)
        fin = next(i for i, l in enumerate(f) if l[1] == 0.0)
        self.assertAlmostEqual(f[fin][0] - 1.0, self.T_SUELTA, delta=2 / 60)
        self.assertTrue(all(abs(b - a) <= 1 / 60 / self.T_SUELTA + 1e-4 for a, b in zip(p, p[1:])))
        a_ = [l[3] for l in f]
        self.assertTrue(all(abs(b - a) < .005 for a, b in zip(a_, a_[1:])))       # el rumbo, sin escalones
        self.assertAlmostEqual(f[-1][3], 0.05, delta=1e-6); self.assertAlmostEqual(f[-1][4], 0.02, delta=1e-6)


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
        # (Rev 2.15.36) la vista 1 es la camara de capo: en la pieza 13 solo el capo y las aletas (por delante de la luna y
        # a su altura: ni cabina, ni volante, ni montantes), y ya no hay volante movil (pieza 1) ni KIT_VOLANTE
        m = native.lee_ord7(ruta[:-4] + 'L.DAT')
        v = m['v']; p13 = [x for x in m['mall'] if (x[7] >> 8) & 255 == cab.CABINA]
        self.assertTrue(p13)
        # (Rev 2.15.37) la pieza 1 ya no es el volante: es el arma de la caza, alrededor del pivote de la copiloto (pieza 3)
        for x in [x for x in m['mall'] if (x[7] >> 8) & 255 == cab.VOLANTE]:
            a, n = x[4], x[5]
            P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
            self.assertLess(float(np.abs(P).max()), .8)                     # relativa a su pivote: nada a mas de 0,8 m
        self.assertTrue(np.allclose(m['pz'][cab.VOLANTE, :3], m['pz'][3, :3]))
        for x in p13:
            a, n = x[4], x[5]
            self.assertLess(float(v['z'][a:a + n].max()), -1.05)            # por delante de la base de la luna
            self.assertLess(float(v['y'][a:a + n].max()), 1.0)              # a la altura del capo
        with open(ruta[:-4] + 'L.DAT', 'rb') as f: b = f.read()
        ban = struct.unpack_from('<I', b, b.index(b'KIT1') + 8)[0]
        self.assertFalse(ban & native.KIT_VOLANTE)
        self.assertLess(cab.OJO[2], -1.05)                                  # el ojo, delante de la luna
        print('ecto1 vista 1: capo, %d mallas en la pieza 13' % len(p13))

    def test_flotantes(self):
        """(Rev 2.15.36, "no pueden existir elementos flotantes") ninguna pieza (equipo del techo, extras, antiniebla,
        emblemas...) a mas de ~1 cm del resto del coche: tools/ecto1_flotantes.py en el ligero (a escala 1) y en el normal
        (a la escala del menu)"""
        import ecto1_flotantes as ef
        ruta = os.environ.get('ECTO1_DAT')
        if not ruta:
            self.skipTest('sin ECTO1_DAT (los datos no van al repositorio)')
        # (y la caza en marcha, Rev 2.15.37: la puerta corredera en varios puntos de su recorrido y el asiento saliendo)
        for r, abierta in [(ruta, False), (ruta[:-4] + 'L.DAT', False)] + [(ruta[:-4] + 'L.DAT', ab) for ab in ef.RECORRIDO]:
            res = ef.revisa_dat(r, abierta=abierta)
            for c, t, n, h in res:
                print('ecto1 flota en %s%s: centro %s, %d triangulos, hueco %.1f cm' % (os.path.basename(r), ' abierta' if abierta else '', np.round(c, 3), n, 100 * h))
            self.assertEqual(res, [], (r, abierta))

    def test_corredera(self):
        """(Rev 2.15.37, "la puerta de atras se desliza hacia atras, no tiene bisagras, es corredera") la puerta no atraviesa
        la aleta, el paso de rueda, la escalera ni la manguera en ningun punto de su recorrido (ecto1_flotantes.atraviesa);
        con la mitad de lo que sale, si (la comprobacion los ve); el asiento y el arma en piezas 3 y 1 con el mismo pivote"""
        import ecto1_flotantes as ef
        from conv_stl_coche import lee_ord7
        ruta = os.environ.get('ECTO1_DAT')
        if not ruta:
            self.skipTest('sin ECTO1_DAT (los datos no van al repositorio)')
        m = lee_ord7(ruta[:-4] + 'L.DAT')
        self.assertEqual(ef.atraviesa(m), [])
        fuera = ef.PUERTA_FUERA
        try:
            ef.PUERTA_FUERA = fuera / 2
            self.assertGreater(len(ef.atraviesa(m, pasos=11)), 0)
        finally:
            ef.PUERTA_FUERA = fuera
        self.assertTrue(np.allclose(m['pz'][1, :3], m['pz'][3, :3]))
        piezas = {(mm[7] >> 8) & 255 for mm in m['mall']}
        self.assertTrue({1, 2, 3} <= piezas)

    def test_rellenos(self):
        """(Rev 2.15.41, "huecos que se aprecian negros como mal ensamblados") las rendijas se cierran con rellenos del
        material de la chapa de alrededor (alfa conv_ecto1.RELLENO_ALFA), no con parches negros: hay rellenos, casi todos
        claros, y el inventario de tools/ecto1_rendijas.py no ve ningun parche negro desde fuera"""
        import conv_ecto1
        import ecto1_rendijas as er
        ruta = os.environ.get('ECTO1_DAT')
        if not ruta:
            self.skipTest('sin ECTO1_DAT (los datos no van al repositorio)')
        for r in (ruta, ruta[:-4] + 'L.DAT'):
            m = native.lee_ord7(r)
            c = m['v']['c'].astype(np.uint32)
            rel = [x for x in m['mall'] if (int(c[x[4]]) >> 24) == conv_ecto1.RELLENO_ALFA >> 24]
            self.assertGreater(len(rel), 10, r)
            luz = [.3 * ((int(c[x[4]]) >> 16) & 255) + .59 * ((int(c[x[4]]) >> 8) & 255) + .11 * (int(c[x[4]]) & 255) for x in rel]
            self.assertGreater(np.mean(np.array(luz) > 60), .7, r)          # (los oscuros copian lo oscuro de verdad: bajos, ruedas, equipo)
            res = er.manchas(m, vistas=(('3/4 delante izq', -140, 15), ('lado dcho', 90, 5)))
            self.assertEqual([x for x in res if x[1] == 'parche'], [], r)
            print('ecto1 %s: %d rellenos, %d manchas oscuras en dos vistas' % (os.path.basename(r), len(rel), len(res)))

    def test_malla_sintetico(self):
        """(Rev 2.15.43) tools/ecto1_malla.py sin datos: una aguja y una astilla son degenerados, las uniones de tiras y
        un triangulo plano no; las aristas abiertas de dos triangulos que forman un cuadro son sus 4 lados; y aplana deja
        la aguja sin superficie moviendo la esquina en todas las tiras que la comparten"""
        import ecto1_malla as em
        T = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]],              # bueno
                      [[0, 0, 0], [.2, 0, 0], [.1, .001, 0]],         # aguja: 1 mm de alto, 20 cm de largo
                      [[0, 0, 0], [.0005, 0, 0], [0, .0005, 0]],      # astilla: 0,125 mm2
                      [[0, 0, 0], [0, 0, 0], [1, 0, 0]],              # union de tiras
                      [[0, 0, 0], [.5, 0, 0], [1, 0, 0]]], float)     # en linea
        u = em.sin_area(T)
        self.assertEqual(u.tolist(), [False, False, False, True, True])
        self.assertEqual(sorted(em.degenerados(T[~u]).tolist()), [1, 2])
        Q = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[1, 0, 0], [1, 1, 0], [0, 1, 0]]], float)
        self.assertEqual(len(em.aristas_abiertas(Q)), 4)
        # aplana, sobre un modelo en construccion de dos mallas que comparten la punta de la aguja
        class M: pass
        dt = np.dtype([('x', 'f4'), ('y', 'f4'), ('z', 'f4')])
        def malla(P):
            v = np.zeros(len(P), dt); v['x'], v['y'], v['z'] = np.array(P, float).T
            return dict(v=v, tex=-1, nodo=0, lista=0)
        mod = M(); mod.tex = []
        mod.mallas = [malla([[0, 0, 0], [.2, 0, 0], [.1, .001, 0]]), malla([[.1, .001, 0], [.1, .2, 0], [0, .2, 0]])]
        self.assertEqual(em.aplana(mod, dice=lambda *a: None), 1)
        P0 = np.column_stack([mod.mallas[0]['v'][c] for c in 'xyz']).astype(float)
        self.assertTrue(em.sin_area(P0[None])[0])
        self.assertAlmostEqual(float(mod.mallas[1]['v']['y'][0]), 0.0, places=6)   # la otra tira, con la misma esquina

    def test_malla(self):
        """(Rev 2.15.43, "que no queden poligonos sueltos o mal estructurados") en el normal y el ligero: ningun triangulo
        degenerado (agujas y astillas de la reduccion) y las aristas abiertas de la pintura que se ven, sin apoyo en otra
        superficie (los bordes de los pasos de rueda, de los bajos y de las juntas), no mas que en la 2.15.43"""
        import ecto1_malla as em
        ruta = os.environ.get('ECTO1_DAT')
        if not ruta:
            self.skipTest('sin ECTO1_DAT (los datos no van al repositorio)')
        for r, tope in ((ruta, 500), (ruta[:-4] + 'L.DAT', 510)):
            res = em.revisa(native.lee_ord7(r))
            print('ecto1 %s: %d triangulos, %d degenerados, %d aristas abiertas de pintura a la vista' % (
                os.path.basename(r), res['triangulos'], len(res['degenerados']), len(res['visibles'])))
            self.assertEqual(len(res['degenerados']), 0, r)
            self.assertLessEqual(len(res['visibles']), tope, r)

    def test_flotantes_sintetico(self):
        """la comprobacion de flotantes sin datos: dos cajas que se tocan y una a 3 cm"""
        import ecto1_flotantes as ef
        def caja_t(x0, x1, y0, y1, z0, z1):
            V = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
            F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
            return V[np.array(F)]
        T = np.concatenate((caja_t(0, 1, 0, .5, 0, 2), caja_t(.2, .4, .5, .7, .2, .4), caja_t(.6, .8, .53, .7, .6, .8)))
        res = ef.flotantes(T)
        self.assertEqual(len(res), 1)
        self.assertAlmostEqual(res[0][3], .03, delta=.002)
        self.assertEqual(res[0][2], 12)
        self.assertAlmostEqual(float(res[0][0][2]), .7, delta=.01)


if __name__ == '__main__':
    unittest.main()
