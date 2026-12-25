#!/usr/bin/env python3
"""paquete_rc.py: el paquete cifrado de OutRun RetroCars (Rev 2.15.75; docs/RETROCARS.md, "RetroCars desde la ISO de PS2"): los coches,
sonidos, canciones e imagenes PROPIOS, que el programa de Windows lleva cifrados y solo abre con tu ISO de PS2 de OutRun 2006.

  python3 -I tools/paquete_rc.py crea <retrocars.orc> --datos <datos de RetroCars> --recursos <dir> --iso-datos <datos de la ISO>
  python3 -I tools/paquete_rc.py cambia <retrocars.orc> <ficheros propios sin huecos>... --iso-datos <datos de la ISO>
  python3 -I tools/paquete_rc.py abre <retrocars.orc> <tu.iso> <salida/> [--trabajo dir]
  python3 -I tools/paquete_rc.py mira <retrocars.orc>

Que NO lleva (se niega a hacerlo si lo encuentra): nada de los juegos. Los coches propios usaban unas pocas texturas de los coches de
OutRun (el reflejo de la chapa, los neumaticos) y el Firebird, ademas, sus ruedas, pinzas y sombra: van a cero, con una nota de que
fichero sale cada una ("huecos"), y al abrirlo se rellenan con los COCHEnn.DAT que tools/conv_coche.py saca de tu ISO. Tampoco van el
taxi y ALL I WANT (Crazy Taxi), la vaina del disco (Star Wars Episode I Racer) ni las canciones de terceros.

Cifrado, sin nada que instalar (hashlib): la clave maestra va envuelta varias veces (CERRADURAS), cada una con una clave sacada de lo que
un conversor lee del ejecutable de tu ISO (PARAM.DAT, SALIDA.DAT, FAROS.DAT enteros: no estan en este repositorio ni en el programa), con
PBKDF2-HMAC-SHA256; con que una case, basta. Los datos, comprimidos (LZMA) y cifrados con el flujo de SHAKE-256 (clave, numero unico) y
autentificados con HMAC-SHA256 (primero se comprueba, despues se descifra). Es una puerta que se abre con la ISO: quien la tenga puede
sacar lo de dentro, como el propio programa. No es una proteccion contra copia."""
import hashlib, hmac, io, json, lzma, os, shutil, struct, subprocess, sys, tempfile
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

MARCA = b'ORCPAQ01'
VUELTAS = 200000
CERRADURAS = [('PARAM.DAT', 'conv_param.py', 'fichero'), ('SALIDA.DAT', 'conv_salida.py', 'dir'), ('FAROS.DAT', 'conv_faros.py', 'fichero')]
COCHES = ['COCHE%d%s.DAT' % (k, l) for k in (10, 11, 12, 13, 14) for l in ('', 'L')] + ['COCHE08.DAT']   # (Rev 2.15.79: la 8, BlostKira Bike)
SONIDOS = ['BARIE.DAT', 'BSFX.DAT', 'DLSFX.DAT', 'ECSFX.DAT', 'KITT.DAT', 'KSFX.DAT', 'KTURB.DAT', 'MSFX.DAT', 'MTURB.DAT', 'SALTO.DAT', 'VDESP.DAT', 'VSFX.DAT', 'VSILB.DAT', 'VUELO.DAT']
CANCIONES = ['MUS%d.ADP' % k for k in range(78, 86)]   # las del autor: NEON COAST OVERDRIVE, COASTAL DRIVE-A, PULSE BLOSTE KNIGHT y KANEDABLOST
RECURSOS = ['logo.png', 'titulo.png', 'titulo.json', 'caratula18.png', 'caratula19.png', 'caratula20.png']
NUNCA = ['COCHE07.DAT', 'COCHE09.DAT', 'COCHE09L.DAT', 'MUS67.ADP'] + ['MUS%d.ADP' % k for k in range(70, 78)]   # de otros juegos o de terceros


class Fallo(Exception): pass


# ---------------------------------------------------------------- cifrado
def _flujo(clave, nonce, b):
    a = np.frombuffer(b, np.uint8); k = np.frombuffer(hashlib.shake_256(b'ORC-flujo' + clave + nonce).digest(len(b)), np.uint8)
    return (a ^ k).tobytes()


def _claves(m): return hashlib.sha256(b'ORC-cifra' + m).digest(), hashlib.sha256(b'ORC-firma' + m).digest()


def sella(m, b):
    c, f = _claves(m); n = os.urandom(24); x = n + _flujo(c, n, b)
    return x + hmac.new(f, x, hashlib.sha256).digest()


def abre_sellado(m, x):
    c, f = _claves(m)
    if len(x) < 56 or not hmac.compare_digest(hmac.new(f, x[:-32], hashlib.sha256).digest(), x[-32:]): return None
    return _flujo(c, x[:24], x[24:-32])


def clave_de(contenido, sal): return hashlib.pbkdf2_hmac('sha256', hashlib.sha256(contenido).digest(), sal, VUELTAS)


# ---------------------------------------------------------------- lo de los juegos dentro de los coches propios
def _ord7(b):
    """lee_ord7 de unos bytes, con el sitio de los vertices y del bloque de texturas en el fichero"""
    from conv_stl_coche import lee_ord7
    with tempfile.TemporaryDirectory() as t:
        r = os.path.join(t, 'x.dat')
        with open(r, 'wb') as f: f.write(b)
        m = lee_ord7(r)
    nm, nv, nr, pr, nt = struct.unpack_from('<5I', b, 4)
    m['o_v'] = 56 + 24 * nt + 32 * nm; m['o_blob'] = len(b) - len(m['blob']); return m


def _oscuro(c, ll):
    r = ((c >> 16) & 255) * ll; g = ((c >> 8) & 255) * ll; b = (c & 255) * ll
    return (c & 0xFF000000) | (r.astype(np.uint32) << 16) | (g.astype(np.uint32) << 8) | b.astype(np.uint32)


TONOS = (1.0, 0.45, 0.225)               # tools/conv_stl_coche.py: el tal cual, las llantas y las pinzas oscuras


class Donantes:
    """los COCHEnn.DAT de la ISO: sus texturas por contenido y sus mallas por UV"""
    def __init__(s, D, nombres=None):
        s.m = {}; s.tex = {}; s.uv = {}
        for n in nombres or ['COCHE%02d%s.DAT' % (k, l) for k in range(15) for l in ('', 'L')]:
            with open(os.path.join(D, n), 'rb') as f: b = f.read()
            m = s.m[n] = _ord7(b)
            for i, t in enumerate(m['tex']): s.tex.setdefault(bytes(m['blob'][t[4]:t[4] + t[5]]), (n, i))
            for j, q in enumerate(m['mall']):
                v = m['v'][q[4]:q[4] + q[5]]; s.uv.setdefault(v['u'].tobytes() + v['v'].tobytes(), []).append((n, j))


# (Rev 2.15.78) el mapa de reflejo de estos coches es el de OutRun atenuado por el autor, con sus bandas de luz encima. Va solo lo suyo:
# cuanto se atenua, las bandas (suaves: 72 x 72) y el cepillado por filas; al abrirlo se suma al mapa que sale de la ISO y se vuelve a
# comprimir. Ocupa el sitio de la propia textura. {coche: textura}
REFLEJO = {'COCHE10': 0, 'COCHE11': 0, 'COCHE12': 0, 'COCHE13': 1}
REFLEJO_ISO = '4db77026c2e241f2'                        # la huella del mapa de los coches de la ISO
LC, LT = 72, 256                                        # lado de las bandas y del mapa


def _mapa(b):
    import vq
    return vq.decodifica(bytes(b), LT, LT, 1)[..., :3].astype(np.float64)


def _bandas(x, y):
    """lo del autor en su mapa x frente al de la ISO y (los dos, VQ de 256 x 256), en los mismos bytes"""
    from scipy.ndimage import gaussian_filter as g
    R, O = _mapa(x), _mapa(y); a = np.full(3, .3); f = 0.0; alto = lambda z: z - g(z, 1.5)
    for _ in range(30):
        D = R - a * O; m = D.mean((1, 2)); f = np.tile((m - g(m, 3))[:, None, None], (1, LT, 1)); f = f if np.abs(f).mean() > 1 else f * 0
        L = g(D - f, (1.5, 1.5, 0), mode='nearest')
        a = np.array([(alto(O[..., c]) * alto((R - f)[..., c])).sum() / (alto(O[..., c]) ** 2).sum() for c in range(3)])
    q = (np.arange(LC) * (LT - 1) / (LC - 1)); i = np.minimum(q.astype(int), LT - 2); t = q - i
    L = L[i] * (1 - t)[:, None, None] + L[i + 1] * t[:, None, None]; L = L[:, i] * (1 - t)[None, :, None] + L[:, i + 1] * t[None, :, None]
    r = a.astype('<f4').tobytes() + np.clip(np.rint(f[:, 0, 0] * 4), -127, 127).astype(np.int8).tobytes() + np.clip(np.rint(L), 0, 255).astype(np.uint8).tobytes()
    return r + b'\0' * (len(x) - len(r))


def _reflejo(p, y):
    """el mapa del coche: las bandas p sobre el de la ISO y"""
    import vq
    a = np.frombuffer(p, '<f4', 3).astype(np.float64); f = np.frombuffer(p, np.int8, LT, 12) / 4.0
    L = np.frombuffer(p, np.uint8, 3 * LC * LC, 12 + LT).reshape(LC, LC, 3).astype(np.float64)
    q = np.arange(LT) * (LC - 1) / (LT - 1); i = np.minimum(q.astype(int), LC - 2); t = q - i
    L = L[i] * (1 - t)[:, None, None] + L[i + 1] * t[:, None, None]; L = L[:, i] * (1 - t)[None, :, None] + L[:, i + 1] * t[None, :, None]
    P = np.full((LT, LT, 4), 255, np.uint8); P[..., :3] = np.clip(np.rint(a * _mapa(y) + L + f[:, None, None]), 0, 255)
    return vq.codifica(P, 1, tiempo=60.0)[0]


def _hu(b): return hashlib.sha256(b).hexdigest()[:16]


def _ajuste(d, v):
    """escala y sitio por eje de la malla del juego d a la del coche v; None si no es ella"""
    r = []
    for a in 'xyz':
        x, y = d[a].astype(np.float64), v[a].astype(np.float64)
        if np.ptp(x) < 1e-6: s, o = 1.0, float(y.mean() - x.mean())
        else: s, o = np.linalg.lstsq(np.stack([x, np.ones(len(x))], 1), y, rcond=None)[0]
        if np.abs(x * s + o - y).max() > 1e-4: return None
        r += [float(s), float(o)]
    return r


def vacia(nombre, b, don):
    """(bytes sin lo de los juegos, huecos) de un coche propio"""
    m = _ord7(b); b = bytearray(b); H = []
    for i, t in enumerate(m['tex']):
        x = bytes(m['blob'][t[4]:t[4] + t[5]])
        if x in don.tex and len(set(x)) > 4:
            n, j = don.tex[x]; o = m['o_blob'] + t[4]; H.append(['T', o, t[5], n, j, _hu(x)]); b[o:o + t[5]] = b'\0' * t[5]
        elif REFLEJO.get(nombre[:7]) == i and t[:2] == (LT, LT):
            y = next((y for y in don.tex if _hu(y) == REFLEJO_ISO), None)
            if y is None or len(y) != t[5]: raise Fallo('%s: el mapa de reflejo de la ISO no esta o no mide lo mismo' % nombre)
            n, j = don.tex[y]; o = m['o_blob'] + t[4]; H.append(['R', o, t[5], n, j, REFLEJO_ISO]); b[o:o + t[5]] = _bandas(x, y)
    if nombre.startswith('COCHE12'):                        # (el unico con mallas del original: ruedas, pinzas y sombra)
        pref = nombre
        for q in m['mall']:
            p = (q[7] >> 8) & 255; v = m['v'][q[4]:q[4] + q[5]]
            if not 4 <= p <= 12 or q[5] < 3: continue
            if np.ptp(v['u']) == 0 and np.ptp(v['v']) == 0 and p >= 8 and q[6] < 0: continue   # (el tapacubos liso, propio)
            for n, j in sorted(don.uv.get(v['u'].tobytes() + v['v'].tobytes(), []), key=lambda z: z[0] != pref):
                e = don.m[n]; w = e['mall'][j]; d = e['v'][w[4]:w[4] + w[5]]
                if (w[7] >> 8) & 255 != p: continue
                a = _ajuste(d, v)
                k = next((k for k, ll in enumerate(TONOS) if np.array_equal(_oscuro(d['c'], ll) if ll != 1 else d['c'], v['c'])), None)
                if a is None or k is None: continue
                o = m['o_v'] + 24 * q[4]; H.append(['M', o, q[5], n, j, k] + a + [_hu(d.tobytes())]); b[o:o + 24 * q[5]] = b'\0' * (24 * q[5]); break
            else: raise Fallo('%s: una malla de la pieza %d (%d vertices) sin su origen: no se empaqueta' % (nombre, p, q[5]))
    return bytes(b), H


def _origen(m, que, k, hu, by):
    """la textura o malla del hueco en el coche convertido m: la de la huella hu (primero en su sitio k); si ninguna la tiene, la del sitio"""
    if ('i', que) not in m:
        i = m['i', que] = {}
        for t in m[que]: i.setdefault(_hu(by(t)), t)
    if k < len(m[que]) and _hu(by(m[que][k])) == hu: return m[que][k]
    return m['i', que].get(hu) or (m[que][k] if k < len(m[que]) else None)


def rellena(b, H, don):
    """los huecos de un coche con lo de la ISO"""
    b = bytearray(b)
    for h in H:
        m = don.m[h[3]]
        if h[0] in 'TR':
            t = _origen(m, 'tex', h[4], h[5], lambda t: bytes(m['blob'][t[4]:t[4] + t[5]]))
            if t is None or t[5] != h[2]: raise Fallo('la textura %d de %s no es la esperada' % (h[4], h[3]))
            y = bytes(m['blob'][t[4]:t[4] + t[5]])
            b[h[1]:h[1] + h[2]] = _reflejo(bytes(b[h[1]:h[1] + h[2]]), y) if h[0] == 'R' else y
        else:
            q = _origen(m, 'mall', h[4], h[12], lambda q: m['v'][q[4]:q[4] + q[5]].tobytes())
            if q is None or q[5] != h[2]: raise Fallo('la malla %d de %s no es la esperada' % (h[4], h[3]))
            v = m['v'][q[4]:q[4] + q[5]].copy()
            for k, a in enumerate('xyz'): v[a] = v[a].astype(np.float64) * h[6 + 2 * k] + h[7 + 2 * k]
            if h[5]: v['c'] = _oscuro(v['c'], TONOS[h[5]])
            b[h[1]:h[1] + 24 * h[2]] = v.tobytes()
    return bytes(b)


# ---------------------------------------------------------------- hacer y abrir
def cambia(ruta, nuevos, I, informe=print):
    """(Rev 2.15.80) el paquete con otros ficheros propios sin huecos (rutas en `nuevos`) y todo lo demas tal cual: volver a crearlo desde los
    abiertos rehace los mapas de reflejo, que pierden algo cada vez"""
    v = {os.path.basename(r): r for r in nuevos}; cab, fs = contenido(ruta, llaves_dir(I))
    for n in v:
        if n not in fs or cab['huecos'].get(n): raise Fallo('%s no esta en el paquete o tiene huecos' % n)
        with open(v[n], 'rb') as f: fs[n] = (fs[n][0], f.read())
    trozos = io.BytesIO(); L = []
    for n, clase, *_ in cab['ficheros']: b = fs[n][1]; L.append([n, clase, trozos.tell(), len(b), hashlib.sha256(b).hexdigest()]); trozos.write(b)
    cab['ficheros'] = L; escribe(ruta, cab, trozos.getvalue(), I); informe('%s: cambiados %s' % (os.path.basename(ruta), ', '.join(sorted(v))))


def llaves_dir(I):
    for n, _, _ in CERRADURAS:
        with open(os.path.join(I, n), 'rb') as f: yield n, f.read()


def escribe(ruta, cab, trozos, I):
    m = os.urandom(32); sal = os.urandom(16); c = json.dumps(cab, separators=(',', ':')).encode()
    x = sella(m, lzma.compress(struct.pack('<I', len(c)) + c + trozos, preset=6)); cer = [sella(clave_de(b, sal + n.encode()), m) for n, b in llaves_dir(I)]
    with open(ruta, 'wb') as f:
        f.write(MARCA + sal + struct.pack('<I', len(cer)))
        for y in cer: f.write(struct.pack('<I', len(y)) + y)
        f.write(x)


def crea(ruta, D, R, I, informe=print):
    don = Donantes(I); cab = dict(ficheros=[], huecos={}); trozos = io.BytesIO()
    def mete(n, b, clase):
        if n.upper() in NUNCA: raise Fallo('%s no puede ir en el paquete' % n)
        cab['ficheros'].append([n, clase, trozos.tell(), len(b), hashlib.sha256(b).hexdigest()]); trozos.write(b)
    for n in COCHES + SONIDOS + CANCIONES:
        with open(os.path.join(D, n), 'rb') as f: b = f.read()
        if n in COCHES:
            nb, H = vacia(n, b, don); q = _quedan(nb, don)
            if q: raise Fallo('%s: quedan %d bytes de los coches de la ISO' % (n, q))
            r = rellena(nb, H, don); e = 0.0
            if r != b:                                       # (las mallas, por minimos cuadrados: a menos de una centesima de mm)
                e = max(float(np.abs(_ord7(r)['v'][a].astype(float) - _ord7(b)['v'][a]).max()) for a in 'xyz')
                for h in H:
                    if h[0] == 'R':
                        d = float(np.sqrt(((_mapa(r[h[1]:h[1] + h[2]]) - _mapa(b[h[1]:h[1] + h[2]])) ** 2).mean()))
                        informe('  %s: el mapa de reflejo rehecho, a %.1f de 255 del retocado' % (n, d))
                        if d > 5: raise Fallo('%s: el mapa de reflejo rehecho no se parece al retocado (%.1f)' % (n, d))
                if e > 1e-4: raise Fallo('%s: relleno se separa %.6f m del coche' % (n, e))
            cab['huecos'][n] = H; b = nb
            informe('  %s: %d huecos (%d bytes)%s' % (n, len(H), sum(h[2] * (24 if h[0] == 'M' else 1) for h in H), '; relleno a %.7f m' % e if r != b and e else ''))
        mete(n, b, 'datos')
    for n in RECURSOS:
        with open(os.path.join(R, n), 'rb') as f: mete(n, f.read(), 'recursos')
    escribe(ruta, cab, trozos.getvalue(), I)
    informe('%s: %d ficheros propios, %.1f MB' % (os.path.basename(ruta), len(cab['ficheros']), os.path.getsize(ruta) / 1e6))


def _quedan(b, don, n=64):
    """bytes de b, en trozos de n, que estan tal cual en las texturas de los coches de la ISO"""
    if not hasattr(don, 'idx'):
        don.idx = set()
        for t in don.tex:
            for i in range(0, len(t) - n + 1, n):
                if len(set(t[i:i + n])) > 6: don.idx.add(t[i:i + n])
    return sum(n for i in range(0, len(b) - n + 1, 4) if b[i:i + n] in don.idx)


def llaves(iso, W):
    """[(nombre, bytes)] de CERRADURAS, sacados de la ISO con los conversores (unos segundos)"""
    os.makedirs(W, exist_ok=True); r = []
    for n, s, modo in CERRADURAS:
        sal = os.path.join(W, n)
        p = subprocess.run([sys.executable, os.path.join(AQUI, s), iso, sal if modo == 'fichero' else W], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if not p.returncode and os.path.isfile(sal):
            with open(sal, 'rb') as f: yield n, f.read()


def maestra(ruta, it):
    """(clave maestra, desplazamiento de los datos) con la primera llave que abre; it: iterable de (nombre, bytes)"""
    with open(ruta, 'rb') as f: b = f.read()
    if b[:8] != MARCA: raise Fallo('%s no es un paquete de RetroCars' % ruta)
    sal = b[8:24]; nc, = struct.unpack_from('<I', b, 24); o = 28; cer = []
    for _ in range(nc): l, = struct.unpack_from('<I', b, o); cer.append(b[o + 4:o + 4 + l]); o += 4 + l
    nombres = [c[0] for c in CERRADURAS]
    for n, x in it:
        m = abre_sellado(clave_de(x, sal + n.encode()), cer[nombres.index(n)]) if n in nombres else None
        if m: return m, b[o:]
    raise Fallo('tu ISO no abre el paquete de RetroCars: hace falta la de OutRun 2006 Coast 2 Coast PAL (SLES-53998, version 1.02) sin modificar')


def contenido(ruta, it):
    """(cabecera, {nombre: (clase, bytes)}) comprobado"""
    m, x = maestra(ruta, it); y = abre_sellado(m, x)
    if y is None: raise Fallo('el paquete de RetroCars esta danado (%s): descomprime otra vez el programa' % os.path.basename(ruta))
    y = lzma.decompress(y); n, = struct.unpack_from('<I', y); cab = json.loads(y[4:4 + n]); b0 = 4 + n; r = {}
    for f, clase, o, l, h in cab['ficheros']:
        b = y[b0 + o:b0 + o + l]
        if os.path.basename(f) != f or hashlib.sha256(b).hexdigest() != h: raise Fallo('%s: %s no casa' % (os.path.basename(ruta), f))
        r[f] = (clase, b)
    return cab, r


def donantes_de(cab): return sorted({h[3] for H in cab['huecos'].values() for h in H})


def convierte_donantes(iso, W, nombres, informe=print, jobs=4):
    """los COCHEnn.DAT de la ISO que piden los huecos (tools/conv_coche.py, unos segundos cada uno) en W/donantes"""
    from concurrent.futures import ThreadPoolExecutor
    S = os.path.join(W, 'donantes'); fichas = sorted({int(n[5:7]) for n in nombres})
    def uno(k):
        if all(os.path.isfile(os.path.join(S, n)) for n in nombres if int(n[5:7]) == k): return
        t = os.path.join(W, 'don%d' % k); os.makedirs(t, exist_ok=True)
        p = subprocess.run([sys.executable, os.path.join(AQUI, 'conv_coche.py'), iso, '--todos', t, '--fichas', str(k), '--visible'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode: raise Fallo('no se pudo convertir el coche %d de tu ISO:\n%s' % (k, p.stdout.decode('utf-8', 'replace')[-1200:]))
        os.makedirs(S, exist_ok=True)
        for f in os.listdir(t):
            if f in nombres: os.replace(os.path.join(t, f), os.path.join(S, f))
        shutil.rmtree(t, ignore_errors=True)
    informe('  de tu ISO: los coches %s, para lo que los de RetroCars usan de ellos' % ', '.join(str(k) for k in fichas))
    with ThreadPoolExecutor(max_workers=max(1, min(jobs, 4))) as ex: list(ex.map(uno, fichas))
    return S


def abre(ruta, iso, D, R, W, informe=print, jobs=4, donantes=None, it=None):
    """los ficheros propios en D (datos) y R (recursos)"""
    cab, fs = contenido(ruta, it if it is not None else llaves(iso, os.path.join(W, 'llaves')))
    don = Donantes(donantes or convierte_donantes(iso, W, donantes_de(cab), informe, jobs), donantes_de(cab))
    listos = {n: (rellena(b, cab['huecos'][n], don) if n in cab['huecos'] else b) for n, (c, b) in fs.items()}
    for d in (D, R): os.makedirs(d, exist_ok=True)
    for n, b in listos.items():
        with open(os.path.join(D if fs[n][0] == 'datos' else R, n), 'wb') as f: f.write(b)
    informe('  %d ficheros propios de RetroCars abiertos con tu ISO' % len(listos))
    return sorted(n for n in listos if fs[n][0] == 'datos')


def _retocado(y, p):
    """si el mapa y ya lleva las bandas p del autor (el de la ISO no se les parece: correlacion de -0,1 a 0,1)"""
    L = np.frombuffer(p, np.uint8, 3 * LC * LC, 12 + LT).reshape(LC, LC, 3).mean(2)
    i = np.rint(np.arange(LC) * (LT - 1) / (LC - 1)).astype(int); return float(np.corrcoef(L.ravel(), _mapa(y).mean(2)[i][:, i].ravel())[0, 1]) > .4


def _misma_forma(a, b):
    return len(a['v']) == len(b['v']) and a['tex'] == b['tex'] and [q[4:] for q in a['mall']] == [q[4:] for q in b['mall']] and len(a['blob']) == len(b['blob'])


def pon_al_dia(ruta, D, informe=print):
    """(Rev 2.15.78) los coches propios del paquete en los datos D de un disco de RetroCars reciente, sin la ISO: las llaves son los
    mismos ficheros convertidos, que el disco ya lleva, y los huecos, los de los coches de antes del propio disco. Un coche con otra
    forma (de una revision mas vieja) se queda como esta. Devuelve los cambiados"""
    def suyas():
        for n, _, _ in CERRADURAS:
            r = os.path.join(D, n)
            if os.path.isfile(r):
                with open(r, 'rb') as f: yield n, f.read()
    cab, fs = contenido(ruta, suyas()); hechos = []
    for n in COCHES:
        r = os.path.join(D, n); b = bytearray(fs[n][1])
        if not os.path.isfile(r): continue
        with open(r, 'rb') as f: v = f.read()
        if len(v) != len(b) or not _misma_forma(_ord7(v), _ord7(bytes(b))):
            if n == 'COCHE08.DAT': continue                      # (la moto, entera y sin huecos: la cambia moto_al_disco de windows/outrun_taxi.py)
            informe('  AVISO: %s de tu disco es de una revision anterior con otra forma: se queda el suyo' % n); continue
        for h in cab['huecos'].get(n, []):
            o, l = h[1], h[2] * (24 if h[0] == 'M' else 1); y = v[o:o + l]
            b[o:o + l] = _reflejo(bytes(b[o:o + l]), y) if h[0] == 'R' and not _retocado(y, bytes(b[o:o + l])) else y
        if bytes(b) != v:
            with open(r + '.tmp', 'wb') as f: f.write(b)
            os.replace(r + '.tmp', r); hechos.append(n)
    return hechos


def saca(ruta, D, nombres):
    """(Rev 2.15.79) los ficheros propios (sin huecos) del paquete en los datos D de un disco de RetroCars, con las llaves del propio disco"""
    def suyas():
        for n, _, _ in CERRADURAS:
            r = os.path.join(D, n)
            if os.path.isfile(r):
                with open(r, 'rb') as f: yield n, f.read()
    cab, fs = contenido(ruta, suyas())
    for n in nombres:
        if cab['huecos'].get(n): raise Fallo('%s lleva partes de los coches de la ISO' % n)
        with open(os.path.join(D, n), 'wb') as f: f.write(fs[n][1])


def main(a):
    def op(n, d=None):
        if n in a: i = a.index(n); v = a[i + 1]; del a[i:i + 2]; return v
        return d
    dat, rec, iso, tra = op('--datos'), op('--recursos'), op('--iso-datos'), op('--trabajo')
    try:
        if len(a) == 2 and a[0] == 'crea' and dat and rec and iso: crea(a[1], dat, rec, iso)
        elif len(a) > 2 and a[0] == 'cambia' and iso: cambia(a[1], a[2:], iso)
        elif len(a) == 4 and a[0] == 'abre': abre(a[1], a[2], a[3], os.path.join(a[3], 'recursos'), tra or os.path.join(a[3], 'trabajo'))
        elif len(a) == 2 and a[0] == 'mira':
            b = open(a[1], 'rb').read(); print('%s: %s, %d cerraduras, %.1f MB' % (a[1], b[:8].decode('latin1'), struct.unpack_from('<I', b, 24)[0], len(b) / 1e6))
        else: sys.exit(__doc__)
    except Fallo as e: sys.exit('ERROR: %s' % e)


if __name__ == '__main__': main(sys.argv[1:])
