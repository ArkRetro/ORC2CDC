#!/usr/bin/env python3
"""sp_tarjetas.py: (Rev 2.15.60) retoques de las tarjetas del frontal de OUTRUN2SP en un SPFE.DAT ya hecho por tools/retrocars.py
(la tira compactada: solo las tarjetas de los huecos con coche). Los datos son del usuario (su disco): no van al repositorio.

--voltea-taxi (SP_TAXI_VOLTEA): en la tarjeta del taxi (hueco 0, la pequena de la tira y la grande del elegido) el coche mira a la
derecha y en las demas a la izquierda: se voltea en horizontal SOLO el dibujo del coche, no las letras ni el marco. Como el fondo
de la tarjeta es un degradado vertical, el de cada fila sale de la mediana de sus pixeles a los lados del coche; el coche (lo
que se aparta mas de LIMITE de ese fondo, de la fila FILA0 de la tarjeta hacia abajo) se borra con ese fondo y se vuelve a poner
volteado dentro de su propio recuadro.

Uso: python3 -I tools/sp_tarjetas.py <SPFE.DAT> <salida/SPFE.DAT> --voltea-taxi [--png dir]"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

FILA0 = 0.43            # (fraccion del alto) desde aqui, la foto del coche; por encima, el nombre
LIMITE = 60.0           # distancia de color (suma de |R|,|G|,|B|) al fondo de la fila para ser coche


def tarjetas(B, n=4):
    """(hueco -> {'peq', 'gra'}) de un SPFE.DAT con la tira compactada (n tarjetas)"""
    import retrocars_graf as rg, conv_fin as cf
    f = cf.duracion(B.A, rg.ESC_TIRA) - 10
    peq = sorted([(p['M'][2, 0], p['tex']) for p in B.piezas(rg.ESC_TIRA, f) if (p['w'], p['h']) == (82, 70)])
    out = []
    for k in range(min(n, len(peq))):
        d = {'peq': peq[k][1]}
        for p in B.piezas(rg.ESC_ELEGIDO, 30 * k + 10):
            if (p['w'], p['h']) == (122, 110): d['gra'] = p['tex']
        out.append(d)
    return out


def voltea_coche(img):
    a = img.astype(np.float64).copy(); h, w = a.shape[:2]; y0 = int(h * FILA0)
    op = a[..., 3] > 200
    fondo = np.zeros((h, 3))
    for y in range(y0, h):
        xs = np.nonzero(op[y])[0]
        if len(xs) < 8: continue
        lado = np.concatenate([xs[:max(3, len(xs) // 8)], xs[-max(3, len(xs) // 8):]])
        fondo[y] = np.median(a[y, lado, :3], axis=0)
    m = np.zeros((h, w), bool)
    m[y0:] = op[y0:] & (np.abs(a[y0:, :, :3] - fondo[y0:, None, :]).sum(2) > LIMITE)
    ys, xs = np.nonzero(m)
    if not len(xs): return img
    x0, x1 = xs.min(), xs.max() + 1; ya, yb = ys.min(), ys.max() + 1
    coche = a[ya:yb, x0:x1].copy(); mc = m[ya:yb, x0:x1].copy()
    for y in range(ya, yb): a[y, x0:x1][mc[y - ya], :3] = fondo[y]
    coche = coche[:, ::-1]; mc = mc[:, ::-1]
    reg = a[ya:yb, x0:x1]; reg[mc] = coche[mc]
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(description='retoques de las tarjetas de OUTRUN2SP (SPFE.DAT)')
    ap.add_argument('entrada'); ap.add_argument('salida'); ap.add_argument('--voltea-taxi', action='store_true'); ap.add_argument('--png')
    a = ap.parse_args()
    import retrocars_graf as rg
    B = rg.Banco(a.entrada); T = tarjetas(B)
    if a.voltea_taxi:
        for c in ('peq', 'gra'):
            si = T[0][c]; antes = B.imagen(si); despues = voltea_coche(antes); B.pon(si, despues)
            if a.png:
                from PIL import Image
                os.makedirs(a.png, exist_ok=True)
                Image.fromarray(np.concatenate([antes, despues], 1)).save(os.path.join(a.png, 'taxi_%s.png' % c))
        print('SPFE.DAT: el coche de las tarjetas del taxi (hueco 0), volteado')
    if os.path.islink(a.salida): os.unlink(a.salida)
    B.escribe(a.salida)


if __name__ == '__main__':
    main()
