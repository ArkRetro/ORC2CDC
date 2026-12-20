#!/usr/bin/env python3
"""delorean_sonido.py: los efectos de la Hover Conversion del DeLorean (DLSFX.DAT) recortados de un fichero de efectos
del usuario (material suyo: no va al repositorio). DESVIACION pedida: docs/DELOREAN.md "Sonido".

Uso: python3 -I tools/delorean_sonido.py <efectos.mp3|.wav> <dir de salida> [--trozos a0,a1:b0,b1:c0,c1:d0,d1]
  Escribe <dir de salida>/DLSFX.DAT. Necesita ffmpeg (solo para leer el fichero del usuario).

Cuatro muestras, mono, 16 kHz, ADPCM de Yamaha (tools/conv_sonido.py enc_yamaha; las sube demo/main.c con
sfx_muestra_sube), cada una a -3 dBFS de pico:
  0 despegue  (las ruedas plegandose: servo y silbido)            por defecto 35,5-39,5 s
  1 vuelo     (el zumbido, en bucle: los ultimos 0,4 s se funden con los de antes del principio, sin clic)  8,0-10,0 s
  2 aterrizaje (las ruedas desplegandose y el golpe)                47,0-50,0 s
  3 estallido (el salto en el tiempo: subida y doble estallido grave)  29,0-33,0 s
Los segundos por defecto son los del fichero de 55,4 s del encargo, elegidos por su forma: cuatro tramos separados por
silencios (2-16, 19,5-33, 35,5-42 y 47-50 s); el de 19,5-33 sube de -39 a -16 dB y acaba en un golpe grave a -11 dB
(31 s: el estallido); el de 35,5-42 tiene golpes mecanicos (graves del 17-30 %) sobre un silbido (el despegue); el de
47-50, golpes sordos (graves del 24-36 %: el aterrizaje); el de 2-16, un tono agudo sostenido (el zumbido, de 8 a 10 s
el tramo mas parejo: -18 a -20 dB).

DLSFX.DAT: 'DLS1', u32 n (4), n x {u32 desplazamiento, u32 bytes, u32 muestras, u32 hz}; detras las muestras, cada una
alineada a 32 bytes. Repetible: el mismo fichero de entrada da el mismo DLSFX.DAT."""
import argparse, os, struct, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HZ = 16000
TROZOS = ((35.5, 39.5), (8.0, 10.0), (47.0, 50.0), (29.0, 33.0))
FUNDE_BUCLE = 0.4                   # s
FUNDE = 0.02                        # s de entrada y salida de las muestras sueltas
PICO = 10 ** (-3 / 20)


def lee(ruta):
    import nativo                                     # (Rev 2.15.46) el ffmpeg del paquete en Windows (imageio-ffmpeg)
    r = subprocess.run([nativo.ffmpeg(), '-v', 'error', '-i', ruta, '-ac', '1', '-ar', str(HZ), '-f', 's16le', '-'],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768.0


def trozo(x, a, b, bucle=False):
    i0, i1 = int(round(a * HZ)), int(round(b * HZ))
    if bucle:
        f = int(FUNDE_BUCLE * HZ)
        y = x[i0:i1].copy()
        r = np.linspace(0, 1, f)
        y[:f] = y[:f] * r + x[i1:i1 + f] * (1 - r)      # el principio llega desde lo que sigue al final: sin salto
    else:
        y = x[i0:i1].copy(); f = int(FUNDE * HZ); r = np.linspace(0, 1, f)
        y[:f] *= r; y[-f:] *= r[::-1]
    p = np.abs(y).max()
    if p > 0: y *= PICO / p
    return np.clip(np.round(y * 32767), -32768, 32767).astype(np.int16)


def empaqueta(muestras):
    import conv_sonido
    cab = b'DLS1' + struct.pack('<I', len(muestras)); datos = []; o = 8 + 16 * len(muestras)
    o = (o + 31) & ~31
    for pcm in muestras:
        b = conv_sonido.enc_yamaha([int(s) for s in pcm]); b += b'\0' * (-len(b) % 32)
        cab += struct.pack('<4I', o, len(b), len(pcm), HZ); datos.append(b); o += len(b)
    cab += b'\0' * (-len(cab) % 32)
    return cab + b''.join(datos)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('efectos'); ap.add_argument('salida'); ap.add_argument('--trozos', default=None)
    a = ap.parse_args()
    t = TROZOS if not a.trozos else tuple(tuple(float(v) for v in p.split(',')) for p in a.trozos.split(':'))
    x = lee(a.efectos)
    m = [trozo(x, *t[0]), trozo(x, *t[1], bucle=True), trozo(x, *t[2]), trozo(x, *t[3])]
    b = empaqueta(m)
    os.makedirs(a.salida, exist_ok=True)
    with open(os.path.join(a.salida, 'DLSFX.DAT'), 'wb') as f: f.write(b)
    print('DLSFX.DAT: %d bytes; %s' % (len(b), ', '.join('%.1f-%.1f s' % p for p in t)))


if __name__ == '__main__':
    main()
