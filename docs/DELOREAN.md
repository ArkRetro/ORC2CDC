# DeLorean DMC-12 (equipo de Regreso al futuro II) en la ficha 10 del Mod

DESVIACION pedida por el usuario (OutRun RetroCars): "[STL del DeLorean adjunto] Tiene muchos polígonos, debes buscar
referencias del delorean de la película regreso al futuro 2 para aplicar los cambios compatibles con el polycount de
dreamcast pero que tenga estética realista, sustituyendo un Ferrari por el delorean (tal y como hemos hecho con el
firebird)". Solo el Mod; la Clásica no cambia. Todo va guiado por datos: COCHE10.DAT / COCHE10L.DAT (bloque KIT1 con la
bandera KIT_DELOREAN, 64), MENU.DAT y SALON.DAT. Con otros datos el código nuevo no hace nada.

El STL (DeLorean_montado_R2.stl, 3.337.142 triángulos en 23 componentes, 1,922 x 1,382 x 4,479 unidades, eje largo en Z)
y las fotos son material del usuario: no van al repositorio ni a los datos, ni como textura. Las referencias de la web
se han usado solo para mirar y medir (docs/DELOREAN_REFERENCIAS.md).

## Qué ficha se quita

La ficha 10 de COCHES.DAT es el modelo 11, el **328 GTS** (sitio 8 del carrusel), no el 512 BB (ficha 11, modelo 3) como
decían los documentos anteriores de la rama. Se mantiene la ficha 10: el conversor, el donante (el COCHE10.DAT de antes)
y las pruebas de la rama eran de ella. El DeLorean lleva la física, el motor, el tacómetro, la caja de choque y la cámara
del 328 GTS. Como el 328 GTS, con una licencia nueva hay que comprarlo en el Salón. Taxi (ficha 7) y Firebird (ficha 12)
no cambian.

## Regenerar (repetible byte a byte)

    pip install fast-simplification        # (solo para convertir; numpy, scipy y Pillow ya estaban)
    python3 -I tools/conv_delorean.py DeLorean_montado_R2.stl <datos de antes>/COCHE10.DAT <salida>
    python3 -I tools/menu_coche.py <datos de antes>/MENU.DAT <salida> --ficha 10 --nombre "DELOREAN DMC-12" --lista DELOREAN --color-fijo
    python3 -I tools/salon_coche.py <datos de antes>/SALON.DAT <salida> --viejo "328 GTS" --nombre "DELOREAN DMC-12" --lista DELOREAN --menu <salida>/MENU.DAT --sin-colores
    python3 -I tools/delorean_camara.py <datos de antes>/PARAM.DAT <salida>/PARAM.DAT
    python3 -I tools/validate_delorean.py <salida>/COCHE10.DAT <salida>/COCHE10L.DAT

Los cinco ficheros de `<salida>` sustituyen a los del Mod. PARAM.DAT solo cambia el ojo de la vista interior del modelo
11 (tabla CAM1: -0,34 / 0,88 / 0,17 m; el del 328 GTS, -0,353 / 0,95 / -0,35, deja el salpicadero del DeLorean fuera
del encuadre). El donante NO puede ser la carpeta ya sustituida. El conversor
comprueba el SHA-256 del STL (los 23 componentes y sus presupuestos son de ese ensamblaje). Diagnóstico sin emulador:
tools/visor_coche_ord7.py (vistas ortográficas), tools/audita_coche_ord7.py (tiras y recursos), tools/delorean_glb.py
(GLB para Blender).

## Escala

Cotas del DMC-12 de serie (verificadas en varias fichas técnicas, ver referencias): batalla 2.408-2.413 mm, largo
4.267 mm, ancho 1.850 mm sin espejos (1.988-1.990 con ellos), alto 1.140 mm. El STL mide batalla 2,505, largo 4,479 (con
el equipo trasero, que sobresale del paragolpes), ancho 1,922 y techo a 1,118. Los factores que pide cada cota rodean a 1
(0,963 la batalla, 0,96-1,03 el ancho según se cuenten los espejos, 1,02 el techo): se deja **escala 1** (unidades del STL =
metros). Es la que menos se aleja en conjunto (la batalla queda un 3,8 % larga, el techo un 2 % bajo) y conserva el encaje
medido de los ocupantes (las cabezas de la pareja CHR1109 quedan a 8-21 mm del techo: con 0,963 lo atravesarían).
Ruedas del STL: 0,624 m de diámetro delante y 0,658 detrás (el DMC-12 de serie: 195/60 R14 y 235/60 R15, 0,59 y 0,66 m).

## Presupuesto y lo que se ha recortado

Techo fijado: ligero (carrera) <= 8000 vértices, <= 900 mallas y <= 420 KB; normal (menú y Salón) <= 10500 vértices,
<= 1000 mallas y <= 457 KB (el 90 % del bloque fijo de 507904 B); texturas <= 100 KB.

| | bytes | mallas | vértices | bloque fijo | texturas |
|---|---:|---:|---:|---:|---:|
| DeLorean normal (antes de esta revisión) | 662304 | 1516 | 14693 | 491712 (97 %) | 229376 |
| DeLorean ligero (antes) | 587840 | 1264 | 11978 | 406400 | 229376 |
| **DeLorean normal** | 399904 | 1000 | 10329 | 351136 (69 %) | 90112 |
| **DeLorean ligero** | 337536 | 900 | 7972 | 279328 (55 %) | 90112 |
| 328 GTS (la ficha 10 de antes) normal / ligero | 578976 / 477728 | 1726 / 1761 | 13005 / 9318 | | 156928 / 148224 |
| F40 normal / ligero | 617632 / 538528 | 1727 / 1830 | 13331 / 10304 | | |
| Firebird normal / ligero | 468672 / 404256 | 1083 / 932 | 10019 / 7964 | | 135552 |

Bloque fijo = bytes - texturas + 4 x vértices (demo/main.c: los colores por vértice van detrás).

- **Ruedas**: perfil de revolución de 16 lados (normal) y 10 (ligero) con la llanta radial horneada del STL en UNA
  textura de 128x128 VQ para las cuatro (antes cuatro); la cara de dentro en dos tiras. 306 / 198 vértices por rueda.
- **Habitáculo**: el de la vista 1 (pieza 13: circuitos temporales, teclado, mazos, consola, condensador) y el volante
  móvil (pieza 1) solo en el ligero, que es el que se carga en carrera; el normal (menú y Salón, sin vista interior) se
  queda con la copia exterior del volante y lo que se ve por los cristales. Tubos con 3-5 lados. Instrumentos dibujados
  a 512 y guardados a 256x256 VQ (18 KB, antes 66).
- **Carrocería**: los paneles por secciones de la rama, con 13 / 9 puntos por arco de rueda (antes 19), el mazo lateral
  de 4 / 3 lados (antes 6, era la pieza más cara: ~800 vértices) y, en el ligero, una franja de chapa menos por lado.
  Atlas de los dos módulos de carrocería a 256x128 VQ (antes 512x256). El ligero usa la mitad del presupuesto de
  triángulos del STL (antes 0,6). Fuera una pieza de 9 cm tras los asientos que no se ve desde ninguna cámara.
- **Zaga**: Mr. Fusion por secciones del STL con 12 / 10 sectores y 9 / 7 anillos, tapa en una tira; tubos de la
  cubierta con 5-6 lados; pilotos y calandra en una tira por lado o fila (antes un cuadrilátero por celda); calandra
  en VQ. Los conductos con sus lamas y tabiques siguen en geometría (304 vértices).
- **Mallas**: `junta_tiras` une tiras opacas consecutivas con la misma textura, pieza, grupo y material CEX2 con dos
  vértices repetidos (la demo no descarta caras; hasta 256 vértices por tira), solo las necesarias para llegar al tope.
- **Texturas** (88 KB): atlas de carrocería 2 x 10 KB, relieve de la cubierta 10 KB, instrumentos 18 KB, rueda 6 KB,
  puertas 2 x 4 KB, calandra 4 KB, pilotos 8 KB, matrícula 128x32 8 KB, acero satinado de reserva 32x32 2 KB (en carrera
  manda el mapa de entorno de la etapa) y el rótulo TURBO BOOST 4 KB.

## Integración (paridad con el Firebird)

- KIT1: banderas 2 (volante en la vista 1), 4 (color fijo), 8 (sentados en meta), 16 (turbo boost), 64 (DeLorean). La
  cola KT2 es de 13 palabras: la 12 de siempre (asiento, animaciones del modelo 15, rótulo TURBO BOOST) y una nueva, el
  alto del coche (1,38 m, lo más alto de la pieza 0: Mr. Fusion), que usa `boost_carrera` para comprobar que el coche
  cabe en la cima (`kit.alto`; sin ella, BOOST_ALTO_COCHE 1,27 como hasta ahora: el Firebird no cambia).
- Menú: logotipo "DELOREAN DMC-12" y, en la lista de abajo (72 x 18 texeles), "DELOREAN": el nombre entero no se lee en
  ese hueco (`--lista`). Color fijo (sin botón Y). Salón: logotipo, fila de FERRARIS y fila de colores (quitadas con
  `--sin-colores`) del 328 GTS (`salon_coche.TABLA`).
- Ruedas con pivotes ANI1 propios (giro, dirección, suspensión), pilotos de freno y de noche, faros, sombra (SVL1 y
  plana), fantasma (GHO1) y matrícula BLOSTETIME (128x32, legible en la cámara de persecución).

## Turbo boost: el crucero solo si la zona da para él

El DeLorean hereda el salto del Firebird (bandera 16, modo OutRun) con 1 s de vuelo nivelado en la cima y las ruedas
que se pliegan (rama feature/retrocars-delorean). SALTO.DAT exige que todo el vuelo quepa en una recta: a 220 km/h el
Firebird pide 176,7 m de zona y con el crucero 274,0 m. Por etapa, metros desde los que se puede despegar a 220 km/h
(cima 4,00 m):

| etapa | zona | Firebird | con crucero | | etapa | zona | Firebird | con crucero |
|---|---:|---:|---:|---|---|---:|---:|---:|
| PALM | 600 | 247 | 150 | | RUIN | 692 | 375 | 278 |
| LAKE | 2948 | 2105 | 1738 | | CAPE | 264 | 0 | 0 |
| INDU | 2672 | 1087 | 524 | | IMPE | 620 | 90 | 0 |
| ALPI | 1376 | 316 | 10 | | BEAC | 1168 | 502 | 266 |
| SNOW | 1420 | 518 | 270 | | SEQU | 460 | 171 | 74 |
| CLOU | 1476 | 635 | 440 | | NIAG | 1956 | 973 | 558 |
| CAST | 2112 | 1057 | 754 | | LASV | 2044 | 1053 | 568 |
| GHOS | 544 | 0 | 0 | | ALAS | 1000 | 407 | 212 |
| FORE | 212 | 35 | 0 | | GRAN | 1128 | 421 | 162 |
| DESE | 1424 | 370 | 190 | | SANF | 1932 | 1283 | 1130 |
| TULI | 1380 | 642 | 444 | | AMAZ | 308 | 7 | 0 |
| METR | 616 | 151 | 26 | | MACH | 1008 | 359 | 164 |
| YOSE | 1940 | 941 | 534 | | MAYA | 360 | 0 | 0 |
| NEWY | 976 | 170 | 54 | | PRIN | 804 | 183 | 50 |
| FLOR | 944 | 226 | 18 | | EAST | 964 | 251 | 90 |

Total: 14574 m con la ley del Firebird y 8702 m (60 %) con el crucero; en ALPI, FORE, IMPE, AMAZ, METR y FLOR casi
nada. Solución (la más simple y segura): `boost_motivo` prueba primero la ley con crucero (zona, pasillo y reserva con
el vuelo de T + 1 s) y, si no da, la del Firebird (`boost_ley`); el salto que sale lleva la ley con que se dio el
permiso (`bst.crucero` 1 o 0) y el registro dice "BOOST: crucero si/no". Así el DeLorean nunca salta en menos sitios que
el Firebird y en las rectas largas hace el crucero. El aterrizaje (chispas, golpe de cámara y de suspensión de la Rev
2.15.23) es el mismo `boost_aterriza`. Sin acelerón (bandera 32): no se ha pedido para este coche.

## Pendiente / no verificado

Ver docs/DELOREAN_STATUS.md.
