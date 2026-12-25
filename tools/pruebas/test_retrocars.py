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
    x0, y0, x1, y1 = cb.ATLAS_PLACA_NOMBRE; z = gr[y0:y1, x0:x1, 0] > 170     # (Rev 2.15.64) el nombre nuevo, sin salirse
    assert z.any() and not (z[0].any() or z[-1].any() or z[:, 0].any() or z[:, -1].any())


def test_nombre_bloste():
    """(Rev 2.15.64) BlosTeam-A, con sus minusculas, en la tabla, la matricula y los rotulos (rotulo() no lo pasa a mayusculas)"""
    import conv_bloste as cb, retrocars_graf as rg
    assert rc.NOMBRE_BLOSTE == 'BlosTeam-A' == cb.NOMBRE_PLACA and rc.NOMBRE_BLOSTE in rg.TAL_CUAL
    assert rc.BLOSTE.nombre == rc.BLOSTE.lista == rc.BLOSTE.logo == rc.NOMBRE_BLOSTE


def test_blost_movil():
    """(Rev 2.15.69) --blost-movil: detras de BlosTeam-A, una vez, ficha 14, modelo y hueco de OUTRUN2SP libres; en la lista del menu, en mayusculas (su fuente no tiene la v)"""
    antes = list(rc.COCHES)
    try:
        rc.activa_movil(); rc.activa_movil(); assert rc.COCHES == antes + [rc.BLOSTE, rc.MOVIL]
        m, o = rc.MOVIL, antes + [rc.BLOSTE]
        assert m.ficha == 14 and m.ficha not in [c.ficha for c in o] and m.modelo not in [c.modelo for c in o] and m.sp not in [c.sp for c in o]
        assert m.lista == 'BLOST-MOVIL' and m.nombre == 'Blost-movil' and 'CC BY 4.0' in rc.LINEA[14]
    finally: rc.COCHES[:] = antes


def test_movil_sonido():
    """(Rev 2.15.69) los sonidos de Blost-movil: repetibles, sin continua, los bucles sin salto y el rugido mas fuerte que el motor"""
    import numpy as np, movil_sonido as ms
    a, b = ms.muestras(), ms.muestras(); assert len(a) == 6 and all((x == y).all() for x, y in zip(a, b))
    for k in (1, 4, 5):
        x = a[k]; d = np.abs(np.diff(x)); assert abs(x[0] - x[-1]) <= d.max() and abs(x.mean()) < 0.01
    r = a[2]; assert 2.0 < len(r) / ms.HZ < 3.2 and abs(r.mean()) < 0.01 and abs(r[-1]) < 0.01
    f = np.fft.rfftfreq(len(r), 1 / ms.HZ); e = np.abs(np.fft.rfft(r)) ** 2; assert e[f < 300].sum() > 0.4 * e.sum()       # (grave)


def test_movil_piezas():
    """(Rev 2.15.69) la limpieza de la chapa: el reves no cuenta como visto y los montantes tras el cristal quedan con la normal hacia arriba"""
    import numpy as np, conv_movil as cm, conv_bloste as cb
    q = np.array([[-1, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1.0]]); F = np.array([[0, 2, 1], [0, 3, 2]])           # (de cara hacia arriba)
    T = np.concatenate([q[F], (q + (0, -.5, 0))[F][:, ::-1]]); v = cm.visibles(T); assert v[:2].all()
    y0 = q @ cb.EJES_GLB; pr = dict(mat='Gloss_Black_Graphite', P=y0, N=np.tile([0, 1.0, 0], (4, 1)) @ cb.EJES_GLB, uv=np.zeros((4, 2)), F=F)
    assert np.allclose(cm.alto_en([pr], [0.2, -0.3], 0.1), 0)


def test_movil_chapa_y_cabina():
    """(Rev 2.15.70) alisar no mueve la chapa y deja normales unitarias; el mapa de reflejos, claro donde el juego lee lo que mira arriba; el
    velocimetro dentro del frente y bajo el arco, y las regiones del atlas sin pisarse"""
    import numpy as np, conv_movil as cm, movil_cabina as mc
    x, z = np.meshgrid(np.arange(5.), np.arange(5.)); P = np.column_stack([x.ravel(), .05 * np.sin(7 * x.ravel()), z.ravel()]); F = np.array([t for i in range(4) for j in range(4) for t in ((5 * i + j, 5 * i + j + 5, 5 * i + j + 1), (5 * i + j + 1, 5 * i + j + 5, 5 * i + j + 6))])
    q, = cm.alisa([dict(mat='Gloss_Black_Graphite', P=P, N=P * 0, uv=P[:, :2], F=F)])
    assert np.allclose(q['P'][q['F']], P[F]) and np.allclose(np.linalg.norm(q['N'], axis=1), 1) and (q['N'][:, 1] > .98).all()
    e = cm.reflejos()[..., :3].astype(int).sum(2); assert e[96:].mean() > 2 * e[:32].mean()
    (x, y), r = mc.VELO, mc.DIAL_R / mc.ESC; ax, ay = np.array(mc.ARCO).T
    assert all(mc.CY0 < y + r * np.sin(t) < np.interp(x + r * np.cos(t), ax, ay) for t in np.linspace(0, 6.3, 40))
    m = np.zeros((mc.N, mc.N), int)
    for a, b, c, d in mc.R.values(): m[b:d, a:c] += 1
    assert m.max() == 1
    a, b, d = np.array(mc.MARCO).T                           # (Rev 2.15.71) el arco del techo: de borde a borde del cuadro (focal 340) y solo arriba
    assert (np.diff(b) > 0).all() and a.max() > 320 / 340 and .25 < b.max() < 240 / 340 and (b[a < .94] > .1).all() and a[-1] == 0 and (d > .3).all()   # (2.15.72: sin montantes)


def test_freno_bloste():
    """(Rev 2.15.64) las luces de freno: solo sobre las lentes rojas que miran hacia atras, en su plano, por fuera y con su tamano"""
    import conv_bloste as cb, conv_stl_coche as csc
    P, N, uv, F = [], [], [], []
    def lente(c, u, v, n, px):                               # (en los ejes del juego; el GLB, con la inversa)
        k = len(P)
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            P.append(cb.EJES_GLB.T @ (np.array(c) + a * np.array(u) + b * np.array(v))); N.append(cb.EJES_GLB.T @ np.array(n)); uv.append((px[0] / 512, px[1] / 512))
        F.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
    rojo, blanco = (320, 460), (60, 460)
    for s in (-1, 1):
        n = np.array([s * 0.34, 0, 0.94]); n /= np.linalg.norm(n); u = np.cross((0, 1, 0), n) * 0.063
        lente((s * 0.787, 0.84, 2.469), u, (0, 0.082, 0), n, rojo); lente((s * 0.787, 0.69, 2.469), u, (0, 0.04, 0), n, blanco)
        lente((s * 0.97, 0.69, 2.28), (0.02, 0, -0.04 * s), (0, 0.035, 0), (s * 0.89, 0, 0.45), rojo)   # (la del costado: no es de freno)
    cuerpo = dict(prims=[dict(mat='Van', P=np.array(P), N=np.array(N), uv=np.array(uv), F=np.array(F))])
    L = cb.lentes_freno(cuerpo); assert len(L) == 2
    for (c, u, v, n), s in zip(L, (-1, 1)):
        assert np.allclose(c, (s * 0.787, 0.84, 2.469), atol=1e-6) and abs(np.linalg.norm(u) - 0.063) < 1e-6 and abs(np.linalg.norm(v) - 0.082) < 1e-6
    Sa = csc.Sal(); cb.pon_freno(Sa, cuerpo); assert len(Sa.mallas) == 6 and all(m['grupo'] == csc.G_FRENO for m in Sa.mallas)
    for m in Sa.mallas:
        assert abs(m['v']['y'].mean() - 0.84) < 1e-4 and np.ptp(m['v']['y']) <= 2 * 0.082 * 1.3 + 1e-4 and 2.47 < m['v']['z'].mean() < 2.49


def test_temas_retrocars():
    """(Rev 2.15.64) la tarjeta 19 (--sitio 18) y comun/musica.h dicen lo mismo: tema, pistas y marca"""
    import re, menu_tema as mt
    h = (open(os.path.join(os.path.dirname(rc.__file__), '..', 'comun', 'musica.h'), encoding='utf-8').read())
    d = {k: int(v.rstrip('u'), 0) for k, v in re.findall(r'#define (MUSICA_\w+) (0x[0-9A-Fa-f]+u?|\d+)\b', h)}
    antes = dict(vars(mt))
    try:
        for sitio, t, m in ((17, 'EXTRA5', 'MUSICA_MARCA_RC'), (18, 'EXTRA6', 'MUSICA_MARCA_RC2'), (19, 'EXTRA7', 'MUSICA_MARCA_RC3')):
            mt.configura(sitio)
            assert (16 + mt.TEMA, mt.PISTA, mt.PISTA_AVANCE, mt.MARCA) == (d['MUSICA_TEMA_' + t], d['MUSICA_PISTA_' + t], d['MUSICA_AVANCE_' + t], d[m])
    finally: vars(mt).update(antes)
def test_blostkira():
    """(Rev 2.15.79) --blostkira: detras de Blost-movil, una vez, con ficha, modelo y hueco de OUTRUN2SP libres, y dos colores (con casco y sin el)"""
    antes = list(rc.COCHES)
    try:
        rc.activa_moto(); rc.activa_moto(); assert rc.COCHES == antes + [rc.BLOSTE, rc.MOVIL, rc.MOTO]
        m, o = rc.MOTO, antes + [rc.BLOSTE, rc.MOVIL]
        assert m.ficha == 8 and m.ficha not in [c.ficha for c in o] and m.modelo not in [c.modelo for c in o] and m.modelo != 9
        assert sorted(c.sp for c in rc.COCHES) == list(range(8)) and not m.fijo and m.ficha in rc.DOS_COLORES and m.nombre == 'BlostKira Bike'
        assert rc.coches_dat()[4 + 8] == m.modelo
    finally: rc.COCHES[:] = antes


def test_moto_sonido():
    """(Rev 2.15.79) los sonidos de BlostKira Bike: repetibles, sin continua, los bucles sin salto y mas agudos que los del Blost-movil"""
    import numpy as np, moto_sonido as ms, movil_sonido as mv
    a, b = ms.muestras(), ms.muestras(); assert len(a) == 6 and all((x == y).all() for x, y in zip(a, b))
    for k in (1, 4, 5): x = a[k]; assert abs(x[0] - x[-1]) <= np.abs(np.diff(x)).max() and abs(x.mean()) < 0.03
    def graves(x): f = np.fft.rfftfreq(len(x), 1 / ms.HZ); e = np.abs(np.fft.rfft(x)) ** 2; return e[f < 200].sum() / e.sum()
    assert graves(a[2]) < .5 * graves(mv.muestras()[2])
    t = ms.turbo(); assert abs(t[-1]) < .01 and 2 < len(t) / ms.HZ < 3


def test_moto_tiras():
    """(Rev 2.15.79) reteje: los mismos triangulos, con el color y la luz de cada uno, en menos vertices"""
    import numpy as np, conv_moto as cm
    r = np.random.default_rng(3); L = []
    for i in range(6):
        x = np.arange(9) // 2 + 0.; P = np.column_stack([x, np.arange(9) % 2 + i, np.sin(x + i)])
        for a in range(0, 8, 2):
            if a + 4 <= 9: L.append(dict(lista=0, tex=0, nodo=0, grupo=0, P=P[a:a + 4], w=np.zeros((4, 2), np.uint8), pose=np.zeros((4, 3), np.int8), pier=np.zeros((4, 3), np.int8), uv=np.zeros((4, 2)), col=r.integers(0, 5, 4).astype(np.uint8), cls=r.integers(0, 5, 4).astype(np.uint8)))
    def tri(Q): return sorted((tuple(sorted(tuple(np.round(p, 4)) for p in q['P'][i - 2:i + 1])), int(q['col'][i]), int(q['cls'][i])) for q in Q for i in range(2, len(q['P'])) if np.linalg.norm(np.cross(q['P'][i - 1] - q['P'][i - 2], q['P'][i] - q['P'][i - 2])) > 1e-9)
    S = cm.reteje(L, 0); assert tri(S) == tri(L) and sum(len(q['P']) for q in S) < .8 * sum(len(q['P']) for q in L)


def test_moto_pose_meta():
    """(Rev 2.15.79) la pose de la meta, la del render del autor: la bota izquierda plana en el suelo y lejos de la moto, las manos en los punos, la
    derecha en su estribo, la cara hacia la camara; y los numeros de demo/main.c, los de la herramienta"""
    import re, numpy as np, conv_moto as cm
    c, s, t = np.cos(cm.TUMBA_META), np.sin(cm.TUMBA_META), cm.TUMBA_META / .7854
    def mundo(q): return np.array([q[0] * c - q[1] * s, q[0] * s + q[1] * c + .09 * t * t, q[2]])     # (tumbada hacia la izquierda)
    assert np.allclose(mundo(cm.a_la_moto((-.855, .082, -.164))), (-.855, .082, -.164))
    P = np.array([[-.285, .715, -.14], [.285, .715, -.14], [.24, .20, -.47], [-.232, .215, -.385]]); D = cm.pose_meta(P) * cm.POSE_MAX / 127
    assert np.abs(D[:3]).max() < .04 and np.allclose(mundo(P[3] + D[3]), (-.855, .082, -.164), atol=.05)
    pos, R = cm.cabeza_meta(); v = R @ [0, 0, -1]; v = np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]]); assert v[0] < -.9     # (el morro del casco, a la izquierda: a la camara)
    m = open(os.path.join(os.path.dirname(cm.__file__), '..', 'demo', 'main.c'), encoding='utf-8').read()
    assert float(re.search(r'#define MOTO_META_TUMBA ([\d.]+)f', m).group(1)) == cm.TUMBA_META and '(%.1ff / 127.0f)' % cm.POSE_MAX in m
    for x in (abs(pos[0]), pos[1], abs(pos[2])): assert '%.4ff * fi' % x in m
    assert np.allclose(cm._rot('z', 33), [[np.cos(.576), np.sin(.576), 0], [-np.sin(.576), np.cos(.576), 0], [0, 0, 1]], atol=1e-3)


def test_moto_pierna():
    """(Rev 2.15.80) la pierna fuera en los derrapes: la rodilla doblada y hacia fuera, la bota en el suelo, los huesos sin estirar, cada lado el espejo
    del otro, y el torso, los brazos y la moto quietos; y los numeros de demo/main.c, los de la herramienta"""
    import re, numpy as np, conv_moto as cm
    B = cm.pierna_fuera()[:4]; L = lambda q: [np.linalg.norm(np.subtract(q[k + 1], q[k])) for k in range(3)]; assert np.allclose(L(B), L(cm.PIERNA), atol=.02)
    u, v = B[1] - B[0], B[2] - B[1]; assert 40 < np.degrees(np.arccos(u @ v / np.linalg.norm(u) / np.linalg.norm(v))) < 110
    g = cm.TUMBA_PIERNA; c, s = np.cos(g), np.sin(g); alto = lambda q: q[0] * s + q[1] * c + .09 * (g / .7854) ** 2; assert alto(B[1]) > .3 and .07 < alto(B[2]) < .12
    P = np.array([[-.232, .215, -.385], [.232, .215, -.385], [0, .7, .2], [-.285, .715, -.14], [.285, .715, -.14]]); D = cm.pose_pierna(P) * cm.PIERNA_MAX / 127
    assert np.allclose(P[0] + D[0], B[2], atol=.05) and np.allclose(D[0] * [-1, 1, 1], D[1], atol=.01) and np.abs(D[2:]).max() < .02
    m = open(os.path.join(os.path.dirname(cm.__file__), '..', 'demo', 'main.c'), encoding='utf-8').read(); n = lambda k: float(re.search(r'#define MOTO_PIE_%s ([\d.]+)f' % k, m).group(1))
    assert n('X0') == cm.PIERNA[2][0] and abs(n('X1') + B[2][0]) < .001 and abs(n('Y1') - B[2][1]) < .001 and '(%.1ff / 127.0f)' % cm.PIERNA_MAX in m


def test_salon_moto():
    """(Rev 2.15.79) la moto en el Salon ocupa un registro sin coche, no toca los demas y no se pone dos veces"""
    import struct, retrocars_graf as rg
    m = open(os.path.join(os.path.dirname(rg.__file__), '..', 'comun', 'menu.c'), encoding='utf-8').read(); assert 'b == 0x%x) return 1;' % rg.SAL_LIBRE in m
    x = bytearray(b'SAL1' + bytes(5084 - 4)); cm = 8 + 12 * 259 + 4 * 0xd1 + 4 * 26
    for k, f in ((0, lambda i: i), (2, lambda i: 30 + i)): struct.pack_into('<30i', x, cm + 120 * k, *map(f, range(30)))
    a = bytes(x); coche = type('C', (), dict(modelo=2, nombre='BlostKira Bike', lista='BLOSTKIRA'))
    class B:
        D = type('D', (), dict(tex=[(512, 256, 0x302, 0, b'')] * 7, spr=[]))
        def extra(s): return a
        def pon_extra(s, y): raise AssertionError('no debia escribir')
    class Dm:
        def fuente(s): return None
    import menu_musica; g = menu_musica.glifos; menu_musica.glifos = lambda *k: None
    try: assert not rg.salon_moto(B(), coche, 7, Dm(), log=lambda *k: None)        # (sin sus sprites, nada)
    finally: menu_musica.glifos = g
    r = rg.SALON_MOTO; struct.pack_into('<i', x, cm + 4 * r, 2); struct.pack_into('<i', x, cm + 240 + 4 * r, 7); a = bytes(x)
    assert rg.salon_moto(B(), coche, 7, Dm(), log=lambda *k: None)                  # (ya puesta: igual)
    struct.pack_into('<i', x, cm + 240 + 4 * r, 3); a = bytes(x); assert not rg.salon_moto(B(), coche, 7, Dm(), log=lambda *k: None)   # (de otro coche: no)


def test_silencios(tmp_path):
    """(Rev 2.15.79) solo se cortan trozos enteros de silencio del final, nunca lo que suena, y la segunda pasada no quita nada"""
    import numpy as np, musica_frec as mf
    s = np.random.default_rng(1).integers(1, 255, 41 * mf.BLOQUE).astype(np.uint8); z = np.tile(np.array([0, 0, 0x88, 0], np.uint8), 3 * mf.BLOQUE // 4)
    for n, x in (('MUS1.ADP', np.concatenate([s, z])), ('MUS2.ADP', s), ('MUS70.ADP', np.concatenate([s, z]))): (tmp_path / n).write_bytes(x.tobytes())
    assert mf.silencios(str(tmp_path), lambda t: None) == 2 * mf.BLOQUE >> 10 and mf.silencios(str(tmp_path), lambda t: None) == 0
    assert (tmp_path / 'MUS1.ADP').read_bytes()[:len(s)] == s.tobytes() and (tmp_path / 'MUS2.ADP').stat().st_size == len(s) and (tmp_path / 'MUS70.ADP').stat().st_size == len(s) + len(z)
