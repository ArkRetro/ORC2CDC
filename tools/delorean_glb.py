"""Exportar el ORD7 del prototipo en reposo a GLB para revisión sin emulador."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
from collections import defaultdict
from io import BytesIO
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image

from conv_stl_coche import lee_ord7
from visor_coche_ord7 import textures


def export(source, output):
    car = lee_ord7(source)
    blob = bytearray()
    doc = dict(asset=dict(version="2.0", generator="ORC2CDC"),
               scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[],
               buffers=[], bufferViews=[], accessors=[], images=[], textures=[],
               materials=[], extensionsUsed=["KHR_materials_unlit"])

    def view(data):
        blob.extend(bytes(-len(blob) % 4))
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data)))
        blob.extend(data)
        return len(doc["bufferViews"]) - 1

    def accessor(array, kind, component, bounds=False):
        entry = dict(bufferView=view(array.tobytes()), componentType=component,
                     count=len(array), type=kind)
        if bounds:
            entry.update(min=array.min(0).tolist(), max=array.max(0).tolist())
        doc["accessors"].append(entry)
        return len(doc["accessors"]) - 1

    for rgba in textures(car):
        png = BytesIO()
        Image.fromarray(rgba).save(png, format="PNG")
        doc["textures"].append(dict(source=len(doc["images"])))
        doc["images"].append(dict(bufferView=view(png.getvalue()), mimeType="image/png"))

    groups = defaultdict(list)
    for k, mesh in enumerate(car['mall']):
        first, count, texture, node = mesh[4:]
        vs = car['v'][first:first + count]
        pos = np.column_stack([vs[name] for name in ('x','y','z')])
        uv = np.column_stack([vs[name] for name in ('u','v')])
        color = np.column_stack([(vs['c'] >> shift) & 255 for shift in (16,8,0,24)]) / 255
        rgb = color[:,:3]
        color[:,:3] = np.where(rgb <= .04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
        spec = car['esp'].get(k)
        steel = bool(spec and spec[0] == 2)
        normals = None
        if steel:
            packed = car['vd'][spec[3]:spec[3]+count]
            normals = np.column_stack([(packed >> shift).astype('uint8').view('int8')
                                       for shift in (0,8,16)]) / -127.
            normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-8)
        tri = np.arange(count-2)[:,None] + np.arange(3)
        tri[1::2] = tri[1::2,::-1]
        a,b,c = pos[tri].transpose(1,0,2)
        tri = tri[np.any(np.cross(b-a,c-a) != 0,axis=1)]
        if len(tri):
            if steel:
                a,b,c = pos[tri].transpose(1,0,2)
                inward = (np.cross(b-a,c-a)*normals[tri].sum(1)).sum(1)<0
                tri[inward]=tri[inward,::-1]
            groups[((node>>8)&255,texture,color[:,3].min()<1,steel)].append((pos,uv,color,tri,normals))

    by_piece = defaultdict(list)
    materials = {}
    for (piece, texture, alpha, steel), strips in groups.items():
        key = texture,alpha,steel
        if key not in materials:
            pbr = dict(metallicFactor=0, roughnessFactor=1)
            if steel:
                pbr.update(metallicFactor=.86,roughnessFactor=.34)
            elif texture >= 0:
                pbr["baseColorTexture"] = dict(index=texture)
            materials[key] = len(doc["materials"])
            doc["materials"].append(dict(pbrMetallicRoughness=pbr,doubleSided=True,
                                         alphaMode="BLEND" if alpha else "OPAQUE",
                                         **({"name":"Acero inoxidable satinado"} if steel else {"extensions":{"KHR_materials_unlit":{}}})))
        pos,uv,col,tri,normals = zip(*strips)
        start = np.cumsum([0]+[len(v) for v in pos[:-1]])
        indices = np.concatenate([t+base for t,base in zip(tri,start)]).ravel().astype('<u4')
        attrs = dict(POSITION=accessor(np.vstack(pos).astype('<f4'),'VEC3',5126,True),
                     TEXCOORD_0=accessor(np.vstack(uv).astype('<f4'),'VEC2',5126),
                     COLOR_0=accessor(np.vstack(col).astype('<f4'),'VEC4',5126))
        if steel:
            attrs["NORMAL"]=accessor(np.vstack(normals).astype('<f4'),'VEC3',5126)
        by_piece[piece].append(dict(attributes=attrs, material=materials[key],
                                    indices=accessor(indices,'SCALAR',5125)))
    for piece, primitives in by_piece.items():
        name = {0:'Carrocería',1:'Volante',13:'Habitáculo',4:'Buje DI',5:'Buje DD',6:'Buje TI',7:'Buje TD',8:'Rueda DI',9:'Rueda DD',10:'Rueda TI',11:'Rueda TD'}[piece]
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
        node = dict(mesh=len(doc["meshes"]), name=name)
        if 0 < piece < 12:
            node['translation'] = car['pz'][piece,:3].tolist()
        doc['nodes'].append(node)
        doc['meshes'].append(dict(primitives=primitives, name=name))
    blob.extend(bytes(-len(blob)%4))
    doc["buffers"].append(dict(byteLength=len(blob)))
    header = json.dumps(doc, separators=(',',':')).encode()
    header += b' '*(-len(header)%4)
    output.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(header)+len(blob))
                       +struct.pack('<I4s',len(header),b'JSON')+header
                       +struct.pack('<I4s',len(blob),b'BIN\0')+blob)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    export(args.source,args.output)
