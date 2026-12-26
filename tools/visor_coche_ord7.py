"""Visor ortográfico de diagnóstico de coches ORD7 en reposo."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from conv_stl_coche import lee_ord7
import vq


def textures(model):
    result = []
    for w, h, flags, _, offset, size in model['tex']:
        data = model['blob'][offset:offset + size]
        fmt = flags & 255
        if flags & 0x100:
            count = ((flags >> 16) & 255) + 1
            indices = w * h // 4
            if flags & 0x200:
                prefix = 1 + (indices - 1) // 3
                start = 8 * count + prefix
                data = data[:8 * count] + data[start:start + indices]
            pixels = vq.decodifica(data, w, h, fmt, count)
        else:
            pixels = vq.decodifica16(data[-2*w*h:] if flags & 0x200 else data, w, h, fmt)
        result.append(pixels)
    return result


def como_el_juego(model, images):
    """(Rev 2.15.70) las texturas con los mapas de entorno girados 180 grados: asi los lee la demo (coche_entorno, con la normal hacia
    dentro de CEX2) y este visor no. Los demas coches siguen con el visor de siempre, para que sus fotos no cambien"""
    env = {model['mall'][k][6] for k, e in model['esp'].items() if e[0] == 2}
    return [i[::-1, ::-1] if k in env else i for k, i in enumerate(images)]


def view(model, images, yaw, elevation, width=480, height=260, scale=94, center=(0, .64, 0)):
    color = np.full((height, width, 3), [52, 59, 65], dtype=np.uint8)
    depth = np.full((height, width), -np.inf)
    yaw, elevation = np.radians([yaw, elevation])
    right = np.array([np.cos(yaw), 0, -np.sin(yaw)])
    eye = np.array([np.sin(yaw)*np.cos(elevation), np.sin(elevation),
                    np.cos(yaw)*np.cos(elevation)])
    up = np.cross(eye, right)
    vs = model['v']
    for k, record in enumerate(model['mall']):
        first, count, texture, node = record[4:]
        piece = (node >> 8) & 255
        if count < 3:
            continue
        if model['grp'].get(k, 0) in (2, 3, 4, 6, 8):
            continue
        if texture >= 0 and model['tex'][texture][2] & 0x400:   # (las aditivas: luces que se encienden en el juego)
            continue
        chunk = vs[first:first + count]
        points = np.column_stack([chunk[c] for c in ('x','y','z')])
        if 0 < piece < 12:
            points += model['pz'][piece, :3]
        points -= center
        xy = np.column_stack([width/2 + points @ right * scale, height/2 - points @ up * scale])
        z = points @ eye
        uv = np.column_stack([chunk['u'], chunk['v']])
        argb = chunk['c']
        rgba = np.column_stack([(argb >> shift) & 255 for shift in (16,8,0,24)])
        spec = model['esp'].get(k)
        paint = None
        if spec and spec[0] == 2:
            packed = model['vd'][spec[3]:spec[3]+count]
            normals = np.column_stack([(packed >> shift).astype('uint8').view('int8') for shift in (0,8,16)]) / -127.
            uv = np.column_stack([.5 + .5*(normals @ right), .5 - .5*(normals @ up)])
            if (spec[1] >= 0 and len(model['col']) > spec[1]) or (spec[1] < 0 and spec[2] & 0xffffff and (argb >> 24).min() == 255):
                # Pintura de la ranura (color 1) por la luz del vértice más el reflejo (aproximación de luz_aplica).
                # (Ecto-1) Sin ranura y opaca (cromo, rojo de las aletas): su color fijo.
                light = ((packed >> 24) & 255) / 255.
                c = int(model['col'][spec[1]][0]) if spec[1] >= 0 else int(spec[2])
                paint = np.array([(c >> 16) & 255, (c >> 8) & 255, c & 255], float)[None, :] * light[:, None] * .85
                rgba = rgba.astype(float); rgba[:, :3] *= .55 * light[:, None]
        for j in range(count - 2):
            tri = slice(j, j+3)
            a,b,c = xy[tri]
            lo = np.maximum(0, np.floor(xy[tri].min(0)).astype(int))
            hi = np.minimum([width-1,height-1], np.ceil(xy[tri].max(0)).astype(int))
            if np.any(hi < lo):
                continue
            v, w = b-a, c-a
            det = v[0]*w[1] - v[1]*w[0]
            if abs(det) < 1e-5:
                continue
            sx = slice(lo[0],hi[0]+1)
            sy = slice(lo[1],hi[1]+1)
            y,x = np.mgrid[sy,sx]
            dx,dy = x+.5-a[0], y+.5-a[1]
            t = (dx*w[1]-dy*w[0])/det
            u = (v[0]*dy-v[1]*dx)/det
            weights = np.stack([1-t-u,t,u],axis=-1)
            dst = weights @ z[tri]
            mask = (weights.min(axis=-1)>=0) & (dst>=depth[sy,sx])
            if not mask.any():
                continue
            pixel = weights[mask] @ rgba[tri]
            if texture >= 0:
                tex = images[texture]
                st = (weights[mask] @ uv[tri]) % 1
                pixel *= tex[np.minimum((st[:,1]*tex.shape[0]).astype(int),tex.shape[0]-1),np.minimum((st[:,0]*tex.shape[1]).astype(int),tex.shape[1]-1)]/255.
            if paint is not None:
                pixel[:, :3] = np.minimum(pixel[:, :3] + weights[mask] @ paint[tri], 255)
            alpha = pixel[:,3:4]/255.
            color[sy,sx][mask] = alpha*pixel[:,:3]+(1-alpha)*color[sy,sx][mask]
            depth[sy,sx][mask] = np.where(alpha[:,0]>=.99,dst[mask],depth[sy,sx][mask])
    return Image.fromarray(color)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    model = lee_ord7(args.model)
    images = textures(model)
    angles = [('Frontal',180,0),('Trasera',0,0),('Perfil',90,0),('Perfil opuesto',-90,0),
              ('Tres cuartos frontal',140,15),('Tres cuartos trasero',35,15),('Superior',90,90)]
    sheet = Image.new('RGB',(960,1136),'#343b41')
    draw = ImageDraw.Draw(sheet)
    for i,(name,yaw,pitch) in enumerate(angles):
        x,y = i%2*480,i//2*284
        sheet.paste(view(model,images,yaw,pitch),(x,y+20))
        draw.text((x+10,y+5),name, fill='white')
    sheet.save(args.output)


if __name__ == '__main__':
    main()
