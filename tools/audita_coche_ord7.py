"""Mide las tiras y los recursos almacenados de un coche ORD7 del port."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
import json
from pathlib import Path

import numpy as np
from conv_stl_coche import lee_ord7


def inspect(path):
    model = lee_ord7(path)
    vertices = model['v']
    xyz = np.stack([vertices[k] for k in ('x', 'y', 'z')], axis=1).astype(float)
    nondegenerate = 0
    for *_, start, count, texture, node in model['mall']:
        strip = xyz[start:start + count]
        area = np.cross(strip[1:-1] - strip[:-2], strip[2:] - strip[:-2])
        nondegenerate += int(np.any(area != 0, axis=1).sum())
    return dict(file=path.name, bytes=path.stat().st_size, strips=len(model['mall']),
                stored_vertices=len(xyz), nondegenerate_triangles=nondegenerate,
                textures=len(model['tex']), texture_payload=sum(t[5] for t in model['tex']),
                cex2_mesh_records=len(model['esp']), packed_normal_records=len(model['vd']),
                wheel_pivots=model['pz'][8:12, :3].tolist())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path)
    print(json.dumps([inspect(path) for path in parser.parse_args().files], indent=2))
