#!/usr/bin/env python3
"""conv_movil.py: (Rev 2.15.69) Blost-movil, el coche del usuario (Race.glb de su paquete; datos suyos, NO van al repositorio) como
COCHEnn.DAT / COCHEnnL.DAT del port, en la ficha --ficha (14). Los dos ficheros salen iguales: tools/gdi.py los guarda una sola vez en
el GD-ROM (0,5 MB menos). Sigue el conversor de su paquete (materiales, mapa de reflejos y colores) y lo de tools/conv_bloste.py:
 - fuera lo que no se ve nunca: la carroceria del GLB lleva una segunda chapa por dentro, y un tabique y dos bandejas que cruzan el
   habitaculo (BANDEJA, TABIQUE); se mira desde VISTAS direcciones que triangulos asoman (visibles) y los demas no se mandan;
 - el cristal, una sola capa y con ALFA_CRISTAL, para que se vea al piloto y a la copiloto;
 - el habitaculo de tools/movil_cabina.py, con la aguja del velocimetro y el volante que se mueven;
 - las luces de freno (G_FRENO) sobre las lentes rojas de atras, y el velocimetro del HUD y el aviso TURBO, dibujados aqui;
 - ruedas en sus piezas de ANI1, volumenes de sombra y coche fantasma de la carroceria.
Geometria de base: "Batman Batmobile 1989 - Mini", de Dsk001 (printables.com, modelo 26987), CC BY 4.0, con los cambios del paquete del
usuario (LEEME.md) y los de esta lista. Sin emblemas de terceros.

Uso: python3 -I tools/conv_movil.py <dir con Race.glb> <salida> --donante <COCHE10.DAT> [--ficha 14] [--param <PARAM.DAT>]
Repetible: los mismos ficheros dan los mismos bytes."""
import argparse, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conv_stl_coche as csc
import conv_bloste as cb
import movil_cabina as mc
import stl_malla as sm

COLORES = dict(Trim=0x323640, Gunmetal=0x676E79, Steel=0xADB6C0, Void=0x090A11, Rubber=0x24252A, Ruby=0xB00811, Amber=0xFFE048, Core=0xFFCE66, Heat=0xFF5416)
PINTURA, CRISTAL, BRILLO, F0 = 0xFF202530, 0xFF183043, 0.76, 0.39   # (los del conversor del usuario)
ALFA_CRISTAL = 0.24
FRENO = 0xFFFF3725
RADIO_RUEDA = 0.378
MALLAS_MAX = 970
VISTAS, PASO, REJA, TOLERA = 90, 0.008, 0.014, 0.014   # direcciones desde las que se mira; m entre muestras; m por celda; m de margen
# la tapa negra bajo el parabrisas: (estas x; su alto, el del capo en su canto de atras, z -0,485); el GLB deja ahi una rendija por la que se veia el interior
TAPA = np.linspace(-.66, .66, 23)
ESCALON = (np.array([-0.027, 0.890, -0.480]), np.array([-0.027, 0.880, -0.480]))   # las dos mitades del capo se juntan a 1 cm de altura una de otra: a ras
TOBERA = (0.0, 0.38, 2.60, 0.165)        # el centro de la boca y el radio del fuego (demo/main.c MOVIL_TOBERA)


def direcciones(n):
    """n direcciones repartidas por la esfera (espiral de Fibonacci), sin las que miran muy desde abajo"""
    k = np.arange(n) + 0.5; y = 1 - 1.55 * k / n; a = np.pi * (1 + 5 ** 0.5) * k; r = np.sqrt(np.maximum(1 - y * y, 0))
    return np.stack([r * np.cos(a), y, r * np.sin(a)], 1)


def muestras(T):
    """puntos repartidos por cada triangulo (nt, 3, 3), a PASO m: (puntos, triangulo de cada uno)"""
    lado = np.sqrt(((T - np.roll(T, 1, 1)) ** 2).sum(2)).max(1); n = np.maximum(np.ceil(lado / PASO).astype(int), 2); P, q = [], []
    for m in np.unique(n):
        i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1), indexing='ij'); k = i + j <= m
        b = (np.stack([i[k], j[k], m - i[k] - j[k]], 1) + 0.02) / (m + 0.06); w = np.where(n == m)[0]
        P.append(np.einsum('kb,tbc->tkc', b, T[w]).reshape(-1, 3)); q.append(np.repeat(w, len(b)))
    return np.concatenate(P).astype(np.float32), np.concatenate(q)


def visibles(T):
    """que triangulos de T se ven, y de cara, desde alguna de las VISTAS direcciones: la chapa de dentro mira hacia dentro, y lo
    que asoma de ella a traves de la de fuera (dos manchas en la cola) es su reverso"""
    P, q = muestras(T); ve = np.zeros(len(T), bool); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    for d in direcciones(VISTAS):
        u = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(u, d)
        a = np.floor(P @ np.float32(u) / REJA).astype(np.int64); b = np.floor(P @ np.float32(v) / REJA).astype(np.int64)
        c = (a - a.min()) * (b.max() - b.min() + 1) + b - b.min(); h = P @ np.float32(d)
        z = np.full(c.max() + 1, -1e9, np.float32); np.maximum.at(z, c, h); ve[q[h > z[c] - TOLERA]] |= (n @ d > 0)[q[h > z[c] - TOLERA]]
    return ve


def dentro(T):
    """el tabique y las bandejas que cruzan el habitaculo, y el reves de la chapa de la cola, que la atravesaba 1-4 mm (dos manchas)"""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; lo, hi = T.min(1), T.max(1)
    bandeja = (np.abs(T[..., 0]).max(1) < .70) & (np.abs(n[:, 1]) > .95) & (lo[:, 1] > .69) & (hi[:, 1] < .762) & (lo[:, 2] > -.62) & (hi[:, 2] < 1.95)
    tabique = (np.abs(n[:, 2]) > .95) & (lo[:, 2] > .30) & (hi[:, 2] < .36) & (np.abs(T[..., 0]).max(1) < .87)
    reves = (n[:, 1] < -.3) & (np.abs(T[..., 0]).max(1) < .62) & (lo[:, 1] > .60) & (lo[:, 2] > 1.0) & (hi[:, 2] < 2.25)
    return bandeja | tabique | reves


def capa_de_fuera(T):
    """el cristal del GLB son dos laminas (y unos trozos sueltos de la de dentro): se queda la pieza grande de fuera y las lunetas de los
    lados que no lleguen a taparse con ella"""
    _, q = np.unique(np.round(T.reshape(-1, 3) * 1e3).astype(int), axis=0, return_inverse=True); q = q.reshape(-1, 3); pa = np.arange(q.max() + 1)
    def raiz(x):
        while pa[x] != x: x = pa[x]
        return x
    for a, b, c in q: r = raiz(a); pa[raiz(b)] = r; pa[raiz(c)] = r
    co = np.array([raiz(a) for a in q[:, 0]]); si = np.zeros(len(T), bool)
    for r in np.unique(co):
        k = co == r; lo, hi = T[k].reshape(-1, 3).min(0), T[k].reshape(-1, 3).max(0)
        si[k] = k.sum() > 100 or lo[2] > 0.4 or hi[1] < 0.9          # (y la tira de abajo del parabrisas)
    return si


def limpia(prims, dice=print):
    """las primitivas del cuerpo sin lo que no se ve; el cristal, solo su capa de fuera. Antes, el escalon del capo (ESCALON)"""
    prims = [dict(p, P=p['P'].copy()) for p in prims]
    for p in prims:
        q = p['P'] @ cb.EJES_GLB.T; p['P'][np.linalg.norm(q - ESCALON[0], axis=1) < .004] = ESCALON[1] @ cb.EJES_GLB
    T = [(p['P'] @ cb.EJES_GLB.T)[p['F']] for p in prims]; q = np.concatenate([np.full(len(t), k) for k, t in enumerate(T)]); T = np.concatenate(T)
    cr = np.array([prims[k]['mat'] == 'Glass_Smoke' for k in q]); fuera = dentro(T); si = np.zeros(len(T), bool)
    o = np.where(~cr & ~fuera)[0]; si[o] = visibles(T[o]); si[cr] = capa_de_fuera(T[cr])
    out = [dict(p, F=p['F'][si[q == k]]) for k, p in enumerate(prims)]
    dice('carroceria: %d triangulos de %d (fuera %d del tabique y las bandejas y %d que no se ven)' % (si.sum(), len(T), fuera.sum(), (~si & ~fuera).sum()))
    return [p for p in out if len(p['F'])]


def tras_cristal(prims):
    """la chapa de los montantes que se ve a traves del cristal, sin su brillo: el reflejo la encendia entera y parecia un retazo gris claro
    junto a los asientos. La misma pintura, con la normal hacia arriba (el tono oscuro del techo)"""
    gl = np.concatenate([(p['P'] @ cb.EJES_GLB.T)[p['F']] for p in prims if p['mat'] == 'Glass_Smoke']); u, v = gl[:, 1] - gl[:, 0], gl[:, 2] - gl[:, 0]; out = []
    for p in prims:
        if p['mat'] != 'Gloss_Black_Graphite': out.append(p); continue
        T = (p['P'] @ cb.EJES_GLB.T)[p['F']]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        lo, hi = T.min(1), T.max(1); si = (np.abs(T[..., 0]).max(1) < .72) & (lo[:, 1] > .60) & (hi[:, 1] < 1.36) & (lo[:, 2] > -.45) & (hi[:, 2] < 1.15) & (np.abs(n[:, 1]) < .6)
        montante = si & (np.abs(n[:, 0]) > .7) & (np.abs(T[..., 0]).max(1) < .64) & (lo[:, 2] > .25)   # (los de atras, los dos enteros)
        for i in np.where(si & ~montante)[0]:
            ok = False
            for o in [T[i].mean(0)] + [T[i].mean(0) * .4 + T[i][k] * .6 for k in range(3)]:
                for d in (n[i], n[i] + (0, .3, -.5)):
                    h = np.cross(d, v); a = (u * h).sum(1); a = np.where(np.abs(a) < 1e-9, 1e-9, a); s = o - gl[:, 0]; r = (s * h).sum(1) / a; q = np.cross(s, u); w = (q @ d) / a; t = (v * q).sum(1) / a
                    ok = ok or bool(((r >= 0) & (w >= 0) & (r + w <= 1) & (t > .002) & (t < 1.6)).any())
            si[i] = ok
        F = p['F']; out.append(dict(p, F=F[~si])); q = F[si].reshape(-1)
        if len(q): out.append(dict(p, P=p['P'][q], N=np.tile(np.array([0., 1, 0]) @ cb.EJES_GLB, (len(q), 1)), uv=p['uv'][q], F=np.arange(len(q)).reshape(-1, 3)))
        print('tras el cristal, sin brillo: %d triangulos' % si.sum())
    return out


def alto_en(prims, xs, z):
    """la altura de la chapa vista desde arriba en (x, z)"""
    T = np.concatenate([(p['P'] @ cb.EJES_GLB.T)[p['F']] for p in prims if p['mat'] == 'Gloss_Black_Graphite']); out = []
    a, u, v = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; d = u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]; d = np.where(np.abs(d) < 1e-9, np.inf, d)
    for x in xs:
        p, q = x - a[:, 0], z - a[:, 2]; r = (p * v[:, 2] - q * v[:, 0]) / d; s = (u[:, 0] * q - u[:, 2] * p) / d
        k = (r >= 0) & (s >= 0) & (r + s <= 1) & np.isfinite(d); out.append(float((a[:, 1] + r * u[:, 1] + s * v[:, 1])[k].max()))
    return out


def reflejos():
    """el mapa de entorno del conversor del usuario (128 x 128)"""
    y, x = np.mgrid[-1:1:128j, -1:1:128j]
    e = np.clip(.09 + .2 * (y < 0) + .57 * np.exp(-((y + .34 + .15 * x ** 2) / .15) ** 2) + .32 * np.exp(-((y - .28) / .065) ** 2) + .12 * x, 0, 1)
    return np.uint8(np.dstack((e * .86, e * .92, e, 0 * x + 1)) * 255)


def velocimetro(n=128):
    """la esfera del HUD: la de conv_bloste.velocimetro en ambar (dibujo propio; la misma escala, que es la que enciende la demo)"""
    a = cb.velocimetro(n).astype(float); r, v, b = a[..., 0].copy(), a[..., 1].copy(), a[..., 2].copy()
    rojo = np.clip((r - (v + b) / 2) / 160.0, 0, 1); luz = np.maximum(r, np.maximum(v, b))
    for k, c in enumerate((1.0, 0.66, 0.16)): a[..., k] = a[..., k] * (1 - rojo) + luz * c * rojo
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


def rotulo():
    """el aviso del HUD con el turbo: TURBO, de blanco a ambar"""
    a = cb.rotulo_ariete(texto='TURBO').astype(float); s = np.clip((a[..., 0] - a[..., 1]) / 223.0, 0, 1)
    a[..., 1] += s * 150; return np.clip(np.round(a), 0, 255).astype(np.uint8)


def construye(nodos, D):
    from modelo import codifica16
    from conv_delorean import junta_tiras
    import conv_coche as cc
    Sa = csc.Sal(); e = codifica16(reflejos(), 1)
    t_env = Sa.textura(('env', 0), 128, 128, 1, 0, e); t_env2 = Sa.textura(('env', 2), 128, 128, 1, 2, e)
    t_vel = Sa.textura_rgba('velocimetro', velocimetro(), 2, 2); t_rot = Sa.textura_rgba('turbo', rotulo(), 2, 2); assert t_rot == t_vel + 1
    pz = D['pz'].copy(); cuerpo = [n for n in nodos if n['nombre'].startswith('Body')][0]; ruedas = [n for n in nodos if n is not cuerpo]; piv = {}
    for k in range(4):                                              # las del donante (su orden en ANI1), por el lado y delante / detras
        s = np.sign(D['pz'][csc.P_RUEDA + k][[0, 2]])
        for n in ruedas:
            c = cb.EJES_GLB @ n['t']
            if (np.sign(c[[0, 2]]) == s).all(): piv[k] = (n, c)
    assert len(piv) == 4 == len(ruedas)
    for k, (_, c) in piv.items(): pz[csc.P_PINZA + k][:3] = pz[csc.P_RUEDA + k][:3] = c
    stats = dict(tri=0)
    def mete(prims, pieza):
        for p in prims:
            mat = p['mat']; P, N, uv, F = cb.suelda(p['P'] @ cb.EJES_GLB.T, p['N'] @ cb.EJES_GLB.T, p['uv'] * 0, p['F']); stats['tri'] += len(F)
            T = [tuple(int(i) for i in t) for t in F]
            for q in min((sm.tiras(T, giro=g) for g in (True, False)), key=lambda x: sum(len(s) for s in x) + 2 * len(x)):
                q = list(q); Pl, Nl = P[q], N[q]
                if mat == 'Glass_Smoke':
                    Sa.malla(2, t_env2, Pl, (csc.ESP_CRISTAL & 0xFFFFFF) | int(round(ALFA_CRISTAL * 255)) << 24, np.zeros((len(q), 2)), pieza=pieza, esp=(2, -1, csc.FIJO_CRISTAL), N=Nl)
                elif mat == 'Gloss_Black_Graphite': Sa.malla(0, t_env, Pl, csc.ESP_PINTURA, np.zeros((len(q), 2)), pieza=pieza, esp=(2, 0, 0), N=Nl)
                else:
                    c = COLORES[mat]; luz = 1.0 if mat in ('Core', 'Heat') else .64 + .36 * np.maximum(0, Nl @ csc.LUZ); rgb = np.full(len(q), 0xFF000000, np.uint32)
                    for b in (0, 8, 16): rgb |= np.uint32(luz * ((c >> b) & 255)) << b
                    Sa.malla(0, -1, Pl, rgb, pieza=pieza)
                    if mat == 'Ruby': Sa.malla(0, -1, Pl + (0, 0, .005), FRENO, pieza=pieza, grupo=csc.G_FRENO)
    cu = limpia(cuerpo['prims']); mete(tras_cristal(cu), 0)
    t = np.array([[(x, y - .003, -.500), (x, y - .004, -.450), (x, y - .055, -.395)] for x, y in zip(TAPA, alto_en(cu, TAPA, -.485))])
    for a, n in ((0, (0, 1, .05)), (1, (0, .76, .65))):
        Sa.malla(0, t_env, t[:, a:a + 2].reshape(-1, 3), csc.ESP_PINTURA, np.zeros((2 * len(t), 2)), pieza=0, esp=(2, 0, 0), N=np.tile(n, (2 * len(t), 1)))
    # las ventanillas de atras, tintadas: un panel oscuro pegado por dentro. Con las dos transparentes se veia la calle a traves del
    # habitaculo, como retazos claros entre los asientos y el montante
    g = [p for p in cu if p['mat'] == 'Glass_Smoke'][0]; T = (g['P'] @ cb.EJES_GLB.T)[g['F']]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    c = T.mean(1); si = (np.abs(n[:, 0]) > .7) & (n[:, 0] * c[:, 0] > 0) & (c[:, 2] > .35) & (c[:, 2] < 1.1); print('ventanillas de atras: %d triangulos' % si.sum())
    for t_, n_ in zip(T[si], n[si]):
        for q in (t_, t_[::-1]): Sa.malla(0, -1, q - .012 * n_, np.full(3, 0xFF101216, np.uint32), pieza=0)
    for k, (n, _) in piv.items(): mete(n['prims'], csc.P_RUEDA + k)
    cab_ = mc.monta(Sa, pz)
    V = np.vstack([(p['P'] @ cb.EJES_GLB.T)[np.unique(p['F'])] for p in cu]); lo, hi = V.min(0), V.max(0)
    y, x = np.mgrid[-1:1:128j, -1:1:128j]; so = np.zeros((128, 128, 4), np.uint8); so[..., 3] = np.uint8(np.clip((1 - (x ** 6 + y ** 8)) * 3, 0, 1) * 145)
    ts = Sa.textura('s', 128, 128, 2, 2, codifica16(so, 2)); a, b, c, d = lo[0] - .06, hi[0] + .06, lo[2] - .08, hi[2] + .08
    Sa.malla(2, ts, [(a, 0, c), (b, 0, c), (a, 0, d), (b, 0, d)], 0xFFFFFFFF, [(0, 0), (1, 0), (0, 1), (1, 1)], pieza=csc.P_SOMBRA)
    ch = [p for p in cu if p['mat'] == 'Gloss_Black_Graphite']; assert len(ch) == 1
    Vg = ch[0]['P'] @ cb.EJES_GLB.T; u, i = np.unique(ch[0]['F'], return_inverse=True); Vg = Vg[u]; Fg = i.reshape(-1, 3)
    rv = [(*[float(q) for q in c], RADIO_RUEDA, .162) for _, (_, c) in sorted(piv.items())]
    svl = cc.bloque_svl(csc.volumenes(Vg, rv, 7, Fg)); gho = cc.fantasma(csc.volumenes(Vg, rv, 7, Fg, 0))[0]
    h = D['ani']; ani = struct.pack('<4sII6f', b'ANI1', 69, h[0], RADIO_RUEDA, *h[2:]) + pz.astype('<f4').tobytes()
    junta_tiras(Sa, MALLAS_MAX)
    b, info = Sa.bytes([[PINTURA] * 8, [CRISTAL] * 8], svl, ani, gho, csc.KIT_COLOR_FIJO | csc.KIT_META_SENTADOS, brillo=BRILLO, f0=F0,
                       cola=dict(cab_, animacion=cb.ANIMACION, rotulo=t_vel))
    assert info['vertices'] <= 11000 and info['mallas'] <= 1000, info
    info.update(stats); info['medidas'] = tuple(float(v) for v in (hi - lo)[[2, 0, 1]]); return b, info


def main():
    ap = argparse.ArgumentParser(description='Blost-movil (el modelo del usuario) a COCHEnn.DAT / COCHEnnL.DAT')
    ap.add_argument('entrada'); ap.add_argument('salida'); ap.add_argument('--ficha', type=int, default=14); ap.add_argument('--donante', required=True)
    ap.add_argument('--param', help='un PARAM.DAT: escribe tambien <salida>/PARAM.DAT con la vista interior de este coche')
    a = ap.parse_args()
    if a.ficha in (5, 7, 9, 10, 11, 12, 13): ap.error('la ficha %d es de otro coche' % a.ficha)
    os.makedirs(a.salida, exist_ok=True)
    if a.param: cb.OJO = mc.OJO; cb.camara(a.param, os.path.join(a.salida, 'PARAM.DAT'), mc.MODELO)
    b, info = construye(cb.lee_glb(os.path.join(a.entrada, 'Race.glb')), csc.lee_ord7(a.donante))
    for nom in ('COCHE%02d.DAT' % a.ficha, 'COCHE%02dL.DAT' % a.ficha):
        ruta = os.path.join(a.salida, nom)
        if os.path.islink(ruta): os.unlink(ruta)
        with open(ruta, 'wb') as f: f.write(b)
    print('%s (y el ligero, igual): %d bytes; %d triangulos, %d mallas, %d vertices; texturas %d KB; %.2f x %.2f x %.2f m'
          % (('COCHE%02d.DAT' % a.ficha, len(b), info['tri'], info['mallas'], info['vertices'], info['tex'] >> 10) + info['medidas']))


if __name__ == '__main__':
    main()
