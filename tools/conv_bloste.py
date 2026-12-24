#!/usr/bin/env python3
"""conv_bloste.py: (Rev 2.15.62) BLOSTE-A, el coche del usuario (su modelo de Astra + Blender: Race.glb, Menu.glb y su atlas
Van.png; datos suyos, NO van al repositorio) como COCHEnn.DAT (menu y Salon, de Menu.glb) y COCHEnnL.DAT (carrera, de Race.glb)
del port, en la ficha --ficha. Solo cambios tecnicos sobre su geometria y su librea:
 - ejes: el GLB (Y arriba, la marcha hacia -X, el lado izquierdo +Z) a los del juego (x a los lados, y arriba, el morro en -z):
   x = -z, y = y, z = x; en metros (el GLB ya lo esta);
 - el atlas: fuera el logotipo de un tercero que llevaba (el rectangulo del rotulo grande de la parrilla y el porton, ATLAS_LOGO:
   se pinta con el negro de su fondo, sin otra marca) y la linea de arriba de la matricula (ATLAS_PLACA_LINEA) con TEXTO_PLACA
   en su color; a ATLAS_LADO px (RGB565);
 - materiales: Van (el atlas, opaco, con la luz de la demo en el color del vertice), Gloss_Black_Graphite (la pintura con el mapa
   de entorno de los demas coches: CEX2 tipo 2, ranura 0, el color de la pintura de la tabla) y Glass_Smoke (la lista translucida,
   una capa, con su alfa 0,38 en el color del vertice, despues de los opacos);
 - ruedas: Wheel_FL/FR/RL/RR, cada una en su pieza de ANI1 (8.. de tools/conv_coche.py) alrededor de su eje (gira y vira); las
   pinzas (4..7), sin malla, en el mismo eje;
 - del donante (--donante: un COCHEnn.DAT del port, el del DeLorean) solo la cabecera de ANI1, el mapa de entorno, la sombra plana
   (ajustada a la planta) y la tabla de colores (la ranura 0, la pintura negra grafito);
 - tiras con vertices reutilizados (tools/stl_malla.py tiras), volumenes de sombra y coche fantasma de la caja de cada franja.

Uso: python3 -I tools/conv_bloste.py <dir con Race.glb, Menu.glb y Van.png> <salida> --ficha N --donante <COCHEnn.DAT>
Repetible: los mismos ficheros dan los mismos bytes."""
import argparse, json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conv_stl_coche as csc
import bloste_cabina as bc
import stl_malla as sm

ATLAS_LOGO = (0, 296, 252, 386)          # x0, y0, x1, y1 en Van.png (512): el rotulo grande (rojo con canto gris) sobre negro
ATLAS_PLACA_LINEA = (262, 303, 506, 327) # la linea pequena de arriba de la matricula (amarilla sobre azul)
TEXTO_PLACA = 'RETROCARS'
ATLAS_PLACA_NOMBRE = (266, 342, 502, 400)   # (Rev 2.15.64) la linea grande de la matricula: el nombre nuevo del coche
NOMBRE_PLACA = 'BlosTeam-A'
# (Rev 2.15.64) las luces de freno (el GLB solo trae las lentes, pintadas: frenando no cambiaba nada): encima de cada lente roja de
# atras, en su plano y con su tamano, la lente encendida y su resplandor (grupo G_FRENO de CEX2: demo/main.c coche_luces)
LENTE_ROJA = (256, 420, 384, 512)        # la casilla de las lentes rojas en Van.png
FRENO_DELANTE = 0.006                    # m por fuera de la lente
FRENO_LENTE, FRENO_CENTRO, FRENO_HALO = 0xFFFF2010, 0xFFFFA080, 0xFFC01808
FRENO_RESPLANDOR = 1.3                   # veces la lente (GUIA_RENDER 3: como mucho 1,3)
ATLAS_LADO = 256
MALLAS_MAX = 1000                        # (Rev 2.15.62: las del menu del DeLorean, docs/DELOREAN.md; con 900 eran 9051 vertices, con 1000 menos)
MENU_DE_RACE = True                      # Menu.glb da 11675 vertices en tiras, mas que el tope de 11000 por coche (tools/conv_coche.py
                                         # TOPE): el del menu sale tambien de Race.glb (--menu-glb: el de Menu.glb, pasandose)
PINTURA_GRAFITO = 0xFF1C1E22             # el color de la pintura (Gloss_Black_Graphite: negro con barniz)
ALFA_CRISTAL = 0.22                      # (Rev 2.15.67; 0,38 hasta la 2.15.66) para que se vea a los ocupantes desde fuera
ANIMACION = 12                           # (Rev 2.15.67) el modelo cerrado cuyas animaciones llevan los ocupantes (las del Firebird: sin ponerse de pie)
ALTO_SOMBRA, FRANJAS_SOMBRA = 2.10, 9    # m: lo que hace sombra (el techo; sin el aleron, los focos ni las antenas) y los trozos
# (la pintura del GLB saca su color de la paleta del atlas: negro, grafito claro, el rojo de la franja, el aleron y las llantas y el
# rojo oscuro) color de la paleta (centro de la casilla, en px de Van.png) -> color de su ranura de CEX2. La 1 es la del donante
PINTURAS = (((32, 32), PINTURA_GRAFITO, 0), ((96, 32), 0xFF3A3A3E, 2), ((160, 32), 0xFFF02418, 3), ((160, 96), 0xFFB01018, 4))
BRILLO, F0 = 0.75, 0.40                  # el reflejo de la pintura en KIT1 (los Ferrari, 0,75; menos f0: el negro no se vuelve plata)
EJES_GLB = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)   # juego = EJES_GLB @ glb


def lee_glb(ruta):
    b = open(ruta, 'rb').read(); assert b[:4] == b'glTF', ruta
    n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    o = 20 + n; bn = struct.unpack('<I', b[o:o + 4])[0]; binr = b[o + 8:o + 8 + bn]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        x = np.frombuffer(binr, dt, a['count'] * k, off).reshape(a['count'], k) if k > 1 else np.frombuffer(binr, dt, a['count'], off)
        return x.astype(np.float64) if dt == '<f4' else x.astype(np.int64)
    mats = [m['name'] for m in j['materials']]
    nodos = []
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        t = np.array(nd.get('translation', [0, 0, 0]), float)
        prims = []
        for p in j['meshes'][nd['mesh']]['primitives']:
            at = p['attributes']
            prims.append(dict(mat=mats[p['material']], P=acc(at['POSITION']), N=acc(at['NORMAL']), uv=acc(at['TEXCOORD_0']), F=acc(p['indices']).reshape(-1, 3)))
        nodos.append(dict(nombre=nd['name'], t=t, prims=prims))
    return nodos


def atlas(ruta):
    """Van.png con los dos cambios (sin el logotipo; la linea de la matricula) y a ATLAS_LADO"""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(ruta).convert('RGBA'); a = np.asarray(im).copy()
    x0, y0, x1, y1 = ATLAS_LOGO; caja = a[y0:y1, x0:x1].astype(int)
    fondo = np.median(caja[:3].reshape(-1, 4), 0)                    # (la fila de arriba de la caja: el negro de la parrilla)
    caja[np.abs(caja[..., :3] - fondo[:3]).sum(-1) > 24] = fondo; a[y0:y1, x0:x1] = caja
    x0, y0, x1, y1 = ATLAS_PLACA_LINEA; z = a[y0:y1, x0:x1].astype(int)
    azul = np.median(z.reshape(-1, 4), 0); am = z[(z[..., 0] > 170) & (z[..., 1] > 140) & (z[..., 2] < 140)]
    amarillo = tuple(int(v) for v in np.median(am, 0)[:3]) if len(am) else (240, 203, 115)
    a[y0:y1, x0:x1] = azul
    nx0, ny0, nx1, ny1 = ATLAS_PLACA_NOMBRE; a[ny0:ny1, nx0:nx1] = azul
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    import fuentes
    t = 60
    while True:                                                      # (el nombre, tan grande como quepa)
        f = fuentes.cargar('DejaVuSans-Bold.ttf', t); bb = d.textbbox((0, 0), NOMBRE_PLACA, font=f)
        if bb[2] - bb[0] <= nx1 - nx0 - 6 and bb[3] - bb[1] <= ny1 - ny0 - 6: break
        t -= 1
    d.text((nx0 + (nx1 - nx0 - (bb[2] - bb[0])) / 2 - bb[0], ny0 + (ny1 - ny0 - (bb[3] - bb[1])) / 2 - bb[1]), NOMBRE_PLACA, font=f, fill=amarillo + (255,))
    f = fuentes.cargar('DejaVuSans-Bold.ttf', y1 - y0 - 4)
    bb = d.textbbox((0, 0), TEXTO_PLACA, font=f)
    d.text((x0 + (x1 - x0 - (bb[2] - bb[0])) / 2 - bb[0], y0 + (y1 - y0 - (bb[3] - bb[1])) / 2 - bb[1]), TEXTO_PLACA, font=f, fill=amarillo + (255,))
    grande = np.asarray(im)
    return np.asarray(im.resize((ATLAS_LADO, ATLAS_LADO), Image.LANCZOS)), grande


def velocimetro(n=128):
    """la esfera del velocimetro de BLOSTE-A (dibujo propio, sin datos de nadie; la escala de tools/vaina_comun.py, que es la que la
    demo enciende): redonda, negra, con las marcas y las cifras en blanco y rojo y, abajo, el hueco de la caja de cambios. RGBA"""
    from PIL import Image, ImageDraw
    import fuentes, vaina_comun as vc
    E = 4; W = n * E; c = W / 2.0; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def disco(r, **k): d.ellipse([c - r, c - r, c + r, c + r], **k)
    disco(W * 0.495, fill=(8, 8, 10, 215)); disco(W * 0.495, outline=(210, 24, 20, 255), width=2 * E)
    disco(W * 0.34, outline=(90, 14, 12, 220), width=E)
    f = fuentes.cargar('DejaVuSans-Bold.ttf', int(W * 0.075))
    for v in range(0, vc.VEL_MAX + 1, 20):
        t = np.radians(vc.VEL_A0 + (vc.VEL_A1 - vc.VEL_A0) * v / vc.VEL_MAX); g = v % 100 == 0; ct, st = np.cos(t), np.sin(t)
        r0, r1 = (W * 0.27, W * 0.33) if g else (W * 0.30, W * 0.33)
        d.line([(c + r0 * ct, c - r0 * st), (c + r1 * ct, c - r1 * st)], fill=(255, 255, 255, 255) if g else (200, 70, 60, 255), width=E * (2 if g else 1))
        if g:
            s = str(v // 100); bb = d.textbbox((0, 0), s, font=f); r = W * 0.205
            d.text((c + r * ct - (bb[2] + bb[0]) / 2, c - r * st - (bb[3] + bb[1]) / 2), s, font=f, fill=(255, 255, 255, 255))
    f2 = fuentes.cargar('DejaVuSans-Bold.ttf', int(W * 0.05)); bb = d.textbbox((0, 0), 'KM/H', font=f2)
    d.text((c - (bb[2] + bb[0]) / 2, c + W * 0.055 - bb[1]), 'KM/H', font=f2, fill=(230, 60, 50, 255))
    return np.asarray(im.resize((n, n), Image.LANCZOS), np.uint8)


def rotulo_ariete(w=256, h=32, texto='MODO ARIETE'):
    """el aviso del HUD: negrita cursiva, de blanco a rojo y contorno negro"""
    from PIL import Image, ImageDraw, ImageFilter
    import fuentes
    E = 4; W, H = w * E, h * E; f = fuentes.cargar('DejaVuSans-Bold.ttf', 25 * E)
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); bb = d.textbbox((0, 0), texto, font=f)
    d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], (H - (bb[3] - bb[1])) / 2 - bb[1]), texto, font=f, fill=255)
    m = m.transform((W, H), Image.AFFINE, (1, 0.24, -0.12 * H, 0, 1, 0), Image.BICUBIC)
    rl, bo = [np.asarray(x.resize((w, h), Image.LANCZOS)).astype(float)[..., None] / 255 for x in (m, m.filter(ImageFilter.MaxFilter(4 * E + 1)))]
    g = np.clip((np.arange(h) - h * 0.3) / (h * 0.45), 0, 1)[:, None, None]
    rel = np.array([255., 255., 255.]) * (1 - g) + np.array([255., 32., 24.]) * g
    return np.clip(np.round(np.concatenate([np.broadcast_to(rel * rl, (h, w, 3)), np.maximum(rl, bo) * 255], 2)), 0, 255).astype(np.uint8)


SOLDAR_COS = np.cos(np.radians(40.0))   # vertices en el mismo sitio y con la misma UV se juntan si sus normales no se apartan mas de esto


def suelda(P, N, uv, F):
    """(tiras mas largas) un vertice por posicion + UV (a 0,1 mm / 1/4096) y grupo de normales parecidas; la normal, la media"""
    k = np.round(np.hstack([P * 1e4, uv * 4096])).astype(np.int64)
    _, g = np.unique(k, axis=0, return_inverse=True); g = g.ravel()
    nuevo = np.full(len(P), -1); reps = []                      # (dentro de cada grupo, por normal)
    orden = np.argsort(g, kind='stable')
    for i in orden:
        for r in reps[-8:][::-1]:
            if g[r[0]] == g[i] and N[r[0]] @ N[i] >= SOLDAR_COS: nuevo[i] = r[1]; break
        else: reps.append((i, len(reps))); nuevo[i] = reps[-1][1]
    idx = np.array([r[0] for r in reps]); Nn = np.zeros((len(reps), 3))
    np.add.at(Nn, nuevo, N); Nn /= np.maximum(np.linalg.norm(Nn, axis=1), 1e-9)[:, None]
    F2 = nuevo[F]; ok = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2])
    return P[idx], Nn, uv[idx], F2[ok]


def lentes_freno(cuerpo):
    """(Rev 2.15.64) las lentes rojas de atras del GLB, en los ejes del juego: [(centro, semieje horizontal, semieje vertical, normal
    hacia fuera)]. Las de los costados (posicion) no son del freno: solo las que miran hacia atras"""
    out = []; x0, y0, x1, y1 = LENTE_ROJA
    for p in cuerpo['prims']:
        if p['mat'] != 'Van': continue
        c = p['uv'][p['F']].mean(1) * 512.0
        F = p['F'][(c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1)]
        P = (EJES_GLB @ p['P'].T).T; N = (EJES_GLB @ p['N'].T).T
        F = F[N[F].mean(1)[:, 2] > 0.8]
        for lado in (-1, 1):
            i = np.unique(F[np.sign(P[F].mean(1)[:, 0]) == lado]); q = P[i]
            if not len(i): continue
            n = N[i].mean(0); n /= np.linalg.norm(n); u = np.cross((0, 1, 0), n); u /= np.linalg.norm(u); v = np.cross(n, u)
            a, b = (q @ u), (q @ v); m = q.mean(0)
            cen = m + u * ((a.min() + a.max()) / 2 - m @ u) + v * ((b.min() + b.max()) / 2 - m @ v)
            out.append((cen, u * (a.max() - a.min()) / 2, v * (b.max() - b.min()) / 2, n))
    return out


def pon_freno(Sa, cuerpo):
    """(Rev 2.15.64) las dos luces de freno: la lente encendida (opaca, del tamano de la roja), su centro claro y el resplandor"""
    import ecto1_extras as ex
    L = lentes_freno(cuerpo); assert len(L) == 2, 'lentes de freno: %d' % len(L)
    luz = ex.textura_halo(Sa)
    for c, u, v, n in L:
        P = c + n * FRENO_DELANTE
        csc._cuad(Sa, 0, -1, [P - u + v, P + u + v, P + u - v, P - u - v], FRENO_LENTE, grupo=csc.G_FRENO)
        ex._halo(Sa, luz, P + n * 0.004, u * 0.9, v * 0.9, FRENO_CENTRO, grupo=csc.G_FRENO)
        ex._halo(Sa, luz, P + n * 0.008, u * FRENO_RESPLANDOR, v * FRENO_RESPLANDOR, FRENO_HALO, grupo=csc.G_FRENO)
    return L


def construye(nodos, D, tex_atlas, ligero, dice=print):
    Sa = csc.Sal(); quitados = [0]
    t_atlas = Sa.textura_rgba('van', tex_atlas, 0, 1)                # (RGB565, opaco)
    env = None
    for mk in sorted(D['esp']):
        tipo, ran, fijo, v0 = D['esp'][mk]
        if tipo == 2 and ran >= 0 and D['mall'][mk][6] >= 0 and D['tex'][D['mall'][mk][6]][3] == 0: env = D['mall'][mk][6]; break
    w_, h_, fmt_, _, off_, tam_ = D['tex'][env]
    t_env = Sa.textura(('env', 0), w_, h_, fmt_, 0, D['blob'][off_:off_ + tam_])
    t_env2 = Sa.textura(('env', 2), w_, h_, fmt_, 2, D['blob'][off_:off_ + tam_])
    if ligero:                                                       # (solo en carrera) el velocimetro (kit.rot) y, detras, el rotulo del MODO ARIETE
        t_vel = Sa.textura_rgba('velocimetro', velocimetro(), 2, 2); t_rot = Sa.textura_rgba('ariete', rotulo_ariete(), 2, 2)
        assert t_rot == t_vel + 1
    pz = D['pz'].copy(); cuerpo = None; ruedas = {}
    for nd in nodos:
        if nd['nombre'].startswith('Body'): cuerpo = nd
        else: ruedas[nd['nombre'].split('.')[0]] = nd
    # las ruedas del donante (su orden en ANI1) a las del GLB por el lado (x) y delante / detras (z)
    piv = {}
    for k in range(4):
        sx, sz = np.sign(D['pz'][csc.P_RUEDA + k][0]), np.sign(D['pz'][csc.P_RUEDA + k][2])
        for nom, nd in ruedas.items():
            c = EJES_GLB @ nd['t']
            if np.sign(c[0]) == sx and np.sign(c[2]) == sz: piv[k] = (nom, c)
    assert len(piv) == 4, piv
    for k, (nom, c) in piv.items():
        for b in (csc.P_PINZA, csc.P_RUEDA): pz[b + k][:3] = c
    stats = dict(tri=0, tiras=0)
    def por_pintura(prims):
        """la pintura partida por su color del atlas (PINTURAS): (primitiva, ranura)"""
        for p in prims:
            if p['mat'] != 'Gloss_Black_Graphite': yield p, 0; continue
            c = p['uv'][p['F']].mean(1) * 512.0
            k = np.argmin(np.stack([np.abs(c - np.array(q[0])).max(1) for q in PINTURAS], 1), 1)
            for i, q in enumerate(PINTURAS):
                if (k == i).any(): yield dict(p, F=p['F'][k == i]), q[2]
    def mete(prims, pieza, centro):
        for p, ranura in por_pintura(prims):
            P = (EJES_GLB @ p['P'].T).T + centro; N = (EJES_GLB @ p['N'].T).T
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; uv = p['uv']; F = p['F']
            if pieza == 0 and p['mat'] == 'Van': F, n_ = bc.quita_interior(P, F); quitados[0] += n_   # (Rev 2.15.67) los asientos y el salpicadero de bloques
            P, N, uv, F = suelda(P, N, uv, F)
            stats['tri'] += len(F)
            T = [tuple(int(i) for i in t) for t in F]
            ts = min((sm.tiras(T, giro=g) for g in (True, False)), key=lambda x: sum(len(q) for q in x) + 2 * len(x))   # (la que menos manda tras unirlas)
            for s in ts:
                stats['tiras'] += 1; s = list(s); Pl = P[s] - (pz[pieza][:3] if pieza else 0)
                if p['mat'] == 'Glass_Smoke':
                    c = (csc.ESP_CRISTAL & 0xFFFFFF) | int(round(ALFA_CRISTAL * 255)) << 24
                    Sa.malla(2, t_env2, Pl, c, np.zeros((len(s), 2)), pieza=pieza, esp=(2, -1, csc.FIJO_CRISTAL), N=N[s])
                elif p['mat'] == 'Gloss_Black_Graphite':
                    Sa.malla(0, t_env, Pl, csc.ESP_PINTURA, np.zeros((len(s), 2)), pieza=pieza, esp=(2, ranura, 0), N=N[s])
                else:
                    l = 0.55 + 0.45 * np.clip(N[s] @ csc.LUZ, 0, 1); g = np.round(l * 255).astype(np.uint32)
                    Sa.malla(0, t_atlas, Pl, 0xFF000000 | (g << 16) | (g << 8) | g, uv[s], pieza=pieza)
    mete(cuerpo['prims'], 0, np.zeros(3))
    for k, (nom, c) in piv.items(): mete(ruedas[nom]['prims'], csc.P_RUEDA + k, c)
    pon_freno(Sa, cuerpo)                                        # (Rev 2.15.64)
    cab_ = bc.monta(Sa, pz)      # (Rev 2.15.67)
    stats['quitados'] = quitados[0]
    # la sombra plana del donante, a la planta del coche
    V = np.vstack([(EJES_GLB @ p['P'].T).T for p in cuerpo['prims']]); lo, hi = V.min(0), V.max(0)
    dv = D['v']; Pd = np.stack([dv['x'], dv['y'], dv['z']], 1).astype(np.float64)
    for k, m in enumerate(D['mall']):
        if (m[7] >> 8) & 0xFF != csc.P_SOMBRA: continue
        i0, n = m[4], m[5]; P = Pd[i0:i0 + n].copy(); s0, s1 = P.min(0), P.max(0)
        for e in (0, 2): P[:, e] = lo[e] - 0.03 + (P[:, e] - s0[e]) * (hi[e] - lo[e] + 0.06) / max(s1[e] - s0[e], 1e-6)
        w2, h2, f2, l2, o2, t2 = D['tex'][m[6]] if m[6] >= 0 else (0, 0, 0, 0, 0, 0)
        ts = Sa.textura(('s', m[6]), w2, h2, f2, l2, D['blob'][o2:o2 + t2]) if m[6] >= 0 else -1
        Sa.malla(sum(1 for l in range(1, 5) if k >= D['ini'][l]), ts, P, dv['c'][i0:i0 + n], np.stack([dv['u'][i0:i0 + n], dv['v'][i0:i0 + n]], 1), pieza=csc.P_SOMBRA)
    # volumenes de sombra y fantasma: cajas por franjas de z del cuerpo
    ruedas_v = [(float(c[0]), float(c[1]), float(c[2]), 0.37, 0.12) for k, (nom, c) in sorted(piv.items())]
    # (solo la chapa, la malla cortada por franjas: con todos los vertices, las antenas, los focos del techo y la defensa hacian cajas
    # mas grandes que el coche y, al verse el volumen por encima, un recuadro oscuro delante del techo)
    ch = [p for p in cuerpo['prims'] if p['mat'] == 'Gloss_Black_Graphite']; o = np.cumsum([0] + [len(p['P']) for p in ch])
    Vg = np.vstack([(EJES_GLB @ p['P'].T).T for p in ch]); Fg = np.vstack([p['F'] + k for p, k in zip(ch, o)])
    b_ = (Vg[:, 1] <= ALTO_SOMBRA)[Fg].all(1) & (np.abs(Vg[:, 0]) <= 1.04)[Fg].all(1); Fg = Fg[b_]
    u, i = np.unique(Fg, return_inverse=True); Vg = Vg[u] * (0.98, 1.0, 1.0) - (0, 0.02, 0); Fg = i.reshape(-1, 3)
    vols = csc.volumenes(Vg, ruedas_v, FRANJAS_SOMBRA, Fg)
    import conv_coche as cc
    svl = cc.bloque_svl(vols); gho, nc, nf = cc.fantasma(csc.volumenes(Vg, ruedas_v, FRANJAS_SOMBRA, Fg, 0.0))
    cab = struct.pack('<I6f', D['ani'][0], 0.37, *D['ani'][2:])
    ani = b'ANI1' + struct.pack('<I', (4 + len(cab) + pz.nbytes + 4) // 4) + cab + pz.astype('<f4').tobytes()
    col = [[PINTURA_GRAFITO] * 8] + [list(int(x) for x in r) for r in D['col'][1:2]]
    assert len(col) == 2
    for _, c, ran in PINTURAS[1:]: assert ran == len(col); col.append([c] * 8)
    import conv_delorean as cdl                                  # (menos cabeceras: tiras opacas iguales unidas con dos vertices)
    cdl.junta_tiras(Sa, MALLAS_MAX)
    b, info = Sa.bytes(col, svl, ani, gho, csc.KIT_COLOR_FIJO | csc.KIT_META_SENTADOS, brillo=BRILLO, f0=F0,   # (Rev 2.15.67: con el piloto y la copiloto, sin KIT_OCULTA)
                       cola=dict(cab_, animacion=ANIMACION, **(dict(rotulo=t_vel) if ligero else {})))
    info.update(stats); info['largo'] = float(hi[2] - lo[2]); info['ancho'] = float(hi[0] - lo[0]); info['alto'] = float(hi[1] - lo[1])
    return b, info


OJO = bc.OJO                             # m: la vista interior (Rev 2.15.67: con su salpicadero; antes, delante del asiento y sin el)


def camara(origen, destino, modelo=4):
    """PARAM.DAT con el ojo de la vista interior de ese modelo en OJO (CAM1, como tools/ecto1_camara.py; el del Ferrari iba a 1,17 m
    y detras de los asientos). La persecucion la cambia la demo (BLOSTE_CAM). Los demas modelos, igual"""
    from stl_interior import CAM_BYTES
    with open(origen, 'rb') as f: d = bytearray(f.read())
    ini = d.index(b'TIM1', d.index(b'CAM1') + CAM_BYTES) - CAM_BYTES; assert d[ini - 4:ini] == b'CAM1', 'CAM1 desconocida'
    p = ini + 4 * 31 * 13 + 4 * 9 * (20 * 30 + modelo); antes = struct.unpack_from('<3f', d, p); struct.pack_into('<3f', d, p, *OJO)
    if os.path.islink(destino): os.unlink(destino)
    with open(destino, 'wb') as f: f.write(d)
    print('PARAM.DAT: ojo interior del modelo %d de (%.2f, %.2f, %.2f) a (%.2f, %.2f, %.2f)' % ((modelo,) + antes + OJO))


def main():
    ap = argparse.ArgumentParser(description='BLOSTE-A (el modelo del usuario) a COCHEnn.DAT / COCHEnnL.DAT')
    ap.add_argument('entrada'); ap.add_argument('salida'); ap.add_argument('--ficha', type=int, required=True); ap.add_argument('--donante', required=True)
    ap.add_argument('--atlas-png', help='guarda tambien el atlas cambiado (a 512) para mirarlo')
    ap.add_argument('--menu-glb', action='store_true', help='el COCHEnn.DAT del menu de Menu.glb (pasa del tope de vertices)')
    ap.add_argument('--param', help='un PARAM.DAT: escribe tambien <salida>/PARAM.DAT con la vista interior en el asiento del conductor')
    a = ap.parse_args()
    if a.ficha in (5, 7, 9, 10, 11, 12): ap.error('la ficha %d es de otro coche' % a.ficha)
    D = csc.lee_ord7(a.donante)
    tex, grande = atlas(os.path.join(a.entrada, 'Van.png'))
    if a.atlas_png:
        from PIL import Image; Image.fromarray(grande).save(a.atlas_png)
    os.makedirs(a.salida, exist_ok=True)
    if a.param: camara(a.param, os.path.join(a.salida, 'PARAM.DAT'))
    menu = 'Menu.glb' if a.menu_glb or not MENU_DE_RACE else 'Race.glb'
    for glb, nom, lig in ((menu, 'COCHE%02d.DAT' % a.ficha, False), ('Race.glb', 'COCHE%02dL.DAT' % a.ficha, True)):
        b, info = construye(lee_glb(os.path.join(a.entrada, glb)), D, tex, lig)
        ruta = os.path.join(a.salida, nom)
        if os.path.islink(ruta): os.unlink(ruta)
        with open(ruta, 'wb') as f: f.write(b)
        print('%s: %d bytes; %d triangulos en %d tiras, %d mallas, %d vertices; texturas %d KB; %.2f x %.2f x %.2f m'
              % (nom, len(b), info['tri'], info['tiras'], info['mallas'], info['vertices'], info['tex'] >> 10, info['largo'], info['ancho'], info['alto']))


if __name__ == '__main__':
    main()
