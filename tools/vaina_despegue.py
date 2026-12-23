#!/usr/bin/env python3
"""vaina_despegue.py: (Rev 2.15.60) el sonido del despegue de la vaina (VDESP.DAT, formato 'DLS1' de tools/delorean_sonido.py:
mono 16 kHz, ADPCM de Yamaha) hecho SOLO con dos audios del usuario: su grabacion del motor (--motor, la de VSFX.DAT) y sus
silbidos (--silbidos, los de VSILB.DAT). Ninguno de los dos va al repositorio (solo a la imagen de disco y al programa de
Windows). Tres variantes, en este orden en el fichero (demo/main.c VAINA_DESPEGUE_VAR elige una):
  A (0) potente: golpe de empuje fuerte y saturado, el tono del motor de x0,85 a x1,60 y el filtro abriendose deprisa;
  B (1) limpia: golpe suave sin saturar, subida de x0,90 a x1,45 y el filtro abriendose despacio;
  C (2) con mas silbido: como B con el silbido 6 dB mas alto y otro mas corto al final.
Cada una (1,6 s): un tramo del motor con el tono subiendo (remuestreo progresivo) y un filtro pasa-bajos que se abre (de 500 Hz
a 6 kHz); al principio un golpe de empuje (el transitorio mas fuerte de la grabacion, 90 ms, con ganancia y saturacion
suave tanh); encima uno de sus silbidos, mas bajo y subiendo un poco de tono; y la cola de 0,35 s fundida con el tramo del motor
que suena en vuelo (la capa media al tono de vuelo, x1,3 aprox.), para que el bucle del motor entre sin corte. Limitador suave
y el pico a -1 dBFS (sin recortes).

Uso: python3 -I tools/vaina_despegue.py --motor motor.mp3 --silbidos silbidos.mp3 <dir de salida> [--wav]
Repetible: sin azar ni fechas."""
import argparse, os, struct, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HZ = 16000
DUR = 1.6
COLA = 0.35
MOTOR = (51.0, 54.5)            # la capa alta de vaina_sonido.CAPAS (el tramo del que sube el tono)
VUELO = (75.0, 78.5)            # la capa media (la del bucle del motor), al tono de vuelo en la cola
SILBIDO = 2                     # el corte de los silbidos que va encima (el claxon los toca en rotacion; aqui uno fijo)
VARIANTES = {
    'A': dict(golpe=2.2, satura=2.5, t0=0.85, t1=1.60, abre=0.55, silba=-10.0, silba2=None),
    'B': dict(golpe=1.0, satura=0.0, t0=0.90, t1=1.45, abre=0.95, silba=-12.0, silba2=None),
    'C': dict(golpe=1.0, satura=0.0, t0=0.90, t1=1.45, abre=0.95, silba=-6.0, silba2=-9.0),
}


def lee(ruta):
    import subprocess, nativo
    r = subprocess.run([nativo.ffmpeg(), '-v', 'error', '-i', ruta, '-ac', '1', '-ar', str(HZ), '-f', 's16le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768.0


def remuestrea(x, factor):
    """x leido a velocidad variable (factor por muestra de salida): el tono sube con el factor"""
    pos = np.concatenate([[0.0], np.cumsum(factor[:-1])])
    pos = np.clip(pos, 0, len(x) - 2); i = pos.astype(int); f = pos - i
    return x[i] * (1 - f) + x[i + 1] * f


def filtro_que_abre(x, f0, f1, curva):
    """pasa-bajos de un polo cuyo corte va de f0 a f1 (exponencial, con la curva dada)"""
    n = len(x); u = (np.arange(n) / max(n - 1, 1)) ** curva
    fc = f0 * (f1 / f0) ** u; a = np.exp(-2 * np.pi * fc / HZ)
    y = np.zeros(n); s = 0.0
    for k in range(n): s = (1 - a[k]) * x[k] + a[k] * s; y[k] = s
    return y


def golpe(x, ganancia, satura):
    """el transitorio mas fuerte de la grabacion (90 ms), con su caida y la saturacion suave"""
    v = int(0.09 * HZ); e = np.convolve(x ** 2, np.ones(v), 'valid'); i = int(np.argmax(e))
    g = x[i:i + v] * np.exp(-np.arange(v) / (0.035 * HZ)) * ganancia
    return np.tanh(g * satura) / np.tanh(satura) if satura > 0 else g


def variante(motor, silbidos, p):
    n = int(DUR * HZ); t = np.arange(n) / HZ
    a = motor[int(MOTOR[0] * HZ):int(MOTOR[1] * HZ)]
    fac = p['t0'] * (p['t1'] / p['t0']) ** (t / DUR)                    # el tono, subiendo
    m = remuestrea(np.tile(a, 2), fac)
    m = filtro_que_abre(m, 500.0, 6000.0, p['abre'])
    m /= np.abs(m).max() + 1e-9
    g = golpe(motor, p['golpe'], p['satura']); g /= np.abs(g).max() + 1e-9
    y = 0.8 * m; y[:len(g)] += g * (0.9 if p['satura'] else 0.6)
    s = silbidos[SILBIDO]; sf = remuestrea(np.tile(s, 2), np.linspace(1.0, 1.08, n))[:len(s)]
    k0 = int(0.12 * HZ); L = min(len(sf), n - k0)
    y[k0:k0 + L] += sf[:L] / (np.abs(sf).max() + 1e-9) * 10 ** (p['silba'] / 20)
    if p['silba2'] is not None:
        s2 = silbidos[(SILBIDO + 3) % len(silbidos)]; k1 = int(0.95 * HZ); L2 = min(len(s2), n - k1)
        y[k1:k1 + L2] += s2[:L2] / (np.abs(s2).max() + 1e-9) * 10 ** (p['silba2'] / 20)
    # la cola: fundido con la capa media al tono de vuelo (lo que sigue sonando en el juego)
    c = int(COLA * HZ); v = motor[int(VUELO[0] * HZ):int(VUELO[1] * HZ)]
    vv = remuestrea(v, np.full(c + 4, 1.30))[:c]; vv /= np.abs(vv).max() + 1e-9
    r = np.linspace(0, 1, c); y[-c:] = y[-c:] * (1 - r) + 0.7 * vv * r
    y[:int(0.004 * HZ)] *= np.linspace(0, 1, int(0.004 * HZ))
    y = np.tanh(y * 1.2) / np.tanh(1.2)                                 # limitador suave
    return y / (np.abs(y).max() + 1e-9) * 10 ** (-1 / 20)


def main():
    ap = argparse.ArgumentParser(description='el despegue de la vaina (VDESP.DAT) con los audios del usuario')
    ap.add_argument('salida'); ap.add_argument('--motor', required=True); ap.add_argument('--silbidos', required=True); ap.add_argument('--wav', action='store_true')
    a = ap.parse_args()
    import vaina_silbidos as vs, delorean_sonido as ds
    motor = lee(a.motor)
    c, _ = vs.cortes_audio(a.silbidos)
    os.makedirs(a.salida, exist_ok=True); m = []
    for k, p in VARIANTES.items():
        y = variante(motor, c, p); pcm = np.clip(np.round(y * 32767), -32768, 32767).astype(np.int16); m.append(pcm)
        if a.wav:
            with wave.open(os.path.join(a.salida, 'despegue_%s.wav' % k), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ); w.writeframes(pcm.tobytes())
    ds_hz = ds.HZ; assert ds_hz == HZ
    b = ds.empaqueta(m)
    with open(os.path.join(a.salida, 'VDESP.DAT'), 'wb') as f: f.write(b)
    print('VDESP.DAT: %d bytes; variantes %s de %.2f s' % (len(b), '/'.join(VARIANTES), DUR))


if __name__ == '__main__':
    main()
