"""tools/gdi.py: el track03 tiene que caber hasta FIN_GD (2026-12-13, GDEMU). Si no cabe, escribe() falla con NoCabe
(cuantos KB sobran) sin escribir la imagen; si cabe, el relleno 0.0 deja el 1ST_READ.BIN al final y la linea
"gdi en ..." dice lo que queda libre. FIN_GD se baja a LBA_ALTA + 600 para no escribir 1 GB."""
import os, struct, tempfile, unittest
from unittest import mock
import comun  # noqa: F401  (tools/ en sys.path)
import gdi

SECT = gdi.SECTOR
CABEN = 600                                              # sectores del track03 en la prueba


def disco(d, datos_kb, bin_b=100000):
    """carpeta de datos con un fichero de datos_kb KB, un 1ST_READ.BIN de bin_b bytes y un IP.BIN"""
    D = os.path.join(d, 'datos'); os.makedirs(D)
    with open(os.path.join(D, 'GRANDE.DAT'), 'wb') as f: f.truncate(datos_kb << 10)
    with open(os.path.join(D, 'PEQUE.DAT'), 'wb') as f: f.write(b'x' * 3000)
    b = os.path.join(d, '1ST_READ.BIN'); ip = os.path.join(d, 'IP.BIN')
    with open(b, 'wb') as f: f.write(b'\1' * bin_b)
    with open(ip, 'wb') as f: f.write(b'SEGA SEGAKATANA ' * 16)
    return D, b, ip


def extension(track, nombre):
    """LBA del fichero en el directorio raiz del track03"""
    with open(track, 'rb') as f:
        f.seek(16 * SECT); pvd = f.read(SECT)
        raiz, tam = struct.unpack('<I', pvd[158:162])[0], struct.unpack('<I', pvd[166:170])[0]
        f.seek((raiz - gdi.LBA_ALTA) * SECT); d = f.read(tam)
    p = 0
    while p < len(d):
        l = d[p]
        if not l: p = (p // SECT + 1) * SECT; continue
        n = d[p + 33:p + 33 + d[p + 32]]
        if n.split(b';')[0] == nombre.encode(): return struct.unpack('<I', d[p + 2:p + 6])[0], struct.unpack('<I', d[p + 10:p + 14])[0]
        p += l
    raise KeyError(nombre)


@mock.patch.object(gdi, 'FIN_GD', gdi.LBA_ALTA + CABEN)
class Gdi(unittest.TestCase):
    def test_no_cabe(self):
        with tempfile.TemporaryDirectory() as d:
            D, b, ip = disco(d, CABEN * 2 + 10)               # 10 KB mas que todo el track03, sin contar lo demas
            sal = os.path.join(d, 'gdi')
            fs, _ = gdi.ficheros_datos(D); fs.append(gdi.Fichero('1ST_READ.BIN', b, peso=1))
            sobran = (gdi._mide(fs) - CABEN) * SECT >> 10
            with self.assertRaises(gdi.NoCabe) as e: gdi.escribe(sal, b, ip, D, informe=lambda s: None)
            self.assertIsInstance(e.exception, SystemExit)    # (outrun2dc / outrun_taxi lo dan como ERROR)
            self.assertIn('sobran %d KB' % sobran, str(e.exception.code))
            self.assertGreater(sobran, 10)
            self.assertFalse(os.path.exists(os.path.join(sal, 'track03.iso')))   # nada escrito
            self.assertFalse(os.path.exists(os.path.join(sal, 'disc.gdi')))

    def test_justo(self):
        with tempfile.TemporaryDirectory() as d:
            D, b, ip = disco(d, 64)
            fs, _ = gdi.ficheros_datos(D); fs.append(gdi.Fichero('1ST_READ.BIN', b, peso=1))
            n3 = gdi._mide(fs)
            # que ocupe justo hasta FIN_GD: cabe, sin relleno
            with open(os.path.join(D, 'GRANDE.DAT'), 'r+b') as f: f.truncate((64 << 10) + (CABEN - n3) * SECT)
            sal = os.path.join(d, 'gdi'); r = []
            gdi.escribe(sal, b, ip, D, informe=r.append)
            self.assertEqual(os.path.getsize(os.path.join(sal, 'track03.iso')), CABEN * SECT)
            self.assertIn('libre 0 KB', r[-1])

    def test_cabe_al_final(self):
        with tempfile.TemporaryDirectory() as d:
            D, b, ip = disco(d, 300)
            sal = os.path.join(d, 'gdi'); r = []
            gdi.escribe(sal, b, ip, D, informe=r.append)
            t3 = os.path.join(sal, 'track03.iso')
            self.assertEqual(os.path.getsize(t3), CABEN * SECT)  # con el relleno, hasta FIN_GD
            lba, tam = extension(t3, '1ST_READ.BIN')
            self.assertEqual(lba + -(-tam // SECT), gdi.FIN_GD)   # el programa el ultimo, al final
            libre = extension(t3, '0.0')[1] // SECT
            self.assertIn('gdi en %s' % sal, r[-1]); self.assertIn('libre %d KB' % (libre * SECT >> 10), r[-1])
            self.assertGreater(libre, 0)


if __name__ == '__main__':
    unittest.main()
