#!/usr/bin/env python3
"""conv_stl_coche.py: un coche de un STL de impresion 3D (una malla maciza, sin colores ni texturas, con las ruedas
fundidas) como COCHEnn.DAT / COCHEnnL.DAT del port, en la ficha de un Ferrari del Mod. DESVIACION pedida (el coche
fantastico, un Pontiac Firebird de 3a generacion): docs/PARIDAD.md "KITT".

Uso:
  conv_stl_coche.py <stl> <salida> --ficha N --donante <dir> [--zonas zonas.json] [--largo 4.87] [--ancho 1.84]
                    [--alto 1.27] [--uniforme] [--tri 3400] [--tri-ligero 2350] [--sin-interior] [--sin-tapacubos] [--llantas 0.45] [--param PARAM.DAT]
                    [--sin-salto] [--sin-aceleron] [--sin-limpieza]
    <stl>      STL binario: largo en Y (el morro hacia -Y), alto en Z, ancho en X (--gira: el morro hacia +Y)
    <salida>   carpeta donde se escriben COCHEnn.DAT y (si el donante tiene ligero) COCHEnnL.DAT
    --ficha    ficha del menu que se sustituye (0..14; nunca la 7, el taxi del Mod). Es el UNICO sitio donde se elige
               el coche que desaparece: el modelo (car+0x11), y con el la fisica, el sonido del motor y el tacometro,
               siguen siendo los del Ferrari de esa ficha (COCHES.DAT no cambia)
    --donante  carpeta con los COCHEnn.DAT / COCHEnnL.DAT de tools/conv_coche.py del Ferrari de esa ficha (los datos del
               Mod de antes de sustituir): de ahi salen las ruedas (llanta, neumatico, pinza y discos, con su giro y su
               direccion: piezas 4..11 de ANI1), la sombra plana, la tabla de ANI1 (balanceo y cabeceo) y el mapa de
               entorno. NO debe ser la carpeta de salida (el fichero de salida ya no tiene las piezas del Ferrari)
    --param    el PARAM.DAT (por defecto el de la carpeta del donante): de su tabla CAM1 sale el ojo de la vista
               interior del modelo, alrededor del cual se hace el habitaculo (--sin-interior: sin el)
    --sin-salto  sin el turbo boost (la bandera 16 de KIT1 y el rotulo del HUD): el fichero de antes de la rama kitt-sal
    --sin-aceleron  sin el aceleron del taxi (la bandera 32 de KIT1): el fichero de antes de ella, byte a byte
    --sin-limpieza  (Rev 2.15.43) sin las cuchillas volteadas, sin quitar los trozos sueltos de la carroceria y con la
               matricula a 1 cm (los ficheros de la 2.15.42; el retrovisor y la palanca del habitaculo siguen arreglados)
  Repetible byte a byte: sin azar, sin fechas, sin orden de diccionarios dependiente de la ejecucion.

Que hace (todo sale del STL y del donante; aqui no hay datos del juego ni del STL):
 1. Ejes del juego (x a los lados, y arriba, z hacia atras: el morro es -z) y RUEDAS del STL: el punto de contacto
    de cada una (lo mas bajo), su centro y su radio (un circulo ajustado a la banda de rodadura por debajo de los
    bajos) y su ancho. Se quitan los triangulos de dentro de ese cilindro y lo que queda dentro del paso de rueda
    (el STL trae su propio paso con el eje y la suspension); el paso se tapa con un forro negro (medio cilindro y su
    pared de dentro) y los bajos con una placa negra.
 2. ESCALA a las medidas reales: por defecto cada eje con su factor (largo 4,87 m, ancho de la carroceria sin
    retrovisores 1,84 m, alto 1,27 m): el STL es un juguete (mas ancho y mas alto de lo que toca, ruedas grandes) y con
    un solo factor saldria de 2,05 m de ancho y 1,50 de alto. --uniforme: un solo factor (el del largo), sin deformar.
    Los pasos de rueda quedan algo ovalados (el eje z se estira mas que el y): detras van las ruedas del juego, redondas.
 3. Decimacion: mitad x >= 0 (el coche es simetrico: la otra mitad es su espejo, y el reflejo sale igual en los dos
    lados), rejilla de 14 mm (stl_malla.agrupa: solo para bajar de 500.000 triangulos a ~80.000; la forma la decide el colapso), fuera lo que no se ve desde las camaras del juego (tools/c/visible.c,
    las de tools/conv_coche.py y una vuelta alta; el forro, la placa y unas ruedas de bulto tapan), materiales por
    zonas con el borde cortado en la malla (stl_malla.zonas) y colapso de aristas con cuadricas hasta el presupuesto.
 4. Materiales (el STL no trae color): pintura (CEX2 tipo 2, ranura 0: mapa de entorno + pintura por la luz, como la
    carroceria de los Ferrari: entra en coche_color, coche_entorno / coche_reflejo y luz_aplica), cristales ahumados
    (tipo 2 sin ranura; con 'habitaculo' en las zonas van a la lista translucida, una sola capa, con el alfa en el color
    del vertice, y dentro se hace un habitaculo barato: tools/stl_interior.py exterior), panel de pilotos ahumado, negro
    mate (forros, placa). Luces: pilotos de LAMAS de geometria (por lado un bloque rojo, G_NOCHE / G_FRENO, y uno ambar
    en el grupo 8, solo de noche; apagados no se dibuja nada), faros del parachoques (lentes y G_FARO),
    la matricula trasera (una textura de 128x64 dibujada aqui: placa_rgba)
    y el ESCANER rojo del morro (una tira aditiva de columnas cuyo color pone la demo en cada cuadro: bloque KIT1).
 5. Ruedas del donante escaladas al radio del STL, en los ejes y la via del STL (la cara de fuera de la llanta a ras
    de la del STL); ANI1 con esos pivotes. Sombra plana del donante ajustada a la planta. Volumenes de sombra (SVL1) y
    coche fantasma (GHO1): envolventes convexas de la carroceria por franjas de z y una por rueda.
 6. Habitaculo de la vista interior (pieza 13, G_INTERIOR) y volante de yugo (pieza 1), hechos aqui (el STL es macizo).
 7. Lineas de panel y molduras ('lineas' de las zonas): cintas finas sin luz pegadas a la carroceria. Zonas 'suaves': las
    normales de un panel (el capo) como una superficie lisa (_normales_lisas).

Bloque KIT1 (detras de GHO1 en la extension CEX2; sin el, la demo se queda como antes):
  'KIT1', u32 palabras del bloque, u32 banderas (1: ocupantes ocultos en las vistas de fuera; 2: la pieza 1, el
  volante, solo en la vista interior; 4: color fijo, el 1, sin el boton Y; 8: ocupantes sentados en la meta; 16: el turbo
  boost, la barra de carga y el salto del modo OutRun: demo/main.c bst, docs/PARIDAD.md "Turbo boost"; 32: el aceleron del
  taxi, comun/turbo_taxi.c, tambien en este coche: demo/main.c turbo_taxi_es), u32 mallas animadas, u32 vertices animados, f32 periodo del escaner (s), u32
  columnas del escaner, f32 brillo y f32 f0 (el reflejo de este coche en coche_reflejo: x brillo, Fresnel de f0 a 1;
  en los Ferrari 0,75 y 0,6: aqui la pintura es negra y lo que se ve es el reflejo); por malla {u32 malla, u32 primer vertice en la tabla, u32 ARGB encendido, u32 ARGB apagado};
  por vertice {u8 canal, u8 ganancia} (relleno a 4). Canales: 0..31 columnas del escaner; 32..52 segmentos de los
  tres digitos de la velocidad (centenas, decenas, unidades x 7: a b c d e f g); 64..79 barra de revoluciones;
  80..87 barras con la velocidad; 88..95 modulador de voz; 96..111 lamparas que parpadean; 112..119 intermitentes
  lentos; 255 fijo encendido. (80..95 y 112..119 y las mallas de la pieza 13 solo se actualizan en la vista interior.)
  Cola opcional detras de las tablas (contada en las palabras del bloque): 'KT2\0', u32 8 (palabras), f32 alfa de los
  cristales (informativo: la demo usa el del color de sus vertices), 3 x f32 desplazamiento del asiento de los ocupantes
  (x hacia fuera de cada uno, y, z), f32 escala (sin usar: 1), f32 0. Con 'ocupantes' en el habitaculo no se pone la
  bandera 1. Con 'animacion' o 'brillo' en el habitaculo la cola es de 12 palabras: detras, u32 modelo + 1 (car+0x11)
  cuyas animaciones llevan los ocupantes (0: el del coche; un coupe cerrado en la ficha de un descapotable necesita las de
  un modelo cerrado: tablas MODC, MIRA, CERR y METR de comun/robot.c), f32 brillo de la pintura de tipo 1 (el habitaculo
  tras el cristal ahumado; 0,75 en los demas coches; hasta 2, con saturacion) de dia, f32 el de noche o en tunel, u32
  textura + 1 del rotulo "TURBO BOOST" del HUD (rotulo_boost: una textura mas del fichero, 128x16 ARGB4444, 4 KB de
  VRAM; 0 sin el). Con la bandera 16 la cola va siempre, de 12 palabras. Con 'alto' en la cola (tools/conv_delorean.py)
  va una palabra mas, la 13: f32 alto del coche en m (demo/main.c kit.alto: el turbo boost comprueba con el que el coche
  cabe en la cima; sin ella, BOOST_ALTO_COCHE 1,27). 64 (KIT_DELOREAN): crucero de 1 s en la cima del salto cuando la
  zona da para el, ruedas que se pliegan en vuelo y testigos del salpicadero en los canales 120..127. Bandera 8 ('meta_sentados'): en la meta los ocupantes
  siguen como en carrera. Grupo 8 de CEX2 (G_NOCHE_SIEMPRE): mallas que solo se dibujan de noche o en tunel, se frene o no.
"""
import ctypes, json, os, struct, sys
import numpy as np
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import stl_malla as sm

VT = [('x', '<f4'), ('y', '<f4'), ('z', '<f4'), ('u', '<f4'), ('v', '<f4'), ('c', '<u4')]
LUZ = np.array([0.3, 0.8, 0.5]) / np.linalg.norm([0.3, 0.8, 0.5])      # la de tools/modelo.py
G_PILOTOS, G_NOCHE, G_FRENO, G_FARO, G_DISCO, G_DISCO_CAL, G_INTERIOR = 1, 2, 3, 4, 5, 6, 7
G_NOCHE_SIEMPRE = 8             # demo G_INT_NOCHE: de noche o en tunel, se frene o no (el resplandor del cuadro, el ambar trasero)
P_VOLANTE, P_PINZA, P_RUEDA, P_SOMBRA, P_INTERIOR = 1, 4, 8, 12, 13
NODO_TRASERO = 0x20000
MAT_PINTURA, MAT_CRISTAL, MAT_NEGRO, MAT_PILOTO = 0, 1, 2, 3
KIT_OCULTA, KIT_VOLANTE, KIT_COLOR_FIJO, KIT_META_SENTADOS, KIT_SALTO, KIT_TURBO, KIT_DELOREAN = 1, 2, 4, 8, 16, 32, 64
TAXI = 7

# Zonas por defecto: las del STL del encargo, en unidades del STL ya en los ejes del juego y centrado (x a los lados
# desde el plano de simetria, y desde el suelo, z desde el centro de la caja a lo largo, el morro en -z). Medidas
# sobre las vistas ortogonales del STL (rejilla cada 10 unidades). Otro STL: --zonas fichero.json con lo mismo.
ZONAS = {
    'zonas': [
        {'nombre': 'parabrisas', 'mat': MAT_CRISTAL, 'vista': 'arriba', 'nmin': 0.2, 'prof': [33, 51],
         'pol': [[-16.8, 0], [-16.8, 26.0], [-1.8, 21.8], [-1.8, 0]]},
        {'nombre': 'techo', 'mat': MAT_CRISTAL, 'vista': 'arriba', 'nmin': 0.3, 'prof': [44, 51],
         'pol': [[-0.9, 2.6], [-0.9, 21.3], [27.6, 19.9], [27.6, 2.6]]},      # (barra central del techo en T: 14 cm)
        {'nombre': 'luneta', 'mat': MAT_CRISTAL, 'vista': 'arriba', 'nmin': 0.3, 'prof': [33, 51],
         'pol': [[33.3, 0], [33.3, 22.7], [37.4, 23.5], [44.9, 26.4], [50.8, 26.85], [69.0, 24.35], [69.0, 0]]},
        {'nombre': 'ventanilla', 'mat': MAT_CRISTAL, 'vista': 'lado', 'nmin': 0.5, 'prof': [22, 33.2],
         'pol': [[-10.5, 34.8], [-10.5, 37.5], [1.2, 45.6], [20.3, 46.0], [20.6, 34.9]]},
        {'nombre': 'pilotos', 'mat': MAT_PILOTO, 'vista': 'atras', 'nmin': 0.5, 'prof': [70, 90],
         'pol': [[0, 24.8], [28.6, 24.8], [28.6, 33.2], [0, 33.2]]},
    ],
    # luces: cajas (h0, v0, h1, v1) en la vista; se pegan a la superficie de la malla final
    'escaner': {'vista': 'frente', 'caja': [-8.6, 24.55, 8.6, 25.75], 'columnas': 8, 'periodo': 0.9,
                'color': [255, 48, 16], 'halo': 2.2, 'nucleo': [150, 84, 56]},
    'faros': {'vista': 'frente', 'lentes': [[7.0, 16.45, 12.6, 17.95, 'blanco'], [13.3, 16.45, 19.1, 17.95, 'blanco'],
                                           [19.8, 16.45, 25.1, 17.95, 'ambar']]},
    # pilotos: dos bloques (uno por lado) de LAMAS rojas horizontales hechas con geometria (cuadrilateros lisos sobre el
    # panel negro: no dependen del filtrado ni de la distancia), cada lama en `celdas` tramos con una rendija vertical
    # Por lado (referencias del usuario): un bloque ROJO ancho por fuera y uno AMBAR pequeno hacia el centro, los dos con
    # lamas; el centro del panel, negro. Apagado no se dibuja nada (panel negro continuo). El ambar, tenue, solo de noche
    'pilotos': {'vista': 'atras', 'rejillas': [[11.6, 25.5, 27.9, 32.3]], 'ambar': [[6.6, 25.5, 10.6, 32.3]], 'lamas': 7, 'lleno': 0.62,
                'celdas': 3, 'rendija': 0.3, 'apagado': None, 'noche': [140, 12, 9], 'freno': [255, 44, 20], 'color_ambar': [150, 80, 14]},
    # lineas de panel y molduras: cintas finas pegadas a la carroceria (sin reflejo: se leen como juntas sobre la
    # pintura que refleja; las claras, como el canto de una moldura). pts en la vista, unidades del STL
    'lineas': [
        {'nombre': 'capo-aleta', 'vista': 'arriba', 'ancho': 0.019, 'color': [3, 3, 4], 'pts': [[-66.5, 29.6], [-55, 30.2], [-40, 30.4], [-22.2, 30.2]]},
        {'nombre': 'capo-atras', 'vista': 'arriba', 'ancho': 0.019, 'color': [3, 3, 4], 'centro': True, 'pts': [[-21.6, 0], [-21.6, 10], [-21.8, 20], [-22.2, 30.2]]},
        {'nombre': 'capo-delante', 'vista': 'arriba', 'ancho': 0.019, 'color': [3, 3, 4], 'centro': True, 'pts': [[-70.2, 0], [-69.6, 8], [-68.6, 17.2]]},
        {'nombre': 'faro', 'vista': 'arriba', 'ancho': 0.017, 'color': [3, 3, 4], 'pts': [[-68.6, 17.2], [-68.2, 27.4], [-62.6, 27.6], [-62.8, 17.4], [-68.6, 17.2]]},
        {'nombre': 'capo-nervio', 'vista': 'arriba', 'ancho': 0.015, 'color': [3, 3, 4], 'pts': [[-78.5, 6.6], [-70, 9.4], [-60, 13.3], [-50, 16.6], [-40, 19.0], [-28, 20.6]]},
        {'nombre': 'piloto-lateral', 'vista': 'lado', 'ancho': 0.05, 'color': [120, 10, 8], 'pts': [[61.6, 21.4], [67.0, 21.4]]},
        {'nombre': 'intermitente-lateral', 'vista': 'lado', 'ancho': 0.045, 'color': [150, 76, 10], 'pts': [[-65.4, 19.5], [-61.0, 19.5]]},
        {'nombre': 'techo-atras', 'vista': 'arriba', 'ancho': 0.019, 'color': [3, 3, 4], 'centro': True, 'pts': [[28.6, 0], [28.6, 10], [28.4, 20.4]]},
        {'nombre': 'puerta-delante', 'vista': 'lado', 'ancho': 0.015, 'color': [34, 34, 38], 'pts': [[-20.6, 34.0], [-21.5, 30], [-22.0, 25], [-21.6, 20], [-20.2, 14.6]]},
        {'nombre': 'puerta-abajo', 'vista': 'lado', 'ancho': 0.015, 'color': [34, 34, 38], 'pts': [[-20.2, 14.6], [0, 14.4], [22.4, 14.4]]},
        {'nombre': 'puerta-atras', 'vista': 'lado', 'ancho': 0.015, 'color': [34, 34, 38], 'pts': [[22.4, 14.4], [23.4, 23], [23.5, 34.6]]},
        {'nombre': 'parachoques-delante', 'vista': 'lado', 'ancho': 0.010, 'color': [34, 34, 38], 'pts': [[-65.0, 24.4], [-65.0, 13.6]]},
        # parachoques liso con dos ranuras alargadas (una por lado): negro, con el canto de abajo algo claro
        {'nombre': 'ranura', 'vista': 'atras', 'ancho': 0.026, 'color': [0, 0, 0], 'pts': [[9.0, 22.6], [17.5, 22.6], [26.0, 22.6]]},
        {'nombre': 'ranura-canto', 'vista': 'atras', 'ancho': 0.007, 'color': [50, 50, 56], 'fuera': 0.010, 'pts': [[9.0, 22.05], [17.5, 22.05], [26.0, 22.05]]},
        {'nombre': 'aleron', 'vista': 'atras', 'ancho': 0.012, 'color': [58, 58, 64], 'centro': True, 'pts': [[0, 35.3], [9, 35.3], [18, 35.3], [26.5, 35.2]]},
    ],
    # habitaculo que se ve desde fuera por los cristales (el STL se vacia por dentro): tools/stl_interior.py exterior
    # 'asiento': desplazamiento de los ocupantes respecto al asiento del modelo de la ficha (un descapotable: sentados
    # altos y atras); 'animacion': el modelo cerrado cuyas animaciones llevan (12: manos altas y juntas, espalda
    # reclinada, sin el brazo en la puerta ni ponerse de pie); 'meta_sentados': en la meta siguen conduciendo (las
    # celebraciones de los cerrados sacan el brazo por la ventanilla, que aqui es un cristal); 'brillo' /
    # 'brillo_noche': la luz del tapizado, de dia y de noche o en tunel (0,75 en los demas coches)
    'habitaculo': {'alfa': 0.45, 'ocupantes': True, 'asiento': (0.0, -0.16, -0.15, 1.0), 'animacion': 12, 'meta_sentados': True,
                   'brillo': 1.3, 'brillo_noche': 0.5},
    # zonas de reflejo suave: las normales de la pintura que mira arriba dentro del poligono salen de una media mucho mas
    # ancha del STL (el capo trae nervios y juntas que, con el mapa de entorno, se veian como ondas de cerca)
    'suaves': [{'vista': 'arriba', 'pol': [[-70.5, 0], [-70.0, 17.5], [-63, 29.2], [-22.5, 29.8], [-22.5, 0]]}],
    # matricula trasera (placa americana de 30,5 x 15,2 cm) centrada en su hueco del parachoques; delante no lleva
    'matricula': {'vista': 'atras', 'centro': [0.0, 19.1], 'ancho': 0.305, 'alto': 0.152,
                  'arriba': 'BLOSTE', 'grande': 'KNIGHT', 'mes': 'MAY', 'ano': '19 82'},
}

# ------------------------------------------------------------------ ORD7
def lee_ord7(ruta):
    with open(ruta, 'rb') as f: d = f.read()
    if d[:4] != b'ORD7': raise SystemExit('%s no es un modelo ORD7' % ruta)
    h = struct.unpack('<13I', d[4:56]); nm, nv, nr, pr, nt = h[:5]; o = 56
    tex = [struct.unpack('<6I', d[o + 24 * k:o + 24 * k + 24]) for k in range(nt)]; o += 24 * nt
    mall = [struct.unpack('<4f2Iii', d[o + 32 * k:o + 32 * k + 32]) for k in range(nm)]; o += 32 * nm
    v = np.frombuffer(d[o:o + nv * 24], VT); o += nv * 24
    e = d[o:o + nr * pr * 4]; o += nr * pr * 4 + h[10] * 32 + h[11] * 64
    R = dict(tex=tex, mall=mall, v=v, ini=h[5:10], blob=d[(o + 31) & ~31:])
    if e[:4] != b'CEX2' or pr != 1: raise SystemExit('%s: sin CEX2 (no es un coche de tools/conv_coche.py)' % ruta)
    w = struct.unpack('<5I', e[4:24]); p = 24
    R['col'] = np.frombuffer(e[p:p + 32 * w[1]], '<u4').reshape(-1, 8); p += 32 * w[1]
    R['esp'] = {}
    for k in range(w[2]):
        mk, tipo, ran, fijo, v0 = struct.unpack('<IIiII', e[p + 20 * k:p + 20 * k + 20]); R['esp'][mk] = (tipo, ran, fijo, v0)
    p += 20 * w[2]
    R['vd'] = np.frombuffer(e[p:p + 4 * w[3]], '<u4'); p += 4 * w[3]
    R['grp'] = {int(a): int(b) for a, b in np.frombuffer(e[p:p + 8 * w[4]], '<u4').reshape(-1, 2)}; p += 8 * w[4]
    if e[p:p + 4] == b'SVL1':
        n = struct.unpack('<I', e[p + 4:p + 8])[0]; p += 8
        for _ in range(n): a, b = struct.unpack('<2I', e[p:p + 8]); p += 8 + 12 * a + 12 * b
    if e[p:p + 4] != b'ANI1': raise SystemExit('%s: sin ANI1' % ruta)
    R['ani'] = struct.unpack('<I6f', e[p + 8:p + 36]); R['pz'] = np.frombuffer(e[p + 36:p + 36 + 240], '<f4').reshape(12, 5).copy()
    return R

class Sal:
    """el modelo que se escribe: texturas y mallas (tiras) con lo de CEX2 / KIT1 de cada una"""
    def __init__(s): s.tex = []; s.mallas = []; s._tk = {}
    def textura(s, clave, w, h, fmt, lista, datos):
        if clave not in s._tk:
            datos = datos + b'\0' * (-len(datos) % 32); s._tk[clave] = len(s.tex); s.tex.append((w, h, fmt, lista, datos))
        return s._tk[clave]
    def textura_rgba(s, clave, a, lista, fmt, extra=0):
        import modelo
        return s.textura(clave, a.shape[1], a.shape[0], fmt | extra, lista, modelo.codifica16(a, fmt))
    def malla(s, lista, tex, P, c, uv=None, pieza=0, bits=0, esp=None, N=None, vd=None, grupo=0, kit=None):
        """esp: (tipo, ranura, fijo); N: normales hacia fuera (o vd: las palabras ya hechas del donante);
        kit: (canales, ganancias, ARGB encendido, ARGB apagado)"""
        P = np.asarray(P, np.float64).reshape(-1, 3); n = len(P)
        v = np.zeros(n, VT); v['x'], v['y'], v['z'] = P[:, 0], P[:, 1], P[:, 2]
        if uv is not None: uv = np.asarray(uv, np.float64); v['u'], v['v'] = uv[:, 0], uv[:, 1]
        v['c'] = c
        if esp is not None and vd is None:
            Nn = -np.asarray(N, np.float64)                     # (CEX2 guarda la normal hacia dentro: coche_cab_cex)
            luz = 0.7 + 0.3 * np.clip(np.abs(Nn @ LUZ), 0, 1)
            q = np.round(Nn * 127).astype(np.int8).view(np.uint8).astype(np.uint32)
            vd = q[:, 0] | (q[:, 1] << 8) | (q[:, 2] << 16) | (np.round(luz * 255).astype(np.uint32) << 24)
        s.mallas.append(dict(lista=lista, tex=tex, v=v, nodo=(pieza << 8) | bits, esp=esp, vd=vd, grupo=grupo, kit=kit,
                             orden=len(s.mallas)))
    def bytes(s, colores, svl, ani, gho, kit_ban=0, kit_periodo=0.9, kit_col=0, brillo=1.0, f0=0.55, cola=None):
        M = sorted(s.mallas, key=lambda m: (m['lista'], m['tex'], m['orden']))
        inicio = [sum(1 for m in M if m['lista'] < l) for l in range(5)]
        nv = sum(len(m['v']) for m in M)
        recs = []; vd = []; grs = []; km = []; kv = []
        for k, m in enumerate(M):
            if m['grupo']: grs.append((k, m['grupo']))
            if m['esp'] is not None:
                recs.append((k, m['esp'][0], m['esp'][1], m['esp'][2], len(vd))); vd.extend(int(x) for x in m['vd'])
            if m['kit'] is not None:
                ca, ga, on, off = m['kit']; km.append((k, len(kv), on, off)); kv.extend(zip(ca, ga))
        e = [b'CEX2', struct.pack('<5I', 8, len(colores), len(recs), len(vd), len(grs))]
        for c in colores: e.append(struct.pack('<8I', *c))
        for r in recs: e.append(struct.pack('<IIiII', *r))
        e.append(struct.pack('<%dI' % len(vd), *vd))
        for g in grs: e.append(struct.pack('<2I', *g))
        e += [svl, ani, gho]
        if kit_ban or km:
            t = b''.join(struct.pack('<4I', *x) for x in km) + b''.join(struct.pack('<2B', int(a), int(b)) for a, b in kv)
            t += b'\0' * (-len(t) % 4)
            if cola:                                            # la cola 'KT2' (opcional; sin ella, todo como antes)
                larga = cola.get('animacion') is not None or cola.get('brillo') is not None or cola.get('rotulo') is not None   # (12 palabras: demo/main.c kit.rmod, kit.b1, kit.rot)
                t += struct.pack('<4sI6f', b'KT2\0', (13 if cola.get('alto') is not None else 12) if larga else 8, float(cola.get('alfa', 0.5)), *[float(x) for x in cola.get('asiento', (0, 0, 0, 1))], 0.0)
                if larga:
                    an = cola.get('animacion')
                    br = float(cola.get('brillo') or 0.75)
                    ro = cola.get('rotulo')
                    t += struct.pack('<I2fI', 0 if an is None else int(an) + 1, br, float(cola.get('brillo_noche') or br), 0 if ro is None else int(ro) + 1)
                    if cola.get('alto') is not None:           # (13 palabras: demo/main.c kit.alto, el alto del coche para el salto)
                        t += struct.pack('<f', float(cola['alto']))
            e.append(b'KIT1' + struct.pack('<4IfI2f', 9 + len(t) // 4, kit_ban, len(km), len(kv), kit_periodo, kit_col, brillo, f0) + t)
        e = b''.join(e); assert len(e) % 4 == 0
        out = [b'ORD7', struct.pack('<13I', len(M), nv, len(e) // 4, 1, len(s.tex), *inicio, 0, 0, 0)]
        off = 0
        for (w, h, fmt, lista, datos) in s.tex: out.append(struct.pack('<6I', w, h, fmt, lista, off, len(datos))); off += len(datos)
        i0 = 0
        for m in M:
            P = np.stack([m['v']['x'], m['v']['y'], m['v']['z']], 1).astype(np.float64)
            lo, hi = P.min(0), P.max(0); cc = (lo + hi) * 0.5; rad = float(np.sqrt(((P - cc) ** 2).sum(1).max()))
            out.append(struct.pack('<4f2Iii', cc[0], cc[1], cc[2], rad, i0, len(P), m['tex'], m['nodo'])); i0 += len(P)
        for m in M: out.append(m['v'].tobytes())
        out.append(e)
        b = b''.join(out); b += b'\0' * (-len(b) % 32)
        return b + b''.join(t[4] for t in s.tex), dict(mallas=len(M), vertices=nv, cex=len(recs), vd=len(vd),
                                                       tex=sum(len(t[4]) for t in s.tex), kit=len(kv))

# ------------------------------------------------------------------ ruedas del STL
def ruedas_stl(V, F):
    """las cuatro ruedas (unidades del STL, ejes del juego): por cuadrante (signo de x y de z) el contacto con el
    suelo, el circulo de la banda de rodadura (centro z, y; radio) y el ancho (x de dentro y de fuera). Devuelve
    {'r', 'y', 'x0', 'x1', 'z': (delante, detras)} con la media de los dos lados"""
    alto = V[:, 1].max() - V[:, 1].min(); y0 = V[:, 1].min(); res = {}
    N, _ = sm.normales_cara(V, F)
    for sz in (-1, 1):
        zs = []; rs = []; ys = []; x0s = []; x1s = []
        for sx in (-1, 1):
            m = (V[:, 0] * sx > 0) & (V[:, 2] * sz > 0)
            suelo = m & (V[:, 1] < y0 + 0.004 * alto)
            if suelo.sum() < 8: raise SystemExit('no se encuentra la rueda (%d, %d): --ruedas r,y,x0,x1,zd,zt' % (sx, sz))
            zc = float(np.median(V[suelo, 2])); xa = np.abs(V[suelo, 0]); xi, xo = float(xa.min()), float(xa.max())
            # banda de rodadura: lo mas bajo por franja de z, hasta donde empieza la carroceria (un salto en y)
            mm = m & (np.abs(V[:, 0]) >= xi) & (np.abs(V[:, 0]) <= xo)
            Z = V[mm, 2]; Y = V[mm, 1]; paso = 0.004 * alto * 4; pts = []
            for k in range(1, 60):
                for sg in (-1, 1):
                    a = zc + sg * (k - 1) * paso; q = (Z >= min(a, a + sg * paso)) & (Z < max(a, a + sg * paso))
                    if q.any(): pts.append((a + sg * paso * 0.5, float(Y[q].min())))
            pts = np.array(sorted(pts)); pts = pts[(pts[:, 1] < y0 + 0.14 * alto) & (pts[:, 1] > y0 + 0.015 * alto)]   # (sin el plano de apoyo)
            A = np.stack([2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))], 1); b = (pts ** 2).sum(1)
            (cz, cy, k3), *_ = np.linalg.lstsq(A, b, rcond=None); r = float(np.sqrt(k3 + cz * cz + cy * cy))
            # afinado: las caras de la banda (normal radial hacia fuera; el forro del paso mira hacia dentro)
            C = V[F].mean(1); lado = (C[:, 0] * sx >= xi) & (C[:, 0] * sx <= xo)
            for _ in range(4):
                dy = C[:, 1] - cy; dz = C[:, 2] - cz; dd = np.hypot(dy, dz)
                q = lado & (dd > r * 0.9) & (dd < r * 1.06) & ((N[:, 1] * dy + N[:, 2] * dz) > 0.8 * dd) & (C[:, 1] > y0 + 0.015 * alto)
                if q.sum() < 20: break
                A = np.stack([2 * C[q, 2], 2 * C[q, 1], np.ones(q.sum())], 1); bb = C[q, 2] ** 2 + C[q, 1] ** 2
                (cz, cy, k3), *_ = np.linalg.lstsq(A, bb, rcond=None); r = float(np.sqrt(k3 + cz * cz + cy * cy))
            # ancho: la banda de rodadura (dentro) y lo mas saliente del flanco (fuera)
            dd = np.hypot(C[:, 1] - cy, C[:, 2] - cz)
            q = (dd < r * 1.02) & (C[:, 0] * sx > 0) & (np.abs(N[:, 0]) < 0.3) & (dd > r * 0.95) & (C[:, 1] < cy)
            xi2 = xi                                             # (el apoyo, plano en un STL de impresion, da el ancho de la banda)
            q = (dd < r * 0.9) & (C[:, 0] * sx > xi2)
            xo2 = float(np.percentile(np.abs(V[F[q]][:, :, 0]), 99.5))
            zs.append(cz); rs.append(r); ys.append(cy); x0s.append(xi2); x1s.append(xo2)
        res[sz] = (np.mean(zs), np.mean(rs), np.mean(ys), np.mean(x0s), np.mean(x1s))
    return dict(z=(res[-1][0], res[1][0]), r=float(np.mean([res[-1][1], res[1][1]])), y=float(np.mean([res[-1][2], res[1][2]])),
                x0=float(np.mean([res[-1][3], res[1][3]])), x1=float(np.mean([res[-1][4], res[1][4]])))

def quita_ruedas(V, F, W):
    """fuera los triangulos de las ruedas y del paso de rueda del STL; devuelve V, F y, por eje, el radio del paso
    (la abertura del guardabarros: la menor distancia al eje de lo que queda por fuera de la rueda)"""
    C = V[F]; ra = []
    for zc in W['z']:
        dv = np.hypot(V[:, 1] - W['y'], V[:, 2] - zc)
        fuera = (np.abs(V[:, 0]) > W['x1'] + 0.01 * W['r']) & (V[:, 1] > W['y']) & (dv > W['r'] * 1.02) & (dv < W['r'] * 1.6)
        ra.append(float(dv[fuera].min()) + 0.02 * W['r'] if fuera.any() else W['r'] * 1.1)
    for zc, r in zip(W['z'], ra):
        C = V[F]; d = np.hypot(C[:, :, 1] - W['y'], C[:, :, 2] - zc)
        den = (d.max(1) < r) & (np.abs(C[:, :, 0]).max(1) < W['x1'] + 0.03 * W['r'])
        F = F[~den]
    V, F = sm.compacta(V, F)
    return V, F, ra

def forros(W, ra, suelo_y, n=12):
    """el forro negro de cada paso de rueda de la mitad x >= 0 (unidades del STL): la parte del cilindro del paso que
    queda por encima de los bajos, de la pared de dentro a la cara de fuera de la rueda, y su pared de dentro.
    Devuelve (V, F)"""
    Vs = []; Fs = []
    xi = W['x0'] - 0.1 * W['r']; xo = W['x1'] + 0.02 * W['r']
    for zc, r in zip(W['z'], ra):
        h = (suelo_y - W['y']) / r
        a0 = np.arcsin(np.clip(h, -1, 1)); angs = np.linspace(a0, np.pi - a0, n + 1)
        b = len(Vs) and sum(len(v) for v in Vs)
        P = [(x, W['y'] + r * np.sin(a), zc + r * np.cos(a)) for a in angs for x in (xi, xo)]
        P.append((xi, W['y'] + r * np.sin(a0), zc))
        Vs.append(np.array(P)); c = 2 * (n + 1)
        for i in range(n):
            Fs.append((b + 2 * i, b + 2 * i + 1, b + 2 * i + 3)); Fs.append((b + 2 * i, b + 2 * i + 3, b + 2 * i + 2))
            Fs.append((b + c, b + 2 * i + 2, b + 2 * i))
    return np.vstack(Vs), np.array(Fs, np.int64)

def placa(V, W, suelo_y):
    """placa negra de los bajos de la mitad x >= 0 (unidades del STL): del centro a la pared de dentro de los pasos de
    rueda, a la altura de los bajos, entre los extremos de los pasos. Devuelve (V, F)"""
    xi = W['x0'] - 0.1 * W['r']; z0 = W['z'][0] - W['r'] * 1.4; z1 = W['z'][1] + W['r'] * 1.4; y = suelo_y + 0.02 * W['r']
    return np.array([(0, y, z0), (xi, y, z0), (xi, y, z1), (0, y, z1)], float), np.array([(0, 1, 2), (0, 2, 3)], np.int64)

# ------------------------------------------------------------------ lo que se ve
def _mira(ojo, punto):
    f = np.array(punto, float) - ojo; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    M = np.zeros((4, 4))
    M[:3, 0] = r / 0.75; M[:3, 1] = u / 0.5625; M[:3, 2] = f; M[:3, 3] = f
    M[3, 0] = -(ojo @ r) / 0.75; M[3, 1] = -(ojo @ u) / 0.5625; M[3, 2] = M[3, 3] = -(ojo @ f)
    return M.astype(np.float32)

def camaras():
    """las del juego (tools/conv_coche.py camaras: seleccion, carrera con deriva, vuelta baja) y dos vueltas mas (alta
    y rasante) y la cenital"""
    C = []
    for k in range(48): a = 2 * np.pi * k / 48; C.append(_mira(np.array([6 * np.sin(a), 1.4, 6 * np.cos(a)]), [0, 0.2, 0]))
    for a in np.radians(np.arange(-100, 101, 10)):
        for h, d in ((2.4, 6.5), (1.9, 6.5), (2.9, 6.5), (2.4, 4.5)):
            o = np.array([d * np.sin(a), h, d * np.cos(a)]); C.append(_mira(o, -o * 0.9 + np.array([0, 1.1, 0])))
    for k in range(32): a = 2 * np.pi * k / 32; C.append(_mira(np.array([7 * np.sin(a), 0.9, 7 * np.cos(a)]), [0, 0.4, 0]))
    for k in range(32): a = 2 * np.pi * k / 32; C.append(_mira(np.array([5 * np.sin(a), 4.5, 5 * np.cos(a)]), [0, 0.5, 0]))
    for k in range(32): a = 2 * np.pi * k / 32; C.append(_mira(np.array([8 * np.sin(a), 0.45, 8 * np.cos(a)]), [0, 0.5, 0]))
    C.append(_mira(np.array([0.01, 9.0, 0.0]), [0, 0, -0.01]))
    return np.array(C, np.float32)

def visibles(V, F, Vt=None, Ft=None, res=(1600, 1200)):
    """mascara de los triangulos de (V, F) que ganan algun pixel desde alguna camara; (Vt, Ft): lo que ademas tapa"""
    import nativo
    lib = nativo.lib('visible')
    T = V[F].reshape(-1, 9)
    if Ft is not None and len(Ft): T = np.vstack([T, Vt[Ft].reshape(-1, 9)])
    T = np.ascontiguousarray(T, np.float32); op = np.ones(len(T), np.uint8); C = camaras()
    cuenta = np.zeros(len(T), np.int32); f = ctypes.POINTER(ctypes.c_float)
    lib.visibles(T.ctypes.data_as(f), len(T), op.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)), C.ctypes.data_as(f),
                 len(C), res[0], res[1], cuenta.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
    return cuenta[:len(F)] > 0

def crece(F, m, anillos):
    """la mascara m de triangulos mas `anillos` anillos de vecinos (por vertice)"""
    for _ in range(anillos):
        v = np.zeros(F.max() + 1, bool); v[F[m].ravel()] = True
        m = m | v[F].any(1)
    return m

def cilindro(x0, x1, y, z, r, n=16):
    """rueda de bulto (tapa en el vaciado)"""
    P = []; T = []
    for i in range(n):
        a = 2 * np.pi * i / n; P += [(x0, y + r * np.sin(a), z + r * np.cos(a)), (x1, y + r * np.sin(a), z + r * np.cos(a))]
    P += [(x0, y, z), (x1, y, z)]
    for i in range(n):
        j = (i + 1) % n
        T += [(2 * i, 2 * i + 1, 2 * j + 1), (2 * i, 2 * j + 1, 2 * j), (2 * n, 2 * i, 2 * j), (2 * n + 1, 2 * j + 1, 2 * i + 1)]
    return np.array(P, float), np.array(T, np.int64)

def junta(partes):
    Vs = []; Fs = []; b = 0
    for V, F in partes: Vs.append(V); Fs.append(F + b); b += len(V)
    return np.vstack(Vs), np.vstack(Fs)

# ------------------------------------------------------------------ superficie (para pegar las luces)
def profundidad(V, F, vista, h, v):
    """la superficie de la malla en el punto (h, v) de la vista: el valor del eje de la vista del triangulo mas
    exterior que lo contiene (None si no hay)"""
    eh, ev, ee, sg = sm.EJES[vista]
    T = V[F]; a = T[:, 0][:, [eh, ev]]; b = T[:, 1][:, [eh, ev]]; c = T[:, 2][:, [eh, ev]]
    p = np.array([h, v]); den = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = np.abs(den) > 1e-12; den = np.where(ok, den, 1.0)
    w1 = ((p[0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (p[1] - a[:, 1])) / den
    w2 = ((b[:, 0] - a[:, 0]) * (p[1] - a[:, 1]) - (p[0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / den
    ok &= (w1 >= -1e-9) & (w2 >= -1e-9) & (w1 + w2 <= 1 + 1e-9)
    if not ok.any(): return None
    d = T[:, 0, ee] + w1 * (T[:, 1, ee] - T[:, 0, ee]) + w2 * (T[:, 2, ee] - T[:, 0, ee])
    return float((d[ok] * sg).max() * sg)

def pega(V, F, vista, h, v, fuera):
    """punto 3D de la superficie en (h, v) de la vista, `fuera` metros hacia el que mira"""
    eh, ev, ee, sg = sm.EJES[vista]; d = profundidad(V, F, vista, h, v)
    if d is None: return None
    p = np.zeros(3); p[eh] = h; p[ev] = v; p[ee] = d + sg * fuera
    return p

# ------------------------------------------------------------------ la carroceria
def prepara(ruta, cfg, largo=4.87, ancho=1.84, alto=1.27, uniforme=False, gira=False, celda=0.014, ruedas=None, zc_donante=0.0,
            dice=print):
    """del STL a la mitad x >= 0 en metros, sin ruedas, sin lo que no se ve y con materiales. Devuelve un dict:
    V, F, M (la mitad), E (factores de escala), z0 (desplazamiento en z, unidades del STL), W (ruedas, unidades del
    STL), ra (radio de los pasos), suelo (altura de los bajos, STL), Vn / Fn (forros y placa, metros, la mitad)"""
    T = sm.lee_stl(ruta); V0, F = sm.suelda(T)
    mn, mx = V0.min(0), V0.max(0); c = (mn + mx) * 0.5
    sg = -1.0 if gira else 1.0
    V = np.stack([-sg * (V0[:, 0] - c[0]), V0[:, 2] - mn[2], sg * (V0[:, 1] - c[1])], 1)   # (una rotacion: sin espejo)
    dice('STL: %d triangulos, %d vertices; caja %.2f x %.2f x %.2f (ancho, alto, largo)' % (len(F), len(V), mx[0] - mn[0], mx[2] - mn[2], mx[1] - mn[1]))
    if ruedas: W = dict(r=ruedas[0], y=ruedas[1], x0=ruedas[2], x1=ruedas[3], z=(ruedas[4], ruedas[5]))
    else: W = ruedas_stl(V, F)
    dice('ruedas del STL: radio %.3f, eje a %.3f del suelo, banda de x %.3f a %.3f, ejes en z %.3f y %.3f (batalla %.3f)'
         % (W['r'], W['y'], W['x0'], W['x1'], W['z'][0], W['z'][1], W['z'][1] - W['z'][0]))
    # medidas del STL: largo, alto y el ancho de la carroceria (por debajo del 60 % del alto: sin los retrovisores)
    L = V[:, 2].max() - V[:, 2].min(); H = V[:, 1].max(); A = 2 * np.abs(V[V[:, 1] < 0.6 * H, 0]).max()
    ez = largo / L
    E = np.array([ez, ez, ez]) if uniforme else np.array([ancho / A, alto / H, ez])
    dice('escala: x %.5f, y %.5f, z %.5f m por unidad%s -> %.3f x %.3f x %.3f m (con retrovisores %.3f); un solo factor daria %.3f x %.3f'
         % (E[0], E[1], E[2], ' (uniforme)' if uniforme else '', A * E[0], H * E[1], L * E[2], 2 * np.abs(V[:, 0]).max() * E[0], A * ez, H * ez))
    V, F, ra = quita_ruedas(V, F, W)
    # la altura de los bajos entre los ejes (lo mas bajo de la carroceria por el centro)
    m = (V[:, 2] > W['z'][0] + W['r'] * 1.3) & (V[:, 2] < W['z'][1] - W['r'] * 1.3) & (np.abs(V[:, 0]) > W['x0'])
    suelo = float(np.percentile(V[m, 1], 1))
    Vf, Ff = forros(W, ra, suelo); Vp, Fp = placa(V, W, suelo)
    z0 = zc_donante / E[2] - (W['z'][0] + W['z'][1]) * 0.5       # el centro de los ejes, donde el del donante
    def esc(P): return (np.asarray(P, float) + (0.0, 0.0, z0)) * E
    V = esc(V); Vn, Fn = junta([(esc(Vf), Ff), (esc(Vp), Fp)])
    On, Oa = sm.normales_cara(V, F); Oc = V[F].mean(1)           # el STL entero (ya escalado): de aqui salen las normales
    # los bajos por el centro (transmision, escape) hasta pasado el eje trasero: debajo de la placa, fuera
    C = V[F]; yb = (suelo + 0.02 * W['r']) * E[1]
    den = (C[:, :, 1].max(1) < yb) & (np.abs(C[:, :, 0]).max(1) < (W['x0'] - 0.1 * W['r']) * E[0]) & \
          (C[:, :, 2].max(1) < (W['z'][1] + z0 + 1.4 * W['r']) * E[2]) & (C[:, :, 2].min(1) > (W['z'][0] + z0 - 1.4 * W['r']) * E[2])
    F = F[~den]; V, F = sm.compacta(V, F)
    V, F = sm.mitad(V, F)
    M = np.zeros(len(F), np.int64)
    V, F, M = sm.agrupa(V, F, celda, M)
    dice('rejilla de %.0f mm (media carroceria, sin ruedas): %d triangulos' % (celda * 1000, len(F)))
    # lo que no se ve: con la otra mitad, los forros, la placa y unas ruedas de bulto tapando
    Ve, Fe = sm.espejo(V, F); tap = [sm.espejo(Vn, Fn)]
    rm = W['r'] * E[1]
    for zc in W['z']:
        for sx in (-1, 1):
            tap.append(cilindro(sx * W['x1'] * E[0], sx * (W['x1'] * E[0] - 0.2), W['y'] * E[1], (zc + z0) * E[2], rm))
    Vt, Ft = junta(tap)
    vis = visibles(Ve, Fe, Vt, Ft); n = len(F)
    vis = vis[:n] | vis[n:]                                      # (se ve ella o su espejo)
    vis = crece(F, vis, 2)
    F = F[vis]; M = M[vis]; V, F = sm.compacta(V, F)
    dice('sin lo que no se ve desde las camaras del juego: %d triangulos' % len(F))
    # materiales por zonas (poligonos en unidades del STL -> metros)
    eh = {'arriba': (2, 0), 'abajo': (2, 0), 'lado': (2, 1), 'frente': (0, 1), 'atras': (0, 1)}
    zs = []
    for z in cfg.get('zonas', []):
        h, v = eh[z['vista']]; e = sm.EJES[z['vista']][2]
        def conv(a, eje): return (a + (z0 if eje == 2 else 0.0)) * E[eje]
        q = dict(z); q['pol'] = [(conv(a, h), conv(b, v)) for a, b in z['pol']]
        if z.get('prof') is not None: q['prof'] = sorted(conv(a, e) for a in z['prof'])
        zs.append(q)
    V, F, M = sm.zonas(V, F, M, zs)
    for k in sorted(set(M.tolist())): dice('   material %d: %d triangulos' % (k, int((M == k).sum())))
    return dict(V=V, F=F, M=M, E=E, z0=z0, W=W, ra=ra, suelo=suelo, Vn=Vn, Fn=Fn, esc=esc, On=On, Oa=Oa, Oc=Oc)

def nivel(B, objetivo, dice=print):
    """la carroceria entera (las dos mitades) con `objetivo` triangulos: V, F, M"""
    V, F, M = sm.simplifica(B['V'], B['F'], B['M'], max(4, objetivo // 2), peso={MAT_CRISTAL: 0.5})
    nv = 0
    if B.get('limpia', True):                                   # (Rev 2.15.43) las cuchillas del colapso: volteadas
        F, M, nv = sm.voltea_cuchillas(V, F, M)
    # lo que tras simplificar ya no se ve (caras de dentro de los huecos): fuera, con un anillo de margen
    Ve, Fe, Me = sm.espejo(V, F, M); Vt, Ft = sm.espejo(B['Vn'], B['Fn'])
    vis = crece(Fe, visibles(Ve, Fe, Vt, Ft), 1)
    Fe = Fe[vis]; Me = Me[vis]
    ns = 0
    if B.get('limpia', True):                                   # (Rev 2.15.43) los trozos sueltos que el colapso deja flotando
        sel = sueltos(Ve, Fe, Vt, Ft); ns = int(sel.sum()); Fe = Fe[~sel]; Me = Me[~sel]
    Ve, Fe = sm.compacta(Ve, Fe)
    dice('nivel de %d: %d triangulos (%d vistos; %d cuchillas volteadas, %d triangulos sueltos fuera)' % (objetivo, len(F) * 2, len(Fe), nv, ns))
    return Ve, Fe, Me

def sueltos(V, F, Vt, Ft, maximo=12, tol=0.006, paso=0.004):
    """(Rev 2.15.43) los triangulos de los trozos conexos de la carroceria de hasta `maximo` triangulos que no tocan (a
    menos de tol) ni el resto ni los forros y la placa (Vt, Ft): tiras de los bajos y bordes que el colapso separa y
    se ven flotando (la misma comprobacion que tools/coche_revisa.py, aqui sin sus dependencias: muestras cada `paso`
    sobre los triangulos)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    T = np.concatenate([V[F], Vt[Ft]]); n = len(F)
    _, u = np.unique(np.round(T.reshape(-1, 3) / 2e-4).astype(np.int64), axis=0, return_inverse=True)
    u = u.reshape(-1, 3); nv = int(u.max()) + 1
    g = coo_matrix((np.ones(2 * len(u), bool), (np.concatenate((u[:, 0], u[:, 1])), np.concatenate((u[:, 1], u[:, 2])))), shape=(nv, nv))
    lab = connected_components(g, directed=False)[1][u[:, 0]]
    cnt = np.bincount(lab)
    peq = [k for k in np.unique(lab[:n]) if cnt[k] <= maximo and not (lab[n:] == k).any()]
    if not peq: return np.zeros(n, bool)
    def muestras(Q):
        k = int(np.clip(np.ceil(np.linalg.norm(Q - np.roll(Q, 1, axis=1), axis=2).max() / paso), 1, 64))
        a, b = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); ok = a + b <= k; a, b = a[ok] / k, b[ok] / k
        return (Q[:, 0, None] + (Q[:, 1] - Q[:, 0])[:, None] * a[None, :, None] + (Q[:, 2] - Q[:, 0])[:, None] * b[None, :, None]).reshape(-1, 3)
    fuera = []
    for k in peq:
        sel = lab == k; Pk = muestras(T[sel])
        lo, hi = Pk.min(0) - tol - paso, Pk.max(0) + tol + paso
        cerca = ~sel & np.all((T.max(1) >= lo) & (T.min(1) <= hi), axis=1)
        if not cerca.any(): fuera.append(k); continue
        d, _ = cKDTree(muestras(T[cerca])).query(Pk)
        if d.min() > tol + paso * 0.5: fuera.append(k)
    return np.isin(lab[:n], fuera)

def normales_stl(B, P, N, radio=0.045, giro=0.5):
    """las normales de la malla decimada (P posiciones, N normales por esquina) cambiadas por las del STL original:
    media por area de las normales de los triangulos originales con el centro a menos de `radio` m y que miran hacia
    el mismo lado que la esquina (coseno >= giro: asi cada lado de una arista viva coge solo los suyos). Las facetas
    de la decimacion dejan de verse en el reflejo; sin triangulos cerca, la normal que habia"""
    from scipy.spatial import cKDTree
    if '_arbol' not in B: B['_arbol'] = cKDTree(B['Oc'])
    res = N.copy()
    for i, L in enumerate(B['_arbol'].query_ball_point(P, radio)):
        if not L: continue
        L = np.array(sorted(L)); n = B['On'][L]; d = n @ N[i]; ok = d >= giro
        if not ok.any(): continue
        w = B['Oa'][L][ok] * (1.0 - np.linalg.norm(B['Oc'][L][ok] - P[i], axis=1) / radio).clip(0.05)
        m = (n[ok] * w[:, None]).sum(0); l = np.linalg.norm(m)
        if l > 1e-9: res[i] = m / l
    return res

def _normales_lisas(Pa, P, N):
    """las normales de un panel que mira arriba (capo) como una superficie suave: nx (impar en x) y nz (par) ajustados
    por minimos cuadrados a un polinomio de grado 2 en (z, |x|) sobre las normales del STL de sus vertices; ny lo que
    falte. Quita el relieve (nervios, juntas) que el mapa de entorno ensenaba como manchas; el borde del panel sigue
    siendo arista viva (los vertices de fuera no se tocan). Pa: posiciones con |x|; P: las de verdad"""
    z = Pa[:, 2] - Pa[:, 2].mean(); x = Pa[:, 0]; sg = np.where(P[:, 0] < 0, -1.0, 1.0)
    A = np.stack([x, x * z, x * x, x * z * z], 1); cx, *_ = np.linalg.lstsq(A, N[:, 0] * sg, rcond=None)
    Bm = np.stack([np.ones(len(z)), z, z * z, x * x, x * x * z], 1); cz, *_ = np.linalg.lstsq(Bm, N[:, 2], rcond=None)
    nx = (A @ cx) * sg; nz = Bm @ cz; ny = np.sqrt(np.clip(1.0 - nx * nx - nz * nz, 0.05, 1.0))
    R = np.stack([nx, ny, nz], 1)
    return R / np.linalg.norm(R, axis=1)[:, None]

# ------------------------------------------------------------------ el fichero
PINTURA = 0xFF0E0E12            # negro (con un punto de azul): lo que se ve es el reflejo, que se suma
# Los 8 colores de la ficha (ranura 0 del CEX2): todos el mismo. DECISION del usuario ("no quiero que se pueda cambiar
# el color del Pontiac Firebird"): siempre negro; la bandera KIT_COLOR_FIJO hace que la demo use el color 1 guarde lo
# que guarde la licencia, y tools/menu_coche.py / tools/salon_coche.py quitan el aviso "Y COLOR" y sus filas del Salon.
PINTURAS = [PINTURA] * 8
ESP_PINTURA, ESP_CRISTAL, ESP_PILOTO = 0xFFD8D8D8, 0xFF8494B8, 0xFF303034
ESP_PINTURA_LADO, ESP_CRISTAL_LADO = 0xFF484848, 0xFF465270   # los costados (lo que no mira arriba): casi negros
LADO_NY = 0.42                  # componente y de la normal de la cara por debajo de la cual es costado   # el especular (color base x mapa de entorno)
FIJO_CRISTAL, FIJO_PILOTO = 0xFF05080E, 0xFF000000   # (cristal: el tinte del ahumado; va mezclado por el alfa)
NEGRO = 0xFF040404

def _hull(P):
    """envolvente convexa como trozo de SVL1: (vertices, aristas [(a, b, n1, n2)]) (tools/conv_coche.py volumenes)"""
    from scipy.spatial import ConvexHull
    P = np.unique(np.round(np.asarray(P, np.float64), 4), axis=0)
    try: H = ConvexHull(P)
    except Exception: return None
    usa = sorted(set(int(i) for i in H.simplices.ravel())); nuevo = {v: i for i, v in enumerate(usa)}; aris = []
    orden = sorted(range(len(H.simplices)), key=lambda i: tuple(sorted(int(x) for x in H.simplices[i])))
    for i in orden:
        t = [int(x) for x in H.simplices[i]]; n = H.equations[i][:3]
        a, c, d = (nuevo[v] for v in t)
        if np.dot(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]), n) < 0: c, d = d, c
        for x, y in ((a, c), (c, d), (d, a)):
            for e in aris:
                if e[0] == y and e[1] == x and e[3] is None: e[3] = n; break
            else: aris.append([x, y, n, None])
    return P[usa].astype(np.float32), aris

REJ_VOL = 0.15                  # rejilla (m) de x, y de los puntos de cada franja de volumenes()

def volumenes(V, ruedas, franjas=7, F=None, solape=0.05):
    """trozos convexos de la sombra: la carroceria por franjas de z (solapadas 5 cm) y un cilindro por rueda. Con F (los
    triangulos de V) cada franja es el trozo de la malla entre sus dos planos: sus vertices y los cortes de las aristas
    con los planos. Sin los cortes, con una malla de pocos vertices, la envolvente de los que caian dentro eran laminas
    sueltas y torcidas (el fantasma de la Contrarreloj y los volumenes de sombra salian a tiras con huecos).
    solape = 0 (el fantasma): las tapas de dos franjas vecinas caen en el mismo plano y conv_coche.fantasma las quita"""
    z0, z1 = V[:, 2].min(), V[:, 2].max(); res = []
    E = None
    if F is not None:
        E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    def corte(c):
        A, B = V[E[:, 0]], V[E[:, 1]]; m = (A[:, 2] - c) * (B[:, 2] - c) < 0
        t = (c - A[m, 2]) / (B[m, 2] - A[m, 2]); return A[m] + (B[m] - A[m]) * t[:, None]
    for k in range(franjas):
        a = z0 + (z1 - z0) * k / franjas; b = z0 + (z1 - z0) * (k + 1) / franjas
        P = V[(V[:, 2] >= a - solape) & (V[:, 2] <= b + solape)]
        if E is not None: P = np.concatenate([P, corte(a - solape), corte(b + solape)])
        if E is not None:
            P = P.copy(); P[:, :2] = np.round(P[:, :2] / REJ_VOL) * REJ_VOL   # (menos vertices casi iguales en la envolvente)
        if len(P) >= 4:
            h = _hull(P)
            if h: res.append(h)
    for (x, y, z, r, a) in ruedas:
        P, _ = cilindro(x - a, x + a, y, z, r, 12); h = _hull(P[:-2])
        if h: res.append(h)
    return res

def _cuad(Sa, lista, tex, P4, c, uv=None, **kw):
    """un cuadrilatero (a, b, c, d en orden de contorno) como tira"""
    P4 = np.asarray(P4); o = [0, 1, 3, 2]
    Sa.malla(lista, tex, P4[o], c, None if uv is None else np.asarray(uv)[o], **kw)

def _rgb(c, f=1.0): return 0xFF000000 | int(min(255, c[0] * f)) << 16 | int(min(255, c[1] * f)) << 8 | int(min(255, c[2] * f))

def placa_rgba(m, w=128, h=64):
    """la matricula dibujada aqui (nada de fotos): placa azul con borde y letras amarillas, el rotulo de arriba, el
    texto grande, la pegatina del mes (rojo sobre blanco) a la izquierda y la del ano (negro sobre amarillo) a la
    derecha. Con la DejaVu Sans Bold del paquete (tools/fuentes.py), a 4x y reducida"""
    from PIL import Image, ImageDraw
    import fuentes
    SS = 4; W, H = w * SS, h * SS
    AZ, AM = (22, 78, 168, 255), (250, 222, 40, 255)
    im = Image.new('RGBA', (W, H), (236, 236, 236, 255)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([SS, SS, W - SS - 1, H - SS - 1], radius=5 * SS, fill=AZ, outline=AM, width=SS + SS // 2)
    def texto(t, caja, color, estrecha=1.0):
        """t dentro de la caja (x0, y0, x1, y1), tan alto como quepa; estrecha: factor de ancho de las letras"""
        x0, y0, x1, y1 = [int(v * SS) for v in caja]; tam = int((y1 - y0) * 1.4)
        while True:
            f = fuentes.cargar('DejaVuSans-Bold.ttf', tam); bb = f.getbbox(t)
            tw, th = (bb[2] - bb[0]) * estrecha, bb[3] - bb[1]
            if (tw <= x1 - x0 and th <= y1 - y0) or tam <= 6: break
            tam = max(6, int(tam * min((x1 - x0) / tw, (y1 - y0) / th) * 0.98))
        c = Image.new('RGBA', (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), (0, 0, 0, 0))
        ImageDraw.Draw(c).text((2 - bb[0], 2 - bb[1]), t, font=f, fill=color)
        c = c.resize((max(1, int(c.width * estrecha)), c.height), Image.LANCZOS)
        im.alpha_composite(c, ((x0 + x1 - c.width) // 2, (y0 + y1 - c.height) // 2))
    if m.get('mes'):
        d.rectangle([9 * SS, 9 * SS, 31 * SS, 19 * SS], fill=(246, 246, 246, 255)); texto(m['mes'], (10, 10, 30, 18), (196, 20, 24, 255))
    if m.get('ano'):
        d.rectangle([99 * SS, 9 * SS, 119 * SS, 19 * SS], fill=AM); texto(m['ano'], (100, 10.5, 118, 17.5), (16, 16, 16, 255))
    if m.get('arriba'): texto(m['arriba'], (34, 9.5, 96, 18.5), AM)
    if m.get('grande'): texto(m['grande'], (9, 22, 119, 57), AM, 0.74)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.uint8).copy()

def luces(Sa, V, F, cfg, B, bits_delante=0):
    """escaner, faros y pilotos pegados a la superficie de la carroceria (V, F en metros). Devuelve el numero de
    columnas del escaner"""
    E = B['E']; z0 = B['z0']
    def m(vista, h, v):                                         # unidades del STL -> metros en la vista
        eh, ev = sm.EJES[vista][0], sm.EJES[vista][1]
        return (h + (z0 if eh == 2 else 0)) * E[eh], (v + (z0 if ev == 2 else 0)) * E[ev]
    def punto(vista, h, v, fuera, ref=None):
        a, b = m(vista, h, v); p = pega(V, F, vista, a, b, fuera)
        if p is None:
            if ref is None: return None
            p = ref.copy(); p[sm.EJES[vista][0]] = a; p[sm.EJES[vista][1]] = b
        return p
    a = np.full((8, 8, 4), 255, np.uint8)
    t_luz = Sa.textura_rgba('luz', a, 2, 1, 0x400)
    ncol = 0
    e = cfg.get('escaner')
    if e:
        x0, y0, x1, y1 = e['caja']; n = int(e['columnas']); ncol = n; vista = e['vista']; hh = (y1 - y0) * float(e.get('halo', 1.0))
        dx = (x1 - x0) / n; xs = [x0 - dx * 0.5] + [x0 + dx * (i + 0.5) for i in range(n)] + [x1 + dx * 0.5]
        can = [0] + list(range(n)) + [n - 1]; gx = [0] + [255] * n + [0]
        ref = punto(vista, (x0 + x1) * 0.5, (y0 + y1) * 0.5, 0.008)
        if ref is None: raise SystemExit('escaner: la caja no cae sobre la carroceria')
        filas = [(y0 - hh, 0), (y0, 255), (y1, 255), (y1 + hh, 0)]
        G = [[punto(vista, x, y, 0.008, ref) for x in xs] for y, _ in filas]
        on = _rgb(e['color'])
        lente = [punto(vista, x0, y0, 0.004, ref), punto(vista, x1, y0, 0.004, ref), punto(vista, x1, y1, 0.004, ref), punto(vista, x0, y1, 0.004, ref)]
        _cuad(Sa, 0, -1, lente, _rgb(e['color'], 0.16), bits=bits_delante)
        for r in range(3):
            P = []; ca = []; ga = []
            for i in range(n + 2):
                for rr in (r, r + 1): P.append(G[rr][i]); ca.append(can[i]); ga.append(gx[i] * filas[rr][1] // 255)
            Sa.malla(2, t_luz, P, 0xFF000000, np.zeros((len(P), 2)), bits=bits_delante, kit=(ca, ga, on, 0xFF000000))
            if r == 1 and e.get('nucleo'):                       # el nucleo: otra pasada aditiva de la fila central, mas clara
                Sa.malla(2, t_luz, [q + (0, 0, -0.001) for q in P], 0xFF000000, np.zeros((len(P), 2)), bits=bits_delante,
                         kit=(ca, ga, _rgb(e['nucleo']), 0xFF000000))
    f = cfg.get('faros')
    if f:
        vista = f['vista']
        for (x0, y0, x1, y1, color) in f['lentes']:
            for sx in (1, -1):
                q = [punto(vista, sx * x, y, 0.005) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
                if any(p is None for p in q): continue
                _cuad(Sa, 0, -1, q, 0xFFB4B4A0 if color == 'blanco' else 0xFFA05008, bits=bits_delante)
                if color == 'blanco':
                    q = [p + (0, 0, -0.004) for p in q]
                    _cuad(Sa, 2, t_luz, q, 0xFFFFF4D0, np.zeros((4, 2)), grupo=G_FARO, bits=bits_delante)
    mt = cfg.get('matricula')
    if mt:                                                      # placa plana, vertical, 4 mm por fuera de su hueco (1 cm hasta la 2.15.42: se veia flotar)
        vista = mt['vista']; eh, ev, ee, sg = sm.EJES[vista]; ch, cv = m(vista, *mt['centro'])
        a2, h2 = float(mt['ancho']) * 0.5, float(mt['alto']) * 0.5
        ds = [profundidad(V, F, vista, ch + i * a2, cv + j * h2) for i in (-0.9, 0, 0.9) for j in (-0.9, 0, 0.9)]
        ds = [x for x in ds if x is not None]
        if ds:
            dp = max(x * sg for x in ds) * sg + sg * (0.004 if B.get('limpia', True) else 0.010); q = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                pp = np.zeros(3); pp[eh] = ch + i * a2; pp[ev] = cv + j * h2; pp[ee] = dp; q.append(pp)
            t_mat = Sa.textura_rgba('matricula', placa_rgba(mt), 0, 1)
            u0, u1 = (0.0, 1.0) if vista == 'atras' else (1.0, 0.0)   # (desde detras -x queda a la izquierda)
            _cuad(Sa, 0, t_mat, q, 0xFFE8E8E8, [(u0, 1), (u1, 1), (u1, 0), (u0, 0)])
    p = cfg.get('pilotos')
    if p:
        # Lamas de geometria (pedido: "las rejillas negras horizontales"): la rejilla de puntos de 8x8 de antes se
        # empastaba con el filtro bilineal a la distancia de carrera (un punto < 1 px: dos rectangulos rojos lisos).
        # Cada bloque: `lamas` cintas rojas (lleno = parte roja del paso; el resto es el panel negro de debajo), cada
        # una en `celdas` tramos separados por una rendija, pegadas a la superficie por columnas. Opacas, sin textura:
        # una malla por bloque y estado (G_PILOTOS apagado, G_NOCHE, G_FRENO), solo se dibuja una
        vista = p['vista']; nl = int(p.get('lamas', 7)); lleno = float(p.get('lleno', 0.66)); nce = int(p.get('celdas', 3)); ren = float(p.get('rendija', 0.3))
        apa = p.get('apagado')
        for (x0, y0, x1, y1) in p['rejillas']:
            paso = (y1 - y0) / nl; xs = [x0 + (x1 - x0) * k / 3 for k in range(4)]
            for sx in (1, -1):
                R = []
                for l in range(nl):
                    ya = y0 + paso * (l + (1 - lleno) * 0.5); yb = ya + paso * lleno
                    R.append([punto(vista, sx * x, y, 0.006) for x in xs for y in (ya, yb)])
                if any(q is None for fila in R for q in fila): continue
                P = []
                for i, fila in enumerate(R):
                    if i: P += [P[-1], fila[0]]
                    P += fila
                P = np.array(P)
                # (apagado = None: sin lamas, el panel negro ahumado continuo de lado a lado; solo se ven al encenderse)
                for col, gr in ((apa, G_PILOTOS), (p.get('noche', [150, 14, 10]), G_NOCHE), (p.get('freno', [255, 44, 20]), G_FRENO)):
                    if col is not None: Sa.malla(0, -1, P, _rgb(col), grupo=gr)
                D = []                                          # las rendijas verticales entre celdas (siempre: rojo casi negro)
                for c in range(1, nce):
                    xc = x0 + (x1 - x0) * c / nce
                    q = [punto(vista, sx * (xc + dx), y, 0.009) for dx in (-ren * 0.5, ren * 0.5) for y in (y0, (y0 + y1) * 0.5, y1)]
                    if any(pp is None for pp in q): continue
                    q = [q[0], q[3], q[1], q[4], q[2], q[5]]
                    if D: D += [D[-1], q[0]]
                    D += q
                for gr in (G_NOCHE, G_FRENO):
                    if D: Sa.malla(0, -1, D, 0xFF140303, grupo=gr)
        for (x0, y0, x1, y1) in p.get('ambar', []):             # el bloque ambar: grupo 8 (de noche o en tunel, con o sin freno)
            paso = (y1 - y0) / nl
            for sx in (1, -1):
                P = []
                for l in range(nl):
                    ya = y0 + paso * (l + (1 - lleno) * 0.5); yb = ya + paso * lleno
                    fila = [punto(vista, sx * x, y, 0.006) for x in (x0, x1) for y in (ya, yb)]
                    if any(q is None for q in fila): P = None; break
                    if P: P += [P[-1], fila[0]]
                    P += fila
                if P: Sa.malla(0, -1, np.array(P), _rgb(p.get('color_ambar', [150, 80, 14])), grupo=G_NOCHE_SIEMPRE)
    return ncol

def lineas(Sa, V, F, cfg, B, paso=0.13, fuera=0.008):
    """lineas de panel y molduras (cfg['lineas']): cada polilinea de una vista, muestreada cada `paso` m y pegada a la
    superficie `fuera` m por delante, como una cinta de su ancho (m) sin textura ni luz. Las de 'centro' empiezan en
    el plano de simetria y se hacen una vez con su espejo a continuacion; las demas, una por lado. Devuelve (mallas,
    vertices)"""
    E = B['E']; z0 = B['z0']; nm = nv = 0
    for L in cfg.get('lineas', []):
        vista = L['vista']; eh, ev, ee, sg = sm.EJES[vista]
        pts = np.array([((h + (z0 if eh == 2 else 0)) * E[eh], (v + (z0 if ev == 2 else 0)) * E[ev]) for h, v in L['pts']], float)
        if L.get('centro'):                                     # el espejo delante (x es h en 'atras' / 'frente' y v en 'arriba')
            ex = 0 if eh == 0 else 1
            esp = pts[::-1].copy(); esp[:, ex] *= -1; pts = np.vstack([esp[:-1], pts])
        Q = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(1, int(np.ceil(np.linalg.norm(b - a) / paso)))
            for k in range(1, n + 1): Q.append(a + (b - a) * k / n)
        Q = np.array(Q); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
        Nn = np.stack([-T[:, 1], T[:, 0]], 1) * float(L['ancho']) * 0.5
        for sx in ((1,) if L.get('centro') else (1, -1)):
            P = []
            for q, n in zip(Q, Nn):
                par = []
                for s_ in (-1, 1):
                    h, v = q + s_ * n; pp = pega(V, F, vista, h, v, float(L.get('fuera', fuera)))
                    if pp is None: pp = pega(V, F, vista, q[0], q[1], float(L.get('fuera', fuera)))
                    if pp is None: par = None; break
                    if sx < 0: pp = pp * (-1, 1, 1)
                    par.append(pp)
                if par is None:
                    if len(P) >= 4: Sa.malla(0, -1, P, _rgb(L['color'])); nm += 1; nv += len(P)
                    P = []
                else: P += par
            if len(P) >= 4: Sa.malla(0, -1, P, _rgb(L['color'])); nm += 1; nv += len(P)
    return nm, nv

def rotulo_boost(w=128, h=16, texto='TURBO BOOST'):
    """el rotulo del turbo boost para el HUD (demo/main.c boost_hud_dibuja lo dibuja 1:1 encima de la barra de carga):
    RGBA (h, w, 4). Con la estetica de los rotulos "Tiempo" / "Puntuacion" del HUD del juego: negrita en cursiva, relleno
    en degradado de amarillo (arriba) a naranja (abajo) y contorno azul noche. Se dibuja a 4x y se reduce (bordes
    suaves: ARGB4444). Sin datos del juego: la fuente es tools/fuentes/DejaVuSans-Bold.ttf"""
    from PIL import Image, ImageDraw, ImageFilter
    import fuentes
    E = 4; W, H = w * E, h * E
    f = fuentes.cargar('DejaVuSans-Bold.ttf', 11 * E)
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    bb = d.textbbox((0, 0), texto, font=f)
    d.text((5 * E - bb[0], (H - (bb[3] - bb[1])) // 2 - bb[1]), texto, font=f, fill=255)
    k = 0.24                                                    # la cursiva: cada fila se corre a la derecha hacia arriba
    m = m.transform((W, H), Image.AFFINE, (1, k, -k * H * 0.5, 0, 1, 0), Image.BICUBIC)
    borde = m.filter(ImageFilter.MaxFilter(2 * E + 1))          # el contorno: el relleno ensanchado 1 px (a 1x)
    rl = np.asarray(m.resize((w, h), Image.LANCZOS)).astype(np.float64) / 255.0
    bo = np.asarray(borde.resize((w, h), Image.LANCZOS)).astype(np.float64) / 255.0
    ys = np.nonzero(rl.max(1) > 0.5)[0]; y0, y1 = (int(ys[0]), int(ys[-1])) if len(ys) else (0, h - 1)
    g = np.clip((np.arange(h) - y0) / max(y1 - y0, 1), 0, 1)[:, None, None]
    relleno = np.array([255.0, 244.0, 96.0]) * (1 - g) + np.array([255.0, 128.0, 16.0]) * g
    contorno = np.array([14.0, 22.0, 78.0])
    a = np.zeros((h, w, 4), np.float64)
    a[..., :3] = contorno + (relleno - contorno) * rl[..., None]
    a[..., 3] = np.clip(np.maximum(rl, bo), 0, 1) * 255.0
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


def construye(B, D, cfg, objetivo, ligero=False, llantas=0.45, interior=None, dice=print, tapacubos=True):
    """el fichero ORD7 (bytes) con la carroceria de B (prepara) a `objetivo` triangulos y las ruedas, la sombra y la
    tabla ANI1 del donante D (lee_ord7)"""
    import conv_coche as cc
    V, F, M = nivel(B, objetivo, dice)
    E = B['E']; W = B['W']; z0 = B['z0']; Sa = Sal()
    # --- texturas y mallas del donante: ruedas (4..11) y sombra (12)
    def tex_d(ti):
        if ti < 0: return -1
        w, h, fmt, lista, off, tam = D['tex'][ti]
        return Sa.textura(('d', ti), w, h, fmt, lista, D['blob'][off:off + tam])
    env = None
    for mk in sorted(D['esp']):
        tipo, ran, fijo, v0 = D['esp'][mk]
        if tipo == 2 and ran >= 0 and D['mall'][mk][6] >= 0 and D['tex'][D['mall'][mk][6]][3] == 0: env = D['mall'][mk][6]; break
    if env is None: raise SystemExit('el donante no tiene pintura con mapa de entorno')
    t_env = tex_d(env)
    w_, h_, fmt_, _, off_, tam_ = D['tex'][env]                   # el mismo mapa en la lista translucida (los cristales)
    t_env2 = Sa.textura(('d2', env), w_, h_, fmt_, 2, D['blob'][off_:off_ + tam_])
    dv = D['v']; Pd = np.stack([dv['x'], dv['y'], dv['z']], 1).astype(np.float64)
    def de_pieza(p):
        return [k for k, m in enumerate(D['mall']) if (m[7] >> 8) & 0xFF == p]
    cuerpo = np.concatenate([np.arange(D['mall'][k][4], D['mall'][k][4] + D['mall'][k][5]) for k in de_pieza(0)])
    cd0, cd1 = Pd[cuerpo].min(0), Pd[cuerpo].max(0)
    ck0, ck1 = V.min(0), V.max(0)
    fr = W['r'] * E[1] / D['ani'][1]                             # las ruedas del donante, al radio del STL
    pz = D['pz'].copy(); ruedas_v = []
    for k in range(4):
        idx = np.concatenate([np.arange(D['mall'][j][4], D['mall'][j][4] + D['mall'][j][5]) for j in de_pieza(P_RUEDA + k)])
        sx = -1.0 if pz[P_RUEDA + k][0] < 0 else 1.0
        fuera = float((Pd[idx][:, 0] * sx).max()) * fr; dentro = float((Pd[idx][:, 0] * sx).min()) * fr
        x = sx * (W['x1'] * E[0] - fuera); z = (W['z'][0 if pz[P_RUEDA + k][2] < 0 else 1] + z0) * E[2]
        for b in (P_PINZA, P_RUEDA): pz[b + k][0] = x; pz[b + k][1] = D['pz'][b + k][1] * fr; pz[b + k][2] = z
        ruedas_v.append((x + sx * (fuera + dentro) * 0.5, W['r'] * E[1], z, W['r'] * E[1], (fuera - dentro) * 0.5))
    dice('ruedas: las del donante x %.3f (radio %.3f m); pivotes %s' % (fr, W['r'] * E[1], ', '.join('(%.3f %.3f %.3f)' % tuple(pz[P_RUEDA + k][:3]) for k in range(4))))
    lista_de = lambda k: sum(1 for l in range(1, 5) if k >= D['ini'][l])
    for k, m in enumerate(D['mall']):
        p = (m[7] >> 8) & 0xFF
        if not (P_PINZA <= p < P_RUEDA + 4 or p == P_SOMBRA): continue
        i0, n = m[4], m[5]; P = Pd[i0:i0 + n].copy(); c = dv['c'][i0:i0 + n].copy()
        if p == P_SOMBRA:
            P[:, 0] *= (ck1[0] + 0.03) / cd1[0]
            P[:, 2] = ck0[2] + (P[:, 2] - cd0[2]) * (ck1[2] - ck0[2]) / (cd1[2] - cd0[2])
        else: P *= fr
        esp = D['esp'].get(k); gr = D['grp'].get(k, 0)
        if p != P_SOMBRA and not gr and llantas != 1.0:           # llantas y pinzas oscuras (el color del vertice modula la textura)
            ll = llantas if p >= P_RUEDA else llantas * 0.5
            r = ((c >> 16) & 255) * ll; g = ((c >> 8) & 255) * ll; b = (c & 255) * ll
            c = (c & 0xFF000000) | (r.astype(np.uint32) << 16) | (g.astype(np.uint32) << 8) | b.astype(np.uint32)
        bits = m[7] & 0xFFFF0000 if m[7] >= 0 else 0
        if not ligero: bits = 0
        Sa.malla(lista_de(k), tex_d(m[6]), P, c, np.stack([dv['u'][i0:i0 + n], dv['v'][i0:i0 + n]], 1), pieza=p, bits=bits,
                 esp=None if esp is None else esp[:3], vd=None if esp is None else D['vd'][esp[3]:esp[3] + n], grupo=gr)
    if tapacubos:                                               # tapacubos negro liso con un aro fino gris (gira con la rueda)
        n = 14; rr = W['r'] * E[1]; r0, r1 = rr * 0.63, rr * 0.69
        for k in range(4):
            sx = -1.0 if pz[P_RUEDA + k][0] < 0 else 1.0
            idx = np.concatenate([np.arange(D['mall'][j][4], D['mall'][j][4] + D['mall'][j][5]) for j in de_pieza(P_RUEDA + k)])
            # a ras de lo mas saliente de la llanta (dentro del radio del tapacubos), 4 mm por fuera
            q = Pd[idx] * fr; den = np.hypot(q[:, 1], q[:, 2]) < r1
            x = sx * (float((q[den if den.any() else slice(None)][:, 0] * sx).max()) + 0.004)
            an = [2 * np.pi * i / n for i in range(n)]
            orden = [0]; a, b = 1, n - 1
            while a <= b:
                orden.append(a); a += 1
                if a <= b: orden.append(b); b -= 1
            Sa.malla(0, -1, [(x, r0 * np.sin(an[i]), r0 * np.cos(an[i])) for i in orden], 0xFF08080A, pieza=P_RUEDA + k)
            P = []
            for i in range(n + 1): t = an[i % n]; P += [(x, r0 * np.sin(t), r0 * np.cos(t)), (x, r1 * np.sin(t), r1 * np.cos(t))]
            Sa.malla(0, -1, P, 0xFF70747A, pieza=P_RUEDA + k)
    # --- carroceria
    hab = cfg.get('habitaculo')                                 # con habitaculo: cristales translucidos (lista 2, una capa)
    mats = {MAT_PINTURA: (t_env, ESP_PINTURA, (2, 0, 0)), MAT_CRISTAL: (t_env2 if hab else t_env, ESP_CRISTAL, (2, -1, FIJO_CRISTAL)),
            MAT_PILOTO: (t_env, ESP_PILOTO, (2, -1, FIJO_PILOTO))}
    nt = 0; ntc = 0
    for mat in sorted(set(M.tolist())):
        Fm = F[M == mat]
        Fn, pos, N = sm.normales(V, Fm, np.zeros(len(Fm), int), 45.0)
        if mat in mats: N = normales_stl(B, V[pos], N)
        if mat == MAT_PINTURA:
            for z in cfg.get('suaves', []):
                eh, ev = sm.EJES[z['vista']][0], sm.EJES[z['vista']][1]; Pp = V[pos].copy(); Pp[:, 0] = np.abs(Pp[:, 0])
                pol = [((a + (B['z0'] if eh == 2 else 0)) * B['E'][eh], (b + (B['z0'] if ev == 2 else 0)) * B['E'][ev]) for a, b in z['pol']]
                den = sm.dentro(Pp[:, [eh, ev]], pol) & (N[:, 1] > 0.75)
                if den.sum() >= 12: N[den] = _normales_lisas(Pp[den], V[pos][den], N[den])
        Nc, _ = sm.normales_cara(V, Fm)
        lado = (Nc[:, 1] < LADO_NY) if mat in (MAT_PINTURA, MAT_CRISTAL) else np.zeros(len(Fm), bool)
        for es_lado in (False, True):
            T = [tuple(int(i) for i in t) for t in Fn[lado == es_lado]]
            for s in (sm.tiras(T) if T else []):
                nt += 1
                if mat in mats:
                    tex, c, esp = mats[mat]
                    if es_lado: c = ESP_PINTURA_LADO if mat == MAT_PINTURA else ESP_CRISTAL_LADO
                    if hab and mat == MAT_CRISTAL:              # el alfa del ahumado, en el color del vertice
                        c = (c & 0xFFFFFF) | int(round(float(hab.get('alfa', 0.6)) * 255)) << 24
                    Sa.malla(2 if hab and mat == MAT_CRISTAL else 0, tex, V[pos[s]], c, np.zeros((len(s), 2)), esp=esp, N=N[s])
                    if hab and mat == MAT_CRISTAL: ntc += len(s) - 2
                else: Sa.malla(0, -1, V[pos[s]], NEGRO)
    # --- forros y placa (negro mate, las dos mitades)
    Vn, Fn2 = sm.espejo(B['Vn'], B['Fn'])
    for s in sm.tiras([tuple(int(i) for i in t) for t in Fn2]): Sa.malla(0, -1, Vn[s], NEGRO); nt += 1
    ncol = luces(Sa, V, F, cfg, B, NODO_TRASERO if ligero else 0)
    nlin = lineas(Sa, V, F, cfg, B)
    kit_ban = KIT_OCULTA | KIT_COLOR_FIJO; cola = None
    if hab:
        import stl_interior
        cola = stl_interior.exterior(Sa, V, F, B, hab, lambda vista, h, v: profundidad(V, F, vista, h, v), ligero)
        if cola.get('ocupantes'): kit_ban &= ~KIT_OCULTA
        if cola.get('meta_sentados'): kit_ban |= KIT_META_SENTADOS
    if interior is not None: kit_ban |= interior(Sa, B, pz) or 0
    if cfg.get('aceleron', True): kit_ban |= KIT_TURBO           # el aceleron del taxi (freno 1 s y gas): solo la bandera
    if cfg.get('salto', True):                                  # el turbo boost: la bandera y el rotulo del HUD (la ultima textura)
        kit_ban |= KIT_SALTO; cola = dict(cola or {}); cola['rotulo'] = Sa.textura_rgba('boost', rotulo_boost(), 2, 2)
    # --- extension
    col = [list(PINTURAS)] + [list(int(x) for x in r) for r in D['col'][1:]]
    Vg, Fg, _ = sm.simplifica(B['V'], B['F'], np.zeros(len(B['F']), np.int64), 160)   # la forma en ~300 triangulos
    Vg, Fg = sm.espejo(Vg, Fg)
    vols = volumenes(Vg, ruedas_v, 6, Fg)
    svl = cc.bloque_svl(vols)
    cab = struct.pack('<I6f', D['ani'][0], D['ani'][1] * fr, *D['ani'][2:])
    ani = b'ANI1' + struct.pack('<I', (4 + len(cab) + pz.nbytes + 4) // 4) + cab + pz.astype('<f4').tobytes()
    gho, nc, nf = cc.fantasma(volumenes(Vg, ruedas_v, 6, Fg, 0.0))
    esc = cfg.get('escaner') or {}
    b, info = Sa.bytes(col, svl, ani, gho, kit_ban, float(esc.get('periodo', 0.9)), ncol, float(cfg.get('brillo', 1.0)), float(cfg.get('f0', 0.55)), cola=cola)
    info.update(tri=len(F), tiras=nt, vols=len(vols), fantasma=nf, cristal=ntc, lineas=nlin)
    return b, info

def main():
    a = sys.argv[1:]
    def op(n, defecto=None):
        if n in a: i = a.index(n); v = a[i + 1]; del a[i:i + 2]; return v
        return defecto
    def si(n):
        if n in a: a.remove(n); return True
        return False
    ficha = op('--ficha'); don = op('--donante'); zon = op('--zonas'); largo = float(op('--largo', 4.87)); ancho = float(op('--ancho', 1.84))
    alto = float(op('--alto', 1.27)); tri = int(op('--tri', 3400)); tril = int(op('--tri-ligero', 2350));
    llantas = float(op('--llantas', 0.45)); param = op('--param'); rue = op('--ruedas'); uniforme = si('--uniforme'); gira = si('--gira'); sin_int = si('--sin-interior'); sin_tap = si('--sin-tapacubos'); sin_salto = si('--sin-salto'); sin_acel = si('--sin-aceleron'); sin_limpia = si('--sin-limpieza')
    if len(a) != 2 or ficha is None or don is None: print(__doc__); raise SystemExit(1)
    ficha = int(ficha)
    if not 0 <= ficha <= 14 or ficha == TAXI: raise SystemExit('--ficha: 0..14 y nunca la %d (el taxi del Mod)' % TAXI)
    stl, sal = a
    if os.path.abspath(don) == os.path.abspath(sal): raise SystemExit('--donante no puede ser la carpeta de salida')
    if zon is None: cfg = dict(ZONAS)
    else:
        with open(zon) as f: cfg = json.load(f)
    if sin_salto: cfg['salto'] = False
    if sin_acel: cfg['aceleron'] = False
    nom = 'COCHE%02d.DAT' % ficha; noml = 'COCHE%02dL.DAT' % ficha
    D = lee_ord7(os.path.join(don, nom))
    zc = float(D['pz'][P_RUEDA][2] + D['pz'][P_RUEDA + 2][2]) * 0.5
    B = prepara(stl, cfg, largo, ancho, alto, uniforme, gira, ruedas=None if rue is None else [float(x) for x in rue.split(',')], zc_donante=zc)
    B['limpia'] = not sin_limpia
    os.makedirs(sal, exist_ok=True)
    inte = None
    if not sin_int:
        import stl_interior
        ojo = stl_interior.ojo_de(param or os.path.join(don, 'PARAM.DAT'), D['ani'][0])
        print('habitaculo: ojo de la vista interior del modelo %d en (%.3f, %.3f, %.3f)' % (D['ani'][0], ojo[0], ojo[1], ojo[2]))
        inte = stl_interior.hace(ojo)
    for nombre, objetivo, lig in ((nom, tri, False), (noml, tril, True)):
        if lig and not os.path.exists(os.path.join(don, noml)): continue
        Dn = lee_ord7(os.path.join(don, nombre))
        b, info = construye(B, Dn, cfg, objetivo, lig, llantas, inte, tapacubos=not sin_tap)
        ruta = os.path.join(sal, nombre)
        if os.path.islink(ruta): os.unlink(ruta)                # (carpeta de enlaces: el fichero real, sin tocar el enlazado)
        with open(ruta, 'wb') as f: f.write(b)
        print('%s: %d bytes; carroceria %d triangulos en %d tiras; %d mallas, %d vertices (CEX2: %d mallas, %d vertices; KIT1: %d); '
              'texturas %d KB; sombra %d trozos, fantasma %d caras; cristales translucidos %d triangulos; lineas %d mallas, %d vertices'
              % (nombre, len(b), info['tri'], info['tiras'], info['mallas'], info['vertices'], info['cex'], info['vd'], info['kit'],
                 info['tex'] >> 10, info['vols'], info['fantasma'], info['cristal'], info['lineas'][0], info['lineas'][1]))

if __name__ == '__main__':
    main()
