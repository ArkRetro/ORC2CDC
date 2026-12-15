#!/usr/bin/env python3
"""pvs_original.py tu.iso datos/ salida/ n [n...] [--rmin R] [--ventana W]: SEGnn.DAT (suelto) y VISO.DAT en salida/.
En la PVS que ya trae una etapa (tools/pvs.py,
por mallas y secciones de 2 puntos de la ruta) los nodos grandes (radio >= R m, 200 por defecto) solo se ven en las
secciones en las que los dibuja el original: la mascara de nodos de su seccion (cs_CS_<zona>_bin del segmento, la
misma que tools/conv_viso.py: 0x1112f8 aplica las listas 0..s y cada par ESCRIBE un byte de la mascara), con W
secciones (2 por defecto, 16 m) de margen a cada lado. Rev 3.9.11 (docs/PARIDAD.md, "EAST: losas de cesped y roca
sobre la carretera").

Por que: la demo dibuja dentro de la etapa todo lo que su PVS deja ver; el original, solo los nodos de la mascara de la
seccion del coche. Los fondos de la etapa son mallas bastas de cientos de metros (EAST, SEG33: el nodo 168, 271
vertices en 1,7 km, una ladera con la cesped de la textura 18) pensadas para verse de lejos; el original las quita al
acercarse (el 168, desde la seccion 197 de 665) y la demo las seguia dibujando: sus triangulos de 100-200 m cruzaban
por encima de la carretera (una losa de cesped plana sobre el coche en 0'56"-1'01" de EAST, con el cielo debajo).
Ademas VISO.DAT (tools/conv_viso.py: lo que dibuja la etapa con la camara antes de su seccion 0 o pasada la ultima, en la
union y en la escena de la META) de esas etapas, rehecho con los nodos del ORD7 de ahora: el que trae la entrega se hizo
antes del aligerado, que quita nodos, y sus bits ya no caen en su nodo (SEG33: en la ultima seccion 539 nodos puestos,
los pequenos a 1,2 km de mediana del final; con los nodos de ahora 101, a 250 m); desde la union y en la META de EAST se
veia el 168 como una pared oscura a la derecha.
Los lejanos de lod_grande / lod_veg (NODO_LEJ, al final de la tabla) siguen a su nodo completo; los nodos de despues del
bloque (objetos de la etapa) y los pequenos no se tocan (la PVS de siempre). Solo quita mallas-seccion: menos que
dibujar, nunca mas. Idempotente (otra pasada da el mismo fichero). Lee y escribe los datos de tu disco: nada de esto va
al repositorio."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pvs
from lod_veg import NODO_LEJ
NODO_CARTEL = 0x10                                              # (demo/main.c: orientado a la camara)
from rehace_pvs import guardada

R_MIN = 200.0
VENTANA = 2
# Rev 3.9.14 (docs/PARIDAD.md, "MAYA: la piramide a trozos desde la entrada"): ademas de los grandes, la piramide del
# cerro y el cerro (de menos de 200 m) solo donde los dibuja el original. Desde la entrada de MAYA (secciones 0-370) el
# original no dibuja ni lo alto de la piramide ni el cerro; la PVS de la demo veia lo alto por encima de los arboles y
# pvs_nodo_entero.py lo ponia entero, sin el cerro debajo: la piramide flotando con huecos de cielo. Por segmento:
# {nodo: (radio, mallas)} del ORD7 de ahora (si no casa, aviso y no se toca)
GRUPOS = {29: {238: (198, 9), 239: (182, 42), 244: (178, 5), 1395: (26, 2), 1396: (109, 35), 1417: (135, 81)},
          61: {790: (198, 7), 791: (182, 27), 1026: (26, 2), 1039: (161, 81), 1040: (135, 81)}}


def mascaras_original(iso, n, N):
    """(secciones x nodos del bloque) bool: los nodos del ORD7 que dibuja el original en cada seccion, o None"""
    from ps2.assets import Assets
    import conv_tramo, conv_viso, modelo
    seg = Assets(iso).segmentos()[n]
    blq = [b for b in seg.bloques if b.o == seg.o][0]; regs = blq.registros()
    tv = conv_tramo.visibilidad_de(seg, blq)
    if tv is None: return None
    bruta = None
    for h, o, s in seg.ent:                                    # (la misma tabla que conv_viso.de_segmento)
        d = bytes(seg.m[o:o + s])
        if conv_tramo.lee_visibilidad(d) == tv: bruta = conv_viso.tabla_bruta(d); break
    if bruta is None: return None
    lista = []
    for r in range(blq.w[0]):
        if not any(tv[r]): continue
        for k, fl, W, (cc, rad), tiras, con_matriz in modelo.nodos(blq, regs[r]):
            if not tiras: continue
            if fl & 0x800 and con_matriz: rad = rad + float(np.linalg.norm(W[3, :3] - cc))
            lista.append((r, k, cc, rad))
    # los nodos del bloque en el orden de modelo.Modelo.bloque (conv_viso.de_segmento); en los datos ya hechos falta
    # alguno (aligerado) y los carteles pueden tener el centro movido unos centimetros: se casan en orden, cada uno con
    # el primero de los 4 siguientes del fichero con el centro a menos de 0,5 m
    idx = np.full(len(lista), -1); p = 0; C = N['c'].astype(np.float64)
    for j, (r, k, cc, rad) in enumerate(lista):
        for q in range(p, min(p + 4, len(N))):
            if np.linalg.norm(C[q] - cc) < 0.5 and not N['fl'][q] & NODO_LEJ: idx[j] = q; p = q + 1; break
    # (MAYA, SEG29: 74 de 2190 sin casar, todos de menos de 60 m: los del ultimo registro, con matriz; Rev 3.9.12)
    sin = [j for j in range(len(lista)) if idx[j] < 0]
    assert (idx >= 0).sum() >= 0.95 * len(lista), 'los nodos no casan (%d de %d)' % ((idx >= 0).sum(), len(lista))
    if any(lista[j][3] >= R_MIN for j in sin): print('AVISO: nodos grandes sin casar (se dibujan siempre, como antes): %s' % [(lista[j][0], lista[j][1], round(float(lista[j][3]))) for j in sin if lista[j][3] >= R_MIN])
    ns = len(bruta[0]); out = np.zeros((ns, p), bool)
    for s in range(ns):
        m = conv_viso.mascaras(bruta, s)
        for j, (r, k, cc, rad) in enumerate(lista):
            if idx[j] >= 0: out[s, idx[j]] = bool(m[r][k >> 3] >> (k & 7) & 1)
    casados = np.zeros(p, bool); casados[idx[idx >= 0]] = True
    out[:, ~casados] = True                                     # (los del fichero que no casan: siempre, como antes)
    return out


def grupo(d, n):
    """los nodos de GRUPOS[n] que casan (radio y mallas) con el ORD7 d"""
    M, N = d['M'], d['N']; g = M['nodo'].astype(int); out = []
    for k, (r, m) in sorted(GRUPOS.get(n, {}).items()):
        if k < len(N) and abs(float(N['r'][k]) - r) < 1.0 and int((g == k).sum()) == m: out.append(k)
        else: print('AVISO: SEG%02d nodo %d no es el de GRUPOS (no se toca)' % (n, k))
    return out


def aplica(d, G, V, rmin=R_MIN, ventana=VENTANA, extra=()):
    """la PVS G (secciones x mallas) con los nodos grandes (y los de extra) recortados a la mascara V del original
    (secciones x nodos del bloque) con la ventana; devuelve (G nueva, nodos tocados)"""
    M, N = d['M'], d['N']; g = M['nodo'].astype(int); nn = len(N); ns, nb = G.shape[0], V.shape[1]
    Vw = np.zeros((ns, nb), bool); m = min(ns, V.shape[0]); Vw[:m] = V[:m]
    if V.shape[0] < ns: Vw[m:] = V[m - 1]                      # (secciones de mas en la PVS: la ultima del original)
    base = Vw.copy()
    for k in range(1, ventana + 1): Vw[k:] |= base[:-k]; Vw[:-k] |= base[k:]
    O = np.ones((ns, nn), bool)
    grande = np.zeros(nn, bool); grande[:nb] = (N['r'][:nb] >= rmin) & ((N['fl'][:nb] & (NODO_LEJ | NODO_CARTEL)) == 0)
    for k in extra:
        if k < nb: grande[k] = True
    O[:, :nb][:, grande[:nb]] = Vw[:, grande[:nb]]
    for j in np.where((N['fl'] & NODO_LEJ) != 0)[0]:            # los lejanos, como su completo
        c = int(N['rel'][j][1])
        if 0 <= c < nb and grande[c]: O[:, j] = O[:, c]; grande[j] = True
    ok = (g >= 0) & (g < nn); G2 = G.copy(); G2[:, ok] &= O[:, g[ok]]
    return G2, np.where(grande)[0]


def viso_entrada(V, nn0):
    """las dos mascaras de VISO.DAT (seccion 0 y ultima, (nn0 + 7) / 8 bytes cada una) de las mascaras del original V con
    los nodos del ORD7 de ahora; los de despues del bloque (objetos de la etapa), siempre"""
    out = b''
    for s in (0, V.shape[0] - 1):
        b = np.ones(nn0, bool); b[:V.shape[1]] = V[s][:nn0]
        out += np.packbits(b, bitorder='little').tobytes()
    return out


def viso_escribe(fn_in, fn_out, nuevas):
    """VISO.DAT (tools/conv_viso.py) con las entradas {segmento: (nn0, mascaras)} cambiadas o anadidas"""
    b = open(fn_in, 'rb').read(); assert b[:4] == b'VSO1', fn_in
    n = struct.unpack_from('<I', b, 4)[0]; ent = {}
    for i in range(n):
        sg, nn, o = struct.unpack_from('<3I', b, 8 + 12 * i); ent[sg] = (nn, b[o:o + 2 * ((nn + 7) // 8)])
    ent.update(nuevas)
    cab = b'VSO1' + struct.pack('<I', len(ent)); o = len(cab) + 12 * len(ent); cuerpo = b''
    for sg in sorted(ent):
        nn, m = ent[sg]; cab += struct.pack('<3I', sg, nn, o + len(cuerpo)); cuerpo += m + b'\0' * (-len(m) % 4)
    tmp = fn_out + '.tmp'
    with open(tmp, 'wb') as f: f.write(cab + cuerpo)
    os.replace(tmp, fn_out)


def lee_ord7(fn):
    """los bytes ORD7 de un SEGnn.DAT de la carpeta de datos (suelto o descriptor PAKD de SEGS.PAK)"""
    b = open(fn, 'rb').read()
    if b[:4] == b'PAKD':
        import pak_union
        b = pak_union.recompone(b, open(os.path.join(os.path.dirname(fn), b[20:36].rstrip(b'\0').decode()), 'rb').read())
    return b


def main():
    a = sys.argv[1:]; rmin, ventana = R_MIN, VENTANA
    if '--rmin' in a: i = a.index('--rmin'); rmin = float(a[i + 1]); del a[i:i + 2]
    if '--ventana' in a: i = a.index('--ventana'); ventana = int(a[i + 1]); del a[i:i + 2]
    if len(a) < 4: raise SystemExit(__doc__)
    iso, datos, sal, segs = a[0], a[1], a[2], [int(x) for x in a[3:]]
    os.makedirs(sal, exist_ok=True); nuevas = {}
    for n in segs:
        src = os.path.join(sal, 'SEG%02d.DAT' % n)
        with open(src + '.ent', 'wb') as f: f.write(lee_ord7(os.path.join(datos, 'SEG%02d.DAT' % n)))
        try:
            d = pvs.lee(src + '.ent'); M, N = d['M'], d['N']; g = M['nodo'].astype(int)
            G = guardada(src + '.ent', len(M))
            if G is None: raise SystemExit('SEG%02d: sin PVS' % n)
            V = mascaras_original(iso, n, N)
            if V is None: raise SystemExit('SEG%02d: sin tabla de nodos por secciones' % n)
            G2, tocados = aplica(d, G, V, rmin, ventana, grupo(d, n))
            util = (g >= 0) & (g < len(N)) & (M['n'] >= 3)
            ini, li, mapa, hg, s2 = pvs.listas(G2, util, len(d['R']))   # (huecos cortos rellenos, como pvs.py)
            q = G & ~s2
            print('SEG%02d: %d nodos grandes (r >= %.0f m, y los de GRUPOS; con sus lejanos), %d mallas-seccion menos (%.1f %%), listas %d KB'
                  % (n, len(tocados), rmin, int(q.sum()), 100 * q.sum() / max(1, G.sum()), len(li) >> 10))
            pvs.escribe(d, src, ini, li, mapa)
            nn0 = int(np.argmax((N['fl'] & NODO_LEJ) != 0)) if ((N['fl'] & NODO_LEJ) != 0).any() else len(N)
            nuevas[n] = (nn0, viso_entrada(V, nn0))
            print('SEG%02d: VISO seccion 0 %d nodos, ultima %d (de %d)' % (n, int(V[0].sum()), int(V[-1].sum()), nn0))
        finally: os.remove(src + '.ent')
    viso_escribe(os.path.join(datos, 'VISO.DAT'), os.path.join(sal, 'VISO.DAT'), nuevas)


if __name__ == '__main__':
    main()
