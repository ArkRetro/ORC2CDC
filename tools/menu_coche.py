#!/usr/bin/env python3
"""menu_coche.py: el nombre de una ficha de la seleccion de coche de MENU.DAT cambiado por otro (el coche de
tools/conv_stl_coche.py en la ficha de un Ferrari: "PONTIAC FIREBIRD"). DESVIACION pedida: docs/PARIDAD.md.

Uso: python3 -I tools/menu_coche.py <MENU.DAT de entrada> <dir de salida> --ficha N --nombre "PONTIAC FIREBIRD"
                                    [--coches COCHES.DAT] [--maqueta fichero.png] [--color-fijo] [--lista NOMBRE]
  --lista: otro nombre (mas corto) para la lista de abajo; el logotipo lleva --nombre ("DELOREAN DMC-12" no cabe
  legible en los 72 x 18 texeles del nombre de la lista: alli va "DELOREAN").
  --color-fijo: la ficha no cambia de color (ver color_fijo: sin el boton Y ni su aviso en la seleccion).
  Escribe <dir de salida>/MENU.DAT. --coches: el COCHES.DAT de los datos (por defecto, el de la carpeta de MENU.DAT):
  de el sale el modelo de la ficha, y de la tabla de la seleccion de MENU.DAT (MNU2: modelo de cada sitio del
  carrusel) su sitio. Repetible: el mismo MENU.DAT de entrada da el mismo de salida, y parchear dos veces da lo mismo.

Que cambia: en el carrusel de la seleccion (usos COCHE_INFO y COCHE_INFO_T; la ficha k quieta en el cuadro 20 (k + 1))
cada coche tiene dos sprites propios en un atlas de 16 bits sin VQ: el logotipo grande (arriba a la izquierda) y su
nombre en la lista de abajo. Se redibujan EN SU SITIO (mismo rectangulo del atlas, mismo tamano), con la fuente 14 del
propio MENU.DAT el de la lista (tools/menu_musica.py texto_rgba) y la DejaVu Sans Bold del paquete el logotipo (tools/fuentes.py;
sin fuentes del sistema): no cambia ninguna tabla (sprites, piezas,
tramos), ni la VRAM, ni el codigo del menu; el nombre se mueve con el carrusel como los demas. Lo demas de la ficha
(prestaciones, clase, cambio) es lo del Ferrari que estaba: el coche nuevo lleva su fisica."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def sitio(D, modelo):
    """el sitio del carrusel (0..14) del modelo: tabla de coches de MNU2 (u8 modelo[30])"""
    h = struct.unpack_from('<8I', D.mnu2, 0)
    t = list(D.mnu2[h[4]:h[4] + 15])
    if modelo not in t: raise SystemExit('el modelo %d no esta en el carrusel de la seleccion' % modelo)
    return t.index(modelo)

def sprites(D, k):
    """(sprite del logotipo, sprite del nombre de la lista) de la ficha del sitio k"""
    g = D.lay[D.u('COCHE_INFO')][1]; c = 20 * (k + 1); logo = None; nom = None
    for p in D.pie:
        if p[0] != g or not (p[1] <= c < p[1] + max(1, p[3] >> 4)): continue
        w, h = D.spr[p[2]][1:3]
        if p[5] < 200 and w * h > 2000 and (logo is None or w * h > logo[0]): logo = (w * h, p[2])
        if abs(p[5] - 370.9) < 2 and p[11] > 0.98 and w > 20 and (nom is None or p[4] < nom[0]): nom = (p[4], p[2])
    if logo is None or nom is None: raise SystemExit('la ficha del sitio %d no tiene el logotipo y el nombre esperados' % k)
    return logo[1], nom[1]

def _rect(D, si):
    ti, w, h, _, u0, v0, u1, v1 = D.spr[si]; W, H = D.tex[ti][:2]
    r = (int(round(u0 * W)), int(round(v0 * H)), int(round(u1 * W)), int(round(v1 * H)))
    if D.tex[ti][2] & 0x300: raise SystemExit('el atlas %d va en VQ: no se puede redibujar en su sitio' % ti)
    for j, s in enumerate(D.spr):                              # nadie mas en ese rectangulo
        if j == si or s[0] != ti: continue
        q = (s[4] * W, s[5] * H, s[6] * W, s[7] * H)
        if q[0] < r[2] - 0.5 and q[2] > r[0] + 0.5 and q[1] < r[3] - 0.5 and q[3] > r[1] + 0.5:
            raise SystemExit('el sprite %d comparte texeles con el %d' % (si, j))
    return ti, r

def _color(a):
    """el color de la tinta: mediana de los texeles opacos mas oscuros"""
    px = a.reshape(-1, 4); px = px[px[:, 3] > 200]
    if not len(px): return (20, 20, 20, 255)
    lum = px[:, :3].sum(1); px = px[lum <= np.percentile(lum, 50)]
    return tuple(int(x) for x in np.median(px[:, :3], axis=0)) + (255,)

def _texto(nombre, w, h, color, gl, F, contorno, cursiva, mm):
    """el nombre en una imagen de w x h: tan alto como quepa, estrechado si no cabe a lo ancho"""
    from PIL import Image
    s = nombre.encode('ascii'); esc = h / float(F.h); ex = 1.0
    def dib(esc, ex):
        im = mm.texto_rgba(s, esc, color, gl, F, contorno=contorno, escala_x=ex)
        bb = im.getbbox(); im = im.crop(bb) if bb else im
        if cursiva:
            k = 0.22; im2 = Image.new('RGBA', (im.width + int(im.height * k) + 2, im.height), (0, 0, 0, 0))
            im2.paste(im, (int(im.height * k) + 1, 0))
            im = im2.transform(im2.size, Image.AFFINE, (1, k, -im.height * k, 0, 1, 0), Image.BICUBIC)
            bb = im.getbbox(); im = im.crop(bb) if bb else im
        return im
    def ajusta(esc, ex):                                        # tan grande como quepa
        for _ in range(6):
            im = dib(esc, ex); esc *= min(w / im.width, h / im.height)
        return esc
    esc = ajusta(esc, ex); im = dib(esc, ex)
    if im.height < 0.8 * h:                                     # nombre largo: letras estrechas para ganar alto
        ex = max(0.72, im.height / (0.8 * h)); esc = ajusta(h / float(F.h), ex)
    im = dib(esc, ex)
    while im.width > w or im.height > h: esc *= 0.97; im = dib(esc, ex)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.alpha_composite(im, (0, (h - im.height) // 2))
    return np.asarray(out, np.uint8)

def _lista(nombre, w, h, color, gl, F, mm):
    """el nombre con la fuente 14 a todo el alto del rectangulo, estrechado a su ancho si no cabe (los nombres del
    original llenan el alto: mas pequeno se veria otra letra) y con el trazo reforzado lo que pierde al estrechar"""
    from PIL import Image
    im = mm.texto_rgba(nombre.encode('ascii'), 4.0, color, gl, F, contorno=0, SS=2)
    im = im.crop(im.getbbox()); nat = im.width * h / float(im.height)
    if nat > w:                                                 # se va a estrechar: el trazo vertical, mas grueso antes
        im = mm.texto_rgba(nombre.encode('ascii'), 4.0, color, gl, F, contorno=0, SS=2, bold=min(2.5, 1.0 + (nat / w - 1.0) * 4.0))
        im = im.crop(im.getbbox()); nat = im.width * h / float(im.height)
    ww = int(min(w, round(nat))); im = im.resize((ww, h), Image.LANCZOS)
    a = np.asarray(im, np.uint8).copy()
    out = np.zeros((h, w, 4), np.uint8); out[..., :3] = color[:3]; out[:, :ww] = a
    return out

def _logo(nombre, w, h):
    """el logotipo: el nombre en negrita cursiva (la DejaVu Sans Bold del paquete, tools/fuentes.py), negro con el
    borde blanco de los logotipos del original, tan grande como quepa en w x h"""
    from PIL import Image, ImageDraw, ImageFilter
    import fuentes
    SS = 4; k = 0.24; tam = h * SS
    while True:
        f = fuentes.cargar('DejaVuSans-Bold.ttf', tam)
        bb = f.getbbox(nombre); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        W = tw + int(th * k) + 12 * SS; H = th + 8 * SS
        if (W <= w * SS and H <= h * SS) or tam <= 8: break
        tam = int(tam * min(w * SS / W, h * SS / H) * 0.99)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text((4 * SS - bb[0], 4 * SS - bb[1]), nombre, font=f, fill=255)
    m = m.transform(m.size, Image.AFFINE, (1, k, -(H - 4 * SS) * k, 0, 1, 0), Image.BICUBIC)
    borde = m.filter(ImageFilter.MaxFilter(2 * SS + 1))
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    b = Image.new('RGBA', (W, H), (255, 255, 255, 255)); b.putalpha(borde); im.alpha_composite(b)
    t = Image.new('RGBA', (W, H), (18, 14, 14, 255)); t.putalpha(m); im.alpha_composite(t)
    im = im.resize((max(1, W // SS), max(1, H // SS)), Image.LANCZOS)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.alpha_composite(im, (0, (h - im.height) // 2))
    return np.asarray(out, np.uint8)

def parchea(D, ficha, modelo, nombre, lista=None):
    import menu_musica as mm, modelo as mo
    k = sitio(D, modelo); s_logo, s_nom = sprites(D, k)
    F = D.fuente(); gl = mm.glifos(D, F); hechas = {}
    for si, contorno, cursiva in ((s_logo, 1, True), (s_nom, 0, False)):
        ti, r = _rect(D, si)
        if ti not in hechas: hechas[ti] = D.rgba(ti).copy()
        a = hechas[ti]; viejo = a[r[1]:r[3], r[0]:r[2]]
        col = (16, 12, 12, 255) if cursiva else _color(viejo)
        a[r[1]:r[3], r[0]:r[2]] = _logo(nombre, r[2] - r[0], r[3] - r[1]) if cursiva else \
            _lista(lista or nombre, r[2] - r[0], r[3] - r[1], col, gl, F, mm)
    for ti, a in hechas.items():
        W, H, fmt, li, b = D.tex[ti]; nb = mo.codifica16(a, fmt & 0xff)
        assert len(nb) == len(b); D.tex[ti] = (W, H, fmt, li, bytes(nb))
    return k, s_logo, s_nom

def color_fijo(D, k):
    """la ficha del sitio k (y su variante "_t", k + 15, que lleva el mismo coche) con un solo color: en la tabla de
    colores de MNU2 (i16 bit[30][8]: -1 libre, -2 nunca, n el bit de la licencia; detras, i8 color inicial[30]) el 0
    libre y los demas -3 = "color fijo" (comun/menu.c c_fijo: sin boton Y ni su aviso, siempre el color 1)"""
    h = struct.unpack_from('<8I', D.mnu2, 0); b = bytearray(D.mnu2)
    for s in (k, k + 15):
        struct.pack_into('<8h', b, h[4] + 90 + 16 * s, -1, *([-3] * 7)); b[h[4] + 570 + s] = 0
    D.mnu2 = bytes(b)

def main(a):
    def op(n, d=None):
        if n in a: i = a.index(n); v = a[i + 1]; del a[i:i + 2]; return v
        return d
    fijo = '--color-fijo' in a
    if fijo: a.remove('--color-fijo')
    ficha = op('--ficha'); nombre = op('--nombre'); coches = op('--coches'); maq = op('--maqueta'); lista = op('--lista')
    if len(a) != 2 or ficha is None or not nombre: sys.exit(__doc__)
    import menu_musica as mm
    menu, sal = a; ficha = int(ficha)
    c = open(coches or os.path.join(os.path.dirname(os.path.abspath(menu)), 'COCHES.DAT'), 'rb').read()
    if c[:4] != b'CCH1' or not 0 <= ficha < len(c) - 4 or c[4 + ficha] == 0xFF: sys.exit('COCHES.DAT: sin la ficha %d' % ficha)
    D = mm.Dat(menu)
    k, s_logo, s_nom = parchea(D, ficha, c[4 + ficha], nombre.upper(), lista.upper() if lista else None)
    if fijo: color_fijo(D, k)
    os.makedirs(sal, exist_ok=True); ruta = os.path.join(sal, 'MENU.DAT')
    if os.path.islink(ruta): os.unlink(ruta)
    n = D.escribe(ruta)
    print('MENU.DAT: %d bytes; ficha %d (modelo %d) en el sitio %d del carrusel: sprites %d (logotipo) y %d (lista) con "%s"'
          % (n, ficha, c[4 + ficha], k, s_logo, s_nom, nombre.upper()))
    if maq:
        from PIL import Image
        from conv_hud import dibuja_grupo
        D2 = mm.Dat(ruta); V = mm.Vista(D2); img = Image.new('RGBA', (640, 480), (236, 236, 236, 255))
        dibuja_grupo(img, V, D2.lay[D2.u('COCHE_INFO')][1], 20 * (k + 1), 0, 0); img.save(maq)

if __name__ == '__main__':
    main(sys.argv[1:])
