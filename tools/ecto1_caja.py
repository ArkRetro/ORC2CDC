"""Copia de TRAFC.DAT con la caja de choque del modelo del Ecto-1 (bloque CJM1: los coches del jugador por modelo;
docs/ECTO1.md). Con la del 512 BB (4,4 m) el coche, de 6,3 m, sobresalia 0,4 m por delante y 1,5 m por detras.

Uso: python3 -I tools/ecto1_caja.py <TRAFC.DAT de antes> <TRAFC.DAT nuevo> [--modelo 3]   (no sobrescribe)
La caja va de -MEDIO a +MEDIO a lo largo (simetrica, como las de los Ferrari: el registro no dice que extremo es el
morro), con el ancho de la carroceria y el alto del techo; solo cambia el registro de ese modelo."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
import struct
from pathlib import Path

MEDIO_ANCHO, ALTO, MEDIO_LARGO = 1.03, 1.50, 2.90      # m: el morro queda dentro (2,62); la zaga sobresale 0,7
RADIO = 3.05


def ajustar(origen, destino, modelo=3):
    d = bytearray(origen.read_bytes())
    p = d.rindex(b'CJM1')
    if struct.unpack_from('<I', d, p + 4)[0] != 30:
        raise ValueError('CJM1 desconocido')
    o = p + 8 + 48 * modelo
    if struct.unpack_from('<i', d, o)[0] != modelo:
        raise ValueError('el registro %d de CJM1 no es el del modelo' % modelo)
    struct.pack_into('<f', d, o + 16, RADIO)
    struct.pack_into('<6f', d, o + 20, MEDIO_ANCHO, ALTO, MEDIO_LARGO, -MEDIO_ANCHO, 0.0, -MEDIO_LARGO)
    with destino.open('xb') as f:
        f.write(d)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('origen', type=Path); cli.add_argument('destino', type=Path)
    cli.add_argument('--modelo', type=int, default=3)
    a = cli.parse_args()
    ajustar(a.origen, a.destino, a.modelo)
