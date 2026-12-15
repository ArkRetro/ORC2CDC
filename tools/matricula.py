#!/usr/bin/env python3
"""matricula.py: la misma matricula en todos los coches del jugador (DESVIACION pedida por el usuario; docs/PARIDAD.md,
"Matricula BL-05-TE (DESVIACION pedida por el usuario)").

 matricula.py entrada/ salida/ [--texto "BL-05-TE"] [--hoja hoja.png] [--info]
   Lee los COCHEnn.DAT y COCHEnnL.DAT (ORD7) de entrada/ y escribe en salida/ los que cambian (con --info no escribe).
   Solo los coches del jugador: ni el trafico (TRAFn) ni los rivales (RCnn) se tocan.

Como:
 1. La matricula: las texturas apaisadas (ancho >= 2 x alto) que usan mallas pequenas y planas (de 0,3 a 0,7 m de
    ancho, de 0,06 a 0,25 m de alto, menos de 6 cm de fondo) en la parte delantera o trasera del coche (mas alla del 80 %
    de su z minima o maxima) y que tienen una franja clara (el fondo de la matricula). En los 15 Ferrari, una por coche (la trasera).
 2. La orientacion: de las UV de esas mallas frente a su posicion (ajuste lineal u, v = f(x, y)): v crece hacia arriba
    -> la textura esta del reves (fila 0 abajo); u crece hacia la izquierda vista desde fuera -> en espejo. La imagen
    se pone derecha, se pinta y se vuelve a dejar como estaba.
 3. Se pinta: el rectangulo claro mas grande (el fondo; las franjas azules de los lados se quedan) se rellena con su
    color (mediana) y se escribe el texto con el color de la tinta (lo mas oscuro del rectangulo) en DejaVu Sans Bold
    estrechada a la caja (dibujada a 8x y reducida por promedio).
 4. Mismo formato (VQ con el mismo libro de n entradas, o 16 bits; con mipmaps si los tenia) y mismo tamano: solo se
    cambian los bytes de esa textura en su sitio; el resto del fichero queda igual (vale para el taxi de la Mod, que no
    se regenera con conv_coche). La misma textura de origen da los mismos bytes (cache por contenido; k-means sin tope
    de tiempo), asi COCHEnn y COCHEnnL siguen iguales entre si.
 5. Repetible (tools/regenera.py, entrega): un coche que ya lleva el texto no se toca. La marca esta en la propia
    textura: si pintarla otra vez apenas la cambia (menos del YA_FRAC de los texeles con mas de YA_DIF de diferencia en
    algun canal: solo el ruido de la VQ), ya estaba pintada, y el fichero entero se queda como esta (en el taxi, la
    matricula grande lo marca; pintar otra vez la de dos lineas cogeria la otra linea)."""
import os, re, sys, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import remip, aligera, vq, fuentes

# Rev 3.9.14 (win_fuentes): la fuente va en el paquete (tools/fuentes/, tools/fuentes.py); hasta la 3.9.14 era la ruta de Linux
# /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf, que en Windows no existe ("OSError: cannot open resource" en el
# paso 5 de la entrega, docs/WINDOWS_FUENTES.md). El mismo fichero (sha1 en fuentes.PAQUETE): las mismas texturas
FUENTE = 'DejaVuSans-Bold.ttf'
SS = 8                                                           # supermuestreo del texto


def planas(d, t, zr):
    """mallas de la textura t que parecen una matricula: [(indices de vertices, z media)]"""
    M, V = d['M'], d['V']; res = []
    for m in M:
        if int(m['ti']) != t or int(m['n']) < 3: continue
        i0, n = int(m['i0']), int(m['n']); p = V['p'][i0:i0 + n].astype(float)
        ex = p.max(0) - p.min(0)
        if 0.3 <= ex[0] <= 0.7 and 0.06 <= ex[1] <= 0.25 and ex[2] < 0.06 and not zr[0] * 0.8 < p[:, 2].mean() < zr[1] * 0.8:
            res.append((i0, n))
    return res


def orientacion(d, mallas):
    """(del reves, en espejo) de la textura en esas mallas"""
    V = d['V']; vr, es = [], []
    for i0, n in mallas:
        p = V['p'][i0:i0 + n].astype(float); uv = V['uv'][i0:i0 + n].astype(float)
        A = np.c_[p[:, 0], p[:, 1], np.ones(n)]
        cu, cv = np.linalg.lstsq(A, uv[:, 0], rcond=None)[0], np.linalg.lstsq(A, uv[:, 1], rcond=None)[0]
        afuera = np.sign(p[:, 2].mean())                         # +z o -z; ejes de mano izquierda (los del juego):
        vr.append(cv[1] > 0); es.append(cu[0] * afuera < 0)      # desde fuera, la derecha es afuera * x
    return bool(np.mean(vr) > .5), bool(np.mean(es) > .5)


def caja_clara(a):
    """(x0, y0, x1, y1) del rectangulo claro mas grande (fondo de la matricula) o None"""
    c = a[..., :3].astype(int); h, w = c.shape[:2]
    claro = (c.min(-1) > 150) & (c.max(-1) - c.min(-1) < 60)
    def tramo(f, umbral):
        ok = f > umbral; mejor, i = None, 0
        while i < len(ok):
            if ok[i]:
                j = i
                while j < len(ok) and ok[j]: j += 1
                if mejor is None or j - i > mejor[1] - mejor[0]: mejor = (i, j)
                i = j
            else: i += 1
        return mejor
    ys = tramo(claro[:, w // 4:3 * w // 4].mean(1), 0.25)
    if ys is None: return None
    sat = (c.max(-1) - c.min(-1) >= 60)[ys[0]:ys[1]]             # franjas de color (azul) y bordes oscuros fuera
    xs = tramo(np.where(sat.mean(0) < 0.6, claro[ys[0]:ys[1]].mean(0), 0), 0.15)
    if xs is None or xs[1] - xs[0] < w // 2 or ys[1] - ys[0] < h // 2: return None
    return xs[0], ys[0], xs[1], ys[1]


def pinta(a, texto):
    """imagen derecha (h, w, 4) -> la misma con el texto nuevo, o None si no tiene fondo claro"""
    from PIL import Image, ImageDraw
    cj = caja_clara(a)
    if cj is None: return None
    x0, y0, x1, y1 = cj
    if a.shape[1] < 3 * a.shape[0]:                              # 2:1 (las del taxi): si hay dos lineas de texto,
        lr = a[y0:y1, x0:x1, :3].astype(float) @ [0.3, 0.59, 0.11]   # solo la mayor (la pequena en rojo se queda)
        filas = list((lr < 150).mean(1) > 0.03) + [False]; tramos, i0 = [], None
        for i, f in enumerate(filas):
            if f and i0 is None: i0 = i
            elif not f and i0 is not None:
                if i - i0 >= 2: tramos.append((i0, i))
                i0 = None
        if len(tramos) > 1:
            t0, t1 = max(tramos, key=lambda r: r[1] - r[0]); y0, y1 = y0 + max(t0 - 1, 0), min(y1, y0 + t1 + 1)
    reg = a[y0:y1, x0:x1, :3].reshape(-1, 3).astype(float)
    lum = reg @ [0.3, 0.59, 0.11]
    if not 0.05 <= (lum < 110).mean() <= 0.6: return None      # sin texto oscuro: no es una matricula (cielo, cromados)
    tinta_f = (a[y0:y1, x0:x1, :3].astype(float) @ [0.3, 0.59, 0.11]) < 110
    if np.abs(np.diff(tinta_f.astype(int), axis=1)).sum(1).max() < 8: return None   # sin letras (reflejos)
    fondo = np.median(reg[lum >= np.percentile(lum, 50)], 0)
    tinta = np.median(reg[lum <= np.percentile(lum, 8)], 0)
    if (fondo @ [0.3, 0.59, 0.11]) - (tinta @ [0.3, 0.59, 0.11]) < 60: tinta = np.array([20.0, 20, 20])
    W, H = (x1 - x0) * SS, (y1 - y0) * SS
    f = fuentes.cargar(FUENTE, 100)                                # (cache: una sola vez por proceso)
    bb = f.getbbox(texto); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    m = Image.new('L', (tw + 8, th + 8)); ImageDraw.Draw(m).text((4 - bb[0], 4 - bb[1]), texto, font=f, fill=255)
    alto = int(round(H * 0.72)); ancho = min(int(round(W * 0.90)), int(round((tw + 8) * alto / (th + 8) * 0.85)))
    m = m.resize((ancho, alto), Image.LANCZOS)
    lienzo = Image.new('L', (W, H)); lienzo.paste(m, ((W - ancho) // 2, (H - alto) // 2))
    k = np.asarray(lienzo.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    b = a.copy()
    b[y0:y1, x0:x1, :3] = np.clip(np.rint(fondo * (1 - k) + tinta * k), 0, 255).astype(np.uint8)
    return b


def codifica(a, w, h, fmt, original):
    """bytes de la textura en el mismo formato y del mismo tamano que original"""
    pf = fmt & 0xff
    if fmt & 0x200:
        niv = remip.niveles(a, pf)                               # (de 1x1 a la base)
        if fmt & 0x100:
            n = ((fmt >> 16) & 0xff) + 1; dd, _ = vq.codifica_mip(niv, pf, n, tiempo=1e9)
        else:
            from modelo import twiddle
            dd = original[:6]
            for x in niv:
                P = np.zeros((x.shape[0] * x.shape[1], 4)); P[twiddle(x.shape[1], x.shape[0]).ravel()] = x.reshape(-1, 4)
                dd += vq._cuantifica(P, pf)[0].tobytes()
    elif fmt & 0x100:
        n = ((fmt >> 16) & 0xff) + 1; dd, _ = vq.codifica(a, pf, n, tiempo=1e9)
    else:
        dd = vq._cuantifica(vq._twiddled(a.astype(float)), pf)[0].tobytes()
    if len(dd) > len(original): raise ValueError('la textura nueva no cabe (%d > %d)' % (len(dd), len(original)))
    return dd + bytes(original[len(dd):])


CACHE = {}
YA_DIF, YA_FRAC = 40, 0.01                                       # (pintada otra vez: ~0 %; sin pintar: del 16 al 34 %)


def ya_pintada(der, texto):
    p = pinta(der, texto)
    if p is None: return False
    return (np.abs(p[..., :3].astype(int) - der[..., :3].astype(int)).max(-1) > YA_DIF).mean() < YA_FRAC


def trata(b, texto, nombre='', info=None):
    """bytes de un COCHE -> (bytes nuevos o None, [(textura, del reves, espejo, antes, despues)])"""
    d = remip.parte(b); zr = (float(d['V']['p'][:, 2].min()), float(d['V']['p'][:, 2].max())); b0 = d['blob0']
    nb = bytearray(b); hechas = []
    for t, (w, h, fmt, li, off, tam) in enumerate(d['texs']):
        try: r = _textura(b, d, zr, b0, t, w, h, fmt, off, tam, texto)
        except Exception as e:                                   # (el registro dice que coche y que textura)
            e.add_note('matricula.py: %s, textura %d (%dx%d, formato 0x%x)' % (nombre or '?', t, w, h, fmt)); raise
        if r == 'ya': return None, 'ya'
        if r is None: continue
        hechas.append(r[0]); nb[b0 + off:b0 + off + tam] = r[1]
    return (bytes(nb) if hechas else None), hechas


def _textura(b, d, zr, b0, t, w, h, fmt, off, tam, texto):
    """una textura de un coche: None (no es la matricula), 'ya' (ya pintada) o (fila de hechas, bytes nuevos)"""
    if w < 2 * h: return None
    mallas = planas(d, t, zr)
    if not mallas: return None
    orig = bytes(b[b0 + off:b0 + off + tam])
    a = aligera.base(orig, w, h, fmt)
    rev, esp = orientacion(d, mallas)
    der = a[::-1] if rev else a
    der = der[:, ::-1] if esp else der
    if ya_pintada(np.ascontiguousarray(der), texto): return 'ya'
    clave = hashlib.sha1(orig + bytes([rev, esp]) + texto.encode() + str((w, h, fmt)).encode()).digest()
    if clave not in CACHE:
        p = pinta(np.ascontiguousarray(der), texto)
        if p is None: CACHE[clave] = None
        else:
            q = p[:, ::-1] if esp else p
            q = np.ascontiguousarray(q[::-1] if rev else q)
            CACHE[clave] = (codifica(q, w, h, fmt, orig), p, np.ascontiguousarray(der))
    r = CACHE[clave]
    if r is None: return None
    return (t, rev, esp, r[2], aligera.base(r[0], w, h, fmt)[::-1 if rev else 1][:, ::-1 if esp else 1], len(mallas)), r[0]


def main():
    a = sys.argv[1:]; texto = 'BL-05-TE'; hoja = None; solo_info = '--info' in a
    if '--texto' in a: i = a.index('--texto'); texto = a[i + 1]; del a[i:i + 2]
    if '--hoja' in a: i = a.index('--hoja'); hoja = a[i + 1]; del a[i:i + 2]
    a = [x for x in a if x != '--info']
    if len(a) != 2: raise SystemExit(__doc__)
    E, D = a
    if not solo_info: os.makedirs(D, exist_ok=True)
    filas = []
    for f in sorted(os.listdir(E)):
        if not re.fullmatch(r'COCHE\d\dL?\.DAT', f): continue
        with open(os.path.join(E, f), 'rb') as fp: b = fp.read()
        if b[:4] != b'ORD7': continue
        print('%s: ...' % f, flush=True)                         # (si falla, el registro dice en que coche)
        nb, hechas = trata(b, texto, f)
        if hechas == 'ya': print('%s: ya lleva %s' % (f, texto)); continue
        for t, rev, esp, antes, despues, nm in hechas:
            print('%s: textura %d %dx%d, %d malla(s), %s%s' % (f, t, antes.shape[1], antes.shape[0], nm,
                  'del reves' if rev else 'derecha', ', en espejo' if esp else ''))
            filas.append((f, t, antes, despues))
        if not hechas: print('%s: sin matricula' % f)
        if nb is not None and not solo_info:
            with open(os.path.join(D, f), 'wb') as fp: fp.write(nb)
    if hoja and filas:
        from PIL import Image, ImageDraw
        A = 384; im = Image.new('RGB', (2 * A + 260, len(filas) * (A // 4 + 8)), (50, 50, 50)); dr = ImageDraw.Draw(im)
        for i, (f, t, x, y) in enumerate(filas):
            yy = i * (A // 4 + 8); dr.text((4, yy + 40), '%s t%d' % (f, t), fill=(255, 255, 0))
            for j, z in enumerate((x, y)):
                im.paste(Image.fromarray(z[..., :3]).resize((A, A // 4), Image.NEAREST), (250 + j * (A + 8), yy))
        im.save(hoja); im.close()


if __name__ == '__main__':
    main()
