#!/usr/bin/env python3
"""zdef.py datos/ FICHERO.DAT ...: comprime ficheros de los datos (deflate, sin perdida) para que quepan en el GD-ROM.
El juego los descomprime al leerlos (comun/gd.c, infla): solo los que se leen enteros con gd_carga_en (SEGnn, BKnn y
los FINE de los finales de recreativa). Formato: 'ZDEF', tamano descomprimido, tamano del deflate y 0; el deflate
desde el byte 16. Un fichero ya comprimido o empaquetado (PAKD) se deja como esta."""
import os, struct, sys, zlib


def comprime(b):
    if b[:4] in (b'ZDEF', b'PAKD'): return b
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9); d = c.compress(b) + c.flush(); r = b'ZDEF' + struct.pack('<3I', len(b), len(d), 0) + d
    return r if len(r) < len(b) else b


def expande(b): return zlib.decompress(b[16:], -15) if b[:4] == b'ZDEF' else b


def carpeta(D, nombres, informe=print):
    a = z = 0
    for n in nombres:
        f = os.path.join(D, n); b = open(f, 'rb').read(); r = comprime(b); assert expande(r) == expande(b); a += len(b); z += len(r)
        if r is not b: open(f + '.tmp', 'wb').write(r); os.replace(f + '.tmp', f)
    informe('ZDEF: %d ficheros, %d -> %d KB' % (len(nombres), a >> 10, z >> 10))


if __name__ == '__main__': carpeta(sys.argv[1], sys.argv[2:])
