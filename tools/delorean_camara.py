"""Genera una copia privada de PARAM.DAT con el ojo del conductor del DeLorean."""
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
    struct.pack_into('<3f', data, ojo, -.34, .955, .24)
    with destino.open('xb') as salida:
        salida.write(data)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('origen', type=Path)
    cli.add_argument('destino', type=Path)
    args = cli.parse_args()
    ajustar(args.origen, args.destino)
