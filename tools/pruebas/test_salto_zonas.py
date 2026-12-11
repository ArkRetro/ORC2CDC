"""tools/salto_zonas.py (rama kitt-sal): las zonas de salto del turbo boost con una etapa sintetica (sin datos del juego):
recta, curva, tunel, puente alto, portico fino, senal translucida, resplandor, copa de arbol (cartel) y calzada estrecha.
OR2_SALTO="carpeta de datos": comprueba ademas con los datos de verdad que salen zonas en las 30 etapas del modo OutRun,
que ninguna cae en un tunel iluminado de LAMPARAS.DAT y que el fichero se repite byte a byte."""
import os, struct, subprocess, sys, tempfile, unittest
import numpy as np
import comun
import salto_zonas as sz, sombra_ruta as sr

LARGO = 2000.0                                                  # m de la etapa sintetica
CURVA = (1700.0, 1860.0, 250.0)                                 # de s a s, radio


def etapa_sintetica(estrecha=(1500.0, 1540.0)):
    """ORD7 minimo: una carretera hacia +z (la derecha de la ruta es -x) de 8 + 8 m de asfalto con arcen y tierra, recta
    hasta s 1700 y despues una curva de radio 250 m. Sobre ella: un portico fino (una viga de 10 cm a 5,5 m en s 302, entre
    dos puntos de la ruta), el resplandor translucido de una farola (s 450, a 6 m: no cuenta), una senal translucida de
    textura opaca (s 500, a 5 m), un puente alto y corto (s 1000-1010, a 9 m: no estorba), un tunel (techo a 12 m de s
    1100 a 1300), la copa de un arbol en un cartel junto a la calzada (s 1450, lado 9,5 m, 3 m de radio, a 4-8 m) y un
    tramo de calzada estrecha (3 + 3 m)"""
    V = []; M = [[], [], [], []]
    def malla(lista, p, tex, nodo=-1, col=0xFFFFFFFF):
        p = np.asarray(p, np.float32); M[lista].append((p.mean(0), float(np.ptp(p, 0).max()), len(V), len(p), tex, nodo))
        for q in p: V.append((q, col))
    malla(0, [(-10, 5.5, 302.0), (10, 5.5, 302.0), (-10, 5.8, 302.1), (10, 5.8, 302.1)], 0)                 # la viga del portico
    malla(2, [(-3.5, 5.5, 450), (-2.5, 5.5, 450), (-3.5, 6.5, 450), (-2.5, 6.5, 450)], 1)                   # resplandor (alfa bajo)
    malla(2, [(-4, 5, 500), (0, 5, 500), (-4, 6, 500), (0, 6, 500)], 2)                                     # senal (textura opaca)
    malla(0, [(-12, 9, 1000), (12, 9, 1000), (-12, 9, 1010), (12, 9, 1010)], 0)                             # puente alto
    for z in range(1100, 1300, 20): malla(0, [(-12, 12, z), (12, 12, z), (-12, 12, z + 20), (12, 12, z + 20)], 0)   # tunel
    malla(1, [(-3, 4, 0), (3, 4, 0), (-3, 8, 0), (3, 8, 0)], 0, nodo=0)                                     # la copa, en el marco de su cartel
    tex = [(4, 4, 1, 0, 0, 32, 0x8410), (4, 4, 2, 2, 32, 32, 0x2FFF), (4, 4, 2, 2, 64, 32, 0xFFFF)]         # gris 565; 4444 alfa 2 / 15; 4444 opaca
    nr = int(LARGO / 4) + 1; fpr = sz.C_BANDA + 2 * sz.NBANDA
    R = np.zeros((nr, fpr), np.float32); th = 0.0; x = z = 0.0
    for i in range(nr):
        s = 4.0 * i; R[i, 0], R[i, 2] = x, z
        if CURVA[0] <= s < CURVA[1]: th += 4.0 / CURVA[2]
        x += 4.0 * np.sin(th); z += 4.0 * np.cos(th)
        a = 3.0 if estrecha[0] <= s <= estrecha[1] else 8.0
        R[i, 3] = R[i, 4] = a; R[i, sz.C_LIM] = R[i, sz.C_LIM + 1] = 14.0
        fr = [(-14, 2), (-a - 1, 11), (-a, 1), (a, 11), (a + 1, 2)] + [(14, 0)] * 5
        R[i, sz.C_BANDA:] = np.array(fr, np.float32).ravel()
    nodos = [((9.5, 0, 1450), 5.0, 0x10, 0)]                    # el cartel 0: en x = +9.5 del mundo (lado -9,5: a la izquierda)
    cart = np.eye(4, dtype=np.float32); cart[3, :3] = (9.5, 0, 1450)
    mallas = [m for l in M for m in l]; listas = np.cumsum([0] + [len(l) for l in M])
    b = bytearray(b'ORD7' + struct.pack('<5I', len(mallas), len(V), nr, fpr, len(tex)) + struct.pack('<5I', *listas) + struct.pack('<3I', len(nodos), 1, 0))
    for t in tex: b += struct.pack('<6I', *t[:6])
    for c, r, v0, n, t, nd in mallas: b += struct.pack('<4f2I2i', *c, r, v0, n, t, nd)
    for p, c in V: b += struct.pack('<5fI', *p, 0, 0, c)
    b += R.tobytes()
    for c, r, fl, ct in nodos: b += struct.pack('<4fIi2I', *c, r, fl, ct, 0, 0)
    b += cart.tobytes()
    while len(b) & 31: b += b'\0'
    for t in tex: b += struct.pack('<H', t[6]) * 16
    return bytes(b)


class SaltoZonas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = sr.Ord7(etapa_sintetica()); cls.z, cls.info = sz.etapa(cls.m)

    def dentro(self, s): return sz.cabe(self.z, s, 0.0)

    def test_recta_y_extremos(self):
        self.assertTrue(self.dentro(100)); self.assertTrue(sz.cabe(self.z, 80, 180))      # un vuelo de 180 m en la primera recta
        self.assertFalse(self.dentro(sz.INI - 4)); self.assertTrue(self.dentro(sz.INI))
        self.assertFalse(self.dentro(LARGO - sz.FIN + 4)); self.assertFalse(self.dentro(LARGO - 4))

    def test_curva(self):
        for s in (1700, 1750, 1800, 1856): self.assertFalse(self.dentro(s), s)
        self.assertTrue(self.dentro(1660)); self.assertFalse(self.info['recta'][int(1780 / 4)]); self.assertTrue(self.info['recta'][int(900 / 4)])
        k = sz.curvatura(self.m.ruta); self.assertAlmostEqual(float(k[int(1780 / 4)]), -1 / CURVA[2], delta=2e-4)   # (hacia +x: a la izquierda); self.assertAlmostEqual(float(abs(k[200])), 0, delta=1e-6)

    def test_portico_fino(self):
        """la viga de 10 cm entre dos puntos de la ruta no se escapa, y quita MARGEN_OBS m a cada lado"""
        for s in (292, 300, 304, 312): self.assertFalse(self.dentro(s), s)
        self.assertTrue(self.dentro(284)); self.assertTrue(self.dentro(320))
        self.assertFalse(sz.cabe(self.z, 200, 180))                                      # un vuelo que pasaria bajo el portico
        g = [o for o in sz.grupos_obst(self.info) if 296 <= o[0] <= 308]; self.assertEqual(len(g), 1); self.assertAlmostEqual(g[0][2], 5.5, delta=0.3)

    def test_translucidos(self):
        """el resplandor de una farola no es un obstaculo; una senal translucida de textura opaca si"""
        self.assertTrue(self.dentro(450)); self.assertFalse(self.info['obst'][int(450 / 4)])
        self.assertFalse(self.dentro(500)); self.assertTrue(self.info['obst'][int(500 / 4)])

    def test_puente_alto_y_tunel(self):
        """bajo un puente corto mas alto que la altura libre se puede; en un tunel (y MARGEN_TUNEL antes y despues) no"""
        self.assertTrue(self.dentro(1004)); self.assertFalse(self.info['obst'][251])
        for s in (1100, 1200, 1296, 1100 - 20, 1300 + 20): self.assertFalse(self.dentro(s), s)
        self.assertTrue(self.dentro(1100 - sz.MARGEN_TUNEL - 8)); self.assertTrue(self.dentro(1300 + sz.MARGEN_TUNEL + 8))
        self.assertEqual(len(self.info['cubs']), 1); self.assertAlmostEqual(self.info['cubs'][0][2], 12.0, delta=0.2)

    def test_cartel(self):
        """la copa de un arbol (un cartel que gira hacia la camara) junto a la calzada: en algun giro pasa sobre ella"""
        self.assertFalse(self.dentro(1450)); self.assertTrue(self.info['obst'][int(1448 / 4)] or self.info['obst'][int(1452 / 4)])
        self.assertTrue(self.dentro(1400))

    def test_calzada_estrecha(self):
        for s in (1500, 1520, 1540): self.assertFalse(self.dentro(s), s)
        self.assertFalse(self.info['firme'][int(1520 / 4)]); self.assertTrue(self.info['firme'][int(1400 / 4)])
        np.testing.assert_allclose(sz.calzada(self.m.ruta)[int(1520 / 4)], (-3, 3)); np.testing.assert_allclose(sz.calzada(self.m.ruta)[10], (-8, 8))

    def test_intervalos_y_fichero(self):
        """intervalos de LARGO_MIN m o mas, ordenados y sin solapes; el fichero se lee igual y sale siempre el mismo"""
        self.assertTrue(len(self.z) >= 5)
        for a, b in self.z: self.assertGreaterEqual(b - a, sz.LARGO_MIN)
        for (a, b), (c, d) in zip(self.z, self.z[1:]): self.assertLess(b, c)
        dat = sz.empaqueta({3: self.z, 7: []}); libre, k, z = sz.desempaqueta(dat)
        self.assertEqual(z, {3: self.z}); self.assertAlmostEqual(libre, sz.LIBRE, places=4); self.assertEqual(dat, sz.empaqueta({3: self.z, 7: []}))
        self.assertLess(len(dat), 2048)
        self.assertEqual(sz.intervalos([0, 1, 1, 1, 0, 1] + [1] * 30 + [0], 84.0), [(20.0, 140.0)])

    def test_altura_libre(self):
        """LIBRE = la cima mas alta (techo del trafico mas alto + 0,80) + el coche + la holgura; con menos altura libre
        la viga a 5,5 m deja de estorbar"""
        self.assertAlmostEqual(sz.LIBRE, 4.41 + 0.80 + 1.27 + 0.6, places=2)
        z, info = sz.etapa(self.m, 5.0); self.assertTrue(sz.cabe(z, 302, 0)); self.assertFalse(sz.cabe(z, 500, 0))

    def test_perfil_vuelo(self):
        """VUELO.DAT (el vuelo largo del DeLorean): la altura libre sobre la calzada, ensanchada VUELO_MARGEN m, redondeada
        hacia abajo a VUELO_SALTO; el resplandor no cuenta y lo de mas de VUELO_TOPE m tampoco; el fichero se lee igual"""
        li = sz.perfil(self.m); t = sz.tramos_libre(li)
        self.assertAlmostEqual(sz.libre_en(t, 302), 5.5, delta=0.01)            # la viga
        self.assertAlmostEqual(sz.libre_en(t, 302 - sz.VUELO_MARGEN), 5.5, delta=0.01)
        self.assertEqual(sz.libre_en(t, 302 - sz.VUELO_MARGEN - 12), sz.VUELO_TOPE)
        self.assertAlmostEqual(sz.libre_en(t, 1004), 9.0, delta=0.01)           # el puente, mas bajo que el tope
        self.assertEqual(sz.libre_en(t, 450), sz.VUELO_TOPE)                    # el resplandor
        self.assertAlmostEqual(sz.libre_en(t, 500), 5.0, delta=0.01)            # la senal
        self.assertEqual(sz.libre_en(t, 1200), sz.VUELO_TOPE)                   # el techo del tunel, a 12 m: no limita
        dat = sz.empaqueta_vuelo({3: t}); tope, paso, d = sz.desempaqueta_vuelo(dat)
        self.assertEqual(d, {3: t}); self.assertEqual((tope, paso), (sz.VUELO_TOPE, sz.PASO)); self.assertEqual(dat, sz.empaqueta_vuelo({3: t}))
        for i0, i1, dm in t: self.assertTrue(0 <= i1 - i0 < 256 and dm % 5 == 0)

    def test_datos(self):
        D = os.environ.get('OR2_SALTO')
        if not D: self.skipTest('sin OR2_SALTO (datos del juego)')
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            for t in (t1, t2):
                subprocess.run([sys.executable, '-I', str(comun.TOOLS / 'salto_zonas.py'), D, t, '--jobs', '4'], check=True, stdout=subprocess.DEVNULL)
            a = open(os.path.join(t1, 'SALTO.DAT'), 'rb').read(); self.assertEqual(a, open(os.path.join(t2, 'SALTO.DAT'), 'rb').read())
        libre, k, z = sz.desempaqueta(a); self.assertEqual(sorted(z), sorted(sz.SEGS_OUTRUN)); self.assertLess(len(a), 2048)
        import lamparas_tunel as lt
        for seg in (6, 13, 22, 23, 29):                       # SNOW, METR, LASV, ALAS, MAYA: ninguna zona toca un tunel iluminado
            tun, E, cub = lt.emisores(sr.lee_ord7(D, 'SEG%02d.DAT' % seg)); self.assertTrue(tun)
            for s0, s1 in tun:
                for a_, b_ in z[seg]: self.assertTrue(b_ < s0 or a_ > s1, (seg, s0, s1, a_, b_))


if __name__ == '__main__':
    unittest.main()
