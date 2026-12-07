"""comun/boost.c (rama kitt-sal: el turbo boost del Firebird): la ley de la barra, la del salto, el vuelo, las zonas de
SALTO.DAT y la calzada, compilado en el anfitrion (tools/c/prueba_boost.c) y comparado con las cuentas hechas aqui y con
tools/salto_zonas.py. Sin gcc se salta."""
import math, os, random, shutil, subprocess, tempfile, unittest
from pathlib import Path
import numpy as np
import comun
import salto_zonas as sz

RAIZ = comun.TOOLS.parent
G, SOBRE, HUD = 15.6, 0.80, 0.627604187
BIN = None


def setUpModule():
    global BIN, _tmp
    if not shutil.which('gcc'): return
    _tmp = tempfile.mkdtemp(); BIN = os.path.join(_tmp, 'prueba_boost')
    subprocess.run(['gcc', '-O2', '-std=gnu99', '-Wall', '-Werror', '-I' + str(RAIZ / 'comun'), str(RAIZ / 'tools' / 'c' / 'prueba_boost.c'),
                    str(RAIZ / 'comun' / 'boost.c'), '-lm', '-o', BIN], check=True)


def tearDownModule():
    if BIN: shutil.rmtree(os.path.dirname(BIN), ignore_errors=True)


def corre(*a, entrada=None):
    r = subprocess.run([BIN] + [str(x) for x in a], input=entrada, capture_output=True, text=True, check=True)
    return [[float(x) if x not in ('ROTO', 'ERROR') else x for x in l.split()] for l in r.stdout.strip().split('\n') if l.strip()]


class Boost(unittest.TestCase):
    def setUp(self):
        if not BIN: self.skipTest('sin gcc')

    def test_barra(self):
        """se llena en 6-9 s de derrape segun la deriva; no carga sin derrape, con poca deriva ni despacio"""
        dt = 1 / 60
        for deriva, seg in ((25, 7.0), (-25, 7.0), (20, 8.75), (12, 8.75), (28.75, 7.0 / 1.15), (60, 7.0 / 1.15)):
            pasos, carga = corre('carga', 1, deriva, 200, dt)[0]
            self.assertEqual(carga, 1.0); self.assertAlmostEqual(pasos * dt, seg, delta=0.05)
            self.assertTrue(6.0 <= pasos * dt <= 9.0)
        for derrapa, deriva, kmh in ((0, 30, 200), (1, 8.0, 200), (1, 30, 59), (1, 0, 300)):
            self.assertEqual(corre('carga', derrapa, deriva, kmh, dt)[0], [0, 0.0])

    def test_ley(self):
        """la cima queda 0,80 m sobre el techo; el tiempo y las distancias de vuelo de la parabola con g = 15,6"""
        for techo in (3.20, 4.41, 1.32):
            r = corre('ley', techo)[0]; cima = techo + SOBRE; T = math.sqrt(8 * cima / G)
            self.assertAlmostEqual(r[0], cima, places=5); self.assertAlmostEqual(r[1], T, places=4)
            for k, kmh in enumerate((150, 220, 290)):
                v = kmh / (3.6 * HUD)
                self.assertAlmostEqual(r[2 + 2 * k], v * T, delta=0.01); self.assertAlmostEqual(r[3 + 2 * k], v * (T + 0.30) + 8.0, delta=0.01)
        r = corre('ley', 3.20)[0]
        self.assertAlmostEqual(r[1], 1.432, places=3); self.assertAlmostEqual(r[2], 95.1, delta=0.1); self.assertAlmostEqual(r[6], 183.8, delta=0.1)

    def test_curva(self):
        """la parabola: 0 en los extremos, la cima justa en el centro y nunca mas; morro arriba en la subida y abajo en
        la bajada, 0 al despegar, en la cima y al tocar; el punto mas bajo del coche nunca bajo el suelo"""
        for cima in (4.0, 5.21):
            c = np.array(corre('curva', cima, 200)); u, h, cab, bajo = c.T
            self.assertAlmostEqual(h[0], 0); self.assertAlmostEqual(h[-1], 0, places=5); self.assertAlmostEqual(h.max(), cima, places=5)
            self.assertEqual(int(h.argmax()), 100); self.assertTrue((h <= cima + 1e-6).all())
            np.testing.assert_allclose(h, 4 * cima * u * (1 - u), atol=1e-5); np.testing.assert_allclose(h, h[::-1], atol=1e-5)
            self.assertTrue((cab[1:100] > 0).all() and (cab[101:-1] < 0).all())
            for k in (0, 100, 200): self.assertAlmostEqual(cab[k], 0, places=5)
            self.assertAlmostEqual(np.abs(cab).max(), 0.11, places=4)
            self.assertTrue((bajo >= -1e-6).all() and (bajo <= h + 1e-6).all()); self.assertAlmostEqual(bajo[100], cima, places=5)

    def test_vuelo(self):
        """el vuelo paso a paso: dura T, la velocidad no cambia y aterriza en un paso; con un golpe cae sin volver a subir"""
        for cima, dt in ((4.0, 1 / 60), (5.21, 1 / 60), (4.0, 1 / 50)):
            T = math.sqrt(8 * cima / G); v = np.array(corre('vuelo', cima, 97.4, dt))
            self.assertEqual(v[-1, 1], 0); self.assertEqual(v[-1, 2], 0); self.assertTrue((v[:-1, 1] == 1).all())
            self.assertTrue((v[:, 5] == v[0, 5]).all())                           # la velocidad del despegue, siempre
            self.assertAlmostEqual(len(v) - 1, math.ceil(T / dt - 1e-4), delta=1)   # pasos hasta tocar
            self.assertAlmostEqual(v[:, 2].max(), cima, delta=0.01); self.assertTrue((v[:, 2] <= cima + 1e-5).all())
            for ug in (0.2, 0.5, 0.8):
                g = np.array(corre('vuelo', cima, 97.4, dt, ug)); k = int(np.argmax(g[:, 1] == 2))
                self.assertTrue(k > 0 and g[-1, 1] == 0 and g[-1, 2] == 0)
                self.assertTrue((np.diff(g[k:, 2]) <= 1e-6).all())                 # desde el golpe solo baja
                self.assertLess(g[-1, 0] - g[k, 0], T)                             # y toca antes de lo que duraba el vuelo
                self.assertTrue((g[:, 5] == g[0, 5]).all())

    def test_zonas(self):
        """SALTO.DAT de tools/salto_zonas.py leido en C: las mismas respuestas que cabe() y un fichero roto se rechaza"""
        rnd = random.Random(7); zonas = {}
        for seg in (0, 3, 17, 33):
            z = []; s = 60.0
            for _ in range(rnd.randint(1, 9)):
                a = s + rnd.randint(1, 80) * 4.0; b = a + rnd.randint(21, 300) * 4.0; z.append((a, b)); s = b
            zonas[seg] = z
        zonas[5] = []
        dat = sz.empaqueta(zonas, 7.08); self.assertEqual(sz.desempaqueta(dat)[2], {k: v for k, v in zonas.items() if v})
        with tempfile.NamedTemporaryFile(delete=False) as f: f.write(dat)
        try:
            pr = []
            for _ in range(3000):
                seg = rnd.choice((0, 3, 5, 17, 33, 2, 40, -1)); z = zonas.get(seg, [])
                if z and rnd.random() < 0.6:
                    a, b = rnd.choice(z); s = rnd.choice((a, a - 0.125, a + 0.125, b - 100, rnd.uniform(a - 50, b + 50))); l = rnd.choice((b - s, b - s + 0.125, b - s - 0.125, rnd.uniform(0, 300)))
                else: s, l = rnd.uniform(0, 6000), rnd.uniform(0, 300)
                s, l = round(s * 8) / 8, max(0.0, round(l * 8) / 8); pr.append((seg, s, l))
            sal = corre('zona', f.name, entrada=''.join('%d %.3f %.3f\n' % p for p in pr) + '17 0 -2\n5 0 -2\n')
            self.assertEqual(sal[0], [34, 7.08])
            for (seg, s, l), r in zip(pr, sal[1:]): self.assertEqual(int(r[0]), int(sz.cabe(zonas.get(seg, []), s, l)), (seg, s, l))
            self.assertAlmostEqual(sal[-2][0], sum(b - a for a, b in zonas[17])); self.assertEqual(sal[-2][1], len(zonas[17])); self.assertEqual(sal[-1], [0, 0])
            for roto in (b'SLT0' + dat[4:], dat[:15], dat[:16] + b'\xff\x7f\x02\x00' + dat[20:]):
                with open(f.name, 'wb') as g: g.write(roto)
                self.assertEqual(corre('zona', f.name, entrada='0 0 0\n')[0], ['ROTO'])
        finally:
            os.unlink(f.name)

    def test_calzada(self):
        """la calzada de las franjas de la colision, como tools/salto_zonas.py: la tira de material de carretera del centro"""
        casos = [  # (franjas [(desvio, material)], limite derecho, calzada esperada del centro)
            ([(-14, 2), (-9, 11), (-8, 1), (8, 11), (9, 2)], 14, (-8, 8)),             # tierra / arcen / asfalto / arcen / tierra
            ([(-12, 25), (-10, 11), (-8, 23), (2, 1), (8, 11), (10, 25)], 14, (-8, 8)),  # nieve y asfalto seguidos: una calzada
            ([(-11, 11), (-6, 1), (6, 11), (10, 1), (16, 11)], 20, (-6, 6)),           # dos calzadas (FLOR): la del centro
            ([(-10, 11), (-8, 20), (8, 11)], 10, (-8, 8)),                             # el tablero de un puente
            ([(-10, 2), (-3, 11), (3, 2)], 10, None),                                  # el centro en el arcen
            ([(-10, 11), (-8, 1), (-1, 5), (1, 1), (8, 11)], 10, None)]                # un muro en el centro
        ent = ''; esp = []
        for fr, lim, cz in casos:
            f = fr + [(lim, 0)] * (10 - len(fr)); R = np.zeros((1, sz.C_BANDA + 20)); R[0, sz.C_LIM + 1] = lim
            R[0, sz.C_BANDA:] = np.array(f, float).ravel()
            c = sz.calzada(R)[0]; self.assertEqual(tuple(c) if cz else (0, 0), cz or (0, 0))
            for x in (0.0, -5.0, 5.5, 7.9, 12.0):
                ent += '%g %g ' % (x, lim) + ' '.join('%g %g' % p for p in f) + '\n'; esp.append((x, cz))
        sal = corre('calzada', entrada=ent)
        for (x, cz), r in zip(esp, sal):
            if x == 0.0: self.assertEqual(r, [1.0, cz[0], cz[1]] if cz else [0.0])
            elif cz and cz[0] <= x < cz[1] and r[0]: self.assertEqual(r[1:], list(map(float, cz)))


if __name__ == '__main__':
    unittest.main()
