"""(Rev 2.15.78) tools/retoca_coche.py: las normales del reflejo siguen a la chapa y las luces animadas toman el color nuevo"""
import struct, unittest
import comun
import numpy as np
import retoca_coche as rc
from conv_stl_coche import VT


def coche(giro=0.0, color=0xFF0C2466):
    """un cuadrado (tira de 4) que mira hacia arriba, girado sobre x"""
    P = np.array([[0, 0, 0], [1, 0, 0], [0, 0, 1], [1, 0, 1]], float); s, c = np.sin(giro), np.cos(giro)
    v = np.zeros(4, VT); v['x'] = P[:, 0]; v['y'] = -s * P[:, 2]; v['z'] = c * P[:, 2]; v['c'] = color
    return dict(v=v, mall=[(0, 0, 0, 0, 0, 4, 0, 0)], esp={0: (2, 0, 0, 0)}, vd=np.full(4, 0x80000000 | (0x81 << 8), '<u4'), blob=b'')


class Retoca(unittest.TestCase):
    def test_igual(self):
        vd, g = rc.normales(coche(), coche()); self.assertTrue((vd == coche()['vd']).all()); self.assertEqual(g.max(), 0)

    def test_giro(self):
        vd, g = rc.normales(coche(), coche(np.radians(30))); self.assertTrue(np.allclose(g, 30, atol=.01))
        n = [np.int8(np.uint8((int(vd[0]) >> s) & 255)) for s in (0, 8, 16)]; self.assertEqual(int(vd[0]) >> 24, 0x80)   # (la luz, igual)
        self.assertTrue(np.allclose(np.array(n) / 127., [0, -np.cos(np.radians(30)), -np.sin(np.radians(30))], atol=.01), n)

    def test_luces(self):
        A, B = coche(), coche(color=0xFF0F43BC); k = b'KIT1' + struct.pack('<4IfI2f', 13, 0, 1, 0, 1, 0, 1, 1) + struct.pack('<4I', 0, 0, 0xFF78AAFF, 0xFF0C2466)
        b = bytearray(b'ORD7' + struct.pack('<13I', 0, 0, 0, 0, 0, *[0] * 8) + k); self.assertEqual(rc.luces(A, B, b), 1)
        self.assertEqual(struct.unpack_from('<2I', b, len(b) - 8), (0xFF78AAFF, 0xFF0F43BC))


if __name__ == '__main__': unittest.main()
