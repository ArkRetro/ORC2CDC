"""conv_cascadas.py tu.iso datos/ salida/: CASCADAS.DAT, la animacion de las UV del agua (cascadas de NIAG, rios...)
de las etapas ya convertidas en datos/ (SEGnn.DAT). Sale de tu disco: no se distribuye.

Como lo hace el original: los nodos con la bandera 0x20 (PmtNode +00; pc_pmt_records.hpp de la decompilacion del PC:
"0x20 texture animation") llevan animacion de vertices: en el PC 405890 llama a 40ECC0 con el indice del nodo +0x18 y
mezcla dos cuadros de vertices (constante 7 del VS: 1 - f, f) con f = valores[(base + reloj) % m] de la morph_var
(40ED70; en la PS2 la tabla de 0x328aa8, conv_bo.morph, reloj +1 por cuadro dibujado). En la PS2 las tiras de esos
nodos traen en la fila de la tabla 3 un paquete del VIF por cuadro (palabras 2..5). En las etapas hay dos clases:
 - animacion 48 (m = 150 valores 0, 1/150 .. 149/150: un ciclo de 2,5 s a 60 cuadros por segundo), dos cuadros que
   solo cambian las UV: el agua que corre (cascadas de NIAG SEG21 / SEG53, LASV SEG22 / 54, AMAZ SEG26 / 58, SEG30 / 62):
   el cuadro 1 es el 0 con la V (o la U) desplazada un numero entero de repeticiones (1, 2 o 3), asi que el ciclo
   empalma. Es lo que porta esta herramienta.
 - el resto (indices 0..39, 72..86; 4 cuadros): mueven posiciones y normales (palmeras, banderas...) o el alfa del
   color: no se portan (docs/PARIDAD.md, Agua que corre).
Los vertices de la demo se buscan en el SEGnn.DAT ya hecho (despues de pvs, lod_veg, lod_grande...) por posicion
(redondeada a 1 cm) y UV del cuadro 0; a cada uno se le pone el desplazamiento de UV del cuadro 1.
CASCADAS.DAT: 'UVA1' u32 etapas, u32 m, m f32 valores (los de la animacion 48); por etapa u16 segmento, u16 0, u32
vertices, u32 desplazamiento en el fichero; por vertice u32 indice en verts, i16 du, dv en 1/4096 (la demo guarda
u0, v0 al leer la etapa)."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ps2.assets import Assets
from ps2 import vif
import modelo, conv_bo

ANIM_AGUA = 48
CERCA = 1.0                                                     # (unidades: los cuadros de NIAG difieren hasta 0,8)
VERT = np.dtype([('x', '<f4'), ('y', '<f4'), ('z', '<f4'), ('u', '<f4'), ('v', '<f4'), ('c', '<u4')])

def valores(A, idx):
    mt = conv_bo.morph(A); n = struct.unpack_from('<I', mt, 0)[0]; b = 4
    for _ in range(n):
        i, k, m = struct.unpack_from('<3I', mt, b)
        if i == idx: return np.frombuffer(mt[b + 12:b + 12 + 4 * m], '<f4').copy()
        b += 12 + 4 * m
    raise SystemExit('no esta la animacion %d en la tabla de 0x328aa8' % idx)

def uv_de(t):
    for k in (0x6d, 0x65, 0x64):
        if k in t and t[k] is not None and len(t[k]) == len(t[0x68]): return t[k][:, :2].astype(float) / 4096
    return None

def vertices_agua(seg):
    """[(posicion en el marco de la etapa, uv0, duv)] de las tiras de los nodos con la animacion del agua"""
    res = []; avisos = 0
    for blq in seg.bloques:
        try: regs = blq.registros()
        except Exception: continue
        for reg in regs:
            try: ns = modelo.nodos(blq, reg)
            except Exception: continue
            ft = modelo.filas_t3(blq, reg); m, A = blq.m, blq.A; o0, o3 = reg[0][1], reg[3][1]; hechas = set()
            for k, fl, W, _, tiras, _ in ns:
                if not fl & 0x20 or struct.unpack_from('<I', m, A + o0 + 56 * k + 0x18)[0] != ANIM_AGUA: continue
                for i in tiras:
                    for j in (ft[i][1] if i < len(ft) else ()):
                        e = struct.unpack_from('<6I', m, A + o3 + 24 * j)
                        if not e[3] or (j, id(W)) in hechas: continue
                        hechas.add((j, id(W)))
                        f0, f1 = ([t for pk in vif.datos(m, A + p, A + blq.w[2]) for t in vif.tiras(pk)] for p in e[2:4])
                        U0 = [uv_de(t) for t in f0]; U1 = [uv_de(t) for t in f1]
                        if not f0 or not f1 or any(u is None for u in U0 + U1): avisos += 1; continue
                        P0 = [t[0x68][:, :3].astype(float) for t in f0]; P1 = [t[0x68][:, :3].astype(float) for t in f1]
                        if len(f0) == len(f1) and all(a.shape == b.shape and np.abs(a - b).max() < CERCA for a, b in zip(P0, P1)):
                            d = np.concatenate(U1) - np.concatenate(U0)   # tira a tira, vertice a vertice
                        else:                                    # parten distinto: el vertice mas cercano del cuadro 1
                            Q1 = np.concatenate(P1); V1 = np.concatenate(U1); d = []
                            for p, u in zip(np.concatenate(P0), np.concatenate(U0)):
                                r = np.linalg.norm(Q1 - p, axis=1); c = np.flatnonzero(r <= r.min() + 1e-3)
                                if r.min() > CERCA: d.append((0.0, 0.0)); continue
                                # (en el mismo punto puede haber varios con UV distintas: la que menos se aleja de
                                # un corrimiento entero, como los que casan)
                                dd = V1[c] - u; d.append(dd[np.abs(dd - np.round(dd)).sum(1).argmin()])
                            d = np.array(d); avisos += 1
                        P = np.concatenate(P0)
                        if W is not None: P = P @ W[:3, :3] + W[3, :3]
                        u0 = np.concatenate(U0)
                        for q, a, b in zip(P, u0, d):
                            if np.abs(b).max() > 1e-6: res.append((q, a, b))
    return res, avisos

def lee_verts(ruta):
    d = open(ruta, 'rb').read()
    if d[:4] == b'PAKD':                                         # dentro de SEGS.PAK (pak_union): recompuesto
        import mmap, pak_union
        with open(os.path.join(os.path.dirname(ruta), d[20:36].rstrip(b'\0').decode()), 'rb') as fp:
            P = mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ); d = pak_union.recompone(d, P); P.close()
    if d[:4] != b'ORD7': return None
    h = struct.unpack_from('<13I', d, 4); nm, nv, nt = h[0], h[1], h[4]
    return np.frombuffer(d, VERT, nv, 56 + 24 * nt + 32 * nm)

def main():
    iso, D, sal = sys.argv[1], sys.argv[2], sys.argv[3]
    A = Assets(iso); vals = valores(A, ANIM_AGUA); segs = A.segmentos(); etapas = []
    for n, seg in enumerate(segs):
        r = os.path.join(D, 'SEG%02d.DAT' % n)
        if not os.path.isfile(r): continue
        agua, avisos = vertices_agua(seg)
        if not agua: continue
        V = lee_verts(r)
        if V is None: continue
        clave = {}
        for q, a, b in agua: clave.setdefault((round(q[0], 2), round(q[1], 2), round(q[2], 2), round(a[0], 3), round(a[1], 3)), b)
        lista = []
        for i, x in enumerate(V):
            b = clave.get((round(float(x['x']), 2), round(float(x['y']), 2), round(float(x['z']), 2), round(float(x['u']), 3), round(float(x['v']), 3)))
            if b is not None: lista.append((i, float(x['u']), float(x['v']), float(b[0]), float(b[1])))
        print('SEG%02d: %d vertices del agua en el original, %d en la demo animados (%d filas casadas por el vertice mas cercano)' % (n, len(agua), len(lista), avisos))
        if lista: etapas.append((n, lista))
    os.makedirs(sal, exist_ok=True)
    cab = b'UVA1' + struct.pack('<2I', len(etapas), len(vals)) + vals.astype('<f4').tobytes()
    o = len(cab) + 12 * len(etapas); tabla = b''; cuerpo = b''
    for n, lista in etapas:
        tabla += struct.pack('<2H2I', n, 0, len(lista), o + len(cuerpo))
        cuerpo += b''.join(struct.pack('<I2h', x[0], int(round(x[3] * 4096)), int(round(x[4] * 4096))) for x in lista)
    with open(os.path.join(sal, 'CASCADAS.DAT'), 'wb') as f: f.write(cab + tabla + cuerpo)
    print('CASCADAS.DAT: %d etapas, %d bytes' % (len(etapas), len(cab + tabla + cuerpo)))

if __name__ == '__main__':
    main()
