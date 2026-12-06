"""tools/menu_coche.py --color-fijo con una tabla sintetica (sin datos del juego): la ficha del sitio k y su variante
"_t" (k + 15) quedan con el color 0 libre y los otros siete en -3 (comun/menu.c c_fijo), con el color inicial 0, y
las demas fichas no cambian; aplicarlo dos veces da lo mismo."""
import struct, unittest
import numpy as np
import comun
import menu_coche as mc


class _D: pass


class MenuCoche(unittest.TestCase):
    def test_color_fijo(self):
        o = 64; r = np.random.RandomState(3)
        col = r.randint(-2, 140, (30, 8)).astype('<i2'); ini = r.randint(0, 8, 30).astype(np.int8)
        t = bytes(range(30)) + bytes(60) + col.tobytes() + ini.tobytes() + b'cola'
        D = _D(); D.mnu2 = struct.pack('<8I', 0, 0, 0, 0, o, 0, 0, 0) + bytes(o - 32) + t
        antes = D.mnu2; mc.color_fijo(D, 12); una = D.mnu2; mc.color_fijo(D, 12)
        self.assertEqual(D.mnu2, una); self.assertEqual(len(una), len(antes))
        c2 = np.frombuffer(una, '<i2', 240, o + 90).reshape(30, 8); i2 = np.frombuffer(una, np.int8, 30, o + 570)
        for s in range(30):
            if s in (12, 27): self.assertEqual(c2[s].tolist(), [-1] + [-3] * 7); self.assertEqual(int(i2[s]), 0)
            else: self.assertEqual(c2[s].tolist(), col[s].tolist()); self.assertEqual(int(i2[s]), int(ini[s]))
        self.assertEqual(una[:o + 90], antes[:o + 90]); self.assertEqual(una[o + 600:], antes[o + 600:])


if __name__ == '__main__':
    unittest.main()
