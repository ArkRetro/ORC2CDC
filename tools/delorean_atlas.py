"""Hornea seis islas por componente del STL, en el sistema de ejes del motor."""
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
import vq

AXES = ((2, 1, 0), (0, 2, 1), (0, 1, 2))


def coordinates(points, low, high, side, tile):
    u, v, _ = AXES[side // 2]
    xy = (points[:, [u, v]] - low[[u, v]]) / np.maximum(high[[u, v]] - low[[u, v]], 1e-8)
    return 1.5 + np.clip(xy, 0, 1) * (tile - 3)


def uv(points, low, high, side, tile):
    offset = np.array([side % 4, side // 4]) * tile
    return (coordinates(points, low, high, side, tile) + offset) / [tile * 4, tile * 2]


def bake(model, index, vertices, faces, tile):
    low, high = vertices.min(0), vertices.max(0)
    tri = vertices[faces]
    normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-20)
    centers = tri.mean(axis=1)
    # Muestrear normales y profundidad del original antes de reducir. Los seis
    # gráficos se limitan a una pieza para evitar transferir el color entre piezas.
    paint = np.full((len(faces), 3), [158,159,158], dtype=float)
    if index == 0:
        rear = centers[:, 2] > 1.35
        paint[rear & (centers[:, 1] > .73)] = [48,49,49]
        paint[(abs(centers[:,0]) < .16) & (centers[:,1] > 1.12)] = [220,218,210]
    if index in (3,4,21,22):
        radial = np.linalg.norm((centers - (high+low)/2)[:, 1:], axis=1)
        paint[radial > .197] = [49,49,48]
    if index in (9,11,17,12,8):
        paint[:] = [95,95,91] if index in (11,17) else [58,59,57]
    light = np.clip(.68 + .27*normals[:,1] + .09*abs(normals[:,0]), .35, 1)
    atlas = np.full((tile*2,tile*4,4), 255, np.uint8)
    for side in range(6):
        axis = side // 2
        sign = 1 if side % 2 else -1
        xy = coordinates(centers, low, high, side, tile).astype(int)
        at = xy[:,1] * tile + xy[:,0]
        depth = centers[:,axis] * sign
        # Orden estable para empates de profundidad en superficies coplanares.
        order = np.argsort(depth,kind='stable')
        front = np.full(tile*tile,-1,int)
        front[at[order]] = order
        front = front.reshape(tile,tile)
        holes = front < 0
        nearest = distance_transform_edt(holes, return_distances=False, return_indices=True)
        surface = front[tuple(nearest)]
        z = depth[surface]
        cavity = np.clip(1 - np.maximum(gaussian_filter(z,1.3)-z,0)*5, .52, 1)
        rgb = paint[surface] * (light[surface]*cavity)[:,:,None]
        y,x = (side//4)*tile,(side%4)*tile
        atlas[y:y+tile,x:x+tile,:3] = np.clip(rgb,0,255).astype('uint8')
    data,_ = vq.codifica(atlas,1,tiempo=float('inf'))
    return model.textura(('R2',index), tile*4,tile*2,(255 << 16) | 0x101,0,data)
