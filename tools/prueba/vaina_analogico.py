#!/usr/bin/env python3
"""vaina_analogico.py DIR [DIR...]: (Rev 2.15.57) el volante analogico parcial con un toque de freno corto. Lineas "VNG" de
vaina_curva.sh con un binario -DPRUEBA_VAINA -DPRUEBA_VOLANTE_FIJO=v -DPRUEBA_TOQUE_FIJO=n (gas a fondo; de 30 a 36 s el
volante fijo a v y los n primeros cuadros con freno): en esos 6 s y en los 3 s de despues, la deriva interna d46 (grados),
la guinada (grados/s), los km/h al entrar y el minimo, y lo que se mueve x (m: hacia el borde)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vaina_curva as vc
print('| pasada | volante | d46 max (grados) | guinada max (grados/s) | km/h al girar / minimo | x de / a (m) | d46 a los 3 s de soltar |')
print('|---|---|---|---|---|---|---|')
for d in sys.argv[1:]:
    a = vc.lee(d)
    if not len(a): print('| %s | sin VNG |' % d); continue
    g = a[:, 0]; on = np.nonzero(g != 0)[0]
    if not len(on): print('| %s | sin volante |' % d); continue
    i0, i1 = on[0], on[-1] + 1; j1 = min(len(a), i1 + 180)
    w = a[i0:i1]; dp = a[i1:j1]
    k = 360.0 / 65536
    print('| %s | %.1f | %.1f | %.0f | %d / %d | %.1f / %.1f | %.1f |' % (os.path.basename(d.rstrip('/')), g[i0] / 100, np.abs(w[:, 2]).max() * k,
          np.abs(w[:, 1]).max() * 0.0573, a[i0, 6], min(w[:, 6].min(), dp[:, 6].min() if len(dp) else 999), a[i0, 7] / 100, a[min(j1, len(a)) - 1, 7] / 100,
          abs(dp[-1, 2]) * k if len(dp) else float('nan')))
