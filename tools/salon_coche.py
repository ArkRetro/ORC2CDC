#!/usr/bin/env python3
"""salon_coche.py: el nombre de un coche del SALON (SALON.DAT) cambiado por otro (el coche de tools/conv_stl_coche.py
en la ficha de un Ferrari: "PONTIAC FIREBIRD"). DESVIACION pedida: docs/PARIDAD.md, "Pontiac Firebird".

Uso: python3 -I tools/salon_coche.py <SALON.DAT de entrada> <dir de salida> --nombre "PONTIAC FIREBIRD"
                                     [--viejo "550 BARCHETTA"] [--maqueta fichero.png] [--sin-colores] [--lista NOMBRE]
  --lista: otro nombre (mas corto) para las dos listas; el logotipo lleva --nombre.
  --sin-colores: el coche no tiene colores que comprar: sus filas de la pagina COLORES DEL COCHE se quitan (sin_colores).
  Escribe <dir de salida>/SALON.DAT. Repetible: el mismo SALON.DAT de entrada da el mismo de salida.

Que cambia: los tres sprites del coche en los atlas del salon (paginas FERRARIS y COLORES DEL COCHE): el logotipo
grande de la ficha, su nombre en la lista de coches y su nombre en la lista de colores. Los atlas del salon van en VQ
(ARGB4444, libro de 256 entradas de 2x2): cada sprite se redibuja EN SU SITIO sin tocar el libro; cada bloque de 2x2
del rectangulo toma la entrada del libro mas parecida al dibujo nuevo (los texeles de fuera del rectangulo que
comparten bloque cuentan con su valor de antes). Asi no cambia ningun otro sprite, ninguna tabla ni la VRAM.
Los sprites se buscan por su sitio: --viejo es el coche que se quita y TABLA dice donde estan sus tres sprites (atlas
por su numero de orden entre los del salon y rectangulo); si el SALON.DAT no los tiene ahi con ese tamano, no se
escribe nada. El nombre de las listas va con la fuente 14 del MENU.DAT de al lado (la misma letra del original;
--menu) y el logotipo con la DejaVu Sans Bold del paquete (tools/menu_coche.py)."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# coche que se quita -> [(textura, (x0, y0, x1, y1), 'logo' | 'lista')] (SALON.DAT de tools/conv_salon.py, PAL espanol)
SIN_COLOR = {'550 BARCHETTA': (13, 28), '328 GTS': (11, 26), '512 BB': (3, 18)}   # modelos del coche (normal y "_t") en la pagina COLORES
TABLA = {'550 BARCHETTA': [(6, (0, 0, 282, 29), 'logo'), (6, (0, 171, 114, 186), 'lista'), (47, (0, 162, 214, 187), 'lista')],
         # la ficha 10 (el DeLorean, docs/DELOREAN.md): logotipo "328GTS", "328 GTS" de la lista y de la de colores
         '328 GTS': [(6, (375, 71, 508, 98), 'logo'), (6, (68, 230, 127, 245), 'lista'), (47, (0, 61, 104, 86), 'lista')],
         # la ficha 11 (el Ecto-1, docs/ECTO1.md): logotipo "BB512", "512 BB" de la lista y de la de colores
         '512 BB': [(6, (0, 132, 140, 169), 'logo'), (6, (0, 234, 51, 249), 'lista'), (47, (370, 135, 457, 160), 'lista')]}

def vq_redibuja(tex, rect, nuevo):
    """tex = (W, H, fmt, lista, bytes) en VQ; nuevo: RGBA del rectangulo. Devuelve los bytes con los indices de los
    bloques del rectangulo cambiados por la entrada del libro mas cercana (el libro no se toca)"""
    import vq
    from modelo import twiddle
    W, H, fmt, li, b = tex; f = fmt & 0xff
    assert fmt & 0x300 and len(b) >= 2048 + W * H // 4
    a = vq.decodifica(b, W, H, f).astype(float)
    x0, y0, x1, y1 = rect; a[y0:y1, x0:x1] = nuevo
    libro = np.frombuffer(b[:2048], np.uint16).reshape(256, 4).astype(np.uint32)
    if f == 2: L = np.stack([((libro >> 8) & 15) * 17, ((libro >> 4) & 15) * 17, (libro & 15) * 17, (libro >> 12) * 17], -1)
    elif f == 0: L = np.stack([((libro >> 10) & 31) * 255 // 31, ((libro >> 5) & 31) * 255 // 31, (libro & 31) * 255 // 31, (libro >> 15) * 255], -1)
    else: L = np.stack([(libro >> 11) * 255 // 31, ((libro >> 5) & 63) * 255 // 63, (libro & 31) * 255 // 31, libro * 0 + 255], -1)
    L = L.astype(float)                                         # (256, 4 texeles en orden twiddled, RGBA)
    tw = twiddle(W, H); idx = bytearray(b[2048:2048 + W * H // 4])
    pes = np.sqrt(vq.PESO)
    def premul(c):                                              # el color de un texel transparente no cuenta
        c = c.copy(); c[..., :3] *= c[..., 3:4] / 255.0; c[..., 3] *= 2.0; return c * pes   # (el alfa, la forma, pesa doble)
    Lp = premul(L).reshape(256, 16)
    bx0, by0, bx1, by1 = x0 // 2, y0 // 2, (x1 + 1) // 2, (y1 + 1) // 2
    for by in range(by0, by1):
        for bx in range(bx0, bx1):
            y, x = 2 * by, 2 * bx
            blo = np.stack([a[y, x], a[y + 1, x], a[y, x + 1], a[y + 1, x + 1]])     # orden twiddled dentro del bloque
            d = ((Lp - premul(blo).reshape(1, 16)) ** 2).sum(1)
            idx[int(tw[y, x]) >> 2] = int(d.argmin())
    return b[:2048] + bytes(idx) + b[2048 + len(idx):]

def sin_colores(D, modelos):
    """las filas de la pagina COLORES DEL COCHE de esos modelos, fuera: comun/menu.c salta las filas cuyo registro
    tiene el modelo 0 en la tabla k_modelo de SAL1 (asi se quitaron las del taxi); ni se ven ni se pueden comprar, y
    las demas filas conservan su objeto y su bit. Devuelve cuantas filas se quitan"""
    r = bytearray(D.raw); i = r.find(b'SAL1')
    if i < 0: raise SystemExit('SALON.DAT sin el bloque SAL1')
    o = i + 8 + 259 * 12 + 0xd1 * 4 + 26 * 4 + 392          # k_modelo[30], k_ficha[30], k_fila[110] {u8 registro, i8 color}
    km = list(struct.unpack_from('<30i', r, o)); n = 0
    nz = [v for v in km if v]                                   # (con las filas de otro coche ya quitadas: ceros de mas)
    if not all(0 <= v < 30 for v in km) or len(set(nz)) != len(nz): raise SystemExit('SAL1: la tabla de colores no es la esperada')
    for m in modelos:
        struct.pack_into('<i', r, o + 4 * m, 0)
        n += sum(1 for j in range(110) if r[o + 240 + 2 * j] == m)
    D.raw = bytes(r)
    return n

def parchea(D, Dm, viejo, nombre, lista=None):
    import menu_musica as mm, menu_coche as mc
    if viejo not in TABLA: raise SystemExit('no se donde estan los sprites de "%s" (TABLA)' % viejo)
    F = Dm.fuente(); gl = mm.glifos(Dm, F); hechos = []
    for ti, r, clase in TABLA[viejo]:
        if ti >= len(D.tex) or not D.tex[ti][2] & 0x300: raise SystemExit('SALON.DAT: el atlas %d no es el esperado' % ti)
        W, H = D.tex[ti][:2]; si = None
        for j, s in enumerate(D.spr):
            if s[0] == ti and tuple(int(round(v)) for v in (s[4] * W, s[5] * H, s[6] * W, s[7] * H)) == r: si = j
        if si is None: raise SystemExit('SALON.DAT: no hay un sprite en %s del atlas %d' % (r, ti))
        w, h = r[2] - r[0], r[3] - r[1]
        if clase == 'logo': im = mc._logo(nombre, w, h)
        else:
            viejo_px = D.rgba(ti)[r[1]:r[3], r[0]:r[2]]
            im = mc._lista(lista or nombre, w, h, mc._color(viejo_px), gl, F, mm)
        D.tex[ti] = D.tex[ti][:4] + (vq_redibuja(D.tex[ti], r, im.astype(float)),)
        hechos.append((si, ti, r, clase))
    return hechos

def main(a):
    def op(n, d=None):
        if n in a: i = a.index(n); v = a[i + 1]; del a[i:i + 2]; return v
        return d
    sincol = '--sin-colores' in a
    if sincol: a.remove('--sin-colores')
    nombre = op('--nombre'); viejo = op('--viejo', '550 BARCHETTA'); menu = op('--menu'); maq = op('--maqueta'); lista = op('--lista')
    if len(a) != 2 or not nombre: sys.exit(__doc__)
    import menu_musica as mm
    ent, sal = a
    D = mm.Dat(ent); Dm = mm.Dat(menu or os.path.join(os.path.dirname(os.path.abspath(ent)), 'MENU.DAT'))
    hechos = parchea(D, Dm, viejo.upper(), nombre.upper(), lista.upper() if lista else None)
    nf = sin_colores(D, SIN_COLOR[viejo.upper()]) if sincol else 0
    os.makedirs(sal, exist_ok=True); ruta = os.path.join(sal, 'SALON.DAT')
    if os.path.islink(ruta): os.unlink(ruta)
    n = D.escribe(ruta)
    print('SALON.DAT: %d bytes; "%s" -> "%s": %s' % (n, viejo.upper(), nombre.upper(),
          ', '.join('sprite %d (%s, atlas %d)' % (h[0], h[3], h[1]) for h in hechos)) + ('; %d filas de COLORES fuera' % nf if sincol else ''))
    if maq:
        from PIL import Image
        D2 = mm.Dat(ruta); ims = []
        for ti in sorted({h[1] for h in hechos}):
            im = Image.new('RGBA', D2.tex[ti][:2], (236, 236, 236, 255)); im.alpha_composite(Image.fromarray(D2.rgba(ti), 'RGBA')); ims.append(im)
        out = Image.new('RGBA', (max(i.width for i in ims), sum(i.height for i in ims))); y = 0
        for im in ims: out.paste(im, (0, y)); y += im.height
        out.save(maq)

if __name__ == '__main__':
    main(sys.argv[1:])
