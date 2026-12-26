"""tools/lamparas_tunel.py (rama lamp2): los tuneles iluminados y sus emisores de luz, con una etapa sintetica (sin datos
del juego) y, si se dan, con datos de verdad. OR2_LAMP="carpeta de datos": comprueba ademas que salen las etapas con
tunel iluminado conocidas (LASV, SNOW, METR, ALAS, MAYA) y ninguna de SEQU ni PALM, y que el fichero se repite byte a byte"""
import os, struct, subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np
import comun
import lamparas_tunel as lt, sombra_ruta as sr


def etapa_sintetica():
    """ORD7 minimo: una recta de 480 m hacia +z con calzada de 8 + 8 m; un tunel (techo opaco a 8 m) de s 100 a 300 con
    una lampara blanca translucida a cada lado (x -6 y +5) cada 16 m (dos mallas por lampara) y una antorcha naranja de
    recorte en x -9 (a la derecha de la ruta: la derecha es (-fz, fx)) cada 32 m; un puente de 40 m (s 380-420) con un rotulo claro suelto debajo"""
    V = []; M = [[], [], [], []]
    def malla(lista, p, tex, col=0xFFFFFFFF):
        p = np.asarray(p, np.float32); M[lista].append((p.mean(0), float(np.ptp(p, 0).max()), len(V), len(p), tex))
        for q in p: V.append((q, col))
    for z in range(100, 300, 20): malla(0, [(-12, 8, z), (12, 8, z), (-12, 8, z + 20), (12, 8, z + 20)], 0, 0xFF404040)
    malla(0, [(-12, 7, 380), (12, 7, 380), (-12, 7, 420), (12, 7, 420)], 0, 0xFF404040)
    for z in range(108, 300, 16):
        for x in (-6.0, 5.0):
            malla(2, [(x - 0.5, 7, z - 1), (x + 0.5, 7, z - 1), (x - 0.5, 7, z + 1), (x + 0.5, 7, z + 1)], 1)
            malla(2, [(x - 0.5, 6.8, z - 1), (x + 0.5, 6.8, z - 1), (x - 0.5, 6.8, z + 1), (x + 0.5, 6.8, z + 1)], 1)
    for z in range(116, 300, 32): malla(1, [(-9, 2.5, z), (-9, 3.5, z), (-9, 2.5, z + 0.5), (-9, 3.5, z + 0.5)], 2)
    malla(2, [(3, 4, 400), (4, 4, 400), (3, 5, 400), (4, 5, 400)], 1)
    tex = [(4, 4, 1, 0, 0, 32, 0x8410), (4, 4, 1, 2, 32, 32, 0xFFFF), (4, 4, 1, 1, 64, 32, 0xFCC8)]   # gris, blanca, naranja (565)
    nr, fpr = 121, 5 + sr.NPERF
    R = np.zeros((nr, fpr), np.float32); R[:, 2] = np.arange(nr) * 4.0; R[:, 3] = R[:, 4] = 8.0
    mallas = [m for l in M for m in l]; listas = np.cumsum([0] + [len(l) for l in M])
    b = bytearray(b'ORD7' + struct.pack('<5I', len(mallas), len(V), nr, fpr, len(tex)) + struct.pack('<5I', *listas) + struct.pack('<3I', 0, 0, 0))
    for t in tex: b += struct.pack('<6I', *t[:6])
    for c, r, v0, n, t in mallas: b += struct.pack('<4f2I2i', *c, r, v0, n, t, -1)
    for p, c in V: b += struct.pack('<5fI', *p, 0, 0, c)
    b += R.tobytes()
    while len(b) & 31: b += b'\0'
    for t in tex: b += struct.pack('<H', t[6]) * 16
    return bytes(b)


class Lamparas(unittest.TestCase):
    def setUp(self):
        self.m = sr.Ord7(etapa_sintetica())

    def test_tunel_y_emisores(self):
        tun, E, cub = lt.emisores(self.m)
        self.assertEqual(len(cub), 2, cub)                               # el tunel y el puente
        self.assertEqual(len(tun), 1, tun)                               # el puente no lleva luces: no es un tunel
        self.assertLessEqual(abs(tun[0][0] - 100), 4); self.assertLessEqual(abs(tun[0][1] - 300), 4)
        blancas = E[E[:, 4] > 200]; llamas = E[E[:, 4] <= 200]
        self.assertEqual(len(blancas), 24); self.assertEqual(len(llamas), 6)   # 12 filas x 2 lados (dos mallas por lampara) y 6 antorchas
        self.assertEqual(sorted(set(np.round(blancas[:, 1], 1).tolist())), [-5.0, 6.0])   # el lado, con signo: + derecha = (-fz, fx), aqui -x
        self.assertTrue(np.allclose(np.diff(np.unique(np.round(blancas[:, 0]))), 16.0))
        self.assertTrue(np.allclose(blancas[:, 2], 6.9, atol=0.11))        # la altura sobre la calzada
        self.assertTrue(np.allclose(llamas[:, 1], 9.0, atol=0.01)); self.assertTrue((llamas[:, 3] > llamas[:, 5] + 100).all())   # naranjas
        self.assertFalse(((E[:, 0] > 350)).any())                        # el rotulo del puente no es un emisor

    def test_fichero_repetible(self):
        tun, E, _ = lt.emisores(self.m)
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, 'a'), os.path.join(d, 'b')
            lt.escribe(a, {3: (tun, E[:, :8])}); lt.escribe(b, {3: lt.emisores(self.m)[:2]})
            x = Path(a).read_bytes(); self.assertEqual(x, Path(b).read_bytes())
            self.assertEqual(x[:4], b'LMP2'); self.assertLess(len(x), 400)
            T = lt.lee(x); self.assertEqual(list(T), [3])
            t2, E2 = T[3]
            self.assertEqual(len(E2), len(E)); self.assertTrue(np.allclose(E2[:, 0], E[:, 0], atol=0.07)); self.assertTrue(np.allclose(E2[:, 1], E[:, 1], atol=0.13))
            self.assertTrue(np.allclose(E2[:, 2], E[:, 2], atol=0.26)); self.assertTrue(np.allclose(E2[:, 3:6], E[:, 3:6], atol=4.1))
            self.assertTrue((np.diff(E2[:, 0]) >= 0).all())              # de menor a mayor s (el juego busca por biseccion)
            lt.escribe_lmp1(a, {3: (tun, E[:, :8])}); self.assertEqual(Path(a).read_bytes()[:4], b'LMP1')

    def test_datos(self):
        D = os.environ.get('OR2_LAMP')
        if not D: self.skipTest('sin OR2_LAMP (datos del juego)')
        Z = lt.segs_zonas(D)
        with tempfile.TemporaryDirectory() as d:
            sal = [Path(d) / 'salida con espacios ñ', Path(d) / 'b']
            for s in sal:
                r = subprocess.run([sys.executable, '-I', str(comun.TOOLS / 'lamparas_tunel.py'), D, str(s)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
            x = (sal[0] / 'LAMPARAS.DAT').read_bytes(); self.assertEqual(x, (sal[1] / 'LAMPARAS.DAT').read_bytes())
            T = lt.lee(x); zonas = {Z.get(seg) for seg in T}
            print('\n  %s: %d bytes, %s' % (D, len(x), ', '.join('%s SEG%02d %d' % (Z.get(s), s, len(T[s][1])) for s in sorted(T))))
            for z in ('LASV', 'SNOW', 'METR', 'ALAS', 'MAYA'): self.assertIn(z, zonas)
            for z in ('SEQU', 'PALM', 'ALPI'): self.assertNotIn(z, zonas)
            self.assertLess(len(x), 8192)
            for tun, E in T.values():
                self.assertGreaterEqual(len(E), lt.EMIS_MIN)
                for s0, s1 in tun: self.assertGreaterEqual(s1 - s0, lt.TRAMO_MIN - 4)


if __name__ == '__main__':
    unittest.main()
