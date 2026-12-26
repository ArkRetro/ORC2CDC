#!/usr/bin/env python3
"""conv_moto.py: (Rev 2.15.79) BlostKira Bike, la moto del usuario, a COCHE08.DAT (docs/BLOSTKIRA.md).

Uso: python3 -I tools/conv_moto.py <Fuente con casco (R3)> <Fuente sin casco (R2)> <dir de salida> [--ficha 8] [--atlas-png x.png]

Las dos carpetas son las 'Fuente' del usuario (bike.py, rider.py y, la primera, helmet.py): su generador se ejecuta tal cual y de el
salen las mallas; aqui no hay nada del modelo. Se le anade lo que pide el Port:
 - piezas sueltas: 0 moto, 1 piloto, 2 casco, 3 pelo, 5 cara, 4 / 8 carenado y neumatico de delante, 10 neumatico de detras, 12 sombra;
   asi un solo fichero vale para el Salon (sin piloto) y para las dos versiones (con y sin casco);
 - cel shading (bloque CEL1, demo/main.c moto_cel): por vertice el color de la paleta y la clase de su cara (una de N_DIR direcciones);
   el juego pone cada cuadro cuatro tonos planos segun la luz. Y el contorno de tinta: el casco invertido de cada volumen cerrado, un poco
   mas grande y vuelto del reves, en una textura con descarte de caras (0x4000);
 - pesos del piloto (torso y rodillas) para que se descuelgue hacia dentro de la curva;
 - adhesivos propios: los de marcas de terceros del atlas se cambian por rotulos de Bloste / ArkRetro."""
import argparse, math, os, re, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conv_coche, conv_stl_coche as csc, stl_malla as sm, vq

N_DIR = 160                                                    # direcciones de la luz (clases 0..159)
C_FIJO, C_NEON, C_NEON2, C_TINTA, C_NADA, C_BLANCO = 255, 254, 253, 252, 251, 250   # sin luz; se enciende en el turbo (fuerte, suave); el contorno; no se toca (cristal, sombra); adhesivos
F_PLANO, F_REVES = 0x8000, 0x4000                              # formato de textura: sombreado plano; descarte de caras (demo/main.c compila_cab)
CERCA, F_TINTA = 0x10000, 0x20000                              # NODO_CERCA: solo de cerca; NODO_TRASERO: el contorno, que no va en primera persona
TINTA = 0xff140c1a; MALLAS = 960; GROSOR = 0.013                             # el contorno: color y metros
P_MOTO, P_PILOTO, P_CASCO, P_PELO, P_DEL, P_CARA, P_RD, P_RT, P_SOMBRA = 0, 1, 2, 3, 4, 5, 8, 10, 12
KIT_META_SENTADOS = 8


def direcciones():
    k = np.arange(N_DIR) + 0.5; y = 1 - 2 * k / N_DIR; a = math.pi * (1 + 5 ** 0.5) * k; r = np.sqrt(1 - y * y)
    return np.stack([r * np.cos(a), y, r * np.sin(a)], 1)


# ------------------------------------------------------------------ el generador del usuario
def genera(fuente, light=True):
    """ejecuta bike.py (y rider.py / helmet.py) de esa carpeta; devuelve las mallas (dict con P en m, color, uv, tex, pieza, grupo, zona),
    los pivotes y el dibujo del atlas (regiones de los adhesivos)"""
    lee = lambda n: open(os.path.join(fuente, n), encoding='utf-8').read()
    src = re.sub(r'(?m)^(from boot|from PIL|from pathlib).*$', '', lee('bike.py')).split('\nif __name__')[0]
    ini, _, fin = src.partition(' # shadow and ghost'); assert fin, 'bike.py: sin la marca de la sombra'
    ini = re.sub(r'(?m)^(exec\(open\(|base=Path).*$', '', ini)
    for n in ('rider.py', 'helmet.py'):
        if os.path.exists(os.path.join(fuente, n)): ini = lee(n) + '\n' + ini
    llama = '\n zona[0]="piloto";rider()\n' + (' zona[0]="casco";helmet()\n' if os.path.exists(os.path.join(fuente, 'helmet.py')) else '')
    L = []; zona = ['moto']

    class Mallas:                                              # (lo que usa su generador de conv_stl_coche.Sal)
        def __init__(s): s.mallas = L
        def malla(s, lista, tex, P, c, uv=None, pieza=0, grupo=0, **k):
            v = np.zeros(len(P), csc.VT); P = np.asarray(P, float); v['x'], v['y'], v['z'] = P.T
            L.append(dict(lista=lista, tex=tex, v=v, color=c, uv=None if uv is None else np.asarray(uv, float), pieza=pieza, grupo=grupo, zona=zona[0]))
        def textura_rgba(s, *a, **k): return 0
    ns = dict(np=np, zona=zona, base=None, labels=lambda: None, __name__='moto', c=type('c', (), dict(Sal=Mallas)))
    exec('from math import *', ns); exec(compile(ini + llama, 'bike.py', 'exec'), ns)
    ns['labels'] = lambda: ns.update(regions=REGIONES, atlas=0)
    ns['build'](light)
    for q in L: q['P'] = np.stack([-q['v']['x'], q['v']['y'], q['v']['z']], 1)   # (el espejo en x del final de su build)
    return L, np.array(ns['pz'], np.float32)


REGIONES = {'C': (0, 0, 204, 52), 'Z': (0, 56, 210, 47), 'S': (0, 107, 166, 50), 'A': (0, 161, 157, 53), 'B': (216, 0, 100, 150),
            'F': (325, 0, 88, 88), 'star': (320, 96, 190, 84), 'tri': (419, 0, 92, 88), 'dash': (174, 183, 141, 72)}   # (las de su atlas)


def atlas():
    """los adhesivos, propios, en los sitios del atlas del usuario (512x256)"""
    from PIL import Image, ImageDraw
    import fuentes
    im = Image.new('RGBA', (512, 256)); d = ImageDraw.Draw(im); F = lambda n, h: fuentes.cargar(n, h)
    def rot(caja, txt, bg, fg, fu='DejaVuSans-Bold.ttf', borde=2):
        x, y, w, h = caja; d.rounded_rectangle((x, y, x + w - 1, y + h - 1), 5, fill=bg, outline='#19172a', width=borde)
        f = F(fu, 80); l, t, r, b = f.getbbox(txt); m = Image.new('L', (r - l, b - t)); ImageDraw.Draw(m).text((-l, -t), txt, font=f, fill=255)
        im.paste(fg, (x + 7, y + 7, x + w - 7, y + h - 7), m.resize((w - 14, h - 14), Image.LANCZOS))
    R = REGIONES
    rot(R['C'], 'BLOSTKIRA', '#fff7e2', '#b61926'); rot(R['Z'], 'ARKRETRO', '#15131e', '#fffdea')
    rot(R['S'], 'BLOSTE', '#eee9dc', '#172a50'); rot(R['A'], 'RETRO', '#fff9ec', '#213465')
    x, y, w, h = R['B']; rot(R['B'], ' ', '#171629', '#e1232a'); d.rectangle((220, 50, 311, 145), fill='#ffdc21')
    d.text((266, 27), 'BK', font=F('DejaVuSans-Bold.ttf', 40), anchor='mm', fill='#ed1721'); d.text((266, 97), '79', font=F('DejaVuSans-Bold.ttf', 62), anchor='mm', fill='#ed1721')
    d.ellipse((326, 1, 411, 86), fill='#ffe422', outline='black', width=4)
    for q in (354, 382): d.ellipse((q - 3, 22, q + 3, 34), fill='black')
    d.arc((341, 18, 396, 69), 10, 170, fill='black', width=4)
    for i in range(3): d.rectangle((322, 113 + i * 16, 508, 129 + i * 16), fill=['#f8f2de', '#a61225', '#f8f2de'][i])
    d.ellipse((374, 97, 456, 178), fill='#163a73')
    d.polygon([(415 + math.sin(i * math.pi / 5) * [36, 15][i % 2], 138 - math.cos(i * math.pi / 5) * [36, 15][i % 2]) for i in range(10)], fill='white')
    d.polygon([(420, 6), (509, 6), (465, 84)], fill='#ffda17')
    for x, y in [(442, 20), (488, 20), (465, 54)]: d.polygon([(x - 15, y - 9), (x + 15, y - 9), (x, y + 15)], fill='#194691')
    d.ellipse((453, 21, 477, 45), fill='#f1222c')
    d.rectangle((174, 183, 314, 254), fill='#0c1123'); d.text((245, 213), '000', font=F('DejaVuSans-Bold.ttf', 43), anchor='mm', fill='#ff3821')
    for i in range(16): d.rectangle((181 + i * 8, 239, 186 + i * 8, 245), fill='#15ecfa' if i < 9 else '#ff5037')
    rot((322, 195, 120, 48), 'BLOST', '#ffe2d0', '#241327')     # el casco: la barbilla y, detras, el sello
    d.ellipse((448, 189, 510, 252), fill='#ffd2bc', outline='#241327', width=3); d.ellipse((454, 195, 504, 246), outline='#241327', width=2)
    d.text((479, 221), 'BK', font=F('DejaVuSans-Bold.ttf', 25), anchor='mm', fill='#331730')
    return np.asarray(im, np.uint8)


# ------------------------------------------------------------------ volumenes: orientacion, contorno y clases
def triangulos(L):
    """los triangulos (sin los degenerados) de las tiras: puntos (n, 3, 3) y (malla, posicion del ultimo vertice)"""
    T = []; D = []
    for k, q in enumerate(L):
        P = q['P']
        for i in range(2, len(P)):
            a, b, c = P[i - 2], P[i - 1], P[i]
            if np.linalg.norm(np.cross(b - a, c - a)) > 1e-9: T.append((a, b, c)); D.append((k, i))
    return np.array(T), D


def orienta(T):
    """componentes conexas (vertices soldados a 0,05 mm) con las caras hacia fuera. Devuelve V, F orientadas, componente de cada cara y,
    por componente, (cerrada, tamano)"""
    q = np.round(T.reshape(-1, 3) / 5e-5).astype(np.int64); _, pri, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    V = T.reshape(-1, 3)[pri]; F = inv.reshape(-1, 3).copy(); n = len(F); ar = {}
    for f, t in enumerate(F):
        for k in range(3): ar.setdefault(tuple(sorted((int(t[k]), int(t[(k + 1) % 3])))), []).append(f)
    comp = np.full(n, -1); inf = []
    def tiene(f, a, b): t = [int(x) for x in F[f]]; return (a, b) in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))
    for s in range(n):
        if comp[s] >= 0: continue
        c = len(inf); comp[s] = c; pila = [s]; fs = [s]
        while pila:
            f = pila.pop(); t = [int(x) for x in F[f]]
            for k in range(3):
                a, b = t[k], t[(k + 1) % 3]
                for g in ar[(min(a, b), max(a, b))]:
                    if comp[g] < 0:
                        comp[g] = c; pila.append(g); fs.append(g)
                        if tiene(g, a, b): F[g] = F[g][::-1]
        P = V[F[fs]]; ce = P.reshape(-1, 3).mean(0); Q = P - ce
        if np.einsum('ij,ij->i', Q[:, 0], np.cross(Q[:, 1], Q[:, 2])).sum() < 0: F[fs] = F[fs][:, ::-1]
        ed = {}
        for f in fs:
            for k in range(3): e = tuple(sorted((int(F[f][k]), int(F[f][(k + 1) % 3])))); ed[e] = ed.get(e, 0) + 1
        lib = sum(1 for v in ed.values() if v == 1) / len(ed); tam = np.sort(P.reshape(-1, 3).max(0) - P.reshape(-1, 3).min(0))
        inf.append((lib, tam, len(fs)))
    return V, F, comp, inf


def solido(i):
    """un volumen con luz y contorno (no una linea, un adhesivo ni un detalle pequeno)"""
    lib, tam, n = i; return lib < 0.16 and tam[0] > 0.030 and tam[1] > 0.045 and n >= 12


def aligera(V, F):
    """el volumen con menos caras para su contorno (sm.simplifica guarda el sentido): de mas de 60 triangulos, algo menos de la mitad"""
    us, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3); V = V[us]
    if len(F) <= 60: return V, F
    W, G, _ = sm.simplifica(V, F, np.zeros(len(F), int), max(40, int(len(F) * .34)), plano_x=False); return np.asarray(W, float), np.asarray(G, int).reshape(-1, 3)


def contorno(V, F, grosor=GROSOR):
    """el casco invertido de un volumen orientado: cada vertice, fuera por la media de sus normales; en tiras que guardan el sentido"""
    us, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3); V = V[us]
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    M = np.zeros_like(V)
    for k in range(3):
        a = V[F[:, (k + 1) % 3]] - V[F[:, k]]; b = V[F[:, (k + 2) % 3]] - V[F[:, k]]
        w = np.arccos(np.clip((a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12), -1, 1)); np.add.at(M, F[:, k], N * w[:, None])
    V = V + M / np.maximum(np.linalg.norm(M, axis=1), 1e-9)[:, None] * grosor
    fu = {}
    for t in F:
        t = [int(x) for x in t]
        for k in range(3): fu[(t[k], t[(k + 1) % 3])] = t[(k + 2) % 3]
    vis = set(); S = []
    def cara(a, b): o = fu.get((a, b)); return None if o is None or frozenset((a, b, o)) in vis else o
    for t in F:
        t = [int(x) for x in t]
        if frozenset(t) in vis: continue
        mejor = None
        for k in range(3):
            s = [t[k], t[(k + 1) % 3], t[(k + 2) % 3]]; hechas = {frozenset(s)}
            while len(s) < 200:
                a, b = (s[-2], s[-1]) if len(s) % 2 == 0 else (s[-1], s[-2]); o = fu.get((a, b))   # (el sentido alterna en la tira)
                if o is None or frozenset((a, b, o)) in vis or frozenset((a, b, o)) in hechas: break
                hechas.add(frozenset((a, b, o))); s.append(o)
            if mejor is None or len(s) > len(mejor[0]): mejor = (s, hechas)
        vis |= mejor[1]; S.append(V[mejor[0]])
    return S


def junta(L, quita, tope=250):
    """hasta `quita` tiras de la misma pieza, grupo, textura y lista detras de otra (dos vertices repetidos; en el contorno tres si hace
    falta, para guardar el sentido): cada una cuesta esos vertices, asi que solo las que hagan falta, las mas cortas primero"""
    sal = []; ab = {}; cortas = {id(q) for q in sorted((q for q in L if q['lista'] < 2), key=lambda q: len(q['P']))[:2 * quita]}
    for q in L:
        k = (q['lista'], q['tex'], q['nodo'], q['grupo']); a = ab.get(k); n = len(q['P'])
        if quita > 0 and id(q) in cortas and a is not None and len(a['P']) + n + 3 <= tope:
            x = 1 + (len(a['P']) % 2 if a['cls'][0] == C_TINTA else 0); quita -= 1
            for c in ('P', 'col', 'cls', 'uv', 'w', 'pose', 'pier'): a[c] = np.concatenate([a[c]] + [a[c][-1:]] * x + [q[c][:1], q[c]])
        else:
            q = dict(q); sal.append(q)
            if id(q) not in cortas: ab[k] = q
    return sal


def reteje(L, tex, tope=250):
    """las tiras opacas de cada pieza, tejidas otra vez con los triangulos de todas: el color y la luz van por triangulo (sombreado plano: los
    del ultimo vertice), asi que una tira puede cruzar colores. Los mismos triangulos con menos vertices"""
    sal = []; g = {}
    for q in L:
        if q['tex'] == tex: g.setdefault((q['nodo'], q['grupo']), []).append(q)
        else: sal.append(q)
    for (nodo, grupo), Q in g.items():
        ids = {}; dat = []; T = []; at = []; ar = {}
        for q in Q:
            k = []
            for i in range(len(q['P'])):
                c = tuple(np.round(q['P'][i] / 5e-5).astype(int).tolist()) + tuple(q['w'][i].tolist())
                if c not in ids: ids[c] = len(dat); dat.append((q['P'][i], q['w'][i], q['pose'][i], q['pier'][i]))
                k.append(ids[c])
            for i in range(2, len(k)):
                if len({k[i - 2], k[i - 1], k[i]}) == 3 and np.linalg.norm(np.cross(q['P'][i - 1] - q['P'][i - 2], q['P'][i] - q['P'][i - 2])) > 1e-9:
                    T.append((k[i - 2], k[i - 1], k[i])); at.append((q['col'][i], q['cls'][i]))
        for f, t in enumerate(T):
            for a in range(3): ar.setdefault(frozenset((t[a], t[(a + 1) % 3])), []).append(f)
        libre = set(range(len(T)))
        def vecinos(f): t = T[f]; return sum(1 for a in range(3) for h in ar[frozenset((t[a], t[(a + 1) % 3]))] if h != f and h in libre)
        def sigue(a, b, fuera):
            m = [h for h in ar.get(frozenset((a, b)), ()) if h in libre and h not in fuera]
            return min(m, key=lambda h: (vecinos(h), h)) if m else None
        import heapq
        cola = [(vecinos(f), f) for f in range(len(T))]; heapq.heapify(cola)
        while cola:
            n, f = heapq.heappop(cola)
            if f not in libre: continue
            if (m := vecinos(f)) != n: heapq.heappush(cola, (m, f)); continue
            mejor = None
            for r in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
                v = [T[f][j] for j in r]; fs = [f]; ya = {f}
                for lado in (1, 0):
                    while len(v) < tope:
                        a, b = (v[-2], v[-1]) if lado else (v[1], v[0]); h = sigue(a, b, ya)
                        if h is None: break
                        o = next(x for x in T[h] if x != a and x != b); ya.add(h)
                        if lado: v.append(o); fs.append(h)
                        else: v.insert(0, o); fs.insert(0, h)
                if mejor is None or len(v) > len(mejor[0]): mejor = (v, fs)
            v, fs = mejor; libre -= set(fs); c = [at[fs[0]]] * 2 + [at[h] for h in fs]
            sal.append(dict(lista=0, tex=tex, nodo=nodo, grupo=grupo, P=np.array([dat[x][0] for x in v]), uv=np.zeros((len(v), 2)), w=np.array([dat[x][1] for x in v], np.uint8),
                            pose=np.array([dat[x][2] for x in v], np.int8), pier=np.array([dat[x][3] for x in v], np.int8), col=np.array([x[0] for x in c], np.uint8), cls=np.array([x[1] for x in c], np.uint8)))
    return sal


# ------------------------------------------------------------------ el fichero
def pesos(P):
    """(torso, rodilla) 0..255 de los vertices del piloto: el torso se mueve de la cintura a los hombros, y las manos no se sueltan"""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; s = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    t = s(0.48, 0.86, y) * s(-0.07, 0.17, z); r = s(0.30, 0.42, y) * (1 - s(0.50, 0.60, y)) * (1 - s(-0.20, 0.0, z)) * s(0.05, 0.16, x)
    return np.stack([np.round(t * 255), np.round(r * 255)], 1).astype(np.uint8)


def velocimetro(n=128):
    """la esfera del HUD (conv_bloste.velocimetro, dibujo propio) en azul neon"""
    import conv_bloste as cb
    a = cb.velocimetro(n).astype(float); r, v, b = a[..., 0].copy(), a[..., 1].copy(), a[..., 2].copy()
    rojo = np.clip((r - (v + b) / 2) / 160.0, 0, 1); luz = np.maximum(r, np.maximum(v, b))
    for k, c in enumerate((0.10, 0.72, 1.0)): a[..., k] = a[..., k] * (1 - rojo) + luz * c * rojo
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


def rotulo():
    """el aviso del HUD: TURBO, de blanco a azul neon"""
    import conv_bloste as cb
    a = cb.rotulo_ariete(texto='TURBO').astype(float); s = np.clip((a[..., 0] - a[..., 1]) / 223.0, 0, 1)
    r = a[..., 0].copy(); a[..., 0] = r * (1 - s); a[..., 1] = a[..., 1] + s * 185; a[..., 2] = a[..., 2] * (1 - s) + r * s
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ la pose de la entrada en meta
# la del render del autor (su paquete Kaneda_Meta_R1: Fuente/pose.py, rider.py): sus giros del torso y de la cabeza y sus articulaciones, tal
# cual (en m y con la x cambiada de signo, como en el juego). Se le ponen al piloto de carrera, que asi pasa de una pose a la otra sin cambiar
# de modelo. En demo/main.c: MOTO_META_TUMBA y MOTO_META_CAB (lo que da cabeza_meta)
POSE_MAX = 0.8                                                  # m que vale un 127 de la pose
TUMBA_META = 0.4538                                             # rad (26 grados): la moto, tumbada hacia el lado de la bota (la izquierda)
PIVOTE_CABEZA = np.array([0, .925, .20])
CADERA_A, CADERA_B = np.array([0, .459, .150]), np.array([0, .448, .148])   # (el torso gira en ella)


def _rot(eje, g):
    """el giro del autor (en grados) en columnas y con la x del juego"""
    k = 'xyz'.index(eje); a, b = (k + 1) % 3, (k + 2) % 3; R = np.eye(3); t = np.radians(g); R[a, a] = R[b, b] = np.cos(t); R[a, b] = -np.sin(t); R[b, a] = np.sin(t)
    E = np.diag([-1., 1, 1]); return E @ R @ E


PECHO = _rot('z', 9) @ _rot('y', -22) @ _rot('x', -32)


def _cuerpo(q): return CADERA_B + (PECHO @ (np.asarray(q, float) - CADERA_A).T).T


def cabeza_meta():
    """(donde queda el pivote de la cabeza, su giro)"""
    R = _rot('z', 33) @ _rot('y', -74)
    return R @ (PIVOTE_CABEZA - [0, 1.013, .236]) + _cuerpo([0, .900, .182]) + [-.042, .104, -.055], R


def _sin_recostar(P):
    """los vertices antes de que su rider.py recueste los hombros (la pose del render parte de ahi)"""
    Q = P.copy()
    for _ in range(12):
        l = np.clip((Q[:, 1] - .441) / .404, 0, 1) * np.clip((Q[:, 2] + .065) / .180, 0, 1); l = np.where(Q[:, 1] > .922, 1.0, l)
        Q = P - l[:, None] * [0, -.026, .075]
    return Q


def _giro(a, b):
    """la rotacion mas corta de la direccion a a la b"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + X + X @ X / max(1 + a @ b, 1e-6)


def _marco(d, arriba):
    """una base con el primer eje en d y el segundo lo mas cerca de `arriba`"""
    d = d / np.linalg.norm(d); u = np.asarray(arriba, float); u = u - (u @ d) * d; u = u / np.linalg.norm(u); return np.stack([d, u, np.cross(d, u)], 1)


def a_la_moto(q, g=TUMBA_META):
    """del mundo (y = 0, la calzada) a la moto tumbada, como moto_cuerpo de demo/main.c"""
    c, s, t = np.cos(g), np.sin(g), g / .7854; x, y, z = q; y -= .09 * t * t; return np.array([x * c + y * s, -x * s + y * c, z])


def esqueleto():
    """los huesos: [(a, b, radio, lado, giro, a', b')] de la pose de carrera a la de la meta. El torso (None) no gira: va con _cuerpo"""
    v = lambda *x: np.array(x, float); H = [(v(0, .30, .13), v(0, .47, .145), .13, 0, np.eye(3), v(0, .30, .13), v(0, .47, .145)),
                                            (v(0, .56, .16), v(0, .88, .25), .15, 0, None, None, None)]
    def hueso(a, b, r, l, a1, b1, G=None): H.append((a, b, r, l, _giro(b - a, b1 - a1) if G is None else G, a1, b1))
    for l in (-1, 1):
        ho, co, mu, ma = v(l * .185, .815, .262), v(l * .247, .728, .09), v(l * .278, .716, -.08), v(l * .285, .715, -.17)
        h1 = _cuerpo(v(l * .171, .834, .181)); c1 = v(-.321, .684, .126) if l < 0 else v(.320, .769, .032)
        hueso(ho, co, .08, l, h1, c1); hueso(co, mu, .06, l, c1, mu); hueso(mu, ma, .06, l, mu, ma)
        ca, ro, to, pu = v(l * .09, .425, .10), v(l * .165, .50, -.20), v(l * .232, .215, -.385), v(l * .246, .275, -.565)
        if l < 0:
            A, B, C, D = (a_la_moto(q) for q in ((-.125, .317, .130), (-.471, .258, -.087), (-.855, .082, -.164), (-.990, .052, -.285)))
            hueso(ca, ro, .09, l, A, B); hueso(ro, to, .075, l, B, C)
            suelo = a_la_moto((0, 1, 0)) - a_la_moto((0, 0, 0)); hueso(to, pu, .05, l, C, D, _marco(D - C, suelo) @ _marco(pu - to, (0, 1, .3)).T)
        else: hueso(ca, ro, .09, l, ca, ro); hueso(ro, to, .075, l, ro, to); hueso(to, pu, .05, l, to, pu)
    return H


def _mueve(P, huesos, tope):
    """cuanto se mueve cada vertice con los huesos que tiene cerca (la suma pesada de sus movimientos). En i8, 127 = tope"""
    Q = np.zeros_like(P); W = np.zeros(len(P))
    for a, b, r, l, G, a1, b1 in huesos:
        u = b - a; L = np.linalg.norm(u); k = (P - a) @ u / (L * L); q = np.clip(k, 0, 1); d = np.maximum(np.linalg.norm(P - a - q[:, None] * u, axis=1) - r, 0)
        w = np.exp(-(d / .022) ** 2) + 1e-9 / (1e-3 + d)
        if l: w = w * np.clip((l * P[:, 0] + .02) / .05, 1e-9, 1)
        if G is None: lo = _cuerpo(_sin_recostar(P))
        else: L1 = np.linalg.norm(b1 - a1); lo = a1 + (G @ (P - a).T).T + (q * (L1 - L))[:, None] * (b1 - a1) / L1   # (el hueso estirado, sin engordar)
        Q += w[:, None] * lo; W += w
    D = Q / W[:, None] - P; assert np.abs(D).max() < tope, 'pose: %.2f m' % np.abs(D).max()
    return np.clip(np.round(D / tope * 127), -127, 127).astype(np.int8)


def pose_meta(P):
    """la pose de la entrada en meta (127 = POSE_MAX)"""
    return _mueve(P, esqueleto(), POSE_MAX)


# (Rev 2.15.80, pedido del usuario) la pierna fuera en los derrapes grandes, la del lado de la curva: la rodilla doblada y abierta, la espinilla
# cayendo hacia el asfalto y la bota plana en el, al lado de la moto. PIERNA_FUERA, en el mundo con la moto tumbada TUMBA_PIERNA (la izquierda,
# en positivo). En demo/main.c: MOTO_PIE_* (el tobillo recogido y fuera, en la moto)
PIERNA_MAX = 0.6                                                # m que vale un 127
TUMBA_PIERNA = 0.5236                                           # rad (30 grados)
PIERNA = ((.09, .425, .10), (.165, .50, -.20), (.232, .215, -.385), (.246, .275, -.565))
PIERNA_FUERA = ((.565, .390, -.070), (.755, .095, -.150), (.830, .085, -.315))


def pierna_fuera():
    """(cadera, rodilla, tobillo y punta de la pierna izquierda fuera, y la vertical del mundo), en la moto"""
    f = lambda q: a_la_moto((-q[0], q[1], q[2]), TUMBA_PIERNA)
    return [np.array(PIERNA[0]) * [-1, 1, 1]] + [f(q) for q in PIERNA_FUERA] + [f((0, 1, 0)) - f((0, 0, 0))]


def pose_pierna(P):
    """cuanto se mueve cada vertice del piloto al sacar la pierna de su lado (127 = PIERNA_MAX): el torso, los brazos y la cadera, quietos"""
    H = [h for h in esqueleto() if h[3] == 0 or h[0][1] > .6]; H = [(a, b, r, l, np.eye(3), a, b) for a, b, r, l, *_ in H]
    for l in (-1, 1):
        A = [np.array(q, float) * [l, 1, 1] for q in PIERNA]; *B, y = (q * [-l, 1, 1] for q in pierna_fuera())
        for k, r in enumerate((.09, .075, .05)):
            a, b = A[k + 1] - A[k], B[k + 1] - B[k]; H.append((A[k], A[k + 1], r, l, _giro(a, b) if k < 2 else _marco(b, y) @ _marco(a, (0, 1, .3)).T, B[k], B[k + 1]))
    return _mueve(P, H, PIERNA_MAX)


def construye(con, sin, dice=print):
    L, pz = genera(con); L2, _ = genera(sin); piloto2 = [q for q in L2 if q['zona'] == 'piloto']
    base = {round(float(x), 5) for q in L if q['zona'] == 'piloto' for x in q['P'].sum(1)}
    pelo = [q for q in piloto2 if q['color'] in (0xff0f1020, 0xff17152a, 0xff211c34, 0xff33304a, 0xff494566, 0xff111222, 0xff545069, 0xff171222)
            and q['P'][:, 1].mean() > 0.95 and not all(round(float(x), 5) in base for x in q['P'].sum(1))]
    assert 12 < len(pelo) < 60, 'pelo: %d mallas' % len(pelo)
    L += [dict(q, zona='pelo') for q in pelo]
    for q in L:                                                 # las piezas
        P = q['P']; z = q['zona']
        if z == 'piloto': q['pieza'] = P_CARA if P[:, 1].min() > 0.90 and P[:, 1].max() > 0.955 and q['color'] not in (0xff81162a,) and np.abs(P[:, 0]).max() < 0.115 else P_PILOTO
        elif z in ('casco', 'pelo'): q['pieza'] = P_CASCO if z == 'casco' else P_PELO
        elif q['pieza'] == 0 and q['lista'] < 2:                # carenado fijo de la rueda de delante: gira con la direccion
            d = np.hypot(P[:, 1] - 0.315, P[:, 2] + 0.945).max(); a = np.abs(P[:, 0])
            if d < 0.215 and a.min() > 0.09 and a.max() < 0.172: q['pieza'] = P_DEL
    pz[5:8] = 0; off = np.zeros((16, 3)); off[P_RD] = pz[P_RD, :3]; off[P_RT] = pz[P_RT, :3]; off[P_DEL] = pz[P_DEL, :3]
    for q in L:
        if q['pieza'] == P_DEL: q['P'] = q['P'] - off[P_DEL]
        q['mundo'] = q['P'] + off[q['pieza']]
    # luz: la clase de cada triangulo (la del ultimo vertice: sombreado plano) y el contorno
    DIR = direcciones(); op = [q for q in L if q['lista'] == 0]; paleta = []; idx = {}; tintas = []; ns = 0
    for q in op:
        q['col'] = np.full(len(q['P']), idx.setdefault(q['color'], len(idx)), np.uint8); q['cls'] = np.full(len(q['P']), C_FIJO, np.uint8); q['solido'] = False
    for pieza in sorted({q['pieza'] for q in op}):
        S = [q for q in op if q['pieza'] == pieza]; T, D = triangulos(S); V, F, comp, inf = orienta(T)
        rueda = pieza in (P_RD, P_RT)
        for c, i in enumerate(inf):
            if not solido(i): continue
            fs = np.flatnonzero(comp == c); ns += 1
            N = np.cross(V[F[fs, 1]] - V[F[fs, 0]], V[F[fs, 2]] - V[F[fs, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
            cl = (N @ DIR.T).argmax(1)
            for f, k in zip(fs, cl): m, i_ = D[f]; S[m]['solido'] = True; S[m]['cls'][i_] = C_FIJO if rueda else k
            if inf[c][1][2] < 0.15 or inf[c][1][0] < 0.05: continue   # (los detalles, sin contorno propio)
            for s in contorno(*aligera(V, F[fs])):
                tintas.append(dict(lista=0, P=s, pieza=pieza, grupo=0, col=np.full(len(s), 0), cls=np.full(len(s), C_TINTA, np.uint8)))
    # las ruedas, encendidas en el turbo: la goma algo, el aro del flanco del todo
    for q in op:
        if q['pieza'] in (P_RD, P_RT):
            r = np.hypot(q['P'][:, 1], q['P'][:, 2]); q['cls'][:] = C_NEON if 0.19 < r.min() and r.max() < 0.235 or q['color'] == 0xff48435a else C_NEON2
        elif q['pieza'] in (P_MOTO, P_DEL) and q['color'] == 0xffb9c9d4 and min(np.hypot(q['mundo'][:, 1] - .315, q['mundo'][:, 2] - s * .945).max() for s in (-1, 1)) < 0.21: q['cls'][:] = C_NEON
    idx.setdefault(TINTA, len(idx)); ti = idx[TINTA]; assert len(idx) < 250
    for q in tintas: q['col'][:] = ti; q['col'] = q['col'].astype(np.uint8)
    for q in L:
        if q['lista'] != 0: q['col'] = np.zeros(len(q['P']), np.uint8); q['cls'] = np.full(len(q['P']), C_BLANCO if q['lista'] == 1 else C_NADA, np.uint8)
    Sa = csc.Sal(); blanco = np.full((8, 8, 4), 255, np.uint8)
    t_cel = Sa.textura_rgba('cel', blanco, 0, 0, F_PLANO); t_tin = Sa.textura_rgba('tinta', blanco, 0, 0, F_REVES)
    at = atlas(); dv = vq.codifica(at, 0); t_lab = Sa.textura('adhesivos', 512, 256, 0x100 | 255 << 16, 1, dv[0])
    A, B = np.mgrid[-1:1:64j, -1:1:64j]; so = np.zeros((64, 64, 4), np.uint8); k = np.clip((1 - B ** 2 - np.abs(A) ** 3) / .9, 0, 1); so[:, :, 3] = 158 * k * k * (3 - 2 * k); t_som = Sa.textura_rgba('sombra', so, 2, 2)
    t_vel = Sa.textura_rgba('velocimetro', velocimetro(), 2, 2); t_rot = Sa.textura_rgba('turbo', rotulo(), 2, 2); assert t_rot == t_vel + 1
    TODO = []
    for q in L + tintas:
        n = len(q['P']); tin = q['cls'][0] == C_TINTA; fino = q['lista'] == 0 and not tin and not q['solido'] and q['pieza'] in (P_MOTO, P_PILOTO, P_CARA)
        q['tex'] = t_tin if tin else t_lab if q['lista'] == 1 else t_cel if q['lista'] == 0 else -1
        if q.get('uv') is None: q['uv'] = np.zeros((n, 2))
        q['w'] = pesos(q['P']) if q['pieza'] == P_PILOTO else np.zeros((n, 2), np.uint8)
        q['pose'] = pose_meta(q['P']) if q['pieza'] == P_PILOTO else np.zeros((n, 3), np.int8)
        q['pier'] = pose_pierna(q['P']) if q['pieza'] == P_PILOTO else np.zeros((n, 3), np.int8)
        tam = np.linalg.norm(q['P'].max(0) - q['P'].min(0))
        q['nodo'] = q['pieza'] << 8 | (F_TINTA if tin else 0) | (CERCA if (q['pieza'] == P_CARA and not tin) or (fino and tam < 0.20 and not q['grupo'] and q['pieza'] != P_PILOTO) else 0)
        TODO.append({k: q[k] for k in ('lista', 'tex', 'nodo', 'grupo', 'P', 'uv', 'col', 'cls', 'w', 'pose', 'pier', 'color') if k in q})
    TODO = reteje(TODO, t_cel); J = junta(TODO, len(TODO) - MALLAS)
    cols = np.zeros(len(idx), np.uint32)
    for c, k in idx.items(): cols[k] = c
    for q in J:
        c = cols[q['col']] if q['lista'] == 0 else q.get('color', 0xffffffff); Sa.malla(q['lista'], q['tex'], q['P'], c, q['uv'], pieza=0, grupo=q['grupo'])
        Sa.mallas[-1].update(nodo=q['nodo'], q=q)
    Sa.malla(2, t_som, [(-.36, 0, -1.30), (.36, 0, -1.30), (-.36, 0, 1.30), (.36, 0, 1.30)], 0xffffffff, [(0, 0), (1, 0), (0, 1), (1, 1)], pieza=P_SOMBRA)
    Sa.mallas[-1]['q'] = dict(cls=np.full(4, C_NADA, np.uint8), col=np.zeros(4, np.uint8), w=np.zeros((4, 2), np.uint8), pose=np.zeros((4, 3), np.int8), pier=np.zeros((4, 3), np.int8))
    M = sorted(Sa.mallas, key=lambda m: (m['lista'], m['tex'], m['orden'])); cat = lambda k: np.concatenate([m['q'][k] for m in M])
    w = cat('w'); ps = cat('pose'); vi = np.flatnonzero(w.any(1) | ps.any(1)); vw = b''.join(struct.pack('<HBB4b', int(i), *w[i].tolist(), *ps[i].tolist(), 0) for i in vi)
    col, cls = cat('col'), cat('cls'); o = np.argsort(cls, kind='stable'); ini = np.searchsorted(cls[o], np.arange(257)).astype('<u2'); assert len(cls) < 65536
    x = ini.tobytes() + o.astype('<u2').tobytes() + col[o].astype('u1').tobytes(); x += b'\0' * (-len(x) % 4)   # los vertices, ordenados por clase
    cel = struct.pack('<4sI4I', b'CEL1', 0, len(cols), N_DIR, len(col), len(vi)) + cols.astype('<u4').tobytes() + direcciones().astype('<f4').tobytes() + vw + x
    pi = cat('pier'); pv = np.flatnonzero((np.abs(pi) > 1).any(1))   # (Rev 2.15.80) detras, las piernas: cuantos vertices y, de cada uno, u16 y 3 i8 de lo que se mueve, y 0
    cel += struct.pack('<I', len(pv)) + b''.join(struct.pack('<H4b', int(i), *pi[i].tolist(), 0) for i in pv); cel += b'\0' * (-len(cel) % 4)
    cel = cel[:4] + struct.pack('<I', len(cel) // 4) + cel[8:]; dice('CEL1: %d vertices del piloto, %d de las piernas' % (len(vi), len(pv)))
    # sombra, fantasma y pivotes, como su build
    P = np.unique(np.round(np.vstack([q['mundo'] for q in op if q['pieza'] not in (P_RD, P_RT, P_PELO)]) / .04) * .04, axis=0)
    vo = csc.volumenes(P, [(0, .315, z, .315, .104) for z in (-.945, .945)], 5); sv = conv_coche.bloque_svl(vo); gh = conv_coche.fantasma(vo)[0]
    ani = struct.pack('<4sII6f', b'ANI1', 69, 12, .315, 0, 0, 0, 0, 0) + pz.astype('<f4').tobytes()
    b, info = Sa.bytes([[0xffec1828] * 8], sv, ani, gh + cel, csc.KIT_OCULTA | KIT_META_SENTADOS, cola=dict(alfa=.5, rotulo=t_vel, animacion=None, alto=1.18))
    ct = {}
    for m in M: k = ('tinta' if m['tex'] == t_tin else 'pieza %d' % (m['nodo'] >> 8 & 255)) + (' cerca' if m['nodo'] & CERCA else ''); ct[k] = ct.get(k, 0) + len(m['v'])
    dice('BlostKira Bike: %d mallas, %d vertices, %d volumenes, %d colores, %d KB de texturas; %s' % (info['mallas'], info['vertices'], ns, len(cols), info['tex'] >> 10, ct))
    return b, info, at


def main():
    ap = argparse.ArgumentParser(description='BlostKira Bike a COCHEnn.DAT'); ap.add_argument('con'); ap.add_argument('sin'); ap.add_argument('salida')
    ap.add_argument('--ficha', type=int, default=8); ap.add_argument('--atlas-png'); a = ap.parse_args()
    b, info, at = construye(a.con, a.sin)
    if a.atlas_png: from PIL import Image; Image.fromarray(at).save(a.atlas_png)
    os.makedirs(a.salida, exist_ok=True); r = os.path.join(a.salida, 'COCHE%02d.DAT' % a.ficha)
    if os.path.islink(r): os.unlink(r)
    with open(r, 'wb') as f: f.write(b)
    print('%s: %d bytes' % (r, len(b)))


if __name__ == '__main__':
    main()
