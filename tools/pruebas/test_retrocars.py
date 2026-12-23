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
    sp = [x for x in rc.COCHES if x.sp is not None]          # (Rev 2.15.45: la vaina, sin hueco en OUTRUN2SP)
    assert h == sorted(x.sp for x in sp)
    assert all(m[x.sp] == x.modelo for x in sp) and m.count(rc.SP_SIN) == 10 - len(sp)
    assert all(struct.unpack_from('<I', b, c + 1120 + 4 * k)[0] == rc.SP_SIN for k in range(10))
    sal = bytearray(b'SAL1') + bytes(4 + 12 * rc.SA_NFILA + 4 * rc.SA_NPRECIO + 4 * 26 + 640)
    cm = 8 + 12 * rc.SA_NFILA + 4 * rc.SA_NPRECIO + 4 * 26
    struct.pack_into('<30i', sal, cm + 240, *range(30)); struct.pack_into('<30i', sal, cm + 512, *range(30))
    b, n = rc.salon(bytes(sal))
    f = struct.unpack_from('<30i', b, cm + 240)
    assert n == 2 * 2 * len(rc.COCHES) - sum(1 for i, x in enumerate(rc.COCHES) for v in (0, 1) if x.origen == i)
    for i, x in enumerate(rc.COCHES): assert f[x.origen] == i and f[x.origen + 15] == i + 15
    # (Rev 2.15.41) COLORES: k_modelo a 0 en los registros sin coche de la tabla (comun/menu.c salta sus filas)
    struct.pack_into('<30i', sal, cm + 392, *range(1, 31))
    b, n = rc.salon(bytes(sal)); km = struct.unpack_from('<30i', b, cm + 392); kf = struct.unpack_from('<30i', b, cm + 512)
    assert all((km[i] == 0) == (kf[i] >= 30) for i in range(30)) and sum(1 for v in kf if v < 30) == 2 * len(rc.COCHES)


def test_huecos_sp():
    sp = sorted(c.sp for c in rc.COCHES if c.sp is not None)
    assert sp == list(range(len(sp)))


def test_reparte():
    import retrocars_graf as rg
    r = rg.reparte({0: 22, 1: 113, 2: 46, 3: 92, 4: 66}, ['ECTO-1', 'PONTIAC FIREBIRD', 'FERRARI'])
    assert r == {'PONTIAC FIREBIRD': 1, 'FERRARI': 3, 'ECTO-1': 4}


def test_tarjeta_fondo():
    import retrocars_graf as rg
    a = np.zeros((10, 12, 4), np.uint8); a[..., :] = (140, 200, 255, 255)
    b = a.copy(); b[3:6, 4:8] = (200, 20, 20, 255); c = a.copy(); c[3:6, 4:8] = (20, 20, 20, 255)
    f = rg._fondo_tarjeta([b, c])
    assert np.abs(f[4, 5].astype(int) - (140, 200, 255, 255)).max() <= 2


def test_empaqueta():
    pos = rc.empaqueta({k: (w, h) for k, (w, h) in enumerate([(256, 83), (256, 83), (128, 83), (282, 29), (6, 6)])}, 512, 256)
    ocup = np.zeros((256, 512), int)
    t = [(256, 83), (256, 83), (128, 83), (282, 29), (6, 6)]
    for k, (x, y) in pos.items(): ocup[y:y + t[k][1], x:x + t[k][0]] += 1
    assert ocup.max() == 1


def test_bloste_a():
    """(Rev 2.15.62) --bloste-a: una sola vez, al final, con el hueco 5 de OUTRUN2SP (SP_BLOSTE) y con ficha y modelo libres; sin la opcion, los de siempre"""
    antes = list(rc.COCHES); assert rc.BLOSTE not in antes
    try:
        rc.activa_bloste(); rc.activa_bloste(); assert rc.COCHES == antes + [rc.BLOSTE]
        rc.comprueba(); b = rc.coches_dat(); assert b[4 + 13] == 4 and b[4 + 9] == 5
        assert rc.BLOSTE.sp == (5 if rc.SP_BLOSTE else None) and rc.BLOSTE.ficha not in [c.ficha for c in antes] and rc.BLOSTE.modelo not in [c.modelo for c in antes]
    finally: rc.COCHES[:] = antes


def test_conv_bloste_atlas():
    """(Rev 2.15.62) el atlas de BLOSTE-A: el rectangulo del logotipo queda liso y la matricula cambia (con un atlas sintetico)"""
    import tempfile, conv_bloste as cb
    from PIL import Image
    a = np.zeros((512, 512, 4), np.uint8); a[...] = (16, 17, 18, 255); a[320:360, 60:200] = (230, 30, 20, 255)   # "logotipo"
    a[290:414, 258:510] = (26, 58, 106, 255); a[308:322, 330:430] = (240, 203, 115, 255)
    with tempfile.TemporaryDirectory() as d:
        r = os.path.join(d, 'Van.png'); Image.fromarray(a).save(r); ch, gr = cb.atlas(r)
    x0, y0, x1, y1 = cb.ATLAS_LOGO
    assert ch.shape == (cb.ATLAS_LADO, cb.ATLAS_LADO, 4) and (gr[y0:y1, x0:x1, :3].reshape(-1, 3).max(0) < 40).all()
    x0, y0, x1, y1 = cb.ATLAS_PLACA_LINEA; assert (gr[y0:y1, x0:x1, 0] > 170).any() and not np.array_equal(gr, a)
