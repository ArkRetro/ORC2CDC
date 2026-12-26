#!/usr/bin/env python3
"""salida_gas.py traza.txt [referencia.txt] [--linea caso cuadro0 cuadro1]: la tabla de tools/prueba/salida_gas.sh.
Con la referencia (SALIDA_GAS 0) compara los casos paso a paso: todo salvo los us y las particulas de humo vivas, que
llevan azar (su numero depende de las carreras anteriores); el primer caso, tambien el humo."""
import sys
C = 'caso f est gas ac fr rpm rpms m emb eemb v hud s x w2 w3 e2 pr d36 humo us'.split()

def lee(p):
    casos = {}; copias = {}; nom = {}
    for l in open(p, encoding='latin1'):
        t = l.split()
        if t[:1] == ['SGCASO']: nom[int(t[1])] = t[2]
        elif t[:1] == ['SG'] and len(t) == 23: copias.setdefault(int(t[1]), {}).setdefault(int(t[2]), []).append(t[1:])
    for k, d in copias.items():                                 # cada paso va tres veces: vale lo que se lee igual dos
        casos[k] = {f: q for f, v in d.items() for q in v if v.count(q) > 1 or len(v) == 1}
    N = '01_sin_gas 02_25% 03_50% 04_75% 05_100% 06_en_el_3 07_en_el_2 08_en_el_1 09_en_el_GO 10_GO+30 11_suelta 11b_suelta_225 12_con_freno 13_manual 13b_manual_GO 13c_manual_2a 13d_man_2a_GO 05b_100% 09b_en_el_GO'.split()
    for k in casos: nom.setdefault(k, N[k % 19])                # (la linea SGCASO tambien se pierde)
    print(p + ': pasos leidos por caso (de 660)', *(len(d) for d in casos.values()))
    return casos, nom

def num(fila): return dict(zip(C, map(float, fila)))

def resumen(filas):
    G = {i: num(filas[i]) for i in filas}; F = [G[i] for i in sorted(G)]
    # (un paso perdido en la consola serie: el anterior que haya)
    cerca = lambda i: next(G[j] for j in range(i, -1, -1) if j in G)
    antes = [G[i] for i in sorted(G) if i < 240]; tras = [cerca(i) for i in range(240, 660)]
    s0 = cerca(239)['s']; r = {}
    r['rpmGO'] = cerca(240)['rpm']; r['rpmmax'] = max(q['rpm'] for q in antes); r['humo'] = max(q['humo'] for q in tras[35:95])
    r['mueve'] = max(abs(q['s'] - F[0]['s']) for q in antes); r['vmax'] = max(abs(q['v']) for q in antes)
    t = [i for i, q in enumerate(tras) if q['hud'] >= 100]; r['t100'] = (t[0] + 1) / 60.2 if t else 0
    for n, k in (('m1', 60), ('m2', 120), ('m3', 181)): r[n] = tras[k]['s'] - s0 if len(tras) > k else 0
    p = [q for q in tras[:91] if q['e2'] < 0.999 and abs(q['w2']) > abs(q['pr']) and q['v'] > 0.2]
    r['pat'] = len(p); r['desl'] = max([(abs(q['w2']) - abs(q['pr'])) / abs(q['w2']) for q in p] or [0]); r['agarre'] = min([q['e2'] for q in p] or [1])
    r['salto'] = max(abs(tras[i]['s'] - tras[i - 1]['s']) for i in range(1, 10))
    r['us'] = sorted(q['us'] for q in F)[len(F) // 2]; r['usmax'] = sorted(q['us'] for q in F)[len(F) * 95 // 100]
    return r

def main():
    a = sys.argv[1:]; ca, nom = lee(a[0])
    if '--linea' in a:
        i = a.index('--linea'); k, c0, c1 = map(int, a[i + 1:i + 4]); print(' '.join(C))
        for q in range(c0, c1): print(' '.join(ca[k].get(q, [])))
        return
    print(f"{'caso':16s} rpmGO rpmmax  mueve  v antes | s a 100 |  1 s   2 s   3 s | patina desl agarre humo | us med  p95")
    for k in sorted(ca):
        r = resumen(ca[k])
        print(f"{nom[k]:16s} {r['rpmGO']:5.0f}  {r['rpmmax']:5.0f} {r['mueve']:6.4f} {r['vmax']:7.4f}  |  {r['t100']:5.2f}  | {r['m1']:4.2f} {r['m2']:5.2f} {r['m3']:5.2f} |  {r['pat']:3d}   {r['desl']:.2f}  {r['agarre']:.2f}  {r['humo']:3.0f} | {r['us']:5.0f} {r['usmax']:5.0f}")
    if len(a) > 1:
        cb, _ = lee(a[1])
        for k in sorted(set(ca) & set(cb)):
            co = sorted(set(ca[k]) & set(cb[k])); n = -1 if k == 0 else -2; d = [i for i in co if ca[k][i][:n] != cb[k][i][:n]]
            c = [C[j] for j in range(len(C) + n) if d and ca[k][d[0]][j] != cb[k][d[0]][j]]
            print(f"{nom[k]:16s} {'IGUAL en los ' + str(len(co)) + ' pasos' if not d else 'distinto desde el cuadro ' + str(d[0]) + ' (' + ' '.join(c) + '), ' + str(len(d)) + ' pasos'}")

if __name__ == '__main__': main()
