"""La VRAM del selector de musica (Rev 2.15.33, docs/ECTO1.md "Selector de musica"). Con OR2_MENU (un MENU.DAT del Mod:
no hay datos del juego en el repositorio) comprueba sobre el fichero:
  (a) que la VRAM de la cabecera de MUSICA2 (pan[][7]) es la suma real de sus texturas (comun/menu.c, asegura(),
      decide con ella si echa otra pantalla antes de subirla);
  (b) que COMUN + MUSICA + la lista k, en bloques de pvr_mem (tam + 4 redondeado a 32), caben en la VRAM que deja libre
      el menu sin el coche 3D (1824K medidos en Flycast) con 64K de margen: con la tarjeta 17 de la 2.15.32 la lista 2
      pedia 1822,8K y solo subia con la VRAM sin trocear;
  (c) que las tarjetas que dicen las marcas de MUSICA2 (como menu_inicia en comun/menu.c) son las del carrusel
      MUSICA_L2 (20 + 40 (n - 1) + 1 cuadros) y que cada una tiene su tramo TEMAk."""
import os, unittest
import comun  # noqa: F401  (tools/ en sys.path)
import menu_musica as mm

VRAM_MENU = 1824 * 1024                     # VRAM libre del menu sin el coche 3D (PVRMAPA al arrancar, Flycast)
MARGEN = 64 * 1024
MARCAS = (0x32525753, 0x35314D54, 0x36314D54, 0x37314D54)   # SWR2, TM15, TM16, TM17 (comun/musica.h)


def bloques(D, nombre):
    p = D.pan[D.p(nombre)]
    return sum((len(D.tex[i][4]) + 4 + 31) & ~31 for i in range(p[5], p[5] + p[6]))


def tarjetas(D):
    """las de la lista 2 segun las marcas (menu_inicia): 13 sin ninguna"""
    r = D.pan[D.p('MUSICA2')][8:12]
    if r[0] != MARCAS[0]: return 13
    if r[1] != MARCAS[1]: return 14
    if r[2] != MARCAS[2]: return 15
    if r[3] != MARCAS[3]: return 16
    q = D.pan[D.p('MUSICA1')][8:10]                       # (Rev 2.15.52 y 2.15.64) la 18 y la 19: 'RC33' y 'RC34' en MUSICA1
    return 17 if q[0] != 0x33334352 else 18 if q[1] != 0x34334352 else 19 if D.pan[D.p('MUSICA1')][10] != 0x35334352 else 21 if D.pan[D.p('MUSICA1')][11] == 0x36334352 else 20   # (2.15.71: 'RC35'; 2.15.79: 'RC36')


@unittest.skipUnless(os.environ.get('OR2_MENU'), 'sin OR2_MENU (un MENU.DAT del Mod)')
class MenuVram(unittest.TestCase):
    def setUp(self):
        self.D = mm.Dat(os.environ['OR2_MENU'])

    def test_a_cabecera_real(self):
        D = self.D; p = D.pan[D.p('MUSICA2')]
        real = sum(len(D.tex[i][4]) for i in range(p[5], p[5] + p[6]))
        self.assertEqual(p[7], real, 'MUSICA2: cabecera %dK, texturas %dK' % (p[7] >> 10, real >> 10))

    def test_b_cabe_el_selector(self):
        D = self.D
        for k in range(3):
            v = bloques(D, 'COMUN') + bloques(D, 'MUSICA') + bloques(D, 'MUSICA%d' % k)
            self.assertLessEqual(v, VRAM_MENU - MARGEN, 'lista %d: %.1fK de VRAM (limite %dK)' % (
                k, v / 1024, (VRAM_MENU - MARGEN) >> 10))

    def test_c_tarjetas(self):
        D = self.D; n = tarjetas(D)
        self.assertEqual(D.grp[D.g('MUSICA_L2')][1], 20 + 40 * (n - 1) + 1, 'cuadros del carrusel para %d tarjetas' % n)
        u = D.u('MUSICA_L2')
        tramos = {t[0].rstrip(b'\0') for t in D.tra if t[1] == u}
        for k in range(n): self.assertIn(b'TEMA%d' % k, tramos)
        self.assertNotIn(b'TEMA%d' % n, tramos)


if __name__ == '__main__':
    unittest.main()
