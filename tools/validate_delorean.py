#!/usr/bin/env python3
"""Read-only preflight for the static DeLorean ORD7 prototype.
No game data is distributed. Structural checks are not rendering tests.
"""
import argparse
import json
import math
import struct
from pathlib import Path


def inspect(path):
    d = Path(path).read_bytes()
    def require(ok, message):
        if not ok:
            raise ValueError(f"{path}: {message}")
    require(len(d) >= 56 and d[:4] == b"ORD7", "invalid ORD7 header")
    h = struct.unpack_from("<13I", d, 4)
    nm, nv, nr, pr, nt = h[:5]
    require(pr == 1, "expected CEX2 vehicle")
    require(list(h[5:10]) == sorted(h[5:10]) and h[9] <= nm,
            "invalid render list boundaries")
    mo = 56 + nt * 24
    vo = mo + nm * 32
    eo = vo + nv * 24
    end = eo + nr * 4
    blob = (end + h[10]*32 + h[11]*64 + 31) & ~31
    require(blob <= len(d) and end-eo >= 24 and d[eo:eo+4] == b"CEX2",
            "truncated data or missing CEX2")
    fixed_block_bytes = blob + ((4 * nv + 31) & ~31)
    require(fixed_block_bytes <= 496 * 1024,
            f"model needs {fixed_block_bytes} bytes in the 496 KiB fixed vehicle block")
    for k in range(nt):
        w, ht, fmt, li, off, size = struct.unpack_from("<6I", d, 56+24*k)
        require(w > 0 and ht > 0 and off+size <= len(d)-blob,
                f"invalid texture {k}")
    pieces = {}
    for k in range(nm):
        x,y,z,r,first,n,tex,node = struct.unpack_from("<4f2Iii",d,mo+32*k)
        require(all(math.isfinite(v) for v in (x,y,z,r)) and r >= 0,
                f"invalid bounds in mesh {k}")
        require(n >= 3 and first+n <= nv and -1 <= tex < nt,
                f"invalid mesh range {k}")
        p = (node >> 8) & 255
        pieces[p] = pieces.get(p,0) + n-2
    for k in range(nv):
        require(all(math.isfinite(v) for v in struct.unpack_from("<5f",d,vo+k*24)),
                f"nonfinite vertex {k}")
    _,nc,ns,nd,ng = struct.unpack_from("<5I",d,eo+4)
    p = eo+24+32*nc+20*ns+4*nd+8*ng
    require(p+8 <= end,"truncated CEX2 tables")
    if d[p:p+4] == b"SVL1":
        count, = struct.unpack_from("<I",d,p+4)
        p += 8
        for _ in range(count):
            require(p+8 <= end,"truncated shadow header")
            a,b = struct.unpack_from("<2I",d,p)
            p += 8+12*a+12*b
            require(p <= end,"truncated shadow hull")
    require(p+276 <= end and d[p:p+4] == b"ANI1","missing ANI1 pivots")
    pivots = {}
    for k in range(8,12):
        xyz = struct.unpack_from("<3f",d,p+36+20*k)
        require(all(math.isfinite(v) for v in xyz),f"invalid wheel pivot {k}")
        require(pieces.get(k,0)>0,f"missing wheel mesh {k}")
        pivots[k] = xyz
    require(len(set(pivots.values()))==4,"wheel pivots overlap")
    return dict(file=str(path),bytes=len(d),meshes=nm,vertices=nv,
                strip_triangle_upper_bound=sum(pieces.values()),
                piece_triangles=pieces,wheel_pivots=pivots,
                texture_bytes=len(d)-blob,fixed_block_bytes=fixed_block_bytes,
                validation="structure and fixed block")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps([inspect(p) for p in args.models],indent=2))


if __name__ == "__main__":
    main()
