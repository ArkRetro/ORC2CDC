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
                    str(RAIZ / 'comun' / 'boost.c'), str(RAIZ / 'comun' / 'turbo_taxi.c'), '-lm', '-o', BIN], check=True)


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

    def test_crucero_delorean(self):
        muestras = corre('crucero', 4, 70, 1/60)
        nivelado = [m for m in muestras if abs(m[2]-4)<1e-5 and abs(m[3])<1e-4]
        self.assertAlmostEqual(len(nivelado)/60, 1, delta=1/60)
        self.assertAlmostEqual(muestras[-1][0], math.sqrt(32/G)+1, delta=1/60)
        self.assertEqual(muestras[-1][1:3], [0, 0])
        self.assertTrue(all(m[5] == 70 for m in muestras))
        caida = corre('crucero', 4, 70, 1/60, .5)
        self.assertTrue(any(m[1] == 2 for m in caida))
        self.assertEqual(caida[-1][1:3], [0, 0])

    def test_hover(self):
        """el vuelo largo del DeLorean: 20 s de despegar a tocar, sube y baja a 4 m/s como mucho, a la cima; pliega las
        ruedas en 0,7 s al despegar y las despliega antes de tocar (verticales al tocar); por debajo de lo libre"""
        dt = 1 / 60; v = 100.0
        m = corre('hover', 4, v, dt)
        self.assertAlmostEqual(m[-1][0], 20.0, delta=0.05); self.assertEqual(m[-1][1:4], [0, 0, 0])
        self.assertAlmostEqual(max(x[2] for x in m), 4.0, places=4)
        for a, b in zip(m, m[1:]): self.assertLessEqual(abs(b[2] - a[2]), 4.0 * dt + 1e-4)
        lleno = next(x[0] for x in m if x[3] >= 1.0); self.assertAlmostEqual(lleno, 0.7, delta=2 * dt)
        abajo = [x for x in m if x[1] == 4 and x[2] < 0.05]
        self.assertTrue(all(x[3] < 0.02 for x in abajo[1:]))                 # tocando: ruedas verticales
        despl = [x[0] for x in m if x[0] > 10 and x[3] < 1.0]; self.assertGreaterEqual(despl[-1] - despl[0], 0.65)

    def test_hover_obstaculos(self):
        """baja ANTES del obstaculo (mira v x 1,5 s por delante) y pasa por debajo con el coche y la holgura"""
        dt = 1 / 60; v = 100.0
        m = corre('hover', 4, v, dt, -1, '600,700,5.0', '1200,1400,3.0')
        for t, f, h, p, s, li in m:
            if li < 12: self.assertLessEqual(h, li - 1.38 - 0.30 + 1e-4, (t, s))
        self.assertAlmostEqual(m[-1][0], 20.0, delta=0.05)

    def test_hover_aterriza_antes(self):
        """pedido el aterrizaje (la union, la meta, el tiempo): toca en h / 4 s, con las ruedas ya verticales"""
        dt = 1 / 60
        m = corre('hover', 4, 100.0, dt, 500)
        self.assertAlmostEqual(m[-1][4], 600.0, delta=4.0); self.assertEqual(m[-1][1], 0)
        m = corre('hover', 4, 100.0, dt, 30)                                  # recien despegado, aun plegando
        self.assertLess(m[-1][0], 1.5); self.assertEqual(m[-1][1:4], [0, 0, 0])

    def test_rebufo(self):
        """la barra del DeLorean tambien se llena con 10 s de rebufo; sin rebufo no cambia"""
        c, sin = corre('rebufo', 10, 1 / 60)[0]
        self.assertAlmostEqual(c, 1.0, places=5); self.assertAlmostEqual(sin, 0.5, places=6)
        c, _ = corre('rebufo', 5, 1 / 60)[0]; self.assertAlmostEqual(c, 0.5, delta=0.01)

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

    def test_apoyo(self):
        """el techo hace de suelo: con un vehiculo debajo al bajar, el coche se queda sobre su techo (roce de 5 cm) sin
        hundirse, cae al librarlo con la gravedad del salto y toca; la altura es continua (sin saltos) y la velocidad no cambia"""
        dt = 1 / 60
        for cima, techo in ((4.0, 3.20), (5.21, 4.41), (5.21, 3.18)):
            T = math.sqrt(8 * cima / G)
            for t0, t1 in ((0.5 * T, 0.5 * T + 0.7), (0.0, T + 0.3), (0.7 * T, T + 1.2)):
                r = corre('apoyo', cima, 97.4, dt, techo, t0, t1); tc = r[-1][0]; v = np.array(r[:-1]); t, fase, h, vh, cab, vel, ap, tap = v.T
                self.assertEqual(fase[-1], 0); self.assertEqual(h[-1], 0); self.assertTrue((vel == vel[0]).all())
                dentro = (t >= t0) & (t < t1) & (np.arange(len(t)) > int(0.5 * T / dt) + 1)      # bajando con el techo debajo
                self.assertTrue((h[dentro[:len(h)]][:-1] >= techo + 0.05 - 1e-4).all())           # nunca se hunde en el
                self.assertTrue(ap.any()); self.assertTrue((np.abs(h[ap == 1] - (techo + 0.05)) < 1e-4).all()); self.assertTrue((vh[ap == 1] == 0).all())
                self.assertTrue((np.abs(np.diff(np.r_[0.0, h])) <= 4 * cima / T * dt + 0.25).all())  # continua: lo de un paso de caida como mucho
                k1 = int(np.nonzero(ap)[0][-1])                                                   # el ultimo paso apoyado
                self.assertTrue((np.diff(h[k1:]) <= 1e-6).all()); self.assertTrue((fase[k1:-1] == 3).all())
                self.assertAlmostEqual(t[-1] - t[k1], tc, delta=2.5 * dt)                         # la caida libre desde el techo
                self.assertAlmostEqual(tc, math.sqrt(2 * (techo + 0.05) / G), places=4)
                self.assertAlmostEqual(tap[-1], ap.sum() * dt, delta=1e-3); self.assertTrue((np.abs(cab[ap == 1][8:]) < 0.02).all())
            # un techo que ya no esta cuando baja: la parabola de siempre
            r = np.array(corre('apoyo', cima, 97.4, dt, techo, 0.0, 0.3 * T)[:-1]); self.assertFalse(r[:, 6].any()); self.assertTrue((r[:-1, 1] == 1).all())
            self.assertAlmostEqual(r[-1, 0], T, delta=1.5 * dt)
            # un golpe estando apoyado: a la caida con fisica (fase 2), sin apoyo ya
            r = np.array(corre('apoyo', cima, 97.4, dt, techo, 0.0, 0.85 * T, 0.8)[:-1]); k = int(np.argmax(r[:, 1] == 2)); self.assertTrue(k > 0 and r[-1, 1] == 0)

    def test_aceleron(self):
        """el aceleron del taxi en el Firebird: la ley de siempre (3 s hasta el objetivo, 6 de empuje, 4 de caida) y el
        despegue (turbo_taxi_suelta): deja de empujar, no avanza en el aire y al tocar baja con la caida del turbo, sin escalon"""
        dt = 1 / 60; punta, obj = 141.6, 177.26
        base = np.array(corre('aceleron', punta, obj, dt, -1, 0)); t, est, tope, acel, chis, act, v = base.T
        k0 = int(np.argmax(est == 2)); self.assertAlmostEqual(t[k0], 1.3 + dt, delta=2.5 * dt)       # freno 1,1 s y gas
        self.assertFalse((est[:k0] >= 2).any()); self.assertTrue((est[k0:k0 + 359] == 2).all()); self.assertEqual(est[k0 + 361], 3)
        self.assertAlmostEqual(v[k0 + 180], obj, delta=0.6); self.assertTrue((v <= obj + 1e-3).all())   # 3 s hasta el objetivo; nunca lo pasa
        self.assertTrue((chis[k0:k0 + 83] > 0).all() and (chis[k0 + 85:] == 0).all())               # 1,40 s de chispas
        k3 = k0 + 360; self.assertTrue((np.diff(tope[k3:k3 + 240]) <= 1e-4).all()); self.assertAlmostEqual(tope[k3 + 241], punta, places=3)
        self.assertEqual(est[-1], 0); self.assertAlmostEqual(v[k3 + 300], punta, delta=0.5)
        for ts, pausa in ((1.0, 1.432), (3.5, 1.635), (0.2, 3.6)):                                  # despega a ts s del disparo
            r = np.array(corre('aceleron', punta, obj, dt, ts, pausa))
            ks = int(np.argmax(np.abs(r[:len(base), 0] - base[:len(r), 0]) > 1e-3)) if len(r) else 0  # la primera linea distinta: el despegue
            self.assertTrue((r[:ks] == base[:ks]).all()); self.assertAlmostEqual(base[ks - 1, 0] - base[k0, 0], ts, delta=3 * dt)
            d = r[ks]; self.assertEqual(list(d[[1, 3, 4]]), [3, 0, 0]); self.assertAlmostEqual(d[2], obj, places=3)   # a la caida, sin empuje ni chispas
            self.assertAlmostEqual(d[0] - r[ks - 1, 0], pausa, delta=1e-3); self.assertEqual(d[6], r[ks - 1, 6])     # en el aire: ni avanza ni cambia la velocidad
            tr = r[ks + 1:]; self.assertTrue((tr[:, 3] <= 0).all()); self.assertTrue((tr[:, 4] == 0).all())         # ya no empuja
            self.assertTrue((np.diff(tr[:240, 2]) <= 1e-4).all()); self.assertAlmostEqual(tr[241, 2], punta, places=3)   # el tope baja en 4 s desde el objetivo
            self.assertTrue((np.diff(tr[:, 6]) >= -22.0 * dt - 1e-4).all())                         # sin escalon de velocidad al tocar
            self.assertLessEqual(abs(tr[0, 6] - d[6]), 22.0 * dt + 6.0 * dt + 1e-4); self.assertAlmostEqual(tr[400, 6], punta, delta=0.5)
        r = np.array(corre('aceleron', punta, obj, dt, -1, 1.5, 'arm'))                             # despega armado (frenando): la secuencia se olvida
        self.assertFalse((r[:, 1] >= 2).any()); self.assertTrue((r[:, 3] == 0).all()); self.assertTrue((r[:, 6] <= punta + 0.2).all())

    def test_sobre(self):
        """caer sobre un vehiculo con el orden del juego (el apoyo se decide un paso antes, con la huella alargada lo que
        avanza en un paso): a 150 m/s de diferencia sobre un coche corto y bajo ni se lo salta ni se hunde en el; y un golpe
        solo es de los que entran desde fuera (lo metido, lo de un paso), nunca desde dentro"""
        dt = 1 / 60
        for cima, v, vt, lk, techo in ((4.0, 177.3, 27.3, 2.0, 1.32), (5.21, 177.3, 27.3, 2.0, 1.32), (4.0, 177.3, 27.3, 5.6, 3.20), (5.21, 109.2, 27.7, 8.3, 4.41),
                                       (4.0, 44.3, 27.7, 5.6, 3.20), (4.0, 60.0, 62.0, 2.0, 1.50), (5.21, 130.0, 27.7, 2.0, 1.32)):
            T = math.sqrt(8 * cima / G); clases = {0: 0, 2: 0, 3: 0}; rel = v - vt
            for dx in (0.0, 0.9, 1.7):
                d = -14.0
                while d < rel * T + 14.0:
                    if abs(d) <= lk + 2.2 + 0.05 and dx < 1.9: d += 0.37; continue                      # (ya solapados al despegar: no es un salto)
                    cl, hol, met, tap, dh = corre('sobre', cima, v, vt, lk, techo, d, dx)[0]; clases[int(cl)] += 1
                    if hol < 90: self.assertGreaterEqual(hol, -1e-3, (cima, v, vt, techo, d, dx))        # con el debajo, nunca por debajo de su techo
                    if cl == 2: self.assertLessEqual(met, abs(rel) * dt + 0.05, (cima, v, vt, techo, d, dx))   # el golpe: de frente o por detras, lo de un paso
                    if cl == 3: self.assertGreater(tap, 0)                                               # (el tope de BOOST_APOYO_T lo pone el juego: boost_apoyo_vale)
                    self.assertLessEqual(dh, 4 * cima / T * dt + 0.25)                                   # la altura, continua
                    d += 0.37 if abs(rel) > 5 else 0.11
            self.assertGreater(clases[3], 0, (cima, v, vt, techo)); self.assertGreater(clases[0], 0)     # se apoya en unos (no se lo salta) y pasa limpio en otros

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

    def test_vuelo_fuera_de_calzada(self):
        """(DeLorean, ronda 13) en el vuelo largo (fase 4) la superficie bajo las ruedas es siempre el asfalto liso (2),
        tambien sobre el arcen (8), la hierba o la arena (fuera de la calzada no frena); en el suelo, la de verdad"""
        for sup in (2, 1 << 8, 1 << 10, 1 << 11, 1 << 12, 1):
            self.assertEqual(corre('sup', 4, sup)[0][0], 2)
            for fase in (0, 1, 2, 3):
                self.assertEqual(corre('sup', fase, sup)[0][0], sup)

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
