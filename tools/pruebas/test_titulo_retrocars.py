"""tools/titulo_retrocars.py: la pantalla de inicio de RetroCars con el logotipo del usuario (Rev 2.15.43), con un
logotipo sintetico (sin datos del juego ni la imagen del usuario)."""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from PIL import Image, ImageDraw
import titulo_retrocars as tr


def _cifra(d, x, y, forma, col):
    """una 'cifra' de bloques (38 x 90) distinta segun forma"""
    if forma == 0: d.rectangle([x, y, x + 37, y + 89], outline=col, width=8)                      # "0"
    elif forma == 1:                                                                              # "2"
        d.rectangle([x, y, x + 37, y + 8], fill=col); d.rectangle([x + 29, y, x + 37, y + 45], fill=col)
        d.polygon([(x + 37, y + 40), (x + 8, y + 82), (x, y + 82), (x + 29, y + 40)], fill=col)
        d.rectangle([x, y + 81, x + 37, y + 89], fill=col)
    else: d.ellipse([x, y + 30, x + 37, y + 89], outline=col, width=8); d.rectangle([x, y, x + 8, y + 60], fill=col)


def _logo(formas, abajo):
    im = Image.new('RGB', (397, 198), 'white'); d = ImageDraw.Draw(im)
    for i, (x, w) in enumerate(((4, 30), (44, 26), (80, 22), (110, 34), (150, 30), (186, 36))):   # "OutRun" fijo
        d.rectangle([x, 6 + 3 * i, x + w, 134], outline=(20, 40, 140), width=7)
    d.line([(10, 140), (220, 136)], fill=(20, 60, 150), width=3)
    for j, f in enumerate(formas): _cifra(d, tr.HUECO0 + 2 + tr.PASO * j, 46, f, (30, 140, 210))
    d.rectangle([10, 147, 386, 149], fill=(120, 120, 130))
    for k, ch in enumerate(abajo): d.rectangle([12 + 46 * k, 154, 12 + 46 * k + 30 + 6 * (ch % 3), 192], fill=(90 + 10 * ch, 95, 110))
    return np.asarray(im)


def _captura(logo, W=1118, H=841):
    """la pantalla de inicio entera (blanco, banda de cielo a los lados) con el logotipo, reescalada y suavizada"""
    p = Image.new('RGB', (640, 480), 'white'); d = ImageDraw.Draw(p)
    d.rectangle([0, 99, 117, 296], fill=(10, 40, 190)); d.rectangle([521, 99, 639, 296], fill=(20, 60, 200))
    p.paste(Image.fromarray(logo), (tr.LX, tr.LY))
    return p.resize((W, H), Image.BICUBIC).resize((W, H), Image.BILINEAR)


def test_logo_nuevo():
    viejo = _logo([1, 0, 0, 2], [0, 1, 2, 0, 1, 2, 0, 1])          # "2006 / ..."
    disenno = _logo([1, 0, 1, 2], [2, 2, 1, 1, 0, 0])              # "2026 / otra fila"
    nuevo, info = tr.logo_nuevo(viejo, _captura(disenno))
    assert info['correlacion'] > 0.9 and abs(info['escala'] - 1118 / 640) < 0.01
    assert info['cifras'] == '2026'
    # la fila de arriba es la original, nitida, salvo el tercer hueco (la cifra del primero)
    a = tr.HUECO0 + 2 * tr.PASO
    assert (nuevo[:tr.CORTE, :a - 2] == viejo[:tr.CORTE, :a - 2]).all()
    assert (nuevo[40:tr.CORTE, a:a + tr.PASO + 1] == viejo[40:tr.CORTE, tr.HUECO0:tr.HUECO0 + tr.PASO + 1]).all()
    # la de abajo, la del usuario: casa con el diseno y el blanco es blanco puro
    D = np.abs(nuevo[tr.CORTE:].astype(int) - disenno[tr.CORTE:].astype(int)).mean()
    assert D < 12, D
    b = nuevo[tr.CORTE:]; casi = (b.min(2) >= 240)
    assert (b[casi] == 255).mean() > 0.95


def _vqv(n=6, gop=3):
    """un .VQV version 2 sintetico de 8x8 (sin audio): grupos de gop cuadros"""
    w = h = 8; regs = b''
    for k in range(n):
        lib = k % gop == 0
        cuerpo = (bytes(range(256)) * 8 if lib else b'') + bytes([k] * (w * h // 4))
        tam = (32 + len(cuerpo) + 31) & ~31
        regs += (struct.pack('<IIII', tam, 1 if lib else 0, 0, k).ljust(32, b'\0') + cuerpo).ljust(tam, b'\0')
    cab = struct.pack('<4sIHHIIIIIIIIII', b'OVQ2', 2, w, h, 25000, n, 32000, 0, 0, 0, 0, 2048, len(regs), 0).ljust(2048, b'\0')
    return cab + regs


def test_vqv(tmp_path):
    r = tmp_path / 'X.VQV'; r.write_bytes(_vqv())
    V = tr.Vqv(str(r))
    assert V.n == 6 and V.grupos == [[0, 3], [3, 6]]
    assert V.cuadro(4).shape == (8, 8, 3)
    V.pon_grupo(1, [(bytes(2048), bytes([7] * 16)), (None, bytes([8] * 16)), (None, bytes([9] * 16))])
    lb, p = V.libro_idx(5)
    assert lb == bytes(2048) and bytes(V.d[p:p + 16]) == bytes([9] * 16)
    assert len(V.d) == len(_vqv())                                 # mismo tamano: solo cambian libros e indices
    lb, p = V.libro_idx(1); assert lb == (bytes(range(256)) * 8)  # el grupo 0 tal cual


def test_cuadro_sin_cambio():
    logo = _logo([1, 0, 0, 2], [0, 1, 2])
    A256, _ = tr.atomos(logo)
    F = np.clip(255 - tr._compone(A256, [(0, 1, 1, 0, 0), (1, 1, 1, 0, 0)], [1, 1], 0), 0, 255)
    assert tr.cuadro_nuevo(F, [(0, 1, 1, 0, 0), (1, 1, 1, 0, 0)], [1, 1], A256, A256, 0) is None   # mismo logotipo
    B256, _ = tr.atomos(_logo([1, 0, 1, 2], [0, 1, 2]))
    G = tr.cuadro_nuevo(F, [(0, 1, 1, 0, 0), (1, 1, 1, 0, 0)], [1, 1], A256, B256, 0)
    esp = np.clip(255 - tr._compone(B256, [(0, 1, 1, 0, 0), (1, 1, 1, 0, 0)], [1, 1], 0), 0, 255)
    assert np.abs(G - esp).max() < 4                                # el cuadro con el logotipo nuevo
    assert (G[:, :40] == F[:, :40]).all()                          # lejos de la tercera cifra, igual
