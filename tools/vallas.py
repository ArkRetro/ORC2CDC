#!/usr/bin/env python3
"""vallas.py: las vallas de patrocinadores de los margenes (DESVIACION pedida por el usuario, 2026-11-30; ver
docs/PARIDAD.md, "Vallas de patrocinadores (DESVIACION pedida por el usuario)").

 vallas.py entrada/ salida/ trabajo/ [--logo logo.png] [--info]
   entrada/ es una carpeta de datos entera (etapas SEGnn.DAT sueltas o en SEGS.PAK con descriptores PAKD, y las
   uniones BKnn.DAT sueltas o en UNIONES*.PAK). En salida/ van solo los ficheros que cambian: los paquetes rehechos
   (pak_union.py) con todos sus descriptores, y los sueltos que cambien. El logo (PNG, cualquier tamano) lo pone el
   usuario: no va en el repositorio. Sin --logo solo se quitan las vallas (las de AMD se quedan como estan).

- Se quedan las vallas de SEGA (y los carteles de SEGA / OutRun, que no son de esta lista).
- Vodafone, Shell, Bridgestone y Olympus: fuera las mallas que usan sus texturas (n = 0 vertices, como aligera.py: la
  demo no dibuja las mallas de menos de 3). Una malla lleva una sola textura: si el marco o los postes van en la misma
  malla se van con ella; si son otra malla (otra textura: la trasera, el marco y los palos) salen por geometria
  (trata, "soportes": pequenas, pegadas a una valla grande quitada y no mas cerca de una de SEGA o AMD). Las texturas que se quedan sin ninguna malla pasan a 8x8 de 16 bits (128 bytes en la
  VRAM; los indices de las demas no cambian).
- AMD: los texeles pasan a ser el logo, del mismo tamano y formato que la textura (VQ con su libro de n entradas o 16
  bits, con mipmaps o sin ellos; las banderas y el D adjust se quedan) y con la misma orientacion que el AMD de la
  textura (las vallas van guardadas del reves, como las dibuja el juego): se compara la textura con la de referencia
  (SEG00 t102, guardada del reves en vertical) en sus cuatro volteos. El logo se recorta al chip y su texto (luz > LOGO_LUZ, sin el halo), se
  encaja centrado (en las apaisadas, la franja central con el texto llena la valla) y lo demas se rellena de su fondo (el color de sus esquinas). El alfa es
  el de la textura de antes.

Que textura es de que marca: REFS (etapa, textura) de la conversion de SLES-53998 de este repositorio (la hoja de
todas las texturas distintas de las 62 etapas); en las demas etapas y en las uniones, la misma imagen decodificada
(sha1 de los texeles: otro indice da igual) o, si no esta, la firma de 16x8 colores mas cercana (aligera.firma, en
espejo tambien) con RMS < UMBRAL y a la marca de esa firma (SEGA cuenta como marca: lo que se parece a SEGA se queda).
Determinista (la misma textura da los mismos bytes: los paquetes y la VRAM la siguen compartiendo); idempotente: con la
misma entrada, la misma salida. Repetible: sobre unos datos ya pasados (las texturas de referencia de las marcas que se
quitan ya son de LADO_VACIA x LADO_VACIA) no cambia nada."""
import os, sys, shutil, subprocess, mmap, hashlib, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import remip, vq, aligera, pak_union

REFS = {
    'SEGA': [(0, 96), (0, 122), (0, 149), (1, 49), (3, 137), (5, 149), (7, 17), (10, 25), (11, 34), (12, 129), (15, 66),
        (16, 109), (17, 83), (17, 105), (21, 87), (23, 130), (25, 88), (27, 56), (28, 53), (30, 131), (32, 96), (33,
        81), (38, 151), (52, 47), (56, 19), (60, 52), (62, 131)],
    'AMD': [(0, 102), (0, 150), (1, 50), (1, 152), (3, 136), (5, 148), (11, 33), (12, 122), (16, 108), (17, 81), (17,
        84), (20, 45), (21, 86), (22, 38), (23, 129), (24, 18), (25, 87), (27, 55), (28, 52), (30, 130), (32, 93),
        (33, 80), (38, 150), (52, 48), (56, 18), (60, 51), (62, 130)],
    'vodafone': [(0, 99), (0, 130), (1, 29), (3, 130), (5, 145), (7, 13), (10, 16), (16, 105), (21, 83), (22, 34), (25, 83),
        (28, 49), (30, 127), (32, 88), (33, 77), (34, 91), (56, 15), (60, 48), (62, 127)],
    'Shell': [(0, 101), (0, 127), (1, 26), (3, 131), (5, 146), (10, 20), (11, 31), (12, 120), (15, 68), (16, 106), (17,
        43), (17, 77), (20, 41), (21, 85), (22, 36), (23, 128), (24, 16), (25, 85), (27, 53), (28, 51), (30, 129),
        (32, 90), (38, 148), (52, 44), (60, 50), (62, 129)],
    'BRIDGESTONE': [(0, 100), (0, 129), (1, 28), (3, 135), (5, 147), (10, 17), (11, 32), (15, 64), (16, 107), (17, 45), (17,
        76), (20, 42), (21, 84), (22, 35), (23, 127), (24, 17), (25, 84), (27, 52), (28, 50), (30, 128), (32, 89),
        (33, 78), (34, 124), (38, 149), (56, 17), (62, 128)],
    'OLYMPUS': [(0, 97), (0, 151), (1, 51), (3, 138), (5, 150), (11, 35), (12, 130), (16, 110), (17, 101), (17, 106), (20,
        46), (21, 88), (22, 39), (24, 20), (25, 89), (28, 54), (30, 132), (32, 97), (33, 87), (38, 152), (52, 49),
        (56, 20), (60, 53), (62, 132)],
}
QUITA = ('vodafone', 'Shell', 'BRIDGESTONE', 'OLYMPUS')
LOGO = 'AMD'
REF_ORIENTA = (0, 102)                           # AMD de SEG00 (128x64): del reves en vertical (flipud del logo)
UMBRAL = float(os.environ.get('VALLAS_UMBRAL', '12'))
LADO_VACIA = 8
SOP_PLANTA = 1.5                                 # soportes: margen en planta (m) alrededor de la valla quitada
SOP_ARRIBA = 1.5                                 # por encima
SOP_SUELO = 15.0                                 # por debajo (los palos, hasta el suelo)
SOP_TOCA = 0.3                                   # y tocan la valla o una pieza suya ya quitada (m)
SOP_VALLA = 6.0                                  # solo las vallas grandes (de pie, con palos); los letreros pequenos van en un muro
SOP_LARGO = 0.5                                  # a lo largo de la valla: dentro de su largo mas esto (no el muro de al lado)
SOP_TAM = 1.0                                    # lado mayor de la caja: como mucho el de la valla mas esto (no edificios)
LOGO_LUZ = 150                                   # el logo se recorta a lo que pasa de esta luz (sin el halo)


def sha(a): return hashlib.sha1(np.ascontiguousarray(a).tobytes()).hexdigest()


def volteos(a): return [a, a[:, ::-1], a[::-1], a[::-1, ::-1]]


def referencias(E):
    """{sha1 de la imagen: marca}, [(firma, marca)], la imagen de REF_ORIENTA y si ya estaba hecho (las texturas de
    referencia de las marcas que se quitan ya son de LADO_VACIA: otra pasada las tomaria todas por iguales)"""
    cache = {}; H = {}; F = []; ori = None; vacias = [0, 0]
    for m, l in REFS.items():
        for s, t in l:
            f = os.path.join(E, 'SEG%02d.DAT' % s)
            if not os.path.isfile(f): continue
            if s not in cache: bb = remip.lee(f); cache[s] = (bb, aligera.parte(bb))
            bb, d = cache[s]
            if t >= len(d['texs']): continue
            if m in QUITA: vacias[0] += 1; vacias[1] += tuple(d['texs'][t][:2]) == (LADO_VACIA, LADO_VACIA)
            a = aligera.imagen(bb, d, t); H[sha(a)] = m
            F.append((aligera.firma(a), m)); F.append((aligera.firma(a[:, ::-1]), m))
            if (s, t) == REF_ORIENTA: ori = a
    return H, F, ori, vacias[0] > 0 and 2 * vacias[1] > vacias[0]


def marca_de(a, H, F):
    """(marca o None, exacta)"""
    k = sha(a)
    if k in H: return H[k], True
    h, w = a.shape[:2]
    if min(w, h) < 16 or max(w, h) < 64: return None, False
    f = aligera.firma(a); e = [float(np.sqrt(((f - g) ** 2).mean())) for g, _ in F]
    i = int(np.argmin(e))
    return (F[i][1], False) if e[i] < UMBRAL else (None, False)


def prepara_logo(ruta):
    from PIL import Image
    im = np.asarray(Image.open(ruta).convert('RGB')).astype(float)
    lum = im.max(2); ys, xs = np.nonzero(lum > LOGO_LUZ)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    c = im[y0:y1, x0:x1]
    fondo = np.median(np.concatenate([im[:16, :16].reshape(-1, 3), im[-16:, -16:].reshape(-1, 3)]), 0)
    return c.astype(np.uint8), fondo


def logo_en(L, w, h):
    """el logo encajado y centrado en w x h (RGB), lo demas de su fondo"""
    from PIL import Image
    c, fondo = L; ch, cw = c.shape[:2]; m = 0.98
    if w > h:                                     # valla apaisada: la franja central del chip (el texto), que la llene
        bh = int(round(cw * h / w)); y0 = (ch - bh) // 2; c = c[y0:y0 + bh]; ch = bh; m = 1.0
    s = min(w * m / cw, h * m / ch); nw, nh = max(1, int(round(cw * s))), max(1, int(round(ch * s)))
    r = np.asarray(Image.fromarray(c).resize((nw, nh), Image.LANCZOS))
    o = np.zeros((h, w, 3), np.uint8); o[:] = np.rint(fondo).astype(np.uint8)
    y, x = (h - nh) // 2, (w - nw) // 2; o[y:y + nh, x:x + nw] = r
    return o


def orienta(a, ori):
    """que volteo del logo (indice de volteos, sobre el logo derecho) lleva esta textura de AMD"""
    if ori is None: return 2
    f = aligera.firma(a)
    e = [float(np.sqrt(((f - aligera.firma(v)) ** 2).mean())) for v in volteos(ori)]
    return [2, 3, 0, 1][int(np.argmin(e))]                 # ori es flipud del derecho: componer con flipud


def codifica(rgba, x):
    """los texeles nuevos con el formato de la textura x = [w, h, fmt, ...]: datos"""
    import modelo
    w, h, fmt = x[:3]; fb = fmt & 0xff; n = ((fmt >> 16) & 0xff) + 1
    if fmt & 0x200:
        niv = remip.niveles(rgba, fb)
        if fmt & 0x100: return vq.codifica_mip(niv, fb, n, tiempo=1e9)[0]
        return b'\0' * 6 + b''.join(modelo.codifica16(v, fb) for v in niv)
    if fmt & 0x100: return vq.codifica(rgba, fb, n, tiempo=1e9)[0]
    return modelo.codifica16(rgba, fb)


def trata(b, d, H, F, L, ori, hechas, inf):
    """(mallas a 0, texturas nuevas) de un ORD7"""
    texs = d['texs']; M = d['M']; marca = {}
    for t, x in enumerate(texs):
        if (x[2] & 0xff) > 2: continue
        try: a = aligera.imagen(b, d, t)
        except Exception: continue
        m, ex = marca_de(a, H, F)
        if m: marca[t] = (m, ex, a)
    usa = {}
    for k, mm in enumerate(M):
        t = int(mm['ti'])
        if t in marca: usa.setdefault(t, []).append(k)
    mallas = []; nuevas = {}; nodos = set()
    for t, (m, ex, a) in marca.items():
        inf['tex'][m] = inf['tex'].get(m, 0) + 1; inf['aprox'] += not ex
        if m in QUITA:
            ks = [k for k in usa.get(t, []) if M[k]['n'] > 0]
            mallas += ks; nodos |= {int(M[k]['nodo']) for k in ks}
            inf['mallas'][m] = inf['mallas'].get(m, 0) + len(ks)
            if usa.get(t):
                w, h, fmt = texs[t][:3]
                nuevas[t] = (LADO_VACIA, LADO_VACIA, (fmt & 0xff) | (fmt & 0xF000),
                             b'\0' * (2 * LADO_VACIA * LADO_VACIA), 0.0)
        elif m == LOGO and usa.get(t) and L is not None:
            hu = remip.huella(texs[t], b[d['blob0'] + texs[t][4]:d['blob0'] + texs[t][4] + texs[t][5]])
            if hu not in hechas:
                w, h = texs[t][:2]; v = orienta(a, ori)
                rgb = volteos(logo_en(L, w, h))[v]
                rgba = np.concatenate([rgb, a[..., 3:4]], 2)
                dd = codifica(np.ascontiguousarray(rgba), texs[t])
                assert len(dd) <= remip.A32(texs[t][5]) + 32, (len(dd), texs[t])
                hechas[hu] = (w, h, texs[t][2], dd, 0.0, v)
            nuevas[t] = hechas[hu][:5]; inf['logo'] += 1; inf['logo_mallas'] += len(usa[t])
    # soportes: las mallas pequenas (de cualquier textura que no sea de marca) que caben en la caja de una valla quitada
    # agrandada (SOP_PLANTA en planta, SOP_ARRIBA por encima, hasta SOP_SUELO por debajo: los palos) y que no estan mas
    # cerca de una valla que se queda (SEGA, AMD): fuera tambien (la trasera, el marco y los palos de madera o metal;
    # los modelos lejanos estan en el mismo sitio y caen igual)
    sop = []
    if mallas:
        V = d['V']['p']; i0 = M['i0'].astype(np.int64); nn = M['n'].astype(np.int64)
        def caja(k): p = V[i0[k]:i0[k] + nn[k]]; return p.min(0), p.max(0)
        def eje(k):                                # en planta: centro, direccion larga y media longitud del panel
            p = V[i0[k]:i0[k] + nn[k]][:, [0, 2]].astype(float); c = p.mean(0)
            u = np.linalg.svd(p - c, full_matrices=False)[2][0]; return c, u, np.abs((p - c) @ u).max()
        grandes = [k for k in mallas if (caja(k)[1] - caja(k)[0]).max() >= SOP_VALLA]
        Q = [caja(k) for k in grandes]; E2 = [eje(k) for k in grandes]
        Qlo = np.array([q[0] for q in Q]).reshape(-1, 3); Qhi = np.array([q[1] for q in Q]).reshape(-1, 3)
        ks = [k for k, mm in enumerate(M) if int(mm['ti']) in marca and marca[int(mm['ti'])][0] not in QUITA and nn[k] >= 3]
        Klo = np.array([caja(k)[0] for k in ks]).reshape(-1, 3); Khi = np.array([caja(k)[1] for k in ks]).reshape(-1, 3)
        ext = np.array([SOP_PLANTA, SOP_SUELO, SOP_PLANTA]); ext_hi = np.array([SOP_PLANTA, SOP_ARRIBA, SOP_PLANTA])
        Alo, Ahi = Qlo - ext, Qhi + ext_hi; tam = (Qhi - Qlo).max(1)
        C = np.asarray(M['c'], float); R = np.asarray(M['r'], float)
        def dist(c, lo, hi): return np.sqrt((np.maximum(np.maximum(lo - c, c - hi), 0) ** 2).sum(1))
        def hueco(lo, hi, L, Hh): return np.sqrt((np.maximum(np.maximum(L - hi, lo - Hh), 0) ** 2).sum(1))
        quitadas = set(mallas); cand = {}
        for k in range(len(M)):
            if k in quitadas or nn[k] < 3 or int(M[k]['ti']) in marca: continue
            c = C[k]
            if not ((c >= Alo - R[k]) & (c <= Ahi + R[k])).all(1).any(): continue      # descarte rapido
            lo, hi = caja(k)
            dentro = ((lo >= Alo) & (hi <= Ahi)).all(1) & ((hi - lo).max() <= tam + SOP_TAM)
            c2 = ((lo + hi) / 2)[[0, 2]]
            dentro &= np.array([abs((c2 - c) @ u) <= h + SOP_LARGO for c, u, h in E2], bool)
            if not dentro.any(): continue
            cc = (lo + hi) / 2; dq = dist(cc, Qlo, Qhi)[dentro].min()
            if len(ks) and dist(cc, Klo, Khi).min() <= dq: continue
            cand[k] = (lo, hi)
        # pegadas: tocan (a menos de SOP_TOCA) la valla o una pieza ya quitada (el marco toca el panel, los palos el marco)
        Slo, Shi = list(Qlo), list(Qhi)
        while True:
            L, Hh = np.array(Slo), np.array(Shi); nuevas_k = []
            for k, (lo, hi) in cand.items():
                if hueco(lo, hi, L, Hh).min() <= SOP_TOCA: nuevas_k.append(k)
            if not nuevas_k: break
            for k in nuevas_k: lo, hi = cand.pop(k); Slo.append(lo); Shi.append(hi); sop.append(k)
    mallas = sorted(set(mallas) | set(sop))
    inf['soportes'] += len(sop)
    if inf.get('detalle') and (mallas or nuevas):
        inf['lin'].append('   marcas %s; mallas fuera %d (soportes %d, texturas %s)' % (
            sorted((t, m[0], 'x' if m[1] else '~') for t, m in marca.items()), len(mallas), len(sop),
            sorted({int(M[k]['ti']) for k in sop})))
    return sorted(mallas), nuevas


def main():
    a = sys.argv[1:]
    info = '--info' in a; a = [x for x in a if x != '--info']
    logo = None
    if '--logo' in a: i = a.index('--logo'); logo = a[i + 1]; del a[i:i + 2]
    if len(a) != 3: raise SystemExit(__doc__)
    E, D, W = a
    H, F, ori, hecho = referencias(E)
    if hecho:                                    # repetible (tools/regenera.py, entrega): no se toca nada
        print('vallas: ya estaba (las vallas de referencia ya estan quitadas); no cambia nada'); return
    print('vallas: %d imagenes de referencia (%d marcas), orientacion %s' % (len(H), len(REFS), 'si' if ori is not None else 'NO'))
    L = prepara_logo(logo) if logo else None; hechas = {}
    if not info: os.makedirs(D, exist_ok=True); os.makedirs(W, exist_ok=True)
    tot = dict(tex={}, mallas={}, aprox=0, logo=0, logo_mallas=0, soportes=0, vram=0, lin=[], detalle=True)
    etapas = {}
    num = lambda f: int(''.join(c for c in f if c.isdigit()))

    def tr(f, b):
        d = aligera.parte(b); antes = {k: dict(v) if isinstance(v, dict) else v for k, v in tot.items() if k != 'lin'}
        tot['lin'] = []
        mallas, nuevas = trata(b, d, H, F, L, ori, hechas, tot)
        if not (mallas or nuevas): return b
        dv = sum(remip.A32(len(x[3])) - remip.A32(d['texs'][t][5]) for t, x in nuevas.items()); tot['vram'] += dv
        q = {m: tot['mallas'].get(m, 0) - antes['mallas'].get(m, 0) for m in QUITA}
        etapas[f] = (q, tot['logo'] - antes['logo'], dv)
        print('%s: mallas fuera %s; AMD con logo %d texturas; VRAM %+d bytes' % (
            f, ' '.join('%s %d' % (m, n) for m, n in q.items() if n), tot['logo'] - antes['logo'], dv))
        for l in tot['lin']: print(l)
        return aligera.reescribe(b, d, mallas, nuevas)

    for pak, pre, op in remip.PAQUETES:
        P = None
        if os.path.isfile(os.path.join(E, pak)):
            fp = open(os.path.join(E, pak), 'rb'); P = mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ)
        e, s = os.path.join(W, 'ent_' + pak), os.path.join(W, 'sal_' + pak)
        if not info:
            for x in (e, s):
                if os.path.isdir(x): shutil.rmtree(x)
                os.makedirs(x)
        cambia = 0
        for f in sorted((f for f in os.listdir(E) if remip.es_modelo(f, pre)), key=num):
            b = open(os.path.join(E, f), 'rb').read()
            if b[:4] == b'ORD7':
                if pak not in ('SEGS.PAK', 'UNIONES.PAK'): continue
                nb = tr(f, b)
                if nb != b and not info: open(os.path.join(D, f), 'wb').write(nb)
                continue
            if b[:4] != b'PAKD' or b[20:36].rstrip(b'\0').decode() != pak or P is None: continue
            b = pak_union.recompone(b, P); nb = tr(f, b); cambia += nb != b
            if not info: open(os.path.join(e, f), 'wb').write(nb)
        if P is not None: P.close(); fp.close()
        print('%s: %d cambian' % (pak, cambia))
        if cambia and not info:
            subprocess.run([sys.executable, '-u', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pak_union.py'), e, s] + op,
                           check=True, stdout=subprocess.DEVNULL)
            for f in os.listdir(s): shutil.copyfile(os.path.join(s, f), os.path.join(D, f))
        if not info: shutil.rmtree(e); shutil.rmtree(s)
    print('total: texturas por marca %s (%d por firma, no exactas); mallas fuera %s (%d); AMD: %d texturas con el logo '
          '(%d distintas, %d mallas); soportes fuera %d mallas; VRAM %+.1f KB; ficheros %d'
          % (tot['tex'], tot['aprox'], tot['mallas'], sum(tot['mallas'].values()), tot['logo'], len(hechas),
             tot['logo_mallas'], tot['soportes'], tot['vram'] / 1024, len(etapas)))
    print('volteos del logo (0 derecho, 1 espejo, 2 del reves, 3 los dos): %s' % sorted({x[5] for x in hechas.values()}))


if __name__ == '__main__':
    main()
