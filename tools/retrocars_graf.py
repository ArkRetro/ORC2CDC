#!/usr/bin/env python3
"""retrocars_graf.py: los graficos de los coches de RetroCars fuera de ELEGIR COCHE (Rev 2.15.41; lo llama
tools/retrocars.py con la tabla COCHES; docs/RETROCARS.md, "Coches de RetroCars (tabla unica)").

Todo se redibuja EN SU SITIO (el mismo rectangulo del mismo atlas; en VQ con el libro de siempre, como
tools/salon_coche.py) y las tablas de datos que dicen que cuadro o escena lleva cada modelo se cambian: ninguna textura,
sprite ni escena nuevos, y el codigo no sabe que coches hay.
 - Nombres: la fuente 14 del MENU.DAT (la letra del juego) con el relleno y el borde de cada sitio, generados aqui.
 - Fotos: el coche dibujado desde su propio modelo (COCHEnn.DAT de los datos de salida) con el visor por software de
   tools/visor_coche_ord7.py (sin imagenes de nadie).
 - SPFE.DAT (frontal de OUTRUN2SP): la tarjeta pequena de la tira, la grande del elegido, el nombre grande y el
   rotulo de la derecha de cada coche con hueco (salvo los que ya tienen la suya: 'tarjeta' False); las tarjetas de
   la tira de los huecos sin coche no se dibujan (bit de visible de sus capas a 0 en las escenas del grupo COCHE).
 - TABLERO.DAT (lista de records de la CONTRARRELOJ): el rotulo del coche (escena 0x44003A) de cada modelo (d30 del
   bloque LST1); los modelos que no son de la tabla (records de un Ferrari de antes): un rotulo FERRARI.
 - RANKSP.DAT (rankings de OUTRUN2SP): el rotulo del coche (3D0024) por modelo en un bloque 'ICO1' de 16 bytes detras
   de NOM1 (demo/nombre.c; sin el, los 10 de f_coche del original); los demas modelos, FERRARI.
 - RUTASP.DAT (mapa de la ruta de OUTRUN2SP): las 5 vistas del coche (escenas 0x34000F..18) de cada coche y el
   mapa de los 15 recorridos (TA50) del modelo, con las tablas del bloque RSP1; los modelos que no son de la tabla,
   el coche de siempre (0x340017 / 0x340009)."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ---------------------------------------------------------------- bancos SPR1 (SPFE / RANKSP / RUTASP / TABLERO)
class Banco:
    """un fichero HUD1 con el bloque SPR1 (tools/conv_sprani.py) leido con menu_musica.Dat: escenas, capas y sprites"""
    def __init__(s, ruta):
        import menu_musica as mm, conv_hud as ch
        s.D = mm.Dat(ruta); r = s.D.raw
        assert r is not None and r[:4] == b'SPR1', '%s: sin el bloque SPR1' % ruta
        (s.bk, s.ne, s.ns, s.oa, s.ta, s.ofr, s.ote, s.om, s.nm, s.oex, s.tex_) = struct.unpack_from('<11I', r, 4)
        s.A = ch.Ani(b'\0' * 4 + bytes(r[s.oa:s.oa + s.ta])); s.A.escenas = s.A.escenas[:s.ne]
        s.raw = bytearray(r)

    def extra(s): return bytes(s.raw[s.oex:s.oex + s.tex_])

    def pon_extra(s, x):
        """el bloque del conversor (NOM1, RSP1, ...) cambiado; si crece, el SPR1 tambien (va al final)"""
        fin = s.oex + s.tex_
        assert fin <= len(s.raw) and not any(s.raw[fin:]), 'el bloque extra no es lo ultimo del SPR1'
        if len(x) == s.tex_: s.raw[s.oex:fin] = x; return
        s.raw[s.oex:] = x; s.tex_ = len(x); struct.pack_into('<I', s.raw, 44, s.tex_)

    def piezas(s, k, f):
        import conv_hud as ch
        return ch.escena(s.A, k, float(f))

    def capas_footage(s, k):
        """(capa, [sprites]) de las capas de footage de la escena k"""
        import conv_sprani as cs
        out = []
        for L in cs.capas(s.A, k):
            if not s.A.a[L + 0x48] & 1: continue
            out.append((L, sorted({t for _, t, _, _, _ in cs.footage(s.A, L)})))
        return out

    def esconde_capa(s, L):
        s.raw[s.oa + L + 0x48] &= 0xfd; s.A.a = s.A.a[:L + 0x48] + bytes([s.A.a[L + 0x48] & 0xfd]) + s.A.a[L + 0x49:]

    def rect(s, si): return rect_sprite(s.D, si)

    def imagen(s, si):
        ti, (x0, y0, x1, y1) = s.rect(si); return s.D.rgba(ti)[y0:y1, x0:x1].copy()

    def pon(s, si, img): pon_sprite(s.D, si, img)

    def escribe(s, ruta):
        s.D.raw = bytes(s.raw)
        if os.path.islink(ruta): os.unlink(ruta)
        tmp = ruta + '.tmp'; n = s.D.escribe(tmp); os.replace(tmp, ruta); return n


def rect_sprite(D, si):
    ti = D.spr[si][0]; W, H = D.tex[ti][:2]; u0, v0, u1, v1 = D.spr[si][4:8]
    return ti, (int(round(u0 * W)), int(round(v0 * H)), int(round(u1 * W)), int(round(v1 * H)))


def pon_sprite(D, si, img):
    """img (RGBA del tamano del rectangulo del sprite si de D, un menu_musica.Dat) en su sitio del atlas: en VQ con el
    libro de siempre (tools/salon_coche.py vq_redibuja), si no, los texeles"""
    import modelo as mo, salon_coche as sc
    ti, r = rect_sprite(D, si); x0, y0, x1, y1 = r
    assert img.shape[:2] == (y1 - y0, x1 - x0), (img.shape, r)
    W, H, fmt, li, b = D.tex[ti]
    if fmt & 0x300:
        assert not fmt >> 16, 'VQ con libro pequeno: sin soporte'
        nb = sc.vq_redibuja(D.tex[ti], r, img.astype(float))
    else:
        a = D.rgba(ti).copy(); a[y0:y1, x0:x1] = img
        nb = bytes(mo.codifica16(a, fmt & 0xff))
        assert len(nb) == len(b)
    D.tex[ti] = (W, H, fmt, li, nb)


# ---------------------------------------------------------------- MENU.DAT: el escudo de las cabeceras
def escudos(D, dibuja, de_ref, log=print):
    """el escudo de la cabecera de las demas pantallas del menu (CABECERA_*: el del sprite de_ref de ELEGIR COCHE, ya
    cambiado por tools/retrocars.py, tiene su mismo tamano) por el escudo propio (dibuja(w, h): RGBA), en su sitio"""
    w, h = D.spr[de_ref][1:3]; hechos = []
    for si, sp in enumerate(D.spr):
        if si == de_ref or (sp[1], sp[2]) != (w, h): continue
        gs = {D.grp[p[0]][0] for p in D.pie if p[2] == si}
        if not gs or not all(g.startswith('CABECERA_') for g in gs): continue
        _, (x0, y0, x1, y1) = rect_sprite(D, si)
        pon_sprite(D, si, dibuja(x1 - x0, y1 - y0)); hechos.append((si, sorted(gs)[0]))
    log('MENU.DAT: escudo propio en las cabeceras %s' % ', '.join(g for _, g in hechos))
    return hechos


# ---------------------------------------------------------------- fotos y rotulos
def foto(ruta, w, h, yaw=-140.0, elev=15.0, ss=4, margen=1, sin_piezas=()):
    """el coche de ruta (COCHEnn.DAT) dibujado con el visor por software, recortado a lo que ocupa y escalado a caber
    en w x h (RGBA, fondo transparente); sin_piezas (Rev 2.15.61): piezas de ANI1 que no se dibujan"""
    import visor_coche_ord7 as v
    from conv_stl_coche import lee_ord7
    from PIL import Image
    m = lee_ord7(ruta); im = v.textures(m); W, H = 96 * ss, 64 * ss
    if 'COCHE08' in os.path.basename(ruta) and any(t[2] & 0x4000 for t in m['tex']): return foto_moto(m, im, w, h, yaw, elev, ss, margen)   # (Rev 2.15.79)
    if 'COCHE14' in os.path.basename(ruta): im = v.como_el_juego(m, im)   # (Rev 2.15.70)
    if os.path.basename(ruta).startswith('COCHE14'): sin_piezas = tuple(sin_piezas) + (13,)   # (Rev 2.15.69) sin los montantes de la vista interior
    if sin_piezas: m['mall'] = [r if (r[7] >> 8) & 255 not in sin_piezas else tuple(r[:5]) + (0,) + tuple(r[6:]) for r in m['mall']]
    fondo = np.array([52, 59, 65], np.uint8)
    a = np.asarray(v.view(m, im, yaw, elev, W, H, 22 * ss)); al = np.any(a != fondo, -1)
    ys, xs = np.nonzero(al)
    rgba = np.dstack([a, (al * 255).astype(np.uint8)])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    img = Image.fromarray(rgba, 'RGBA')
    k = min((w - 2 * margen) / img.width, (h - 2 * margen) / img.height)
    img = img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)
    return np.asarray(img, np.uint8)


def foto_moto(m, im, w, h, yaw, elev, ss, margen):
    """(Rev 2.15.79) BlostKira Bike: con el casco (sin el pelo), mas cerca, y con el contorno de tinta, que el visor no sabe dibujar (no
    descarta caras): la silueta agrandada"""
    import visor_coche_ord7 as v
    from PIL import Image, ImageFilter
    m = dict(m); m['mall'] = [tuple(r[:5]) + (0,) + tuple(r[6:]) if (r[7] >> 8) & 255 in (3, 12) or (r[6] >= 0 and m['tex'][r[6]][2] & 0x4000) else r for r in m['mall']]
    W, H = 80 * ss, 64 * ss; fondo = np.array([52, 59, 65], np.uint8); a = np.asarray(v.view(m, im, yaw, elev, W, H, 30 * ss))
    al = np.any(a != fondo, -1); g = Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * max(1, ss // 2) + 1)); b = np.asarray(g) > 0
    a = np.where(al[..., None], a, np.array([20, 12, 26], np.uint8)); ys, xs = np.nonzero(b)
    img = Image.fromarray(np.dstack([a, (b * 255).astype(np.uint8)])[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 'RGBA')
    k = min((w - 2 * margen) / img.width, (h - 2 * margen) / img.height)
    return np.asarray(img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS), np.uint8)


SP_TAXI_VOLTEA = True                # (Rev 2.15.61) la tarjeta del taxi en OUTRUN2SP con el coche mirando a la izquierda, como los demas
TARJ_FILA0, TARJ_LIMITE = 0.43, 60.0 # desde que fila (fraccion del alto) va la foto del coche; distancia de color al fondo para ser coche


def voltea_coche(img):
    """(Rev 2.15.60-61) el dibujo del coche de una tarjeta, volteado en horizontal (ni las letras ni el marco): el fondo de cada fila
    (un degradado vertical) es la mediana de sus pixeles de los lados; el coche (lo que se aparta mas de TARJ_LIMITE de ese fondo,
    de TARJ_FILA0 hacia abajo) se borra con el y se pone volteado en su recuadro"""
    a = img.astype(np.float64).copy(); h, w = a.shape[:2]; y0 = int(h * TARJ_FILA0); op = a[..., 3] > 200
    fondo = np.zeros((h, 3))
    for y in range(y0, h):
        xs = np.nonzero(op[y])[0]
        if len(xs) < 8: continue
        lado = np.concatenate([xs[:max(3, len(xs) // 8)], xs[-max(3, len(xs) // 8):]]); fondo[y] = np.median(a[y, lado, :3], axis=0)
    m = np.zeros((h, w), bool); m[y0:] = op[y0:] & (np.abs(a[y0:, :, :3] - fondo[y0:, None, :]).sum(2) > TARJ_LIMITE)
    ys, xs = np.nonzero(m)
    if not len(xs): return img
    x0, x1 = xs.min(), xs.max() + 1; ya, yb = ys.min(), ys.max() + 1
    coche = a[ya:yb, x0:x1].copy(); mc = m[ya:yb, x0:x1].copy()
    for y in range(ya, yb): a[y, x0:x1][mc[y - ya], :3] = fondo[y]
    reg = a[ya:yb, x0:x1]; reg[mc[:, ::-1]] = coche[:, ::-1][mc[:, ::-1]]
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


def mira_a_la_izquierda(img):
    """(Rev 2.15.61) el coche de la tarjeta del taxi mira a la izquierda: sus pilotos (los pixeles rojos: la trasera) quedan a la
    derecha del centro de lo amarillo (la carroceria). Para no voltearlo dos veces (sp_tarjetas.py --voltea-taxi sobre un disco
    ya hecho). Sin rojo o sin amarillo, se da por bueno"""
    a = img.astype(np.int32); h = a.shape[0]; r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    abajo = np.zeros(a.shape[:2], bool); abajo[int(h * TARJ_FILA0):] = True
    rojo = abajo & (al > 200) & (r > 150) & (g < 90) & (b < 90)
    amarillo = abajo & (al > 200) & (r > 170) & (g > 140) & (b < 90)
    if rojo.sum() < 2 or amarillo.sum() < 20: return True
    return np.nonzero(rojo)[1].mean() > np.nonzero(amarillo)[1].mean()


VAINA_CERCA = 0.70 * 0.85 * 0.85     # (Rev 2.15.61) comun/vaina.h VAINA_CABINA_CERCA (VAINA_HUECO_85 y VAINA_HUECO_72)


def foto_vaina(ruta, w, h, yaw=-155.0, elev=18.0, ss=6, margen=1):
    """(Rev 2.15.61) la vaina (COCHE09.DAT, el modelo del menu) como foto(), con lo que la demo pone en el juego: la cabina
    acercada a los motores (el hueco de VAINA_CERCA, como demo/main.c vaina_matrices: dz = (1 - cerca) (morro - 1,00 e)),
    los dos cables (tools/vaina_comun.py CABLE_MOTOR -> CABLE_CABINA) y el arco entre los motores (zigzag cian y blanco). Un 3/4
    mas de frente que los coches (-155 grados, como la vaina es larga y estrecha, para que llene la tarjeta como ellos) y a 6x"""
    import visor_coche_ord7 as v, vaina_comun as vc
    from conv_stl_coche import lee_ord7
    from PIL import Image, ImageDraw
    m = lee_ord7(ruta); im = v.textures(m); W, H = 96 * ss, 64 * ss
    e = float(m['pz'][vc.P_CABINA][2]) / vc.CABINA_C[2]               # la escala del modelo (la del menu)
    f0 = float(m['pz'][vc.P_CABINA][2]) - 0.92 * e; dz = (1.0 - VAINA_CERCA) * (f0 - 1.0 * e)
    # (las piezas de la vaina van en coordenadas del coche, no alrededor de su pivote: sin sumarlo; la cabina, dz adelante)
    m['pz'] = np.zeros_like(m['pz']); m['v'] = m['v'].copy()
    for r in m['mall']:
        if (r[7] >> 8) & 255 == vc.P_CABINA: m['v']['z'][r[4]:r[4] + r[5]] -= dz
    fondo = np.array([52, 59, 65], np.uint8); escala = 22 * ss
    a = np.asarray(v.view(m, im, yaw, elev, W, H, escala)).copy()
    ya, el = np.radians([yaw, elev]); der = np.array([np.cos(ya), 0, -np.sin(ya)])
    ojo = np.array([np.sin(ya) * np.cos(el), np.sin(el), np.cos(ya) * np.cos(el)]); arriba = np.cross(ojo, der)
    def pr(p):
        q = np.asarray(p, float) - np.array([0, .64, 0]); return (W / 2 + q @ der * escala, H / 2 - q @ arriba * escala)
    img = Image.fromarray(a); d = ImageDraw.Draw(img)
    for (mx, my, mz), (cx, cy, cz) in zip(vc.CABLE_MOTOR, vc.CABLE_CABINA):
        d.line([pr((mx * e, my * e, mz * e)), pr((cx * e, cy * e, cz * e - dz))], fill=(24, 24, 28), width=max(1, ss // 2))
    (x0, y0, z0), (x1, y1, z1) = vc.CABLE_MOTOR; n = 9
    pts = [pr(((x0 + (x1 - x0) * k / n) * e, (y0 + (0.10 if k % 2 else -0.10)) * e, z0 * e)) for k in range(n + 1)]
    d.line(pts, fill=(120, 220, 255), width=ss); d.line(pts, fill=(235, 250, 255), width=max(1, ss // 2))
    a = np.asarray(img); al = np.any(a != fondo, -1); ys, xs = np.nonzero(al)
    rgba = np.dstack([a, (al * 255).astype(np.uint8)])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    img = Image.fromarray(rgba, 'RGBA')
    k = min((w - 2 * margen) / img.width, (h - 2 * margen) / img.height)
    img = img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)
    return np.asarray(img, np.uint8)


TAL_CUAL = ('BlosTeam-A', 'Blost-movil', 'BlostKira Bike')                # (Rev 2.15.64) nombres con minusculas (retrocars.NOMBRE_BLOSTE)


def pon_v(gl, F):
    """(Rev 2.15.69) la fuente 14 no trae la 'v' minuscula (el nombre Blost-movil): la V a la altura de la 'o', sobre la misma linea"""
    from PIL import Image
    if ord('v') in gl or ord('V') not in gl or ord('o') not in gl: return
    V, o = gl[ord('V')], gl[ord('o')]; bv, bo = V.getchannel('A').getbbox(), o.getchannel('A').getbbox(); bm = gl[ord('m')].getchannel('A').getbbox()
    g = V.crop(bv).resize((bo[2] - bo[0] - 1, bm[3] - bm[1]), Image.LANCZOS); im = Image.new('RGBA', V.size, (0, 0, 0, 0))
    im.paste(g, (max(0, bo[0] - 1), bm[1])); gl[ord('v')] = im; i, j = ord('v') - F.pri, ord('o') - F.pri; F.met[i] = F.met[j]   # (y sus medidas, las de la 'o')
    if F.ker is not None: F.ker[i * F.n:(i + 1) * F.n] = F.ker[j * F.n:(j + 1) * F.n]; F.ker[i::F.n] = F.ker[j::F.n]
    if F.ker is not None:                                       # v-i-l, mas sueltas: con el borde de los rotulos se pegaban
        for x, y in ('vi', 'il'): F.ker[(ord(x) - F.pri) * F.n + ord(y) - F.pri] -= 1


def pon_k(gl, F):
    """(Rev 2.15.79) tampoco trae la 'k' minuscula (BlostKira Bike): el palo de la 'l' y los brazos de la K a la altura de la 'o'"""
    from PIL import Image
    if ord('k') in gl or any(ord(c) not in gl for c in 'Klo'): return
    K, l, o = (gl[ord(c)] for c in 'Klo'); bK, bl, bo = (g.getchannel('A').getbbox() for g in (K, l, o)); w = bo[2] - bo[0] + 1; h = bo[3] - bo[1]
    im = Image.new('RGBA', K.size, (0, 0, 0, 0)); x = bo[0]
    im.paste(K.crop(bK).resize((w, h), Image.LANCZOS), (x, bl[3] - h)); st = l.crop(bl); im.paste(st, (x, bl[1]), st)
    gl[ord('k')] = im; i, j = ord('k') - F.pri, ord('o') - F.pri; F.met[i] = F.met[j]
    if F.ker is not None: F.ker[i * F.n:(i + 1) * F.n] = F.ker[j * F.n:(j + 1) * F.n]; F.ker[i::F.n] = F.ker[j::F.n]


def rotulo(texto, w, h, gl, F, relleno=(255, 255, 255, 255), relleno2=None, borde=None, grosor=1, cursiva=0.0,
           sombra=None, alinea='izq', alto_max=None, grueso=0.0, SS=4):
    """texto con la fuente 14 (en mayusculas, menos los de TAL_CUAL) tan grande como quepa en w x h (alto_max: tope del alto de las letras):
    relleno (con degradado hasta relleno2), borde de 'grosor' pixeles, sombra (dx, dy, color), cursiva (inclinacion)
    y grueso (pixeles de engorde del trazo). Se compone a SS veces el tamano y se reduce al final"""
    import menu_musica as mm
    from PIL import Image, ImageFilter
    s = (texto if texto in TAL_CUAL else texto.upper()).encode('ascii')
    pon_v(gl, F); pon_k(gl, F)
    pad = (grosor if borde else 0) + (max(abs(sombra[0]), abs(sombra[1])) if sombra else 0) + grueso
    hh = h if alto_max is None else min(h, alto_max)
    def dib(esc, ex):                                           # la mascara de las letras a SS veces (sin margen)
        m = mm.texto_rgba(s, esc * SS, (255, 255, 255, 255), gl, F, contorno=0, escala_x=ex, SS=2, track=1.5 if b'il' in s else 0.0).getchannel('A')
        bb = m.point(lambda v: 255 if v > 96 else 0).getbbox(); m = m.crop(bb) if bb else m   # (el trazo, sin el halo)
        if cursiva:
            sh = int(m.height * cursiva) + 1; m2 = Image.new('L', (m.width + sh, m.height), 0); m2.paste(m, (sh, 0))
            m = m2.transform(m2.size, Image.AFFINE, (1, cursiva, -m.height * cursiva, 0, 1, 0), Image.BICUBIC)
            bb = m.getbbox(); m = m.crop(bb) if bb else m
        return m
    W0, H0 = (w - 2 * pad) * SS, (hh - 2 * pad) * SS
    def ajusta(esc, ex):
        for _ in range(8):
            m = dib(esc, ex); k = min(W0 / m.width, H0 / m.height); esc *= k
            if abs(k - 1) < 0.01: break
        m = dib(esc, ex)
        while m.width > W0 or m.height > H0: esc *= 0.97; m = dib(esc, ex)
        return esc, m
    esc, m = ajusta(H0 / SS / float(F.h) * 1.3, 1.0)
    if m.height < 0.9 * H0:                                     # largo: mas estrecho para ganar alto
        esc, m = ajusta(esc, max(0.62, m.height / (0.9 * H0)))
    q = int(round(pad * SS)); lw, lh = m.width + 2 * q, m.height + 2 * q
    mask = Image.new('L', (lw, lh), 0); mask.paste(m, (q, q))
    if grueso: mask = mask.filter(ImageFilter.MaxFilter(int(2 * grueso * SS) | 1))
    out = Image.new('RGBA', (lw, lh), (0, 0, 0, 0))
    mb = mask.filter(ImageFilter.MaxFilter(int(2 * grosor * SS) | 1)) if borde else mask
    if sombra:
        sm = Image.new('L', (lw, lh), 0); sm.paste(mb, (sombra[0] * SS, sombra[1] * SS))
        c = Image.new('RGBA', (lw, lh), sombra[2]); c.putalpha(sm); out.alpha_composite(c)
    if borde:
        c = Image.new('RGBA', (lw, lh), borde); c.putalpha(mb); out.alpha_composite(c)
    if relleno2:
        t = np.linspace(0, 1, lh)[:, None, None]
        g = (np.array(relleno, float) * (1 - t) + np.array(relleno2, float) * t) * np.ones((1, lw, 1))
        c = Image.fromarray(g.astype(np.uint8), 'RGBA')
    else: c = Image.new('RGBA', (lw, lh), relleno)
    c.putalpha(mask); out.alpha_composite(c)
    out = out.resize((max(1, (lw + SS - 1) // SS), max(1, (lh + SS - 1) // SS)), Image.LANCZOS)
    lienzo = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    x = 0 if alinea == 'izq' else (w - out.width) // 2
    lienzo.alpha_composite(out, (max(0, x), max(0, (h - out.height) // 2)))
    return np.asarray(lienzo, np.uint8)


def encaja(img, w, h):
    """img centrada en un lienzo transparente de w x h"""
    out = np.zeros((h, w, 4), np.uint8); y, x = (h - img.shape[0]) // 2, (w - img.shape[1]) // 2
    out[y:y + img.shape[0], x:x + img.shape[1]] = img; return out


def compone(base, img, x, y):
    """img (RGBA) sobre base (RGBA, numpy) en (x, y), con alfa"""
    from PIL import Image
    b = Image.fromarray(base, 'RGBA'); b.alpha_composite(Image.fromarray(img, 'RGBA'), (int(x), int(y)))
    return np.asarray(b, np.uint8)


# ---------------------------------------------------------------- SPFE.DAT: las tarjetas del frontal de OUTRUN2SP
ESC_TIRA, ESC_ELEGIDO = 0x19, 0x1a          # 2E0019 (la tira entra) y 2E001A (el coche elegido), comun/fsp.c tok19 / tok1a
GRUPO_COCHE = (0x17, 0x18, 0x19, 0x1a, 0x41, 0x42, 0x43, 0x44)   # tools/conv_sp.py GRUPOS_FE 'COCHE'
NARANJA, NARANJA2, MARRON = (255, 214, 92, 255), (242, 112, 18, 255), (64, 28, 8, 255)


def sp_sprites(B):
    """por hueco 0..9: {'peq': tarjeta de la tira, 'gra': la grande del elegido, 'nom': nombre grande, 'logo': rotulo
    de la derecha} (sprites), sacados de las escenas 2E0019 (cuadro final) y 2E001A (cuadro 30 k + 10)"""
    import conv_fin as cf
    f = cf.duracion(B.A, ESC_TIRA) - 10
    peq = sorted([(p['M'][2, 0], p['tex'], p['L']) for p in B.piezas(ESC_TIRA, f) if (p['w'], p['h']) == (82, 70)])
    assert len(peq) == 10, 'SPFE.DAT: la tira no tiene 10 tarjetas (%d)' % len(peq)
    out = []
    for k in range(10):
        ps = B.piezas(ESC_ELEGIDO, 30 * k + 10); d = {'peq': peq[k][1], 'capa_peq': peq[k][2]}
        for p in ps:
            x, y = p['M'][2, 0], p['M'][2, 1]
            if (p['w'], p['h']) == (122, 110): d['gra'] = p['tex']
            elif p['h'] == 64 and abs(y - 76) < 2: d['nom'] = p['tex']
            elif x >= 390 and 80 <= y <= 100 and p['h'] in (38, 40, 46): d['logo'] = p['tex']
        assert all(c in d for c in ('gra', 'nom', 'logo')), 'SPFE.DAT: hueco %d sin sus piezas (%s)' % (k, sorted(d))
        out.append(d)
    for c in ('peq', 'gra', 'nom', 'logo'):
        v = [d[c] for d in out]; assert len(set(v)) == 10, 'SPFE.DAT: piezas %s repetidas entre huecos' % c
    return out


def _fondo_tarjeta(imgs):
    """la tarjeta vacia (sin nombre ni coche) a partir de las de los Ferrari: por pixel, la mediana de las que alli
    tienen el azul de la tarjeta (o su borde claro u oscuro); lo que ningun coche deja ver, interpolado por filas"""
    a = np.stack(imgs).astype(float); r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    fondo = (al > 200) & (((b > r + 30) & (b > g)) | ((r > 215) & (g > 225) & (b > 235)))
    n = fondo.sum(0); out = np.zeros(a.shape[1:], float)
    for c in range(4):
        v = np.where(fondo, a[..., c], np.nan); out[..., c] = np.nan_to_num(np.nanmedian(np.where(n[None] > 0, v, 0), 0))
    vacio = (al < 40).mean(0) > 0.5
    agujero = (n == 0) & ~vacio
    for y in range(out.shape[0]):
        xs = np.nonzero(~agujero[y] & ~vacio[y])[0]
        if len(xs) < 2: continue
        for c in range(4):
            out[y, agujero[y], c] = np.interp(np.nonzero(agujero[y])[0], xs, out[y, xs, c])
    out[vacio] = 0
    from PIL import Image, ImageFilter                          # (sin los puntos sueltos que dejan los rotulos de antes)
    o = np.clip(out, 0, 255).astype(np.uint8)
    rgb = np.asarray(Image.fromarray(o[..., :3]).filter(ImageFilter.MedianFilter(3)))
    o[..., :3] = np.where(agujero[..., None] | (n[..., None] < 3), rgb, o[..., :3])
    return o


def _tarjeta(fondo, nombre, ruta_coche, gl, F, alto_nombre, visible=1.0, fotografo=None):
    """la tarjeta: el fondo, el nombre arriba (naranja con borde marron, cursiva) y la foto del coche abajo; visible:
    la parte de la izquierda que se ve (en la tira la tapa la tarjeta siguiente): el nombre va ahi"""
    h, w = fondo.shape[:2]; al = fondo[..., 3] > 128
    def centro(y0, y1):
        xs = np.nonzero(al[y0:y1].any(0))[0]; return (xs.min() + xs.max()) / 2.0 if len(xs) else w / 2.0
    y_nom = int(h * 0.09); hn = alto_nombre
    xs = np.nonzero(al[y_nom:y_nom + hn].all(0))[0]
    x0 = int(xs.min()) + 2 if len(xs) else 2; x1 = int(xs.max()) - 2 if len(xs) else w - 2
    x1 = min(x1, int(w * visible)); ancho = x1 - x0
    t = rotulo(nombre, ancho, hn, gl, F, relleno=NARANJA, relleno2=NARANJA2, borde=MARRON, grosor=0.75, cursiva=0.18,
               alinea='centro', grueso=0.25)
    img = compone(fondo, t, x0, y_nom)
    y0 = int(h * 0.42); fh = int(h * 0.52); fw = int(w * 0.86)
    ph = (fotografo or foto)(ruta_coche, fw, fh)
    img = compone(img, ph, centro(y0, y0 + fh) - ph.shape[1] / 2.0 - w * 0.04, y0 + (fh - ph.shape[0]) / 2.0 + h * 0.02)
    img = img.copy(); img[..., 3] = np.where(fondo[..., 3] > 0, np.maximum(img[..., 3], fondo[..., 3]), img[..., 3])
    return img


def _dibuja_tarjeta(B, Sk, c, fondos, datos, gl, F):
    """las cuatro piezas (tarjetas, nombre y rotulo) del coche c en los sprites Sk"""
    ruta = os.path.join(datos, 'COCHE%02d.DAT' % c.ficha)
    for clase, an, vis in (('peq', 15, 0.68), ('gra', 20, 1.0)): B.pon(Sk[clase], _tarjeta(fondos[clase], c.nombre, ruta, gl, F, an, vis))
    _, (x0, y0, x1, y1) = B.rect(Sk['nom'])
    B.pon(Sk['nom'], rotulo(c.nombre, x1 - x0, y1 - y0, gl, F, relleno=NARANJA, relleno2=NARANJA2, borde=MARRON, grosor=2, cursiva=0.2, grueso=0.75))
    _, (x0, y0, x1, y1) = B.rect(Sk['logo'])
    B.pon(Sk['logo'], rotulo(c.nombre, x1 - x0, y1 - y0, gl, F, relleno=(255, 255, 255, 255), borde=(16, 16, 16, 255), grosor=1.5, cursiva=0.12, alto_max=28, grueso=0.5))


def spfe_anade(B, c, datos, gl, F, log=print):
    """(Rev 2.15.79) la tarjeta de un coche mas (hueco c.sp) en un SPFE.DAT de RetroCars ya hecho, sin el original: los sitios de su hueco
    vuelven al atlas (al doble de alto si no caben) y sus capas se vuelven a dibujar. Las demas tarjetas, sus mismos texeles"""
    import modelo as mo, retrocars as rc
    D = B.D; k = c.sp; A = B.A.a; S = []
    capas = {L: ss for esc in GRUPO_COCHE for L, ss in B.capas_footage(esc) if ss}
    for j in range(k + 1):                                      # (la tira, por la escena del elegido: la pequena oculta no sale en piezas)
        d = {}
        for p in B.piezas(ESC_ELEGIDO, 30 * j + 10):
            x, y = p['M'][2, 0], p['M'][2, 1]
            if (p['w'], p['h']) == (122, 110): d['gra'] = p['tex']
            elif p['h'] == 64 and abs(y - 76) < 2: d['nom'] = p['tex']
            elif x >= 390 and 80 <= y <= 100 and p['h'] in (38, 40, 46): d['logo'] = p['tex']
        assert len(d) == 3, 'SPFE.DAT: hueco %d sin sus piezas' % j
        S.append(d)
    ti = D.spr[S[0]['gra']][0]                                   # el atlas de las tarjetas
    ocultas = [L for L, ss in capas.items() if not A[L + 0x48] & 2 and all(D.spr[s][0] == ti for s in ss)]
    if not ocultas: log('SPFE.DAT: el hueco %d ya se dibuja' % k); return False
    for L in ocultas: _muestra_capa(B, L)                        # (todas, para saber cual es la k: las demas se vuelven a esconder)
    import conv_fin as cf
    peq = [t for _, t in sorted((p['M'][2, 0], p['tex']) for p in B.piezas(ESC_TIRA, cf.duracion(B.A, ESC_TIRA) - 10) if (p['w'], p['h']) == (82, 70))]
    assert len(peq) == 10 and len(set(peq)) == 10, 'SPFE.DAT: la tira no tiene 10 tarjetas'
    for j in range(k + 1): S[j]['peq'] = peq[j]
    for L in ocultas:
        if not set(capas[L]) <= set(peq[:k + 1]): B.esconde_capa(L)   # (las de los coches que hay, todas: en discos de la 2.15.61 a la 2.15.78 faltaban las pequenas de los huecos 4..6 al elegir)
    fondos = {q: _fondo_tarjeta([B.imagen(S[j][q]) for j in range(k)]) for q in ('peq', 'gra')}
    W, H, fmt, li, b = D.tex[ti]; mias = {S[k][q]: q for q in S[k] if D.spr[S[k][q]][0] == ti}
    trozos = {}
    for si, sp in enumerate(D.spr):
        if sp[0] == ti and si not in mias:
            a = B.imagen(si)
            if a.shape[0] > 1 or a.shape[1] > 1: trozos[si] = a
    for si, q in mias.items(): sp = D.spr[si]; trozos[si] = np.zeros(B.imagen(S[0][q]).shape, np.uint8)
    for H2 in (H, 2 * H):
        try: pos = rc.empaqueta({si: (a.shape[1], a.shape[0]) for si, a in trozos.items()}, W, H2); break
        except SystemExit: pos = None
    assert pos, 'SPFE.DAT: las tarjetas no caben en %dx%d' % (W, 2 * H)
    at = np.zeros((H2, W, 4), np.uint8); libre = np.ones((H2, W), bool)
    for si, (x, y) in pos.items(): a = trozos[si]; at[y:y + a.shape[0], x:x + a.shape[1]] = a; libre[y:y + a.shape[0], x:x + a.shape[1]] = False
    vy, vx = [int(v[-1]) for v in np.nonzero(libre)]
    D.tex[ti] = (W, H2, fmt, li, bytes(mo.codifica16(at, fmt & 0xff)))
    for si, sp in enumerate(D.spr):
        if sp[0] != ti: continue
        x, y = pos.get(si, (vx, vy)); h, w = trozos[si].shape[:2] if si in pos else (1, 1)
        D.spr[si] = (ti, sp[1], sp[2], sp[3], x / W, y / H2, (x + w) / W, (y + h) / H2)
    B._rgba = {}
    _dibuja_tarjeta(B, S[k], c, fondos, datos, gl, F); fr, fondo = fondo_resumen(B); ficha_resumen(B, k, c.nombre, gl, F, (fr, _fondo_ficha(B, fr[:k])))
    log('SPFE.DAT: %s en el hueco %d (atlas de las tarjetas %dx%d)' % (c.nombre, k, W, H2)); return True


def _muestra_capa(B, L):
    B.raw[B.oa + L + 0x48] |= 2; B.A.a = B.A.a[:L + 0x48] + bytes([B.A.a[L + 0x48] | 2]) + B.A.a[L + 0x49:]


def _fondo_ficha(B, S):
    """la ficha pequena sin nombre, de las ya hechas: el azul liso de la izquierda en la franja de las letras"""
    a = np.stack([B.imagen(s) for s in S]).astype(int); h, w = a.shape[1:3]; out = a[0].copy()
    m = ((a[..., 3] > 128) & (a[..., 0] > a[..., 2] - 5) & (a[..., 2] < 200)).any(0); m[int(h * 0.45):] = False; m[:int(h * 0.12)] = False
    m = np.pad(m, 1); m = m[1:-1, 1:-1] | m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:] | m[2:, 2:] | m[2:, :-2]
    out[m] = np.median(a[0][int(h * 0.55):int(h * 0.7), int(w * 0.14):int(w * 0.24)].reshape(-1, 4), 0); return out.astype(np.uint8)


def compacta_tarjetas(B, S, n, log=print):
    """el atlas de las tarjetas (el de la tarjeta pequena del hueco 0: 256x512 a 16 bits) con solo las de los huecos
    0..n-1, en uno de la mitad de alto si caben (los sprites de los huecos sin coche apuntan a un texel transparente:
    no se dibujan). Devuelve los bytes de VRAM que se ahorran"""
    import modelo as mo, retrocars as rc
    D = B.D; ti = D.spr[S[0]['peq']][0]; W, H, fmt, li, b = D.tex[ti]
    if fmt & 0x300 or H <= 64: return 0
    del_atlas = [si for si, sp in enumerate(D.spr) if sp[0] == ti]
    fuera = set(S[k][c] for k in range(n, 10) for c in ('peq', 'gra', 'nom', 'logo'))
    quedan = [si for si in del_atlas if si not in fuera]
    trozos = {si: B.imagen(si) for si in quedan}
    try: pos = rc.empaqueta({si: (a.shape[1], a.shape[0]) for si, a in trozos.items()}, W, H // 2)
    except SystemExit: log('SPFE.DAT: las tarjetas no caben en %dx%d: el atlas se queda' % (W, H // 2)); return 0
    H2 = H // 2; at = np.zeros((H2, W, 4), np.uint8)
    for si, (x, y) in pos.items(): a = trozos[si]; at[y:y + a.shape[0], x:x + a.shape[1]] = a
    vy, vx = [int(v[-1]) for v in np.nonzero(at[..., 3] == 0)]
    D.tex[ti] = (W, H2, fmt, li, bytes(mo.codifica16(at, fmt & 0xff)))
    for si in del_atlas:
        sp = D.spr[si]
        if si in pos:
            x, y = pos[si]; w, h = trozos[si].shape[1], trozos[si].shape[0]
            D.spr[si] = (ti, sp[1], sp[2], sp[3], x / W, y / H2, (x + w) / W, (y + h) / H2)
        else: D.spr[si] = (ti, sp[1], sp[2], sp[3], vx / W, vy / H2, (vx + 1) / W, (vy + 1) / H2)
    ah = len(b) - len(D.tex[ti][4])
    log('SPFE.DAT: atlas de las tarjetas %d de %dx%d a %dx%d (%d sprites; -%d KB de VRAM en el frontal)' % (ti, W, H, W, H2, len(quedan), ah >> 10))
    return ah


def spfe(B, coches, datos, gl, F, log=print, nombre_vaina=None):
    """las tarjetas del frontal de OUTRUN2SP (B: Banco de SPFE.DAT): tarjetas, nombres y rotulos de los coches con
    hueco; las tarjetas de la tira de los huecos sin coche, sin dibujar"""
    S = sp_sprites(B); huecos = {c.sp: c for c in coches if c.sp is not None}
    n = len(huecos)
    assert sorted(huecos) == list(range(n)), 'los huecos de OUTRUN2SP tienen que ser 0..%d seguidos' % (n - 1)
    ferrari = [k for k in range(10) if k not in huecos and k != 0]
    fondos = {c: _fondo_tarjeta([B.imagen(S[k][c]) for k in ferrari]) for c in ('peq', 'gra')}
    hechas = []
    for k, c in sorted(huecos.items()):
        if not c.tarjeta:
            if SP_TAXI_VOLTEA and c.ficha == 7:                 # (Rev 2.15.61) la del taxi (la suya del original), el coche a la izquierda
                for clase in ('peq', 'gra'): B.pon(S[k][clase], voltea_coche(B.imagen(S[k][clase])))
            continue
        ruta = os.path.join(datos, 'COCHE%02d.DAT' % c.ficha)
        fot = foto_vaina if 'KIT_VAINA' in c.banderas else None   # (Rev 2.15.61) la vaina: cables, arco y su hueco
        if c.ficha == 7: fot = lambda r, w_, h_: foto(r, w_, h_, sin_piezas=(1, 2, 3))   # (Rev 2.15.61) el taxi, sin el taxista ni su volante (sueltos en la foto)
        nombre = c.nombre if c.ficha in (7, 14, 8) else c.lista             # (Rev 2.15.61) "CRAZY TAXI"
        for clase, an, vis in (('peq', 15, 0.68), ('gra', 20, 1.0)):
            B.pon(S[k][clase], _tarjeta(fondos[clase], nombre, ruta, gl, F, an, vis, fot))
        nom_ = nombre_vaina if nombre_vaina and 'KIT_VAINA' in c.banderas else c.nombre   # (Rev 2.15.61) la del disco: VAINA
        _, (x0, y0, x1, y1) = B.rect(S[k]['nom'])
        B.pon(S[k]['nom'], rotulo(nom_, x1 - x0, y1 - y0, gl, F, relleno=NARANJA, relleno2=NARANJA2, borde=MARRON,
                                  grosor=2, cursiva=0.2, grueso=0.75))
        _, (x0, y0, x1, y1) = B.rect(S[k]['logo'])
        B.pon(S[k]['logo'], rotulo(nom_, x1 - x0, y1 - y0, gl, F, relleno=(255, 255, 255, 255), borde=(16, 16, 16, 255),
                                   grosor=1.5, cursiva=0.12, alto_max=28, grueso=0.5))
        hechas.append(k)
    ahorro = compacta_tarjetas(B, S, n, log)
    ocultas = set(S[k]['peq'] for k in range(n, 10)); nc = 0
    for esc in GRUPO_COCHE:
        for L, ss in B.capas_footage(esc):
            if ss and set(ss) <= ocultas and B.A.a[L + 0x48] & 2: B.esconde_capa(L); nc += 1
    log('SPFE.DAT: tarjetas, nombres y rotulos de los huecos %s; %d capas de las tarjetas de los huecos %d..9 sin dibujar'
        % (hechas, nc, n))
    return hechas, nc


ESC_RESUMEN = 0x11                         # 2E0011: la ficha pequena del coche elegido, a la derecha en las pantallas siguientes (un cuadro por hueco)


def fondo_resumen(B):
    """(los 10 sprites de las fichas pequenas, el fondo sin letras): el de la del hueco 3 (F40, el nombre mas corto)"""
    S = [next(p['tex'] for p in B.piezas(ESC_RESUMEN, f)) for f in range(10)]; assert len(set(S)) == 10
    fondo = B.imagen(S[3]).copy(); h, w = fondo.shape[:2]; a = fondo.astype(int)
    m = (a[..., 3] > 128) & (a[..., 0] > a[..., 2] - 5) & (a[..., 2] < 200); m[int(h * 0.45):] = False; m[:int(h * 0.12)] = False; m[:, int(w * 0.62):] = False
    m = np.pad(m, 1); m = (m[1:-1, 1:-1] | m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:] | m[2:, 2:] | m[2:, :-2])
    m &= a[..., :3].min(-1) < 200                               # (sin comerse el borde blanco del coche)
    fondo[m] = np.median(fondo[int(h * 0.55):int(h * 0.7), int(w * 0.14):int(w * 0.24)].reshape(-1, 4), 0)   # (el azul liso de la izquierda)
    return S, fondo


def ficha_resumen(B, k, nombre, gl, F, base=None):
    """(Rev 2.15.62) la ficha pequena del hueco k con nombre en vez del Ferrari; el dibujo es el mismo en las diez.
    base: fondo_resumen de antes de tocar el hueco 3"""
    S, fondo = base or fondo_resumen(B); h, w = fondo.shape[:2]
    # (como las de siempre: naranja con una sombra marron de 1 px)
    n = compone(fondo, rotulo(nombre, int(w * 0.70), int(h * 0.28), gl, F, relleno=(248, 164, 72, 255), sombra=(1, 1, (96, 72, 56, 255)),
                              cursiva=0.15), int(w * 0.15), int(h * 0.16))
    # (Rev 2.15.63: el borde de la ficha, el suyo: con el de otra, en VQ quedaban puntos sueltos)
    img = B.imagen(S[k]).copy(); z = (slice(int(h * 0.12), int(h * 0.64)), slice(int(w * 0.10), int(w * 0.88))); img[z] = n[z]
    B.pon(S[k], img)


def fichas_resumen(B, coches, gl, F, log=print):
    """(Rev 2.15.63) la ficha pequena de todos los coches con hueco, con el nombre de su tarjeta (retrocars_graf.spfe). El fondo sale de
    la del F40 original: si el hueco 3 ya esta hecho, no toca nada"""
    huecos = {c.sp: c.nombre if c.ficha in (7, 14, 8) else c.lista for c in coches if c.sp is not None}
    base = fondo_resumen(B); S = base[0]; antes = B.imagen(S[3]); ficha_resumen(B, 3, huecos[3], gl, F, base)
    if np.abs(B.imagen(S[3]).astype(int) - antes).mean() < 3.0:
        B.pon(S[3], antes); log('SPFE.DAT: las fichas pequenas ya llevan los nombres de RetroCars'); return 0
    for k, n in sorted(huecos.items()): ficha_resumen(B, k, n, gl, F, base)
    log('SPFE.DAT: fichas pequenas %s' % ', '.join('%d=%s' % q for q in sorted(huecos.items()))); return len(huecos)


# ---------------------------------------------------------------- rotulos por modelo (TABLERO / RANKSP)
GENERICO = 'FERRARI'                        # records de un Ferrari de antes (modelos que no son de la tabla)


def reparte(anchos, textos):
    """anchos: {cuadro: ancho del rectangulo}; textos: [texto] por orden de importancia -> {texto: cuadro}, cada
    texto al cuadro libre mas ancho (los nombres largos primero)"""
    libres = sorted(anchos, key=lambda c: (-anchos[c], c)); out = {}
    for t in sorted(textos, key=lambda t: -len(t)): out[t] = libres.pop(0)
    return out


def tablero(B, coches, gl, F, log=print):
    """TABLERO.DAT: rotulo (escena 0x44003A) de cada modelo en la lista de records (d30 de LST1)"""
    x = bytearray(B.extra()); o = x.find(b'LST1'); assert o >= 0 and x.count(b'LST1') == 1, 'TABLERO.DAT sin LST1'
    lista = [struct.unpack_from('<3I', x, o + 4 + 12 * i) for i in range(150)]
    p = o + 4 + 12 * 150 + 48; d30 = list(struct.unpack_from('<30I', x, p))
    cuadros = sorted(set(d30)); sp = {}
    for c in cuadros:
        tok, pri, ult = lista[0x43 + c]; assert tok >> 16 == B.bk and pri == ult == c
        ps = B.piezas(tok & 0xffff, c); assert len(ps) == 1, 'TABLERO.DAT: el rotulo %d no es una pieza' % c
        sp[c] = ps[0]['tex']
    assert len(set(sp.values())) == len(sp)
    anchos = {c: B.rect(s)[1][2] - B.rect(s)[1][0] for c, s in sp.items()}
    nombres = {c.modelo: c.nombre for c in coches}
    rep = reparte(anchos, list(nombres.values()) + [GENERICO])
    for t, c in rep.items():
        _, (x0, y0, x1, y1) = B.rect(sp[c]); h = y1 - y0
        B.pon(sp[c], rotulo(t, x1 - x0, h, gl, F, relleno=(255, 255, 255, 255), grueso=0.4))
    nd = [rep[nombres[m]] if m in nombres else rep[GENERICO] for m in range(30)]
    struct.pack_into('<30I', x, p, *nd); B.pon_extra(bytes(x))
    log('TABLERO.DAT: rotulos %s; los demas modelos, %s' % (', '.join('%s=cuadro %d' % (t, c) for t, c in sorted(rep.items())), GENERICO))
    return rep


def tablero_anade(B, coches, gl, F, log=print):
    """(Rev 2.15.48) TABLERO.DAT de un disco ya compactado (2.15.41 o posterior) con coches anadidos despues (la vaina):
    si algun modelo de la tabla aun va al rotulo generico (FERRARI), los nombres se reparten otra vez entre los 15 cuadros de
    la escena 0x44003A"""
    x = bytearray(B.extra()); o = x.find(b'LST1'); assert o >= 0 and x.count(b'LST1') == 1, 'TABLERO.DAT sin LST1'
    lista = [struct.unpack_from('<3I', x, o + 4 + 12 * i) for i in range(150)]
    p = o + 4 + 12 * 150 + 48; d30 = list(struct.unpack_from('<30I', x, p))
    gen = max(set(d30), key=d30.count)                         # (el generico: el de casi todos los modelos)
    nuevos = [c.nombre for c in coches if d30[c.modelo] == gen]
    if not nuevos: log('TABLERO.DAT: rotulos nuevos ninguno'); return []
    sp = {}
    for c in range(15):
        tok, pri, ult = lista[0x43 + c]
        if tok >> 16 != B.bk or not pri == ult == c: continue
        ps = B.piezas(tok & 0xffff, c)
        if len(ps) == 1 and ps[0]['tex'] not in sp.values(): sp[c] = ps[0]['tex']
    # (Rev 2.15.79) todos los nombres repartidos otra vez entre los cuadros de la escena, por su ancho: los libres que quedaban eran los
    # mas estrechos y BlostKira Bike no se leia
    rep = reparte({c: (lambda r: r[2] - r[0])(B.rect(s)[1]) for c, s in sp.items()}, [c.nombre for c in coches] + [GENERICO])
    for t, c in rep.items():
        _, (x0, y0, x1, y1) = B.rect(sp[c]); B.pon(sp[c], rotulo(t, x1 - x0, y1 - y0, gl, F, relleno=(255, 255, 255, 255), grueso=0.4))
    d30 = [rep[GENERICO]] * 30
    for co in coches: d30[co.modelo] = d30[co.modelo + 15] = rep[co.nombre]
    hechos = ['%s=cuadro %d' % (n, rep[n]) for n in nuevos]
    struct.pack_into('<30I', x, p, *d30); B.pon_extra(bytes(x))
    log('TABLERO.DAT: rotulos nuevos %s' % (', '.join(hechos) or 'ninguno'))
    return hechos


NOM1_FCOCHE = 4 + 0x2bc0 + 80 + 256 + 60 * 4 + 12 * 4 + 24 * 9 * 4 + 5 * 4   # demo/nombre.c lee_nom1


def ranksp(B, coches, gl, F, log=print):
    """RANKSP.DAT: rotulo (3D0024) de cada modelo, en el bloque ICO1 (16 bytes) detras de NOM1"""
    x = bytearray(B.extra()); assert x[:4] == b'NOM1', 'RANKSP.DAT sin NOM1'
    if x[-20:-16] == b'ICO1': x = x[:-20]                      # (otra pasada: se rehace)
    fc = list(struct.unpack_from('<10I', x, NOM1_FCOCHE)); assert sorted(fc) == list(range(10)), fc
    sp = {}
    for c in range(10):
        ps = B.piezas(0x24, c); assert len(ps) == 1, 'RANKSP.DAT: el rotulo %d no es una pieza' % c
        sp[c] = ps[0]['tex']
    anchos = {c: B.rect(s)[1][2] - B.rect(s)[1][0] for c, s in sp.items()}
    nombres = {c.modelo: c.nombre for c in coches}
    rep = reparte(anchos, list(nombres.values()) + [GENERICO])
    for t, c in rep.items():
        _, (x0, y0, x1, y1) = B.rect(sp[c])
        B.pon(sp[c], rotulo(t, x1 - x0, y1 - y0, gl, F, relleno=(255, 255, 255, 255), cursiva=0.2, grueso=0.4,
                            sombra=(1, 1, (24, 24, 40, 255))))
    ico = bytes(rep[nombres[m]] if m in nombres else rep[GENERICO] for m in range(16))
    x += b'ICO1' + ico; B.pon_extra(bytes(x))
    log('RANKSP.DAT: rotulos %s; los demas modelos, %s (ICO1)' % (', '.join('%s=cuadro %d' % (t, c) for t, c in sorted(rep.items())), GENERICO))
    return rep


# ---------------------------------------------------------------- RUTASP.DAT: el coche del mapa de la ruta
VISTAS = (0.0, 45.0, 90.0, 135.0, 180.0)    # guinada de las 5 vistas de cada escena del coche (de espaldas a de frente)


def rutasp_anade(B, c, datos, log=print):
    """(Rev 2.15.79) RUTASP.DAT ya hecho, con un coche anadido despues cuyo modelo va a la escena por defecto (la que comparten los modelos
    sin coche): sus cinco vistas, con el. Los demas coches no la usan"""
    x = bytes(B.extra()); tok = struct.unpack_from('<30I', x, 124); k = tok[c.modelo]
    assert k == max(set(tok), key=tok.count), 'RUTASP.DAT: el modelo %d no lleva la escena por defecto' % c.modelo
    capas = [(L, ss) for L, ss in B.capas_footage(k & 0xffff) if ss]; assert len(capas) == 5
    for i, (L, ss) in enumerate(_por_cuadro(B, k & 0xffff, capas)):
        for s in ss:
            _, (x0, y0, x1, y1) = B.rect(s); B.pon(s, encaja(foto(os.path.join(datos, 'COCHE%02d.DAT' % c.ficha), x1 - x0, y1 - y0, yaw=VISTAS[i], elev=40.0, ss=6, margen=0), x1 - x0, y1 - y0))
    log('RUTASP.DAT: el coche del mapa de %s' % c.nombre)


def rutasp(B, coches, datos, log=print):
    x = bytearray(B.extra()); assert x[:4] == b'RSP1', 'RUTASP.DAT sin RSP1'
    tok = [list(struct.unpack_from('<30I', x, 124 + 120 * f)) for f in range(3)]
    o = x.find(b'TA50'); assert o > 0; ta = list(struct.unpack_from('<30I', x, o + 4))
    defe, defe_ta = tok[0][10], ta[10]
    assert all(t[m] == tok[0][m] for t in tok for m in range(30)), 'RUTASP.DAT: filas distintas'
    esc = {m: tok[0][m] & 0xffff for m in range(10)}
    spr = {}
    for m, k in esc.items():
        v = []
        for L, ss in B.capas_footage(k): v += ss
        spr[m] = v
    # el mapa de 15 recorridos de cada modelo lleva las vistas de su escena
    for m in range(10):
        if ta[m] == defe_ta and esc[m] != defe & 0xffff: continue
        u = set(s for L, ss in B.capas_footage(ta[m] & 0xffff) for s in ss)
        assert u & set(spr[m]), 'RUTASP.DAT: TA50 del modelo %d sin las vistas de su coche' % m
    usados = {}
    for s in [s for m in spr for s in spr[m]]: usados[s] = usados.get(s, 0) + 1
    nuestros = {c.modelo: c for c in coches}
    libres = [m for m in range(10) if m not in nuestros and esc[m] != defe & 0xffff]
    asig = {}
    for c in coches:
        m = c.modelo if c.modelo < 10 and esc[c.modelo] != defe & 0xffff else libres.pop(0)
        asig[c.modelo] = m
    for c in coches:
        m = asig[c.modelo]; k = esc[m]; ruta = os.path.join(datos, 'COCHE%02d.DAT' % c.ficha)
        capas = [(L, ss) for L, ss in B.capas_footage(k) if ss]
        assert len(capas) == 5, 'RUTASP.DAT: la escena %#x no tiene 5 vistas' % k
        for i, (L, ss) in enumerate(_por_cuadro(B, k, capas)):
            for s in ss:
                assert usados[s] == 1, 'RUTASP.DAT: la vista %d la usan dos coches' % s
                _, (x0, y0, x1, y1) = B.rect(s)
                B.pon(s, encaja(foto(ruta, x1 - x0, y1 - y0, yaw=VISTAS[i], elev=40.0, ss=6, margen=0), x1 - x0, y1 - y0))
    # los modelos de la tabla, con la escena (y el mapa de 15) que se ha redibujado; los Ferrari cuya escena se ha
    # tomado, con el coche de siempre (records de antes); los demas, como estaban
    tomados = set(v for q, v in asig.items() if v != q)
    nt = [tok[0][asig[m]] if m in asig else defe if m in tomados else tok[0][m] for m in range(30)]
    nta = [ta[asig[m]] if m in asig else defe_ta if m in tomados else ta[m] for m in range(30)]
    for f in range(3): struct.pack_into('<30I', x, 124 + 120 * f, *nt)
    struct.pack_into('<30I', x, o + 4, *nta); B.pon_extra(bytes(x))
    log('RUTASP.DAT: el coche del mapa %s; TA50 %s' % (', '.join('modelo %d=escena %#x' % (q, esc[asig[q]] | B.bk << 16)
                                                                  for q in sorted(asig)), ', '.join('%#x' % t for t in nta[:14])))
    return asig


def _por_cuadro(B, k, capas):
    """las capas de una escena de vistas ordenadas por el primer cuadro en que se ven"""
    import struct as st
    def pri(L): return st.unpack_from('<h', B.A.a, L)[0]
    return sorted(capas, key=lambda q: pri(q[0]))


# ---------------------------------------------------------------- SALON.DAT: lo que quedaba de los Ferrari
# (como tools/salon_coche.py TABLA: los sprites por su sitio; si el SALON.DAT no los tiene ahi, no se toca nada)
# 'FERRARIS' (fila 0 de la pagina principal y titulo de la pagina de coches) -> 'COCHES'; 'F50' (la lista de coches
# y la de colores de la variante OR del taxi, que va en el sitio del F50) y su logotipo -> el taxi
SALON_RESTOS = [(0, (0, 280, 72, 295), 'lista', 'COCHES'), (7, (0, 43, 27, 58), 'lista', 7),
                (6, (142, 152, 262, 184), 'logo', 7)]
SALON_IMAGENES = [(5, 'coches'), (1, 'colores')]       # las imagenes de la pagina principal (290x256, textura propia)


SALON_MOTO, SAL_LIBRE = 12, 0x4000      # el registro de COCHES de un Ferrari que ya no se ve (clase PROFESIONAL); objeto que ya se tiene (comun/menu.c)
SALON_MOTO_ROT = [(6, (264, 175, 369, 190), 'lista'), (6, (191, 101, 369, 150), 'logo')]


def salon_moto(B, coche, sitio, Dm, log=print):
    """(Rev 2.15.79) BlostKira Bike en la pagina COCHES del Salon (B: Banco de un SALON.DAT de RetroCars): el registro SALON_MOTO pasa a ser el suyo
    (modelo, `sitio` en ELEGIR COCHE, color 1 y ya comprado, que la moto no se vende) y sus dos rotulos se redibujan en su sitio. Los demas
    registros y sprites, igual. Devuelve si esta puesto"""
    import menu_musica as mm, menu_coche as mc
    x = bytearray(B.extra()); assert x[:4] == b'SAL1', 'SALON.DAT sin SAL1'
    cm = 8 + 12 * 259 + 4 * 0xd1 + 4 * 26; r = SALON_MOTO; lee = lambda k: struct.unpack_from('<i', x, cm + 120 * k + 4 * r)[0]
    if lee(0) == coche.modelo and lee(2) == sitio: return True
    if lee(2) < 30: log('SALON.DAT: el registro %d ya tiene coche: la moto se queda fuera del Salon' % r); return False
    D = B.D; F = Dm.fuente(); gl = mm.glifos(Dm, F); plan = []
    for ti, q, clase in SALON_MOTO_ROT:
        W, H = D.tex[ti][:2]; si = [j for j, s in enumerate(D.spr) if s[0] == ti and tuple(int(round(v)) for v in (s[4] * W, s[5] * H, s[6] * W, s[7] * H)) == q]
        if len(si) != 1: log('SALON.DAT: sin el sprite %s del atlas %d: la moto se queda fuera del Salon' % (q, ti)); return False
        plan.append((si[0], q, clase))
    for si, q, clase in plan:
        w, h = q[2] - q[0], q[3] - q[1]
        pon_sprite(D, si, mc._logo(coche.nombre, w, h) if clase == 'logo' else mc._lista(coche.lista, w, h, mc._color(B.imagen(si)), gl, F, mm))
    for k, v in ((0, coche.modelo), (1, SAL_LIBRE), (2, sitio)): struct.pack_into('<i', x, cm + 120 * k + 4 * r, v)
    x[cm + 360 + r] = 1; B.pon_extra(bytes(x)); log('SALON.DAT: %s en la pagina COCHES (registro %d)' % (coche.nombre, r)); return True


def _fondo_salon(a):
    """el fondo claro de una imagen del salon sin los coches: lo saturado u oscuro se rellena con el fondo cercano
    (convolucion normalizada a varias escalas)"""
    from PIL import Image, ImageFilter
    f = a[..., :3].astype(float); sat = f.max(-1) - f.min(-1); lum = f.mean(-1)
    bueno = (sat < 28) & (lum > 170)
    m = Image.fromarray((~bueno * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7)); bueno = np.asarray(m) == 0
    out = f.copy(); falta = ~bueno
    for r in (40, 90, 180):
        w = Image.fromarray((bueno * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
        ww = np.asarray(w, float) / 255.0; acc = np.zeros_like(f)
        for c in range(3):
            acc[..., c] = np.asarray(Image.fromarray((f[..., c] * bueno).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), float) / 255.0 * 255.0
        ok = falta & (ww > 0.05)
        out[ok] = acc[ok] / ww[ok][:, None]; falta = falta & ~ok
    r = np.dstack([np.clip(out, 0, 255), a[..., 3:4].astype(float)]).astype(np.uint8)
    return r


def salon(B, coches, datos, Dm, log=print):
    """SALON.DAT (B: Banco): los rotulos de SALON_RESTOS y las imagenes de la pagina principal (COCHES: dos coches de
    la tabla, dibujados desde sus modelos; COLORES: solo las muestras de color del original, sin el coche)"""
    import menu_musica as mm, menu_coche as mc, vq
    D = B.D; F = Dm.fuente(); gl = mm.glifos(Dm, F); por_ficha = {c.ficha: c for c in coches}
    plan = []
    for ti, r, clase, que in SALON_RESTOS:
        W, H = D.tex[ti][:2]
        si = [j for j, s in enumerate(D.spr) if s[0] == ti and tuple(int(round(v)) for v in (s[4] * W, s[5] * H, s[6] * W, s[7] * H)) == r]
        if len(si) != 1: log('SALON.DAT: sin el sprite %s del atlas %d: los rotulos se quedan' % (r, ti)); plan = []; break
        plan.append((si[0], ti, r, clase, que))
    for si, ti, r, clase, que in plan:
        texto = que if isinstance(que, str) else (por_ficha[que].lista if clase == 'lista' else por_ficha[que].nombre)
        w, h = r[2] - r[0], r[3] - r[1]
        im = mc._logo(texto, w, h) if clase == 'logo' else mc._lista(texto, w, h, mc._color(B.imagen(si)), gl, F, mm)
        pon_sprite(D, si, im)
    if plan: log('SALON.DAT: rotulos %s' % ', '.join('%s (sprite %d)' % (q if isinstance(q, str) else por_ficha[q].lista, s) for s, _, _, _, q in plan))
    # las imagenes
    tabla = [c for c in coches if c.tarjeta]
    for ti, cual in SALON_IMAGENES:
        sis = [j for j, s in enumerate(D.spr) if s[0] == ti]
        W, H, fmt, li, b = D.tex[ti]
        if len(sis) != 1 or not fmt & 0x300 or fmt >> 16: log('SALON.DAT: la imagen %s no es la esperada: se queda' % cual); continue
        si = sis[0]; a = B.imagen(si); h, w = a.shape[:2]
        base = _fondo_salon(a)
        if cual == 'coches':
            atras, delante = tabla[1], tabla[0]
            f1 = foto(os.path.join(datos, 'COCHE%02d.DAT' % atras.ficha), int(w * 0.72), int(h * 0.42), yaw=-150, elev=14)
            base = compone(base, f1, 6, int(h * 0.14))
            f2 = foto(os.path.join(datos, 'COCHE%02d.DAT' % delante.ficha), int(w * 0.92), int(h * 0.52), yaw=-140, elev=12)
            base = compone(base, f2, w - f2.shape[1] - 4, int(h * 0.36))
        else:                                                   # COLORES: solo las muestras de color del original,
            y_m = int(h * 0.66); c = None                       # abajo (el coche de antes, fuera)
            base[y_m:] = a[y_m:]
        full = D.rgba(ti).copy(); full[:h, :w] = base
        datos_vq, err = vq.codifica(full, fmt & 0xff)
        assert len(datos_vq) == len(b), (len(datos_vq), len(b))
        D.tex[ti] = (W, H, fmt, li, bytes(datos_vq))
        log('SALON.DAT: imagen %s de la pagina principal con %s (VQ nuevo, error %.1f)' % (
            cual, ', '.join(x.lista for x in ([tabla[1], tabla[0]] if cual == 'coches' else [])) or 'solo las muestras', err))
