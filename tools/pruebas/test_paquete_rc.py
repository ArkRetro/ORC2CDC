"""(Rev 2.15.75) el paquete cifrado de RetroCars (tools/paquete_rc.py) y el modo desde la ISO de windows/outrun_taxi.py, sin datos de
ningun juego: coches ORD7 minimos hechos aqui. Con OR2_PAQUETE=<retrocars.orc> y OR2_ISO_DATOS=<datos de la ISO>, tambien el de verdad"""
import os, struct, sys, tempfile, unittest
from unittest import mock
import comun
import numpy as np
import paquete_rc as pq
sys.path.insert(0, str(comun.TOOLS.parent / 'windows'))
import outrun_taxi as ot


def ord7(tex, mallas):
    """un ORD7 con CEX2 / ANI1: tex [bytes]; mallas [(pieza, textura, x, y, z, u, v, color)]"""
    blob = b''.join(tex); T = b''; o = 0
    for t in tex: T += struct.pack('<6I', 8, 8, 1, 0, o, len(t)); o += len(t)
    M = b''; V = b''; n = 0
    from conv_stl_coche import VT
    for p, t, *c in mallas:
        k = len(c[0]); M += struct.pack('<4f2Iii', 0, 0, 0, 0, n, k, t, p << 8); n += k
        v = np.zeros(k, VT)
        for a, w in zip(('x', 'y', 'z', 'u', 'v', 'c'), c): v[a] = w
        V += v.tobytes()
    e = b'CEX2' + struct.pack('<5I', 0, 0, 0, 0, 0) + b'ANI1' + bytes(4) + bytes(28) + bytes(240)
    h = struct.pack('<13I', len(mallas), n, len(e) // 4, 1, len(tex), 0, 0, 0, 0, 0, 0, 0, 0)
    b = b'ORD7' + h + T + M + V + e
    return b + bytes(-len(b) % 32) + blob


R = np.random.default_rng(7)
JUEGO = R.integers(0, 256, 128, np.uint8).tobytes(); PROPIA = R.integers(0, 256, 128, np.uint8).tobytes()
X, U = R.random((3, 6)).astype(np.float32), R.random((2, 6)).astype(np.float32); C = np.full(6, 0xFFC08040, np.uint32)
DON = ord7([PROPIA[::-1], JUEGO], [(0, 0, *X, *U[::-1], C), (4, 1, *X, *U, C)])


class Paquete(unittest.TestCase):
    def banco(self, t):
        D, R_, I = (os.path.join(t, x) for x in ('D', 'R', 'I'))
        for d in (D, R_, I): os.makedirs(d)
        rueda = (4, 0, X[0] * 0.5 + 1, X[1] * 0.5, X[2] * 0.5 - 1, *U, pq._oscuro(C, .225))
        for n in pq.COCHES: open(os.path.join(D, n), 'wb').write(ord7([JUEGO, PROPIA], [rueda] if '12' in n else [(0, 1, *X, *U, C)]))
        for n in pq.SONIDOS + pq.CANCIONES: open(os.path.join(D, n), 'wb').write(n.encode() * 9)
        for n in pq.RECURSOS: open(os.path.join(R_, n), 'wb').write(b'PNG ' + n.encode())
        for k in range(15):
            for l in ('', 'L'): open(os.path.join(I, 'COCHE%02d%s.DAT' % (k, l)), 'wb').write(DON)
        for n, _, _ in pq.CERRADURAS: open(os.path.join(I, n), 'wb').write(b'de la iso ' + n.encode())
        p = os.path.join(t, 'rc.orc'); pq.crea(p, D, R_, I, informe=lambda s: None); return D, R_, I, p

    def llaves(self, I, *solo): return [(n, open(os.path.join(I, n), 'rb').read()) for n in solo or [c[0] for c in pq.CERRADURAS]]

    def test_ida_y_vuelta(self):
        with mock.patch.object(pq, 'VUELTAS', 10), tempfile.TemporaryDirectory() as t:
            D, R_, I, p = self.banco(t); cab, fs = pq.contenido(p, self.llaves(I))
            for n in pq.COCHES: self.assertNotIn(JUEGO, fs[n][1]); self.assertIn(PROPIA, fs[n][1])          # nada del juego dentro
            self.assertEqual([h[0] for h in cab['huecos']['COCHE12.DAT']], ['T', 'M'])
            s = os.path.join(t, 's'); r = os.path.join(t, 'r')
            pq.abre(p, None, s, r, t, informe=lambda x: None, donantes=I, it=self.llaves(I))
            for n in pq.COCHES + pq.SONIDOS + pq.CANCIONES:
                a, b = open(os.path.join(D, n), 'rb').read(), open(os.path.join(s, n), 'rb').read()
                if '12' in n:                                          # (mallas ajustadas: el redondeo del ultimo bit)
                    va, vb = pq._ord7(a)['v'], pq._ord7(b)['v']
                    for k in 'xyz': self.assertLess(np.abs(va[k] - vb[k]).max(), 1e-5)
                    self.assertTrue((va['c'] == vb['c']).all())
                else: self.assertEqual(a, b)
            self.assertEqual(sorted(os.listdir(r)), sorted(pq.RECURSOS))

    def test_cerraduras(self):
        """cualquiera de las tres abre; otra ISO, no; y nada legible sin abrirlo"""
        with mock.patch.object(pq, 'VUELTAS', 10), tempfile.TemporaryDirectory() as t:
            D, R_, I, p = self.banco(t)
            for n, _, _ in pq.CERRADURAS: self.assertEqual(len(pq.contenido(p, self.llaves(I, n))[1]), len(pq.COCHES + pq.SONIDOS + pq.CANCIONES + pq.RECURSOS))
            with self.assertRaises(pq.Fallo) as e: pq.contenido(p, [(n, b'otra') for n, _, _ in pq.CERRADURAS])
            self.assertIn('SLES-53998', str(e.exception))
            b = open(p, 'rb').read()
            for x in (b'COCHE', b'PNG ', b'KITT', PROPIA): self.assertNotIn(x, b)

    def test_danado(self):
        with mock.patch.object(pq, 'VUELTAS', 10), tempfile.TemporaryDirectory() as t:
            D, R_, I, p = self.banco(t); b = bytearray(open(p, 'rb').read()); b[-100] ^= 1; open(p, 'wb').write(b)
            with self.assertRaises(pq.Fallo) as e: pq.contenido(p, self.llaves(I))
            self.assertIn('danado', str(e.exception))

    def test_indices_cambiados(self):
        """la textura y la malla se buscan por su huella aunque en otro orden"""
        with mock.patch.object(pq, 'VUELTAS', 10), tempfile.TemporaryDirectory() as t:
            D, R_, I, p = self.banco(t)
            otro = ord7([JUEGO, PROPIA[::-1]], [(4, 0, *X, *U, C), (0, 1, *X, *U[::-1], C)])
            for k in range(15):
                for l in ('', 'L'): open(os.path.join(I, 'COCHE%02d%s.DAT' % (k, l)), 'wb').write(otro)
            pq.abre(p, None, t + '/s', t + '/r', t, informe=lambda x: None, donantes=I, it=self.llaves(I))
            self.assertEqual(open(t + '/s/COCHE10.DAT', 'rb').read(), open(D + '/COCHE10.DAT', 'rb').read())

    @unittest.skipUnless(os.environ.get('OR2_PAQUETE') and os.environ.get('OR2_ISO_DATOS'), 'sin el paquete de verdad')
    def test_de_verdad(self):
        I = os.environ['OR2_ISO_DATOS']; don = pq.Donantes(I)
        cab, fs = pq.contenido(os.environ['OR2_PAQUETE'], self.llaves(I))
        self.assertEqual(sorted(fs), sorted(pq.COCHES + pq.SONIDOS + pq.CANCIONES + pq.RECURSOS))
        for n in pq.NUNCA: self.assertNotIn(n, fs)
        for n in pq.COCHES: self.assertEqual(pq._quedan(fs[n][1], don), 0, n)


class Reflejo(unittest.TestCase):
    """(Rev 2.15.78) el mapa de reflejo del juego con las bandas del autor: en el paquete, solo las bandas"""
    def mapas(self):
        import vq
        r = np.random.default_rng(3); y, x = np.mgrid[0:256, 0:256]
        o = np.kron(r.integers(0, 200, (32, 32)), np.ones((8, 8))); cod = lambda a: vq.codifica(np.dstack([a] * 3 + [a * 0 + 255]).clip(0, 255).astype(np.uint8), 1, tiempo=60.0)[0]
        return cod(o), cod(.3 * o + 120 * np.exp(-((y - 170) / 14.) ** 2) + 10)

    def test_bandas(self):
        o, r = self.mapas(); p = pq._bandas(r, o); self.assertEqual(len(p), len(r))
        L = np.frombuffer(p, np.uint8, 3 * 72 * 72, 268).reshape(72, 72, 3).mean(2); O = pq._mapa(o).mean(2)[::4, ::4][:64, :64]
        self.assertLess(L[:20].std(), 6)                                                          # sin rastro del mapa del juego
        self.assertLess(np.sqrt(((pq._mapa(pq._reflejo(p, o)) - pq._mapa(r)) ** 2).mean()), 8)
        self.assertTrue(pq._retocado(r, p)); self.assertFalse(pq._retocado(o, p))

    def test_disco_al_dia(self):
        """un disco reciente recibe los coches con sus propios huecos, sin la ISO; el de otra forma se queda"""
        with mock.patch.object(pq, 'VUELTAS', 10), tempfile.TemporaryDirectory() as t:
            D, R_, I, p = Paquete().banco(t); s = os.path.join(t, 's'); os.makedirs(s); viejo = X * .9
            for n in pq.COCHES + ['FAROS.DAT']: open(os.path.join(s, n), 'wb').write(open(os.path.join(D if 'COCHE' in n else I, n), 'rb').read())
            open(s + '/COCHE10.DAT', 'wb').write(ord7([JUEGO, PROPIA], [(0, 1, *viejo, *U, C)])); raro = ord7([JUEGO], [(0, 0, *X, *U, C)]); open(s + '/COCHE11.DAT', 'wb').write(raro)
            av = []; self.assertIn('COCHE10.DAT', pq.pon_al_dia(p, s, av.append)); self.assertEqual(len(av), 1)
            self.assertEqual(open(s + '/COCHE10.DAT', 'rb').read(), open(D + '/COCHE10.DAT', 'rb').read())
            self.assertEqual(open(s + '/COCHE11.DAT', 'rb').read(), raro)
            os.remove(s + '/FAROS.DAT'); self.assertRaises(pq.Fallo, pq.pon_al_dia, p, s, av.append)


class DelDisco(unittest.TestCase):
    def test_sin_taxi(self):
        """un disco de la clasica (sin MUS67.ADP) no vale para el taxi"""
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(t + '/g'); open(t + '/g/COCHE07.DAT', 'wb').write(b'F50')
            with self.assertRaises(SystemExit) as e: ot.del_disco(t + '/g', t + '/s', lambda s: None)
            self.assertIn('RetroCars', str(e.exception))

    def test_solo_lo_ajeno(self):
        """del disco solo salen el taxi, ALL I WANT, la vaina y las canciones de terceros"""
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(t + '/g')
            for f in ('COCHE07.DAT', 'MUS67.ADP', 'MUS72.ADP', 'COCHE09.DAT', 'COCHE12.DAT', 'MENU.DAT', 'KITT.DAT'): open(t + '/g/' + f, 'wb').write(f.encode())
            open(t + '/g/COCHES.DAT', 'wb').write(b'CCH1' + bytes(range(15)))      # (con los Ferrari: la 9 no es la vaina)
            self.assertEqual(ot.del_disco(t + '/g', t + '/s', lambda s: None), ['COCHE07.DAT', 'MUS67.ADP', 'MUS72.ADP'])


class Canciones(unittest.TestCase):
    def test_carpeta(self):
        """la mas completa; si falta alguna se pide hasta tenerlas o seguir sin ellas; sin dialogos, solo se avisa"""
        import retrocars_iso as ri
        T = ['knight_rider.mp3', 'power_of_love.mp3', 'ghostbusters.mp3', 'splash_wave_remaster.mp3', 'supneo.jpg']
        with tempfile.TemporaryDirectory() as t:
            car = os.path.join(t, 'OR_RetroCars'); al = os.path.join(t, 'canciones'); otra = os.path.join(t, 'otra')
            for d in (os.path.join(car, 'extras'), al, otra): os.makedirs(d)
            self.assertEqual(sorted(ri.faltan(al)), sorted(T)); self.assertEqual(sorted(ri.faltan(None)), sorted(T))
            pide, aqui, elige = [], ot.AQUI, ot.elige_canciones
            try:
                ot.AQUI = os.path.join(t, 'programa'); ot.elige_canciones = lambda f: (pide.append(f), otra if len(pide) == 1 else None)[1]
                l = []; ot.carpeta_canciones(car, {'sin': True}, l.append); self.assertEqual(pide, []); self.assertIn('faltan', l[0])
                for f in T[:3]: open(os.path.join(al, f), 'wb').close()
                self.assertEqual(ot.carpeta_canciones(car, {'sin': True}, l.append), al)
                l = []; self.assertEqual(ot.carpeta_canciones(car, {}, l.append), otra); self.assertEqual(len(pide), 2); self.assertEqual(sorted(pide[0]), T[3:])
                for f in T[3:]: open(os.path.join(al, f), 'wb').close()
                l = []; self.assertEqual(ot.carpeta_canciones(car, {}, l.append), al); self.assertEqual(len(pide), 2); self.assertIn('todas', l[0])
            finally: ot.AQUI, ot.elige_canciones = aqui, elige


class CrazyTaxi(unittest.TestCase):
    """tools/crazytaxi_lee.py; con OR2_CRAZYTAXI=<disc.gdi> y OR2_TAXI=<COCHE07.DAT de un RetroCars>, tambien el de verdad"""
    def test_otro_disco(self):
        import crazytaxi_lee as ct
        with tempfile.TemporaryDirectory() as t:
            v = bytearray(2048 * 20); v[16 * 2048 + 1:16 * 2048 + 6] = b'CD001'; v[16 * 2048 + 40:16 * 2048 + 47] = b'OUTRUN '
            open(t + '/track03.iso', 'wb').write(v); open(t + '/disc.gdi', 'w').write('1\n3 45000 4 2048 track03.iso 0\n')
            for f in ('/track03.iso', '/disc.gdi'):
                with self.assertRaises(ct.Fallo) as e: ct.Disco(t + f)
                self.assertIn('Crazy Taxi', str(e.exception))
            self.assertFalse(ot.crazy_taxi(t + '/disc.gdi', t + '/s', lambda s: None))

    def test_otra_version(self):
        import crazytaxi_lee as ct
        with self.assertRaises(ct.Fallo) as e: ct.pieza(bytes(0x20000), ct.CUERPO, ct.TRIS_CUERPO)
        self.assertIn('americana', str(e.exception))

    @unittest.skipUnless(os.environ.get('OR2_CRAZYTAXI') and os.environ.get('OR2_TAXI'), 'sin el disco de Crazy Taxi')
    def test_de_verdad(self):
        """la geometria, igual que la del taxi de siempre; de las texturas solo cambia la matricula de atras"""
        import crazytaxi_lee as ct
        with tempfile.TemporaryDirectory() as t:
            ct.taxi(os.environ['OR2_CRAZYTAXI'], t + '/d', t + '/w')
            a, b = (pq._ord7(open(p, 'rb').read()) for p in (t + '/d/COCHE07.DAT', os.environ['OR2_TAXI']))
            self.assertEqual(a['v'].tobytes(), b['v'].tobytes()); self.assertEqual(a['mall'], b['mall']); self.assertEqual(a['tex'], b['tex'])
            x = [i for i, q in enumerate(a['tex']) if bytes(a['blob'][q[4]:q[4] + q[5]]) != bytes(b['blob'][q[4]:q[4] + q[5]])]
            self.assertEqual(x, [22])
            self.assertEqual(os.path.getsize(t + '/d/MUS67.ADP'), 13712644)


if __name__ == '__main__': unittest.main()
