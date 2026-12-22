#!/usr/bin/env python3
"""conv_vaina.py: la vaina de carreras «del disco del usuario» (Rev 2.15.45, docs/VAINA.md): se saca, al montar el
juego en el PC del usuario, de SU disco de Star Wars Episode I Racer para Dreamcast (imagen CDI, ISO de 2048 o la
carpeta con los ficheros del disco) y se escribe como COCHEnn.DAT / COCHEnnL.DAT en el marco comun de las vainas
(tools/vaina_comun.py). En el repositorio solo va este codigo: ningun modelo, textura ni tabla del juego.

Uso: python3 -I tools/conv_vaina.py <disco> <salida>/ --donante <datos>/COCHE12.DAT [--vaina 0] [--ficha 9]
  <disco>    el .cdi de tu disco, una ISO de su pista de datos o una carpeta con OUT_MODELBLOCK.BIN y
             OUT_TEXTUREBLOCK.BIN
  --vaina n  cual (0: la primera del disco); cada vaina son dos registros del bloque de modelos: la cabina con su
             piloto y los motores
  --donante  un COCHEnn.DAT de los datos (el Firebird): la cabecera de ANI1

Formato leido (docs/VAINA.md, "Formato del disco"): bloques big-endian con tabla de registros (mascara de punteros y
datos); cada registro, una etiqueta de 4 letras, una lista de nodos y un arbol (grupos, transformaciones 3x4,
selector de niveles de detalle y grupos de mallas); cada malla, material -> textura (indice en el bloque de
texturas, formato y tamano), lista de dibujo de tipo N64 (carga de vertices y triangulos de a uno o de dos) y vertices
de 16 bytes (posicion s16, UV s16 en 1/4096, color u8 x 4). Texturas con paleta de 4 u 8 bits (RGBA5551), intensidad
y RGBA de 32 bits.

Arreglos tecnicos (nada de forma ni detalle que no este en el disco): solo el nivel de detalle cercano; los motores
de detalle sin la escala de la rama (0,016: la pone el juego al colocarlos) y colocados en su sitio del marco comun
(el izquierdo es la copia espejada del derecho, como en el disco); fuera las piezas que el juego estira en tiempo de
ejecucion (los cables, que dibuja la demo) y la cubierta de lejos de la cabina; ejes y escala al marco comun (una
sola escala para todo, sin deformar); triangulos degenerados fuera; normales recalculadas para la luz horneada; las
caras sin textura, con el color medio de la pieza; piezas sueltas diminutas fuera.
"""
import argparse, mmap, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vaina_comun as vc

ESCALA = 0.0068                     # m por unidad del disco (1 cm) x 0,68: el motor de 5,5 m queda de 3,7 m (el marco comun)
FUEGO_DISCO = 'translucido'         # (Rev 2.15.54) el brillo fijo de la tobera del disco (llama y destello de 32 bits con alfa, que el
                                    # disco dibuja translucido y aqui salia opaco: el cuadro naranja detras de cada motor):
                                    # 'translucido' (con su alfa, en la lista 2), 'quita' (fuera: queda el fuego de la demo) u 'opaco' (antes)
ESCALA_CARRERA = 0.88 / 0.68        # (Rev 2.15.48) y el modelo de carrera entero x esto (marco incluido): la vaina a 0,88
                                    # de su tamano del disco, motores de 4,8 m (un coche grande de OutRun), 3,1 m de ancho


# ------------------------------------------------------------------ el disco
def _iso_lista(sec, base):
    pvd = sec(base + 16)
    if pvd[1:6] != b'CD001': return None
    root = pvd[156:190]; res = {}
    def walk(lba, size, path, prof=0):
        if prof > 8: return
        d = sec(lba, (size + 2047) // 2048); i = 0
        while i < size:
            L = d[i]
            if L == 0: i = (i // 2048 + 1) * 2048; continue
            e = d[i:i + L]; el = struct.unpack('<I', e[2:6])[0]; sz = struct.unpack('<I', e[10:14])[0]
            nm = e[33:33 + e[32]].decode('latin1').split(';')[0]
            if nm not in ('\x00', '\x01'):
                if e[25] & 2: walk(el, sz, path + nm + '/', prof + 1)
                else: res[path + nm] = (el, sz)
            i += L
    walk(struct.unpack('<I', root[2:6])[0], struct.unpack('<I', root[10:14])[0], '')
    return res


def lee_disco(ruta, nombres=('OUT_MODELBLOCK.BIN', 'OUT_TEXTUREBLOCK.BIN')):
    """{nombre: bytes} de los ficheros del disco: carpeta, ISO (2048 B por sector) o CDI (pista de datos en modo 2 de
    2336 o 2352 B por sector, la ultima sesion)"""
    if os.path.isdir(ruta):
        out = {}
        for n in nombres:
            for f in os.listdir(ruta):
                if f.upper() == n:
                    with open(os.path.join(ruta, f), 'rb') as h: out[n] = h.read()
        if len(out) != len(nombres): raise SystemExit('%s: faltan %s' % (ruta, ', '.join(n for n in nombres if n not in out)))
        return out
    f = open(ruta, 'rb'); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    cands = []
    i = m.find(b'\x01CD001\x01')
    while i >= 0:
        cands.append(i); i = m.find(b'\x01CD001\x01', i + 1)
    for p in reversed(cands):                                   # la ultima sesion primero
        for tam, cab in ((2048, 0), (2336, 8), (2352, 24)):
            t0 = p - cab - 16 * tam
            if t0 < 0: continue
            def sec_rel(k, n=1, t0=t0, tam=tam, cab=cab):
                return b''.join(m[t0 + (k + j) * tam + cab:t0 + (k + j) * tam + cab + 2048] for j in range(n))
            pvd = sec_rel(16); r = struct.unpack('<I', pvd[158:162])[0]
            for base in (45000, 0, 11702, 11700, 150):        # (LBA del principio de la pista: el de los discos GD/CD-R habituales)
                def sec(l, n=1, base=base): return sec_rel(l - base, n)
                try:
                    if r - base < 17 or t0 + (r - base) * tam > len(m): continue
                    lst = _iso_lista(sec, base)
                except (struct.error, IndexError, UnicodeDecodeError):
                    continue
                if lst and all(n in lst for n in nombres):
                    return {n: sec(lst[n][0], (lst[n][1] + 2047) // 2048)[:lst[n][1]] for n in nombres}
    raise SystemExit('%s: no encuentro %s en la pista de datos (¿es el disco de Star Wars Episode I Racer de Dreamcast?)'
                     % (ruta, ' / '.join(nombres)))


# ------------------------------------------------------------------ bloque de modelos
class Bloque:
    def __init__(s, d):
        s.d = d; n = struct.unpack('>I', d[:4])[0]
        if not 0 < n < 4096: raise SystemExit('bloque de modelos no valido')
        s.E = [struct.unpack_from('>II', d, 4 + 8 * i) for i in range(n)]; s.n = n
    def registro(s, i):
        a, b = s.E[i]; c = s.E[i + 1][0] if i + 1 < s.n else len(s.d)
        return Registro(s.d[b:c])
    def etiqueta(s, i): return s.d[s.E[i][1]:s.E[i][1] + 4]


class Registro:
    def __init__(s, m): s.m = m
    def u32(s, o): return struct.unpack_from('>I', s.m, o)[0]
    def u16(s, o): return struct.unpack_from('>H', s.m, o)[0]
    def f32(s, o): return struct.unpack_from('>f', s.m, o)[0]
    def raices(s):
        r = [s.m.find(b'HEnd') + 4]; a = s.m.find(b'AltN')
        if a >= 0:
            k = a + 4
            while s.u32(k): r.append(s.u32(k)); k += 4
        TIPOS = (0x3064, 0x5064, 0x5065, 0x5066, 0xd064, 0xd065, 0xd066)
        return list(dict.fromkeys(q for q in r if 0 < q <= len(s.m) - 28 and s.u32(q) in TIPOS))


def _matriz(r, o):
    f = [r.f32(o + 28 + 4 * i) for i in range(12)]
    M = np.eye(4); M[:3, :3] = np.array(f[0:9]).reshape(3, 3).T; M[:3, 3] = f[9:12]
    return M


def _lista(r, g, vp):
    """triangulos de una lista de dibujo de tipo N64 (G_VTX 0x01, G_TRI1 0x05, G_TRI2 0x06, fin 0xDF; lo demas se salta)"""
    T = []; buf = {}; o = g
    for _ in range(4096):
        w0, w1 = r.u32(o), r.u32(o + 4); c = w0 >> 24
        if c == 0x01:
            nv = (w0 >> 12) & 0xff; fin = (w0 >> 1) & 0x7f
            for k in range(nv): buf[fin - nv + k] = (w1 - vp) // 16 + k
        elif c in (0x05, 0x06):
            for w in ((w0, w1) if c == 0x06 else (w0,)):
                t = tuple(buf.get(((w >> s) & 0xff) // 2, -1) for s in (16, 8, 0))
                if min(t) >= 0: T.append(t)
        elif c == 0xdf: break
        o += 8
    return T


def _malla(r, o):
    mt, g, vp, nv = r.u32(o), r.u32(o + 48), r.u32(o + 52), r.u16(o + 58)
    if not g or not vp or not nv or vp + 16 * nv > len(r.m): return None
    V = np.array([struct.unpack_from('>hhhHhhBBBB', r.m, vp + 16 * i) for i in range(nv)], np.float64)
    T = _lista(r, g, vp)
    tex = None
    if mt:
        tp = r.u32(mt + 8)
        if tp:
            ti = r.u32(tp + 56)
            if ti >> 24 == 0x0a:
                fmt = r.u32(tp + 12)
                tex = (ti & 0xffffff, fmt >> 24, (fmt >> 16) & 0xff, r.u16(tp + 16), r.u16(tp + 18))
    return dict(V=V, T=np.array(T, np.int64).reshape(-1, 3), tex=tex, alfa=bool(mt and r.u32(mt) & 0x8))


def mallas(r, raiz, sin_escala=False):
    """las mallas del arbol desde raiz con su matriz (solo el nivel de detalle cercano). sin_escala: las ramas con
    escala menor de 0,1 (las que coloca el juego) sin escala ni traslacion. Devuelve [(malla, M, camino)]"""
    out = []
    def rec(o, M, camino, prof):
        if not o or prof > 40 or o + 28 > len(r.m): return
        t = r.u32(o); nc = r.u32(o + 20); cp = r.u32(o + 24)
        ch = [r.u32(cp + 4 * i) for i in range(nc)] if cp and nc < 256 else []
        if t in (0xd064, 0xd065):
            L = _matriz(r, o)
            if sin_escala and abs(np.linalg.det(L[:3, :3])) < 1e-3:
                L = np.eye(4); camino = camino + ['escala']
            M = M @ L
        if t == 0x3064:
            for c in ch:
                if c:
                    q = _malla(r, c)
                    if q is not None and len(q['T']): out.append((q, M, camino + [o]))
            return
        if t == 0x5066: ch = ch[:1]
        for c in ch: rec(c, M, camino + [o], prof + 1)
    rec(raiz, np.eye(4), [], 0)
    return out


# ------------------------------------------------------------------ texturas
class Texturas:
    def __init__(s, d):
        s.d = d; n = struct.unpack('>I', d[:4])[0]
        s.E = [struct.unpack_from('>II', d, 4 + 8 * i) for i in range(n)] + [(len(d), 0)]
    def rgba(s, i, fmt, siz, w, h):
        a, p = s.E[i]; d = s.d; n = w * h
        def c5551(v): return np.stack([((v >> 11) & 31) * 255 // 31, ((v >> 6) & 31) * 255 // 31, ((v >> 1) & 31) * 255 // 31, (v & 1) * 255], -1)
        if fmt == 2:
            nc = 16 if siz == 0 else 256
            pal = c5551(np.frombuffer(d, '>u2', nc, p).astype(np.int64))
            if siz == 0: raw = np.frombuffer(d, np.uint8, n // 2, a); idx = np.stack([raw >> 4, raw & 15], 1).ravel()
            else: idx = np.frombuffer(d, np.uint8, n, a)
            out = pal[idx]
        elif fmt in (3, 4):
            if siz == 0:
                raw = np.frombuffer(d, np.uint8, n // 2, a); q = np.stack([raw >> 4, raw & 15], 1).ravel().astype(np.int64)
                if fmt == 4: out = np.stack([q * 17] * 4, 1)
                else: i_ = (q >> 1) * 255 // 7; out = np.stack([i_, i_, i_, (q & 1) * 255], 1)
            elif siz == 1:
                q = np.frombuffer(d, np.uint8, n, a).astype(np.int64)
                out = np.stack([q] * 4, 1) if fmt == 4 else np.stack([(q >> 4) * 17] * 3 + [(q & 15) * 17], 1)
            else:
                q = np.frombuffer(d, np.uint8, 2 * n, a).reshape(-1, 2).astype(np.int64); out = np.stack([q[:, 0]] * 3 + [q[:, 1]], 1)
        elif fmt == 0 and siz == 3: out = np.frombuffer(d, np.uint8, 4 * n, a).reshape(-1, 4)
        elif fmt == 0: out = c5551(np.frombuffer(d, '>u2', n, a).astype(np.int64))
        else: raise ValueError('formato de textura %d/%d' % (fmt, siz))
        return np.clip(out, 0, 255).astype(np.uint8).reshape(h, w, 4)


# ------------------------------------------------------------------ montaje
def ejes(P):
    """del disco (x derecha, y adelante, z arriba) al juego (x derecha, y arriba, z atras), en metros"""
    P = np.asarray(P, float)
    return np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1) * ESCALA


def vaina_registros(B, n):
    """(cabina, motores): los registros de la vaina n (la cabina 'MAlt' y los motores 'Podd', en el orden del disco)"""
    cab = [i for i in range(B.n) if B.etiqueta(i) == b'MAlt']; mot = [i for i in range(B.n) if B.etiqueta(i) == b'Podd']
    if n >= min(len(cab), len(mot)): raise SystemExit('el disco tiene %d vainas' % min(len(cab), len(mot)))
    return cab[n], mot[n]


def monta(B, n, dice=print):
    """las piezas de la vaina en el marco comun: [(pieza, P (k, 3, 3) triangulos, UV (k, 3, 2) o None, tex, alfa)]"""
    ic, im = vaina_registros(B, n)
    piezas = []; flaps = {}
    # motores: las ramas que el juego coloca (escala 0,016), una por motor; la espejada (det < 0) es la izquierda
    r = B.registro(im); motores = {}
    for q in r.raices():
        for ms, M, cam in mallas(r, q, sin_escala=True):
            if 'escala' not in cam: continue
            clave = cam[cam.index('escala') - 1] if cam.index('escala') > 0 else 0
            lado = -1 if np.linalg.det(M[:3, :3]) < 0 else 1
            motores.setdefault((lado, clave), []).append((ms, M))
    lados = {}
    for (lado, clave), L in sorted(motores.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        lados.setdefault(lado, L)                               # (una rama por lado: la primera)
    if set(lados) != {-1, 1}: raise SystemExit('no encuentro los dos motores en el registro %d' % im)
    for lado, L in lados.items():
        T = []
        for ms, M in L:
            P = (np.c_[ms['V'][:, :3], np.ones(len(ms['V']))] @ M.T)[:, :3]
            T.append((ms, ejes(P)))
        allp = np.concatenate([p for _, p in T]); lo, hi = allp.min(0), allp.max(0)
        c = (lo + hi) * 0.5
        dst = np.array([lado * vc.MOTOR_X, vc.MOTOR_Y, (vc.MOTOR_Z0 + vc.MOTOR_Z1) * 0.5])
        T = [(ms, P - c + dst) for ms, P in T]
        fl = flaps_motor(T, lado)
        for i, (ms, P) in enumerate(T):
            piezas.append((fl[i][0] if i in fl else vc.P_MOTOR_I if lado < 0 else vc.P_MOTOR_D, P, ms))
        for i in sorted(fl): flaps[fl[i][0]] = fl[i][1]
        dice('motor %s: %d mallas, %.2f x %.2f x %.2f m; %d flaps (%s)' % ('izquierdo' if lado < 0 else 'derecho', len(T), *(hi - lo), len(fl),
             ', '.join('pieza %d: bisagra %.2f %.2f %.2f, %.0f grados' % (fl[i][0], *fl[i][1][:3], np.degrees(fl[i][1][3])) for i in sorted(fl))))
    # la cabina con el piloto: el arbol con geometria (sin el esqueleto vacio)
    r = B.registro(ic); T = []
    for q in r.raices():
        for ms, M, cam in mallas(r, q):
            T.append((ms, ejes((np.c_[ms['V'][:, :3], np.ones(len(ms['V']))] @ M.T)[:, :3])))
    seen = set(); TT = []
    for ms, P in T:
        k = (id(ms['V'].data), round(float(P.sum()), 3))
        if k not in seen: seen.add(k); TT.append((ms, P))
    allp = np.concatenate([p for _, p in TT]); lo, hi = allp.min(0), allp.max(0); c = (lo + hi) * 0.5
    for ms, P in TT: piezas.append((vc.P_CABINA, P - c + np.array(vc.CABINA_C), ms))
    dice('cabina: %d mallas, %.2f x %.2f x %.2f m' % (len(TT), *(hi - lo)))
    return piezas, flaps


def flaps_motor(T, lado):
    """(Rev 2.15.48) los flaps del frontal de un motor, de su propia geometria (sin tocar su forma): las mallas con textura
    que van del borde de delante del motor (la toma) hasta, como mucho, el 60 % de su largo, de mas del 25 % de largo,
    finas (placas) y por fuera del cuerpo del motor (su centro a mas del 70 % del radio del cuerpo, medido detras de
    ellas), y de la textura que mas se repite entre ellas. La bisagra, en su borde de atras (donde las sujeta el motor):
    el centro de los vertices de ese borde; se abren girando el borde de delante hacia fuera, alrededor de la tangente.
    {indice en T: (pieza, (x, y, z, phi, +1))}: el primero (de arriba) en la pieza 6 / 7 y los demas en 8, 9 / 10, 11
    (vaina_comun P_FLAP_MAS)"""
    allp = np.concatenate([P.reshape(-1, 3) for _, P in T]); z0, z1 = allp[:, 2].min(), allp[:, 2].max(); L = z1 - z0
    cuerpo = [P.reshape(-1, 3) for _, P in T if P.reshape(-1, 3)[:, 2].min() > z0 + 0.3 * L]
    if not cuerpo or L <= 0: return {}
    cuerpo = np.concatenate(cuerpo)
    ax = (cuerpo[:, :2].min(0) + cuerpo[:, :2].max(0)) * 0.5; R = (cuerpo[:, :2].max(0) - cuerpo[:, :2].min(0)).max() * 0.5
    cand = {}
    for i, (ms, P) in enumerate(T):
        if ms['tex'] is None: continue
        Q = P.reshape(-1, 3); lo, hi = Q.min(0), Q.max(0); ext = hi - lo
        if lo[2] > z0 + 0.05 * L or ext[2] < 0.25 * L or hi[2] > z0 + 0.6 * L: continue
        if np.sort(ext[:2])[0] > 0.12 * L: continue                          # (una placa: fina en un sentido)
        cxy = Q[:, :2].mean(0) - ax
        if np.linalg.norm(cxy) < 0.7 * R: continue
        cand[i] = (ms['tex'][0], cxy, Q)
    if not cand: return {}
    texs = [t for t, _, _ in cand.values()]; tx = max(set(texs), key=texs.count)
    sel = sorted((i for i, v in cand.items() if v[0] == tx), key=lambda i: -cand[i][1][1])   # (de arriba abajo)
    out = {}; mas = vc.P_FLAP_MAS[0 if lado < 0 else 1]
    for j, i in enumerate(sel[:3]):
        _, cxy, Q = cand[i]
        b = Q[Q[:, 2] > Q[:, 2].max() - 0.03]; piv = b.mean(0)
        phi = float(np.arctan2(cxy[0], cxy[1]))
        pieza = (vc.P_FLAP_I if lado < 0 else vc.P_FLAP_D) if j == 0 else mas[j - 1]
        out[i] = (pieza, (float(piv[0]), float(piv[1]), float(piv[2]), phi, 1.0))
    return out


def construye(datos, donante, ligero, n=0, dice=print):
    import conv_stl_coche as native, modelo
    B = Bloque(datos['OUT_MODELBLOCK.BIN']); X = Texturas(datos['OUT_TEXTUREBLOCK.BIN'])
    piezas, flaps = monta(B, n, dice)
    model = native.Sal(); texs = {}; ntri = 0; quitados = 0
    for pieza, P, ms in piezas:
        if FUEGO_DISCO == 'quita' and ms['tex'] is not None and ms['tex'][1] == 0 and ms['tex'][2] == 3 and pieza in (vc.P_MOTOR_I, vc.P_MOTOR_D):
            continue                                            # (Rev 2.15.54, --fuego-disco quita) sin el brillo fijo de la tobera
        F = ms['T']; V = ms['V']
        A = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
        ok = A > 1e-8; quitados += int((~ok).sum()); F = F[ok]
        if not len(F): continue
        tx = -1; uvs = None; base = (150, 150, 150)
        if ms['tex'] is not None:
            i, fmt, siz, w, h = ms['tex']
            if i not in texs:
                try: a = X.rgba(i, fmt, siz, w, h)
                except (ValueError, IndexError): a = None
                if a is not None:
                    rgba32 = fmt == 0 and siz == 3 and (a[..., 3] < 250).any()   # (Rev 2.15.54) el brillo de la tobera (texturas de 32 bits con alfa)
                    lista = 2 if (a[..., 3] < 250).any() and (ms['alfa'] or (rgba32 and FUEGO_DISCO == 'translucido')) else 0
                    f16 = 2 if lista == 2 else 1
                    texs[i] = (model.textura_rgba(('disco', i), a, lista, f16), lista, a[..., :3].reshape(-1, 3).mean(0))
                else: texs[i] = None
            if texs[i] is not None:
                tx, lista, base = texs[i]; uvs = V[:, 4:6] / 4096.0
        lista = texs[ms['tex'][0]][1] if tx >= 0 else 0
        for t in F:
            Q = P[list(t)]; Nn = np.cross(Q[1] - Q[0], Q[2] - Q[0]); Nn /= np.linalg.norm(Nn) + 1e-12
            k = 0.55 + 0.45 * abs(float(Nn @ vc.LUZ))
            col = 0xff000000 | (int(255 * k) * 0x010101) if tx >= 0 else vc.sombra(base, Nn)
            model.malla(lista, tx, Q, col, uv=None if uvs is None else uvs[list(t)], pieza=pieza); ntri += 1
    dice('%d triangulos (%d degenerados fuera), %d texturas' % (ntri, quitados, len([t for t in texs.values() if t])))
    return vc.escribe(model, vc.cabecera_ani(donante), ligero, dice=dice, flaps=flaps, escala=ESCALA_CARRERA)


def main():
    global FUEGO_DISCO
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('disco'); ap.add_argument('salida'); ap.add_argument('--donante', default=None)
    ap.add_argument('--vaina', type=int, default=0); ap.add_argument('--ficha', type=int, default=vc.FICHA)
    ap.add_argument('--fuego-disco', choices=('translucido', 'quita', 'opaco'), default=FUEGO_DISCO)
    a = ap.parse_args()
    if a.ficha == vc.TAXI: ap.error('la ficha 7 es el taxi: no se regenera nunca')
    FUEGO_DISCO = a.fuego_disco
    datos = lee_disco(a.disco)
    os.makedirs(a.salida, exist_ok=True)
    for nombre, ligero in (('COCHE%02d.DAT' % a.ficha, 0), ('COCHE%02dL.DAT' % a.ficha, 1)):
        data, st = construye(datos, a.donante, ligero, a.vaina)
        with open(os.path.join(a.salida, nombre), 'wb') as f: f.write(data)
        print(nombre, len(data), st)


if __name__ == '__main__':
    main()
