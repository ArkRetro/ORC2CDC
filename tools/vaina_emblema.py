#!/usr/bin/env python3
"""vaina_emblema.py: (Rev 2.15.51, docs/VAINA.md) el emblema de la vaina del disco en ELEGIR COCHE, diseno ORIGINAL de
RetroCars para la marca del usuario (ArkRetro), hecho aqui a mano, sin recursos de nadie: un hexagono cian con dos
propulsores estilizados (capsulas inclinadas hacia delante, con su llama) unidos por un arco electrico en zigzag y dos
rayas de velocidad; y las letras ARKRETRO / VAINA con un trazo propio (segmentos rectos inclinados sobre una rejilla de 4 x
6, sin ninguna tipografia). Colores de la marca: azul marino, azul y cian.

Uso: python3 -I tools/vaina_emblema.py <salida.png> [--tam 256]   (el emblema grande, para verlo)
     logo_tarjeta(w, h): el logotipo de la tarjeta (w x h RGBA): el emblema y VAINA, con ARKRETRO debajo."""
import argparse, math
import numpy as np

AZUL_OSC, AZUL, CIAN, BLANCO = (8, 20, 48, 255), (30, 110, 230, 255), (70, 225, 255, 255), (235, 250, 255, 255)

# trazos de cada letra en una rejilla de 4 de ancho x 6 de alto (0,0 abajo a la izquierda): listas de polilineas
LETRAS = {
    'A': [[(0, 0), (0, 4), (1, 6), (3, 6), (4, 4), (4, 0)], [(0, 3), (4, 3)]],
    'R': [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    'K': [[(0, 0), (0, 6)], [(4, 6), (1, 3), (4, 0)], [(0, 3), (1, 3)]],
    'E': [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]],
    'T': [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    'O': [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)]],
    'V': [[(0, 6), (0, 2), (2, 0), (4, 2), (4, 6)]],
    'I': [[(2, 0), (2, 6)]],
    'N': [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    ' ': [],
}


def texto(d, s, x, y, alto, col, grueso, incl=0.22, sep=1.6):
    """las letras de s con su trazo propio; (x, y) arriba a la izquierda, alto en pixeles; devuelve el ancho"""
    u = alto / 6.0; cx = x
    for ch in s:
        for pl in LETRAS.get(ch, []):
            pts = [(cx + (px + (py * incl)) * u, y + (6 - py) * u) for px, py in pl]
            d.line(pts, fill=col, width=max(1, int(round(grueso))), joint='curve')
        cx += (4 + sep) * u
    return cx - x - sep * u


def ancho_texto(s, alto, sep=1.6): u = alto / 6.0; return len(s) * (4 + sep) * u - sep * u


def emblema(tam=256, SS=4):
    """el emblema (tam x tam RGBA)"""
    from PIL import Image, ImageDraw
    W = tam * SS; c = W / 2.0
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def hexa(r, rot=30.0): return [(c + r * math.cos(math.radians(rot + 60 * k)), c + r * math.sin(math.radians(rot + 60 * k))) for k in range(6)]
    d.polygon(hexa(W * 0.48), fill=CIAN); d.polygon(hexa(W * 0.44), fill=AZUL_OSC)
    d.polygon(hexa(W * 0.40), outline=AZUL, width=max(1, W // 90))
    # rayas de velocidad (abajo a la izquierda)
    for k in range(3):
        y = c + W * (0.08 + 0.07 * k); d.line([(c - W * 0.36, y), (c - W * (0.18 - 0.03 * k), y)], fill=AZUL, width=W // 70)
    # dos propulsores: capsulas inclinadas 25 grados hacia delante (arriba a la derecha), con su llama detras
    ang = math.radians(-25.0); ca, sa = math.cos(ang), math.sin(ang)
    def rot(px, py, ox, oy): return (ox + px * ca - py * sa, oy + px * sa + py * ca)
    for ox, oy in ((c - W * 0.06, c - W * 0.10), (c + W * 0.06, c + W * 0.12)):
        L, R = W * 0.20, W * 0.045
        cuerpo = [rot(-L, -R, ox, oy), rot(L * 0.7, -R, ox, oy), rot(L, 0, ox, oy), rot(L * 0.7, R, ox, oy), rot(-L, R, ox, oy)]
        llama = [rot(-L, -R * 0.7, ox, oy), rot(-L - W * 0.12, 0, ox, oy), rot(-L, R * 0.7, ox, oy)]
        d.polygon(llama, fill=(255, 170, 60, 255)); d.polygon(cuerpo, fill=AZUL, outline=CIAN, width=W // 120)
        d.line([rot(-L * 0.2, -R, ox, oy), rot(-L * 0.2, R, ox, oy)], fill=CIAN, width=W // 110)
    # el arco electrico en zigzag entre los dos
    a = np.array(rot(0, 0, c - W * 0.06, c - W * 0.10)); b = np.array(rot(0, 0, c + W * 0.06, c + W * 0.12))
    n = b - a; perp = np.array([-n[1], n[0]]) / (np.linalg.norm(n) + 1e-9); pts = []
    for k in range(9):
        t = k / 8.0; off = (0 if k in (0, 8) else (1 if k % 2 else -1)) * W * 0.035
        pts.append(tuple(a + n * t + perp * off))
    d.line(pts, fill=CIAN, width=W // 45, joint='curve'); d.line(pts, fill=BLANCO, width=W // 140)
    # ARKRETRO abajo
    alto = W * 0.07; aw = ancho_texto('ARKRETRO', alto)
    texto(d, 'ARKRETRO', c - aw / 2, c + W * 0.22, alto, BLANCO, W / 100)
    return np.asarray(im.resize((tam, tam), Image.LANCZOS), np.uint8)


def logo_tarjeta(w, h, nombre='VAINA', SS=4):
    """el logotipo de la tarjeta (w x h RGBA): el emblema a la izquierda, el nombre y ARKRETRO debajo, en pequeno"""
    from PIL import Image, ImageDraw
    W, H = w * SS, h * SS
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    e = Image.fromarray(emblema(h * SS, 1)); im.alpha_composite(e, (0, 0))
    x0 = H + 3 * SS; alto = H * 0.50
    texto(d, nombre, x0, H * 0.06, alto, (20, 30, 60, 255), H / 11)
    texto(d, 'ARKRETRO', x0, H * 0.66, H * 0.26, AZUL, H / 22)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.uint8)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('salida'); ap.add_argument('--tam', type=int, default=256)
    a = ap.parse_args()
    from PIL import Image
    Image.fromarray(emblema(a.tam)).save(a.salida)
    t = logo_tarjeta(192, 25); Image.fromarray(t).resize((192 * 4, 25 * 4), Image.NEAREST).save(a.salida.replace('.png', '_tarjeta.png'))
    print(a.salida)


if __name__ == '__main__':
    main()
