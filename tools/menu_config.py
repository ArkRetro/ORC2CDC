"""menu_config.py MENU.DAT_base MENU.DAT_nuevo salida/MENU.DAT : la pantalla PAUSA y los textos de MNU2 de un MENU.DAT
recien convertido (tools/conv_menu.py) puestos en otro MENU.DAT que no se puede rehacer desde cero.

Uso: python3 -I tools/menu_config.py <MENU.DAT de los datos> <MENU.DAT de conv_menu.py> <MENU.DAT de salida>

Por que: el MENU.DAT de los datos lleva cosas que conv_menu.py no hace (la tarjeta de SPLASH WAVE REMASTER de
tools/menu_musica.py; en el Mod, la portada de OutRunners), asi que no se puede cambiar por uno nuevo. La pantalla
PAUSA es la ultima del fichero (sus texturas, sprites, grupos, piezas y usos van al final de cada tabla): se quita la
vieja y se pone la nueva (con los rotulos de CONFIGURACION y CONTROLES de la escena 0x2C00FB y los glifos de sus
textos), corrigiendo los indices. Los textos de MNU2 que falten en el de los datos se anaden desde el nuevo (los que
ya estan no se tocan; la fuente, las tablas de coches y el progreso se quedan como estaban). Repetible: si el de los
datos ya lleva la PAUSA nueva, se cambia por la misma."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from menu_musica import Dat


def textos_mnu2(m):
    h = struct.unpack_from('<8I', m, 0)
    n, ot = h[1], h[2]
    out = {}
    for i in range(n):
        idd, lg, o = struct.unpack_from('<2HI', m, ot + 8 * i)
        out[idd] = m[o:o + lg]
    return h, out


def mezcla_mnu2(viejo, nuevo):
    """MNU2 del viejo con los textos del nuevo que no tenga"""
    h, tv = textos_mnu2(viejo); _, tn = textos_mnu2(nuevo)
    ids = list(tv) + [i for i in tn if i not in tv]
    if len(ids) == len(tv): return viejo, []
    cad = dict(tn); cad.update(tv)
    o_f, o_c, col, o_p = h[3], h[4], h[5], h[6]
    resto = viejo[o_f:]                                     # fuente, coches y progreso: tal cual, corridos
    out = bytearray(32); tab = bytearray(); dat = bytearray()
    base = 32 + 8 * len(ids)
    for i in ids:
        tab += struct.pack('<2HI', i, len(cad[i]), base + len(dat)); dat += cad[i] + b'\0'
    out += tab + dat; out += bytes((-len(out)) % 4)
    d = len(out) - o_f
    out += resto
    struct.pack_into('<4sIII', out, 0, b'MNU2', len(ids), 32, o_f + d)
    struct.pack_into('<4I', out, 16, o_c + d, col, o_p + d if o_p else 0, h[7])
    return bytes(out), [i for i in ids if i not in tv]


def pantalla(D, nombre):
    p = D.pan[D.p(nombre)]
    return dict(g0=p[1], ng=p[2], u0=p[3], nu=p[4], t0=p[5], nt=p[6], fila=p)


def quita(D, nombre):
    """quita la pantalla y lo suyo (texturas, sprites, grupos, piezas, usos, tramos) aunque detras haya cosas
    anadidas despues (la tarjeta de menu_musica.py pone grupos y usos al final), corrigiendo los indices"""
    P = pantalla(D, nombre)
    G = range(P['g0'], P['g0'] + P['ng']); U = range(P['u0'], P['u0'] + P['nu']); T = range(P['t0'], P['t0'] + P['nt'])
    for q in D.pan:
        if q is not P['fila']:
            assert not (q[1] < G.stop and G.start < q[1] + q[2]) and not (q[5] < T.stop and T.start < q[5] + q[6]), 'solapes'
    rem = lambda i, r: i - len(r) if i >= r.stop else i
    smap = {}; spr = []
    for i, x in enumerate(D.spr):
        if x[0] in T: continue
        x = list(x); x[0] = rem(x[0], T); smap[i] = len(spr); spr.append(tuple(x))
    pie = []; pri = {}
    for q in D.pie:
        if q[0] in G: continue
        q = list(q); assert q[2] in smap, 'pieza con un sprite de %s' % nombre
        q[0] = rem(q[0], G); q[2] = smap[q[2]]; pri.setdefault(q[0], len(pie)); pie.append(tuple(q))
    grp = []
    for i, g in enumerate(D.grp):
        if i in G: continue
        g = list(g); g[2] = pri.get(len(grp), len(pie)); grp.append(g)
    lay = []
    for i, u in enumerate(D.lay):
        if i in U: continue
        u = list(u); assert u[1] not in G, 'uso de otro con un grupo de %s' % nombre
        u[1] = rem(u[1], G)
        if u[2] != 0xffff: u[2] = rem(u[2], G)
        lay.append(tuple(u))
    tra = []
    for t in D.tra:
        if t[1] in U: continue
        t = list(t); t[1] = rem(t[1], U); tra.append(t)
    for q in D.pan:
        if q is P['fila']: continue
        q[1] = rem(q[1], G); q[3] = rem(q[3], U); q[5] = rem(q[5], T)
    D.pan.remove(P['fila'])
    D.tex = D.tex[:T.start] + D.tex[T.stop:]
    D.spr, D.pie, D.grp, D.lay, D.tra = spr, pie, grp, lay, tra


def pon(D, N, nombre):
    P = pantalla(N, nombre)
    s_n = [i for i, s in enumerate(N.spr) if P['t0'] <= s[0] < P['t0'] + P['nt']]
    dt = len(D.tex) - P['t0']; dg = len(D.grp) - P['g0']; du = len(D.lay) - P['u0']
    smap = {}
    for i in s_n:
        s = list(N.spr[i]); s[0] += dt; smap[i] = len(D.spr); D.spr.append(tuple(s))
    D.tex += N.tex[P['t0']:P['t0'] + P['nt']]
    for gi in range(P['g0'], P['g0'] + P['ng']):
        nom, n, pri, cnt, paso = N.grp[gi]
        nuevo_pri = len(D.pie)
        for q in N.pie[pri:pri + cnt]:
            q = list(q); assert q[0] == gi and q[2] in smap, 'pieza de %s fuera de su pantalla' % nombre
            q[0] += dg; q[2] = smap[q[2]]; D.pie.append(tuple(q))
        D.grp.append([nom, n, nuevo_pri, cnt, paso])
    for ui in range(P['u0'], P['u0'] + P['nu']):
        u = list(N.lay[ui]); u[1] += dg
        if u[2] != 0xffff: u[2] += dg
        D.lay.append(tuple(u))
    for t in N.tra:
        if P['u0'] <= t[1] < P['u0'] + P['nu']:
            t = list(t); t[1] += du; D.tra.append(t)
    f = list(P['fila']); f[1] += dg; f[3] += du; f[5] += dt
    D.pan.append(f)


def main(a):
    if len(a) != 3: raise SystemExit(__doc__)
    D = Dat(a[0]); N = Dat(a[1])
    antes = (len(D.tex), len(D.spr), len(D.grp), len(D.pie), len(D.lay))
    quita(D, 'PAUSA')
    pon(D, N, 'PAUSA')
    D.mnu2, nuevos = mezcla_mnu2(D.mnu2, N.mnu2)
    os.makedirs(os.path.dirname(os.path.abspath(a[2])), exist_ok=True)
    tam = D.escribe(a[2])
    print('menu_config: %s -> %s (%d bytes); tex/spr/grp/pie/usos %s -> %s; textos nuevos %s' % (
        a[0], a[2], tam, antes, (len(D.tex), len(D.spr), len(D.grp), len(D.pie), len(D.lay)),
        ' '.join('0x%x' % i for i in nuevos)))
    # comprobacion: se vuelve a leer y la PAUSA es la del nuevo
    E = Dat(a[2]); pe = pantalla(E, 'PAUSA'); pn = pantalla(N, 'PAUSA')
    assert [g[0] for g in E.grp[pe['g0']:]] == [g[0] for g in N.grp[pn['g0']:pn['g0'] + pn['ng']]]
    assert [g[3] for g in E.grp[pe['g0']:]] == [g[3] for g in N.grp[pn['g0']:pn['g0'] + pn['ng']]]


if __name__ == '__main__':
    main(sys.argv[1:])
