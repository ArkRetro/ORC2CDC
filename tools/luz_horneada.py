#!/usr/bin/env python3
"""luz_horneada.py tu.iso <datos/> [--umbral N] [--cuenta] [--solo SEG21,SEG22] [--trabajo DIR] | tu.iso --info [--solo ...]: corrige dos fallos
de la luz horneada en los colores de los vertices de las etapas, en una carpeta de datos YA HECHA (sin convertirla de
nuevo). Ver docs/PARIDAD.md, "Mallas en negro: luz horneada".

 1. ESCALA (matas de NIAG en negro): modelo.py (_tira) llevaba las normales al marco de la etapa con la matriz del nodo
    tal cual (N @ M) y sin normalizar; con escala en la matriz (matas, arboles y rocas repetidos por instancias: NIAG
    lleva 97 nodos de matas con x 4,51) la normal salia hasta 4,5 veces mas larga y luz_vertices daba n.l fuera de
    [-1, 1]: la cara de sombra por debajo de 0 (NEGRO) y la de sol saturada. Solo en las tiras SIN color de vertice
    propio (las que se iluminan con la luz del entorno). Ahora modelo.normal_nodo (inversa traspuesta, misma longitud).
 2. EMISION (neones y marquesinas de LASV en negro): en las tiras CON color de vertice propio (flujo 0x6E del VIF) el
    color era solo el del vertice; el material de muchas lleva emision (tabla 5, +0x30: los rotulos luminosos 128 = 1) y
    sus vertices van a 0 (LASV: las 32 tiras de ambiente 192 / emision 128 tienen el 100 % de los vertices a 0; las 477
    de emision 47, el 62 %): el original suma la emision (como en las tiras sin color: vs_15, "... + emision") y
    nosotros las pintabamos en negro. Ahora color = vertice + emision del material (modelo.color_emision).

De tu disco (ISO) saca, por etapa, cada trozo de tira afectado: sus vertices (los mismos float32 que escribio la
conversion), el color de antes (el mal calculado) y el bueno; en SEGnn.DAT (suelto o en SEGS.PAK) busca cada malla por
la posicion de sus vertices y su color de antes y le pone el bueno. No toca nada mas (ni mallas, ni texturas, ni nodos:
mismo tamano, misma RAM y misma VRAM). Idempotente: una malla ya corregida no coincide con el color de antes y se deja.
Las mallas que algun paso posterior rehizo (versiones lejanas de lod_veg / lod_grande) no coinciden y se quedan como
estaban.
--umbral N: solo reescribe las mallas cuyo cambio medio (media, por vertice, de la mayor diferencia de canal entre el
color de antes y el bueno) supera N niveles de 255: las rotas de verdad (negras o saturadas); el resto queda byte a
byte. Con umbral, ademas, la EMISION solo se suma a las mallas EN NEGRO (la mitad o mas de sus vertices por debajo de
24): sumarla a vertices que ya traen color aclara mucho AMAZ (copas de los arboles: 102 -> 178) y blanquea las luces
de METR, sin prueba de que el original lo haga (Flycast, hoja2). regenera.py lo pasa con --umbral 24. --cuenta: no escribe nada; cuenta por etapa y por causa (escala / emision)
las mallas que cambiarian, por tramos de cambio medio (<= 8, 8-24, > 24). Vale igual para la carpeta de la version Mod (mismas etapas). tools/regenera.py lo pasa en la entrega (paso
'luzhorneada')."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo, remip
from ps2 import vif

MM = 1000.0                                                      # las posiciones se comparan al milimetro


def con_escala(W):
    """la matriz del nodo (vectores fila) no es un giro: escala o sesgo"""
    if W is None: return False
    R = np.asarray(W[:3, :3], float)
    return bool(np.abs(R @ R.T - np.eye(3)).max() > 2e-3)


def tiras_bloque(blq, luz, registros=None, vis=None):
    """por cada trozo dibujado de las tiras afectadas del bloque: (P float32 como en el ORD7, color de antes, color
    bueno), los dos como enteros 0xRRGGBB por vertice. Caso 1: tiras sin color propio de los nodos con escala (no
    carteles: sus normales no pasan por la matriz). Caso 2: tiras con textura, color propio y emision en el material"""
    m, A = blq.m, blq.A; res = []
    def rgb(c_):
        c_ = np.clip(c_, 0, 255).astype(np.uint32); return (c_[:, 0] << 16) | (c_[:, 1] << 8) | c_[:, 2]
    for r, reg in enumerate(blq.registros()):
        if registros is not None and r not in registros: continue
        visibles = None if vis is None else vis.get(r, set())
        c, o = reg[3]; ft = modelo.filas_t3(blq, reg)
        for k, fl, W, (cc, rad), tiras, con_matriz in modelo.nodos(blq, reg):
            if visibles is not None and k not in visibles: continue
            if not tiras: continue
            cartel = bool(fl & 0x800) and con_matriz; esc_ = con_escala(W) and not cartel
            for i in tiras:
                for j in (ft[i][1] if i < len(ft) else ()):
                    e = struct.unpack('<6I', m[A + o + 24 * j:A + o + 24 * j + 24]); kk = ft[i][0] if i < len(ft) else -1
                    _, ti, _ = modelo.t4_entrada(blq, reg, kk)
                    mat = modelo.material_completo(blq, reg, kk)
                    emi = mat is not None and ti >= 0 and bool(np.any(mat[12:15] > 0))
                    if not (esc_ or emi): continue
                    for pk in vif.datos(m, A + e[2], A + blq.w[2]):
                        for tr in vif.tiras(pk):
                            P = tr[0x68]; nn = len(P)
                            if nn < 3 or not np.isfinite(P).all(): continue
                            Pw = P.astype(np.float32) if cartel or W is None else (P.astype(float) @ W[:3, :3] + W[3, :3]).astype(np.float32)
                            if 0x6e in tr and len(tr[0x6e]) == nn:               # caso 2: color propio + emision
                                if not emi: continue
                                c6 = tr[0x6e][:, :3].astype(float) * 2
                                antes = rgb(c6); bueno = rgb(modelo.color_emision(c6, mat))
                            else:                                                 # caso 1: luz con la normal del nodo
                                if not esc_ or 0x69 not in tr or len(tr[0x69]) != nn: continue
                                if ti < 0 and mat is None: continue
                                N = tr[0x69].astype(float)
                                esc = 128.0 if ti < 0 else 255.0                  # (sin textura: el difuso va en la luz)
                                antes = rgb(esc * modelo.luz_vertices(luz, (N @ W[:3, :3]) / 32768, mat))
                                bueno = rgb(esc * modelo.luz_vertices(luz, modelo.normal_nodo(N, W) / 32768, mat))
                            if (antes == bueno).all(): continue
                            dib = vif.triangulos_dibujados(P); a = 0; n = len(dib)
                            while a < n:
                                if not dib[a]: a += 1; continue
                                b = a
                                while b < n and dib[b]: b += 1
                                res.append((Pw[a:b + 2], antes[a:b + 2], bueno[a:b + 2], 2 if 0x6e in tr and len(tr[0x6e]) == nn else 1)); a = b
    return res


def tabla_etapa(A, n):
    """los trozos (tiras_bloque) de la etapa del segmento n: su bloque principal y los objetos que dibuja con el"""
    import conv_union, conv_tramo
    seg = A.segmentos()[n]; d0 = conv_union.descriptor_de_segmento(A, seg)
    if d0 is None: return []
    z = conv_union.zona_de(conv_union.cadena(A.elf, d0 + 0x0c)); luz = conv_union.luces(conv_union.soles(A, z))[0]
    res = []
    for blq in seg.bloques:
        if blq.o != seg.o: continue
        t = conv_tramo.visibilidad_de(seg, blq)
        v = None if t is None else {r: (set(range(regs[r][0][0])) if any(t[r]) else set()) for r, regs in
                                    ((r, blq.registros()) for r in range(blq.w[0]))}
        res += tiras_bloque(blq, luz, vis=v)
    for blq, regs in (conv_union.objetos_etapa(A, d0) or []): res += tiras_bloque(blq, luz, registros=regs)
    return res


def clave(p): return tuple(np.round(np.asarray(p, float) * MM).astype(np.int64))


def cambio_medio(a, b):
    """media por vertice de la mayor diferencia de canal entre dos colores 0xRRGGBB"""
    a = np.asarray(a, np.int64); b = np.asarray(b, np.int64)
    d = [np.abs(((a >> s_) & 255) - ((b >> s_) & 255)) for s_ in (16, 8, 0)]
    return float(np.maximum(np.maximum(d[0], d[1]), d[2]).mean())


def negra(c):
    """la mitad o mas de los vertices (0xRRGGBB) en negro: su canal mayor por debajo de 24"""
    c = np.asarray(c, np.int64)
    return bool((np.maximum(np.maximum(c >> 16, (c >> 8) & 255), c & 255) < 24).mean() >= 0.5)


def aplica_bytes(b, T, umbral=0.0, cuenta=None):
    """el ORD7 b con los colores buenos de la tabla T (tabla_etapa): (bytes, mallas corregidas, mallas ya buenas). Con
    umbral, solo las de cambio medio mayor. cuenta: lista a la que se anade (causa, cambio medio, nodo, textura, vertices) de cada malla con el
    color de antes"""
    if b[:4] != b'ORD7' or not T: return b, 0, 0
    d = remip.parte(b); M = d['M']; V = d['V']
    idx = {}                                                     # posicion -> [(trozo, vertice)]
    for t, (P, _, _, _) in enumerate(T):
        for i, p in enumerate(P): idx.setdefault(clave(p), []).append((t, i))
    pv = 56 + 24 * len(d['texs']) + 32 * len(M)
    nb = bytearray(b); col = np.frombuffer(nb, remip.VERT, len(V), pv)['c']; hechas = buenas = 0
    for m in M:
        i0, n = int(m['i0']), int(m['n'])
        if n < 3: continue
        cand = idx.get(clave(V['p'][i0]))
        if not cand: continue
        rgb = V['c'][i0:i0 + n] & 0xFFFFFF; ks = [clave(p) for p in V['p'][i0:i0 + n]]
        for t, i in cand:                                        # la malla es un tramo seguido del trozo t desde i
            P, antes, bueno, caso = T[t]
            if i + n > len(P) or any(clave(P[i + j]) != ks[j] for j in range(n)): continue
            if (rgb == bueno[i:i + n]).all(): buenas += 1; break
            if (rgb == antes[i:i + n]).all():
                cm = cambio_medio(antes[i:i + n], bueno[i:i + n])
                if cuenta is not None: cuenta.append((caso, cm, int(m['nodo']) & 0xffff, int(m['ti']), n, negra(antes[i:i + n])))
                if cm <= umbral: break
                if umbral > 0 and caso == 2 and not negra(antes[i:i + n]): break
                col[i0:i0 + n] = (col[i0:i0 + n] & 0xFF000000) | bueno[i:i + n]; hechas += 1; break
    return bytes(nb), hechas, buenas


def info(A, segs):
    for n in segs:
        T = tabla_etapa(A, n)
        if not T: print('SEG%02d: sin tiras afectadas' % n); continue
        an = np.concatenate([x[1] for x in T]); bu = np.concatenate([x[2] for x in T])
        lum = lambda c: np.maximum(np.maximum(c >> 16, (c >> 8) & 255), c & 255)
        print('SEG%02d: %d trozos, %d vertices; antes negros (< 24) %d, saturados (255) %d; cambian %d; despues negros %d'
              % (n, len(T), len(an), int((lum(an) < 24).sum()), int((lum(an) == 255).sum()), int((an != bu).sum()),
                 int((lum(bu) < 24).sum())))


def datos(iso, D, solo=None, W=None, umbral=0.0, seco=False):
    """corrige los SEGnn.DAT de la carpeta D (sueltos y los de SEGS.PAK, reempaquetado como grupos_nodos.datos)"""
    import grupos_nodos
    from ps2.assets import Assets
    A = Assets(iso); tablas = {}; tot = [0, 0]
    def nombre(n):
        import conv_union
        d0 = conv_union.descriptor_de_segmento(A, A.segmentos()[n])
        return '?' if d0 is None else str(conv_union.cadena(A.elf, d0 + 0x0c))
    def tr_de(n):
        def tr(b):
            if n not in tablas: tablas[n] = tabla_etapa(A, n)
            cu = []; nb, h, bu = aplica_bytes(b, tablas[n], umbral, cu); tot[0] += h; tot[1] += bu
            if tablas[n]:
                tr_ = lambda c_: tuple(sum(1 for k_, x, *_ in cu if k_ == c_ and lo < x <= hi) for lo, hi in ((-1, 8), (8, 24), (24, 256)))
                print('SEG%02d %s: %d mallas corregidas, %d ya estaban; con el color de antes, por cambio medio (<=8, 8-24, >24): escala %d %d %d, emision %d %d %d (en negro %d)'
                      % ((n, nombre(n), h, bu) + tr_(1) + tr_(2) + (sum(1 for x in cu if x[0] == 2 and x[1] > 24 and x[5]),)))
            return b if seco else nb
        return tr
    # grupos_nodos.datos aplica una funcion de bytes a cada SEG / BK; aqui hace falta saber de que etapa es cada uno:
    # los sueltos por su nombre y los del paquete por su descriptor
    import pak_union, shutil, subprocess
    nombres = [f for f in sorted(os.listdir(D)) if f.startswith('SEG') and f[-4:] == '.DAT' and f[3:-4].isdigit()
               and (solo is None or f[:-4] in solo)]
    paks = {}
    for f in nombres:
        fn = os.path.join(D, f); b = open(fn, 'rb').read(); n = int(f[3:-4])
        if b[:4] == b'ORD7':
            nb = tr_de(n)(b)
            if nb != b:
                with open(fn + '.tmp', 'wb') as fp: fp.write(nb)  # (fichero nuevo: D puede ser una carpeta de enlaces)
                os.replace(fn + '.tmp', fn)
        elif b[:4] == b'PAKD': paks.setdefault(b[20:36].rstrip(b'\0').decode(), []).append(f)
    for pak, pre, op in grupos_nodos.PAQUETES:
        if pak not in paks: continue
        P = open(os.path.join(D, pak), 'rb').read(); W = W or os.path.join(D, '..', 'trabajo_luzhorneada')
        e, s = os.path.join(W, 'ent_' + pak), os.path.join(W, 'sal_' + pak)
        for d_ in (e, s):
            if os.path.isdir(d_): shutil.rmtree(d_)
            os.makedirs(d_)
        cambia = 0
        for f in sorted(os.listdir(D)):                          # todos los del paquete (se reempaqueta entero)
            if not (f.startswith(pre) and f[len(pre):-4].isdigit() and f[-4:] == '.DAT'): continue
            d_ = open(os.path.join(D, f), 'rb').read()
            if d_[:4] != b'PAKD' or d_[20:36].rstrip(b'\0').decode() != pak: continue
            b = pak_union.recompone(d_, P); nb = tr_de(int(f[len(pre):-4]))(b) if f in paks[pak] else b; cambia += nb != b
            with open(os.path.join(e, f), 'wb') as fp: fp.write(nb)
        if cambia and not seco:
            subprocess.run([sys.executable, '-u', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pak_union.py'), e, s] + op,
                           check=True, stdout=subprocess.DEVNULL)
            for f in os.listdir(s):
                shutil.copyfile(os.path.join(s, f), os.path.join(D, f + '.tmp')); os.replace(os.path.join(D, f + '.tmp'), os.path.join(D, f))
        shutil.rmtree(e); shutil.rmtree(s)
    print('luz_horneada: %d mallas corregidas, %d ya estaban bien' % tuple(tot))
    return tot


def main():
    a = sys.argv[1:]
    if len(a) < 2: raise SystemExit(__doc__)
    solo = None; W = None
    if '--solo' in a: i = a.index('--solo'); solo = set(a[i + 1].split(',')); del a[i:i + 2]
    if '--trabajo' in a: i = a.index('--trabajo'); W = a[i + 1]; del a[i:i + 2]
    umbral = 0.0; seco = '--cuenta' in a
    if seco: a.remove('--cuenta')
    if '--umbral' in a: i = a.index('--umbral'); umbral = float(a[i + 1]); del a[i:i + 2]
    if '--info' in a:
        from ps2.assets import Assets
        A = Assets(a[0]); a.remove('--info')
        return info(A, [int(x[3:]) for x in sorted(solo)] if solo else range(len(A.segmentos())))
    datos(a[0], a[1], solo, W, umbral, seco)


if __name__ == '__main__':
    main()
