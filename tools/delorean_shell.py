"""Rehacer la superficie exterior de las piezas de impresión en una rejilla métrica."""
import numpy as np
from scipy.ndimage import binary_fill_holes, gaussian_filter


def shell(vertices, faces, spacing=.014):
    origin = vertices.min(0) - 3.17 * spacing
    grid = (vertices-origin)/spacing
    shape = np.ceil(grid.max(0)).astype(int) + 4
    crossings = np.zeros(shape, np.int16)
    # Intersecciones dirigidas de cada recta vertical con las caras originales.
    # El número de vueltas conserva los huecos abiertos y une paredes solapadas.
    for start in range(0,len(faces),32768):
        tri = grid[faces[start:start+32768]]
        projected = tri[:,:,[0,2]]
        lo = np.ceil(projected.min(1)).astype(int)
        size = np.maximum(0,np.floor(projected.max(1)).astype(int)-lo+1)
        count = size.prod(1)
        ids = np.repeat(np.arange(len(tri)),count)
        if not len(ids):
            continue
        rel = np.arange(len(ids))-np.repeat(np.cumsum(count)-count,count)
        x = lo[ids,0]+rel%size[ids,0]
        z = lo[ids,1]+rel//size[ids,0]
        a,b,c = projected.transpose(1,0,2)
        dx,dz=(b-a).T
        ex,ez=(c-a).T
        det=(dx*ez-dz*ex)[ids]
        den=np.where(abs(det)>1e-10,det,np.nan)
        px,pz=x-a[ids,0],z-a[ids,1]
        u=(px*ez[ids]-pz*ex[ids])/den
        v=(dx[ids]*pz-dz[ids]*px)/den
        hit=(u>=0)&(v>=0)&(u+v<=1)
        y0,y1,y2=tri[ids[hit],:,1].T
        y=np.ceil(y0+u[hit]*(y1-y0)+v[hit]*(y2-y0)).astype(int)
        np.add.at(crossings,(x[hit],y,z[hit]),np.sign(det[hit]).astype(np.int16))
    solid = np.cumsum(crossings,axis=1)!=0
    solid[:,-3:,:]=False
    field=gaussian_filter(binary_fill_holes(solid).astype(np.float32),.82)
    inside=field>=.5
    # Surface nets: un vértice medio por celda atravesada por la isosuperficie.
    base=np.array(field.shape)-1
    total=np.zeros((*base,3),np.float32)
    count=np.zeros(base,np.int8)
    for axis in range(3):
        others=[i for i in range(3) if i!=axis]
        for j,k in ((0,0),(0,1),(1,0),(1,1)):
            off=np.zeros(3,int)
            off[others]=j,k
            end=off.copy()
            end[axis]+=1
            a=field[tuple(slice(i,i+n) for i,n in zip(off,base))]
            b=field[tuple(slice(i,i+n) for i,n in zip(end,base))]
            hit=(a>=.5)!=(b>=.5)
            count[hit]+=1
            total[hit]+=off
            total[...,axis][hit]+=(.5-a[hit])/(b[hit]-a[hit])
    active=count>0
    points=(np.column_stack(np.where(active))+total[active]/count[active,None])*spacing+origin
    index=np.full(base,-1,np.int32)
    index[active]=np.arange(len(points))
    triangles=[]
    for axis in range(3):
        start=np.take(inside,np.arange(base[axis]),axis=axis)
        stop=np.take(inside,np.arange(1,base[axis]+1),axis=axis)
        edges=np.column_stack(np.where(start!=stop))
        a,b=(axis+1)%3,(axis+2)%3
        offsets=np.zeros((4,3),int)
        offsets[1:3,a]=-1
        offsets[2:,b]=-1
        corners=edges[:,None,:]+offsets
        quad=index[tuple(corners.transpose(2,0,1))]
        flip=~inside[tuple(edges.T)]
        quad[flip]=quad[flip,::-1]
        triangles.extend((quad[:,[0,1,2]],quad[:,[0,2,3]]))
    return points,np.concatenate(triangles)
