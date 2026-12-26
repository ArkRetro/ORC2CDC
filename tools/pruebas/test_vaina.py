"""(Rev 2.15.45) la vaina de carreras (docs/VAINA.md) sin datos de ningun juego: el marco comun repetido en
comun/vaina.h, la vaina de serie (tools/vaina_serie.py: ORD7 con KIT_VAINA, piezas, velocimetro), el conversor del
disco (tools/conv_vaina.py) sobre un disco SINTETICO (bloques con el formato leido, hechos aqui: dos registros, una
textura de paleta), la ley del pendulo y de la pared blanda (comun/vaina.c, compilado con gcc si lo hay), el
empaquetado del atlas de ELEGIR COCHE con un coche mas, la tabla de coches y el paso de la vaina del compilador de
Windows (windows/outrun_taxi.py vaina) con la de serie y con el disco sintetico."""
import ctypes, os, re, shutil, struct, subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np
import comun
import vaina_comun as vc

RAIZ = comun.TOOLS.parent


# ------------------------------------------------------------------ disco sintetico
def _nodo(tipo, hijos_ptr, nh, extra=b''):
    return struct.pack('>7I', tipo, 0xffffffff, 0xfffffffd, 0, 0, nh, hijos_ptr) + extra


def registro_sintetico(tag, motores):
    """un registro: etiqueta, lista de nodos, HEnd y el arbol. motores: dos ramas con escala 0,016 (una espejada) y
    una caja; si no, una cabina (un cuadrado con textura y un triangulo sin ella)"""
    b = bytearray(tag + struct.pack('>2I', 0, 0xffffffff) + b'HEnd')
    raiz = len(b)
    def pone(x):
        o = len(b); b.extend(x); return o
    def malla(V, T, con_tex):
        vp = pone(b''.join(struct.pack('>hhhHhhBBBB', *v) for v in V))
        dl = bytearray(struct.pack('>II', 0x01 << 24 | len(V) << 12 | (len(V) * 2), vp))
        for t in T: dl += struct.pack('>II', 0x05 << 24 | t[0] * 2 << 16 | t[1] * 2 << 8 | t[2] * 2, 0)
        dl += struct.pack('>II', 0xdf << 24, 0)
        g = pone(bytes(dl)); mt = 0
        if con_tex:
            tx = pone(struct.pack('>3I', 1, 0, 0) + struct.pack('>I', 2 << 24) + struct.pack('>2H', 8, 8) + b'\0' * 36 + struct.pack('>I', 0x0a000000))
            mt = pone(struct.pack('>4I', 0x47, 0, tx, 0))
        return pone(struct.pack('>I', mt) + b'\0' * 44 + struct.pack('>2I', g, vp) + struct.pack('>HH', 0, len(V)) + b'\0' * 8)
    def grupo(mallas):
        lista = pone(b''.join(struct.pack('>I', m) for m in mallas))
        return pone(_nodo(0x3064, lista, len(mallas), b'\0' * 24))
    def trans(M, hijo):
        lista = pone(struct.pack('>I', hijo))
        return pone(_nodo(0xd065, lista, 1, struct.pack('>15f', *M)))
    b.extend(b'\0' * 64)                                        # (sitio de la raiz: se escribe al final)
    if motores:
        caja = [(x, y, z, 0, (x > 0) * 4096, (y > 0) * 4096, 200, 200, 200, 255) for x in (-50, 50) for y in (-300, 220) for z in (-50, 50)]
        T = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
        m = malla(caja, T, True); g = grupo([m]); ramas = []
        for s in (1.0, -1.0):
            d = trans((s, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0), g)
            ramas.append(trans((0.016, 0, 0, 0, 0.016, 0, 0, 0, 0.016, 0, 0, 0, 0, 0, 0), d))
        hijos = ramas
    else:
        V = [(-60, -100, 0, 0, 0, 0, 255, 255, 255, 255), (60, -100, 0, 0, 4096, 0, 255, 255, 255, 255),
             (60, 120, 20, 0, 4096, 4096, 255, 255, 255, 255), (-60, 120, 20, 0, 0, 4096, 255, 255, 255, 255)]
        hijos = [grupo([malla(V, [(0, 1, 2), (0, 2, 3)], True), malla(V[:3] + [V[0]], [(0, 1, 2), (0, 0, 1)], False)])]
    lista = pone(b''.join(struct.pack('>I', h) for h in hijos))
    b[raiz:raiz + 28] = _nodo(0x5064, lista, len(hijos))
    b.extend(b'\0' * (-len(b) % 4))
    return bytes(b)


def bloque_modelos(regs):
    n = len(regs); cab = 4 + 8 * n + 4; datos = bytearray(); E = []
    for r in regs:
        o = cab + len(datos); E.append((o, o)); datos += r
    return struct.pack('>I', n) + b''.join(struct.pack('>II', *e) for e in E) + struct.pack('>I', cab + len(datos)) + bytes(datos)


def bloque_texturas():
    pix = bytes([0x12, 0x34] * 16)                              # 8 x 8 a 4 bits
    pal = b''.join(struct.pack('>H', (k << 11) | (31 - k) << 6 | 1) for k in range(16))
    cab = 4 + 8 + 4
    return struct.pack('>I', 1) + struct.pack('>II', cab, cab + len(pix)) + struct.pack('>I', cab + len(pix) + len(pal)) + pix + pal


def disco_sintetico(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, 'OUT_MODELBLOCK.BIN'), 'wb') as f:
        f.write(bloque_modelos([registro_sintetico(b'MAlt', False), registro_sintetico(b'Podd', True)]))
    with open(os.path.join(carpeta, 'OUT_TEXTUREBLOCK.BIN'), 'wb') as f: f.write(bloque_texturas())


def lee_kit(data):
    """(banderas de KIT1, mallas por pieza, texturas) de un ORD7"""
    import conv_stl_coche as native
    p = data.find(b'KIT1'); assert p > 0
    ban = struct.unpack_from('<I', data, p + 8)[0]
    nm, nt = struct.unpack_from('<I', data, 4)[0], struct.unpack_from('<I', data, 20)[0]
    o = 56 + 24 * nt; piezas = {}
    for k in range(nm):
        nodo = struct.unpack_from('<i', data, o + 32 * k + 28)[0]; piezas[(nodo >> 8) & 0xff] = piezas.get((nodo >> 8) & 0xff, 0) + 1
    return ban, piezas, nt


class Marco(unittest.TestCase):
    def test_vaina_h_igual(self):
        h = (RAIZ / 'comun' / 'vaina.h').read_text()
        def v(n): return float(re.search(r'#define %s\s+(-?[0-9.]+)f' % n, h).group(1))
        self.assertAlmostEqual(v('VAINA_MOTOR_X'), vc.MOTOR_X); self.assertAlmostEqual(v('VAINA_MOTOR_Y'), vc.MOTOR_Y)
        self.assertAlmostEqual(v('VAINA_MOTOR_Z0'), vc.MOTOR_Z0); self.assertAlmostEqual(v('VAINA_MOTOR_Z1'), vc.MOTOR_Z1)
        self.assertAlmostEqual(v('VAINA_CABINA_Z'), vc.CABINA_C[2]); self.assertAlmostEqual(v('VAINA_CABINA_Y'), vc.CABINA_C[1])
        self.assertAlmostEqual(v('VAINA_BISAGRA_Z'), vc.BISAGRA[2]); self.assertAlmostEqual(v('VAINA_BISAGRA_Y'), vc.BISAGRA[1])
        self.assertAlmostEqual(v('VAINA_CABLE_MX'), vc.CABLE_MOTOR[1][0]); self.assertAlmostEqual(v('VAINA_CABLE_MZ'), vc.CABLE_MOTOR[1][2])
        self.assertAlmostEqual(v('VAINA_CABLE_CX'), vc.CABLE_CABINA[1][0]); self.assertAlmostEqual(v('VAINA_CABLE_CZ'), vc.CABLE_CABINA[1][2])
        m = (RAIZ / 'demo' / 'main.c').read_text(errors='replace')
        self.assertIn('#define KIT_VAINA %d' % vc.KIT_VAINA, m)

    def test_velocimetro(self):
        a = vc.velocimetro_rgba()
        self.assertEqual(a.shape, (vc.VEL_TAM, vc.VEL_TAM, 4))
        self.assertGreater((a[..., 3] > 0).mean(), 0.5); self.assertEqual(a[0, 0, 3], 0)


class Serie(unittest.TestCase):
    def test_ficheros(self):
        import vaina_serie
        for ligero in (0, 1):
            data, st = vaina_serie.construye(None, ligero, dice=lambda *a: None)
            ban, piezas, nt = lee_kit(data)
            self.assertTrue(ban & vc.KIT_VAINA and ban & vc.KIT_OCULTA)
            self.assertEqual(set(piezas), {vc.P_CABINA, vc.P_MOTOR_I, vc.P_MOTOR_D, vc.P_FLAP_I, vc.P_FLAP_D})   # (Rev 2.15.47: los frenos)
            self.assertLess(st['vertices'], 4000); self.assertLess(len(data), 400 * 1024)
            self.assertIn(b'KT2\0', data)
            # repetible byte a byte
            self.assertEqual(data, vaina_serie.construye(None, ligero, dice=lambda *a: None)[0])

    def test_sin_datos_externos(self):
        t = (RAIZ / 'tools' / 'vaina_serie.py').read_text()
        for x in ('open(', 'lee_disco', 'OUT_MODELBLOCK', '.png', '.jpg'):
            if x == 'open(': self.assertEqual(t.count('open('), 1)      # (solo la salida)
            else: self.assertNotIn(x, t)


class Disco(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(); disco_sintetico(os.path.join(self.d, 'disco'))
    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def test_convierte(self):
        import conv_vaina
        datos = conv_vaina.lee_disco(os.path.join(self.d, 'disco'))
        B = conv_vaina.Bloque(datos['OUT_MODELBLOCK.BIN'])
        self.assertEqual(conv_vaina.vaina_registros(B, 0), (0, 1))
        pz, fl = conv_vaina.monta(B, 0, dice=lambda *a: None)
        self.assertEqual(fl, {})                                # (el disco de prueba no tiene flaps)
        mot = [P for p, P, _ in pz if p == vc.P_MOTOR_I]; der = [P for p, P, _ in pz if p == vc.P_MOTOR_D]
        self.assertTrue(mot and der)
        self.assertAlmostEqual(float(np.concatenate(mot)[:, 0].mean()), -vc.MOTOR_X, 2)
        self.assertAlmostEqual(float(np.concatenate(der)[:, 0].mean()), vc.MOTOR_X, 2)
        L = np.ptp(np.concatenate(der)[:, 2])                  # 520 unidades x ESCALA: sin la escala de la rama
        self.assertAlmostEqual(L, 520 * conv_vaina.ESCALA, 3)
        data, st = conv_vaina.construye(datos, None, 1, dice=lambda *a: None)
        ban, piezas, nt = lee_kit(data)
        self.assertTrue(ban & vc.KIT_VAINA); self.assertEqual(set(piezas), {vc.P_CABINA, vc.P_MOTOR_I, vc.P_MOTOR_D})
        self.assertEqual(nt, 2)                                 # la del disco y el velocimetro

    def test_degenerado_fuera_y_textura(self):
        import conv_vaina
        X = conv_vaina.Texturas(bloque_texturas()); a = X.rgba(0, 2, 0, 8, 8)
        self.assertEqual(a.shape, (8, 8, 4)); self.assertEqual(tuple(a[0, 0, :3]), (8, 246, 0))
        out = []
        datos = conv_vaina.lee_disco(os.path.join(self.d, 'disco'))
        conv_vaina.construye(datos, None, 1, dice=out.append)
        self.assertTrue(any('1 degenerados' in l for l in out), out)

    def test_sin_disco(self):
        import conv_vaina
        with self.assertRaises(SystemExit): conv_vaina.lee_disco(self.d)


class Flaps(unittest.TestCase):
    """(Rev 2.15.48) los flaps del frontal de un motor, de su geometria: placas con textura delante, por fuera del cuerpo"""
    def test_tres_placas(self):
        import conv_vaina
        def malla(P, tex): return ({'tex': tex}, np.array(P, float).reshape(-1, 3, 3))
        c = np.array([vc.MOTOR_X, vc.MOTOR_Y]); T = []
        # el cuerpo: una caja de 0,7 m de lado de z = -1,5 a 1,0
        q = [(c[0] + dx, c[1] + dy, z) for z in (-1.5, 1.0) for dx in (-0.35, 0.35) for dy in (-0.35, 0.35)]
        T.append(malla([q[0], q[1], q[4], q[2], q[3], q[6], q[0], q[2], q[5]], (1, 0, 0, 8, 8)))
        for ang in (0.0, 2.1, -2.1):                            # tres placas a 0,5 m del eje, de z = -2,7 a -1,4
            r = np.array([np.sin(ang), np.cos(ang)]) * 0.5; t = np.array([np.cos(ang), -np.sin(ang)]) * 0.08
            a, b = c + r - t, c + r + t
            T.append(malla([(a[0], a[1], -2.7), (b[0], b[1], -2.7), (a[0], a[1], -1.4), (b[0], b[1], -2.7), (b[0], b[1], -1.4), (a[0], a[1], -1.4)], (7, 0, 0, 8, 8)))
        T.append(malla([(c[0], c[1] + 0.36, -1.0), (c[0] + 0.1, c[1] + 0.36, -1.0), (c[0], c[1] + 0.36, -0.9)], None))   # (sin textura: fuera)
        fl = conv_vaina.flaps_motor(T, 1)
        self.assertEqual(sorted(fl), [1, 2, 3])
        self.assertEqual(fl[1][0], vc.P_FLAP_D); self.assertEqual({fl[2][0], fl[3][0]}, set(vc.P_FLAP_MAS[1]))
        x, y, z, phi, sg = fl[1][1]
        self.assertAlmostEqual(z, -1.4, 2); self.assertAlmostEqual(phi, 0.0, 2); self.assertEqual(sg, 1.0)
        self.assertAlmostEqual(abs(fl[2][1][3]), 2.1, 1)
        pz = vc.pivotes({k: v for k, v in fl.values()})
        self.assertEqual(float(pz[10, 4]) + float(pz[11, 4]), 2.0); self.assertEqual(float(pz[8, 4]), 0.0)


class Ley(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = None
        if not shutil.which('gcc'): return
        cls.t = tempfile.mkdtemp(); so = os.path.join(cls.t, 'vaina.so')
        subprocess.run(['gcc', '-O2', '-std=gnu99', '-Wall', '-Werror', '-shared', '-fPIC', '-o', so, str(RAIZ / 'comun' / 'vaina.c'), '-lm'], check=True)
        cls.lib = ctypes.CDLL(so)
        for f in ('vaina_lateral', 'vaina_pared', 'vaina_carga'): getattr(cls.lib, f).restype = ctypes.c_float
        cls.lib.vaina_pared.argtypes = [ctypes.c_float] * 6; cls.lib.vaina_carga.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_int, ctypes.c_int]
        cls.lib.vaina_pend_paso.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_int, ctypes.c_float]
        cls.lib.vaina_lateral.argtypes = [ctypes.c_void_p]

    def setUp(self):
        if not self.lib: self.skipTest('sin gcc')

    def _giro(self, giro, t, v=83.0, w=0.0):
        p = ctypes.create_string_buffer(64); self.lib.vaina_pend_inicia(p); h = 0.0; lat = []
        for k in range(int(t * 60)):
            h += w / 60; self.lib.vaina_pend_paso(p, h, v, giro if k < 120 else 0.0, 0, 1 / 60); lat.append(self.lib.vaina_lateral(p))
        return np.array(lat)

    def test_izquierda_cabina_a_la_derecha(self):
        lat = self._giro(-1.0, 6.0, w=-0.35)                    # volante a la izquierda 2 s (y la trayectoria tambien)
        self.assertGreater(lat[:120].max(), 0.25); self.assertLess(lat[:120].min(), 0.01)
        lat = self._giro(1.0, 6.0, w=0.35)
        self.assertLess(lat[:120].min(), -0.25)

    def test_vuelve_con_vaiven(self):
        lat = self._giro(-1.0, 6.0)[120:]
        s = lat[np.abs(lat) > 0.02]                             # (los vaivenes que se ven: mas de 2 cm)
        cruces = int(((s[1:] > 0) != (s[:-1] > 0)).sum())
        self.assertTrue(1 <= cruces <= 4, cruces)
        self.assertLess(abs(lat[-30:]).max(), 0.03)
        self.assertLessEqual(abs(lat).max(), 2.55 * np.sin(0.38) + 1e-3)

    def test_pared(self):
        f = self.lib.vaina_pared
        self.assertEqual(f(0.0, -5.0, 5.0, 80.0, 0.0, 1 / 60), 0.0)          # en medio: nada
        self.assertLess(f(4.5, -5.0, 5.0, 80.0, 0.05, 1 / 60), 0.0)          # cerca del borde derecho, hacia fuera: a la izquierda
        self.assertGreater(f(-4.5, -5.0, 5.0, 80.0, -0.05, 1 / 60), 0.0)
        self.assertEqual(f(4.5, -5.0, 5.0, 80.0, -0.2, 1 / 60), 0.0)         # ya va hacia dentro: nada
        self.assertLess(f(4.9, -5.0, 5.0, 120.0, 0.05, 1 / 60), f(4.0, -5.0, 5.0, 120.0, 0.05, 1 / 60))   # mas cerca, mas fuerte

    def test_carga(self):
        c = 0.0
        for _ in range(60 * 30): c = self.lib.vaina_carga(c, 1 / 60, 0, 0)
        self.assertAlmostEqual(c, 30 / 70.0, 2)
        c = 0.0
        for _ in range(60 * 5): c = self.lib.vaina_carga(c, 1 / 60, 1, 1)
        self.assertGreater(c, 0.8)


class Tabla(unittest.TestCase):
    def test_coches(self):
        import retrocars
        self.assertTrue(retrocars.comprueba())
        v = [c for c in retrocars.COCHES if c.ficha == vc.FICHA]
        self.assertEqual(len(v), 1); self.assertEqual(v[0].sp, 4 if retrocars.SP_VAINA else None); self.assertTrue(v[0].logo)   # (Rev 2.15.61: hueco 4 de OUTRUN2SP)
        self.assertNotIn(vc.FICHA, [c.ficha for c in retrocars.COCHES if c.ficha == 7 and c is v[0]])

    def test_empaqueta_reintenta(self):
        import retrocars
        t = {('a', 0): (300, 100), ('b', 0): (200, 100), ('c', 0): (200, 150), ('d', 0): (100, 56), ('e', 0): (212, 40)}
        with self.assertRaises(SystemExit): retrocars.empaqueta({('x', 0): (600, 10)}, 512, 256)
        pos = retrocars.empaqueta(t, 512, 256)
        self.assertEqual(set(pos), set(t))
        R = [(x, y, x + t[k][0], y + t[k][1]) for k, (x, y) in pos.items()]
        for i, a in enumerate(R):
            self.assertTrue(a[2] <= 512 and a[3] <= 256)
            for b in R[i + 1:]: self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3])


class Windows(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.D = os.path.join(self.d, 'datos'); self.W = os.path.join(self.d, 'trabajo')
        os.makedirs(self.D); os.makedirs(os.path.join(self.W, 'registro'))
        cc = bytearray(b'CCH1' + bytes([0xFF] * 15)); cc[4 + vc.FICHA] = 5      # (ELEGIR COCHE ya la tiene: sin MENU.DAT)
        with open(os.path.join(self.D, 'COCHES.DAT'), 'wb') as f: f.write(bytes(cc))
        sys.path.insert(0, str(RAIZ / 'windows'))
    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def _vaina(self, racer):
        import outrun_taxi
        log = []; outrun_taxi.vaina(self.D, self.W, racer, log.append)
        for f in outrun_taxi.VAINA: self.assertTrue(os.path.getsize(os.path.join(self.D, f)) > 10000)
        return log

    def test_serie(self):
        log = self._vaina(None)
        self.assertTrue(any('de serie' in l for l in log), log)

    def test_disco(self):
        disco_sintetico(os.path.join(self.d, 'racer'))
        log = self._vaina(os.path.join(self.d, 'racer'))
        self.assertTrue(any('conv_vaina' in l for l in log), log)


if __name__ == '__main__':
    unittest.main()
