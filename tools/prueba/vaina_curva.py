#!/usr/bin/env python3
"""vaina_curva.py dir [dir ...] [--png salida.png]: (Rev 2.15.51) mide las lineas VNG de tools/prueba/vaina_curva.sh: con el
volante a 0, la guinada del coche en recta y en las curvas de la carretera (mrad/s; con la correccion por la carretera el
coche gira con ella sin tocar el mando), d46 / d48 y d4a (la deriva que pide la carretera); con el volante a 0,5, lo mismo.
Con --png, las graficas de guinada y giro de la carretera de cada carpeta."""
import os, sys
import numpy as np

def lee(d):
    v = []
    for l in open(os.path.join(d, 'flycast.txt'), 'rb').read().decode('latin1').splitlines():
        k = l.find('VNG ')
        if k < 0: continue
        try: x = [int(t) for t in l[k + 4:].split()]
        except ValueError: continue
        if len(x) == 8: v.append(x)
    return np.array(v, float).reshape(-1, 8)

def mide(d):
    a = lee(d)
    if not len(a): return None
    g, w, d46, d48, d4a, wr, kmh = a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4], a[:, 5], a[:, 6]
    out = {}
    for nom, sel in (('volante 0, curva (|giro carretera| > 20 mrad/s)', (g == 0) & (np.abs(wr) > 20) & (kmh > 100)),
                     ('volante 0, recta (|giro carretera| < 5)', (g == 0) & (np.abs(wr) < 5) & (kmh > 100)),
                     ('volante 0,5', (g == 50) & (kmh > 100))):
        if sel.sum() < 10: out[nom] = None; continue
        # la guinada que sigue a la carretera: pendiente de guinada frente al giro de la carretera
        k = float(np.polyfit(wr[sel], w[sel], 1)[0]) if np.ptp(wr[sel]) > 1 else float('nan')
        out[nom] = dict(n=int(sel.sum()), guinada_media=float(np.mean(np.abs(w[sel]))), giro_carretera=float(np.mean(np.abs(wr[sel]))),
                        sigue=k, d46=float(np.mean(np.abs(d46[sel]))), d4a=float(np.mean(np.abs(d4a[sel]))))
    return out, a

def main():
    a = sys.argv[1:]; png = None
    if '--png' in a: i = a.index('--png'); png = a[i + 1]; del a[i:i + 2]
    datos = []
    for d in a:
        r = mide(d)
        if r is None: print(d, ': sin VNG'); continue
        out, arr = r; datos.append((d, arr))
        print(d)
        for k, v in out.items():
            print('   %s: %s' % (k, '-' if v is None else 'n %d, |guinada| %.0f mrad/s, |giro carretera| %.0f, guinada/giro carretera %.2f, |d46| %.0f, |d4a| %.0f'
                  % (v['n'], v['guinada_media'], v['giro_carretera'], v['sigue'], v['d46'], v['d4a'])))
    if png and datos:
        from PIL import Image, ImageDraw
        W, H = 1200, 220 * len(datos); im = Image.new('RGB', (W, H), (250, 250, 250)); dr = ImageDraw.Draw(im)
        for j, (d, arr) in enumerate(datos):
            y0 = 220 * j + 110; n = len(arr); sx = (W - 20) / max(n, 1)
            dr.text((10, 220 * j + 4), os.path.basename(d.rstrip('/')) + '  azul: guinada  rojo: giro de la carretera  verde: volante x10 (mrad/s, +-400)', fill=(0, 0, 0))
            dr.line([(10, y0), (W - 10, y0)], fill=(180, 180, 180))
            for col, serie in (((220, 40, 40), arr[:, 5]), ((30, 80, 220), arr[:, 1]), ((40, 160, 60), arr[:, 0] * 4)):
                pts = [(10 + i * sx, y0 - max(-100, min(100, v / 4.0))) for i, v in enumerate(serie)]
                if len(pts) > 1: dr.line(pts, fill=col, width=1)
        im.save(png)

if __name__ == '__main__':
    main()
