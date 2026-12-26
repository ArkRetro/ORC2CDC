#!/usr/bin/env python3
"""retrocars.py: los coches del jugador de OutRun RetroCars en UNA tabla (COCHES, abajo) y lo que sale de ella
(Rev 2.15.40, pedido del usuario: fuera los Ferrari del jugador en todos los modos; docs/RETROCARS.md, "Coches de
RetroCars (tabla unica)").

Uso: python3 -I tools/retrocars.py <datos de entrada> <datos de salida> [--maqueta hoja.png] [--titulo imagen] [--vaina-disco] [--emblema [logo.png]] [--bloste-a]
  <datos de entrada>: una carpeta de datos con el MENU.DAT de 15 coches (el de la 2.15.39 o anterior, con los
  Ferrari): de su carrusel salen la ficha de prestaciones y el logotipo de cada coche (campo 'origen').
  Escribe en <datos de salida> (fichero nuevo; si alli hay un enlace, se quita el enlace, su destino no se toca):
   - MENU.DAT: la pantalla ELEGIR COCHE con solo los coches de la tabla, en su orden (carrusel compactado: sitios
     0..N-1 seguidos, tramos COCHEk y MUEVEk(k+1) nuevos), la lista de abajo con solo sus nombres, los puntos de
     abajo, uno por coche, el escudo de la cabecera cambiado por uno propio de RetroCars (dibujado aqui, sin
     logotipos de nadie) y las dos texturas de la pantalla (512x256 + 512x256) en UNA de 512x256 con solo lo que se
     usa. MNU2: modelo, desbloqueo y colores POR COCHE (de su sitio de origen; -1 en el desbloqueo = siempre
     abierto) y 0xFF en los sitios que sobran (comun/menu.c cuenta los coches por ahi: N_COCHES ya no es fijo).
   - COCHES.DAT: 'CCH1' y el modelo de cada ficha; 0xFF en las que no son de la tabla (sin COCHEnn.DAT).
  Repetible: la misma entrada da la misma salida. No vale un MENU.DAT ya compactado como entrada.
  --titulo imagen (Rev 2.15.43): ademas, la pantalla de inicio con el logotipo del usuario (tools/titulo_retrocars.py:
  la textura TITULO_LOGO de MENU.DAT y la pelicula MVTS.VQV; la imagen es del usuario y no va al repositorio).
  --vaina-disco (Rev 2.15.48): la vaina es la del disco del usuario (tools/conv_vaina.py): su rotulo es VAINA_DISCO en
  vez de el de la de serie. Sobre un MENU.DAT ya compactado tambien se rehace TABLERO.DAT: los coches nuevos con su
  rotulo en los records (antes salian con el de los Ferrari de antes).

Anadir un coche: una linea en COCHES (ficha = su COCHEnn.DAT, modelo = la columna de fisica que usa, nombres,
banderas del kit, color fijo, desbloqueo y 'origen' = el sitio del carrusel original cuya ficha de prestaciones lleva,
el del Ferrari cuya fisica hereda) y su COCHEnn.DAT / COCHEnnL.DAT en los datos. El logotipo: el del sitio de origen
si 'logo' es None; con 'logo' = "texto" se dibuja ese texto (tools/menu_coche.py _logo, DejaVu Sans Bold). El codigo
del menu no se toca."""
import os, struct, sys
from collections import namedtuple
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BLOSTE_A = False                    # (Rev 2.15.62) --bloste-a: BLOSTE-A (ficha 13) en la tabla. Sin la opcion, los 5 coches de la 2.15.61: su
                                    # COCHE13.DAT sale del modelo del usuario (tools/conv_bloste.py) y sin el la tarjeta no tendria coche
Coche = namedtuple('Coche', 'ficha modelo nombre lista banderas fijo desbloqueo origen logo sp tarjeta barras', defaults=(True, None))
# ficha: COCHEnn.DAT; modelo: car+0x11 (fisica, HUD); nombre: el de la ficha (logotipo, salon); lista: el de la lista
# de abajo; banderas: las del kit del coche (KIT1 de su COCHEnn.DAT, tools/conv_*.py; aqui solo informativas);
# fijo: un solo color (sin boton Y); desbloqueo: -1 siempre abierto, None el de su sitio de origen, n bit de la
# licencia; origen: sitio del carrusel de 15 del MENU.DAT original (ficha de prestaciones, colores y logotipo);
# logo: None = el del sitio de origen, o un texto que se dibuja; sp: hueco (0..9) del frontal de OUTRUN2SP (SPFE.DAT
# FSP1) o None (los huecos de la tabla, 0..n-1 seguidos: comun/fsp.c ensena hasta el ultimo); tarjeta: False si el
# hueco ya lleva la tarjeta del coche (el taxi), si no se dibuja (tools/retrocars_graf.py); barras (Rev 2.15.48): None,
# las de la ficha de prestaciones de su sitio, o (manejo, velocidad maxima, aceleracion) en puntos de 0 a 10
COCHES = [
    Coche(12, 13, 'PONTIAC FIREBIRD', 'FIREBIRD', 'KIT_SALTO|KIT_TURBO', True, -1, 12, None, 2),
    Coche(10, 11, 'DELOREAN DMC-12', 'DELOREAN', 'KIT_DELOREAN', True, -1, 8, None, 1),
    Coche(11, 3, 'ECTO-1', 'ECTO-1', 'KIT_ECTO', True, None, 10, None, 3),
    Coche(7, 0, 'CRAZY TAXI', 'TAXI', '', False, None, 2, None, 0, False),   # (desbloqueo en el codigo: comprado en el Salon)
    # (Rev 2.15.45) la vaina de carreras (docs/VAINA.md): la de serie (tools/vaina_serie.py) o la del disco del usuario
    # (tools/conv_vaina.py); la ficha de prestaciones del Enzo (sitio 14, modelo 5). Sin hueco en OUTRUN2SP (sp None:
    # su mapa de la ruta, RUTASP, solo tiene 4 cuadros de coche que tomar)
    # (Rev 2.15.48) ficha de prestaciones propia: punta 330 km/h (la mas alta), agarre x 1,18 y la aceleracion del Firebird
    # (Rev 2.15.61, SP_VAINA) hueco 4 de OUTRUN2SP: su tarjeta (tools/retrocars_graf.py foto_vaina: cables, arco y el hueco de ahora)
    # solo se puede montar desde el SPFE.DAT original (con las tarjetas de los Ferrari: tools/sp_tarjetas.py --desde-original)
    Coche(9, 5, 'VAINA RC', 'VAINA', 'KIT_VAINA', True, -1, 14, 'VAINA RC', None, True, (7, 10, 6)),
]
# (Rev 2.15.62) BLOSTE-A: el coche del usuario (su modelo de Astra + Blender, tools/conv_bloste.py), en la ficha 13, con la fisica
# del DeLorean (modelo 4 en la tabla, unico; demo/main.c BLOSTE_FISICA le pone la columna del DeLorean), la ficha de prestaciones
# del Testarossa (sitio 8)
SP_BLOSTE = True                    # (Rev 2.15.62) BLOSTE-A tambien en el frontal de OUTRUN2SP (hueco 5, detras de la vaina); False = solo en ELEGIR COCHE
# (Rev 2.15.64) se llama BlosTeam-A (antes BLOSTE-A), escrito asi, con minusculas, en todas partes
NOMBRE_BLOSTE = 'BlosTeam-A'
BLOSTE = Coche(13, 4, NOMBRE_BLOSTE, NOMBRE_BLOSTE, '', True, -1, 8, NOMBRE_BLOSTE, 5 if SP_BLOSTE else None, True, None)   # (las barras: las del DeLorean, su misma fisica; una ficha propia no cabe en el atlas)


def activa_bloste():
    """anade BLOSTE-A al final de COCHES (la tarjeta 6), una sola vez"""
    if BLOSTE not in COCHES: COCHES.append(BLOSTE)


# (Rev 2.15.69) Blost-movil: el coche del usuario (tools/conv_movil.py), ficha 14, modelo 8 en la tabla (unico) con la fisica del DeLorean
# y la ficha de prestaciones de los anadidos (PLANTILLA); hueco 6 de OUTRUN2SP
SP_MOVIL = True
NOMBRE_MOVIL = 'Blost-movil'
MOVIL = Coche(14, 8, NOMBRE_MOVIL, NOMBRE_MOVIL.upper(),   # (el de la lista lo escribe el juego con la fuente del menu, que no tiene la 'v' minuscula)
              '', True, -1, 8, NOMBRE_MOVIL, 6 if SP_MOVIL else None, True, None)


def activa_movil():
    """anade Blost-movil al final de COCHES (la tarjeta 7), detras de BlosTeam-A y una sola vez"""
    activa_bloste()
    if MOVIL not in COCHES: COCHES.append(MOVIL)


# (Rev 2.15.79) BlostKira Bike: la moto del usuario (tools/conv_moto.py), ficha 8, modelo 2 en la tabla (unico) con la fisica del DeLorean y la
# ficha de prestaciones de los anadidos (PLANTILLA); hueco 7 de OUTRUN2SP. Dos "colores" (boton Y): con casco y sin el
SP_MOTO = True
NOMBRE_MOTO = 'BlostKira Bike'
MOTO = Coche(8, 2, NOMBRE_MOTO, 'BLOSTKIRA', '', False, -1, 8, NOMBRE_MOTO, 7 if SP_MOTO else None, True, (9, 9, 9))
DOS_COLORES = (8,)                  # fichas con solo los colores 1 y 2 abiertos


def activa_moto():
    """anade la BlostKira Bike al final de COCHES (la tarjeta 8), detras de Blost-movil y una sola vez"""
    activa_movil()
    if MOTO not in COCHES: COCHES.append(MOTO)


SP_VAINA = True                     # (Rev 2.15.61) la vaina en el frontal de OUTRUN2SP (hueco 4); False = la 2.15.41-60 (sin hueco)
if SP_VAINA: COCHES = [c._replace(sp=4) if c.ficha == 9 else c for c in COCHES]
SP_TAXI_PLANTILLA = True            # (Rev 2.15.61) la tarjeta del taxi en OUTRUN2SP hecha como las demas (retrocars_graf.spfe), no la suya
if SP_TAXI_PLANTILLA: COCHES = [c._replace(tarjeta=True) if c.ficha == 7 else c for c in COCHES]
if BLOSTE_A: activa_bloste()
EMBLEMA = False                     # (Rev 2.15.51) --emblema: la tarjeta de la vaina con el emblema de tools/vaina_emblema.py
EMBLEMA_PNG = None                  # (Rev 2.15.52) --emblema <png>: con el logo del usuario (su imagen; no va al repositorio)
LOGO_EMBLEMA = (140, 34)            # (Rev 2.15.52) el logotipo de la vaina con el logo del usuario: mas alto, para que se lea


def logo_usuario(ruta, w, h, nombre='VAINA', mc=None):
    """(Rev 2.15.52) el logotipo de la tarjeta con el logo del usuario (un PNG con alfa): el logo a la izquierda, h x h,
    reducido con el alfa premultiplicado (sin halo oscuro en el borde) y el nombre a su derecha con el rotulo de siempre
    (menu_coche._logo). RGBA (h, w, 4)"""
    from PIL import Image
    im = Image.open(ruta).convert('RGBA'); bb = im.getbbox()
    if bb: im = im.crop(bb)
    a = np.asarray(im, np.float64) / 255.0; a[..., :3] *= a[..., 3:4]       # premultiplicado: el color del fondo transparente no cuenta
    lado = max(im.width, im.height); cu = np.zeros((lado, lado, 4)); y0 = (lado - im.height) // 2; x0 = (lado - im.width) // 2
    cu[y0:y0 + im.height, x0:x0 + im.width] = a
    p = Image.fromarray(np.uint8(np.round(cu * 255)), 'RGBA').resize((h, h), Image.LANCZOS)
    q = np.asarray(p, np.float64) / 255.0; al = q[..., 3:4]
    q[..., :3] = np.where(al > 1e-3, q[..., :3] / np.maximum(al, 1e-3), 0.0)  # de vuelta a recto
    out = np.zeros((h, w, 4), np.uint8); out[:, :h] = np.uint8(np.round(np.clip(q, 0, 1) * 255))
    if mc is not None and w - h > 20:
        t = mc._logo(nombre, w - h - 4, max(12, h * 2 // 3)); y = (h - t.shape[0]) // 2
        out[y:y + t.shape[0], h + 4:h + 4 + t.shape[1]] = t
    return out
VAINA_DISCO = 'VAINA'               # (Rev 2.15.48) --vaina-disco: el rotulo de la vaina del disco del usuario (neutro, otro que el de serie)
SPR_BARRA, SPR_PUNTO_BARRA, PUNTO_DX = 164, 168, 10   # (Rev 2.15.48) la barra gris de una prestacion (10 puntos) y su punto rojo
N_SITIOS = 15                       # sitios por variante en MNU2 (comun/menu.c c_indice: cursor + 15 variante)
N_FICHAS = 15                       # fichas de COCHES.DAT
ATLAS_DOBLE = True                  # (Rev 2.15.62) si el atlas de ELEGIR COCHE no cabe, al doble de alto
LOGO_BLOSTE = (150, 28)             # (alto: el nombre y la linea de debajo)
BLOSTE_LINEA = 'Dise\u00f1o: ArkRetro'   # (Rev 2.15.62) bajo el nombre de BLOSTE-A en ELEGIR COCHE; '' = sin ella

LINEA = {13: BLOSTE_LINEA, 14: 'Base 3D: Dsk001 (CC BY 4.0)', 8: BLOSTE_LINEA}   # (Rev 2.15.69) ficha -> la linea de debajo del nombre (Blost-movil: el credito que pide la licencia de su geometria)


def logo_dos_lineas(mc, nombre, linea, w, h):
    """(Rev 2.15.62) el logotipo de ELEGIR COCHE (menu_coche._logo) en los 2/3 de arriba y debajo una linea pequena, blanca con
    borde oscuro (DejaVu Sans Bold)"""
    from PIL import Image, ImageDraw
    import fuentes
    h1 = int(h * 0.66); arriba = mc._logo(nombre, w, h1)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.alpha_composite(Image.fromarray(arriba), (0, 0))
    SS = 4; hl = (h - h1) * SS; f = fuentes.cargar('DejaVuSans-Bold.ttf', hl); bb = f.getbbox(linea)
    t = Image.new('RGBA', (bb[2] - bb[0] + 4 * SS, hl + 2 * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    d.text((2 * SS - bb[0], SS - bb[1]), linea, font=f, fill=(255, 255, 255, 255), stroke_width=SS, stroke_fill=(20, 16, 16, 255))
    k = min(w / (t.width / SS), (h - h1) / (t.height / SS), 1.0)
    t = t.resize((max(1, int(t.width / SS * k)), max(1, int(t.height / SS * k))), Image.LANCZOS)
    out.alpha_composite(t, (2, h1 + (h - h1 - t.height) // 2))
    return np.asarray(out, np.uint8)             # (Rev 2.15.62) el de BLOSTE-A, mas pequeno: con seis coches el atlas de 512x256 va casi lleno
LOGO_NUEVO = (192, 25)               # (Rev 2.15.45) el logotipo de un coche nuevo en un MENU.DAT compactado (cabe en el atlas)
PLANTILLA = 13                      # (Rev 2.15.45) modelo cuya ficha de prestaciones lleva un coche nuevo en un MENU.DAT compactado
FICHA_PRESENTACION = 12             # demo/main.c FICHA_INI: el coche del arranque y de la atraccion
PASO = 20                           # cuadros entre sitios del carrusel (sitio k quieto en el cuadro 20 (k + 1))
LISTA_Y = (355.0, 377.0)            # piezas de la lista de nombres (y)
PUNTOS_Y = (386.0, 396.0)           # piezas de la fila de puntos (y)
LOGO_Y = 250.0                      # por encima: el logotipo (entra y sale de lado)
SPR_SEP, SPR_PUNTO, SPR_PUNTO_ON, SPR_ESCUDO = 156, 175, 176, 154
ALFA_LISTA = (1.0, 0.7, 0.5, 0.3, 0.15, 0.06)
X_LISTA, Y_NOMBRE, Y_SEP, H_NOMBRE = 63.0, 370.9, 370.0, 18
X_PUNTOS, PASO_PUNTOS, Y_PUNTOS = 66.0, 16.0, 391.0


def comprueba(coches=COCHES):
    assert 0 < len(coches) <= N_SITIOS, 'entre 1 y %d coches' % N_SITIOS
    f = [c.ficha for c in coches]; m = [c.modelo for c in coches]
    assert len(set(f)) == len(f) and len(set(m)) == len(m), 'fichas y modelos sin repetir'
    assert all(0 <= c.ficha < N_FICHAS and 0 <= c.modelo < 15 and 0 <= c.origen < N_SITIOS for c in coches)
    assert any(c.desbloqueo == -1 for c in coches), 'al menos un coche siempre abierto (licencia nueva)'
    assert FICHA_PRESENTACION in f, 'el coche de la presentacion tiene que estar en la tabla'
    sp = sorted(c.sp for c in coches if c.sp is not None)
    assert sp == list(range(len(sp))), 'los huecos de OUTRUN2SP, 0..n-1 seguidos (comun/fsp.c ensena hasta el ultimo)'
    return True


def activas(D, g, f):
    """piezas del grupo g vivas en el cuadro f"""
    return [p for p in D.pie if p[0] == g and p[1] <= f < p[1] + max(1, p[3] >> 4)]


def _es(p, r): return r[0] <= p[5] <= r[1]


def ficha_de_sitio(D, g, s):
    """las piezas de la ficha (logotipo y prestaciones; sin la lista ni los puntos) del sitio s quieto"""
    return [p for p in activas(D, g, PASO * (s + 1)) if not _es(p, LISTA_Y) and not _es(p, PUNTOS_Y) and -200 < p[4] < 840]


def barras(fp, n):
    """(Rev 2.15.48) la ficha de prestaciones con sus propias barras: los puntos rojos de cada una de las tres barras
    grises (de izquierda a derecha: manejo, velocidad maxima y aceleracion) se quitan y se ponen n[k] puntos, en el
    sitio y con el aspecto de los de la ficha (los mismos sprites)"""
    bs = sorted((p for p in fp if p[2] == SPR_BARRA), key=lambda p: p[4])
    pts = sorted((p for p in fp if p[2] == SPR_PUNTO_BARRA), key=lambda p: p[4])
    assert len(bs) == 3 and pts, 'ficha sin las tres barras'
    out = [p for p in fp if p[2] != SPR_PUNTO_BARRA]
    for k, b in enumerate(bs):
        mios = [p for p in pts if (k == 0 or p[4] > (bs[k - 1][4] + b[4]) / 2) and (k == 2 or p[4] < (b[4] + bs[k + 1][4]) / 2)]
        assert mios, 'barra %d sin puntos' % k
        x0 = mios[0][4]
        for j in range(max(0, min(10, n[k]))):
            q = list(mios[0]); q[4] = x0 + PUNTO_DX * j; out.append(tuple(q))
    return out


def _nombre(texto, col, gl, F, mm):
    from PIL import Image
    im = mm.texto_rgba(texto.encode('ascii'), 4.0, col, gl, F, contorno=0, SS=2)
    im = im.crop(im.getbbox()); w = max(1, int(round(im.width * H_NOMBRE / float(im.height))))
    if w > 170: w = 170
    return np.asarray(im.resize((w, H_NOMBRE), Image.LANCZOS), np.uint8)


def escudo(w, h):
    """escudo propio de RetroCars (dibujo original): escudo gris oscuro con borde claro, banda de cuadros arriba y
    las letras RC; ningun logotipo de terceros"""
    from PIL import Image, ImageDraw
    import fuentes
    SS = 4; W, H = w * SS, h * SS
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    pts = [(0, 0), (W - 1, 0), (W - 1, int(H * 0.62)), (W // 2, H - 1), (0, int(H * 0.62))]
    d.polygon(pts, fill=255)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    borde = Image.new('RGBA', (W, H), (236, 236, 236, 255)); im.paste(borde, (0, 0), m)
    m2 = Image.new('L', (W, H), 0); e = 3 * SS
    ImageDraw.Draw(m2).polygon([(e, e), (W - 1 - e, e), (W - 1 - e, int(H * 0.62) - e // 2), (W // 2, H - 1 - 2 * e),
                                (e, int(H * 0.62) - e // 2)], fill=255)
    fondo = Image.new('RGBA', (W, H), (34, 34, 40, 255)); im.paste(fondo, (0, 0), m2)
    dd = ImageDraw.Draw(im); c = (W - 2 * e) // 6; y0 = e + SS
    for k in range(6):                                        # banda de cuadros (bandera de meta)
        for f in range(2):
            if (k + f) % 2 == 0: dd.rectangle([e + k * c, y0 + f * c, e + (k + 1) * c - 1, y0 + (f + 1) * c - 1], fill=(236, 236, 236, 255))
    f = fuentes.cargar('DejaVuSans-Bold.ttf', int(H * 0.30))
    bb = f.getbbox('RC'); tw = bb[2] - bb[0]
    dd.text(((W - tw) // 2 - bb[0], int(H * 0.36) - bb[1]), 'RC', font=f, fill=(214, 40, 32, 255))
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.uint8)


def empaqueta(trozos, W, H):
    """horizonte (skyline), de mayor a menor area: {clave: (w, h)} -> {clave: (x, y)}; la fila 0 libre hasta x = 2
    1 texel de separacion. (Rev 2.15.45) Si no cabe en ese orden, prueba de mas alto a mas bajo, de mas ancho a mas
    estrecho y por el lado mayor (el primer orden que quepa; con los 4 coches de la 2.15.41 cabe en el primero: mismos
    bytes)"""
    ordenes = (lambda k: (-trozos[k][0] * trozos[k][1], str(k)), lambda k: (-trozos[k][1], -trozos[k][0], str(k)),
               lambda k: (-trozos[k][0], -trozos[k][1], str(k)), lambda k: (-max(trozos[k]), -min(trozos[k]), str(k)))
    for orden in ordenes:
        alto = np.zeros(W, int); pos = {}; falla = None
        for k in sorted(trozos, key=orden):
            w, h = trozos[k]; mejor = None
            for x in range(0, W - w + 1):
                y = int(alto[x:x + w].max())
                if y + h <= H and (mejor is None or y < mejor[1]): mejor = (x, y)
            if mejor is None: falla = (k, w, h); break
            x, y = mejor; pos[k] = mejor; alto[x:x + w] = y + h + 1
        if falla is None: return pos
    raise SystemExit('el atlas de ELEGIR COCHE no cabe en %dx%d (%s de %dx%d; %d de %d texeles en uso)'
                     % (W, H, falla[0], falla[1], falla[2], sum(w * h for w, h in trozos.values()), W * H))


def menu(D, coches=COCHES, mm=None, mc=None):
    """el MENU.DAT leido (15 coches) con el carrusel de los coches de la tabla; devuelve un resumen"""
    import modelo as mo
    pc = D.p('COCHE'); t0, nt = D.pan[pc][5], D.pan[pc][6]
    h = struct.unpack_from('<8I', D.mnu2, 0); o = h[4]
    mod = list(D.mnu2[o:o + 30])
    compacto = 0xFF in mod                                    # (Rev 2.15.45) un MENU.DAT ya compactado (2.15.40 o posterior)
    if compacto:
        # anadir coches a uno ya compactado: los coches que ya tiene salen de su sitio (por el modelo); uno nuevo, con la
        # ficha de prestaciones de PLANTILLA (el Firebird) y su logotipo dibujado ('logo' obligatorio)
        assert nt == 1, 'MENU.DAT compactado con %d texturas en ELEGIR COCHE' % nt
        tiene = [m for m in mod[:N_SITIOS] if m != 0xFF]
        plantilla = tiene.index(PLANTILLA) if PLANTILLA in tiene else 0
        def src(c): return tiene.index(c.modelo) if c.modelo in tiene else plantilla
        for c in coches:
            assert c.modelo in tiene or c.logo, '%s: coche nuevo sin logotipo propio' % c.nombre
    else:
        assert nt == 2, 'MENU.DAT: la pantalla COCHE no tiene las dos texturas del original'
        def src(c): return c.origen
        for c in coches:
            assert mod[c.origen] == c.modelo, 'sitio %d: modelo %d, la tabla dice %d' % (c.origen, mod[c.origen], c.modelo)
    N = len(coches); F = D.fuente(); gl = mm.glifos(D, F)
    rgba = {t: D.rgba(t) for t in range(t0, t0 + nt)}
    def recorte(si):
        ti, w, hh, _, u0, v0, u1, v1 = D.spr[si]; Wt, Ht = D.tex[ti][:2]
        x0, y0 = int(round(u0 * Wt)), int(round(v0 * Ht)); x1, y1 = int(round(u1 * Wt)), int(round(v1 * Ht))
        return rgba[ti][y0:y1, x0:x1]
    # tinta de los nombres de la lista: la del nombre del sitio 0
    gi = D.lay[D.u('COCHE_INFO')][1]
    p0 = [p for p in activas(D, gi, PASO) if abs(p[5] - Y_NOMBRE) < 1 and p[11] > 0.98]
    tinta = mc._color(recorte(p0[0][2])) if p0 else (60, 60, 60, 255)
    # piezas nuevas de los dos grupos
    nuevos = {}                                               # clave -> RGBA (sprites nuevos)
    for i, c in enumerate(coches): nuevos[('nom', i)] = _nombre(c.lista, tinta, gl, F, mm)
    logos = {}
    for i, c in enumerate(coches):
        if c.logo and EMBLEMA and 'KIT_VAINA' in c.banderas and EMBLEMA_PNG:   # (Rev 2.15.52, --emblema <png>) el logo del usuario
            nuevos[('logo', i)] = logo_usuario(EMBLEMA_PNG, *((254, 48) if not compacto else LOGO_EMBLEMA), nombre=c.logo.upper(), mc=mc)
        elif c.logo and EMBLEMA and 'KIT_VAINA' in c.banderas:   # (Rev 2.15.51, --emblema) el emblema propio (tools/vaina_emblema.py)
            import vaina_emblema; nuevos[('logo', i)] = vaina_emblema.logo_tarjeta(*((254, 33) if not compacto else LOGO_NUEVO), nombre=c.logo.upper())
        elif c.logo and c.ficha in LINEA and LINEA[c.ficha]:           # (Rev 2.15.62) BLOSTE-A y debajo "Diseno: ArkRetro"
            nuevos[('logo', i)] = logo_dos_lineas(mc, c.logo, LINEA[c.ficha], *((254, 33) if not compacto else LOGO_BLOSTE))
        elif c.logo: nuevos[('logo', i)] = mc._logo(c.logo if c.ficha in LINEA else c.logo.upper(), *((254, 33) if not compacto else LOGO_BLOSTE if c.ficha in LINEA else LOGO_NUEVO))
    piezas = []; usados = set()
    for nomg in ('COCHE_INFO', 'COCHE_INFO_T'):
        g = D.lay[D.u(nomg)][1]
        fichas = []
        for i, c in enumerate(coches):
            fp = ficha_de_sitio(D, g, src(c))
            if c.logo:                                        # (el logotipo propio en vez del del sitio)
                fp = [p for p in fp if p[5] >= LOGO_Y] + [(g, 0, ('logo', i), 0, 130.0, 130.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)]
            if c.barras: fp = barras(fp, c.barras)
            fichas.append(fp)
        def pon(f, p, dx=0.0, al=1.0):
            if al <= 0.004: return
            piezas.append((g, f, p[2], (p[3] & 15) | 2 << 4, p[4] + dx, p[5], p[6], p[7], p[8], p[9], p[10], p[11] * al))
        def lista(f, j, t):
            """la lista entre el sitio j (t = 0) y el j + 1 (t = 1)"""
            def lay(s):
                x = {}; a = {}; l = X_LISTA
                for k in range(s, N):
                    w = nuevos[('nom', k)].shape[1]; r = k - s; al = ALFA_LISTA[r] if r < len(ALFA_LISTA) else 0.0
                    x[('nom', k)] = l; a[('nom', k)] = al
                    if k < N - 1: x[('sep', k)] = l + w + 9; a[('sep', k)] = al
                    l += w + 18
                l = X_LISTA
                for k in range(s - 1, -1, -1):
                    w = nuevos[('nom', k)].shape[1]; l -= w + 18
                    x[('nom', k)] = l; a[('nom', k)] = 0.0; x[('sep', k)] = l + w + 9; a[('sep', k)] = 0.0
                return x, a
            x0, a0 = lay(j); x1, a1 = lay(min(j + 1, N - 1)) if t > 0 else (x0, a0)
            for k in x0:
                x = x0[k] + (x1[k] - x0[k]) * t; al = a0[k] + (a1[k] - a0[k]) * t
                if al <= 0.004: continue
                if k[0] == 'nom': piezas.append((g, f, k, 2 << 4, x, Y_NOMBRE, 0.0, 9.0, 0.0, 1.0, 1.0, al))
                else: piezas.append((g, f, SPR_SEP, 2 << 4, x, Y_SEP, 3.5, 2.0, 0.0, 1.0, 1.0, al))
            for k in range(N): piezas.append((g, f, SPR_PUNTO, 2 << 4, X_PUNTOS + PASO_PUNTOS * k, Y_PUNTOS, 0.0, 2.5, 0.0, 1.0, 1.0, 1.0))
            on = j + (1 if t >= 0.5 else 0)
            piezas.append((g, f, SPR_PUNTO_ON, 2 << 4, X_PUNTOS + PASO_PUNTOS * on, Y_PUNTOS, 0.0, 2.5, 0.0, 1.0, 1.0, 1.0))
        for f in range(0, PASO * N + 1, 2):
            j, r = divmod(f - PASO, PASO)
            if f <= PASO: j, r = 0, 0                         # (ENTRA: el primer coche quieto)
            t = r / float(PASO)
            if r == 0:
                for p in fichas[j]: pon(f, p)
                lista(f, j, 0.0)
            elif j + 1 < N:
                for p in fichas[j]:
                    if p[5] < LOGO_Y: pon(f, p, -270.0 * t, 1.0 - t)
                    else: pon(f, p, 0.0, max(0.0, 1.0 - 2.0 * t))
                for p in fichas[j + 1]:
                    if p[5] < LOGO_Y: pon(f, p, 300.0 * (1.0 - t), t)
                    else: pon(f, p, 0.0, max(0.0, 2.0 * t - 1.0))
                lista(f, j, t)
        D.grp[g][1] = PASO * N + 1
        u = D.u(nomg)
        D.tra = [tr for tr in D.tra if tr[1] != u]
        D.tra.append([b'ENTRA', u, 0, PASO, 0, 0, 0])
        for k in range(N): D.tra.append([b'COCHE%d' % k, u, PASO * (k + 1), PASO * (k + 1), 2, 0, 0])
        for k in range(N - 1): D.tra.append([b'MUEVE%d%d' % (k, k + 1), u, PASO * (k + 1), PASO * (k + 2), 0, 0, 0])
    gs = {D.lay[D.u(n)][1] for n in ('COCHE_INFO', 'COCHE_INFO_T')}
    D.pie = [p for p in D.pie if p[0] not in gs] + piezas
    # atlas nuevo: lo que usan las piezas de la pantalla (sprites de sus dos texturas) y lo nuevo
    del_panel = {i for i, s in enumerate(D.spr) if t0 <= s[0] < t0 + nt}
    for p in D.pie:
        if not isinstance(p[2], tuple) and p[2] in del_panel: usados.add(p[2])
    usados.add(SPR_ESCUDO)
    trozos = {}
    for si in sorted(usados):
        a = escudo(D.spr[si][1], D.spr[si][2]) if si == SPR_ESCUDO else recorte(si)
        trozos[si] = a
    trozos.update(nuevos)
    W, H, fmt, li = D.tex[t0][:4]
    try: pos = empaqueta({k: (v.shape[1], v.shape[0]) for k, v in trozos.items()}, W, H)
    except SystemExit:                                          # (Rev 2.15.62) con seis coches no cabe: el atlas al doble de alto (+256 KB de VRAM en el menu)
        if not ATLAS_DOBLE: raise
        H *= 2; print('ELEGIR COCHE: el atlas no cabe en %dx%d: a %dx%d' % (W, H // 2, W, H))
        pos = empaqueta({k: (v.shape[1], v.shape[0]) for k, v in trozos.items()}, W, H)
    atlas = np.zeros((H, W, 4), np.uint8)
    for k, (x, y) in pos.items(): a = trozos[k]; atlas[y:y + a.shape[0], x:x + a.shape[1]] = a
    vy, vx = [int(v[-1]) for v in np.nonzero(atlas[..., 3] == 0)]   # un texel transparente: lo que no se usa
    datos = bytes(mo.codifica16(atlas, fmt & 0xff)); assert len(datos) == len(D.tex[t0][4]) * (H // D.tex[t0][1])
    D.tex[t0] = (W, H, fmt, li, datos)
    spr = list(D.spr)
    for si in del_panel:
        if si in pos:
            x, y = pos[si]; w, hh = trozos[si].shape[1], trozos[si].shape[0]
            spr[si] = (t0, w, hh, D.spr[si][3], x / W, y / H, (x + w) / W, (y + hh) / H)
        else: spr[si] = (t0, D.spr[si][1], D.spr[si][2], D.spr[si][3], vx / W, vy / H, (vx + 1) / W, (vy + 1) / H)   # (sin uso: transparente)
    idx = {}
    for k in nuevos:
        x, y = pos[k]; w, hh = trozos[k].shape[1], trozos[k].shape[0]
        idx[k] = len(spr); spr.append((t0, w, hh, 0, x / W, y / H, (x + w) / W, (y + hh) / H))
    D.spr = spr
    D.pie = [p if not isinstance(p[2], tuple) else (p[0], p[1], idx[p[2]]) + tuple(p[3:]) for p in D.pie]
    # fuera la segunda textura de la pantalla
    tam_q = 0
    if nt == 2:
        q = t0 + 1; tam_q = len(D.tex[q][4])
        del D.tex[q]
        D.spr = [tuple([s[0] - 1 if s[0] > q else s[0]] + list(s[1:])) for s in D.spr]
        for i, pp in enumerate(D.pan):
            if i == pc: pp[6] = 1; pp[7] = len(datos)
            elif pp[5] > q: pp[5] -= 1
    import menu_musica
    menu_musica._reordena(D)
    # MNU2: los coches por sitio
    b = bytearray(D.mnu2)
    des = list(struct.unpack_from('<30h', b, o + 30)); cb = list(struct.unpack_from('<240h', b, o + 90))
    ci = list(struct.unpack_from('<30b', b, o + 570))
    nmod = [0xFF] * 30; ndes = [0] * 30; ncb = [-2] * 240; nci = [0] * 30
    for i, c in enumerate(coches):
        for v in (0, 1):
            s, d = src(c) + 15 * v, i + 15 * v
            nmod[d] = mod[s] if not compacto or c.modelo in tiene else c.modelo + 15 * v;   # (la variante: modelo + 15)
            ndes[d] = des[s] if (c.desbloqueo is None or v) else c.desbloqueo
            ncb[8 * d:8 * d + 8] = cb[8 * s:8 * s + 8]; nci[d] = ci[s]
            if c.fijo: ncb[8 * d:8 * d + 8] = [-1] + [-3] * 7; nci[d] = 0
            elif c.ficha in DOS_COLORES: ncb[8 * d:8 * d + 8] = [-1, -1] + [-2] * 6; nci[d] = 0   # (Rev 2.15.79)
    b[o:o + 30] = bytes(nmod); struct.pack_into('<30h', b, o + 30, *ndes)
    struct.pack_into('<240h', b, o + 90, *ncb); struct.pack_into('<30b', b, o + 570, *nci)
    D.mnu2 = bytes(b)
    return {'compacto': compacto, 'coches': N, 'sprites_atlas': len(pos), 'vram_antes': len(datos) + tam_q, 'vram': len(datos),
            'piezas': len(piezas), 'modelos': nmod[:N] + nmod[15:15 + N]}


SA_NFILA, SA_NPRECIO = 259, 0xd1                 # comun/menu.c sa_t


def salon(d, coches=COCHES):
    """SALON.DAT: en el bloque SAL1 el sitio de la seleccion de cada registro (c_ficha / k_ficha, comun/menu.c sa_t)
    pasa al del carrusel compactado (los coches de la tabla); los de los Ferrari quedan en su sitio viejo, que ya no
    tiene coche (cerrados y sin coche 3D). Devuelve (bytes, cambios)"""
    b = bytearray(d); o = b.find(b'SAL1'); assert o >= 0 and b.count(b'SAL1') == 1, 'SALON.DAT sin un SAL1'
    cm = o + 8 + 12 * SA_NFILA + 4 * SA_NPRECIO + 4 * 26
    mapa = {}
    for i, c in enumerate(coches):
        for v in (0, 1): mapa[c.origen + 15 * v] = i + 15 * v
    n = 0
    for off in (cm + 240, cm + 512):
        f = list(struct.unpack_from('<30i', b, off))
        assert all(0 <= x < 30 for x in f), 'SAL1: sitios fuera de rango (ya cambiado?)'
        g = [mapa.get(x, 30 + x) for x in f]          # (30 + sitio viejo: sin coche)
        n += sum(1 for x, y in zip(f, g) if x != y and y < 30)
        struct.pack_into('<30i', b, off, *g)
    # (Rev 2.15.41) COLORES: los registros de los Ferrari con el modelo 0 en k_modelo (comun/menu.c salta sus filas,
    # como las del taxi); COCHES: comun/menu.c solo ensena los registros con c_ficha < 30
    km = list(struct.unpack_from('<30i', b, cm + 392)); kf = struct.unpack_from('<30i', b, cm + 512)
    for i in range(30):
        if kf[i] >= 30: km[i] = 0
    struct.pack_into('<30i', b, cm + 392, *km)
    return bytes(b), n


SP_HUECOS = 10
SP_SIN = 0xFF                                   # modelo / voz de un hueco sin coche (comun/fsp.c: no se puede elegir)


def spfe(d, coches=COCHES):
    """SPFE.DAT: en FSP1 (comun/fsp.c tab_t) el modelo de cada hueco del frontal de OUTRUN2SP: el de su coche de la
    tabla (campo sp) o 0xFF (hueco cerrado); y sin voz del coche en ninguno (las voces del frontal dicen el nombre de
    un Ferrari). Devuelve (bytes, huecos con coche)"""
    b = bytearray(d); o = b.find(b'FSP1'); assert o >= 0 and b.count(b'FSP1') == 1, 'SPFE.DAT sin un FSP1'
    c = o + 4 + 564 * 12 + 4 * 10 + 4 * 64 + 4 * 16 * 6
    voz = c + 4 * 100 + 4 * 160 + 4 * 10 + 4 * 10
    sp = {x.sp: x.modelo for x in coches if x.sp is not None}
    assert len(sp) == len([x for x in coches if x.sp is not None]) and all(0 <= k < SP_HUECOS for k in sp)
    for k in range(SP_HUECOS):
        struct.pack_into('<I', b, c + 40 * k, sp.get(k, SP_SIN))
        struct.pack_into('<I', b, voz + 4 * k, SP_SIN)
    for x in coches:                                        # (Rev 2.15.79) los dos "colores" de la moto (con casco y sin el), no los del Ferrari del hueco
        if x.ficha in DOS_COLORES and x.sp is not None: struct.pack_into('<16I', b, c + 400 + 64 * x.sp, 2, 1, 2, *[0] * 13)
    return bytes(b), sorted(sp)


def coches_dat(coches=COCHES):
    m = [0xFF] * N_FICHAS
    for c in coches: m[c.ficha] = c.modelo
    return b'CCH1' + bytes(m)


def _escribe(ruta, datos):
    if os.path.islink(ruta): os.unlink(ruta)
    tmp = ruta + '.tmp'
    with open(tmp, 'wb') as f: f.write(datos)
    os.replace(tmp, ruta)


def graficos(ent, sal, Dm, mm):
    """(Rev 2.15.41) los graficos de los coches de la tabla fuera de ELEGIR COCHE (tools/retrocars_graf.py): tarjetas
    del frontal de OUTRUN2SP, rotulos de los records (TABLERO, RANKSP) y el coche del mapa de la ruta (RUTASP). Las
    fotos salen de los COCHEnn.DAT de la carpeta de salida o, si alli no estan todos (windows/outrun_taxi.py, con la
    salida aparte), de los de la entrada"""
    import retrocars_graf as rg
    F = Dm.fuente(); gl = mm.glifos(Dm, F)
    fotos = sal if all(os.path.isfile(os.path.join(sal, 'COCHE%02d.DAT' % c.ficha)) for c in COCHES) else ent
    B = rg.Banco(os.path.join(sal, 'SPFE.DAT')); rg.spfe(B, COCHES, fotos, gl, F)
    rg.fichas_resumen(B, COCHES, gl, F); B.escribe(os.path.join(sal, 'SPFE.DAT'))   # (Rev 2.15.63)
    B = rg.Banco(os.path.join(ent, 'TABLERO.DAT')); rg.tablero(B, COCHES, gl, F); B.escribe(os.path.join(sal, 'TABLERO.DAT'))
    B = rg.Banco(os.path.join(ent, 'RANKSP.DAT')); rg.ranksp(B, COCHES, gl, F); B.escribe(os.path.join(sal, 'RANKSP.DAT'))
    B = rg.Banco(os.path.join(ent, 'RUTASP.DAT')); rg.rutasp(B, COCHES, fotos); B.escribe(os.path.join(sal, 'RUTASP.DAT'))
    B = rg.Banco(os.path.join(sal, 'SALON.DAT')); rg.salon(B, COCHES, fotos, Dm); B.escribe(os.path.join(sal, 'SALON.DAT'))


def salon_moto(ent, sal, Dm):
    """(Rev 2.15.79) BlostKira Bike, si esta en la tabla, en el Salon (tools/retrocars_graf.py)"""
    import retrocars_graf as rg
    k = [i for i, c in enumerate(COCHES) if c.ficha == 8]; e = os.path.join(ent, 'SALON.DAT')
    if not k or not os.path.isfile(e): return
    B = rg.Banco(e)
    if rg.salon_moto(B, COCHES[k[0]], k[0], Dm):
        s = os.path.join(sal, 'SALON.DAT')
        if os.path.islink(s): os.unlink(s)
        B.escribe(s)


def maqueta(ruta, maq):
    """la hoja de ELEGIR COCHE (los coches quietos y a medio camino, de dia y de noche)"""
    import menu_musica as mm
    from PIL import Image
    from conv_hud import dibuja_grupo
    D2 = mm.Dat(ruta); V = mm.Vista(D2); N = len(COCHES); ims = []
    cs = [PASO * (k + 1) for k in range(N)] + [PASO * (k + 1) + PASO // 2 for k in range(N - 1)]
    for nomg in ('COCHE_INFO', 'COCHE_INFO_T'):
        for c in cs:
            img = Image.new('RGBA', (640, 480), (236, 236, 236, 255))
            for n_ in ('CABECERA_COCHE', nomg):
                u = D2.lay[D2.u(n_)]; G = V.grp[u[1]]; dibuja_grupo(img, V, u[1], min(c if n_ == nomg else 60, G['n'] - 1), u[3], u[4])
            ims.append(img)
    cols = len(cs); hoja = Image.new('RGBA', (320 * cols, 240 * 2))
    for i, im in enumerate(ims): hoja.paste(im.resize((320, 240)), ((i % cols) * 320, (i // cols) * 240))
    hoja.save(maq)



def main(a):
    global COCHES, EMBLEMA
    global EMBLEMA_PNG
    if '--emblema' in a:
        i = a.index('--emblema'); EMBLEMA = True; del a[i]
        if i < len(a) and a[i].lower().endswith('.png'): EMBLEMA_PNG = a[i]; del a[i]   # (Rev 2.15.52) --emblema <png>: el logo del usuario
    if '--bloste-a' in a: a.remove('--bloste-a'); activa_bloste()   # (Rev 2.15.62; antes de cambiar COCHES: los valores por defecto son esta lista)
    if '--blost-movil' in a: a.remove('--blost-movil'); activa_movil()   # (Rev 2.15.69)
    if '--blostkira' in a: a.remove('--blostkira'); activa_moto()   # (Rev 2.15.79)
    if '--sin-vaina' in a:                                  # (Rev 2.15.75) solo los cuatro de la 2.15.44; la vaina, en la segunda pasada, con los
        a.remove('--sin-vaina')                             # coches nuevos (tools/retrocars_iso.py): asi el atlas de ELEGIR COCHE cabe en 512x256
        COCHES[:] = [c for c in COCHES if 'KIT_VAINA' not in c.banderas]
    if '--vaina-disco' in a:                                # (Rev 2.15.48) la vaina del disco del usuario: su rotulo, VAINA_DISCO
        a.remove('--vaina-disco')
        COCHES = [c._replace(nombre=VAINA_DISCO, logo=VAINA_DISCO) if 'KIT_VAINA' in c.banderas else c for c in COCHES]
    maq = None
    if '--maqueta' in a: i = a.index('--maqueta'); maq = a[i + 1]; del a[i:i + 2]
    tit = None                                              # (Rev 2.15.43) --titulo: tools/titulo_retrocars.py
    if '--titulo' in a: i = a.index('--titulo'); tit = a[i + 1]; del a[i:i + 2]
    if len(a) != 2: sys.exit(__doc__)
    ent, sal = a; comprueba()
    import menu_musica as mm, menu_coche as mc
    D = mm.Dat(os.path.join(ent, 'MENU.DAT'))
    r = menu(D, COCHES, mm, mc)
    import retrocars_graf as rg
    rg.escudos(D, escudo, SPR_ESCUDO)                       # (Rev 2.15.41) el de las demas cabeceras, el mismo
    os.makedirs(sal, exist_ok=True)
    ruta = os.path.join(sal, 'MENU.DAT')
    if os.path.islink(ruta): os.unlink(ruta)
    tmp = ruta + '.tmp'; n = D.escribe(tmp); os.replace(tmp, ruta)
    _escribe(os.path.join(sal, 'COCHES.DAT'), coches_dat())
    if r['compacto']:                                       # (Rev 2.15.45) coches anadidos a un disco de la 2.15.40 o posterior
        print('MENU.DAT (ya compactado: coches nuevos anadidos al final): %d bytes; %d coches en ELEGIR COCHE (modelos %s); '
              'SALON, SPFE, TABLERO, RANKSP y RUTASP sin cambios (los coches de antes siguen en su sitio)' % (n, r['coches'], r['modelos']))
        print('COCHES.DAT: fichas %s' % ', '.join('%d=modelo %d' % (c.ficha, c.modelo) for c in COCHES))
        if os.path.isfile(os.path.join(ent, 'TABLERO.DAT')):   # (Rev 2.15.48) los records de los coches nuevos, con su rotulo
            import retrocars_graf as rg
            F = D.fuente(); gl = mm.glifos(D, F)
            B = rg.Banco(os.path.join(ent, 'TABLERO.DAT')); rg.tablero_anade(B, COCHES, gl, F)
            tb = os.path.join(sal, 'TABLERO.DAT')
            if os.path.islink(tb): os.unlink(tb)
            B.escribe(tb)
        salon_moto(ent, sal, D)
        if tit: print('AVISO: --titulo no se aplica sobre un MENU.DAT ya compactado (ya lleva su pantalla de inicio)')
        if maq: maqueta(ruta, maq)
        return
    sd, ns = salon(open(os.path.join(ent, 'SALON.DAT'), 'rb').read())
    _escribe(os.path.join(sal, 'SALON.DAT'), sd)
    fd, hs = spfe(open(os.path.join(ent, 'SPFE.DAT'), 'rb').read())
    _escribe(os.path.join(sal, 'SPFE.DAT'), fd)
    print('SPFE.DAT: coches en los huecos %s del frontal de OUTRUN2SP; los demas cerrados; sin voces de coche' % hs)
    graficos(ent, sal, D, mm); salon_moto(sal, sal, D)
    print('SALON.DAT: %d registros de coche al sitio nuevo; los de los Ferrari, sin coche' % ns)
    print('MENU.DAT: %d bytes; %d coches en ELEGIR COCHE (modelos %s), %d piezas en el carrusel, atlas %d sprites, '
          'VRAM de la pantalla %dK -> %dK' % (n, r['coches'], r['modelos'], r['piezas'], r['sprites_atlas'],
                                               r['vram_antes'] >> 10, r['vram'] >> 10))
    print('COCHES.DAT: fichas %s' % ', '.join('%d=modelo %d' % (c.ficha, c.modelo) for c in COCHES))
    if tit:
        import titulo_retrocars
        print('Pantalla de inicio (tools/titulo_retrocars.py, logotipo de %s):' % os.path.basename(tit))
        titulo_retrocars.aplica(tit, ent, sal)
    if maq: maqueta(ruta, maq)

if __name__ == '__main__':
    main(sys.argv[1:])
