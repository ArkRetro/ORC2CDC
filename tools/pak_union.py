"""pak_union.py entrada/ salida/ [BKnn.DAT ...] [--pak=SEGS.PAK --prefijo=SEG --tope=KB] | --huella ficheros | --anade datos/: las uniones (BKnn.DAT, ORD7 de conv_union.py) sin repetir lo que
tienen igual, para que quepan todas las de las misiones en el GD-ROM. Lo que se ve no cambia: la demo recompone
cada fichero byte a byte (comun/gd.c, gd_carga_en) y se comprueba aqui mismo.

Por que se repiten: las 194 LRBK de las misiones son el mismo modelo (cs_LRBK_PALM) con la luz de la zona cocida en el
color de los vertices, los mismos porticos con los carteles de sus dos destinos y el cielo de su etapa; las texturas,
la geometria, las mallas, la ruta y el cielo se repiten entre uniones, y el color de los vertices entre las de la
misma zona.

Salida:
 UNIONES.PAK  los trozos distintos de todas, uno tras otro (en el orden en que aparecen)
 BKnn.DAT     descriptor de la union: 'PAKD', tamano del ORD7 recompuesto, numero de operaciones, inicio y numero de
              los vertices del ORD7, nombre del paquete (16 bytes) y las operaciones (u32 origen en el paquete, u32
              longitud, u32 destino | tipo << 30), ordenadas por origen. Tipo 0: bytes del ORD7 en el destino; 1: del
              flujo de x, y, z, u, v de los vertices (20 bytes por vertice; destino = posicion en el flujo); 2: del
              flujo del color de los vertices (4 bytes por vertice)
Los vertices se separan en esos dos flujos porque la luz solo cambia el color: la posicion y las coordenadas de
textura se comparten entre zonas. Los trozos se cortan por contenido (huella movil de 32 bytes, corte cuando sus
bits bajos son 0; entre MIN y MAX bytes) para que lo igual se encuentre aunque este en otro sitio del fichero.

Etapas (--pak=SEGS.PAK --prefijo=SEG --tope=7842): lo mismo con las SEGnn.DAT (las de las misiones repiten modelo,
texturas y geometria con otra luz). Su descriptor ocupa varios sectores: comun/gd.c lo lee al final del hueco de la
etapa y usa de ventana lo que queda entre el fichero y el descriptor, asi que solo se empaqueta la etapa con tamano
(en sectores) + descriptor + 64 KB <= tope (HUECO_ETAPA_MAX de demo/main.c); las demas se copian sueltas."""
import os, struct, sys, hashlib
import numpy as np

PAK = 'UNIONES.PAK'
# las uniones del campeonato de Holly (conv_union.BK_REQ: BK498..) van al final del paquete, detras de todas las demas,
# para que los trozos y los descriptores de las de antes no cambien (el orden de los nombres decide el del paquete)
AL_FINAL = 498
SECT = lambda n: -(-n // 2048) * 2048
MIN, MAX, MASCARA, VENT = 256, 16384, (1 << 10) - 1, 32      # trozos de ~1,3 KB de media

_G = np.random.RandomState(0x0c2c).randint(0, 1 << 32, 256, dtype=np.uint64).astype(np.uint32)

def cortes(d):
    """posiciones de corte de d (bytes) por su contenido"""
    n = len(d)
    if n <= MIN: return [n]
    a = np.frombuffer(d, np.uint8); h = np.zeros(n, np.uint32)
    for k in range(VENT):                                    # h[i] = suma de G[d[i - k]] girado k bits
        g = _G[a[:n - k]]; g = (g << np.uint32(k)) | (g >> np.uint32(32 - k)) if k else g
        h[k:] += g
    cand = np.nonzero((h & MASCARA) == 0)[0] + 1
    sal = []; p = 0; j = 0
    while p < n:
        while j < len(cand) and cand[j] < p + MIN: j += 1
        c = int(cand[j]) if j < len(cand) and cand[j] <= p + MAX else min(p + MAX, n)
        c = min(c, n); sal.append(c); p = c
    return sal

def flujos(b):
    """el ORD7 en sus cuatro partes: (tipo, base, bytes) con base el destino del primer byte (tipo 0) o 0 (flujos)"""
    assert b[:4] == b'ORD7'
    h = struct.unpack('<13I', b[4:56]); nm, nv, nt = h[0], h[1], h[4]
    pv = 56 + 24 * nt + 32 * nm
    V = np.frombuffer(b[pv:pv + 24 * nv], np.uint8).reshape(nv, 24)
    return pv, nv, [(0, 0, b[:pv]), (1, 0, V[:, :20].tobytes()), (2, 0, V[:, 20:].tobytes()), (0, pv + 24 * nv, b[pv + 24 * nv:])]

def lee(ruta):
    """los bytes de un fichero, cerrado al volver (Rev 3.9.14 (win_fuentes): sin open().read() sueltos)"""
    with open(ruta, 'rb') as f: return f.read()


def escribe(ruta, b):
    with open(ruta, 'wb') as f: f.write(b)


def mapa(ruta):
    """el paquete en memoria (mmap de solo lectura); el fichero se cierra enseguida (el mmap lleva su propio
    descriptor): con un P.close() no queda nada abierto (en Windows, un PAK abierto no se puede reemplazar)"""
    import mmap
    with open(ruta, 'rb') as f: return mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)


def recompone(desc, pak):
    """el ORD7 a partir del descriptor y el paquete (como comun/gd.c)"""
    tam, nops, pv, nv = struct.unpack('<4I', desc[4:20]); sal = bytearray(tam); F = {1: bytearray(20 * nv), 2: bytearray(4 * nv)}
    for k in range(nops):
        s, l, q = struct.unpack('<3I', desc[36 + 12 * k:48 + 12 * k]); t = q >> 30; q &= 0x3FFFFFFF
        (sal if t == 0 else F[t])[q:q + l] = pak[s:s + l]
    V = np.frombuffer(sal, np.uint8, 24 * nv, pv).reshape(nv, 24).copy()
    V[:, :20] = np.frombuffer(bytes(F[1]), np.uint8).reshape(nv, 20); V[:, 20:] = np.frombuffer(bytes(F[2]), np.uint8).reshape(nv, 4)
    sal[pv:pv + 24 * nv] = V.tobytes()
    return bytes(sal)

def descriptor(b, trozos, pak, nombre_pak):
    """el descriptor PAKD del ORD7 b; los trozos que no estan en trozos (sha1 -> posicion) se anaden al final de pak
    (bytearray). Devuelve (descriptor, operaciones)"""
    pv, nv, fl = flujos(b); ops = []
    for t, base, d in fl:
        p = 0
        for c in cortes(d):
            x = d[p:c]; k = hashlib.sha1(x).digest()
            if k not in trozos: trozos[k] = len(pak); pak += x
            ops.append([trozos[k], len(x), base + p, t]); p = c
    ops.sort()
    un = []                                                  # los seguidos en el paquete y en el destino, en uno
    for o in ops:
        if un and un[-1][3] == o[3] and un[-1][0] + un[-1][1] == o[0] and un[-1][2] + un[-1][1] == o[2]: un[-1][1] += o[1]
        else: un.append(o)
    d = b'PAKD' + struct.pack('<4I', len(b), len(un), pv, nv) + nombre_pak.encode().ljust(16, b'\0')
    d += b''.join(struct.pack('<3I', s, l, q | t << 30) for s, l, q, t in un)
    return d, un

def es_bk(f, desde=0):
    return f.startswith('BK') and f[2:-4].isdigit() and f.endswith('.DAT') and int(f[2:-4]) >= desde

def anade_sueltas(D, desde=AL_FINAL, informe=print):
    """Mod 2.15.39 (tamano del GD-ROM): las uniones BKnn.DAT (nn >= desde, las del campeonato de Holly) que estan
    sueltas en D (ORD7 enteras, ~1,5 MB cada una) se meten al final de UNIONES.PAK, como en la clasica: el paquete se
    rehace con las de antes (sus descriptores, recompuestos) en el mismo orden que main, comprobando que sale igual
    byte a byte (sus descriptores no cambian), y detras los trozos nuevos de las sueltas. Cada descriptor nuevo se
    comprueba recomponiendo. Si el paquete de D no sale igual, no se toca nada (excepcion). Devuelve las metidas."""
    sueltas = sorted(f for f in os.listdir(D) if es_bk(f, desde) and lee(os.path.join(D, f))[:4] == b'ORD7')
    if not sueltas: return []
    ruta = os.path.join(D, PAK); P = lee(ruta)
    antes = sorted((f for f in os.listdir(D) if es_bk(f)), key=lambda f: (int(f[2:-4]) >= AL_FINAL, f))
    trozos = {}; pak = bytearray(); viejos = 0
    for f in antes:
        if f in sueltas: continue
        b = lee(os.path.join(D, f))
        if b[:4] != b'PAKD' or b[20:36].rstrip(b'\0') != PAK.encode(): continue
        d, _ = descriptor(recompone(b, P), trozos, pak, PAK); viejos += 1
        if d != b: raise RuntimeError('%s: su descriptor no sale igual al rehacer %s' % (f, PAK))
    if bytes(pak) != P: raise RuntimeError('%s no sale igual al rehacerlo (%d / %d bytes)' % (PAK, len(pak), len(P)))
    nuevos = {}
    for f in sueltas:
        b = lee(os.path.join(D, f)); d, _ = descriptor(b, trozos, pak, PAK)
        assert len(d) <= 2048, '%s: descriptor de mas de un sector (comun/gd.c lee uno)' % f
        assert recompone(d, pak) == b, f
        nuevos[f] = d
    escribe(ruta + '.tmp', bytes(pak)); os.replace(ruta + '.tmp', ruta)
    for f, d in nuevos.items():
        escribe(os.path.join(D, f) + '.tmp', d); os.replace(os.path.join(D, f) + '.tmp', os.path.join(D, f))
    kb = sum(SECT(struct.unpack('<I', d[4:8])[0]) for d in nuevos.values()) >> 10
    informe('uniones sueltas a %s: %d (%s..%s), %d KB sueltas -> paquete +%d KB; %d descriptores de antes iguales' %
            (PAK, len(sueltas), sueltas[0], sueltas[-1], kb, (len(pak) - len(P)) >> 10, viejos))
    return sueltas

def huella(b):
    """la de comun/gd.c con DIAG_PAK: h = h * 31 + byte (32 bits)"""
    h = 0
    for x in b: h = (h * 31 + x) & 0xFFFFFFFF
    return h

def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if '--huella' in sys.argv:                           # --huella f...: la huella de cada ORD7 suelto
        for f in a: b = open(f, 'rb').read(); print('%s %u bytes, huella %08x' % (f, len(b), huella(b)))
        return
    if '--anade' in sys.argv:                            # --anade datos/: las uniones del arbol 302 sueltas, a UNIONES.PAK
        for D in a: anade_sueltas(D)
        return
    global PAK
    op = dict(x[2:].split('=', 1) for x in sys.argv[1:] if x.startswith('--') and '=' in x)
    PAK = op.get('pak', PAK); pre = op.get('prefijo', 'BK'); tope = int(op.get('tope', 0)) << 10
    ent, sal = a[0], a[1]
    nombres = a[2:] or sorted((f for f in os.listdir(ent) if f.startswith(pre) and f[len(pre):len(pre) + 1].isdigit() and f.endswith('.DAT')),
                              key=lambda f: (pre == 'BK' and int(f[len(pre):-4]) >= AL_FINAL, f))
    if tope:                                                 # las que no dejan sitio a la ventana y al descriptor: sueltas
        sueltas = [nm for nm in nombres if SECT(os.path.getsize(os.path.join(ent, nm))) + 65536 + 131072 > tope]
        os.makedirs(sal, exist_ok=True)
        for nm in sueltas:
            open(os.path.join(sal, nm), 'wb').write(open(os.path.join(ent, nm), 'rb').read()); print('%s: suelta' % nm)
        nombres = [nm for nm in nombres if nm not in sueltas]
    os.makedirs(sal, exist_ok=True)
    trozos = {}; pak = bytearray(); antes = 0; descs = {}; saltos_max = 0
    for nm in nombres:
        b = open(os.path.join(ent, nm), 'rb').read(); antes += len(b)
        if b[:4] != b'ORD7': raise SystemExit('%s no es ORD7 (ya empaquetado?)' % nm)
        d, un = descriptor(b, trozos, pak, PAK)
        if tope: assert len(d) <= 131072, '%s: descriptor de mas de 128 KB' % nm
        else: assert len(d) <= 2048, '%s: descriptor de mas de un sector (comun/gd.c lee uno)' % nm
        descs[nm] = d
        saltos = sum(1 for i in range(1, len(un)) if un[i][0] - (un[i - 1][0] + un[i - 1][1]) > 65536)
        saltos_max = max(saltos_max, saltos)
        print('%s: %d KB -> %d operaciones, %d saltos de mas de 64 KB en el paquete' % (nm, len(b) >> 10, len(un), saltos))
    for nm, d in descs.items():
        assert recompone(d, pak) == open(os.path.join(ent, nm), 'rb').read(), nm
        open(os.path.join(sal, nm), 'wb').write(d)
    open(os.path.join(sal, PAK), 'wb').write(pak)
    despues = len(pak) + sum(-(-len(d) // 2048) * 2048 for d in descs.values())
    print('%d ficheros: %.1f MiB -> %.1f MiB (paquete %.1f MiB); saltos maximos %d; recompuestas iguales' %
          (len(descs), antes / 2**20, despues / 2**20, len(pak) / 2**20, saltos_max))

if __name__ == '__main__':
    main()
