#!/usr/bin/env python3
"""kitt_voces.py: las voces de KITT del Firebird (Rev 2.15.38) -> KITT.DAT (o dentro de un VOCES.DAT).

Las voces NO van en el repositorio: las pone el usuario. Entrada, una de dos:
  - un VOCES.DAT que ya las lleve (el del disco de RetroCars del 2026-12-08): se copian tal cual, sin recodificar, las
    muestras de los ids 0x1a0..0x1b1;
  - una carpeta de WAV (PCM de 8 o 16 bits, mono o estereo) cuyo nombre lleve el id en hexadecimal (1a0.wav, kitt_0x1a5.wav...):
    a mono, a --hz (12000, como las de la acompanante) y a ADPCM de Yamaha (el codificador de tools/conv_sonido.py).
Los ids (comun/voces.c): 0x1a0..0x1ae y 0x1b0 las 16 del claxon, 0x1af la del turbo boost y 0x1b1 la del aceleron.

Salida: KITT.DAT, un VOZ1 como VOCES.DAT (tools/conv_sonido.py) sin tablas de cuando habla y con los datos desde el
sector 1 (byte 2048), que es lo que espera sfx_kitt_carga (comun/sfx.c: lo sube al AICA en trozos de 32 KB, solo con el
Firebird). Con --junta VOCES.DAT, en lugar de eso, ese VOCES.DAT con las voces de KITT anadidas (como el disco del
2026-12-08; no hace falta con KITT.DAT y gasta 353 KB de AICA en todos los coches).

Uso: kitt_voces.py <VOCES.DAT viejo | carpeta de WAV> <salida> [--junta VOCES.DAT] [--hz 12000] [--ganancia 1.0] [--vaina]
  --vaina (Rev 2.15.45): VAINA.DAT, las voces de la vaina de carreras (ids 0x1c0..0x1c7, docs/VAINA.md "Sonido")
"""
import argparse, os, re, struct, sys, wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

IDS = tuple(range(0x1a0, 0x1b2))
CLAXON = tuple(range(0x1a0, 0x1af)) + (0x1b0,)
TURBO, ACELERON = 0x1af, 0x1b1
VOL = 0x3fff
TABLAS = 24 * 16 + 24 * 2              # las tablas de VOCES.DAT (conv_sonido.py)
MAX_N = 65535                          # muestras por voz (el AICA: 16 bits de posicion)


def lee_voz1(d):
    """(cabecera, filas {id: (vol, desp, bytes, frec, n)}, tablas, datos) de un VOZ1"""
    if len(d) < 32 or d[:4] != b'VOZ1': raise SystemExit('no es un VOZ1')
    n, om, ot, od, tot = struct.unpack_from('<5I', d, 4)
    if om + 20 * n > ot or ot > od or od > tot or tot > len(d): raise SystemExit('VOZ1 roto')
    filas = {}
    for k in range(n):
        i, v, de, by, fr, ns = struct.unpack_from('<HH4I', d, om + 20 * k)
        filas[i] = (v, de, by, fr, ns)
    return d[24:32], filas, d[ot:od], d[od:tot]


def de_voces(ruta):
    """las voces de KITT de un VOCES.DAT: {id: (vol, frec, n, adpcm)}"""
    _, filas, _, datos = lee_voz1(open(ruta, 'rb').read())
    r = {i: (filas[i][0], filas[i][3], filas[i][4], datos[filas[i][1]:filas[i][1] + filas[i][2]]) for i in IDS if i in filas}
    return r


def lee_wav(ruta):
    with wave.open(ruta, 'rb') as w:
        ch, an, hz, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        b = w.readframes(nf)
    if an == 2: s = struct.unpack('<%dh' % (len(b) // 2), b)
    elif an == 1: s = [(x - 128) << 8 for x in b]
    else: raise SystemExit('%s: solo PCM de 8 o 16 bits' % ruta)
    if ch > 1: s = [sum(s[k:k + ch]) // ch for k in range(0, len(s) - ch + 1, ch)]
    return list(s), hz


def remuestrea(s, hz0, hz1):
    if hz0 == hz1 or not s: return s
    n = max(1, int(len(s) * hz1 / hz0)); r = []
    for k in range(n):
        x = k * hz0 / hz1; i = int(x); f = x - i
        a = s[min(i, len(s) - 1)]; b = s[min(i + 1, len(s) - 1)]
        r.append(int(round(a + (b - a) * f)))
    return r


def de_wav(carpeta, hz, ganancia):
    from conv_sonido import enc_yamaha
    r = {}
    for f in sorted(os.listdir(carpeta)):
        m = re.search(r'(?:0x)?(1[ab][0-9a-f])', f.lower())
        if not f.lower().endswith('.wav') or not m: continue
        i = int(m.group(1), 16)
        if i not in IDS: continue
        if i in r: raise SystemExit('el id 0x%x esta dos veces (%s)' % (i, f))
        s, h0 = lee_wav(os.path.join(carpeta, f))
        s = [max(-32768, min(32767, int(round(x * ganancia)))) for x in remuestrea(s, h0, hz)]
        if len(s) > MAX_N: raise SystemExit('%s: %.2f s, mas de %d muestras a %d Hz' % (f, len(s) / hz, MAX_N, hz))
        r[i] = (VOL, hz, len(s), enc_yamaha(s))
    return r


def kitt_dat(voces):
    filas, blob = [], bytearray()
    for i in sorted(voces):
        v, fr, n, a = voces[i]
        while len(blob) % 32: blob.append(0)
        filas.append(struct.pack('<HH4I', i, v, len(blob), len(a), fr, n)); blob += a
    om, n = 32, len(filas); ot = om + 20 * n; od = 2048
    if ot > od: raise SystemExit('demasiadas voces')
    out = bytearray(b'VOZ1' + struct.pack('<5I', n, om, ot, od, od + len(blob)) + b'SPANISH\0')
    out += b''.join(filas); out += bytes(od - len(out)); out += blob
    return bytes(out)


def junta(voces_dat, voces):
    idioma, filas, tablas, datos = lee_voz1(voces_dat)
    tablas = tablas[:TABLAS] if len(tablas) >= TABLAS else tablas
    blob = bytearray(datos)
    for i in sorted(voces):
        if i in filas: raise SystemExit('el VOCES.DAT ya lleva la voz 0x%x' % i)
        v, fr, n, a = voces[i]
        while len(blob) % 32: blob.append(0)
        filas[i] = (v, len(blob), len(a), fr, n); blob += a
    n = len(filas); om = 32; ot = om + 20 * n; od = (ot + len(tablas) + 31) & ~31
    out = bytearray(b'VOZ1' + struct.pack('<5I', n, om, ot, od, od + len(blob)) + idioma)
    for i in sorted(filas): out += struct.pack('<HH4I', i, *filas[i])
    out += tablas; out += bytes(od - len(out)); out += blob
    return bytes(out)


def vaina():
    """(Rev 2.15.45, --vaina) las voces de la vaina de carreras (VAINA.DAT; comun/voces.c voces_vaina): ids 0x1c0 el turbo,
    0x1c1 la salida, 0x1c2 tras un golpe de muro, 0x1c3..0x1c7 al azar. Las pone el usuario (WAV con el id en el nombre)"""
    global IDS, CLAXON, TURBO, ACELERON
    IDS = tuple(range(0x1c0, 0x1c8)); CLAXON = tuple(range(0x1c3, 0x1c8)); TURBO, ACELERON = 0x1c0, 0x1c1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('entrada'); p.add_argument('salida')
    p.add_argument('--junta', metavar='VOCES.DAT')
    p.add_argument('--hz', type=int, default=12000)
    p.add_argument('--ganancia', type=float, default=1.0)
    p.add_argument('--vaina', action='store_true', help='(Rev 2.15.45) VAINA.DAT: las voces de la vaina (ids 0x1c0..0x1c7)')
    a = p.parse_args(argv)
    if a.vaina: vaina()
    voces = de_wav(a.entrada, a.hz, a.ganancia) if os.path.isdir(a.entrada) else de_voces(a.entrada)
    falta = [i for i in IDS if i not in voces]
    if not voces: raise SystemExit('ninguna voz de KITT en %s' % a.entrada)
    out = junta(open(a.junta, 'rb').read(), voces) if a.junta else kitt_dat(voces)
    with open(a.salida, 'wb') as f: f.write(out)
    tot = sum(v[2] / v[1] for v in voces.values())
    print('%s: %d voces de KITT (%d del claxon, turbo %s, aceleron %s), %.1f s, %d bytes' % (
        a.salida, len(voces), sum(1 for i in CLAXON if i in voces), 'si' if TURBO in voces else 'NO',
        'si' if ACELERON in voces else 'NO', tot, len(out)))
    for i in sorted(voces): print('  0x%03x %6d Hz %5.2f s %6d bytes' % (i, voces[i][1], voces[i][2] / voces[i][1], len(voces[i][3])))
    if falta: print('AVISO: faltan %s' % ' '.join('0x%x' % i for i in falta))
    return 0


if __name__ == '__main__':
    sys.exit(main())
