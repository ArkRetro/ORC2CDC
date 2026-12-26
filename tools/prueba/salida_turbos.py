#!/usr/bin/env python3
"""salida_turbos.py traza.txt [referencia.txt] [--md]: los casos de los turbos de tools/prueba/salida_gas.sh (lineas ST): lo que el gas
de la cuenta atras deja en ellos y cada turbo tras el GO, con su duracion y sus velocidades. Con la referencia (SALIDA_GAS 0), al lado"""
import sys
C = 'f est gas fr tt paso tfr disp fase ecto ariete bcarga acarga premio hud s rpm der vx vvol'.split()

N = ('T0_gas_en_GO_pedales T1_antes_pedales T2_freno_en_cuenta T3_gas_y_freno T4_golpes_y_X T5_freno_sigue T6_gas_en_GO_barra T7_antes_barra '
     'T8_gas_en_GO_derrapa T9_antes_derrapa T10_antes_punta T11_gas_en_GO_pedales').split()
FIN = (1560, 1560, 560, 560, 560, 1200, 2100, 2100, 1200, 1200, 2700, 1560)

def lee(p):
    cop = {}; nom = {}
    for l in open(p, encoding='latin1'):
        t = l.split()
        if t[:1] == ['STCASO'] and len(t) > 11: nom[int(t[1])] = (t[2], int(t[4]), int(t[8]) / 100, int(t[10]) / 100)
        elif t[:1] == ['ST'] and len(t) == 22:
            try: v = tuple(map(int, t[1:]))
            except ValueError: continue
            cop.setdefault(v[0], {}).setdefault(v[1], []).append(v[1:])
    f = {n[1] for n in nom.values()}
    for k in cop: nom.setdefault(k, (N[k], max(f or {0}), 0, 0))    # (la linea STCASO tambien se pierde)
    r = {k: [dict(zip(C, max(set(v), key=v.count))) for f, v in sorted(d.items()) if len(v) == 1 or max(map(v.count, v)) > 1] for k, d in cop.items()}
    return {k: v for k, v in r.items() if v and v[-1]['f'] > FIN[k] - 60}, nom   # (sin los casos a medias)

def tramos(F, c, base=None):
    """[(valor, cuadro, pasos hasta el siguiente cambio)] del campo c tras el GO"""
    r = []
    for q in F:
        if q['f'] < 236: continue
        if not r or r[-1][0] != q[c]: r.append([q[c], q['f'], 0])
        r[-1][2] = q['f'] - r[-1][1]
    for a, b in zip(r, r[1:]): a[2] = b[1] - a[1]
    return r

def resumen(F):
    an = [q for q in F if q['f'] < 240]; tr = [q for q in F if q['f'] >= 240]; d0 = F[0]['disp']; o = {}
    # en la cuenta: nada armado, ni disparos, ni barras, ni vuelo, ni caza
    o['cuenta'] = 'limpia' if an and all(q['disp'] == d0 and q['tt'] <= 0 and q['tfr'] == 0 and not (q['fase'] or q['ecto'] or q['ariete'] or q['bcarga'] or q['acarga'] or q['premio']) for q in an) else 'TOCADA'
    o['rpm'] = max(q['rpm'] for q in an) if an else 0; o['disparos'] = F[-1]['disp'] - d0; o['vmax'] = max(q['hud'] for q in tr) / 100
    o['barra'] = max(max(q['bcarga'], q['acarga']) for q in tr) / 100
    for n, c in (('aceleron', 'tt'), ('vuelo', 'fase'), ('caza', 'ecto'), ('ariete', 'ariete')):
        t = [x for x in tramos(F, c) if x[0] > 0]
        if t: o[n] = ' '.join('%d@%d:%d' % tuple(x) for x in t[:14])
    return o

def main():
    a = [x for x in sys.argv[1:] if x[:2] != '--']; L = [lee(p) for p in a]
    for k in sorted(L[0][0]):
        for i, (d, nom) in enumerate(L):
            if k not in d or k not in nom: continue
            r = resumen(d[k]); n = nom[k]
            print(f"{('ahora ', 'antes ')[i]}{n[0]:22s} ficha {n[1]:2d} | cuenta {r['cuenta']} rpm max {r['rpm']:5d} | disparos {r['disparos']} vmax {r['vmax']:6.2f} barra max {r['barra']:5.1f} % | "
                  + ' | '.join('%s %s' % (x, r[x]) for x in ('aceleron', 'vuelo', 'caza', 'ariete') if x in r))

if __name__ == '__main__': main()
