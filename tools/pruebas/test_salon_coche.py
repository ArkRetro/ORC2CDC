"""tools/salon_coche.py (el nombre de un coche del Salon redibujado en su sitio de un atlas VQ) con un atlas sintetico
(sin datos del juego): el libro no cambia, solo cambian los indices de los bloques del rectangulo, lo de fuera queda
texel a texel como estaba y lo de dentro se parece al dibujo pedido. Con OR2_SALON (un SALON.DAT de verdad, con su
MENU.DAT al lado o en OR2_SALON_MENU) ademas la herramienta entera: repetible, mismo tamano y solo los tres sprites."""
import os, subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np
import comun
TOOLS = Path(__file__).resolve().parent.parent
import salon_coche as sc, vq


def atlas(w=64, h=32):
    """fondo transparente, una banda de 'letras' oscuras y otra clara: lo que lleva un atlas de rotulos"""
    a = np.zeros((h, w, 4), np.uint8); r = np.random.RandomState(7)
    a[2:12, 2:40] = (51, 51, 51, 255); a[2:12, 6:40:5] = (0, 0, 0, 0)
    a[16:30, 4:60] = (238, 238, 238, 255); a[18:28, 8:56:3] = (17, 17, 17, 255)
    a[14, :, :] = r.randint(0, 255, (w, 4))
    return a


class SalonCoche(unittest.TestCase):
    def test_redibuja_en_su_sitio(self):
        a = atlas(); datos, _ = vq.codifica(a, 2); tex = (64, 32, 0x102, 0, datos)
        antes = vq.decodifica(datos, 64, 32, 2)
        rect = (3, 1, 39, 13)                                   # bordes impares: comparte bloques con lo de fuera
        nuevo = np.zeros((12, 36, 4), float); nuevo[2:10, 4:30:2] = (51, 51, 51, 255)
        b = sc.vq_redibuja(tex, rect, nuevo)
        self.assertEqual(len(b), len(datos)); self.assertEqual(b[:2048], datos[:2048])   # el libro, intacto
        self.assertEqual(sc.vq_redibuja(tex, rect, nuevo), b)   # repetible
        des = vq.decodifica(b, 64, 32, 2)
        fuera = np.ones((32, 64), bool); fuera[0:14, 2:40] = False   # los bloques de 2x2 que toca el rectangulo
        self.assertTrue((des[fuera] == antes[fuera]).all())
        self.assertFalse((des[1:13, 3:39] == antes[1:13, 3:39]).all())
        al = des[1:13, 3:39, 3].astype(float) - nuevo[..., 3]   # la forma (el alfa) sale casi entera
        self.assertLess(np.abs(al).mean(), 40.0)

    @unittest.skipUnless(os.environ.get('OR2_SALON'), 'sin OR2_SALON (un SALON.DAT de tools/conv_salon.py)')
    def test_datos(self):
        import menu_musica as mm
        ent = Path(os.environ['OR2_SALON']); menu = os.environ.get('OR2_SALON_MENU', str(ent.parent / 'MENU.DAT'))
        with tempfile.TemporaryDirectory() as t:
            for k in ('a', 'b'):
                r = subprocess.run([sys.executable, '-I', str(TOOLS / 'salon_coche.py'), str(ent), os.path.join(t, k), '--nombre',
                                    'PONTIAC FIREBIRD', '--menu', menu, '--sin-colores'], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            A = Path(t, 'a', 'SALON.DAT').read_bytes()
            self.assertEqual(A, Path(t, 'b', 'SALON.DAT').read_bytes())
            D0 = mm.Dat(str(ent)); D1 = mm.Dat(os.path.join(t, 'a', 'SALON.DAT'))
            self.assertEqual(len(A), D0.escribe(os.path.join(t, 'c.dat')))
            self.assertEqual((D0.spr, D0.pie, D0.lay), (D1.spr, D1.pie, D1.lay))
            dif = [k for k in range(len(D0.raw)) if D0.raw[k] != D1.raw[k]]   # solo k_modelo[13] y k_modelo[28] de SAL1
            o = D0.raw.find(b'SAL1') + 8 + 259 * 12 + 0xd1 * 4 + 26 * 4 + 392
            self.assertEqual(dif, [o + 4 * 13, o + 4 * 28]); self.assertEqual((D1.raw[dif[0]], D1.raw[dif[1]]), (0, 0))
            cambiadas = [i for i in range(len(D0.tex)) if D0.tex[i] != D1.tex[i]]
            self.assertEqual(cambiadas, sorted({e[0] for e in sc.TABLA['550 BARCHETTA']}))
            for i in cambiadas:
                self.assertEqual(D0.tex[i][4][:2048], D1.tex[i][4][:2048])
                d = (D0.rgba(i) != D1.rgba(i)).any(2); ys, xs = np.nonzero(d)
                for y, x in zip(ys[::7], xs[::7]):
                    self.assertTrue(any(ti == i and r[0] - 1 <= x <= r[2] and r[1] - 1 <= y <= r[3] for ti, r, _ in sc.TABLA['550 BARCHETTA']), (i, x, y))


if __name__ == '__main__':
    unittest.main()
