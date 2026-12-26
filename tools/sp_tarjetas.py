#!/usr/bin/env python3
"""sp_tarjetas.py: (Rev 2.15.60) retoques de las tarjetas del frontal de OUTRUN2SP en un SPFE.DAT ya hecho por tools/retrocars.py
(la tira compactada: solo las tarjetas de los huecos con coche). Los datos son del usuario (su disco): no van al repositorio.

--voltea-taxi (SP_TAXI_VOLTEA): en la tarjeta del taxi (hueco 0, la pequena de la tira y la grande del elegido) el coche mira a la
derecha y en las demas a la izquierda: se voltea en horizontal SOLO el dibujo del coche, no las letras ni el marco. Como el fondo
de la tarjeta es un degradado vertical, el de cada fila sale de la mediana de sus pixeles a los lados del coche; el coche (lo
que se aparta mas de LIMITE de ese fondo, de la fila FILA0 de la tarjeta hacia abajo) se borra con ese fondo y se vuelve a poner
volteado dentro de su propio recuadro.

(Rev 2.15.61) --voltea-taxi solo voltea si el coche aun mira a la derecha (retrocars_graf.mira_a_la_izquierda): dos veces no lo
deja como estaba. --desde-original: <SPFE.DAT> es el ORIGINAL del disco del usuario (con las tarjetas de los Ferrari) y se montan
desde el las tarjetas de los coches de RetroCars con hueco en OUTRUN2SP (tools/retrocars.py COCHES, campo sp: con SP_VAINA, 5:
taxi, DeLorean, Firebird, Ecto-1 y vaina, todas con la misma plantilla de retrocars_graf.spfe; con SP_TAXI_PLANTILLA tambien la
del taxi), con el mismo metodo de la 2.15.41 (el atlas compactado a esas tarjetas); --datos: la carpeta con los COCHEnn.DAT (las
fotos) y --menu: un MENU.DAT de RetroCars (la fuente de los rotulos). Siempre parte del original: se puede repetir.

Uso: python3 -I tools/sp_tarjetas.py <SPFE.DAT> <salida/SPFE.DAT> --voltea-taxi [--png dir]
     python3 -I tools/sp_tarjetas.py <SPFE.DAT original> <salida/SPFE.DAT> --desde-original --datos <dir> --menu <MENU.DAT>
     python3 -I tools/sp_tarjetas.py <SPFE.DAT> <salida/SPFE.DAT> --fichas --bloste-a --menu <MENU.DAT>   (Rev 2.15.63)"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))



def tarjetas(B, n=4):
    """(hueco -> {'peq', 'gra', 'nom', 'logo'}) de un SPFE.DAT con la tira compactada (n tarjetas)"""
    import retrocars_graf as rg, conv_fin as cf
    f = cf.duracion(B.A, rg.ESC_TIRA) - 10
    peq = sorted([(p['M'][2, 0], p['tex']) for p in B.piezas(rg.ESC_TIRA, f) if (p['w'], p['h']) == (82, 70)])
    out = []
    for k in range(min(n, len(peq))):
        d = {'peq': peq[k][1]}
        for p in B.piezas(rg.ESC_ELEGIDO, 30 * k + 10):
            x, y = p['M'][2, 0], p['M'][2, 1]
            if (p['w'], p['h']) == (122, 110): d['gra'] = p['tex']
            elif p['h'] == 64 and abs(y - 76) < 2: d['nom'] = p['tex']   # (Rev 2.15.62: como retrocars_graf.sp_sprites)
            elif x >= 390 and 80 <= y <= 100 and p['h'] in (38, 40, 46): d['logo'] = p['tex']
        out.append(d)
    return out


def main():
    ap = argparse.ArgumentParser(description='retoques de las tarjetas de OUTRUN2SP (SPFE.DAT)')
    ap.add_argument('entrada'); ap.add_argument('salida'); ap.add_argument('--voltea-taxi', action='store_true'); ap.add_argument('--png')
    ap.add_argument('--desde-original', action='store_true'); ap.add_argument('--datos'); ap.add_argument('--menu')
    ap.add_argument('--vaina-disco', action='store_true', help='la vaina del disco del usuario: rotulo VAINA (como en ELEGIR COCHE)')
    ap.add_argument('--conserva-de', help='(Rev 2.15.61) un SPFE.DAT ya hecho (el de 4 tarjetas del disco): las tarjetas de sus huecos 1..3 '
                    '(DeLorean, Firebird y Ecto-1) se copian tal cual, pixel a pixel; se rehacen la del taxi y la de la vaina')
    ap.add_argument('--mapa-y-records', action='store_true', help='con --desde-original: RUTASP.DAT y RANKSP.DAT de --datos con los coches de ahora')
    ap.add_argument('--bloste-a', action='store_true', help='(Rev 2.15.62) con BLOSTE-A (retrocars.SP_BLOSTE: el hueco 5); con --conserva-de, '
                    'TODAS las tarjetas, nombres y rotulos de ese fichero se quedan pixel a pixel y solo se hace la nueva')
    ap.add_argument('--blost-movil', action='store_true', help='(Rev 2.15.69) con Blost-movil (el hueco 6), ademas de BlosTeam-A; con --conserva-de, como --bloste-a')
    ap.add_argument('--fichas', action='store_true', help='(Rev 2.15.63) solo las fichas pequenas del coche elegido (escena 2E0011) de un '
                    'SPFE.DAT de RetroCars ya hecho: el nombre de cada coche en vez del Ferrari de su hueco; necesita --menu')
    ap.add_argument('--blostkira', action='store_true', help='(Rev 2.15.79) con BlostKira Bike (el hueco 7), ademas de los otros siete')
    ap.add_argument('--anade-moto', action='store_true', help='(Rev 2.15.79) BlostKira Bike en un SPFE.DAT de RetroCars ya hecho (2.15.69 o posterior), sin el '
                    'original, y en RANKSP.DAT y RUTASP.DAT de --datos; necesita --menu')
    a = ap.parse_args(); a.blost_movil = a.blost_movil or a.blostkira or a.anade_moto; a.bloste_a = a.bloste_a or a.blost_movil
    import retrocars_graf as rg
    B = rg.Banco(a.entrada)
    if a.anade_moto:
        import retrocars as rc, menu_musica as mm
        if not a.datos or not a.menu: ap.error('--anade-moto necesita --datos y --menu')
        rc.activa_moto(); Dm = mm.Dat(a.menu); F = Dm.fuente(); gl = mm.glifos(Dm, F)
        if rg.spfe_anade(B, rc.MOTO, a.datos, gl, F):
            B.escribe(a.salida)
            with open(a.salida, 'rb') as f: b = f.read()
            b, huecos = rc.spfe(b, rc.COCHES)
            with open(a.salida, 'wb') as f: f.write(b)
            cs = [c._replace(nombre=rc.VAINA_DISCO) if 'KIT_VAINA' in c.banderas else c for c in rc.COCHES]   # (los records, repartidos otra vez)
            for n, h in (('RANKSP.DAT', lambda R: rg.ranksp(R, cs, gl, F)), ('RUTASP.DAT', lambda R: rg.rutasp_anade(R, rc.MOTO, a.datos))):
                R = rg.Banco(os.path.join(a.datos, n)); h(R); R.escribe(os.path.join(a.datos, n))
        return
    if a.fichas:
        import retrocars as rc, menu_musica as mm
        if a.bloste_a: rc.activa_bloste()
        if a.blost_movil: rc.activa_movil()
        if a.blostkira: rc.activa_moto()
        if not a.menu: ap.error('--fichas necesita --menu')
        Dm = mm.Dat(a.menu); F = Dm.fuente(); rg.fichas_resumen(B, rc.COCHES, mm.glifos(Dm, F), F)
        if os.path.islink(a.salida): os.unlink(a.salida)
        B.escribe(a.salida); return
    if a.desde_original:
        import retrocars as rc, menu_musica as mm
        if a.bloste_a: rc.activa_bloste()
        if a.blost_movil: rc.activa_movil()
        if a.blostkira: rc.activa_moto()
        if not a.datos or not a.menu: ap.error('--desde-original necesita --datos y --menu')
        Dm = mm.Dat(a.menu); F = Dm.fuente(); gl = mm.glifos(Dm, F)
        rg.spfe(B, rc.COCHES, a.datos, gl, F, nombre_vaina=rc.VAINA_DISCO if a.vaina_disco else None)
        if a.conserva_de and a.bloste_a:                       # (Rev 2.15.62) las de antes, todas
            V = rg.Banco(a.conserva_de); TV = tarjetas(V, 10); TN = tarjetas(B, 10)
            for k in range(len(TV)):
                for c in ('peq', 'gra', 'nom', 'logo'):
                    im = V.imagen(TV[k][c]); assert im.shape == B.imagen(TN[k][c]).shape, (k, c); B.pon(TN[k][c], im)
                    assert np.array_equal(B.imagen(TN[k][c]), im), 'SPFE.DAT: hueco %d %s: no queda igual' % (k, c)
        elif a.conserva_de:                                      # (las de DeLorean, Firebird y Ecto-1, las de antes sin un pixel cambiado)
            V = rg.Banco(a.conserva_de); TV = tarjetas(V, 4); TN = tarjetas(B, 10)
            for k in (1, 2, 3):
                for c in ('peq', 'gra'):
                    im = V.imagen(TV[k][c])
                    if im.shape == B.imagen(TN[k][c]).shape: B.pon(TN[k][c], im)
                    else: print('SPFE.DAT: hueco %d %s de otro tamano: se queda la nueva' % (k, c))
        rg.fichas_resumen(B, rc.COCHES, gl, F)                 # (Rev 2.15.63: todas; en la 2.15.62, solo la de BLOSTE-A)
        if os.path.islink(a.salida): os.unlink(a.salida)
        B.escribe(a.salida)
        with open(a.salida, 'rb') as f: b = f.read()
        b, huecos = rc.spfe(b, rc.COCHES)                     # (el modelo de cada hueco en FSP1: el de su coche o 0xFF)
        with open(a.salida, 'wb') as f: f.write(b)
        print('SPFE.DAT: %d tarjetas de OUTRUN2SP desde el original (huecos %s)' % (len(huecos), huecos))
        if a.mapa_y_records:                                   # (el coche del mapa de la ruta y los rotulos de los records: se rehacen enteros)
            R = rg.Banco(os.path.join(a.datos, 'RUTASP.DAT')); rg.rutasp(R, [c for c in rc.COCHES if c != rc.MOTO], a.datos)
            if rc.MOTO in rc.COCHES: rg.rutasp_anade(R, rc.MOTO, a.datos)   # (Rev 2.15.79: la escena por defecto)
            R.escribe(os.path.join(a.datos, 'RUTASP.DAT'))
            cs = [c._replace(nombre=rc.VAINA_DISCO) if a.vaina_disco and 'KIT_VAINA' in c.banderas else c for c in rc.COCHES]
            R = rg.Banco(os.path.join(a.datos, 'RANKSP.DAT')); rg.ranksp(R, cs, gl, F); R.escribe(os.path.join(a.datos, 'RANKSP.DAT'))
        return
    T = tarjetas(B)
    if a.voltea_taxi and rg.mira_a_la_izquierda(B.imagen(T[0]['gra'])):
        print('SPFE.DAT: el taxi ya mira a la izquierda (nada que voltear)'); a.voltea_taxi = False
    if a.voltea_taxi:
        for c in ('peq', 'gra'):
            si = T[0][c]; antes = B.imagen(si); despues = rg.voltea_coche(antes); B.pon(si, despues)
            if a.png:
                from PIL import Image
                os.makedirs(a.png, exist_ok=True)
                Image.fromarray(np.concatenate([antes, despues], 1)).save(os.path.join(a.png, 'taxi_%s.png' % c))
        print('SPFE.DAT: el coche de las tarjetas del taxi (hueco 0), volteado')
    if os.path.islink(a.salida): os.unlink(a.salida)
    B.escribe(a.salida)


if __name__ == '__main__':
    main()
