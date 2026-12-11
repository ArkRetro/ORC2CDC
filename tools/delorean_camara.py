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


# El ojo de la vista interior (m, marco del coche). Ronda 3: 41 cm mas atras y 4 cm mas abajo que en la ronda 1
# (-0,34 / 0,88 / 0,17) para que entren en el encuadre los brazos del piloto del juego en el volante (demo/main.c
# robot_matrices con KIT_DELOREAN): sus manos quedan a 0,46 m de alto y la vista mira al frente, sin cabeceo.
OJO = (-.34, .84, .58)


def ajustar(origen, destino):
    data = bytearray(origen.read_bytes())
    fin = data.index(b'TIM1', data.index(b'CAM1') + CAM_BYTES)
    inicio = fin - CAM_BYTES
    if data[inicio - 4:inicio] != b'CAM1':
        raise ValueError('Disposición CAM1 desconocida')
    modelo = 11  # Ficha 10 del port.
    ojo = inicio + 4 * (31 * 13 + 20 * 30 * 9 + modelo * 9)
    struct.pack_into('<3f', data, ojo, *OJO)
    with destino.open('xb') as salida:
        salida.write(data)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('origen', type=Path)
    cli.add_argument('destino', type=Path)
    args = cli.parse_args()
    ajustar(args.origen, args.destino)
