"""Mod 2.15.39, espacio del GD-ROM (docs/DREAMCAST.md): las uniones sueltas BK498.. a UNIONES.PAK
(pak_union.anade_sueltas) y las canciones del Mod a 22 050 Hz con cabecera MFRQ (musica_frec), y los dos juntos en el
paso del programa de Windows (windows/outrun_taxi.espacio_gd). Datos sinteticos (sin nada del juego)."""
import os, shutil, struct, subprocess, sys, tempfile, unittest
import numpy as np
import comun
import pak_union, musica_frec

REPO = comun.TOOLS.parent


def ord7(semilla, nv=3000, comun_con=None):
    """un ORD7 minimo (sin mallas ni materiales): cabecera, nv vertices de 24 bytes y una cola; con comun_con, los
    vertices de otra semilla (lo que se repite entre uniones)"""
    g = np.random.RandomState(semilla)
    h = struct.pack('<13I', 0, nv, 0, 0, 0, *([0] * 8))
    V = np.random.RandomState(comun_con if comun_con is not None else semilla).randint(0, 256, (nv, 24), dtype=np.uint8)
    V[:, 20:] = g.randint(0, 256, (nv, 4), dtype=np.uint8)              # el color: propio
    return b'ORD7' + h + V.tobytes() + g.bytes(5000)


def empaqueta(D, nombres):
    """como pak_union.main: los ORD7 de D en UNIONES.PAK y sus descriptores"""
    trozos = {}; pak = bytearray(); d = {}
    for nm in sorted(nombres, key=lambda f: (int(f[2:-4]) >= pak_union.AL_FINAL, f)):
        with open(os.path.join(D, nm), 'rb') as f: d[nm] = pak_union.descriptor(f.read(), trozos, pak, pak_union.PAK)[0]
    for nm, x in d.items():
        with open(os.path.join(D, nm), 'wb') as f: f.write(x)
    with open(os.path.join(D, pak_union.PAK), 'wb') as f: f.write(pak)


def lee(r):
    with open(r, 'rb') as f: return f.read()


def uniones(D):
    """BK00..BK02 empaquetadas y BK498 / BK499 sueltas; devuelve los ORD7 de todas"""
    o = {'BK00.DAT': ord7(1), 'BK01.DAT': ord7(2, comun_con=1), 'BK02.DAT': ord7(3),
         'BK498.DAT': ord7(4, comun_con=1), 'BK499.DAT': ord7(5, comun_con=3)}
    for nm, b in o.items():
        with open(os.path.join(D, nm), 'wb') as f: f.write(b)
    empaqueta(D, ['BK00.DAT', 'BK01.DAT', 'BK02.DAT'])
    return o


def adp(D, nombre, s=2.0):
    """MUS de prueba: un tono de 1 kHz a 44,1 kHz en ADPCM de Yamaha (tools/c/musica.c)"""
    import nativo
    t = np.arange(int(44100 * s)) / 44100; x = (8000 * np.sin(2 * np.pi * 1000 * t)).astype('<i2')
    p = os.path.join(D, 'tono.pcm'); np.stack([x, x], 1).tofile(p)
    subprocess.run([nativo.programa('musica'), p, os.path.join(D, nombre), '-', 'pcm'], check=True, stderr=subprocess.DEVNULL)
    os.remove(p)


def hay_herramientas():
    import nativo
    try: nativo.programa('musica')
    except Exception: return False
    return shutil.which(nativo.ffmpeg()) is not None or os.path.isfile(nativo.ffmpeg())


class Uniones(unittest.TestCase):
    def test_anade_sueltas(self):
        with tempfile.TemporaryDirectory() as D:
            o = uniones(D); P0 = lee(os.path.join(D, 'UNIONES.PAK')); d0 = {f: lee(os.path.join(D, f)) for f in ('BK00.DAT', 'BK01.DAT', 'BK02.DAT')}
            r = pak_union.anade_sueltas(D, informe=lambda s: None)
            self.assertEqual(r, ['BK498.DAT', 'BK499.DAT'])
            P = lee(os.path.join(D, 'UNIONES.PAK'))
            self.assertEqual(P[:len(P0)], P0)                               # lo de antes, igual
            for f, x in d0.items(): self.assertEqual(lee(os.path.join(D, f)), x)
            for f, b in o.items():                                         # todas se recomponen byte a byte
                d = lee(os.path.join(D, f)); self.assertEqual(d[:4], b'PAKD'); self.assertEqual(pak_union.recompone(d, P), b)
            self.assertLess(len(P) - len(P0), len(o['BK498.DAT']) + len(o['BK499.DAT']))   # lo repetido, una vez
            self.assertEqual(pak_union.anade_sueltas(D, informe=lambda s: None), [])        # la segunda vez, nada

    def test_paquete_distinto_no_toca(self):
        with tempfile.TemporaryDirectory() as D:
            uniones(D)
            with open(os.path.join(D, 'UNIONES.PAK'), 'ab') as f: f.write(b'otra cosa')  # no sale igual al rehacerlo
            antes = {f: lee(os.path.join(D, f)) for f in os.listdir(D)}
            with self.assertRaises(RuntimeError): pak_union.anade_sueltas(D, informe=lambda s: None)
            self.assertEqual({f: lee(os.path.join(D, f)) for f in os.listdir(D)}, antes)

    def test_enlace_no_se_escribe(self):
        """con datos enlazados (carpetas de datos de prueba), se cambia el enlace, no el fichero al que apunta"""
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as D:
            uniones(a)
            for f in os.listdir(a): os.symlink(os.path.join(a, f), os.path.join(D, f))
            antes = {f: lee(os.path.join(a, f)) for f in os.listdir(a)}
            pak_union.anade_sueltas(D, informe=lambda s: None)
            self.assertEqual({f: lee(os.path.join(a, f)) for f in os.listdir(a)}, antes)
            self.assertFalse(os.path.islink(os.path.join(D, 'UNIONES.PAK')))


@unittest.skipUnless(hay_herramientas(), 'sin cc o sin ffmpeg')
class Musica(unittest.TestCase):
    def test_remuestrea(self):
        with tempfile.TemporaryDirectory() as D:
            adp(D, 'MUS72.ADP'); adp(D, 'MUS7.ADP')                       # una del Mod y una del juego
            t72, t7 = os.path.getsize(os.path.join(D, 'MUS72.ADP')), lee(os.path.join(D, 'MUS7.ADP'))
            kb = musica_frec.datos(D, informe=lambda s: None)
            r = os.path.join(D, 'MUS72.ADP'); b = lee(r)
            self.assertEqual(b[:4], b'MFRQ'); self.assertEqual(musica_frec.frecuencia(r), 22050)
            self.assertEqual(len(b) - musica_frec.CABECERA, t72 // 2)       # la mitad de muestras
            self.assertEqual(kb, (t72 - len(b)) >> 10)
            self.assertEqual(lee(os.path.join(D, 'MUS7.ADP')), t7)         # la del juego, sin tocar
            self.assertEqual(musica_frec.frecuencia(os.path.join(D, 'MUS7.ADP')), 44100)
            # suena a 1 kHz a 22 050 Hz (decodificada como el AICA, tools/prueba_musica.py)
            import prueba_musica
            L, R = prueba_musica.decodifica(b[musica_frec.CABECERA:])
            x = L[2000:].astype(float); f = np.fft.rfftfreq(len(x), 1 / 22050)[np.argmax(np.abs(np.fft.rfft(x)))]
            self.assertAlmostEqual(f, 1000, delta=5)
            self.assertEqual(musica_frec.datos(D, informe=lambda s: None), 0)   # la segunda vez, nada

    def test_espacio_gd_windows(self):
        sys.path.insert(0, str(REPO / 'windows'))
        import outrun_taxi
        with tempfile.TemporaryDirectory() as D:
            uniones(D); adp(D, 'MUS67.ADP'); l = []
            outrun_taxi.espacio_gd(D, l.append)
            self.assertEqual(lee(os.path.join(D, 'BK498.DAT'))[:4], b'PAKD')
            self.assertEqual(musica_frec.frecuencia(os.path.join(D, 'MUS67.ADP')), 22050)
            self.assertTrue(any('uniones sueltas a UNIONES.PAK: 2' in s for s in l), l)


class CodigoDC(unittest.TestCase):
    def test_musica_c_lee_la_cabecera(self):
        """comun/musica.c: la marca 'MFRQ' (little endian) y la frecuencia de la cabecera en snd_stream_start_adpcm"""
        s = (REPO / 'comun' / 'musica.c').read_text(encoding='utf-8')
        self.assertIn('#define MUS_MARCA 0x%08Xu' % struct.unpack('<I', musica_frec.MARCA)[0], s)
        self.assertIn('snd_stream_start_adpcm(hs, frec, 1)', s)
        self.assertEqual(musica_frec.CABECERA, 2048)                    # (el lector salta un sector)


if __name__ == '__main__':
    unittest.main()
