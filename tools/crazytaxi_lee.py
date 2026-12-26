#!/usr/bin/env python3
"""crazytaxi_lee.py: lo que RetroCars usa de TU disco de Crazy Taxi para Dreamcast (Rev 2.15.76; docs/RETROCARS.md):

  python3 -I tools/crazytaxi_lee.py <disc.gdi | track03.bin | track03.iso> <datos/> <trabajo/>

  <datos/>: COCHE07.DAT (el taxi con Axel: tools/conv_crazytaxi.py, tools/conv_axel.py y la matricula de tools/matricula.py) y
  MUS67.ADP (la musica de SONG01.AFS con ALL I WANT la primera). En <trabajo/>/piezas, lo que lee conv_crazytaxi.py.
Los sitios de los modelos son los de la version americana (Crazy Taxi v1.004, 10S 51035); con otra se para y lo dice."""
import os, struct, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

CUERPO, RUEDAS = 0x38E8, (0x115F0, 0x12540, 0x134F0, 0x14440)
TRIS_CUERPO, TRIS_RUEDA = 1282, 98
ORDEN = (7, 0, 1, 2, 3, 4, 5, 6, 8)      # de SONG01.AFS
FICHEROS = ('POLDC0.BIN', 'TEXDC0.BIN', '1ST_READ.BIN')


class Fallo(Exception): pass


def pista(ruta):
    """(fichero de la pista de datos, tamano de sector) de un .gdi o de la propia pista"""
    if ruta.lower().endswith('.gdi'):
        import shlex
        with open(ruta, encoding='latin1') as f: lin = [shlex.split(l) for l in f if l.strip()]
        p = [l for l in lin[1:] if len(l) >= 6 and l[2] == '4' and int(l[1]) >= 45000]
        if not p: raise Fallo('%s: no tiene la pista de datos del GD-ROM' % ruta)
        ruta, tam = os.path.join(os.path.dirname(os.path.abspath(ruta)), p[0][4]), int(p[0][3])
    else:
        with open(ruta, 'rb') as f: tam = 2352 if f.read(12) == b'\0' + b'\xff' * 10 + b'\0' else 2048
    if not os.path.isfile(ruta): raise Fallo('falta la pista %s' % ruta)
    return ruta, tam


class Disco:
    """los ficheros de la raiz del ISO 9660 de la pista de la LBA 45000"""
    def __init__(s, ruta):
        r, s.tam = pista(ruta); s.f = open(r, 'rb'); s.off = 16 if s.tam == 2352 else 0
        v = s.sec(45016, 1)
        if v[1:6] != b'CD001' or not v[40:72].startswith(b'CRAZY_TAXI'): raise Fallo('%s no es Crazy Taxi de Dreamcast' % ruta)
        e, n = struct.unpack_from('<I', v, 158)[0], struct.unpack_from('<I', v, 166)[0]
        d = s.sec(e, (n + 2047) // 2048)[:n]; i = 0; s.fich = {}
        while i < len(d):
            l = d[i]
            if not l: i = (i // 2048 + 1) * 2048; continue
            q = d[i:i + l]; i += l
            if not q[25] & 2: s.fich[q[33:33 + q[32]].decode('latin1').split(';')[0]] = (struct.unpack_from('<I', q, 2)[0], struct.unpack_from('<I', q, 10)[0])
    def sec(s, lba, n):
        o = bytearray()
        for k in range(n): s.f.seek((lba - 45000 + k) * s.tam + s.off); o += s.f.read(2048)
        return bytes(o)
    def lee(s, nombre, ini=0, tam=None):
        if nombre not in s.fich: raise Fallo('ese Crazy Taxi no lleva %s' % nombre)
        e, t = s.fich[nombre]; tam = t - ini if tam is None else tam; a = ini // 2048
        return s.sec(e + a, (ini + tam + 2047) // 2048 - a)[ini - a * 2048:][:tam]
    def cierra(s): s.f.close()


def pieza(D, off, tris):
    """el modelo Naomi de D en off como los arrays de conv_crazytaxi.carga"""
    import conv_axel
    try: R = conv_axel.parse_modelo(D, off)
    except (ValueError, struct.error): R = []
    n = sum(t['n'] if t['g'] & 8 else t['n'] - 2 for r in R for t in r['strips'])
    if n != tris: raise Fallo('el taxi no esta donde se espera (0x%X: %d triangulos, no %d): hace falta la version americana, 10S 51035' % (off, n, tris))
    V = []; so, sn, sg, sr = [], [], [], []
    for k, r in enumerate(R):
        for t in r['strips']: so.append(len(V)); sn.append(len(t['verts'])); sg.append(t['g']); sr.append(k); V += t['verts']
    return dict(rec_tex=np.array([r['tex'] for r in R]), rec_lista=np.array([r['lista'] for r in R]), rec_spec=np.array([r['spec'] for r in R]),
                rec_amb=np.array([r['amb'] for r in R]), rec_face=np.array([r['face'] for r in R]), rec_offc=np.array([r['offc'] for r in R]),
                verts=np.array(V, np.float32), strip_off=np.array(so), strip_n=np.array(sn), strip_g=np.array(sg), strip_rec=np.array(sr))


def piezas(G, sal):
    import conv_axel
    from PIL import Image
    os.makedirs(sal, exist_ok=True); B = {}
    for n in FICHEROS:
        B[n] = G.lee(n)
        with open(os.path.join(sal, n), 'wb') as f: f.write(B[n])
    P = {'taxi_cuerpo': pieza(B['POLDC0.BIN'], CUERPO, TRIS_CUERPO)}
    for k, o in enumerate(RUEDAS): P['taxi_rueda_%d' % k] = pieza(B['POLDC0.BIN'], o, TRIS_RUEDA)
    for n, p in P.items(): np.savez(os.path.join(sal, n + '.npz'), **p)
    tab = conv_axel._tabla_texturas(B['1ST_READ.BIN'])
    for t in sorted({int(t) for p in P.values() for t in p['rec_tex'] if t >= 0}):
        Image.fromarray(conv_axel._imagen_pvr(B['TEXDC0.BIN'], tab[t])).save(os.path.join(sal, 'tex_%03d.png' % t))


def taxi(ruta, D, W):
    """COCHE07.DAT (el taxi con Axel y la matricula de RetroCars) y MUS67.ADP en D, de tu disco; W: carpeta de trabajo"""
    import subprocess
    import regenera
    G = Disco(ruta); P = os.path.join(W, 'piezas'); os.makedirs(D, exist_ok=True); os.makedirs(os.path.join(W, 'm'), exist_ok=True)
    try:
        piezas(G, P)
        # (la placa de atras se rotula con una fuente cualquiera: tools/matricula.py escribe despues encima, con la DejaVu del paquete)
        env = dict(os.environ, OR2_FUENTE_ARIAL=os.path.join(AQUI, 'fuentes', 'DejaVuSans-Bold.ttf'))
        def ej(*c):
            q = subprocess.run([sys.executable] + list(c), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
            if q.returncode: raise Fallo('fallo %s:\n%s' % (os.path.basename(c[0]), q.stdout.decode('utf-8', 'replace')[-1500:]))
            return q.stdout.decode('utf-8', 'replace')
        t = ej(os.path.join(AQUI, 'conv_crazytaxi.py'), '--piezas', P, '--salida', W, '--sin-fisica', '--sin-vista')
        if 'sin piloto' in t or 'sin pivote' in t: raise Fallo('no se pudo sacar a Axel de tu Crazy Taxi:\n' + t[-800:])
        os.replace(os.path.join(W, 'COCHE15.DAT'), os.path.join(W, 'm', 'COCHE07.DAT'))
        ej(os.path.join(AQUI, 'matricula.py'), os.path.join(W, 'm'), os.path.join(W, 'm2'), '--texto', regenera.MATRICULA)
        os.replace(os.path.join(W, 'm2', 'COCHE07.DAT'), os.path.join(D, 'COCHE07.DAT'))
        musica(G, os.path.join(D, 'MUS67.ADP'), W)
    finally: G.cierra()


def musica(G, sal, W):
    """MUS67.ADP: las pistas de SONG01.AFS seguidas en el orden de ORDEN (ALL I WANT la primera), a la frecuencia de tools/musica_frec.py"""
    import subprocess
    import musica_frec, nativo
    c = G.lee('SONG01.AFS', 0, 2048)
    if c[:4] != b'AFS\0' or struct.unpack_from('<I', c, 4)[0] != len(ORDEN): raise Fallo('SONG01.AFS no es el esperado')
    a, p, d = (os.path.join(W, x) for x in ('pista.adx', 'todas.pcm', 'todas.adp'))
    with open(p, 'wb') as f:
        for k in ORDEN:
            b = G.lee('SONG01.AFS', *struct.unpack_from('<2I', c, 8 + 8 * k)); n = struct.unpack_from('>I', b, 12)[0] * 4
            with open(a, 'wb') as g: g.write(b)
            q = subprocess.run([nativo.ffmpeg(), '-hide_banner', '-loglevel', 'error', '-f', 'adx', '-i', a, '-f', 's16le', '-ac', '2', '-ar', '44100', '-'], stdout=subprocess.PIPE)
            if q.returncode or len(q.stdout) < n: raise Fallo('no se pudo leer la pista %d de SONG01.AFS' % k)
            f.write(q.stdout[:n])
    subprocess.run([nativo.programa('musica'), p, d, '-', 'pcm'], check=True, stderr=subprocess.DEVNULL)
    musica_frec.remuestrea(d, sal)
    for x in (a, p, d): os.remove(x)


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) != 3: sys.exit(__doc__)
    try: taxi(*a)
    except Fallo as e: sys.exit('ERROR: %s' % e)
