"""tools/retrocars.py: la tabla unica de coches de RetroCars (Rev 2.15.40) y lo que sale de ella sin datos del disco."""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
import retrocars as rc


def test_tabla():
    assert rc.comprueba()
    assert [c.ficha for c in rc.COCHES][0] == rc.FICHA_PRESENTACION == 12


def test_coches_dat():
    b = rc.coches_dat()
    assert b[:4] == b'CCH1' and len(b) == 4 + rc.N_FICHAS
    con = {c.ficha: c.modelo for c in rc.COCHES}
    assert all(b[4 + k] == con.get(k, 0xFF) for k in range(rc.N_FICHAS))


def test_spfe_y_salon():
    # FSP1 y SAL1 sinteticos con el tamano de lo que se toca
    o = 16
    fsp = bytearray(o) + b'FSP1' + bytes(564 * 12 + 40 + 256 + 384 + 400 + 640 + 40 + 40 + 40 + 16)
    c = o + 4 + 564 * 12 + 40 + 256 + 384
    for k in range(10): struct.pack_into('<I', fsp, c + 40 * k, k); struct.pack_into('<I', fsp, c + 1120 + 4 * k, k + 1)
    b, h = rc.spfe(bytes(fsp))
    m = [struct.unpack_from('<I', b, c + 40 * k)[0] for k in range(10)]
    assert h == sorted(x.sp for x in rc.COCHES)
    assert all(m[x.sp] == x.modelo for x in rc.COCHES) and m.count(rc.SP_SIN) == 10 - len(rc.COCHES)
    assert all(struct.unpack_from('<I', b, c + 1120 + 4 * k)[0] == rc.SP_SIN for k in range(10))
    sal = bytearray(b'SAL1') + bytes(4 + 12 * rc.SA_NFILA + 4 * rc.SA_NPRECIO + 4 * 26 + 640)
    cm = 8 + 12 * rc.SA_NFILA + 4 * rc.SA_NPRECIO + 4 * 26
    struct.pack_into('<30i', sal, cm + 240, *range(30)); struct.pack_into('<30i', sal, cm + 512, *range(30))
    b, n = rc.salon(bytes(sal))
    f = struct.unpack_from('<30i', b, cm + 240)
    assert n == 2 * 2 * len(rc.COCHES) - sum(1 for i, x in enumerate(rc.COCHES) for v in (0, 1) if x.origen == i)
    for i, x in enumerate(rc.COCHES): assert f[x.origen] == i and f[x.origen + 15] == i + 15


def test_empaqueta():
    pos = rc.empaqueta({k: (w, h) for k, (w, h) in enumerate([(256, 83), (256, 83), (128, 83), (282, 29), (6, 6)])}, 512, 256)
    ocup = np.zeros((256, 512), int)
    t = [(256, 83), (256, 83), (128, 83), (282, 29), (6, 6)]
    for k, (x, y) in pos.items(): ocup[y:y + t[k][1], x:x + t[k][0]] += 1
    assert ocup.max() == 1
