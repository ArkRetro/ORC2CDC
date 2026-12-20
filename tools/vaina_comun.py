"""vaina_comun.py: lo comun a las dos vainas de carreras de RetroCars (Rev 2.15.45, docs/VAINA.md): la de serie
(tools/vaina_serie.py, dibujada aqui, original) y la del disco del usuario (tools/conv_vaina.py, convertida de su
propio disco al montar el juego; en el repositorio solo va el conversor).

Las dos se escriben en el MISMO marco, para que demo/main.c (KIT_VAINA) las anime igual:
  ejes del juego: x a la derecha, y arriba, z hacia atras (el morro en -z); metros.
  - los dos motores (piezas 4 izquierdo y 5 derecho de ANI1) con su eje a MOTOR_X de lado y MOTOR_Y de alto, de
    MOTOR_Z0 (la toma, delante) a MOTOR_Z1 (la tobera): son el "coche" fisico (or2_fisica, la caja de colision del
    modelo de la ficha);
  - la cabina con el piloto (pieza 2) colgada de los cables: su centro en CABINA_C; el pendulo gira alrededor de
    BISAGRA (entre las toberas) y la cabina sobre su centro (demo/main.c vaina_pendulo_paso, coche_anima_matrices);
  - los cables NO van en el modelo: los dibuja la demo cada cuadro de CABLE_MOTOR (en cada motor) a CABLE_CABINA (en
    la cabina), en su posicion real (se tensan y se inclinan con la cabina).
demo/main.c repite estas medidas (VAINA_*); tools/pruebas/test_vaina.py comprueba que coinciden.

El velocimetro propio (velocimetro_rgba) va como una textura mas del COCHEnn.DAT de las dos vainas (la de kit.rot en
la cola KT2): la demo lo dibuja en lugar del de OutRun (el resto del HUD no cambia).
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KIT_VAINA = 256                     # demo/main.c: fisica de la vaina, cabina colgada, sin ocupantes de OutRun
KIT_OCULTA, KIT_COLOR_FIJO = 1, 4
FICHA = 9                           # COCHE09.DAT / COCHE09L.DAT (ficha libre desde la 2.15.40)
TAXI = 7

MOTOR_X, MOTOR_Y, MOTOR_R = 0.86, 0.80, 0.40
MOTOR_Z0, MOTOR_Z1 = -2.70, 1.00
CABINA_C = (0.0, 0.66, 3.55)        # centro de la cabina (pivote de la pieza 2)
CABINA_L, CABINA_A = 2.10, 1.24     # largo y ancho de la cabina (caja a la que se ajusta la del disco)
BISAGRA = (0.0, 0.80, 1.00)         # el pendulo: entre las toberas
CABLE_MOTOR = ((-0.66, 0.84, 0.92), (0.66, 0.84, 0.92))   # en cada motor (cara de dentro de la tobera)
CABLE_CABINA = ((-0.44, 0.84, 2.62), (0.44, 0.84, 2.62))  # en la cabina (las orejetas del morro)
ESCALA_MENU = 0.62                  # el modelo normal (ELEGIR COCHE, Salon) encuadrado para un coche de 4,5 m

P_CABINA, P_MOTOR_I, P_MOTOR_D = 2, 4, 5
P_FLAP_I, P_FLAP_D = 6, 7           # (Rev 2.15.47) el freno aerodinamico de cada motor (demo/main.c vaina_matrices)
P_FLAP_MAS = ((8, 9), (10, 11))     # (Rev 2.15.48) mas flaps por motor (izquierdo, derecho): las piezas de las ruedas, que
                                    # la vaina no usa (sin flap en ANI1, quinto valor 0: aplastadas como antes)
FLAP_Z0, FLAP_Z1 = -2.42, -1.70     # de la bisagra (delante) al borde de atras, sobre lo alto del motor
FLAP_Y = MOTOR_Y + 0.43             # la bisagra: 1-3 cm por encima de la piel del motor
LUZ = np.array([0.3, 0.8, 0.5]) / np.linalg.norm([0.3, 0.8, 0.5])


def pivotes(flaps=None):
    """la tabla de piezas de ANI1 (12 x 5): 2 la cabina (su centro), 4 / 5 los motores (su centro); el resto en 0.
    Los flaps (6 / 7 y, con mas de uno por motor, 8-11): x, y, z de la bisagra, phi (rad: la direccion en la que se
    abre, alrededor del eje z, 0 = arriba, + hacia x+) y el sentido (-1 o 0: bisagra en el borde de delante, se abre la cola;
    +1: bisagra detras, se abre el borde de delante). flaps: {pieza: (x, y, z, phi, sentido)}; sin el, los de la de
    serie (6 / 7 arriba, bisagra delante)"""
    pz = np.zeros((12, 5), np.float32)
    pz[P_CABINA, :3] = CABINA_C
    zc = (MOTOR_Z0 + MOTOR_Z1) * 0.5
    pz[P_MOTOR_I, :3] = (-MOTOR_X, MOTOR_Y, zc); pz[P_MOTOR_D, :3] = (MOTOR_X, MOTOR_Y, zc)
    pz[3, :3] = BISAGRA                                         # (pieza 3: sin mallas; la bisagra, informativa)
    if flaps is None: flaps = {P_FLAP_I: (-MOTOR_X, FLAP_Y, FLAP_Z0, 0.0, 0.0), P_FLAP_D: (MOTOR_X, FLAP_Y, FLAP_Z0, 0.0, 0.0)}   # (sentido 0 = -1: los ficheros de la 2.15.47 igual)
    for k, v in flaps.items(): pz[k] = v
    return pz


def sombra(rgb, N):
    """el color horneado de una cara de normal N (hacia fuera): 0,55 + 0,45 |N.L| sobre rgb"""
    k = 0.55 + 0.45 * np.clip(np.abs(np.asarray(N, float) @ LUZ), 0, 1)
    r, g, b = [int(np.clip(round(c * k), 0, 255)) for c in rgb]
    return 0xff000000 | r << 16 | g << 8 | b


# ------------------------------------------------------------------ velocimetro
VEL_TAM = 128                        # textura de 128 x 128 ARGB4444 (32 KB de VRAM; se dibuja a 176 px)
VEL_MAX = 400                        # km/h del fondo de la escala
VEL_A0, VEL_A1 = 225.0, -45.0        # grados de la escala (0 km/h a VEL_A0, VEL_MAX a VEL_A1; 0 = derecha, + antihorario)


def velocimetro_rgba(n=VEL_TAM):
    """el velocimetro propio de las vainas (dibujo original, sin datos de nadie): una esfera hexagonal oscura con un
    anillo de segmentos (la demo enciende los de la velocidad con el color de cada vertice encima: aqui solo su hueco),
    marcas cada 20 km/h, cifras cada 100 y una ventana para las cifras de la velocidad abajo. RGBA (n, n, 4)"""
    from PIL import Image, ImageDraw
    import fuentes
    E = 4; W = n * E; c = W / 2.0
    im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def pol(r, k=6, rot=0.0):
        a = np.radians(rot + 360.0 * np.arange(k) / k)
        return [(c + r * np.cos(t), c - r * np.sin(t)) for t in a]
    d.polygon(pol(W * 0.49, 6, 0), fill=(10, 16, 26, 210))                 # esfera hexagonal
    d.polygon(pol(W * 0.49, 6, 0), outline=(60, 220, 255, 255), width=2 * E)
    d.polygon(pol(W * 0.44, 6, 0), outline=(30, 90, 120, 200), width=E)
    for v in range(0, VEL_MAX + 1, 20):                                     # marcas
        t = np.radians(VEL_A0 + (VEL_A1 - VEL_A0) * v / VEL_MAX)
        r0, r1 = (W * 0.27, W * 0.33) if v % 100 == 0 else (W * 0.30, W * 0.33)
        d.line([(c + r0 * np.cos(t), c - r0 * np.sin(t)), (c + r1 * np.cos(t), c - r1 * np.sin(t))],
               fill=(200, 240, 255, 255) if v % 100 == 0 else (90, 160, 190, 255), width=E * (2 if v % 100 == 0 else 1))
    f = fuentes.cargar('DejaVuSans-Bold.ttf', int(W * 0.075))
    for v in range(0, VEL_MAX + 1, 100):
        t = np.radians(VEL_A0 + (VEL_A1 - VEL_A0) * v / VEL_MAX); r = W * 0.205
        s = str(v // 100); bb = d.textbbox((0, 0), s, font=f)
        d.text((c + r * np.cos(t) - (bb[2] + bb[0]) / 2, c - r * np.sin(t) - (bb[3] + bb[1]) / 2), s, font=f, fill=(170, 230, 255, 255))
    d.rounded_rectangle([c - W * 0.17, c + W * 0.13, c + W * 0.17, c + W * 0.27], radius=2 * E, fill=(0, 0, 0, 230),
                        outline=(60, 220, 255, 255), width=E)                # ventana de las cifras
    f2 = fuentes.cargar('DejaVuSans-Bold.ttf', int(W * 0.05))
    bb = d.textbbox((0, 0), 'KM/H', font=f2)
    d.text((c - (bb[2] + bb[0]) / 2, c + W * 0.31 - bb[1]), 'KM/H', font=f2, fill=(120, 200, 230, 255))
    return np.asarray(im.resize((n, n), Image.LANCZOS), np.uint8)


def textura_velocimetro(model):
    """la textura del velocimetro en el modelo (lista 2, ARGB4444): su indice (va en la cola KT2, kit.rot)"""
    return model.textura_rgba('velocimetro vaina', velocimetro_rgba(), 2, 2)


# ------------------------------------------------------------------ el fichero
def escribe(model, ani_cab, ligero, dice=print, brillo=1.0, cola_extra=None, flaps=None, escala=1.0):
    """el ORD7 de una vaina (bytes, resumen) con las mallas ya puestas en model (tools/conv_stl_coche.Sal): ANI1 con
    pivotes(), volumenes de sombra y fantasma de los motores y la cabina, KIT1 con KIT_VAINA | KIT_OCULTA |
    KIT_COLOR_FIJO y la cola KT2 con el velocimetro (kit.rot). ani_cab: la cabecera de ANI1 de un coche de los datos
    (u32 y 6 floats: la de cualquiera; la vaina no la usa). flaps: los pivotes de los flaps (pivotes()). escala (Rev
    2.15.48): el modelo de carrera (ligero) entero, mallas y pivotes, x escala alrededor del origen (el marco comun
    crece igual; la demo lo lee de la cabina); el del menu sigue a ESCALA_MENU (mismo encuadre)"""
    import conv_stl_coche as native, conv_coche
    vel = textura_velocimetro(model)
    pz = pivotes(flaps)
    e_ = escala if ligero else ESCALA_MENU
    if e_ != 1.0:
        for m in model.mallas:
            for k in 'xyz': m['v'][k] *= e_
        pz[:, :3] *= e_
    # sombra y fantasma: envolventes de lo que es pieza 0, 2, 4 y 5 (motores y cabina)
    P = np.concatenate([np.stack([m['v']['x'], m['v']['y'], m['v']['z']], 1) for m in model.mallas
                        if m['lista'] == 0 and (m['nodo'] >> 8) in (0, P_CABINA, P_MOTOR_I, P_MOTOR_D)])
    vols = []
    zc0 = (CABINA_C[2] - CABINA_L * 0.5 - 0.1) * e_; zm = (MOTOR_Z1 + 0.1) * e_
    for sel in ((P[:, 0] < -0.25 * e_) & (P[:, 2] < zm), (P[:, 0] > 0.25 * e_) & (P[:, 2] < zm), P[:, 2] > zc0):
        Q = P[sel]
        if len(Q) < 8: continue
        for z0, z1 in _franjas(Q[:, 2], 3):
            R = Q[(Q[:, 2] >= z0) & (Q[:, 2] <= z1)]
            if len(R) >= 4:
                h = native._hull(R)
                if h: vols.append(h)
    shadows = vols; ghosts = vols
    ani = b'ANI1' + struct.pack('<I', 69) + struct.pack('<I6f', *ani_cab) + pz.astype('<f4').tobytes()
    junta_tiras(model, 700 if ligero else 800)
    cola = {"asiento": (0, 0, 0, 1), "brillo": .75, "rotulo": vel, "alto": float(np.ceil(max(m['v']['y'].max() for m in model.mallas) * 100) / 100)}
    if cola_extra: cola.update(cola_extra)
    data, stats = model.bytes([[0xffffffff] * 8, [0xffffffff] * 8], conv_coche.bloque_svl(shadows), ani,
                              conv_coche.fantasma(ghosts)[0], kit_ban=KIT_VAINA | KIT_OCULTA | KIT_COLOR_FIJO,
                              kit_periodo=1.0, kit_col=0, brillo=brillo, f0=.6, cola=cola)
    return data, stats


def junta_tiras(model, objetivo, max_tira=256):
    """une tiras opacas seguidas con la misma textura, pieza y grupo repitiendo dos vertices (triangulos degenerados),
    solo las necesarias para bajar a `objetivo` mallas (cada union cuesta dos vertices)"""
    salida, abiertas = [], {}; sobran = len(model.mallas) - objetivo
    for m in model.mallas:
        if m['kit'] is not None or m['lista'] != 0 or m['esp'] is not None:
            salida.append(m); continue
        clave = (m['tex'], m['nodo'], m['grupo']); a = abiertas.get(clave)
        if sobran > 0 and a is not None and len(a['v']) + 2 + len(m['v']) <= max_tira:
            sobran -= 1; a['v'] = np.concatenate((a['v'], a['v'][-1:], m['v'][:1], m['v'])); continue
        m = dict(m); abiertas[clave] = m; salida.append(m)
    model.mallas = salida


def _franjas(z, n):
    a, b = float(z.min()), float(z.max())
    return [(a + (b - a) * k / n - 0.02, a + (b - a) * (k + 1) / n + 0.02) for k in range(n)]


ANI_CAB = (0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)   # (sin donante: la vaina no usa la cabecera de ANI1)


def cabecera_ani(ruta):
    """la cabecera de ANI1 (u32 + 6 floats) del COCHEnn.DAT de la ruta (un coche de los datos: el Firebird); sin ruta,
    ANI_CAB"""
    if not ruta: return ANI_CAB
    import conv_stl_coche as native
    return native.lee_ord7(ruta)['ani']
