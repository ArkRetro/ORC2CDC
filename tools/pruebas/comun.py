"""lo comun de las pruebas de tools/pruebas (Rev 3.9.14 (win_fuentes), docs/WINDOWS_FUENTES.md)"""
import os, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
if str(TOOLS) not in sys.path: sys.path.insert(0, str(TOOLS))


def fds():
    """descriptores abiertos de este proceso (Linux / WSL: /proc/self/fd); None si no se puede saber"""
    try: return len(os.listdir('/proc/self/fd'))
    except OSError: return None


def rss_kb():
    """memoria residente (kB) de /proc/self/status; None si no hay /proc"""
    try:
        with open('/proc/self/status') as f:
            for l in f:
                if l.startswith('VmRSS:'): return int(l.split()[1])
    except OSError: return None


def matricula_sintetica(w=128, h=32, texto='XY 123'):
    """una textura de matricula de prueba (sin datos del juego): fondo claro, franja azul y texto oscuro"""
    import numpy as np
    from PIL import Image, ImageDraw
    import fuentes
    im = Image.new('RGBA', (w, h), (235, 235, 230, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w // 10, h - 1], fill=(30, 60, 160, 255))
    f = fuentes.cargar('DejaVuSans-Bold.ttf', int(h * 0.6))
    d.text((w // 8, h // 6), texto, font=f, fill=(15, 15, 15, 255))
    return np.asarray(im).copy()
