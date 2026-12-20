"""(Rev 2.15.46) tools/vaina_sonido.py: los cuatro trozos de VSFX.DAT (sin ffmpeg: un audio sintetico)"""
import os, struct, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import vaina_sonido as vs
import delorean_sonido as ds


class VainaSonido(unittest.TestCase):
    def setUp(self):
        t = np.arange(int(95 * ds.HZ)) / ds.HZ
        self.x = 0.3 * np.sin(2 * np.pi * (90 + 0.5 * t) * t)          # un tono que sube despacio, 95 s

    def test_trozos(self):
        m = vs.corta(self.x, vs.TROZOS)
        self.assertEqual(len(m), 4)
        for (a, b), pcm in zip(vs.TROZOS, m):
            self.assertEqual(len(pcm), int(round(b * ds.HZ)) - int(round(a * ds.HZ)))
            self.assertAlmostEqual(np.abs(pcm).max() / 32767.0, ds.PICO, places=2)   # -3 dBFS de pico
        sueltas = [p for k, p in enumerate(m) if k != vs.BUCLE]
        for p in sueltas: self.assertLess(abs(int(p[0])) + abs(int(p[-1])), 200)  # entrada y salida fundidas

    def test_bucle_sin_salto(self):
        b = vs.corta(self.x, vs.TROZOS)[vs.BUCLE].astype(float)
        paso = np.abs(np.diff(b)).max()
        self.assertLessEqual(abs(b[0] - b[-1]), 1.5 * paso)                 # el final empalma con el principio

    def test_dls1(self):
        d = ds.empaqueta(vs.corta(self.x, vs.TROZOS))
        self.assertEqual(d[:4], b'DLS1'); self.assertEqual(struct.unpack_from('<I', d, 4)[0], 4)
        for k in range(4):
            o, n, mu, hz = struct.unpack_from('<4I', d, 8 + 16 * k)
            self.assertEqual(o % 32, 0); self.assertLessEqual(o + n, len(d)); self.assertEqual(hz, ds.HZ)


if __name__ == '__main__':
    unittest.main()
