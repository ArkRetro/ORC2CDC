#!/usr/bin/env python3
"""musica_frec.py [--frec HZ] entrada.ADP salida.ADP | --datos carpeta [--frec HZ] | --mira ficheros: la musica
remuestreada de las canciones propias del Mod (Mod 2.15.39, tamano del GD-ROM; docs/DREAMCAST.md "Espacio del GD-ROM").

Las canciones que el Mod anade (MOD_CANCIONES: ALL I WANT, MUS67; KNIGHT RIDER, MUS72 / avance MUS73; el DeLorean,
MUS74 / MUS75; GHOSTBUSTERS, MUS76 / MUS77) son 66 MB de ADPCM a 44,1 kHz: con ellas el track03 de RetroCars no cabe
en el GD-ROM. Aqui se pasan a FREC Hz (22 050: la mitad de bytes) y el fichero lleva delante un sector de cabecera
('MFRQ', u32 frecuencia, ceros hasta 2048 bytes) que comun/musica.c lee al empezar la pista: suena a esa frecuencia y
el sector no pasa al AICA. Sin cabecera, como siempre (MUS_FREC, 44,1 kHz). La musica del juego original no se toca.

Pasos: el ADPCM de Yamaha a PCM (tools/c/musica.c, modo "adp": como lo decodifica el AICA), ffmpeg (aresample de
swresample, el filtro por defecto) a FREC Hz y otra vez a ADPCM (tools/c/musica.c, modo "pcm"). Los que ya llevan la
cabecera no se tocan. --mira: la frecuencia de cada fichero."""
import os, shutil, struct, subprocess, sys, tempfile
import numpy as np

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

MARCA = b'MFRQ'
CABECERA = 2048
FREC = 22050
ORIGINAL = 44100
MOD_CANCIONES = ['MUS67.ADP', 'MUS72.ADP', 'MUS73.ADP', 'MUS74.ADP', 'MUS75.ADP', 'MUS76.ADP', 'MUS77.ADP', 'MUS78.ADP', 'MUS79.ADP', 'MUS80.ADP', 'MUS81.ADP', 'MUS82.ADP', 'MUS83.ADP', 'MUS84.ADP', 'MUS85.ADP']   # (2.15.52: y la 78 / 79, la cancion de la seccion RETROCARS; 2.15.64: y la 80 / 81)


def cabecera(frec):
    return (MARCA + struct.pack('<I', frec)).ljust(CABECERA, b'\0')


def frecuencia(ruta):
    """la frecuencia con la que suena el fichero en comun/musica.c (la de su cabecera; sin ella, 44 100)"""
    with open(ruta, 'rb') as f: b = f.read(8)
    return struct.unpack('<I', b[4:8])[0] if len(b) == 8 and b[:4] == MARCA else ORIGINAL


def remuestrea(ent, sal, frec=FREC):
    """ent (ADPCM de Yamaha a 44,1 kHz, sin cabecera) -> sal (cabecera + ADPCM a frec Hz)"""
    import nativo
    if frecuencia(ent) != ORIGINAL: raise SystemExit('%s ya lleva cabecera (%d Hz)' % (ent, frecuencia(ent)))
    mus = nativo.programa('musica')
    with tempfile.TemporaryDirectory() as t:
        a, b, c = (os.path.join(t, x) for x in ('a.pcm', 'b.pcm', 'c.adp'))
        subprocess.run([mus, ent, a, '-', 'adp'], check=True, stderr=subprocess.DEVNULL)
        subprocess.run([nativo.ffmpeg(), '-hide_banner', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', str(ORIGINAL),
                        '-ac', '2', '-i', a, '-ar', str(frec), '-f', 's16le', b], check=True)
        subprocess.run([mus, b, c, '-', 'pcm'], check=True, stderr=subprocess.DEVNULL)
        with open(c, 'rb') as f: d = f.read()
    tmp = sal + '.tmp'
    with open(tmp, 'wb') as f: f.write(cabecera(frec)); f.write(d)
    os.replace(tmp, sal)                                     # (si sal es un enlace, se cambia el enlace, no su destino)
    return len(d) + CABECERA


BLOQUE = 57344                           # los MUSnn.ADP del juego van en trozos de este tamano (1,3 s)
MUDO = np.zeros(256, bool); MUDO[[0x00, 0x08, 0x80, 0x88]] = True   # ADPCM sin senal: los dos pasos de menos amplitud


def silencios(D, informe=print):
    """(Rev 2.15.79) espacio del GD-ROM: fuera los trozos enteros de SILENCIO del final de las canciones del juego (MUS0..MUS28, hasta 5 s de
    los 6 que llevan algunas detras de su ultima nota). No se quita nada que suene. Devuelve los KB que ahorra"""
    tot = 0
    for k in range(29):
        r = os.path.join(D, 'MUS%d.ADP' % k)
        if not os.path.isfile(r): continue
        t = os.path.getsize(r)
        if t % BLOQUE or t < 40 * BLOQUE: continue
        with open(r, 'rb') as f: f.seek(t - 6 * BLOQUE); cola = np.frombuffer(f.read(), np.uint8)
        n = 0
        while n < 5 and MUDO[cola[(5 - n) * BLOQUE:(6 - n) * BLOQUE]].mean() > .97 and MUDO[cola[(5 - n) * BLOQUE - 8192:(5 - n) * BLOQUE]].mean() > .97: n += 1
        if n:
            if os.path.islink(r): v = os.path.realpath(r); os.unlink(r); shutil.copyfile(v, r)
            os.truncate(r, t - n * BLOQUE); tot += n * BLOQUE >> 10
    if tot: informe('  silencio del final de las canciones del juego: %d KB menos' % tot)
    return tot


def remaster(D, informe=print, frec=29400):
    """(Rev 2.15.79) espacio del GD-ROM: SPLASH WAVE REMASTER (MUS70 / MUS71), la unica cancion anadida que seguia a 44 100 Hz, a los 29 400 Hz de
    las del usuario. Solo si el disco no cabe (windows/outrun_taxi.py graba). Devuelve los KB que ahorra"""
    tot = 0
    for f in ('MUS70.ADP', 'MUS71.ADP'):
        r = os.path.join(D, f)
        if os.path.isfile(r) and frecuencia(r) == ORIGINAL: a = os.path.getsize(r); tot += a - remuestrea(r, r, frec) >> 10
    if tot: informe('  SPLASH WAVE REMASTER a %d Hz, como las demas canciones anadidas: %d KB menos' % (frec, tot))
    return tot


def datos(D, frec=FREC, informe=print):
    """las de MOD_CANCIONES que estan en D y no llevan cabecera, remuestreadas en su sitio. Devuelve los KB ahorrados"""
    ahorro = 0
    for f in MOD_CANCIONES:
        r = os.path.join(D, f)
        if not os.path.isfile(r) or frecuencia(r) != ORIGINAL: continue
        antes = os.path.getsize(r); despues = remuestrea(r, r, frec); ahorro += antes - despues
        informe('  %s: %d KB a 44 100 Hz -> %d KB a %d Hz' % (f, antes >> 10, despues >> 10, frec))
    return ahorro >> 10


def main(a):
    frec = FREC
    if '--frec' in a: i = a.index('--frec'); frec = int(a[i + 1]); del a[i:i + 2]
    if a[:1] == ['--mira']:
        for f in a[1:]: print('%s: %d Hz, %d KB' % (f, frecuencia(f), os.path.getsize(f) >> 10))
    elif a[:1] == ['--datos'] and len(a) == 2:
        print('musica del Mod remuestreada: %d KB menos' % datos(a[1], frec))
    elif len(a) == 2:
        print('%s: %d KB' % (a[1], remuestrea(a[0], a[1], frec) >> 10))
    else: sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
