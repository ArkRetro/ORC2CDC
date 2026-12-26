#!/usr/bin/env python3
"""vaina_silbidos.py: (Rev 2.15.58) el claxon de la vaina, sintetizado aqui (sin ningun audio de entrada): VSILB.DAT en el
formato 'DLS1' (tools/delorean_sonido.py: 'DLS1', u32 n, n x {u32 desplazamiento, u32 bytes, u32 muestras, u32 hz}, las
muestras en ADPCM de Yamaha alineadas a 32 bytes) con VARIANTES senales cortas de 0,3 a 1 s: tonos limpios de FM con la
altura en escalones (arpegios), barridos cortos y trinos rapidos entre dos notas, con un ataque de clic y una cola corta.
Diseno propio (pitidos de telemetria de una maquina de carreras), no imita ninguna voz ni ningun sonido conocido.

Uso: python3 -I tools/vaina_silbidos.py <dir de salida> [--wav] [--audio silbidos.mp3]
  --wav: VSILB_k.wav en PCM para escucharlos.
  --audio: (Rev 2.15.58, pedido del usuario) los silbidos cortados de un audio SUYO (no va al repositorio: solo a la
  imagen de disco y al programa de Windows, como su grabacion del motor): mono a 16 kHz (ffmpeg), los trozos con sonido
  separados por los silencios del propio fichero (RMS por 10 ms por debajo de UMBRAL_DB bajo el pico), de 0,3 a 1,5 s (uno
  mas largo se parte por su punto mas flojo), los MAX_CORTES de mas energia en su orden, fundidos de FUNDE s, el pico a -4
  dBFS. Sin filtros: el caracter del audio no cambia. Sin --audio, los silbidos sintetizados de abajo (el respaldo).
Repetible: sin azar ni fechas, siempre los mismos bytes."""
import argparse, os, struct, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HZ = 22050
PICO = 10 ** (-4 / 20)


def nota(n):                                    # n semitonos sobre la1 (880 Hz): la altura en escalones
    return 880.0 * 2.0 ** (n / 12.0)


def tono(f, dur, indice=1.2, razon=2.0, ataque=0.004, cola=0.03):
    """un tono de FM: portadora f (array por muestra o numero), moduladora f x razon con el indice dado; envolvente con
    ataque y cola cortos"""
    n = int(dur * HZ); t = np.arange(n) / HZ
    f = np.broadcast_to(np.asarray(f, float), (n,)) if np.ndim(f) == 0 else np.asarray(f, float)[:n]
    fase = 2 * np.pi * np.cumsum(f) / HZ
    mod = indice * np.sin(fase * razon)
    y = np.sin(fase + mod)
    env = np.ones(n); a = max(1, int(ataque * HZ)); c = max(1, int(cola * HZ))
    env[:a] = np.linspace(0, 1, a); env[-c:] *= np.linspace(1, 0, c)
    return y * env


def silencio(dur): return np.zeros(int(dur * HZ))


def escalones(notas, dur_nota, **kw):           # arpegio: cada nota un tono, sin glissando
    return np.concatenate([tono(nota(k), dur_nota, **kw) for k in notas])


def barrido(n0, n1, dur, curva=1.0, **kw):      # de una nota a otra (exponencial en frecuencia)
    s = np.linspace(0, 1, int(dur * HZ)) ** curva
    return tono(nota(n0) * 2.0 ** ((n1 - n0) * s / 12.0), dur, **kw)


def trino(n0, n1, dur, rapidez=14.0, **kw):     # alterna dos notas a `rapidez` cambios por segundo (escalon, sin curva)
    t = np.arange(int(dur * HZ)) / HZ
    k = (np.floor(t * rapidez) % 2).astype(float)
    return tono(nota(n0) * (1 - k) + nota(n1) * k, dur, **kw)


def variantes():
    return [
        np.concatenate([escalones((0, 7, 12), 0.09, indice=0.8), silencio(0.04), tono(nota(19), 0.16, indice=0.6, cola=0.08)]),   # sube y confirma
        np.concatenate([barrido(14, 2, 0.22, curva=0.6, indice=1.6), silencio(0.03), tono(nota(2), 0.08, indice=0.4)]),           # baja
        np.concatenate([trino(5, 9, 0.34, rapidez=16.0, indice=0.9), tono(nota(12), 0.12, indice=0.5, cola=0.06)]),               # trino y punto
        np.concatenate([escalones((3, 3), 0.07, indice=1.0), silencio(0.05), barrido(3, 15, 0.20, curva=1.8, indice=0.7)]),       # dos y pregunta
        np.concatenate([escalones((12, 5, 9, 0), 0.075, indice=1.4, razon=3.0), silencio(0.05),
                        trino(0, 4, 0.22, rapidez=20.0, indice=0.6), barrido(4, 16, 0.16, curva=0.5, indice=0.5)]),               # charla larga
        np.concatenate([tono(nota(-3), 0.10, indice=2.2, razon=1.5), silencio(0.03), tono(nota(9), 0.10, indice=2.2, razon=1.5),
                        silencio(0.03), barrido(9, -5, 0.30, curva=0.8, indice=1.0)]),                                            # aviso grave
    ]


def pcm16(y):
    p = np.abs(y).max()
    if p > 0: y = y * (PICO / p)
    return np.clip(np.round(y * 32767), -32768, 32767).astype(np.int16)


def empaqueta(muestras, hz=HZ):
    import conv_sonido
    cab = b'DLS1' + struct.pack('<I', len(muestras)); datos = []; o = (8 + 16 * len(muestras) + 31) & ~31
    for pcm in muestras:
        b = conv_sonido.enc_yamaha([int(s) for s in pcm]); b += b'\0' * (-len(b) % 32)
        cab += struct.pack('<4I', o, len(b), len(pcm), HZ); datos.append(b); o += len(b)
    cab += b'\0' * (-len(cab) % 32)
    return cab + b''.join(datos)


HZ_AUDIO = 16000
UMBRAL_DB = -30.0
MIN_S, MAX_S, MAX_CORTES, FUNDE = 0.3, 1.5, 6, 0.012


def cortes_audio(ruta):
    import subprocess, nativo                           # (el ffmpeg del paquete en Windows: imageio-ffmpeg)
    raw = subprocess.run([nativo.ffmpeg(), '-v', 'error', '-i', ruta, '-ac', '1', '-ar', str(HZ_AUDIO), '-f', 's16le', '-'],
                         check=True, capture_output=True).stdout
    x = np.frombuffer(raw, '<i2').astype(np.float64) / 32768.0
    v = int(0.01 * HZ_AUDIO); n = len(x) // v
    rms = np.sqrt((x[:n * v].reshape(n, v) ** 2).mean(1) + 1e-12); db = 20 * np.log10(rms)
    son = db > db.max() + UMBRAL_DB
    tramos = []; i = 0
    while i < n:
        if son[i]:
            j = i
            while j < n and (son[j] or (j + 1 < n and son[j + 1]) or (j + 2 < n and son[j + 2])): j += 1   # huecos de < 30 ms: dentro
            tramos.append((i, j)); i = j
        else: i += 1
    trozos = []
    def mete(a, b):
        d = (b - a) * 0.01
        if d < MIN_S: return
        if d > MAX_S:                                   # por su punto mas flojo (lejos de los extremos)
            m0, m1 = a + int(MIN_S * 100), b - int(MIN_S * 100)
            k = m0 + int(np.argmin(db[m0:m1])) if m1 > m0 else (a + b) // 2
            mete(a, k); mete(k, b); return
        trozos.append((a, b))
    for a, b in tramos: mete(a, b)
    e = [float((rms[a:b] ** 2).sum()) for a, b in trozos]
    sel = sorted(sorted(range(len(trozos)), key=lambda k: -e[k])[:MAX_CORTES])
    out = []
    for k in sel:
        a, b = trozos[k]; y = x[a * v:b * v].copy(); f = int(FUNDE * HZ_AUDIO); r = np.linspace(0, 1, f)
        y[:f] *= r; y[-f:] *= r[::-1]; out.append(y)
    return out, [(trozos[k][0] * 0.01, trozos[k][1] * 0.01) for k in sel]


def main():
    ap = argparse.ArgumentParser(description='el claxon de la vaina (VSILB.DAT), sintetizado')
    ap.add_argument('salida'); ap.add_argument('--wav', action='store_true'); ap.add_argument('--audio')
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    if a.audio:
        c, t = cortes_audio(a.audio); hz = HZ_AUDIO
        print('cortes de %s: %s' % (os.path.basename(a.audio), ', '.join('%.2f-%.2f s' % p for p in t)))
    else: c, hz = variantes(), HZ
    m = [pcm16(v) for v in c]
    b = empaqueta(m, hz)
    with open(os.path.join(a.salida, 'VSILB.DAT'), 'wb') as f: f.write(b)
    if a.wav:
        for k, pcm in enumerate(m):
            with wave.open(os.path.join(a.salida, 'VSILB_%d.wav' % k), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(hz); w.writeframes(pcm.tobytes())
    print('VSILB.DAT: %d bytes; %s' % (len(b), ', '.join('%.2f s' % (len(p) / hz) for p in m)))


if __name__ == '__main__':
    main()
