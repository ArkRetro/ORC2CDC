"""Copia de PARAM.DAT con el ojo de la vista interior del modelo 11 (ficha 10, el DeLorean) en su asiento.

Uso: python3 -I tools/delorean_camara.py <PARAM.DAT de antes> <PARAM.DAT nuevo> (no sobrescribe).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
import struct
from pathlib import Path

from stl_interior import CAM_BYTES


def ajustar(origen, destino):
    data = bytearray(origen.read_bytes())
    fin = data.index(b'TIM1', data.index(b'CAM1') + CAM_BYTES)
    inicio = fin - CAM_BYTES
    if data[inicio - 4:inicio] != b'CAM1':
        raise ValueError('Disposición CAM1 desconocida')
    modelo = 11  # Ficha 10 del port.
    ojo = inicio + 4 * (31 * 13 + 20 * 30 * 9 + modelo * 9)
    struct.pack_into('<3f', data, ojo, -.34, .880, .17)
    with destino.open('xb') as salida:
        salida.write(data)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('origen', type=Path)
    cli.add_argument('destino', type=Path)
    args = cli.parse_args()
    ajustar(args.origen, args.destino)
