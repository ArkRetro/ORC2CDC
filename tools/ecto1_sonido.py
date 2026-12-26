#!/usr/bin/env python3
"""ecto1_sonido.py: el sonido del rayo de la caza del Ecto-1 (ECSFX.DAT) recortado del audio de un video del usuario
(material suyo: no va al repositorio). docs/ECTO1.md.

Uso: python3 -I tools/ecto1_sonido.py <rayo.mp4|.wav> <dir de salida> [--trozos a0,a1:b0,b1:c0,c1]
                                      [--sirena <sirena.m4a>] [--trozo-sirena 6.0,9.0]
  Escribe <dir de salida>/ECSFX.DAT. Necesita ffmpeg (solo para leer el fichero del usuario).

Tres muestras, mono, 16 kHz, ADPCM de Yamaha, a -3 dBFS de pico (el formato de DLSFX.DAT, tools/delorean_sonido.py):
  0 arranque (el rayo se enciende)                         por defecto 2,45-3,45 s
  1 zumbido, en bucle (los ultimos 0,4 s fundidos con lo que sigue: sin clic)   12,0-13,5 s
  2 corte (el rayo se apaga y decae)                        22,0-23,6 s
Los segundos por defecto son los del video de 28,5 s del encargo, por su envolvente (ventanas de 0,25 s): silencio
hasta 2,25 s; arranque a -14 dB en 2,5-3,5; de 11 a 17,5 s el tramo mas parejo (-14 a -16 dB: de ahi el bucle); de 22 s
en adelante cae de -17 a -40 dB (el corte). Con --sirena, una cuarta muestra: 3 la sirena del premio, en bucle (6,0-9,0 s por defecto del audio de 15,2 s del
encargo, una escena con motor y ambiente debajo: no tiene un tramo limpio; desde los 6 s el aullido (tonos de 2,2 y
2,6 kHz) manda, y se le quita lo de debajo de 600 Hz, el motor, con un paso alto). La demo lo carga al AICA la primera
carrera con el Ecto-1."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import delorean_sonido as ds

TROZOS = ((2.45, 3.45), (12.0, 13.5), (22.0, 23.6))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('efectos'); ap.add_argument('salida'); ap.add_argument('--trozos', default=None)
    ap.add_argument('--sirena'); ap.add_argument('--trozo-sirena', default='6.0,9.0')
    a = ap.parse_args()
    t = TROZOS if not a.trozos else tuple(tuple(float(v) for v in p.split(',')) for p in a.trozos.split(':'))
    x = ds.lee(a.efectos)
    m = [ds.trozo(x, *t[0]), ds.trozo(x, *t[1], bucle=True), ds.trozo(x, *t[2])]
    if a.sirena:
        from scipy.signal import butter, sosfiltfilt
        y = sosfiltfilt(butter(4, 600.0, 'highpass', fs=ds.HZ, output='sos'), ds.lee(a.sirena))
        ts = tuple(float(v) for v in a.trozo_sirena.split(','))
        m.append(ds.trozo(y, *ts, bucle=True)); t = t + (ts,)
    b = ds.empaqueta(m)
    os.makedirs(a.salida, exist_ok=True)
    with open(os.path.join(a.salida, 'ECSFX.DAT'), 'wb') as f: f.write(b)
    print('ECSFX.DAT: %d bytes; %s' % (len(b), ', '.join('%.2f-%.2f s' % p for p in t)))


if __name__ == '__main__':
    main()
