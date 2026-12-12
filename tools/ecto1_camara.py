"""Copia de PARAM.DAT con las camaras del modelo del Ecto-1 (docs/ECTO1.md): el ojo de la vista interior en la cabeza
del conductor de la banqueta (tools/ecto1_cabina.py OJO) y las camaras de persecucion mas atras y mas altas (el coche
mide 6,3 m y lleva el equipo del techo a 2,3 m: con las del Ferrari, a 5,5 / 6,4 m del centro, llenaba la pantalla).

Uso: python3 -I tools/ecto1_camara.py <PARAM.DAT de antes> <PARAM.DAT nuevo> [--modelo 3]   (no sobrescribe)
El modelo es el de la ficha sustituida (COCHES.DAT): la 11, el 512 BB, es el modelo 3. Solo cambian las filas de ese
modelo de la tabla CAM1: los demas coches, como estaban.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
import struct
from pathlib import Path

from stl_interior import CAM_BYTES
from ecto1_cabina import OJO

ATRAS, ARRIBA, MIRA = 2.3, 0.85, 0.45      # m que se suman al ojo (z, y) y a la mira (y) de las camaras de detras


def ajustar(origen, destino, modelo=3):
    data = bytearray(origen.read_bytes())
    fin = data.index(b'TIM1', data.index(b'CAM1') + CAM_BYTES)
    inicio = fin - CAM_BYTES
    if data[inicio - 4:inicio] != b'CAM1':
        raise ValueError('Disposición CAM1 desconocida')
    base = inicio + 4 * 31 * 13
    for vista in range(20):                 # 20 vistas x 30 modelos x 9 f32: ojo, mira, cabeceo, topes
        p = base + 4 * 9 * (vista * 30 + modelo)
        v = list(struct.unpack_from('<9f', data, p))
        if 4.0 < v[2] < 9.0 and v[1] < 6.0:  # las de persecucion (detras del coche, a su altura); la cenital, no
            v[2] += ATRAS; v[1] += ARRIBA; v[4] += MIRA
            struct.pack_into('<9f', data, p, *v)
    struct.pack_into('<3f', data, base + 4 * 9 * (20 * 30 + modelo), *OJO)
    with destino.open('xb') as salida:
        salida.write(data)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('origen', type=Path)
    cli.add_argument('destino', type=Path)
    cli.add_argument('--modelo', type=int, default=3)
    args = cli.parse_args()
    ajustar(args.origen, args.destino, args.modelo)
