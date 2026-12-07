"""tools/conv_stl_coche.py (el coche de un STL en la ficha de un Ferrari) con un STL sintetico y un donante sintetico
(sin datos del juego ni material de nadie): una caja con cabina y cuatro cilindros fundidos por ruedas; el donante,
un ORD7 minimo con CEX2 / ANI1 (carroceria con mapa de entorno, cuatro ruedas, pinzas y sombra). Comprueba que el
fichero se repite byte a byte, que las ruedas del STL desaparecen y las del donante quedan en sus ejes, que la pintura
y los cristales entran en CEX2 (tipo 2), que el bloque KIT1 esta donde lo lee la demo y que no se pasa del presupuesto."""
import os, struct, subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np
import comun
TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import conv_stl_coche as cs, stl_malla as sm, stl_interior as si

U = 30.0                        # unidades del STL por metro (como un modelo de impresion)

def _rejilla(o, a, b, n, m):
    """triangulos de un rectangulo o + s a + t b"""
    T = []
    for i in range(n):
        for j in range(m):
            p = [o + a * (i + di) / n + b * (j + dj) / m for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
            T += [(p[0], p[1], p[2]), (p[0], p[2], p[3])]
    return T

def _caja(lo, hi, n=10):
    lo = np.array(lo, float); hi = np.array(hi, float); d = hi - lo; T = []
    for e in range(3):
        a = np.zeros(3); b = np.zeros(3); a[(e + 1) % 3] = d[(e + 1) % 3]; b[(e + 2) % 3] = d[(e + 2) % 3]
        T += _rejilla(lo, b, a, n, n)
        o = lo.copy(); o[e] = hi[e]; T += _rejilla(o, a, b, n, n)
    return T

def _cilindro(x0, x1, y, z, r, n=48, m=4):
    T = []
    for i in range(n):
        a0, a1 = 2 * np.pi * i / n - np.pi / 2, 2 * np.pi * (i + 1) / n - np.pi / 2
        p0 = np.array([0, y + r * np.sin(a0), z + r * np.cos(a0)]); p1 = np.array([0, y + r * np.sin(a1), z + r * np.cos(a1)])
        for j in range(m):
            xa, xb = x0 + (x1 - x0) * j / m, x0 + (x1 - x0) * (j + 1) / m
            q = [p0 + (xa, 0, 0), p0 + (xb, 0, 0), p1 + (xb, 0, 0), p1 + (xa, 0, 0)]
            T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        for x, s in ((x0, 1), (x1, -1)):
            c = np.array([x, y, z]); T.append((c, p0 + (x, 0, 0), p1 + (x, 0, 0)) if s > 0 else (c, p1 + (x, 0, 0), p0 + (x, 0, 0)))
    return T

def stl_sintetico(ruta):
    """ejes del STL: x ancho, y largo (el morro en -y), z alto. Carroceria 1,8 x 4,4 x 0,7 m a 0,25 m del suelo, cabina
    encima, ruedas de 0,33 m en y = -1,3 y +1,3 con la cara de fuera a ras (x = +-0,9)"""
    T = _caja((-0.9, -2.2, 0.25), (0.9, 2.2, 0.95), 14) + _caja((-0.7, -0.6, 0.95), (0.7, 1.2, 1.3), 8)
    for sx in (-1, 1):
        for y in (-1.3, 1.3):
            x0, x1 = sorted((sx * 0.9, sx * 0.66))
            for a, b, c in _cilindro(x0, x1, 0.33, y, 0.33):   # (cilindro en x, y arriba, z a lo largo) -> ejes del STL
                T.append(tuple(np.array([p[0], p[2], p[1]]) for p in (a, c, b)))
    T = np.array(T, np.float64) * U
    with open(ruta, 'wb') as f:
        f.write(b'sintetico'.ljust(80, b'\0') + struct.pack('<I', len(T)))
        for t in T: f.write(struct.pack('<12fH', 0, 0, 0, *t.ravel(), 0))

def donante(ruta, ligero=False):
    Sa = cs.Sal()
    env = Sa.textura_rgba('env', np.full((8, 8, 4), 200, np.uint8), 0, 1)
    goma = Sa.textura_rgba('goma', np.full((8, 8, 4), 60, np.uint8), 0, 1)
    def cuad(P, **k): Sa.malla(0, k.pop('tex', -1), np.array(P, float), k.pop('c', 0xFFFFFFFF), np.zeros((4, 2)), **k)
    cuad([(-0.9, 0.9, -2.2), (0.9, 0.9, -2.2), (-0.9, 0.9, 2.2), (0.9, 0.9, 2.2)], tex=env, esp=(2, 0, 0), N=np.tile([0, 1.0, 0], (4, 1)))
    pz = np.zeros((12, 5), np.float32)
    for k, (x, z) in enumerate(((-0.8, -1.2), (0.8, -1.2), (-0.8, 1.25), (0.8, 1.25))):
        sx = -1 if x < 0 else 1
        pz[cs.P_PINZA + k] = pz[cs.P_RUEDA + k] = (x, 0.32, z, 0, 0)
        cuad([(sx * 0.1, -0.32, -0.32), (sx * 0.1, 0.32, -0.32), (sx * 0.1, -0.32, 0.32), (sx * 0.1, 0.32, 0.32)], tex=goma, pieza=cs.P_RUEDA + k)
        cuad([(-sx * 0.12, -0.32, -0.32), (-sx * 0.12, 0.32, -0.32), (-sx * 0.12, -0.32, 0.32), (-sx * 0.12, 0.32, 0.32)], tex=goma, pieza=cs.P_RUEDA + k,
             bits=cs.NODO_TRASERO if ligero else 0)
        cuad([(0, -0.1, 0.1), (0, 0.1, 0.1), (0, -0.1, 0.2), (0, 0.1, 0.2)], pieza=cs.P_PINZA + k)
    Sa.malla(2, -1, np.array([(-1.0, 0, -2.3), (1.0, 0, -2.3), (-1.0, 0, 2.3), (1.0, 0, 2.3)], float), 0x80000000, pieza=cs.P_SOMBRA)
    cab = struct.pack('<I6f', 13, 0.32, 0.005, -0.03, 0.04, 0.05, 0.17)
    ani = b'ANI1' + struct.pack('<I', (4 + len(cab) + pz.nbytes + 4) // 4) + cab + pz.tobytes()
    b, _ = Sa.bytes([[0xFFE21520] * 8, [0xFFB4000A] * 8], b'SVL1' + struct.pack('<I', 0), ani, b'')
    Path(ruta).write_bytes(b)

def param(ruta):
    """PARAM.DAT minimo para stl_interior.ojo_de: el bloque CAM1 con el ojo del modelo 13 y TIM1 detras"""
    t = np.zeros(si.CAM_BYTES // 4, np.float32)
    t[31 * 13 + 20 * 30 * 9:].reshape(30, 9)[13, :3] = (-0.35, 1.2, 0.0)
    Path(ruta).write_bytes(b'\0' * 64 + b'CAM1' + t.tobytes() + b'TIM1' + b'\0' * 16)

ZONAS = {'zonas': [{'nombre': 'techo', 'mat': cs.MAT_CRISTAL, 'vista': 'arriba', 'nmin': 0.5, 'prof': [1.2 * U, 1.4 * U],
                    'pol': [[-0.4 * U, 0], [-0.4 * U, 0.5 * U], [1.0 * U, 0.5 * U], [1.0 * U, 0]]}],
         'escaner': {'vista': 'frente', 'caja': [-0.3 * U, 0.7 * U, 0.3 * U, 0.76 * U], 'columnas': 6, 'periodo': 0.9, 'color': [255, 48, 16]},
         'pilotos': {'vista': 'atras', 'rejillas': [[0.1 * U, 0.6 * U, 0.8 * U, 0.85 * U]], 'filas': 4},
         'matricula': {'vista': 'atras', 'centro': [0.0, 0.45 * U], 'ancho': 0.305, 'alto': 0.152, 'arriba': 'BLOSTE', 'grande': 'KNIGHT',
                       'mes': 'MAY', 'ano': '19 82'}}


class StlCoche(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        cls.tmp = tempfile.TemporaryDirectory(); d = Path(cls.tmp.name); cls.d = d
        (d / 'don').mkdir(); stl_sintetico(d / 'c.stl'); donante(d / 'don' / 'COCHE12.DAT'); donante(d / 'don' / 'COCHE12L.DAT', True)
        param(d / 'don' / 'PARAM.DAT'); (d / 'z.json').write_text(json.dumps(ZONAS))
        cls.sal = []
        for k in ('a', 'b'):
            r = subprocess.run([sys.executable, '-I', str(TOOLS / 'conv_stl_coche.py'), str(d / 'c.stl'), str(d / k), '--ficha', '12',
                                '--donante', str(d / 'don'), '--zonas', str(d / 'z.json'), '--largo', '4.4', '--ancho', '1.8', '--alto', '1.3',
                                '--tri', '900', '--tri-ligero', '500'], capture_output=True, text=True)
            assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
            cls.sal.append(r.stdout)
        # sin el turbo boost (--sin-salto): el fichero de antes de la rama kitt-sal
        r = subprocess.run([sys.executable, '-I', str(TOOLS / 'conv_stl_coche.py'), str(d / 'c.stl'), str(d / 'e'), '--ficha', '12',
                            '--donante', str(d / 'don'), '--zonas', str(d / 'z.json'), '--largo', '4.4', '--ancho', '1.8', '--alto', '1.3',
                            '--tri', '900', '--tri-ligero', '500', '--sin-salto', '--sin-aceleron'], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        # y solo sin el aceleron (--sin-aceleron): el fichero de antes de la bandera 32
        r = subprocess.run([sys.executable, '-I', str(TOOLS / 'conv_stl_coche.py'), str(d / 'c.stl'), str(d / 'f'), '--ficha', '12',
                            '--donante', str(d / 'don'), '--zonas', str(d / 'z.json'), '--largo', '4.4', '--ancho', '1.8', '--alto', '1.3',
                            '--tri', '900', '--tri-ligero', '500', '--sin-aceleron'], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        # la misma caja con habitaculo visto por los cristales, lamas con bloque ambar y lineas de panel
        z2 = dict(ZONAS); z2['habitaculo'] = {'alfa': 0.55, 'ocupantes': True, 'asiento': [0.0, -0.2, 0.0, 1.0]}
        z2['pilotos'] = {'vista': 'atras', 'rejillas': [[0.35 * U, 0.6 * U, 0.8 * U, 0.85 * U]], 'ambar': [[0.1 * U, 0.6 * U, 0.3 * U, 0.85 * U]],
                         'lamas': 5, 'apagado': None}
        z2['lineas'] = [{'vista': 'arriba', 'ancho': 0.02, 'color': [3, 3, 4], 'centro': True, 'pts': [[-1.5 * U, 0], [-1.5 * U, 0.6 * U]]},
                        {'vista': 'lado', 'ancho': 0.02, 'color': [30, 30, 34], 'pts': [[-1.0 * U, 0.4 * U], [-1.0 * U, 0.8 * U]]}]
        z2['suaves'] = [{'vista': 'arriba', 'pol': [[-2.1 * U, 0], [-2.1 * U, 0.8 * U], [-0.7 * U, 0.8 * U], [-0.7 * U, 0]]}]
        (d / 'z2.json').write_text(json.dumps(z2))
        r = subprocess.run([sys.executable, '-I', str(TOOLS / 'conv_stl_coche.py'), str(d / 'c.stl'), str(d / 'c'), '--ficha', '12',
                            '--donante', str(d / 'don'), '--zonas', str(d / 'z2.json'), '--largo', '4.4', '--ancho', '1.8', '--alto', '1.3',
                            '--tri', '900', '--tri-ligero', '500'], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        cls.sal_hab = r.stdout
        # y con los ocupantes recolocados: animaciones de un modelo cerrado, sentados en la meta y brillo del tapizado
        z3 = dict(z2); z3['habitaculo'] = {'alfa': 0.45, 'ocupantes': True, 'asiento': [0.0, -0.16, -0.15, 1.0], 'animacion': 12,
                                           'meta_sentados': True, 'brillo': 1.3, 'brillo_noche': 0.5}
        (d / 'z3.json').write_text(json.dumps(z3))
        r = subprocess.run([sys.executable, '-I', str(TOOLS / 'conv_stl_coche.py'), str(d / 'c.stl'), str(d / 'd'), '--ficha', '12',
                            '--donante', str(d / 'don'), '--zonas', str(d / 'z3.json'), '--largo', '4.4', '--ancho', '1.8', '--alto', '1.3',
                            '--tri', '900', '--tri-ligero', '500'], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_repetible(self):
        for n in ('COCHE12.DAT', 'COCHE12L.DAT'):
            self.assertEqual((self.d / 'a' / n).read_bytes(), (self.d / 'b' / n).read_bytes(), n)

    def test_color_fijo(self):
        """un solo color (decision del usuario: el coche no cambia de color): los 8 de la ranura 0 iguales y la
        bandera 4 de KIT1 (la demo usa siempre el color 1)"""
        for n in ('COCHE12.DAT', 'COCHE12L.DAT'):
            R = cs.lee_ord7(self.d / 'a' / n); c = [int(x) & 0xFFFFFF for x in R['col'][0]]
            self.assertEqual(c, [cs.PINTURA & 0xFFFFFF] * 8)
            d = (self.d / 'a' / n).read_bytes(); k = d.index(b'KIT1')
            self.assertEqual(struct.unpack_from('<I', d, k + 8)[0] & cs.KIT_COLOR_FIJO, cs.KIT_COLOR_FIJO)

    def test_ruedas(self):
        self.assertRegex(self.sal[0], r'radio 9\.[89]\d\d, eje a 9\.[89]')   # 0,33 m x 30
        for n in ('COCHE12.DAT', 'COCHE12L.DAT'):
            R = cs.lee_ord7(self.d / 'a' / n); pz = R['pz']
            for k in range(4):
                self.assertAlmostEqual(abs(float(pz[cs.P_RUEDA + k][2])), 1.3, delta=0.08)     # los ejes del STL (centrados como el donante)
                self.assertAlmostEqual(abs(float(pz[cs.P_RUEDA + k][0])), 0.9 - 0.1 * 0.33 / 0.32, delta=0.02)   # la cara de fuera a ras
                self.assertTrue(any((m[7] >> 8) & 0xFF == cs.P_RUEDA + k for m in R['mall']))
            self.assertAlmostEqual(R['ani'][1], 0.33, delta=0.01)
            # ningun triangulo de la carroceria (pintura / cristal) dentro de los cilindros de las ruedas del STL
            v = R['v']
            for mk, (tipo, ran, fijo, v0) in R['esp'].items():
                m = R['mall'][mk]
                if (m[7] >> 8) & 0xFF: continue
                P = np.stack([v['x'], v['y'], v['z']], 1)[m[4]:m[4] + m[5]]
                for z in (pz[cs.P_RUEDA][2], pz[cs.P_RUEDA + 2][2]):
                    d = (np.hypot(P[:, 1] - 0.33, P[:, 2] - z) < 0.30) & (np.abs(P[:, 0]) > 0.68)
                    self.assertFalse((d[:-2] & d[1:-1] & d[2:]).any())             # ningun triangulo entero dentro

    def test_rotulo_boost(self):
        """el rotulo "TURBO BOOST" del HUD: 128x16, letras en degradado de amarillo a naranja con contorno azul noche, siempre igual"""
        a = cs.rotulo_boost(); self.assertEqual(a.shape, (16, 128, 4)); self.assertTrue((a == cs.rotulo_boost()).all())
        al = a[..., 3]; cols = np.nonzero((al > 0).any(0))[0]; self.assertTrue(1 <= cols[0] <= 8 and 80 <= cols[-1] <= 110)
        rell = (a[..., 0] > 200) & (al > 200); filas = np.nonzero(rell.any(1))[0]      # el relleno: rojo alto
        self.assertGreater(rell.sum(), 200); self.assertGreaterEqual(filas[-1] - filas[0], 6)
        arriba = a[filas[0]:filas[0] + 2][rell[filas[0]:filas[0] + 2]]; abajo = a[filas[-1] - 1:filas[-1] + 1][rell[filas[-1] - 1:filas[-1] + 1]]
        self.assertGreater(arriba[:, 1].mean(), abajo[:, 1].mean() + 40)                            # amarillo arriba, naranja abajo
        self.assertGreater(a[..., 0][rell].mean(), 225); self.assertLess(a[..., 2][rell].mean(), 110)
        cont = (al > 200) & (a[..., 0] < 60) & (a[..., 2] > a[..., 0]); self.assertGreater(cont.sum(), 150)   # el contorno azul

    def test_cex_y_kit(self):
        for n, tope in (('COCHE12.DAT', 900), ('COCHE12L.DAT', 500)):
            R = cs.lee_ord7(self.d / 'a' / n)
            tipos = {(t[0], t[1]) for mk, t in R['esp'].items() if (R['mall'][mk][7] >> 8) & 0xFF == 0}
            self.assertIn((2, 0), tipos); self.assertIn((2, -1), tipos)               # pintura y cristal
            self.assertEqual([int(x) for x in R['col'][0]], [cs.PINTURA] * 8)
            tri = sum(max(m[5] - 2, 0) for mk, m in enumerate(R['mall']) if mk in R['esp'] and (m[7] >> 8) & 0xFF == 0)
            self.assertLessEqual(tri, tope + tope // 4 + 4)                             # (los giros de las tiras repiten triangulos)
            w = R['vd']; N = np.stack([(w & 255).astype(np.int8), ((w >> 8) & 255).astype(np.int8), ((w >> 16) & 255).astype(np.int8)], 1) / 127.0
            self.assertTrue((np.abs(np.linalg.norm(N, axis=1) - 1) < 0.05).all())
            # KIT1 detras de GHO1, como lo busca coche_ani_lee: banderas, mallas y vertices coherentes
            d = (self.d / 'a' / n).read_bytes(); p = d.find(b'KIT1'); self.assertGreater(p, d.find(b'GHO1'))
            pal, ban, nm, nv, per, ncol, bri, f0 = struct.unpack_from('<4IfI2f', d, p + 4)
            self.assertEqual(ban, cs.KIT_OCULTA | cs.KIT_VOLANTE | cs.KIT_COLOR_FIJO | cs.KIT_SALTO | cs.KIT_TURBO); self.assertEqual(ncol, 6); self.assertGreaterEqual(nm, 3 + 2)
            # (turbo boost) la bandera 16 trae la cola KT2 de 12 palabras con la textura + 1 de su rotulo (128x16 ARGB4444, lista 2)
            base = 9 + 4 * nm + (2 * nv + 3) // 4; q = p + 4 * base
            self.assertEqual(pal, base + 12); self.assertEqual(d[q:q + 4], b'KT2\0'); self.assertEqual(struct.unpack_from('<I', d, q + 4)[0], 12)
            rmod, b1, b1n, rot = struct.unpack_from('<I2fI', d, q + 32)
            self.assertEqual(rmod, 0); self.assertAlmostEqual(b1, 0.75, places=5); self.assertAlmostEqual(b1n, 0.75, places=5)
            self.assertEqual(tuple(int(x) for x in R['tex'][rot - 1][:4]), (128, 16, 2, 2)); self.assertEqual(rot, len(R['tex']))
            # sin el salto (--sin-salto): ni bandera ni cola ni textura (4 KB menos), el fichero de antes
            d0 = (self.d / 'e' / n).read_bytes(); p0 = d0.find(b'KIT1'); pal0, ban0, nm0, nv0 = struct.unpack_from('<4I', d0, p0 + 4)
            self.assertEqual(ban0, cs.KIT_OCULTA | cs.KIT_VOLANTE | cs.KIT_COLOR_FIJO); self.assertEqual((nm0, nv0), (nm, nv))
            self.assertEqual(pal0, base); self.assertEqual(len(cs.lee_ord7(self.d / 'e' / n)['tex']), len(R['tex']) - 1)
            self.assertTrue(4096 <= len(d) - len(d0) <= 4096 + 96)
            # el aceleron (bandera 32) no cambia nada mas: --sin-aceleron da el mismo fichero salvo ese bit de las banderas
            d1 = (self.d / 'f' / n).read_bytes(); self.assertEqual(len(d1), len(d)); p1 = d1.find(b'KIT1'); self.assertEqual(p1, p)
            self.assertEqual(struct.unpack_from('<I', d1, p + 8)[0], ban & ~cs.KIT_TURBO)
            self.assertEqual(d1[:p + 8], d[:p + 8]); self.assertEqual(d1[p + 12:], d[p + 12:])
            ms = [struct.unpack_from('<4I', d, p + 36 + 16 * i) for i in range(nm)]
            self.assertEqual(sum(R['mall'][m[0]][5] for m in ms), nv)
            # la matricula: una malla de 4 vertices con su textura de 128x64 opaca, de 30,5 x 15,2 cm, detras del coche
            pl = [m for m in R['mall'] if m[6] >= 0 and R['tex'][m[6]][:2] == (128, 64) and R['tex'][m[6]][3] == 0 and (m[7] >> 8) & 0xFF == 0]
            self.assertEqual(len(pl), 1); v = R['v'][pl[0][4]:pl[0][4] + pl[0][5]]
            self.assertAlmostEqual(float(np.ptp(v['x'])), 0.305, places=3); self.assertAlmostEqual(float(np.ptp(v['y'])), 0.152, places=3)
            self.assertGreater(float(v['z'].min()), 2.0); self.assertLess(float(np.ptp(v['z'])), 1e-6)
            grupos = set(R['grp'].values()); self.assertTrue({cs.G_NOCHE, cs.G_FRENO, cs.G_INTERIOR} <= grupos)
            self.assertTrue(any((m[7] >> 8) & 0xFF == cs.P_VOLANTE for m in R['mall']))

    def test_habitaculo(self):
        """con 'habitaculo': cristales en la lista translucida (una copia del mapa de entorno en la lista 2, el alfa en
        el color del vertice), interior opaco de pintura de tipo 1 por debajo de los cristales, la cola KT2 de KIT1
        con el asiento, ocupantes a la vista; lamas de los pilotos sin malla de apagado y el ambar en el grupo 8;
        lineas de panel sin textura ni CEX2"""
        self.assertRegex(self.sal_hab, r'cristales translucidos [1-9]\d* triangulos; lineas [1-9]\d* mallas')
        for n in ('COCHE12.DAT', 'COCHE12L.DAT'):
            R = cs.lee_ord7(self.d / 'c' / n); R0 = cs.lee_ord7(self.d / 'a' / n); v = R['v']
            lista = lambda k, Q=R: sum(1 for l in range(1, 5) if k >= Q['ini'][l])
            cris = [mk for mk, t in R['esp'].items() if t[0] == 2 and t[1] < 0 and t[2] == cs.FIJO_CRISTAL]
            self.assertTrue(cris); ymin = 9.0
            for mk in cris:
                m = R['mall'][mk]; self.assertEqual(lista(mk), 2); self.assertEqual(R['tex'][m[6]][3], 2)
                c = v['c'][m[4]:m[4] + m[5]]; self.assertTrue(((c >> 24) == round(0.55 * 255)).all())
                ymin = min(ymin, float(v['y'][m[4]:m[4] + m[5]].min()))
            self.assertFalse(any(lista(mk, R0) == 2 for mk, t in R0['esp'].items() if t[0] == 2 and t[1] < 0))   # (sin habitaculo: opacos)
            inte = [mk for mk, t in R['esp'].items() if t[0] == 1 and t[1] < 0]
            self.assertGreaterEqual(len(inte), 8)
            for mk in inte:
                m = R['mall'][mk]; self.assertEqual(lista(mk), 0); self.assertEqual((m[7] >> 8) & 0xFF, 0); self.assertEqual(m[6], -1)
                self.assertLess(float(v['y'][m[4]:m[4] + m[5]].max()), 1.3)                 # por debajo del techo de la caja
            # pilotos: nada en G_PILOTOS (apagado = panel negro continuo), rojo en noche y freno, ambar en el grupo 8 de la pieza 0
            g = {}
            for mk, gr in R['grp'].items(): g.setdefault(gr, []).append(mk)
            self.assertNotIn(cs.G_PILOTOS, g); self.assertIn(cs.G_NOCHE, g); self.assertIn(cs.G_FRENO, g)
            amb = [mk for mk in g.get(cs.G_NOCHE_SIEMPRE, []) if (R['mall'][mk][7] >> 8) & 0xFF == 0]
            self.assertEqual(len(amb), 2)
            for mk in g[cs.G_FRENO] + amb: self.assertEqual(lista(mk), 0); self.assertEqual(R['mall'][mk][6], -1)   # geometria lisa, opaca
            # KIT1: sin la bandera de ocultar ocupantes y con la cola KT2 detras de sus tablas
            d = (self.d / 'c' / n).read_bytes(); p = d.find(b'KIT1')
            pal, ban, nm, nv = struct.unpack_from('<4I', d, p + 4)
            self.assertEqual(ban & cs.KIT_OCULTA, 0); self.assertEqual(ban & cs.KIT_COLOR_FIJO, cs.KIT_COLOR_FIJO)
            q = p + 4 * (9 + 4 * nm + (2 * nv + 3) // 4); self.assertEqual(d[q:q + 4], b'KT2\0'); self.assertEqual(pal, 9 + 4 * nm + (2 * nv + 3) // 4 + 12)
            n2, alfa, ax, ay, az, esc, _ = struct.unpack_from('<I6f', d, q + 4)
            self.assertEqual(n2, 12); self.assertAlmostEqual(alfa, 0.55, places=5)    # (12 palabras: lleva el rotulo del turbo boost); self.assertAlmostEqual(ay, -0.2, places=5)
            self.assertLessEqual(len(R['v']) - len(R0['v']), 1400)                            # lo que cuesta todo ello en vertices

    def test_ocupantes_y_asientos(self):
        """la cola KT2 de 12 palabras (modelo de las animaciones, brillo del tapizado de dia y de noche) y la bandera 8;
        el tapizado (tipo 1) con la normal vertical de largo s y el octeto de luz que le corresponde; los asientos
        alrededor del origen de cada ocupante (ASIENTO_BASE + 'asiento'): el respaldo por detras de la espalda, el
        reposacabezas por detras de la nuca y por debajo de la coronilla, y el yugo donde lleva las manos el piloto"""
        (bx, by, bz), (cx2, cy2, cz2) = si.ASIENTO_BASE; Yd, zs = by - 0.16, bz - 0.15
        for n in ('COCHE12.DAT', 'COCHE12L.DAT'):
            R = cs.lee_ord7(self.d / 'd' / n); R1 = cs.lee_ord7(self.d / 'c' / n); v = R['v']
            d = (self.d / 'd' / n).read_bytes(); p = d.find(b'KIT1'); pal, ban, nm, nv = struct.unpack_from('<4I', d, p + 4)
            self.assertEqual(ban & (cs.KIT_OCULTA | cs.KIT_META_SENTADOS), cs.KIT_META_SENTADOS)
            q = p + 4 * (9 + 4 * nm + (2 * nv + 3) // 4); self.assertEqual(d[q:q + 4], b'KT2\0'); self.assertEqual(pal, 9 + 4 * nm + (2 * nv + 3) // 4 + 12)
            n2, alfa, ax, ay, az, esc, _, rmod, b1, b1n, rot = struct.unpack_from('<I6fI2fI', d, q + 4)
            self.assertEqual((n2, rmod), (12, 13)); self.assertEqual(tuple(int(x) for x in R['tex'][rot - 1][:4]), (128, 16, 2, 2));   # ([11]: el rotulo del turbo boost) self.assertAlmostEqual(ay, -0.16, places=5); self.assertAlmostEqual(az, -0.15, places=5)
            self.assertAlmostEqual(b1, 1.3, places=5); self.assertAlmostEqual(b1n, 0.5, places=5)
            P = np.stack([v['x'], v['y'], v['z']], 1).astype(np.float64); T1 = []
            for mk, (tipo, ran, fijo, v0) in R['esp'].items():
                if tipo != 1: continue
                m = R['mall'][mk]; w = R['vd'][v0:v0 + m[5]]; T1.append(P[m[4]:m[4] + m[5]])
                self.assertTrue(((w & 0xFF) == 0).all() and (((w >> 16) & 0xFF) == 0).all())          # normal vertical
                s = -((w >> 8) & 0xFF).astype(np.int8).astype(np.float64) / 127.0
                self.assertTrue((s >= 0).all() and (s <= 1).all())
                self.assertTrue((np.abs((w >> 24).astype(np.float64) - (si.LUZ_0 + si.LUZ_1 * s) * 255) <= 1.0).all())
            T1 = np.concatenate(T1)
            for c0, cz in ((bx, bz - 0.15), (cx2, cz2 - 0.15)):
                A = T1[(np.abs(T1[:, 0] - c0) <= 0.251) & (T1[:, 2] > zs - 0.41) & (T1[:, 2] < zs + 0.31)]
                self.assertGreater(len(A), 60)
                alto = A[A[:, 1] > Yd + 0.31]                                           # de los hombros arriba: el reposacabezas
                self.assertLess(float(np.abs(alto[alto[:, 1] > Yd + 0.37][:, 0] - c0).max()), 0.115)
                self.assertGreater(float(alto[:, 2].min()), zs + 0.19 + 0.01)               # por detras de la nuca del piloto (zs + 0,19)
                self.assertLess(float(A[:, 1].max()), Yd + 0.52)                            # y por debajo de su coronilla (Yd + 0,52)
                self.assertLess(float(A[:, 2].max()), 0.74)                                 # sin llegar a la pared trasera
                resp = A[(A[:, 1] > Yd + 0.15) & (A[:, 1] < Yd + 0.31)]
                self.assertGreater(float(resp[:, 2].min()), zs + 0.19 - 0.045)              # el respaldo, detras de la espalda (los laterales salen 4 cm)
            # el yugo (sin luz ni textura) con las empunaduras donde el piloto lleva las manos: x del asiento - 0,19 y + 0,14
            lisas = [mk for mk, m in enumerate(R['mall']) if mk not in R['esp'] and m[6] < 0 and (m[7] >> 8) & 0xFF == 0]
            Q = np.concatenate([P[R['mall'][mk][4]:R['mall'][mk][4] + R['mall'][mk][5]] for mk in lisas])
            for hx in (bx - 0.19, bx + 0.14):
                dist = np.sqrt(((Q - (hx, Yd + 0.185, zs - 0.515)) ** 2).sum(1)).min(); self.assertLess(float(dist), 0.09)
            self.assertLessEqual(len(R['v']) - len(R1['v']), 0)                              # (la misma herramienta: el mismo habitaculo)
            self.assertLessEqual(sum(R['mall'][mk][5] for mk, t in R['esp'].items() if t[0] == 1), 360)

    def test_atlas_del_cuadro(self):
        """el atlas de la vista 1: 256x128, las regiones no se pisan y los huecos de lo animado caen dentro de la suya"""
        a = si.textura(); self.assertEqual(a.shape, (128, 256, 4)); self.assertTrue((a[..., 3] == 255).all())
        usado = np.zeros((128, 256), int)
        for x0, y0, x1, y1 in si.REG.values(): usado[y0:y1, x0:x1] += 1
        self.assertLessEqual(int(usado.max()), 1)
        for reg, h in (('izq', si.H_DIG), ('izq', si.H_REV), ('izq', si.H_VEL), ('col', si.H_VOZ), ('der', si.H_BAR)):
            r = si.REG[reg]; self.assertTrue(0 < h[0] < h[2] < r[2] - r[0] and 0 < h[1] < h[3] < r[3] - r[1], (reg, h))
        self.assertTrue((a == si.textura()).all())

    def test_malla(self):
        """stl_malla: el corte por un plano no deja grietas y el espejo cierra la mitad"""
        T = np.array(_caja((-1, -1, -1), (1, 1, 1), 4)); V, F = sm.suelda(T)
        V2, F2 = sm.mitad(V, F); Ve, Fe = sm.espejo(V2, F2)
        e = {}
        for t in Fe:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): e[(min(a, b), max(a, b))] = e.get((min(a, b), max(a, b)), 0) + 1
        self.assertTrue(all(c == 2 for c in e.values()))
        Vs, Fs, Ms = sm.simplifica(V2, F2, np.zeros(len(F2), np.int64), 40)
        self.assertLessEqual(len(Fs), 40); self.assertTrue((Vs[:, 0] >= -1e-9).all())
        self.assertAlmostEqual(float(np.abs(Vs).max()), 1.0, places=6)


if __name__ == '__main__':
    unittest.main()
