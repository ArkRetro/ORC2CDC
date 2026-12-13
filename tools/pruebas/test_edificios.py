"""tools/edificios.py: la caja de lejos fuera de las secciones de cerca y las UV de los cristales, con datos sinteticos
(sin datos del juego)"""
import unittest
import numpy as np
import comun
import edificios as ed

NODO = np.dtype([('c', '<f4', 3), ('r', '<f4'), ('fl', '<u4'), ('cartel', '<i4'), ('rel', '<u4', 2)])


def ruta_recta(n=200):
    R = np.zeros((n, 3)); R[:, 2] = np.arange(n) * 4.0
    return R


class Mapa(unittest.TestCase):
    def test_circulo(self):
        h = w = 64; y, x = np.mgrid[:h, :w]; a = np.zeros((h, w, 4), np.uint8)
        a[..., 3] = np.where((x - 31.5) ** 2 + (y - 31.5) ** 2 < 30 ** 2, 255, 0)
        self.assertTrue(ed.es_mapa(a))
        a[..., 3] = 255                                           # (una fachada normal: opaca entera)
        self.assertFalse(ed.es_mapa(a))

    def test_uv_reflejo(self):
        # una fachada vertical a 30 m a la izquierda de una ruta recta (x = 30), de 0 a 60 m de alto
        R = ruta_recta()
        P = np.array([(30, 0, 300), (30, 60, 300), (30, 0, 340), (30, 60, 340)], float)
        uv = ed.uv_reflejo(P, R)
        r = np.linalg.norm(uv - 0.5, axis=1)
        self.assertTrue((r <= ed.R_MAX + 1e-6).all())             # dentro del circulo opaco
        self.assertLess(r[1], r[0]); self.assertLess(r[3], r[2])  # lo alto, mas cerca del centro (el cielo)
        self.assertGreater(np.ptp(uv, 0).max(), 0.05)             # no un solo texel
        np.testing.assert_array_equal(uv, ed.uv_reflejo(P, R))   # determinista


class Lejos(unittest.TestCase):
    def nodos(self):
        N = np.zeros(3, NODO)
        N[0]['c'] = (20, 10, 400); N[0]['r'] = 30                 # caja de lejos
        N[1]['c'] = (20, 10, 402); N[1]['r'] = 25                 # la torre de cerca, dentro de ella
        N[2]['c'] = (500, 0, 400); N[2]['r'] = 10                 # algo lejano sin version de cerca
        return N

    def test_de_lejos(self):
        R = ruta_recta(); ns = 100; N = self.nodos()            # secciones de 2 puntos: s = 8 m x seccion
        V = np.zeros((ns, 3), bool)
        V[:20, 0] = True                                          # la caja: de 0 a 160 m (a 240 m o mas de ella)
        V[30:70, 1] = True                                        # la torre: de 240 a 560 m (cerca)
        V[:, 2] = True; V[50, 2] = False
        self.assertEqual(ed.de_lejos(N, R, V), [0])
        V2 = V.copy(); V2[:, 1] = False                           # sin version de cerca: no se toca
        self.assertEqual(ed.de_lejos(N, R, V2), [])
        V3 = V.copy(); V3[45, 0] = True                           # la caja tambien de cerca: no es de lejos
        self.assertEqual(ed.de_lejos(N, R, V3), [])

    def test_de_cerca(self):
        N = self.nodos(); ns = 100; g = np.array([0, 0, 1, 1, 2])   # mallas -> nodo
        V = np.zeros((ns, 3), bool); V[:20, 0] = True; V[30:70, 1] = True
        G = np.zeros((ns, 5), bool); G[:, 0:2] = True; G[:40, 2:4] = True   # la PVS veia la caja siempre; la torre hasta 40
        G2 = G.copy(); G2[20:, 0:2] = False                       # (aplica: la caja fuera de cerca)
        G3 = ed.de_cerca(G, G2, V, N, g, [0])
        self.assertTrue(G3[30:70, 2:4].all())                     # la torre donde el original la dibuja
        self.assertFalse(G3[70:, 2:4].any())                      # y nada mas
        self.assertFalse(G3[20:, 0:2].any())
        np.testing.assert_array_equal(G3[:, 4], G[:, 4])


if __name__ == '__main__':
    unittest.main()
