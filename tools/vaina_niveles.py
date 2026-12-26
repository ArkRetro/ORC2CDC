#!/usr/bin/env python3
"""vaina_niveles.py: (Rev 2.15.59) los niveles de las muestras de ficheros 'DLS1' (VSFX.DAT de la vaina, DLSFX.DAT del DeLorean,
ECSFX.DAT del Ecto-1, VSILB.DAT...): RMS y pico en dBFS de cada muestra (ADPCM de Yamaha del AICA decodificado) y, con --wav
DIR, los WAV para escucharlos. Uso: vaina_niveles.py FICHERO [FICHERO...] [--wav DIR]"""
import os, struct, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conv_sonido import DIF_Y, IDX_Y


def dec_yamaha(b, n):
    """el inverso de conv_sonido.enc_yamaha: nibble bajo primero, prediccion 0 y paso 127 al empezar"""
    pr, paso = 0, 127; out = np.zeros(n, np.int16); k = 0
    for byte in b:
        for nib in (byte & 15, byte >> 4):
            if k >= n: return out
            q = (paso * DIF_Y[nib & 7]) // 8
            pr = pr - q if nib & 8 else pr + q
            pr = max(-32768, min(32767, pr)); paso = max(127, min(24576, (paso * IDX_Y[nib & 7]) >> 8))
            out[k] = pr; k += 1
    return out


def lee_dls1(ruta):
    b = open(ruta, 'rb').read()
    if b[:4] != b'DLS1': raise SystemExit('%s: no es DLS1' % ruta)
    n = struct.unpack('<I', b[4:8])[0]; r = []
    for k in range(n):
        o, t, m, hz = struct.unpack('<4I', b[8 + 16 * k:24 + 16 * k])
        r.append((dec_yamaha(b[o:o + t], m), hz))
    return r


def nivel(x):
    y = x.astype(np.float64) / 32768.0
    return 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-12), 20 * np.log10(np.abs(y).max() + 1e-12)


def main():
    a = sys.argv[1:]; wd = None
    if '--wav' in a: k = a.index('--wav'); wd = a[k + 1]; del a[k:k + 2]
    print('| fichero | muestra | s | hz | RMS dBFS | pico dBFS |'); print('|---|---|---|---|---|---|')
    for f in a:
        for k, (x, hz) in enumerate(lee_dls1(f)):
            r, p = nivel(x)
            print('| %s | %d | %.2f | %d | %.1f | %.1f |' % (os.path.basename(f), k, len(x) / hz, hz, r, p))
            if wd:
                os.makedirs(wd, exist_ok=True)
                with wave.open(os.path.join(wd, '%s_%d.wav' % (os.path.splitext(os.path.basename(f))[0], k)), 'wb') as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(hz); w.writeframes(x.tobytes())


if __name__ == '__main__':
    main()
