#!/usr/bin/env python3
"""sp_original_sintetico.py: (Rev 2.15.61) SOLO PARA PROBAR: un SPFE.DAT "original" (con las 10 tarjetas del frontal de OUTRUN2SP)
hecho a partir de uno ya compactado por tools/retrocars.py (el del disco: las 4 tarjetas de RetroCars). No es el original del
disco del usuario: los huecos 4..9 llevan tarjetas de relleno (la del hueco 1 sin coche ni nombre: el fondo de la tarjeta) y
sus nombres y rotulos los que quedaron en el fichero; sirve para probar tools/sp_tarjetas.py --desde-original y la demo con 5
tarjetas. El atlas de las tarjetas pasa de 256x256 a 512x512 (lo de antes arriba a la izquierda; el original es de 256x512 y aqui no
caben de otra forma) con las de relleno a la derecha, y las capas de la tira de los huecos 4..9 vuelven a dibujarse.

Uso: python3 -I tools/prueba/sp_original_sintetico.py <SPFE.DAT compactado> <salida/SPFE.DAT>"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def relleno(img, margen=8, limite=60.0):
    """la tarjeta sin coche ni nombre: lo que se aparta del fondo de su fila (mediana de las columnas de dentro) se pinta de el"""
    a = img.astype(np.float64).copy(); h, w = a.shape[:2]; op = a[..., 3] > 200
    for y in range(int(h * 0.06), h):
        xs = np.nonzero(op[y])[0]
        if len(xs) < 2 * margen + 4: continue
        dentro = xs[margen:-margen]; f = np.median(a[y, dentro, :3], axis=0)
        m = op[y] & (np.abs(a[y, :, :3] - f).sum(1) > limite); m[:xs[0] + margen] = False; m[xs[-1] - margen + 1:] = False
        a[y, m, :3] = f
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


def main():
    import retrocars_graf as rg, conv_fin as cf, modelo as mo
    ent, sal = sys.argv[1:3]
    B = rg.Banco(ent); D = B.D
    f = cf.duracion(B.A, rg.ESC_TIRA) - 10
    vis = sorted([(p['M'][2, 0], p['tex']) for p in B.piezas(rg.ESC_TIRA, f) if (p['w'], p['h']) == (82, 70)])
    peq = [t for _, t in vis]
    ocultas = [(L, ss[0]) for L, ss in B.capas_footage(rg.ESC_TIRA) if len(ss) == 1 and not B.A.a[L + 0x48] & 2]
    assert len(peq) == 4 and len(ocultas) == 6, (len(peq), len(ocultas))
    gra = [next(p['tex'] for p in B.piezas(rg.ESC_ELEGIDO, 30 * k + 10) if (p['w'], p['h']) == (122, 110)) for k in range(10)]
    ti = D.spr[peq[0]][0]; W, H, fmt, li, b = D.tex[ti]
    base_p = relleno(B.imagen(peq[1])); base_g = relleno(B.imagen(gra[1]))
    W2, H2 = 2 * W, 2 * H                                       # (el atlas, al doble en los dos lados: lo de antes arriba a la izquierda)
    at = np.zeros((H2, W2, 4), np.uint8); at[:H, :W] = D.rgba(ti)
    for si in range(len(D.spr)):
        sp = D.spr[si]
        if sp[0] == ti: D.spr[si] = (ti, sp[1], sp[2], sp[3], sp[4] / 2, sp[5] / 2, sp[6] / 2, sp[7] / 2)
    x, y, fila = W, 0, 0
    def sitio(w_, h_):
        nonlocal x, y, fila
        if x + w_ > W2: x = W; y += fila; fila = 0
        if y + h_ > H2 and x == W: pass
        r = (x, y); x += w_; fila = max(fila, h_); assert y + h_ <= H2, 'sin sitio'; return r
    for k, (L, si) in enumerate(ocultas):
        for s_, img in ((si, base_p), (gra[4 + k], base_g)):
            x0, y0 = sitio(img.shape[1], img.shape[0]); at[y0:y0 + img.shape[0], x0:x0 + img.shape[1]] = img
            sp = D.spr[s_]; D.spr[s_] = (ti, sp[1], sp[2], sp[3], x0 / W2, y0 / H2, (x0 + img.shape[1]) / W2, (y0 + img.shape[0]) / H2)
        B.raw[B.oa + L + 0x48] |= 2; B.A.a = B.A.a[:L + 0x48] + bytes([B.A.a[L + 0x48] | 2]) + B.A.a[L + 0x49:]
    D.tex[ti] = (W2, H2, fmt, li, bytes(mo.codifica16(at, fmt & 0xff)))
    B.escribe(sal); print('SPFE.DAT de prueba: 10 tarjetas (6 de relleno), atlas %d de %dx%d' % (ti, W2, H2))


if __name__ == '__main__':
    main()
