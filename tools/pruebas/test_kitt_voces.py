"""tools/kitt_voces.py (Rev 2.15.38, las voces de KITT del Firebird): KITT.DAT desde un VOCES.DAT que las lleve o desde
una carpeta de WAV, y --junta. Todo con datos sinteticos (ni voces del usuario ni del juego)."""
import os, struct, tempfile, unittest, wave
import comun  # noqa: F401  (tools en sys.path)
import kitt_voces as kv
from conv_sonido import enc_yamaha


def voz1(filas, tablas=b'', idioma=b'SPANISH\0'):
    """un VOZ1 como el de conv_sonido.py con {id: pcm}"""
    blob = bytearray(); fs = []
    for i in sorted(filas):
        while len(blob) % 32: blob.append(0)
        a = enc_yamaha(filas[i]); fs.append(struct.pack('<HH4I', i, 0x3fff, len(blob), len(a), 12000, len(filas[i]))); blob += a
    om = 32; ot = om + 20 * len(fs); od = (ot + len(tablas) + 31) & ~31
    out = bytearray(b'VOZ1' + struct.pack('<5I', len(fs), om, ot, od, od + len(blob)) + idioma)
    out += b''.join(fs) + tablas; out += bytes(od - len(out)); out += blob
    return bytes(out)


def tono(n, a=8000, p=37):
    return [int(a * ((k % p) / p - 0.5)) for k in range(n)]


class KittVoces(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()

    def tearDown(self):
        for f in os.listdir(self.t):
            q = os.path.join(self.t, f)
            if os.path.isdir(q):
                for g in os.listdir(q): os.remove(os.path.join(q, g))
                os.rmdir(q)
            else: os.remove(q)
        os.rmdir(self.t)

    def escribe(self, nombre, datos):
        p = os.path.join(self.t, nombre)
        with open(p, 'wb') as f: f.write(datos)
        return p

    def test_desde_voces_dat(self):
        base = {0x82: tono(500), 0x163: tono(300)}
        kitt = {i: tono(200 + 10 * k, p=20 + k) for k, i in enumerate(kv.IDS)}
        viejo = self.escribe('VIEJO.DAT', voz1({**base, **kitt}, tablas=bytes(kv.TABLAS)))
        sal = os.path.join(self.t, 'KITT.DAT')
        self.assertEqual(kv.main([viejo, sal]), 0)
        d = open(sal, 'rb').read()
        _, filas, _, datos = kv.lee_voz1(d)
        self.assertEqual(sorted(filas), list(kv.IDS))                  # solo las de KITT
        self.assertEqual(struct.unpack_from('<I', d, 16)[0], 2048)     # datos desde el sector 1 (sfx_kitt_carga)
        _, fv, _, dv = kv.lee_voz1(open(viejo, 'rb').read())
        for i in kv.IDS:                                               # las muestras tal cual, sin recodificar
            v, de, by, fr, n = filas[i]
            self.assertEqual(datos[de:de + by], dv[fv[i][1]:fv[i][1] + fv[i][2]])
            self.assertEqual((fr, n), (12000, len(kitt[i])))
            self.assertEqual(de % 32, 0)
        self.assertEqual(len(kv.CLAXON), 16)
        self.assertNotIn(kv.TURBO, kv.CLAXON); self.assertNotIn(kv.ACELERON, kv.CLAXON)

    def test_junta(self):
        base = {0x82: tono(500), 0x163: tono(300)}
        tablas = bytes(range(256)) + bytes(kv.TABLAS - 256)
        actual = self.escribe('VOCES.DAT', voz1(base, tablas=tablas))
        kitt = self.escribe('K.DAT', voz1({0x1a0: tono(100), 0x1af: tono(120), 0x1b1: tono(90)}))
        sal = os.path.join(self.t, 'N.DAT')
        kv.main([kitt, sal, '--junta', actual])
        idi, filas, tb, datos = kv.lee_voz1(open(sal, 'rb').read())
        self.assertEqual(sorted(filas), [0x82, 0x163, 0x1a0, 0x1af, 0x1b1])
        self.assertEqual(tb[:kv.TABLAS], tablas)                        # las tablas de cuando habla, intactas
        _, fa, _, da = kv.lee_voz1(open(actual, 'rb').read())
        for i in (0x82, 0x163): self.assertEqual(datos[filas[i][1]:filas[i][1] + filas[i][2]], da[fa[i][1]:fa[i][1] + fa[i][2]])
        with self.assertRaises(SystemExit): kv.main([kitt, sal, '--junta', sal])   # (ya las lleva)

    def test_desde_wav(self):
        car = os.path.join(self.t, 'wav'); os.mkdir(car)
        for nombre, hz, ch in (('kitt_0x1a0.wav', 24000, 1), ('1af.wav', 12000, 2), ('otro.wav', 12000, 1)):
            with wave.open(os.path.join(car, nombre), 'wb') as w:
                w.setnchannels(ch); w.setsampwidth(2); w.setframerate(hz)
                w.writeframes(struct.pack('<%dh' % (2400 * ch), *([1000, -1000] * (1200 * ch))))
        sal = os.path.join(self.t, 'KITT.DAT')
        kv.main([car, sal])
        _, filas, _, _ = kv.lee_voz1(open(sal, 'rb').read())
        self.assertEqual(sorted(filas), [0x1a0, 0x1af])                # otro.wav no lleva id
        self.assertEqual(filas[0x1a0][3:], (12000, 1200))             # 24 kHz -> 12 kHz
        self.assertEqual(filas[0x1af][3:], (12000, 2400))             # estereo -> mono

    def test_demasiado_larga(self):
        car = os.path.join(self.t, 'wav'); os.mkdir(car)
        with wave.open(os.path.join(car, '1a3.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(12000); w.writeframes(bytes(2 * 70000))
        with self.assertRaises(SystemExit): kv.main([car, os.path.join(self.t, 'K.DAT')])


if __name__ == '__main__':
    unittest.main()
