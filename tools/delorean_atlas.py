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


def project(vertices, faces, centers, low, high, side, tile):
    """Rasterizar la superficie de alta a resolución de atlas con z-buffer."""
    xy = coordinates(vertices, low, high, side, tile)
    depth = vertices[:, side // 2] * (1 if side % 2 else -1)
    # Las caras subpíxel rellenan huecos entre muestras de centro de píxel.
    pixel = coordinates(centers, low, high, side, tile).astype(int)
    z = centers[:, side // 2] * (1 if side % 2 else -1)
    order = np.argsort(z, kind='stable')
    front = np.full((tile, tile), -1, int)
    front[pixel[order,1], pixel[order,0]] = order
    buffer = np.where(front >= 0, z[front], -np.inf)
    for start in range(0, len(faces), 32768):
        subset = faces[start:start+32768]
        points = xy[subset]
        lower = np.ceil(points.min(1) - .5).astype(int)
        upper = np.floor(points.max(1) - .5).astype(int)
        size = np.maximum(upper - lower + 1, 0)
        counts = size.prod(axis=1)
        ids = np.repeat(np.arange(len(subset)), counts)
        if not len(ids):
            continue
        within = np.arange(len(ids)) - np.repeat(np.cumsum(counts)-counts, counts)
        col = lower[ids,0] + within % size[ids,0]
        row = lower[ids,1] + within // size[ids,0]
        a, b, c = points.transpose(1,0,2)
        dx, dy = (b-a).T
        ex, ey = (c-a).T
        det = dx*ey-dy*ex
        px, py = col+.5-a[ids,0], row+.5-a[ids,1]
        denom = np.where(abs(det[ids]) > 1e-12, det[ids], np.nan)
        u = (px*ey[ids]-py*ex[ids])/denom
        v = (dx[ids]*py-dy[ids]*px)/denom
        inside = (u >= 0) & (v >= 0) & (u+v <= 1)
        ids, col, row, u, v = (item[inside] for item in (ids,col,row,u,v))
        za, zb, zc = depth[subset[ids]].T
        dist = za + u*(zb-za) + v*(zc-za)
        take = dist > buffer[row,col]
        order = np.flatnonzero(take)
        order = order[np.argsort(dist[order], kind='stable')]
        buffer[row[order],col[order]] = dist[order]
        front[row[order],col[order]] = start + ids[order]
    nearest = distance_transform_edt(front < 0, return_distances=False, return_indices=True)
    return front[tuple(nearest)], buffer[tuple(nearest)]


def bake(model, index, vertices, faces, tile):
    low, high = vertices.min(0), vertices.max(0)
    tri = vertices[faces]
    normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-20)
    centers = tri.mean(axis=1)
    # Muestrear normales y profundidad del original antes de reducir. Los seis
    # gráficos se limitan a una pieza para evitar transferir el color entre piezas.
    paint = np.full((len(faces), 3), [128,130,130], dtype=float)   # acero gris medio (fotos 05 y 10)
    if index == 0:
        x, y, z = centers.T
        ax = abs(x)
        duct = (ax > .18) & (ax < .55) & (y > .79) & (z > 1.51)
        paint[duct] = [41, 43, 45]
        paint[(ax < .18) & (y > .82) & (z > 1.64)] = [65, 66, 64]
        deck = (z > .65) & (y > .79) & (ax < .61) & ~duct
        paint[deck] = [106, 109, 108]
        paint[deck & (normals[:,1] > .77)] = [137, 139, 137]
        paint[(z > 1.82) & (y < .627)] = [49, 50, 50]
        # Cara posterior del conjunto óptico. La cuadrícula se mantiene en la
        # textura para que ambos niveles conserven la segmentación de las fotos.
        lens = (z > 1.84) & (ax > .18) & (ax < .81) & (y > .635) & (y < .782)
        paint[lens] = [155, 34, 30]
        paint[lens & (ax > .69)] = [202, 106, 34]
        paint[lens & (ax < .28)] = [173, 169, 148]
        ribs = ((ax - .18) % .082 < .012) | (abs(y - .706) < .009)
        paint[lens & ribs] = [45, 37, 36]
    if index in (3,4,21,22):
        radial = np.linalg.norm((centers - (high+low)/2)[:, 1:], axis=1)
        paint[radial > .197] = [49,49,48]
    if index in (9,11,17,12,8):
        paint[:] = [95,95,91] if index in (11,17) else [58,59,57]
    light = np.clip(.68 + .27*normals[:,1] + .09*abs(normals[:,0]), .35, 1)
    atlas = np.full((tile*2,tile*4,4), 255, np.uint8)
    for side in range(6):
        front, z = project(vertices, faces, centers, low, high, side, tile)
        cavity = np.clip(1 - np.maximum(gaussian_filter(z,1.3)-z,0)*3, .72, 1)
        rgb = paint[front] * (light[front]*cavity)[:,:,None]
        if index in (0,1) and side < 2:
            xp,yp,zp=centers[front].transpose(2,0,1)
            forward=index==1
            axle=-1.425 if forward else 1.08
            arch=np.hypot(zp-axle,yp-.33)
            flank=(abs(xp)>.70)&(yp<.86)
            shell=flank & (yp>.32)
            # Reflejo amplio del panel. Conservar el contraste de la canaleta
            # y de la moldura lateral debajo de la línea de cintura.
            finish=134+18*np.clip((yp-.5)/.28,-1,1)
            relief=np.clip(z-gaussian_filter(z,3),-.028,.028)*700
            rgb[shell]=(finish+relief)[shell,None]*[.994,1.,1.]
            tubing=flank & (arch>.35)&(arch<.392)&(yp>.34)
            rgb[tubing]*=.58
            trim=flank & (yp>.498)&(yp<.535)&(arch>.39)
            rgb[trim]*=.29
        y,x = (side//4)*tile,(side%4)*tile
        atlas[y:y+tile,x:x+tile,:3] = np.clip(rgb,0,255).astype('uint8')
    data,_ = vq.codifica(atlas,1,tiempo=float('inf'))
    return model.textura(('R2',index), tile*4,tile*2,(255 << 16) | 0x101,0,data)
