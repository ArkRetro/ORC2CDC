"""(Rev 2.15.43) la limpieza de la carroceria de tools/conv_stl_coche.py (stl_malla.voltea_cuchillas y
conv_stl_coche.sueltos) con mallas sinteticas, y tools/coche_revisa.py sobre el Firebird generado si se le da
(FIREBIRD_DAT=<carpeta con COCHE12.DAT y COCHE12L.DAT>): nada flotando y las astillas por debajo de las de la 2.15.42."""
import os, sys, unittest
from pathlib import Path
import numpy as np
import comun  # noqa: F401
TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import stl_malla as sm, conv_stl_coche as cs, coche_revisa as cr


def _cuchilla():
    """un cuadrado de 0,2 m partido por una cuchilla: c casi en la recta a-b (angulo menor ~0,3 grados)"""
    V = np.array([(0, 0, 0), (.2, 0, 0), (.1, .0005, 0), (.1, -.1, 0), (.1, .1, 0)], float)
    # a=0 b=1 c=2 (cuchilla), d=3 debajo (vecino por a-b), e=4 arriba (con a-c y c-b)
    F = np.array([(0, 1, 2), (1, 0, 3), (0, 2, 4), (2, 1, 4)])
    return V, F


class Limpieza(unittest.TestCase):
    def test_voltea(self):
        V, F = _cuchilla()
        self.assertEqual(len(cr.astillas(V[F])), 1)
        F2, M2, n = sm.voltea_cuchillas(V, F, np.zeros(len(F), np.int64), largo=.05)
        self.assertGreaterEqual(n, 1)
        self.assertEqual(len(cr.astillas(V[F2])), 0)
        self.assertEqual(len(F2), len(F))
        # misma orientacion (todas hacia +z) y la misma area
        N = np.cross(V[F2][:, 1] - V[F2][:, 0], V[F2][:, 2] - V[F2][:, 0])
        self.assertTrue((N[:, 2] > 0).all())
        a0 = np.linalg.norm(np.cross(V[F][:, 1] - V[F][:, 0], V[F][:, 2] - V[F][:, 0]), axis=1).sum()
        self.assertAlmostEqual(float(np.linalg.norm(N, axis=1).sum()), float(a0), places=9)

    def test_no_voltea_otro_material(self):
        V, F = _cuchilla()
        F2, _, n = sm.voltea_cuchillas(V, F, np.array([0, 1, 0, 0]), largo=.05)
        self.assertEqual(n, 0)
        self.assertTrue((F2 == F).all())

    def test_sueltos(self):
        def caja(o, l):
            P = np.array([(x, y, z) for x in (0, l) for y in (0, l) for z in (0, l)], float) + o
            Q = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
            return P, np.array(Q)
        Vg, Fg = caja((0, 0, 0), 1.0)                       # la carroceria
        Vs, Fs = caja((.3, 1.05, .3), .05)                  # 5 cm por encima: flota
        Vp, Fp = caja((.6, 1.003, .6), .05)                 # 3 mm por encima: toca
        V = np.vstack([Vg, Vs, Vp]); F = np.vstack([Fg, Fs + 8, Fp + 16])
        Vt, Ft = caja((5, 5, 5), .1)                        # forros lejos
        sel = cs.sueltos(V, F, Vt, Ft)
        self.assertEqual(int(sel.sum()), 12)
        self.assertTrue(sel[12:24].all())


@unittest.skipUnless(os.environ.get('FIREBIRD_DAT'), 'FIREBIRD_DAT=<carpeta con COCHE12.DAT>: el Firebird generado')
class Firebird(unittest.TestCase):
    def test_revisa(self):
        d = os.environ['FIREBIRD_DAT']
        for nombre, antes in (('COCHE12.DAT', 171), ('COCHE12L.DAT', 125)):     # (astillas de los de la 2.15.42)
            fl, ast = cr.revisa(os.path.join(d, nombre), dice=lambda *a: None)
            self.assertEqual(fl, [], nombre)
            self.assertLess(len(ast), antes // 2, nombre)


if __name__ == '__main__':
    unittest.main()
