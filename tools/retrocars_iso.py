#!/usr/bin/env python3
"""retrocars_iso.py: los datos de OutRun RetroCars desde los de la ISO de PS2 (Rev 2.15.75; docs/RETROCARS.md, "RetroCars desde
la ISO de PS2"). Lo usa windows/outrun_taxi.py; tambien a mano:

  python3 -I tools/retrocars_iso.py <datos/> <trabajo/> <recursos/> [--vaina-disco] [--canciones dir]

  <datos/>: los convertidos de tu ISO por tools/regenera.py (sin los Ferrari del jugador) y los coches de RetroCars: los propios
  (del paquete cifrado, tools/paquete_rc.py) y el taxi (de tu Crazy Taxi o de tu disco de RetroCars). Aqui se cambian los ficheros
  que en RetroCars son otros, siempre a partir de los de la ISO (guardados en <trabajo/>/base: se puede repetir):
   - MENU.DAT: los nombres de los coches, las tarjetas de musica, ELEGIR COCHE con los siete, y la pantalla de inicio;
   - SALON.DAT, SPFE.DAT, TABLERO.DAT, RANKSP.DAT, RUTASP.DAT y COCHES.DAT (tools/retrocars.py, tools/sp_tarjetas.py);
   - PARAM.DAT (las camaras de cada coche) y TRAFC.DAT (la caja de choque del Ecto-1);
   - MVTS.VQV: la pelicula del titulo con la fila RetroCars.
  <recursos/>: logo.png, titulo.png (solo la fila "RetroCars": lo demas del logotipo sale de tu ISO), caratula18.png,
  caratula19.png, caratula20.png y titulo.json (el sitio del logotipo en cada cuadro: tools/titulo_retrocars.py). Son del autor y van en el paquete cifrado.
  --canciones: una carpeta con las canciones que NO van en el paquete (CANCIONES, abajo), en mp3 o wav. Las que falten no salen
  en el selector: ni la tarjeta ni la fila."""
import os, shutil, struct, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

BASE = ['MENU.DAT', 'SALON.DAT', 'SPFE.DAT', 'TABLERO.DAT', 'RANKSP.DAT', 'RUTASP.DAT', 'COCHES.DAT', 'PARAM.DAT', 'TRAFC.DAT', 'MVTS.VQV']
# los nombres de los coches: (ficha, nombre, el de la lista, el del SALON que sustituye); el taxi, sin tocar el SALON (es el de tools/conv_salon.py)
NOMBRES = [(12, 'PONTIAC FIREBIRD', None, '550 BARCHETTA'), (10, 'DELOREAN DMC-12', 'DELOREAN', '328 GTS'), (11, 'ECTO-1', None, '512 BB'),
           (7, 'CRAZY TAXI', 'TAXI', None)]
# las canciones de terceros: no van en el paquete. (pista, sitio de tools/menu_tema.py, nombre del fichero en --canciones, frecuencia)
CANCIONES = [(70, 13, 'splash_wave_remaster', 22050), (72, 14, 'knight_rider', 22050), (74, 15, 'power_of_love', 22050), (76, 16, 'ghostbusters', 22050)]
RC_PISTAS = [(12, 67), (14, 72), (15, 74), (16, 76), (17, 78), (18, 80), (19, 82), (20, 84)]   # tarjeta de la seccion RETROCARS -> su pista (comun/menu.c RC_TEMAS)


class Fallo(Exception): pass


def _ej(W, nombre, *cmd):
    """un script de tools/ en otro proceso, con su registro en <trabajo>/registro/rc_<nombre>.txt"""
    os.makedirs(os.path.join(W, 'registro'), exist_ok=True)
    reg = os.path.join(W, 'registro', 'rc_%s.txt' % nombre)
    with open(reg, 'w', encoding='utf-8', errors='replace') as log:
        r = subprocess.run([sys.executable, os.path.join(AQUI, cmd[0])] + [str(x) for x in cmd[1:]], stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise Fallo('fallo tools/%s (ver %s)' % (cmd[0], reg))


def hay(D, f): return os.path.isfile(os.path.join(D, f)) and os.path.getsize(os.path.join(D, f)) > 0


def busca_cancion(E, nombre):
    if E and os.path.isdir(E):
        for f in sorted(os.listdir(E)):
            b, x = os.path.splitext(f)
            if b.lower() == nombre and x.lower() in ('.mp3', '.wav', '.ogg', '.flac', '.m4a'): return os.path.join(E, f)
    return None


def faltan(E):
    """los nombres de las canciones del usuario que no estan en la carpeta E (SPLASH WAVE REMASTER pide tambien su imagen)"""
    import menu_musica
    f = [nombre + '.mp3' for pista, sitio, nombre, frec in CANCIONES if sitio != 13 and not busca_cancion(E, nombre)]
    return f + [x for x in menu_musica.EXTRAS if not (E and os.path.isfile(os.path.join(E, x)))]


def _caratula_neutra():
    """la tarjeta del sitio 13 sin su cancion (no se ve: comun/menu.c la salta; las de detras la necesitan en su sitio)"""
    from PIL import Image
    return Image.new('RGB', (128, 128), (40, 60, 90))


def tarjetas_musica(menu, W, R, informe):
    """las tarjetas 13 a 16 de la lista 2 sobre el MENU.DAT de la ISO (con ALL I WANT de tools/conv_menu.py)"""
    import menu_musica as mm
    D = mm.Dat(menu)
    if D.pan[D.p('MUSICA2')][8] != mm.MARCA:            # (sin la SPLASH WAVE REMASTER del usuario, que pone tools/regenera.py)
        mm.anade(D, _caratula_neutra()); D.escribe(menu)
    for s in (14, 15, 16):
        t = os.path.join(W, 'rc', 'tema%d' % s)
        _ej(W, 'tema%d' % s, 'menu_tema.py', menu, t, '--sitio', s, *(['--caratula', os.path.join(R, 'logo.png')] if s == 16 else []))
        shutil.copyfile(os.path.join(t, 'MENU.DAT'), menu)


def rotulo_taxi(menu):
    """el logotipo del taxi en ELEGIR COCHE: CRAZY TAXI en amarillo con borde negro y una tira de cuadros debajo, con la fuente del menu"""
    import menu_musica as mm, menu_allwant as aw, menu_coche as mc, numpy as np
    from PIL import Image, ImageDraw
    M = mm.Dat(menu); F = M.fuente(); gl = mm.glifos(M, F); si = mc.sprites(M, mc.sitio(M, 0))[0]
    ti, w, h, _, u0, v0, u1, v1 = M.spr[si]; hb = max(2, h // 9)
    borde = mm.texto_rgba(b'CRAZY TAXI', 1.6, aw.NEGRO, gl, F, contorno=0, bold=2); t = mm.texto_rgba(b'CRAZY TAXI', 1.6, aw.AMARILLO, gl, F, contorno=0, bold=1)
    im = Image.new('RGBA', borde.size, (0, 0, 0, 0)); im.alpha_composite(borde); im.alpha_composite(t, ((borde.width - t.width) // 2, (borde.height - t.height) // 2))
    im = im.crop(im.getbbox()); k = min(w / im.width, (h - hb - 1) / im.height); im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.alpha_composite(im, (0, 0)); d = ImageDraw.Draw(out); n = 12; a = im.width // 6; b = im.width * 5 // 6
    for j in range(n):
        x0 = a + (b - a) * j // n; d.rectangle([x0, h - hb, a + (b - a) * (j + 1) // n - 1, h - 1], fill=aw.AMARILLO if j & 1 else aw.NEGRO)
    import modelo
    W, H, fmt, li, _d = M.tex[ti]; a = M.rgba(ti).copy(); x, y = int(round(u0 * W)), int(round(v0 * H)); a[y:y + h, x:x + w] = np.asarray(out)
    M.tex[ti] = (W, H, fmt, li, bytes(modelo.codifica16(a, fmt & 0xff))); M.escribe(menu)


def carrusel(menu, D, informe):
    """el carrusel de la seccion RETROCARS con solo las canciones que hay en los datos, en el orden de comun/menu.c RC_TEMAS (alli
    se cuentan igual: por el fichero)"""
    import menu_musica as mm, menu_tema as mt
    si = [t for t, p in RC_PISTAS if hay(D, 'MUS%d.ADP' % p)]
    if len(si) == len(RC_PISTAS): return si
    M = mm.Dat(menu); mt.quita_l3(M); mt.pon_l3(M, tuple(si)); M.escribe(menu)
    informe('  seccion RETROCARS: %d canciones (faltan %s)' % (len(si), ', '.join('MUS%d' % p for t, p in RC_PISTAS if t not in si)))
    return si


def camaras(D, W):
    """PARAM.DAT y TRAFC.DAT: la fisica y las camaras del taxi (tools/conv_crazytaxi.py: la columna del F40 de tu ISO con las medidas
    del taxi), las camaras de los coches propios y la caja de choque del Ecto-1"""
    from pathlib import Path
    import conv_bloste, conv_crazytaxi, delorean_camara, ecto1_caja, ecto1_camara, movil_cabina
    t = Path(W) / 'rc' / 'param'
    if t.is_dir(): shutil.rmtree(t)
    t.mkdir(parents=True)
    conv_crazytaxi.fisica(os.path.join(D, 'PARAM.DAT'), str(t))
    delorean_camara.ajustar(t / 'PARAM_TAXI.DAT', t / '1'); ecto1_camara.ajustar(t / '1', t / '2')
    conv_bloste.camara(str(t / '2'), str(t / '3')); conv_bloste.OJO, ojo = movil_cabina.OJO, conv_bloste.OJO
    try: conv_bloste.camara(str(t / '3'), str(t / '4'), movil_cabina.MODELO)
    finally: conv_bloste.OJO = ojo
    shutil.copyfile(t / '4', os.path.join(D, 'PARAM.DAT'))
    ecto1_caja.ajustar(Path(D) / 'TRAFC.DAT', t / '5'); shutil.copyfile(t / '5', os.path.join(D, 'TRAFC.DAT'))


def monta(D, W, R, informe=print, vaina_disco=False, titulo=True):
    """los ficheros de BASE de RetroCars en D (datos/), desde los de la ISO"""
    T = os.path.join(W, 'rc'); B = os.path.join(W, 'base')
    if os.path.isdir(T): shutil.rmtree(T)
    os.makedirs(T); os.makedirs(B, exist_ok=True)
    for f in BASE:                                      # (los de la ISO, guardados la primera vez)
        if not hay(B, f): shutil.copyfile(os.path.join(D, f), os.path.join(B, f + '.tmp')); os.replace(os.path.join(B, f + '.tmp'), os.path.join(B, f))
    E = os.path.join(T, 'ent'); os.makedirs(E)
    for f in BASE: shutil.copyfile(os.path.join(B, f), os.path.join(E, f))
    menu = os.path.join(E, 'MENU.DAT')
    informe('== RetroCars: tarjetas de musica y nombres de los coches (MENU.DAT y SALON.DAT de tu ISO)')
    tarjetas_musica(menu, W, R, informe)
    for ficha, nom, lista, viejo in NOMBRES:
        t = os.path.join(T, 'n%d' % ficha); ls = ['--lista', lista] if lista else []
        _ej(W, 'nombre%d' % ficha, 'menu_coche.py', menu, t, '--ficha', ficha, '--nombre', nom, *(ls + (['--color-fijo'] if viejo else [])))
        shutil.copyfile(os.path.join(t, 'MENU.DAT'), menu)
        if ficha == 7: rotulo_taxi(menu)
        if viejo:
            _ej(W, 'salon%d' % ficha, 'salon_coche.py', os.path.join(E, 'SALON.DAT'), t, '--viejo', viejo, '--nombre', nom, *(ls + ['--sin-colores', '--menu', menu]))
            shutil.copyfile(os.path.join(t, 'SALON.DAT'), os.path.join(E, 'SALON.DAT'))
    informe('== RetroCars: la tabla de coches (tools/retrocars.py)')
    from glob import glob
    for f in glob(os.path.join(D, 'COCHE[0-9]*.DAT')):
        try: os.link(f, os.path.join(E, os.path.basename(f)))
        except OSError: shutil.copyfile(f, os.path.join(E, os.path.basename(f)))
    s1, s2 = os.path.join(T, 's1'), os.path.join(T, 's2'); vd = ['--vaina-disco'] if vaina_disco else []
    logo = os.path.join(R, 'logo.png')
    _ej(W, 'tabla1', 'retrocars.py', E, s1, '--sin-vaina')
    for f in glob(os.path.join(E, 'COCHE[0-9]*.DAT')) + [os.path.join(E, x) for x in BASE]:
        if not os.path.exists(os.path.join(s1, os.path.basename(f))): shutil.copyfile(f, os.path.join(s1, os.path.basename(f)))
    _ej(W, 'tabla2', 'retrocars.py', s1, s2, *(vd + ['--emblema', logo, '--blostkira']))
    menu = os.path.join(s1, 'MENU.DAT')
    for f in os.listdir(s2): os.replace(os.path.join(s2, f), os.path.join(s1, f))
    for s, c in ((17, 'logo.png'), (18, 'caratula18.png'), (19, 'caratula19.png'), (20, 'caratula20.png')):
        t = os.path.join(T, 'tema%d' % s)
        _ej(W, 'tema%d' % s, 'menu_tema.py', menu, t, '--sitio', s, '--caratula', os.path.join(R, c)); shutil.copyfile(os.path.join(t, 'MENU.DAT'), menu)
    carrusel(menu, D, informe)
    informe('== RetroCars: OUTRUN2SP, desde el SPFE.DAT de tu ISO (tools/sp_tarjetas.py)')
    _ej(W, 'sp', 'sp_tarjetas.py', os.path.join(E, 'SPFE.DAT'), os.path.join(s1, 'SPFE.DAT'), '--desde-original', '--blostkira',
        '--datos', s1, '--menu', menu, '--mapa-y-records', *vd)
    for f in ('MENU.DAT', 'SALON.DAT', 'SPFE.DAT', 'TABLERO.DAT', 'RANKSP.DAT', 'RUTASP.DAT', 'COCHES.DAT'):
        shutil.copyfile(os.path.join(s1, f), os.path.join(D, f))
    informe('== RetroCars: camaras y caja de choque (PARAM.DAT, TRAFC.DAT)')
    for f in ('PARAM.DAT', 'TRAFC.DAT'): shutil.copyfile(os.path.join(B, f), os.path.join(D, f))
    camaras(D, W)
    if titulo:
        informe('== RetroCars: pantalla de inicio (tools/titulo_retrocars.py; unos minutos)')
        import titulo_retrocars
        titulo_retrocars.aplica(os.path.join(R, 'titulo.png'), B, D, informe=informe, ajuste=os.path.join(R, 'titulo.json') if hay(R, 'titulo.json') else None)
    shutil.rmtree(T, ignore_errors=True)


def canciones(D, W, E, informe=print):
    """MUSnn.ADP de las canciones de CANCIONES que haya en la carpeta E (la 70 / 71, con tools/menu_musica.py en regenera.py)"""
    import menu_tema as mt, nativo
    hechas = []
    for pista, sitio, nombre, frec in CANCIONES:
        if sitio == 13 or hay(D, 'MUS%d.ADP' % pista): continue
        c = busca_cancion(E, nombre)
        if not c: continue
        informe('  %s: MUS%d.ADP' % (os.path.basename(c), pista))
        mt.configura(sitio); mt.audio(c, D, frec=frec, frec_avance=frec); hechas.append(pista)
    return hechas


def main(a):
    vd = '--vaina-disco' in a
    if vd: a.remove('--vaina-disco')
    ti = '--sin-titulo' not in a
    if not ti: a.remove('--sin-titulo')
    can = None
    if '--canciones' in a: i = a.index('--canciones'); can = a[i + 1]; del a[i:i + 2]
    if len(a) != 3: sys.exit(__doc__)
    try:
        if can: canciones(a[0], a[1], can)
        monta(a[0], a[1], a[2], vaina_disco=vd, titulo=ti)
    except Fallo as e: sys.exit(str(e))


if __name__ == '__main__': main(sys.argv[1:])
