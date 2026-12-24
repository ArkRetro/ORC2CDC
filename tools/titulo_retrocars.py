#!/usr/bin/env python3
"""titulo_retrocars.py: la pantalla de inicio de OutRun RetroCars con el logotipo del usuario (Rev 2.15.43, pedido del
usuario: "OutRun2026 / RetroCars" en vez de "OutRun2006 / Coast 2 Coast", manteniendo la animacion; docs/RETROCARS.md,
"Pantalla de inicio").

Uso: python3 -I tools/titulo_retrocars.py <imagen del usuario> <datos de entrada> <datos de salida> [--hoja h.png]
  <imagen del usuario>: su diseno, una captura de la pantalla de inicio entera (4:3, a cualquier tamano) con el logotipo
  nuevo en el sitio del de siempre. Es material del usuario: NO va al repositorio, se pasa aqui.
  <datos de entrada>: una carpeta de datos con el logotipo original (MENU.DAT y MVTS.VQV de la conversion).
  Escribe en <datos de salida> (fichero nuevo; si alli hay un enlace, se quita el enlace, su destino no se toca):
   - MENU.DAT: la textura del grupo TITULO_LOGO (el logotipo quieto del titulo y de la pantalla de carga, 397x198 en
     una de 512x256 VQ ARGB1555): la misma textura, el mismo tamano, el mismo sitio. Se parte del MENU.DAT de la salida
     si ya esta (tools/retrocars.py lo escribe antes) y si no del de la entrada; el logotipo de partida es siempre el
     de la entrada, asi que es repetible.
   - MVTS.VQV: la pelicula del titulo (la animacion que sale al encender y por inactividad: el logotipo entra con
     estelas, sube y entra la banda del cielo; al final se funde). Mismos cuadros, mismo audio, mismos libros por
     grupo y el mismo tamano de fichero: solo cambia el dibujo del logotipo.

Como (la imagen del usuario es una captura reescalada y suavizada; lo que no cambia se toma del original, nitido):
 - Registro: escala y desplazamiento de la imagen del usuario sobre la pantalla de 640x480 buscando donde casa mejor
   la parte que no cambia ("OutRun" y las palmeras) con la textura original.
 - Logotipo nuevo (397x198): la fila de arriba es la original (nitida) con cada cifra de "2006" sustituida por la
   cifra original que mejor casa con la de la imagen del usuario en ese hueco (asi "2026" sale con el "2" original en
   el tercer hueco); la fila de abajo ("RetroCars" con su raya) sale de la imagen del usuario, reducida con filtro de
   area, con el blanco de alrededor limpiado a blanco puro (el fondo del titulo es blanco: sin recuadro ni halos; la
   textura es opaca) y un poco de nitidez.
 - Pelicula: cada cuadro se explica como suma de copias del logotipo original (fila de arriba y fila de abajo por
   separado; escala en x y en y, desplazamiento, peso), las de la entrada por busqueda (FFT para el desplazamiento y
   Nelder-Mead para afinar) y las del logotipo quieto directamente. Con las mismas copias del logotipo nuevo se rehace
   la zona donde los dos logotipos difieren (la tercera cifra y la fila de abajo); lo que el modelo no explica (el
   cielo de la banda) se conserva. El fondo de cada cuadro (blanco, o el gris del fundido) se mide en las filas de
   arriba. Los grupos de cuadros que cambian se recodifican en VQ con un libro nuevo (tools/conv_video.py
   codifica_trozo); los demas quedan byte a byte.
 - --hoja: una hoja con el logotipo nuevo y unos cuadros de la pelicula antes / despues (para mirar)."""
import os, struct, sys, time
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vq

LOGO = 'TITULO_LOGO'
CORTE = 142                 # fila del logotipo (397x198) entre "OutRun2006" (y su ola) y la fila de abajo
HUECO0, PASO, NHUECOS = 230, 41, 4   # huecos de las cifras de "2006" (columnas [HUECO0 + PASO k, + PASO + 1))
FIL_CIFRAS = (40, CORTE)
ZONA_FIJA = (0, 228)        # columnas de "OutRun" y las palmeras: las que no cambian (registro)


# ---------------------------------------------------------------- logotipo quieto
def registra(usr, orig):
    """(escala, x0, y0) de la imagen del usuario: el pixel (x, y) del logotipo (397x198) esta en (x0 + s x, y0 + s y) de
    la imagen del usuario. Busca donde casa mejor la zona fija con el logotipo original (correlacion normalizada)"""
    W, H = usr.size
    D0 = 255 - orig[:CORTE, ZONA_FIJA[0]:ZONA_FIJA[1]].astype(float).mean(2); D0 = D0 - D0.mean()
    def nc(s, tx, ty):
        x0 = (123 + tx) * s + ZONA_FIJA[0] * s; y0 = (97 + ty) * s
        im = usr.transform((ZONA_FIJA[1] - ZONA_FIJA[0], CORTE), Image.AFFINE, (s, 0, x0, 0, s, y0), Image.BILINEAR)
        D = 255 - np.asarray(im, float).mean(2); D = D - D.mean()
        return (D * D0).sum() / np.sqrt((D * D).sum() * (D0 * D0).sum())
    s0 = W / 640.0
    best = max((nc(s, tx, ty), s, tx, ty) for s in s0 * np.arange(0.99, 1.0101, 0.0025)
               for tx in np.arange(-4, 4.01, 1.0) for ty in np.arange(-4, 4.01, 1.0))
    c, s, tx, ty = best
    best = max((nc(s_, tx_, ty_), s_, tx_, ty_) for s_ in s + s0 * np.arange(-0.002, 0.0021, 0.001)
               for tx_ in tx + np.arange(-0.75, 0.76, 0.25) for ty_ in ty + np.arange(-0.75, 0.76, 0.25))
    c, s, tx, ty = best
    assert c > 0.8, 'la imagen del usuario no casa con el logotipo original (correlacion %.2f): hace falta una captura ' \
        'de la pantalla de inicio entera, con el logotipo en su sitio' % c
    return s, (123 + tx) * s, (97 + ty) * s, c


def _ncc(a, b):
    a = a - a.mean(); b = b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum())
    return 0.0 if d == 0 else float((a * b).sum() / d)


def logo_nuevo(orig, usr):
    """orig: el logotipo original (198 x 397 x 3, uint8); usr: la imagen del usuario (PIL RGB) -> (logotipo nuevo, info)"""
    h, w = orig.shape[:2]
    s, x0, y0, c = registra(usr, orig)
    U = np.asarray(usr.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + w * s, y0 + h * s)), np.uint8)
    n = orig.copy()
    # cifras de la fila de arriba: en cada hueco, la cifra original que mejor casa con la del usuario
    Do = 255 - orig.astype(float).min(2); Du = 255 - U.astype(float).min(2)
    f0, f1 = FIL_CIFRAS; elegidas = []
    for j in range(NHUECOS):
        a = HUECO0 + PASO * j
        cand = [(_ncc(Du[f0:f1, a:a + PASO + 1], Do[f0:f1, HUECO0 + PASO * i:HUECO0 + PASO * i + PASO + 1]), i)
                for i in range(NHUECOS)]
        cc, i = max(cand)
        if cc < cand[j][0] + 0.05: i = j                          # (la suya si casa casi igual: "0" y "0")
        elegidas.append(i)
        if i != j:
            n[f0:f1, a - 2:a] = 255                              # (el blanco entre cifras)
            n[f0:f1, a:a + PASO + 1] = orig[f0:f1, HUECO0 + PASO * i:HUECO0 + PASO * i + PASO + 1]
    # fila de abajo: la del usuario, con el blanco limpio y algo de nitidez
    b = Image.fromarray(U[CORTE:]).filter(ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=2))
    b = np.asarray(b).astype(int)
    blanco = (b.min(2) >= 232) & (b.max(2) - b.min(2) <= 14)
    b[blanco] = 255
    n[CORTE:] = np.clip(b, 0, 255).astype(np.uint8)
    return n, dict(escala=s, x0=x0, y0=y0, correlacion=c, cifras=''.join('2006'[i] for i in elegidas))


def logo_de_fila(orig, fila, cifras=(0, 1, 0, 3)):
    """(Rev 2.15.75) el logotipo nuevo sin la captura del usuario: orig con las cifras cambiadas por las suyas del original (cifras:
    que hueco de "2006" va en cada uno; "2026") y la fila de abajo ya hecha (fila: 56 x 397 x 3, la de logo_nuevo)"""
    n = orig.copy(); f0, f1 = FIL_CIFRAS
    for j, i in enumerate(cifras):
        if i != j:
            a = HUECO0 + PASO * j; n[f0:f1, a - 2:a] = 255
            n[f0:f1, a:a + PASO + 1] = orig[f0:f1, HUECO0 + PASO * i:HUECO0 + PASO * i + PASO + 1]
    n[CORTE:] = fila
    return n


def menu_dat(D, nuevo):
    """cambia en el MENU.DAT leido (menu_musica.Dat) la textura de TITULO_LOGO; devuelve (indice, error VQ, bytes)"""
    g = D.g(LOGO); pz = [p for p in D.pie if p[0] == g]
    assert len(pz) == 1, '%s: se esperaba una pieza' % LOGO
    sp = D.spr[pz[0][2]]; ti, sw, sh = sp[0], sp[1], sp[2]
    W, H, fmt, li, datos = D.tex[ti]
    assert (sw, sh) == nuevo.shape[1::-1], '%s: el sprite es de %dx%d' % (LOGO, sw, sh)
    assert fmt & 0x300 and fmt >> 16 == 0, '%s: se esperaba VQ de 256 entradas' % LOGO
    lienzo = D.rgba(ti).copy()
    lienzo[:sh, :sw, :3] = nuevo; lienzo[:sh, :sw, 3] = 255
    d, err = vq.codifica(lienzo, fmt & 0xff, 256, tiempo=20.0)
    assert len(d) == len(datos)
    D.tex[ti] = (W, H, fmt, li, d)
    return ti, err, len(d)


# ---------------------------------------------------------------- pelicula del titulo (MVTS.VQV)
CX, CY = 321.5, 196.0       # centro del logotipo en la pantalla (escalas de las copias)
LX, LY = 123, 97            # sitio del logotipo en la pantalla (el de TITULO_LOGO)
CAJA = (slice(45, 160), slice(50, 206))
RECUADRO = (48, 208)        # columnas (256) del recuadro blanco del logotipo en la banda   # el logotipo quieto en la pelicula (256x256), dentro del recuadro blanco


class Vqv:
    def __init__(s, ruta):
        s.d = bytearray(open(ruta, 'rb').read())
        c = struct.unpack_from('<4sIHHIIIIIIIIII', s.d, 0)
        assert c[0] == b'OVQ2' and c[1] == 2, '%s: no es un .VQV version 2' % ruta
        s.w, s.h, s.n, s.oreg = c[2], c[3], c[5], c[11]
        s.reg = []; o = s.oreg
        for k in range(s.n):
            tam, ban, ab, num = struct.unpack_from('<4I', s.d, o)
            s.reg.append((o, tam, ban & 1)); o += tam
        s.grupos = []
        for k, (_, _, lib) in enumerate(s.reg):
            if lib: s.grupos.append([k, k + 1])
            else: s.grupos[-1][1] = k + 1

    def libro_idx(s, k):
        o, tam, lib = s.reg[k]
        j = k
        while not s.reg[j][2]: j -= 1
        lb = bytes(s.d[s.reg[j][0] + 32:s.reg[j][0] + 32 + 2048])
        p = o + 32 + (2048 if lib else 0)
        return lb, p

    def cuadro(s, k):
        lb, p = s.libro_idx(k)
        return vq.decodifica(lb + bytes(s.d[p:p + s.w * s.h // 4]), s.w, s.h, 1)[..., :3]

    def pon_grupo(s, g, vqs):
        for k, (libro, idx) in zip(range(*s.grupos[g]), vqs):
            o, tam, lib = s.reg[k]; p = o + 32
            if lib: assert libro is not None and len(libro) == 2048; s.d[p:p + 2048] = libro; p += 2048
            assert len(idx) == s.w * s.h // 4; s.d[p:p + len(idx)] = idx


def _f32(a): return np.ascontiguousarray(a, np.float32)


def _baja(D, R):
    return np.stack([np.asarray(Image.fromarray(_f32(D[..., c]), 'F').resize((R, R), Image.BOX)) for c in range(3)], -1)


def atomos(logo):
    """fila de arriba, fila de abajo y logotipo entero como oscuridad (255 - color) en la pantalla, a 256 y a 128"""
    r = []
    for f0, f1 in ((0, CORTE), (CORTE, logo.shape[0]), (0, logo.shape[0])):
        D = np.zeros((480, 640, 3), np.float32); D[LY + f0:LY + f1, LX:LX + logo.shape[1]] = 255 - logo[f0:f1].astype(np.float32)
        r.append(D)
    return [_baja(a, 256) for a in r], [_baja(a, 128) for a in r]


def render(base, a, sx, sy, tx, ty, R=256):
    """copia del atomo a con escala (sx, sy) alrededor de (CX, CY) y desplazamiento (tx, ty) en pixeles de pantalla"""
    ux, uy = R / 640, R / 480; cx, cy = CX * ux, CY * uy
    return np.stack([np.asarray(Image.fromarray(_f32(base[a][..., c]), 'F').transform(
        (R, R), Image.AFFINE, (1 / sx, 0, cx - (cx + tx * ux) / sx, 0, 1 / sy, cy - (cy + ty * uy) / sy), Image.BILINEAR))
        for c in range(3)], -1)


SXS = np.arange(0.9, 1.91, 0.05); SYS = np.arange(0.5, 1.91, 0.05)


def _busca(A128, r128):
    """mejor copia (ganancia, atomo, sx, sy, tx, ty) para el residuo: rejilla de escalas y desplazamiento por FFT"""
    Rf = np.fft.rfft2(np.pad(r128, ((0, 128), (0, 128), (0, 0))), axes=(0, 1))
    best = None
    for a in range(len(A128)):
        for sx in SXS:
            for sy in SYS:
                S = render(A128, a, sx, sy, 0, 0, 128); nn = float((S * S).sum())
                if nn < 1: continue
                Sf = np.fft.rfft2(np.pad(S, ((0, 128), (0, 128), (0, 0))), axes=(0, 1))
                c = np.fft.irfft2((Rf * np.conj(Sf)).sum(2), s=(256, 256))
                i = int(np.argmax(c)); dy, dx = divmod(i, 256); v = c[dy, dx]
                if not v > 0: continue
                g = v * v / nn
                if best is None or g > best[0]:
                    best = (g, a, sx, sy, (dx - 256 if dx > 128 else dx) * 5.0, (dy - 256 if dy > 128 else dy) * 3.75)
    return best


def ajusta(Dk, A256, A128, maxat=10):
    """copias [(atomo, sx, sy, tx, ty)] y pesos que explican la oscuridad Dk (256 x 256 x 3)"""
    from scipy.optimize import nnls, minimize
    # primero el logotipo quieto (lo de casi todos los cuadros)
    M = np.stack([render(A256, a, 1, 1, 0, 0).ravel() for a in range(2)], 1)
    wts, _ = nnls(M, Dk.ravel()); res = Dk - (M @ wts).reshape(Dk.shape)
    if wts.min() > 0.05 and np.sqrt((res[CAJA] ** 2).mean()) < 18 and abs(wts[0] - wts[1]) < 0.15 * max(wts):
        return [(0, 1, 1, 0, 0), (1, 1, 1, 0, 0)], wts
    sel = []; res = Dk.copy(); tot = float((Dk * Dk).sum()); wts = np.zeros(0)
    for _ in range(maxat):
        b = _busca(A128, _baja(res, 128))
        if b is None or b[0] < 0.001 * tot: break
        g, a, sx, sy, tx, ty = b
        def coste(p):
            if p[0] <= 0.2 or p[1] <= 0.2: return 0.0
            S = render(A256, a, *p); nn = float((S * S).sum())
            return 0.0 if nn < 1 else -max(float((res * S).sum()), 0.0) ** 2 / nn
        p = minimize(coste, [sx, sy, tx, ty], method='Nelder-Mead', options=dict(xatol=0.01, fatol=1, maxiter=120)).x
        S = render(A256, a, *p); nn = float((S * S).sum())
        if nn < 1 or (res * S).sum() / nn < 0.01: break
        sel.append((a, *[float(x) for x in p]))
        M = np.stack([render(A256, a_, *q).ravel() for a_, *q in sel], 1)
        wts, _ = nnls(M, Dk.ravel()); res = Dk - (M @ wts).reshape(Dk.shape)
        if wts[-1] < 0.01: sel.pop(); wts = wts[:-1]; break
    return sel, wts


def _compone(base, sel, wts, sigma):
    R = np.zeros((256, 256, 3), np.float32)
    for (a, *p), w in zip(sel, wts): R += w * render(base, a, *p)
    if sigma > 0:
        from scipy.ndimage import gaussian_filter
        R = gaussian_filter(R, (sigma, sigma, 0))
    return R


def fondo(F):
    return np.median(F[:12].reshape(-1, 3), 0).astype(np.float32)


def marcos(logo):
    """por atomo (como atomos), el rectangulo de lo que cambia (tercera cifra, fila de abajo) a 256"""
    h, w = logo.shape[:2]; a = HUECO0 + PASO * 2
    def caja(*rs):
        D = np.zeros((480, 640, 3), np.float32)
        for f0, f1, c0, c1 in rs: D[LY + f0:LY + f1, LX + c0:LX + c1] = 255
        return D
    cif = (FIL_CIFRAS[0], FIL_CIFRAS[1], a - 2, a + PASO + 2); aba = (CORTE, h, 0, w)
    return [_baja(caja(cif), 256), _baja(caja(aba), 256), _baja(caja(cif, aba), 256)]


def cuadro_nuevo(F, sel, wts, viejo, nuevo, sigma, marco=None):
    """el cuadro F (256 x 256 x 3) con el logotipo nuevo en las copias (sel, wts); marco (marcos()): ademas, todo lo
    de dentro de los rectangulos de lo que cambia de cada copia sale del modelo (sin restos del logotipo viejo que el
    modelo no explica)"""
    F = F.astype(np.float32); beta = fondo(F)
    if not len(sel) or beta.min() < 24: return None
    Ro = _compone(viejo, sel, wts, sigma); Rn = _compone(nuevo, sel, wts, sigma)
    dif = np.abs(Ro - Rn).max(2)
    if dif.max() < 3: return None
    from scipy.ndimage import binary_dilation, gaussian_filter
    zona = dif > 3
    if marco is not None:
        for (a, *p), w in zip(sel, wts):
            if w > 0.02: zona |= render(marco, a, *p).max(2) > 128
    zona = binary_dilation(zona, iterations=2)
    # el cielo de la banda (fuera del recuadro blanco del logotipo: azul, o lo que el logotipo viejo no explica) se
    # queda tal cual
    So = beta * (1 - Ro / 255)
    cielo = ((F[..., 2] - F[..., 0] > 40) & (F[..., 2] < beta[2] - 20)) | (np.abs(F - So).max(2) > 20)
    cielo[:, RECUADRO[0]:RECUADRO[1]] = False
    zona &= ~binary_dilation(cielo, iterations=2)
    zona = gaussian_filter(zona.astype(np.float32), 0.7)[..., None]
    G = beta * (1 - Rn / 255)
    return np.clip(F * (1 - zona) + G * zona, 0, 255)


def sigma_peli(V, A256, k):
    """suavizado gaussiano (pixeles de la pelicula) que mejor iguala el logotipo quieto del cuadro k"""
    F = V.cuadro(k).astype(np.float32); beta = fondo(F); Dk = 255 - F * 255 / beta
    caja = CAJA
    best = None
    for s in (0.0, 0.3, 0.5, 0.7, 0.9, 1.1, 1.4):
        R = _compone(A256, [(0, 1, 1, 0, 0), (1, 1, 1, 0, 0)], [1, 1], s)
        e = float(((Dk - R)[caja] ** 2).mean())
        if best is None or e < best[0]: best = (e, s)
    return best[1]


def _trabajo(args):
    ruta, k, viejo_logo = args
    V = Vqv(ruta); A256, A128 = atomos(viejo_logo)
    F = V.cuadro(k).astype(np.float32); beta = fondo(F)
    if beta.min() < 24: return k, [], []
    Dk = np.clip(255 - F * 255 / beta, -64, 255)
    sel, wts = ajusta(Dk, A256, A128)
    return k, sel, list(wts)


def ajustes(ent, viejo_logo, procesos=4):
    """{cuadro: (copias, pesos)} del logotipo original en cada cuadro de la pelicula"""
    from multiprocessing import Pool
    with Pool(procesos) as pool:
        return dict((k, (s_, w_)) for k, s_, w_ in pool.map(_trabajo, [(ent, k, viejo_logo) for k in range(Vqv(ent).n)],
                                                            chunksize=4))


def escribe_ajustes(ent, aj, ruta):
    """los ajustes en un JSON (Rev 2.15.75: van en el paquete de RetroCars; buscarlos son ~50 minutos de procesador). Solo numeros: el sitio, el
    tamano y el peso de cada copia del logotipo en cada cuadro"""
    import json
    V = Vqv(ent)
    with open(ruta, 'w') as f:
        json.dump(dict(n=V.n, w=V.w, h=V.h, aj=[[[[float(x) for x in p] for p in aj[k][0]], [float(x) for x in aj[k][1]]] for k in range(V.n)]), f, separators=(',', ':'))


def lee_ajustes(ent, ruta):
    """los de escribe_ajustes; None si no son de una pelicula como ent (entonces se buscan)"""
    import json
    with open(ruta) as f: d = json.load(f)
    V = Vqv(ent)
    if (d['n'], d['w'], d['h']) != (V.n, V.w, V.h): return None
    return {k: ([(int(p[0]), *p[1:]) for p in s_], w_) for k, (s_, w_) in enumerate(d['aj'])}


def pelicula(ent, sal, viejo_logo, nuevo_logo, procesos=4, informe=print, aj=None):
    from multiprocessing import Pool
    import conv_video as cv
    V = Vqv(ent)
    A256o, _ = atomos(viejo_logo); A256n, _ = atomos(nuevo_logo); M256 = marcos(viejo_logo)
    t0 = time.time()
    if aj is None: aj = ajustes(ent, viejo_logo, procesos)
    quietos = [k for k in range(V.n) if aj[k][0] == [(0, 1, 1, 0, 0), (1, 1, 1, 0, 0)]]
    sigma = sigma_peli(V, A256o, quietos[len(quietos) // 2]) if quietos else 0.0
    informe('  MVTS.VQV: %d cuadros, %d con el logotipo quieto, %d con copias buscadas, suavizado %.1f (%.0f s)'
            % (V.n, len(quietos), sum(1 for k in aj if aj[k][0] and k not in quietos), sigma, time.time() - t0))
    nuevos = {}
    for k in range(V.n):
        G = cuadro_nuevo(V.cuadro(k), aj[k][0], aj[k][1], A256o, A256n, sigma, M256)
        if G is not None: nuevos[k] = G
    cv.ANCHO, cv.ALTO = V.w, V.h
    tocados = [g for g, (a, b) in enumerate(V.grupos) if any(k in nuevos for k in range(a, b))]
    trozos = []
    for g in tocados:
        a, b = V.grupos[g]
        cs = [np.clip(np.round(nuevos[k]), 0, 255).astype(np.uint8) if k in nuevos else V.cuadro(k) for k in range(a, b)]
        trozos.append((cs, [(0, b - a, True)], 1000 + a))
    with Pool(procesos) as pool:
        res = pool.map(cv.codifica_trozo, trozos)
    for g, vqs in zip(tocados, res): V.pon_grupo(g, vqs)
    if os.path.islink(sal): os.unlink(sal)
    tmp = sal + '.tmp'
    with open(tmp, 'wb') as f: f.write(V.d)
    os.replace(tmp, sal)
    informe('  MVTS.VQV: %d cuadros con el logotipo nuevo, %d de %d grupos recodificados (%.0f s)'
            % (len(nuevos), len(tocados), len(V.grupos), time.time() - t0))
    return aj, nuevos


# ---------------------------------------------------------------- principal
def logo_original(D):
    g = D.g(LOGO); p = next(p for p in D.pie if p[0] == g); sp = D.spr[p[2]]
    return D.rgba(sp[0])[:sp[2], :sp[1], :3].copy()


def aplica(imagen, ent, sal, informe=print, hoja=None, ajuste=None):
    import menu_musica as mm
    usr = Image.open(imagen).convert('RGB')
    Do = mm.Dat(os.path.join(ent, 'MENU.DAT'))
    viejo = logo_original(Do)
    if usr.size == (viejo.shape[1], viejo.shape[0] - CORTE):   # (Rev 2.15.75) solo la fila de abajo (tools/retrocars_iso.py)
        nuevo, info = logo_de_fila(viejo, np.asarray(usr)), None
    else: nuevo, info = logo_nuevo(viejo, usr)
    if info: informe('  imagen del usuario %dx%d: escala %.4f, correlacion %.3f con el original; cifras %s'
            % (usr.size[0], usr.size[1], info['escala'], info['correlacion'], info['cifras']))
    os.makedirs(sal, exist_ok=True)
    rm = os.path.join(sal, 'MENU.DAT')
    D = mm.Dat(rm if os.path.isfile(rm) else os.path.join(ent, 'MENU.DAT'))
    ti, err, nb = menu_dat(D, nuevo)
    if os.path.islink(rm): os.unlink(rm)
    tmp = rm + '.tmp'; n = D.escribe(tmp); os.replace(tmp, rm)
    informe('  MENU.DAT: textura %d (TITULO_LOGO) rehecha, VQ %d bytes, error %.1f; %d bytes' % (ti, nb, err, n))
    aj = lee_ajustes(os.path.join(ent, 'MVTS.VQV'), ajuste) if ajuste else None
    aj, nuevos = pelicula(os.path.join(ent, 'MVTS.VQV'), os.path.join(sal, 'MVTS.VQV'), viejo, nuevo, informe=informe, aj=aj)
    if hoja:
        V0 = Vqv(os.path.join(ent, 'MVTS.VQV')); V1 = Vqv(os.path.join(sal, 'MVTS.VQV'))
        ks = [8, 20, 40, 46, 56, 120, 300, 430]
        filas = [np.hstack([np.asarray(Image.fromarray(V.cuadro(k)).resize((320, 240), Image.BILINEAR)) for k in ks])
                 for V in (V0, V1)]
        top = np.full((240, 320 * len(ks), 3), 255, np.uint8)
        a = np.asarray(Image.fromarray(viejo).resize((397, 198))); b = np.asarray(Image.fromarray(nuevo).resize((397, 198)))
        top[20:218, 20:417] = a; top[20:218, 440:837] = b
        Image.fromarray(np.vstack([top] + filas)).save(hoja)
    return dict(textura=ti, error=err, cuadros=len(nuevos))


def main(a):
    hoja = None
    if '--hoja' in a: i = a.index('--hoja'); hoja = a[i + 1]; del a[i:i + 2]
    if len(a) != 3: sys.exit(__doc__)
    aplica(a[0], a[1], a[2], hoja=hoja)


if __name__ == '__main__':
    main(sys.argv[1:])
