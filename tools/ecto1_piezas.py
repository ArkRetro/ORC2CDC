"""Las piezas del kit del Ecto-1 (191 STL de impresion ya montados, material del usuario: no van al repositorio) y lo
comun de tools/conv_ecto1.py: ejes y escala, tabla de piezas con su material y su peso en el presupuesto, lectura,
vaciado de lo que no se ve desde fuera, reduccion POR PIEZA (colapso de aristas con los bordes sujetos) y normales
suavizadas (arista de 45 grados) transferidas de la malla original.

Ejes del kit: x ancho (la derecha del coche en +x), y largo (el morro en +y), z alto, en "milimetros" de un modelo a
escala. Ejes del juego: x a la derecha, y arriba, z hacia atras (el morro en -z), metros. Es un giro (sin espejo).
"""
import os
import struct
import numpy as np
import stl_malla as sm

CX = 9853.924               # plano de simetria del kit (el centro de botback, topback, hood, rearbumper...)
SUELO = 118.9               # lo mas bajo de la rueda
RADIO_RUEDA = 25.3          # (unidades del kit)
EJE_DELANTE, EJE_DETRAS = 913.735, 621.8    # y de los ejes en el kit (la rueda del kit; detras, por el tornillo de su rueda y el faldon)
# Escala: el ancho de la carroceria del kit (aletas delanteras, 154,8) a los 2,03 m del Cadillac de 1959 (chasis
# comercial Miller-Meteor): 0,0131 m por unidad. Largo 6,29 m, batalla 3,82, ruedas de 0,66 m.
ESCALA = 0.0131
Z_EJES = 0.184              # z (juego) del punto medio entre ejes: el de la ficha que se sustituye (512 BB)
YC = (EJE_DELANTE + EJE_DETRAS) / 2 + Z_EJES / ESCALA

# Piezas fuera de sitio (otras coordenadas, tumbadas para imprimir o repetidas) que se descartan
FUERA = ('hoodsidetrim', 'logo', 'nameplate', 'nameplate1', 'nameplate2', 'dash1', 'dash3', 'hinge', 'untitled-67cee183', 'hdlx2',
         'sadasd', 'frontdoor', 'topfrontv1', 'ecto1', 'leftcable2', 'np', 'sign')
# La puerta central derecha viene 114,2 unidades por debajo de su hueco (misma x, misma y): se sube a su sitio. Su
# piel exterior ocupa lo mismo que el espejo de la izquierda (x 9910,5-9933,8, z 138-228): se comprueba al convertir.
PUERTA_DER = ('middoorright', (0.0, 0.0, 114.2))


def a_juego(T):
    """(n, 3, 3) del kit -> ejes del juego en metros"""
    T = np.asarray(T, float)
    return np.stack(((T[..., 0] - CX) * ESCALA, (T[..., 2] - SUELO) * ESCALA, -(T[..., 1] - YC) * ESCALA), -1)


def lee(carpeta, nombre):
    """los triangulos de una pieza en los ejes del juego (los aparatos de ASIENTA, ya apoyados)"""
    T = sm.lee_stl(os.path.join(str(carpeta), nombre + '.stl'))
    if nombre == PUERTA_DER[0]:
        T = T + PUERTA_DER[1]
    T = a_juego(T)
    if nombre in ASIENTA:
        T[..., 1] -= ASIENTA[nombre]
    return T


def nombres(carpeta):
    return sorted(f[:-4] for f in os.listdir(str(carpeta)) if f.lower().endswith('.stl'))


def huella(carpeta):
    """SHA-256 de los STL (nombre y contenido, en orden): la tabla de piezas es de este kit"""
    import hashlib
    h = hashlib.sha256()
    for n in nombres(carpeta):
        with open(os.path.join(str(carpeta), n + '.stl'), 'rb') as f:
            h.update(n.encode()); h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def solido(T):
    """(V, F) soldado; si el volumen con signo es negativo (la pieza viene del reves), se le da la vuelta"""
    V, F = sm.suelda(T)
    c = V.mean(0)
    vol = np.einsum('ij,ij->i', V[F[:, 0]] - c, np.cross(V[F[:, 1]] - c, V[F[:, 2]] - c)).sum()
    if vol < 0:
        F = np.ascontiguousarray(F[:, ::-1])
    return V, F


def espejo_x(V, F):
    return V * [-1.0, 1.0, 1.0], np.ascontiguousarray(F[:, ::-1])


def componentes(V, F):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g = coo_matrix((np.ones(F.size, bool), (F.ravel(), F[:, [1, 2, 0]].ravel())), shape=(len(V), len(V)))
    n, lab = connected_components(g, directed=False)
    return [sm.compacta(V, F[lab[F[:, 0]] == k]) for k in range(n)]


def muestras(V, F, paso=0.012):
    """puntos sobre la malla (una reticula baricentrica por cara, de paso ~`paso` m; sin azar) con la normal y el area
    que representa cada uno: para transferir normales de la malla original a la reducida"""
    N, A = sm.normales_cara(V, F)
    lado = np.sqrt(np.maximum(A, 1e-12) * 2.0)
    k = np.clip(np.ceil(lado / paso).astype(int), 1, 24)
    P, Nn, W = [], [], []
    for kk in np.unique(k):
        sel = np.flatnonzero(k == kk)
        u, w = np.meshgrid(np.arange(kk) + 1 / 3.0, np.arange(kk) + 1 / 3.0)
        ok = u + w < kk
        u, w = u[ok] / kk, w[ok] / kk
        a, b, c = V[F[sel, 0]], V[F[sel, 1]], V[F[sel, 2]]
        Q = a[:, None] + (b - a)[:, None] * u[None, :, None] + (c - a)[:, None] * w[None, :, None]
        P.append(Q.reshape(-1, 3)); Nn.append(np.repeat(N[sel], len(u), axis=0)); W.append(np.repeat(A[sel] / len(u), len(u)))
    return np.concatenate(P), np.concatenate(Nn), np.concatenate(W)


def normales_transferidas(P, N0, origen, radio=0.03, angulo=45.0):
    """las normales N0 (las de la malla reducida, ya partidas por aristas de `angulo` grados) sustituidas por la media
    por area de las de la malla original (origen = muestras()) a menos de `radio` y a menos de `angulo` de N0"""
    from scipy.spatial import cKDTree
    Po, No, Wo = origen
    arbol = cKDTree(Po)
    cu = np.cos(np.radians(angulo))
    N = N0.copy()
    for k, vec in enumerate(arbol.query_ball_point(P, radio)):
        if not vec:
            continue
        vec = np.asarray(vec)
        d = No[vec] @ N0[k]
        ok = d >= cu
        if ok.any():
            dist = np.linalg.norm(Po[vec[ok]] - P[k], axis=1)
            n = (No[vec[ok]] * (Wo[vec[ok]] * np.clip(1 - dist / radio, .05, 1))[:, None]).sum(0)
            l = np.linalg.norm(n)
            if l > 1e-9:
                N[k] = n / l
    return N


def reduce(V, F, objetivo, plano_x=False, giro=0.2):
    """colapso de aristas (stl_malla.simplifica: bordes abiertos sujetos) hasta `objetivo` triangulos. giro: coseno
    minimo entre la normal de una cara antes y despues de un colapso (0,2: hasta 78 grados; la pintura, 0,75)"""
    if len(F) <= objetivo:
        return V, F
    V, F, _ = sm.simplifica(V, F, np.zeros(len(F), int), int(objetivo), borde=40.0, plano_x=plano_x, giro=giro)
    return V, F


def caja_orientada(V, F=None):
    """la caja orientada (ejes principales de los vertices) de una pieza: 8 vertices y 12 triangulos"""
    c = V.mean(0)
    _, _, vt = np.linalg.svd(V - c, full_matrices=False)
    if np.linalg.det(vt) < 0:
        vt[2] *= -1
    q = (V - c) @ vt.T
    lo, hi = q.min(0), q.max(0)
    esq = np.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    P = esq @ vt + c
    Fc = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6],
                   [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    return P, Fc


# ------------------------------------------------------------------ la tabla de piezas
# clase: 'P' pintura blanca (CEX2 tipo 2, ranura 0), 'R' rojo de las aletas, 'C' cromo, 'L' lente roja de piloto,
#        (r, g, b) color liso con la luz horneada.
# lado:  'I' la pieza del lado izquierdo del kit (vale para los dos: se refleja), 'D' la del derecho (idem),
#        'M' pieza de lado a lado (se corta por el plano de simetria y se refleja), None: tal cual (no simetrica).
# peso:  factor del reparto del presupuesto de triangulos de su grupo.
SIMETRICAS = {
    # carroceria (pintura). (Rev 2.15.35) frontwingleft de 1,3 a 0,8: su cara de arriba va aparte, en rejilla (conv_ecto1)
    'botback': ('P', 'M', 1.0), 'botfront': ('P', 'M', 1.0), 'topback': ('P', 'M', 1.5), 'topfront': ('P', 'M', 1.0),
    'topmid': ('P', 'M', 1.0), 'hood': ('P', 'M', 1.0), 'frontwingleft': ('P', 'I', 0.8), 'frontdoorleft': ('P', 'I', 0.8),
    'middoorleft': ('P', 'I', 0.8), 'backdoor': ('P', 'M', 0.8), 'vents': ('P', 'M', 0.5), 'sides': ('P', 'I', 0.5),
    'wheelcover': ('P', 'I', 0.6),
    # rojo de las aletas y de las molduras de las puertas
    'redwing': ('R', 'I', 1.0), 'frontdoorred': ('R', 'I', 0.5), 'middoorred': ('R', 'I', 0.5),
    # cromados
    'rearbumper': ('C', 'M', 1.3), 'frontgrill': ('C', 'M', 1.0), 
    'frontgrill3': ('C', 'M', 1.2),
    'redwingtrim': ('C', 'I', 0.6), 'frontdoortrim': ('C', 'I', 0.4), 'middoortrim': ('C', 'I', 0.4),
    'backdoortrim': ('C', 'M', 0.6), 'midwindowtrim': ('C', 'I', 0.7), 'frontwidiw': ('C', 'I', 0.8),
    'backwindowx2': ('C', 'I', 0.7), 'backwindow1x2': ('C', 'I', 0.7), 
    'windmo': ('C', 'I', 0.5), 'windmo1': ('C', 'M', 0.5), 'handle': ('C', 'I', 0.4),
    'headlight-cover': ('C', 'D', 1.0), 'tailightbot': ('C', 'I', 0.8), 'tailighttop': ('C', 'I', 0.5),
    # lentes rojas de los pilotos (las balas de las aletas y la del paragolpes)
    'topfront1': ('L', 'I', 0.6), 'tailightbot1': ('L', 'I', 0.5),
}

# Piezas que no son simetricas (o que el kit trae en un solo sitio): tal cual. Color: 'C' cromo o (r, g, b).
# (ronda 3) aparatos del techo que el kit deja en el aire: se bajan (m, ejes del juego) hasta apoyar en lo de debajo. Es
# el hueco MINIMO medido en el kit entre sus caras de abajo y lo que tienen debajo (asi apoyan sin atravesar): tub1a sobre
# tub1, 7,4 cm; tub7b sobre tub7 y tub1, 2,0 cm (y tub7c, que va encima de tub7b, con el)
ASIENTA = {'tub1a': .074, 'tub7b': .020, 'tub7c': .020,
           # (Rev 2.15.36, tools/ecto1_flotantes.py) el tubo verde, 1,6 cm por encima de la baca: apoyado (el hueco mas
           # 5 mm). El deposito amarillo va al lado de la baca, no encima: lleva sus soportes (ecto1_extras.soportes)
           'baggage5': .021}
ALUMINIO, OSCURO, NEGRO = (150, 153, 156), (62, 64, 68), (30, 31, 33)
# (Rev 2.15.34, "sombra en el techo") el equipo del techo de las fotos es claro y cromado, con detalles rojos: la
# plataforma (tub), la cubierta de lamas de detras (tub1) y los aparatos que llevan encima iban en grises de 44 a 132
# (con la luz horneada, de 20 a 40 en el color de vertice). Ahora en aluminio claro, con su luz horneada como antes (sin
# reflejo: un material de entorno costaria 7 bytes de RAM por vertice en carrera, demo/main.c coche_cab_cex). Negros solo
# la baca (los tubos finos del bastidor) y las bases de lo que va encima
ALU, ALU_CLARO = (178, 182, 186), (198, 201, 204)
# (Rev 2.15.35, maqueta de metal y renders del usuario) el equipo del techo en blanco y aluminio, amarillo, azul y rojo,
# sin masas negras: la baca en gris metal oscuro (en negro, de 20 a 40 tras la luz horneada, se leia como un agujero), el
# mastil (tub2), los soportes (lights, lights1) y la valvula del deposito amarillo en aluminio; las bases de los focos de
# delante, gris oscuro. Mas reparto para lo de color (los tubos rojos, el deposito amarillo, el plato y su caja) y menos
# para la plataforma y la baca, que salian como cajas grandes. La baliza blanca de detras (tub1a) ya no sale de reducir el
# kit: ecto1_extras.baliza_trasera la hace de revolucion, con sus franjas rojas (reducida a 18-31 triangulos era un bloque)
BACA = (66, 68, 73)
ROJO_EQUIPO, AMARILLO = (224, 40, 34), (238, 190, 34)
SUELTAS = {
    # baca y equipo del techo
    'baggage': (BACA, 1.1), 'tub': (ALU, 0.8), 'tub1': (ALU_CLARO, 0.7),
    'tub2': (ALU, 0.4), 'tub4': (ALU_CLARO, 0.5), 'tub6': (ROJO_EQUIPO, 1.0),
    'tub3': (ALU, 0.8), 'tub3a': (ALU_CLARO, 0.6), 'tub5': (ALU, 0.15),
    'tub7': ((214, 214, 206), 0.15), 'tub7b': ((214, 214, 206), 0.3), 'tub7c': ((214, 214, 206), 0.5),
    'baggage3': (ALU, 0.3), 'baggage4': (ALU, 0.3),
    'baggage5': ((186, 204, 140), 0.9), 'baggage6': (AMARILLO, 0.9), 'baggage6a': (ALU, 0.15),
    'baggage7': ('C', 0.5), 'baggage8': ('C', 0.5), 'baggage7a': (OSCURO, 0.2), 'baggage8a': (OSCURO, 0.2),
    'baggage9': (ALU_CLARO, 0.3), 'baggagea9a': (ALU, 0.25),
    'leftcable3': ((92, 94, 98), 0.2),
    
    'lights': (ALU, 0.3), 'lights1': (ALU, 0.3),
    # sueltos de la carroceria
    'antenah1': ('C', 0.2), 'antenah12': ('C', 0.15), 'mir': ('C', 0.3), 'mir1': ('C', 0.3), 'proj': ('C', 0.3),
    'hood2': ('C', 0.12), 'hood3': ('C', 0.12), 'gascap': ('C', 0.2),
}
