"""tools/conv_delorean.py sin el STL (que es material del usuario) ni datos del juego: la union de tiras con
triangulos degenerados (junta_tiras), el alto del coche de la cola KT2 de 13 palabras (alto y conv_stl_coche.Sal.bytes),
el Firebird sin cambios en su cola de 12 palabras y la tabla de sprites del SALON de la ficha 10 (salon_coche.TABLA)."""
import struct, unittest
import numpy as np
import comun
import conv_delorean as cd
import conv_stl_coche as native
import salon_coche as sc
import delorean_sonido as ds
import menu_tema as mt
import delorean_carroceria as dcar
import delorean_huecos as dh
import delorean_lofting as dlof
import os


def modelo(tiras, **kw):
    m = native.Sal()
    for k, n in enumerate(tiras):
        P = np.column_stack((np.arange(n), np.full(n, k), np.zeros(n))).astype(float)
        m.malla(0, -1, P, 0xff808080, **kw)
    return m


def cola_kt2(b):
    i = b.index(b'KT2\0'); n = struct.unpack_from('<I', b, i + 4)[0]
    return n, struct.unpack_from('<%df' % (n - 2), b, i + 8)


def caja(hueco=False):
    """una caja cerrada de 1 x 1 x 1 en triángulos (con un agujero de 30 cm en una cara si `hueco`)"""
    T = []
    for eje in range(3):
        for s in (-.5, .5):
            u, v = [k for k in range(3) if k != eje]
            for a, b, c in (((-.5, -.5), (.5, -.5), (.5, .5)), ((-.5, -.5), (.5, .5), (-.5, .5))):
                for p in ((a, b, c),):
                    tri = []
                    for q in p:
                        x = [0.0, 0.0, 0.0]; x[eje] = s; x[u], x[v] = q; tri.append(x)
                    T.append(tri)
    T = np.array(T)
    if hueco:                                       # las caras de x = +-.5 con un hueco pasante de 60 cm en medio
        T = T[~(np.abs(T[:, :, 0]) == .5).all(1)]
        for xc in (-.5, .5):
            for (y0, y1, z0, z1) in ((-.5, -.3, -.5, .5), (.3, .5, -.5, .5), (-.3, .3, -.5, -.3), (-.3, .3, .3, .5)):
                T = np.concatenate((T, [[[xc, y0, z0], [xc, y1, z0], [xc, y1, z1]], [[xc, y0, z0], [xc, y1, z1], [xc, y0, z1]]]))
    return T


class Delorean(unittest.TestCase):
    def test_huecos(self):
        # (ronda 8) la prueba de huecos: una caja cerrada no deja ver el fondo; con un agujero pasante, sí. Si
        # DELOREAN_DAT apunta a un COCHE10.DAT generado, también ese (los datos no van al repositorio).
        self.assertTrue(all(n == 0 for _, n, _ in dh.revisa(caja(), 16)))
        self.assertTrue(any(n > 0 for _, n, _ in dh.revisa(caja(True), 32)))
        ruta = os.environ.get('DELOREAN_DAT')
        if ruta:                    # (ronda 10: cero huecos en el normal y en el ligero, COCHE10L.DAT al lado)
            for r in (ruta, ruta[:-4] + 'L.DAT'):
                if not os.path.exists(r):
                    continue
                res = dh.revisa(dh.triangulos(native.lee_ord7(r)))
                malas = sum(1 for _, n, _ in res if n)
                print('huecos', r, malas, 'vistas de', len(res), 'mayor %.1f cm2' % max(m for *_, m in res))
                self.assertEqual(malas, 0, r)

    def test_calandra_visible(self):
        # (ronda 9, aviso del usuario: la chapa tapaba los faros) una placa marcada delante de una pared se ve entera;
        # con una chapa coplanar (a 1 mm) o delante, no. Con DELOREAN_DAT: la calandra y los faros de frente y en 3/4
        # delantero, al menos el 90 % de su área proyectada visible.
        def placa(z, x0=-.5, x1=.5):
            return np.array([[[x0, 0, z], [x1, 0, z], [x1, .2, z]], [[x0, 0, z], [x1, .2, z], [x0, .2, z]]])
        marcada, pared = placa(-1.0), placa(-.9, -1, 1)
        for tapa, minimo, maximo in ((None, .99, 1.0), (placa(-1.001), 0, .01), (placa(-1.05, 0, .5), .45, .55)):
            T = np.concatenate([marcada, pared] + ([tapa] if tapa is not None else []))
            S = np.arange(len(T)) < 2
            f, _ = dh.visible(T, S, (0, .12, -1))
            self.assertTrue(minimo <= f <= maximo, (f, minimo, maximo))
        ruta = os.environ.get('DELOREAN_DAT')
        if ruta:
            T, S = dh.triangulos_marcados(native.lee_ord7(ruta), dh.es_calandra)
            self.assertTrue(S.any())
            for nom, d in dh.VISTAS_MORRO.items():
                f, _ = dh.visible(T, S, d)
                print('calandra', nom, '%.1f %%' % (100 * f))
                self.assertGreaterEqual(f, .9, nom)

    def test_cabina_cerrada(self):
        # (ronda 12, pedido: "parece que las puertas estén abiertas") desde el ojo de la vista 1, con giros de cabeza de
        # +-10 grados, ningún rayo sale fuera sin tocar la cabina (sus cristales cuentan). Una caja cerrada alrededor
        # del ojo, sí; con una cara de menos, no. Con DELOREAN_DAT: la cabina del COCHE10L.DAT (la de carrera).
        caja_ = caja() + np.array(dh.OJO_VISTA1)
        self.assertEqual(len(dh.rayos_cabina(caja_, dh.OJO_VISTA1, n=(12, 9))), 0)
        abierta = caja_[~(caja_[:, :, 0] < dh.OJO_VISTA1[0] - .4).all(1)]
        self.assertGreater(len(dh.rayos_cabina(abierta, dh.OJO_VISTA1, n=(12, 9))), 0)
        ruta = os.environ.get('DELOREAN_DAT')
        if ruta and os.path.exists(ruta[:-4] + 'L.DAT'):
            fuera = dh.rayos_cabina(dh.cabina_triangulos(native.lee_ord7(ruta[:-4] + 'L.DAT')), dh.OJO_VISTA1)
            print('vista 1: rayos fuera sin cristal', len(fuera))
            self.assertEqual(len(fuera), 0)

    def test_lofting_envolvente(self):
        # (ronda 8) el ajuste robusto se queda con la envolvente de dentro: los puntos del equipo (hacia fuera) no tiran
        y = np.linspace(.2, .5, 200)
        x = .9 - .1 * y
        x[::5] += .04                               # un tubo por fuera cada pocos puntos
        c = dlof.robusta(np.column_stack((np.ones_like(y), y)), x)
        self.assertAlmostEqual(c[0], .9, places=3)
        self.assertAlmostEqual(c[1], -.1, places=2)

    def test_carroceria_planos(self):
        # (ronda 6) la chapa de planos: cada tira de acero es un plano (2 cm), simetrica, sin tiras de mas de 256 vertices
        # y barata; (ronda 7) con las normales suavizadas y abombadas: a menos de 60 grados de su cara (el F430: el 99 % a menos de 49)
        for ratio, tope in ((1.0, 2600), (.39, 2000)):
            m = native.Sal()
            anclas, (V, F) = dcar.construye(m, 0, ratio)
            nv = sum(len(t['v']) for t in m.mallas)
            self.assertLess(nv, tope)
            acero = [t for t in m.mallas if t['esp'] is not None]
            self.assertGreater(len(acero), 40)
            for t in m.mallas:
                self.assertLessEqual(len(t['v']), 256)
            for t in acero:
                P = np.stack([t['v']['x'], t['v']['y'], t['v']['z']], 1)
                vd = np.asarray(t['vd'], np.uint32)
                N = -np.column_stack([((vd >> k) & 255).astype(np.uint8).view(np.int8) for k in (0, 8, 16)]) / 127.
                N /= np.linalg.norm(N, axis=1, keepdims=True)
                for i in range(len(P) - 2):
                    f = np.cross(P[i + 1] - P[i], P[i + 2] - P[i])
                    if np.linalg.norm(f) < 1e-9: continue
                    f /= np.linalg.norm(f)
                    self.assertGreater(np.abs(N[i:i + 3] @ f).min(), np.cos(np.radians(75)))
                q = P - P.mean(0)
                if len(P) > 3:
                    self.assertLess(np.linalg.svd(q, compute_uv=False)[-1] / np.sqrt(len(P)), .015)
            xs = np.concatenate([t['v']['x'] for t in m.mallas])
            self.assertAlmostEqual(xs.min(), -xs.max(), places=6)
            self.assertTrue(np.isfinite(float(anclas['zaga'](.30, .70))))

    def test_junta_tiras(self):
        m = modelo([4, 6, 5, 4])
        m.malla(0, -1, np.zeros((4, 3)), 0xff000000, kit=([1] * 4, [255] * 4, 0xffffffff, 0xff000000))   # con KIT1: aparte
        m.malla(2, -1, np.ones((4, 3)), 0x80000000)                                                    # translucida: aparte
        antes = [np.stack([t['v']['x'], t['v']['y'], t['v']['z']], 1) for t in m.mallas[:4]]
        cd.junta_tiras(m, 3)
        self.assertEqual(len(m.mallas), 3)
        v = m.mallas[0]['v']; P = np.stack([v['x'], v['y'], v['z']], 1)
        # las cuatro tiras seguidas, con el ultimo vertice de una y el primero de la siguiente repetidos
        esperado = antes[0]
        for t in antes[1:]: esperado = np.concatenate((esperado, esperado[-1:], t[:1], t))
        self.assertTrue(np.array_equal(P, esperado))
        self.assertEqual(len(P), 19 + 2 * 3)
        self.assertIsNotNone(m.mallas[1]['kit']); self.assertEqual(m.mallas[2]['lista'], 2)

    def test_junta_solo_lo_necesario_y_256(self):
        m = modelo([4] * 10); cd.junta_tiras(m, 8)                   # dos uniones: 8 mallas, 4 vertices mas
        self.assertEqual(len(m.mallas), 8); self.assertEqual(sum(len(t['v']) for t in m.mallas), 44)
        m = modelo([200, 100]); cd.junta_tiras(m, 1)                 # no pasa de 256 vertices por tira (la demo)
        self.assertEqual(len(m.mallas), 2)
        m = modelo([4, 4], pieza=0); m.malla(0, -1, np.zeros((4, 3)), 0xff000000, pieza=13)
        cd.junta_tiras(m, 1)                                         # otra pieza: otra malla
        self.assertEqual(sorted(t['nodo'] >> 8 for t in m.mallas), [0, 13])

    def test_junta_normales_cex2(self):
        m = native.Sal()
        for k in range(2):
            P = np.random.RandomState(k).rand(4, 3)
            m.malla(0, 0, P, 0xffcecece, esp=(2, 0, 0), N=np.tile([0, 1.0, 0], (4, 1)), uv=np.zeros((4, 2)))
        vd = [np.asarray(t['vd']) for t in m.mallas]
        cd.junta_tiras(m, 1)
        self.assertEqual(len(m.mallas), 1)
        self.assertTrue(np.array_equal(m.mallas[0]['vd'], np.concatenate((vd[0], vd[0][-1:], vd[1][:1], vd[1]))))

    def test_alto(self):
        m = native.Sal()
        m.malla(0, -1, [(0, 0, 0), (0, 1.374, 0), (1, 0.2, 0)], 0xff000000)
        m.malla(0, -1, [(0, 0, 0), (0, 1.9, 0), (1, 0, 0)], 0xff000000, pieza=13)   # (el habitaculo no cuenta)
        self.assertAlmostEqual(cd.alto(m), 1.38, places=6)

    def test_cola_kt2(self):
        m = modelo([4])
        base = dict(asiento=(-.04, -.18, .055, 1.0), animacion=15, rotulo=0)
        b12, _ = m.bytes([[0] * 8], b'', b'', b'', kit_ban=native.KIT_SALTO, cola=dict(base))
        b13, _ = m.bytes([[0] * 8], b'', b'', b'', kit_ban=native.KIT_SALTO, cola=dict(base, alto=1.38))
        n12, c12 = cola_kt2(b12); n13, c13 = cola_kt2(b13)
        self.assertEqual((n12, n13), (12, 13))                       # sin 'alto' (el Firebird), la de siempre
        self.assertAlmostEqual(c13[-1], 1.38, places=5)
        self.assertEqual(c13[:-1], c12)                              # lo demas, igual

    def test_sonido(self):
        """DLSFX.DAT: cuatro muestras ADPCM alineadas a 32 bytes; el bucle del zumbido entra sin salto (su principio
        es la continuacion de su final) y las sueltas empiezan y acaban en silencio"""
        t = np.arange(int(12 * ds.HZ)) / ds.HZ; x = 0.5 * np.sin(2 * np.pi * 220 * t) * (1 + 0.3 * np.sin(2 * np.pi * 0.7 * t))
        z = ds.trozo(x, 2.0, 4.0, bucle=True)
        self.assertLess(abs(int(z[0]) - int(z[-1])), 0.1 * 32767)
        u = ds.trozo(x, 5.0, 7.0); self.assertEqual((int(u[0]), int(u[-1])), (0, 0))
        self.assertAlmostEqual(np.abs(u).max() / 32767, 10 ** (-3 / 20), places=3)
        b = ds.empaqueta([u, z, u, z])
        self.assertEqual(b[:4], b'DLS1'); n = struct.unpack_from('<I', b, 4)[0]; self.assertEqual(n, 4)
        for k in range(4):
            o, ln, mu, hz = struct.unpack_from('<4I', b, 8 + 16 * k)
            self.assertEqual(o % 32, 0); self.assertEqual(hz, ds.HZ); self.assertLessEqual(o + ln, len(b)); self.assertGreaterEqual(ln * 2, mu)

    def test_tarjeta_16(self):
        """menu_tema.py --sitio 15: la tarjeta 16 (tema 31, MUS74 / MUS75, marca TM16 en el tercer campo), detras de la 15"""
        import importlib
        m = importlib.reload(mt); m.configura(15)
        self.assertEqual((m.TEMA, m.CUADRO, m.C0, m.TITULO, m.PISTA, m.PISTA_AVANCE, m.CAMPO), (15, 620, 619, 1705, 74, 75, 10))
        self.assertEqual(m.MARCA.to_bytes(4, 'little'), b'TM16'); self.assertEqual(m.PREVIA, (9, 0x35314D54))
        a = m.caratula_energia(); self.assertEqual(a.shape, (64, 64, 4)); self.assertGreater(int(a[32, 32, :3].min()), 200)
        importlib.reload(mt)

    def test_tabla_salon(self):
        self.assertIn('328 GTS', sc.TABLA); self.assertEqual(sc.SIN_COLOR['328 GTS'], (11, 26))
        self.assertEqual([c for _, _, c in sc.TABLA['328 GTS']], ['logo', 'lista', 'lista'])


if __name__ == '__main__':
    unittest.main()
