#!/usr/bin/env python3
"""vaina_sonido.py: el sonido propio de la vaina de carreras (VSFX.DAT) cortado de un audio del usuario (material suyo:
no va al repositorio ni al paquete; solo esta herramienta). docs/VAINA.md "Sonido".

Uso: python3 -I tools/vaina_sonido.py <audio.mp3|.wav> <dir de salida> [--trozos a0,a1:b0,b1:c0,c1:d0,d1] [--wav] [--capas]
  Escribe <dir de salida>/VSFX.DAT (y con --wav, VSFX_0..3.wav: lo mismo en PCM para escucharlo). Necesita ffmpeg
  (solo para leer el fichero del usuario).

Cuatro muestras, mono, 16 kHz, ADPCM de Yamaha, a -3 dBFS de pico (el formato de DLSFX.DAT, tools/delorean_sonido.py:
'DLS1', u32 n, n x {desplazamiento, bytes, muestras, hz} y las muestras alineadas a 32 bytes):
  0 arranque (encendido: un chasquido y la subida de los armonicos)                  por defecto 34,9-37,3 s
  1 motor, en bucle (tono parejo: los ultimos 0,4 s se funden con lo que sigue, sin clic)   88,8-90,6 s
  2 aceleracion (los armonicos suben de tono)                                         47,9-50,2 s
  3 frenada (los armonicos bajan de tono)                                             2,6-5,0 s
Los segundos por defecto son los del audio de 94 s del encargo (44,1 kHz, estereo, sin silencios), elegidos por su
espectrograma: de 34,9 a 37,3 s, tras un tramo mas bajo, un chasquido y un barrido de armonicos que sube (unos 220 a
270 Hz); de 88,8 a 90,6 s un peine de armonicos horizontal (tono fijo, -19 a -23 dB): el bucle, que la demo sube de tono
con la velocidad; de 47,9 a 50,2 s los armonicos suben despacio (-13 a -16 dB); de 2,6 a 5,0 s barridos que bajan.
Repetible: el mismo fichero de entrada da el mismo VSFX.DAT."""
import argparse, os, struct, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import delorean_sonido as ds

TROZOS = ((34.9, 37.3), (75.5, 78.5), (47.9, 50.2), (2.6, 5.0))   # (Rev 2.15.48: el bucle, 75,5-78,5 en vez de 88,8-90,6)
BUCLE = 1
SILBA_HZ = 700.0                    # (Rev 2.15.48) por encima, los picos estrechos (pitidos) se bajan a su entorno
SILBA_DB = 6.0                      # dB sobre la mediana local que se dejan
CORTE_HZ = 5500.0                   # y por encima de esto, se apaga en rampa hasta 7 kHz (al subir de tono, sin agudos chillones)


def sin_pitidos(x):
    """(Rev 2.15.48) los pitidos del audio (tonos puros de 1,5-4 kHz, hasta 47 dB sobre su entorno en el bucle de la
    2.15.46): en ventanas de 2048 muestras con solape de 3/4 (Hann, suma exacta), cada pico estrecho por encima de
    SILBA_HZ que pase de SILBA_DB sobre la mediana de su entorno (+-30 bandas, 470 Hz) se baja a ese nivel (fase intacta),
    y por encima de CORTE_HZ se apaga en rampa. float in, float out (16 kHz)"""
    import numpy as np
    from numpy.lib.stride_tricks import sliding_window_view
    N, H = 2048, 512; w = np.hanning(N + 1)[:N]; f = np.fft.rfftfreq(N, 1.0 / ds.HZ)
    g_lp = np.clip((7000.0 - f) / (7000.0 - CORTE_HZ), 0.0, 1.0); alto = f > SILBA_HZ
    xp = np.concatenate([np.zeros(N), x, np.zeros(N)]); y = np.zeros_like(xp); ws = np.zeros_like(xp)
    for i in range(0, len(xp) - N, H):
        X = np.fft.rfft(xp[i:i + N] * w); m = np.abs(X) + 1e-12
        med = np.median(sliding_window_view(np.pad(m, 30, mode='edge'), 61), axis=1)
        tope = med * 10 ** (SILBA_DB / 20.0)
        g = np.where(alto & (m > tope), tope / m, 1.0) * g_lp
        y[i:i + N] += np.fft.irfft(X * g, N) * w; ws[i:i + N] += w * w
    return (y / np.maximum(ws, 1e-6))[N:N + len(x)]


CAPAS = ((75.0, 78.5), (58.0, 61.5), (51.0, 54.5))   # (Rev 2.15.51, --capas) el motor medio (muestra 1: el tramo menos tonal, el bucle de la 2.15.48), el ralenti (4) y el alto (5)
FUNDE_CAPAS = 0.8                   # s del fundido de los bucles de las capas


def corta_capas(x, t):
    """(Rev 2.15.51) seis muestras: las cuatro de siempre con el bucle (1) cambiado por la capa media, y el ralenti (4) y el
    alto (5); los tres bucles de 3,5 s con 0,8 s de fundido con lo que sigue (sin clic al empalmar), sin pitidos"""
    x = sin_pitidos(sin_pitidos(x)); f0 = ds.FUNDE_BUCLE; ds.FUNDE_BUCLE = FUNDE_CAPAS   # (dos pasadas: lo que deja la primera en las ventanas solapadas)
    try:
        m = [ds.trozo(x, a, b, bucle=(k == BUCLE)) for k, (a, b) in enumerate(t)]
        m[BUCLE] = ds.trozo(x, *CAPAS[0], bucle=True)
        m += [ds.trozo(x, *CAPAS[1], bucle=True), ds.trozo(x, *CAPAS[2], bucle=True)]
    finally: ds.FUNDE_BUCLE = f0
    return m


def corta(x, t):
    """las cuatro muestras (int16): el bucle con su fundido, las demas con entrada y salida de 20 ms; sin pitidos"""
    x = sin_pitidos(x)
    return [ds.trozo(x, a, b, bucle=(k == BUCLE)) for k, (a, b) in enumerate(t)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('audio'); ap.add_argument('salida'); ap.add_argument('--trozos', default=None)
    ap.add_argument('--wav', action='store_true')
    ap.add_argument('--capas', action='store_true', help='(Rev 2.15.51) seis muestras: las capas del motor (medio, ralenti, alto)')
    a = ap.parse_args()
    t = TROZOS if not a.trozos else tuple(tuple(float(v) for v in p.split(',')) for p in a.trozos.split(':'))
    if len(t) != 4: sys.exit('hacen falta 4 trozos')
    x = ds.lee(a.audio)
    if max(b for _, b in t) * ds.HZ + ds.FUNDE_BUCLE * ds.HZ > len(x): sys.exit('el audio es mas corto que los trozos')
    m = corta_capas(x, t) if a.capas else corta(x, t)
    b = ds.empaqueta(m)
    os.makedirs(a.salida, exist_ok=True)
    with open(os.path.join(a.salida, 'VSFX.DAT'), 'wb') as f: f.write(b)
    if a.wav:
        for k, pcm in enumerate(m):
            with wave.open(os.path.join(a.salida, 'VSFX_%d.wav' % k), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(ds.HZ); w.writeframes(pcm.tobytes())
    print('VSFX.DAT: %d bytes; %s' % (len(b), ', '.join('%.1f-%.1f s' % p for p in t)))


if __name__ == '__main__':
    main()
