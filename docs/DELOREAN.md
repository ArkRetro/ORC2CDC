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
    python3 -I tools/conv_delorean.py DeLorean_montado_R2.stl <datos de antes>/COCHE10.DAT <salida> --ferrari <datos>/COCHE00.DAT [--reflejo leve]   (ronda 13: el Daytona)
    python3 -I tools/menu_coche.py <datos de antes>/MENU.DAT <salida> --ficha 10 --nombre "DELOREAN DMC-12" --lista DELOREAN --color-fijo
    python3 -I tools/salon_coche.py <datos de antes>/SALON.DAT <salida> --viejo "328 GTS" --nombre "DELOREAN DMC-12" --lista DELOREAN --menu <salida>/MENU.DAT --sin-colores
    python3 -I tools/delorean_camara.py <datos de antes>/PARAM.DAT <salida>/PARAM.DAT      # (ojo de la ronda 3)
    python3 -I tools/salto_zonas.py <datos> <salida> --vuelo --jobs 4      # VUELO.DAT (ronda 2)
    python3 -I tools/validate_delorean.py <salida>/COCHE10.DAT <salida>/COCHE10L.DAT

Los seis ficheros de `<salida>` sustituyen a los del Mod (VUELO.DAT es nuevo). PARAM.DAT solo cambia el ojo de la vista interior del modelo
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
| DeLorean normal (ronda 1) | 399904 | 1000 | 10329 | 351136 (69 %) | 90112 |
| DeLorean ligero (ronda 1) | 337536 | 900 | 7972 | 279328 (55 %) | 90112 |
| **DeLorean normal (ronda 2)** | 407520 | 1080 | 10361 | 354628 (70 %) | 94336 |
| **DeLorean ligero (ronda 2)** | 352416 | 960 | 8325 | 291380 (57 %) | 94336 |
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

Ronda 2: el ligero pasa de 8000 en unos 330 vértices, los de la vista 1 que se pidieron (antebrazos y manos 2 x ~45,
suelo, reposapiés, mamparo, túnel y pedales ~150, testigo de freno y fila de pilotos ~40) y los brillos del vuelo
(tiras, impulsores, halos del conducto: ~300, a cambio de 0,45 del presupuesto de triángulos del STL en vez de 0,5 y
1080 / 960 mallas en vez de 1000 / 900: cada unión de tiras cuesta dos vértices). Texturas 92 KB: + el rótulo HOVER
CONVERSION de 256x16 (8 KB, antes 4) y la luz aditiva de 8x8.

## Color y forma (ronda 2)

Fotos del usuario (01-12, solo mirando): acero inoxidable cepillado gris medio, no blanco. Pintura CEX2 0x6C6F72 (antes
0xAAAAAA), reflejo x 0,58 con Fresnel desde 0,40 (antes 0,75 y 0,60), especular de los paneles 0xB4B6B8 (antes
0xCECECE), atlas de carrocería y mapa de reserva un 20 % más oscuros. La banda negra (paragolpes trasero, faldones,
moldura a media puerta y estribo) ya estaba en geometría y textura. Nuevo: el conducto plateado que baja de la cubierta
al paso de rueda trasero (fotos 04, 05, 10: tubo de 5-6 lados por lado) y las llantas de turbina (26 radios finos algo
curvados, aro pulido, buje con cuatro tuercas y tapacubos claro) dibujadas en la textura de la rueda sobre el
neumático negro. La silueta (cuña, capó, parabrisas, techo, pasos de rueda concéntricos) es la del STL a escala 1 y los
paneles por secciones de la ronda 1: superpuesta a 05 y 10 casa; no se ha tocado.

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

## Hover Conversion: el vuelo largo (ronda 2, 2026-12-10; DESVIACION pedida)

Pedido del usuario (ronda 2): "las normas de vuelo del delorean son diferentes al de firebird, 1 se carga la barra con
derrape y rebufo, 2 no debe poner turbo boost debe poner Hover Conversión, 3 el vehículo volará con las ruedas en
horizontal durante 20 segundos y luego aterriza volviendo las ruedas a su posición correcta". Sustituye al crucero de
1 s de la ronda 1. Solo con KIT_DELOREAN; el Firebird sigue con su salto (bst.hover = 0: las mismas cuentas que antes;
las pruebas de anfitrión de su ley no cambian).

- **Barra**: la del Firebird (derrape) más el rebufo del HUD (el de 7D30A4: fis.rebufo > 0,18 y deriva pequeña) a
  1 / 10 s (`boost_carga_rebufo`, BOOST_T_REBUFO): llena con 10 s de rebufo; se suman.
- **Rótulo**: "HOVER CONVERSION" (textura del coche, kit.rot, 256 x 16 ARGB4444, 8 KB), con la estética del de TURBO BOOST.
- **Permiso** (`boost_motivo_hover`): modo OutRun, barra llena, 100 km/h o más, sin choque ni recuperación, sobre la
  calzada y derecho (como el Firebird), no en un túnel, nada por encima más bajo que la altura de vuelo en los próximos
  v x 2 s (VUELO.DAT) y sitio hasta la unión para subir, volar algo y bajar (v x 4 s).
- **Vuelo** (fase 4, `boost_hover_paso` en comun/boost.c): velocidad constante = la del despegue (como el Firebird); el
  coche sigue la carretera (rumbo de la ruta, también en curva: `boost_vuela`) y el volante lo mueve de lado dentro del
  pasillo = la calzada de cada punto menos BOOST_HOVER_BORDE (2 m) por lado, recalculado en cada paso; sin muros ni
  derrape. Altura objetivo = min(cima, libre - alto del coche - 0,30), con libre = lo más bajo de VUELO.DAT en los
  próximos v x 1,5 s (para bajar ANTES del obstáculo), subida y bajada a 4 m/s como mucho, 0,35 m como poco. 20 s de
  despegar a tocar.
- **Ruedas**: se pliegan a horizontal en 0,7 s al despegar (la cara de fuera hacia abajo, con el resplandor del
  impulsor) y se despliegan durante la bajada: el despliegue empieza a 2,8 m y la altura no baja de pliegue x 2,8 m,
  así que tocan verticales. Tras un golpe en el aire se despliegan en 0,35 s mientras cae.
- **Uniones, meta y tiempo**: VUELO.DAT solo tiene las etapas; en las uniones (bifurcación, checkpoint, meta) hay
  objetos a 1-2 m sobre la calzada de cada rama (BK00: 1,0-2,0 m; tools/salto_zonas.py `perfil` sobre BK00.DAT) y
  la rama aún no está decidida. Por eso el vuelo **aterriza antes de la unión** (empieza a bajar a v x (h / 4 + 0,5) m
  de ella, 20 m antes) y no cruza checkpoints ni bifurcaciones en el aire: es lo más robusto (lo pedido era cruzarlas
  volando; no se hace por lo de arriba). La meta es el principio de la unión final: aterriza antes de la meta. Con el
  tiempo a cero en el aire empieza a bajar y el fin se declara al tocar (como el Firebird).
- **Tráfico**: el de la ronda anterior. Por encima del techo pasa limpio; con la altura limitada (puente bajo) y un
  autobús debajo, golpe normal y caída (fase 2); al aterrizar sobre un vehículo, el apoyo en su techo.
- **Aterrizaje**: `boost_aterriza` de la 2.15.23 (chispas, cámara, suspensión, golpe). La cámara sigue la altura como
  en el salto.
- **VUELO.DAT** (`python3 -I tools/salto_zonas.py <datos> <salida> --vuelo --jobs 4`, 1,5 min): 'VLO1', por etapa los
  tramos (u16 primer punto de 4 m, u8 puntos - 1, u8 decímetros) con algo encima por debajo de 12 m sobre la calzada
  menos 1 m por lado (lo de la franja de 1 m junto al borde no limita: farolas y ramas; el coche va a 2 m del borde),
  ensanchados 8 m y redondeados hacia abajo a 0,5 m. 5292 bytes, 30 etapas, 1285 tramos, entero en la RAM de arranque.
  SALTO.DAT (el Firebird) no cambia.

## Luces (ronda 2)

Todo aditivo (textura blanca de 8x8 con mezcla aditiva), en el ligero (el de carrera):
- Pilotos traseros: freno (G_FRENO, rojo vivo) y noche (G_NOCHE, rojo tenue) sobre las celdas rojas; faros (G_FARO)
  sobre los cuatro cuadrados de la calandra.
- Testigo de freno en el salpicadero delante del conductor (G_FRENO, pieza 13): desde la vista 1 no se ve la zaga.
- Vuelo (canal KIT1 127 = el pliegue de las ruedas): tiras cian bajo los estribos y los paragolpes, el halo cian del
  conducto lateral y el impulsor de cada rueda (disco y aro que se apaga hacia fuera; gira con la rueda plegada).
- De noche o en túnel (grupo 8): el halo azul tenue del conducto lateral (foto 04).
- Interior: los seis testigos de energía (120-125) a media luz con la barra vacía y enteros con ella llena; una fila de
  seis pilotos que parpadean (96-101) sobre los circuitos temporales, siempre en carrera.

## Brazos del piloto en la vista interior (ronda 3, 2026-12-11; retirado en la ronda 4)

Pedido: "Las manos son un placeholder cuando deberian ser las del piloto del original de PS2". **El original no dibuja
la pareja en la vista interior (vm = 2) en ningun coche** (4A2BA0 / PC pc_camera.cpp kind[]: la carroceria entera solo
con 0x4000; demo/main.c `coche_modo` y `robot_matrices` con coche_vis = 0 desde la cabina, como el original), y sus
tablas de manos (tools/conv_chr.py `manos`, rob_disp_init) solo eligen puno o mano abierta en el hueso de cada mano,
no una pieza para la cabina. Por eso es solo para el DeLorean (KIT_DELOREAN): `robot_matrices(..., 2)` pone las
matrices del piloto (no de la acompanante) con el asiento KT2 del coche, como fuera, y `robot_dibuja` solo envia las
piezas cuyos huesos son todos de brazo: `robot_brazos` (comun/robot.c) marca desde cada mano (rper_t mano_i / mano_d)
ella y sus dedos y, hacia arriba, los padres con un solo hijo (antebrazo, brazo, hombro) hasta el pecho. Una pieza con
pesos que toca un hueso del cuerpo no sale (sin cuerpo ni cabeza). La postura es la de conducir del original (MODC del
modelo 11, cuadro por car+204): las manos en el aro, que es la pieza 1 con el mismo car+204. El modelo es el CHRppaa.DAT
de los datos del usuario que el motor ya carga: nada se copia al repositorio ni a COCHE10.DAT. Se quitan los antebrazos
y manos de bloque de la ronda 2 (ligero 8325 -> 8183 vertices). Con la pareja CHR1109: 10 piezas de 71, 309 vertices
por cuadro. Las manos del original quedan a 0,46 m de alto y 0,19 m por delante del asiento, y la vista interior mira al
frente sin cabeceo: con el ojo de la ronda 1 (-0,34 / 0,88 / 0,17) quedaban 49 grados por debajo del centro, fuera del
encuadre. El ojo pasa a -0,34 / 0,84 / 0,58 (tools/delorean_camara.py: PARAM.DAT, solo el modelo 11). El testigo de
freno pasa al borde de la visera, a la derecha del aro (antes quedaba dentro de la visera y no se veia).
Coste (Flycast, DIAG_MS + DIAG_VTX, PALM, vista 1 fija, s 200-2900): dibujo 16,21 ms con los brazos frente a 15,78 sin
ellos (PRUEBA_SIN_BRAZOS); CPU de la pareja 2245 frente a 1831 us por cuadro (el movimiento del piloto, robot_paso,
ya corria antes). RAM: el codigo nuevo (1,3 KB) pasa el .text de un limite de 8 KB del enlazado: 456K libres al
arrancar (464K en la Rev 2.15.25).

## Vista interior: encuadre, parabrisas y cristal (ronda 4, 2026-12-11; DESVIACION pedida)

Pedido: "acerca la camara al salpicadero un poco, quita las manos, recrea tambien los marcos del parabrisas y el cristal".
Sustituye a la ronda 3: fuera los brazos del piloto (robot_brazos, robot_matrices(..., 2) y su llamada, sin dejar nada
detras de un #if; el .text vuelve a 876448 B y la RAM libre al arrancar a 464K) y sin las manos de bloque.
- Ojo de la vista interior (PARAM.DAT, modelo 11): -0,34 / 0,87 / 0,33 (la cabeza de un conductor sentado: entre el de la
  ronda 1, z 0,17, y el de la 3, z 0,58). La parte de arriba del aro y del cuadro (con los circuitos temporales) quedan
  en el tercio de abajo, el marco superior del parabrisas arriba y el montante izquierdo a un lado; el derecho queda
  fuera del encuadre (la vista mira al frente) y la parte de abajo del aro tambien.
- Cabina (pieza 13, solo la vista 1): montantes A negro mate con la inclinacion de la luna del exterior (unos 66 grados
  desde la vertical), marco superior, forro del techo, dos parasoles, retrovisor interior colgado del marco, la tapa
  negra del borde inferior de la luna sobre el salpicadero y, por lado, el riel del techo, el alfeizar, el montante B y
  el marco de la ventanilla pequena de la puerta de ala de gaviota. Cristal del parabrisas y de las ventanillas: una
  sola capa en la lista translucida, gris verdoso muy leve con alfa 0x18-0x30 (algo mas de luz arriba: el reflejo), 8 y
  2 x 10 vertices.
- Presupuesto: ligero 7955 vertices y 1000 mallas (8183 en la ronda 3): el marco y el cristal cuestan ~230 y se
  compensan con 0,39 del presupuesto de triangulos del STL en el ligero (antes 0,45) y 1000 mallas en vez de 960.
- En la salida y la meta el coche va entero con la pareja (como el original) y con la vista 1 el ojo nuevo caia dentro
  de la cabeza del piloto: con KIT_DELOREAN y la vista 1, robot_matrices no pone al piloto (la acompanante si).
- Medido (Flycast, DIAG_MS, PALM, vista 1 fija, s 200-2000): dibujo 16,08 ms con el cristal y 15,80 sin el (+0,3 ms;
  Flycast no cuenta el relleno de la PVR). RAM libre al arrancar 464K (.text 876512 B, a 32 B del limite de 8 KB), "VOZ:
  VOCES.DAT, 35 muestras", sin "Out of memory"; en carrera 773-858K.

## Ronda 5 (2026-12-11; DESVIACION pedida): exterior, brillo, sonido, musica y vuelo pilotable

- **Exterior** (revision con vistas ampliadas en el anfitrion): (1) los retrovisores de las puertas sobresalen del
  costado (correcto: son los espejos); (2) el canto de las puertas de ala de gaviota contra el techo dejaba un escalon
  claro: las tiras del techo pasan un 4 % por fuera y tapan el canto (`delorean_panels.finish`); (3) astillas de la
  simplificacion del STL junto a los montantes y tras el montante B, y dientes del faldon bajo el estribo: se quitan
  las caras que asoman mas de 2 cm por fuera de la chapa por secciones o cuelgan bajo el estribo
  (`delorean_panels.astillas`); en las vistas quedan triangulos claros dentro de la silueta junto a la base de la luna;
  (4) el capo con facetas en el reflejo: normales de una superficie lisa ajustada (`capo_liso`); (5) sin caras sueltas
  flotando ni huecos pasantes en las vistas.
- **Brillo**: acero cepillado con mas reflejo (pintura 0x7D848C fria, reflejo x 0,82 con Fresnel desde 0,28, especular
  0xD2D8E0) y un mapa de reserva con contraste (cielo frio, horizonte oscuro, vetas). Gomas y negros, mate.
- **Pilotos de freno** celda a celda: la misma tira y UV que los pilotos con una mascara de celdas de 64x16 (aditiva):
  se encienden solo los cuadrados rojos con su junta oscura; sin freno, rojo oscuro (de noche, tenue).
- **Sonido** (DLSFX.DAT, `tools/delorean_sonido.py`, 101,6 KB en el AICA, cargado la primera carrera con el DeLorean):
  0 despegue 35,5-39,5 s, 1 zumbido en bucle 8,0-10,0 s (con 0,4 s de fundido de la union), 2 aterrizaje 47,0-50,0 s, 3
  estallido 29,0-33,0 s del fichero de efectos del usuario (55,4 s; el de 395 s es la cancion). El estallido sustituye
  al "aceptar" del despegue del DeLorean; el Firebird no cambia.
- **Musica**: la tarjeta 16 de la lista 2 del selector (tema 31, MUS74.ADP y avance MUS75.ADP, marca 'TM16' en el
  tercer campo de MUSICA2): `python3 -I tools/menu_tema.py <MENU.DAT> <salida> --sitio 15 --cancion <cancion.mp3>`.
  Rotulo "POWER OF LOVE (REMIX)"; caratula propia, procedural (tres haces de luz que convergen en un nucleo sobre azul
  noche). Siempre libre, como las otras dos tarjetas de mas: no esta en el Salon (su pagina de musica vende las 21
  pistas del original con los bits 0xAC..0xC0 seguidos de los de EXTRAS; una fila mas pide un bit, un precio y los
  sprites del nombre en los atlas VQ de SALON.DAT: no hecho).
- **Vuelo pilotable**: en el vuelo largo corre la fisica de carretera (coche_paso) con asfalto liso debajo y los bordes
  del pasillo como muros (la respuesta del muro del juego, con chispas); la altura, `boost_hover_alto` despues de la
  fisica. Sin humo ni marcas en el aire. Despega tambien en curva o cruzado (sin las condiciones de recta, deriva y
  rumbo), con el coche llevado dentro del pasillo. Turbinas: resplandor ambar en el fondo de las dos salidas de la zaga
  y halo en su borde, canal KIT1 104 (revoluciones y parpadeo).
- Sin rebufo en vuelo (DeLorean): coche_paso no le pasa los coches de trafico a or2_rebufo con fase 4.
- RAM: el codigo nuevo pasaba el .text de un limite de 8 KB (878348 B: 454K libres al arrancar y 746K en carrera, por
  debajo de 750K). Se recupera con -Os (atributo) en funciones de carga que no corren por cuadro (lee_tablas,
  hud_carga, gh_modelo, modelo_coloca, somb_lee, robot_band_carga, osage_inicia, tela_inicia, or2_inicia) y dejando
  tres registros de medida del salto solo en los binarios de prueba: .text 876480 B (base 876512): 463K libres al
  arrancar, 754K en carrera como poco.

## Ronda 6 (2026-12-11; DESVIACION pedida): carroceria de planos y material de los Ferrari grises

- **Por que**: el STL R2 es una malla de impresion (facetas torcidas, paredes dobles); la chapa por secciones
  interpoladas y el voxel suavizado daban lineas onduladas, capo con manchas, paneles de tono distinto, morro romo,
  dientes en los bajos y puntas en los montantes.
- **Carroceria nueva** (`tools/delorean_carroceria.py`, sustituye a delorean_panels y delorean_shell, retirados):
  simetrica, de planos rectos definidos por puntos clave medidos en el STL (sin escalar: el techo a 1,13 casa con el
  1,140 real). Costado bajo vertical a 0,91 hasta la moldura negra (0,50-0,545), costado alto inclinado hasta la arista
  de cintura (0,82-0,86, una recta de 0,655 en el morro a 0,79 en la zaga), estribo negro 0,17-0,29, aletas planas con
  canto contra el capo, capo de un plano (0,670 en el morro a 0,825 en la base de la luna, unos 6,7 grados), luna de un
  plano, techo plano con las juntas de las alas de gaviota en x = 0,16, montantes A negros y estrechos, contrafuertes
  planos del techo a la zaga, zaga vertical, paragolpes negros (delante vertical, detras nervado), pasos de rueda
  circulares concentricos a los ejes con su labio y pase de rueda oscuro, juntas de las puertas en z = -0,739 y 0,739
  como tiras oscuras sobre la chapa. Una normal por tira (un plano, un tono); las piezas que no son planas, un
  triangulo por tira. Ventanillas, retrovisores, calandra con los cuatro faros y pilotos por celdas encima, anclados a
  esos planos.
- **Del STL queda** el equipo de la pelicula: el de la cubierta entre los contrafuertes (bobinas, cajas, tubos;
  simplificado), los conductos y lamas traseros, el reactor y Mr. Fusion (rehechos por secciones), el cableado, los
  bujes plegables, los suelos y el interior. Las ruedas son cilindros limpios con la textura de turbina.
- **Material**: el de los Ferrari grises del juego: el gris metalizado de la paleta comun de los Ferrari (juego 0,
  ranura 4 = 0xA8B4BC, la plata del juego) como pintura fija de la ranura 0 en los dos juegos, el mapa de reflejo
  propio del F430 (ronda 7: COCHE05.DAT, modelo 5; en la ronda 6 se leyó por error COCHE13.DAT, que es el Dino 246: la textura de sus mallas de pintura, 256 x 256 VQ, 18 KB) y el reflejo de
  los Ferrari (CARRO_BRILLO 0,75, REFL_F0 0,6). Se lee de los datos del usuario al convertir (`--ferrari`) y solo va
  al COCHE10*.DAT. Sin grano cepillado: cada malla de pintura lleva una sola textura (el reflejo) y el grano pediria
  una segunda pasada de toda la chapa.
- Normal 988 mallas, 7985 vertices, texturas 90 KB; ligero 925 mallas, 6993 vertices, 92 KB. Sin codigo nuevo en
  demo/main.c.

## Ronda 6b (2026-12-11): costado, altura libre, paragolpes e intermitentes

- Costado de acero desde la moldura (ahora de 3 cm: 0,515-0,545) hasta 0,22; debajo, el estribo negro de 5 cm hasta
  0,17. Los suelos del STL (que bajaban casi al suelo) fuera: un suelo plano oscuro a 0,165, con hueco bajo el coche.
- Paragolpes delantero de plata mate (vertex color algo mas oscuro que la chapa) con labio negro debajo e
  intermitentes ambar en las esquinas (dos quads por lado, sin textura); calandra con DMC y los cuatro faros casi de
  lado a lado (medio ancho 0,79, de 0,525 a 0,665) y faros mas grandes; capo de 0,80 de medio ancho delante.
- Paragolpes trasero gris oscuro nervado de bajo los pilotos (0,60) a 0,25, con el hueco y los bajos debajo.
- Pintura un punto mas clara que la del juego (0xA8B4BC + 12/8/6 = 0xB4BCC2): en vuelo de lado salia gris oscuro
  (ronda 7: +20/16/12).

## Ronda 7 (2026-12-11): la tecnica de los Ferrari (normales, luz horneada, texturas de detalle, cristales)

- **El F430 del juego** (COCHE05.DAT, modelo 5; en la ronda 6 se tomo por error COCHE13.DAT, que es el Dino 246: la
  paleta es la misma, el mapa de reflejo no): 1389 mallas y 12519 vertices (carroceria 853 / 8781, cada rueda unas 93 /
  600, habitaculo 120 / 1031), 27 texturas. Normales suavizadas: entre la normal de vertice y la de sus caras, mediana
  4,8 grados, 90 % por debajo de 17, 99 % por debajo de 49 (angulo de arista de unos 45). Luz horneada en los colores
  de vertice de lo que no es pintura: de 185 a 249 (mediana 217); en la pintura, el especular blanco salvo en los huecos
  (el 5 % por debajo de 52) y la luz de CEX2 de 186 a 248. Texturas: reflejo de la pintura 256 x 256 y una copia en la
  lista translucida para los cristales (tipo 2 sin ranura, alfa 140, tinte 0x4C4C4C), atlas de 256 x 128 de detalles
  y bajos, faros e intermitentes con lente, pilotos con su textura (grupos de freno y noche), rejillas, logotipos,
  neumatico de frente (llanta, flanco) 64 x 64 y banda de rodadura 64 x 16, discos y pinzas.
- **Aplicado al DeLorean** (las lineas rectas de la ronda 6 se quedan):
  - normales suavizadas por vertice (media por area de las caras de la chapa a menos de 45 grados) y bisel de 1,5 cm a
    cada lado de la arista del hombro: la luz rueda en el canto; los paneles anchos partidos en filas con un abombado
    leve de las normales (7 grados de lado a lado, 5 de punta a punta): la chapa sigue plana, el reflejo corre;
  - oclusion ambiental horneada (tools/delorean_luz.py: el coche entero en voxeles de 2,5 cm mas el suelo, 40 rayos
    por vertice): en la pintura, el especular y la luz de CEX2 hasta 0,22; en lo demas, el color hasta 0,70 (el rango
    del F430);
  - calandra de 256 x 64 con lamas en relieve y faros de reflector y lente estriada; llanta de turbina con fondo hundido
    y sombra del aro; flanco del neumatico con su panza; manetas y catadioptricos (quads de color); las juntas siguen
    siendo tiras finas oscuras (la pintura solo admite su reflejo como textura);
  - cristales oscuros con reflejo como los del F430 (copia del mapa a 128 x 128 en la lista translucida, 6 KB);
  - el equipo de la cubierta sin el atlas a manchas: gris metal oscuro, bobinas rojas, rejillas negras, Mr. Fusion
    blanco roto, con normales suavizadas y la oclusion;
  - texturas sin usar fuera (en el normal, los instrumentos de la vista 1: 18 KB).
  - (auditoria intermedia) ruedas: llanta de turbina mas oscura (aletas gris medio sobre fondo oscuro, buje, anillo
    en bisel), hundida 2,5 cm respecto al flanco negro en degradado, llanta al 61 % del diametro; conductos 30 % mas
    finos en metal oscuro con degradado; el cableado del costado como cinta fina oscura pegada a la chapa; paragolpes
    trasero gris oscuro en dos escalones con el canto de abajo recto, el fondo del hueco en sombra y el rotulo DELOREAN
    en relieve (letras de la fuente del paquete, 128 x 16); paragolpes delantero a ras de la cara; en el especular de la
    chapa, degradado vertical (claro junto al hombro, oscuro hacia la moldura y el estribo) y el bisel entero (la banda
    clara de las aristas); marcos de la ventanilla pequena y del montante B en la ventanilla. Sin tapa del deposito:
    en el DMC-12 la boca de llenado va bajo el capo delantero.
  - pintura: el gris de los Ferrari aclarado +20 / +16 / +12 (0xBCC4C8) para compensar la luz horneada; el suelo
    cuenta a medias en la oclusion (en vuelo no esta debajo).

## Ronda 8 (2026-12-11): la carroceria ajustada al STL entero

- **Superficie limpia** (tools/delorean_mapas.py): el STL R2 sin diezmar, muestreado (un punto cada 9 mm2 de cara,
  semilla fija) y proyectado en mapas de 4 mm por pixel (costado de cada lado, planta, frente y zaga).
- **Superficies suaves por bandas** (tools/delorean_lofting.py), no el punto mas cercano de la nube: el costado
  x = S(z, y) por bandas entre las lineas de caracter (estribo a moldura, moldura a hombro), en cada estacion de 2,4 cm
  una recta por minimos cuadrados reponderados que descartan lo que sobresale (la chapa es la envolvente de dentro),
  sobre el mapa simetrizado (el minimo de los dos costados, con un cierre de 2 cm contra las motas de la pared de
  dentro), coeficientes suavizados a lo largo de z (gaussiana de 18 cm) por tramos; la planta y = T(x, z) por parches
  cuadraticos robustos (capo, aletas, techo, alfeizar, contrafuertes); morro y zaga z = F(x, y) por bandas (ajuste
  robusto simetrico). La planta (el semiancho) y el canto del estribo salen de estas medidas.
- **La jaula** (delorean_carroceria): la topologia de la ronda 6 en una rejilla regular (19 x 15 cm en el normal,
  32 x 26 en el ligero; a lo largo, por la z de las estaciones, igual en las tiras que comparten fila: sin juntas en T),
  cada posicion soldada llevada a la superficie de su eje (en las aristas, por turnos en las dos), las que no tocan
  ninguna siguen a sus vecinas; normales del gradiente de la superficie donde la posicion es de una sola. Fuera el
  bisel y el abombado falso de la ronda 7.
- **Equipo adosado del STL** (conv_delorean.kit_lateral): las caras que sobresalen mas de 1 cm de la chapa suave, en
  las zonas que se ven en las fotos (conducto tras la puerta y su bajada, cajas de las aletas delanteras,
  retrovisores, cableado del estribo), por componentes conexas, cada una diezmada aparte, base hundida 1,5 cm,
  normales transferidas de las caras originales (2 cm).
- **Sin huecos** (tools/delorean_huecos.py y test_huecos): pasos de rueda cerrados por dentro, bajos cerrados con
  faldon soldado al estribo, cierres delante y detras, cubierta cerrada bajo los conductos traseros.
- Error de la chapa suave frente al STL (solo los pixeles de chapa, de -3 a +1 cm): costado 5,4 mm de media (4,0 de
  mediana); planta 10,8 mm (8,5).

## Ronda 9 (2026-12-11): tono, faros a la vista, siluetas y horneados

- **Tono**: fuera el aclarado de la pintura (ACLARA 0, antes +20 / +16 / +12) y REFLEJO_GANA 1,0 (antes 1,25);
  REFLEJO_SUELO 34 sin cambios. Gris medio claro en la seleccion, el Salon y PALM. En vuelo, de lado, la sombra sale
  del codigo (demo/main.c: luz_aplica / coche_color, CARRO_BRILLO y la luz de la etapa cex_lv para la pintura de
  tipo 2); en los datos no hay palanca (b1 / b1n de la cola KT2 solo tocan la pintura de tipo 1). main.c sin tocar.
- **Faros y calandra a la vista** (aviso del usuario: la chapa los tapaba): la cara del STL se retranquea en los
  faros de los lados (8-12 cm detras de la chapa ajustada), y la calandra se ponia ahi. Ahora va sobre la cara del
  STL pero nunca detras de la chapa (delorean_carroceria.chapa_delante: lo mas adelantado de la chapa del morro en una
  rejilla de 5 mm), 1 cm por delante, en 25 columnas (cada una delante de lo que tiene alrededor). Los faros de noche
  (G_FARO) se colocan con la misma cota, 3 mm por delante de la calandra. Prueba: `delorean_huecos.py --calandra`
  (frente y 3/4 delantero a cada lado, z-buffer de 4 mm; lo que queda a menos de 3 mm por detras de otra cosa cuenta
  como tapado): 59,8 % -> 98,1 % de frente y 60 % -> 96 % en 3/4.
  El rotulo DMC de la calandra salia en espejo (u crecia hacia +x; de frente la derecha del que mira es -x): corregido.
- **Siluetas**: luna y techo (Z_LUNA -0,80, techo 1,13), contrafuerte a la altura del STL, aleta continua con el capo
  en planta, paragolpes trasero con el canto a 0,36, casco interior oscuro y forro del techo (sin fondo visible).
  IoU de la pieza de chapa contra el STL en docs/DELOREAN_STATUS.md.
- **Horneados**: escalon alto del paragolpes trasero con el relieve del STL (conv_delorean.zaga_horneada, 256 x 32 VQ,
  leido desde detras); cara de la llanta con el relieve de la turbina del STL, oscura y con contraste.
- Pendiente de la ronda: equipo de la cubierta rediezmado por componente, frente horneado, tapa de gasolina, lamas
  negras de las ventanillas traseras, retrovisores con la forma del STL, hombro redondeado del neumatico; huecos a
  cero (quedan agujeros pequenos en la junta de la luna con el techo y en el contrafuerte).

## Ronda 10 (2026-12-11): chapa de planos, gris metalizado de los Ferrari y cero huecos

- **Chapa**: la de planos de la ronda 7 (commit 136ce32: la ajustada al STL queda tras --ajustada y no se entrega).
  El usuario da el diseno por bueno: sin curvatura nueva (la curvatura analitica que se probo se retiro: diseno
  congelado).
- **Color** (pedido del usuario: "gris metalizado, un gris que haya de los Ferrari"): el gris metalizado oscuro de los
  Ferrari, juego 1, color 4 de su paleta CEX2 (0x676D73; la plata, 0xA8B4BC, es la del juego 0), como pintura fija en
  la ranura 0 de los dos juegos, sin aclarar (ACLARA 0); brillo 0,75 y f0 0,6 como los Ferrari; reflejo difuminado del
  F430 con REFLEJO_SUELO 12 y REFLEJO_GANA 0,75 (media del mapa 34, como la del mapa nitido del F430, 35; con 34 y 1,0
  era 65 y lavaba el gris).
- **Cero huecos** (delorean_huecos, 32 vistas, normal y ligero; test_huecos lo exige): casco interior por dentro del
  costado inclinado (sobresalia: los parches negros del costado y la cuna de la puerta); alma oscura entre el conducto
  plateado y la chapa; cableado a 4 mm del costado y siguiendo la planta; juntas de las puertas sobre la planta (no a
  W) y hasta el cableado; arcos de 13 puntos tambien en el ligero; paredes de los conductos traseros hasta la punta de
  las lamas y tapas entre lama y lama; panel bajo entre los conductos detras de Mr. Fusion; forro del techo hasta el
  borde de las ventanillas; esquina del montante A bajo el techo; respaldos oscuros bajo la base de la luna y el borde
  trasero del techo; canto del capo 2 cm antes de la luna. Los brillos aditivos del vuelo ya no cuentan como tapa (de
  dia no se ven).
- **Horneados con la chapa de planos**: los mapas del STL solo para hornear texturas (conv_delorean, `horno`): el
  escalon alto del paragolpes trasero con el rotulo en relieve (muestreado en -x: el modelo es el STL con la z
  invertida y el rotulo salia en espejo); la llanta sale del STL de la rueda como antes.
- Calandra y faros: 98,1 % visibles de frente, 97,6 % en 3/4.

## Ronda 11 (2026-12-11): pilotos por celdas, interior a la vista y llamas de las turbinas

- **Pilotos de freno celda a celda** (pedido del usuario: "cada cuadro deberá iluminarse de forma independiente"): cada
  celda roja de los pilotos (columnas 1 a 6, dos filas, por lado) es su propio quad aditivo recortado al interior de la
  celda (la junta oscura de 3 px de textura, siempre a la vista): freno (G_FRENO) intenso y posicion (G_NOCHE) tenue.
  La blanca de dentro y la ambar de fuera no se encienden con el freno. Sin freno, el rojo oscuro de la textura.
  El escalonado del centro hacia fuera (unos 30 ms por celda) necesita codigo en demo/main.c (kit_paso no tiene una
  senal del freno): no esta escrito; ver docs/DELOREAN_STATUS.md.
- **Interior visto desde fuera** (pedido: "falta todo el interior del coche"): la tapa del casco oscuro de la ronda 9
  estaba a 0,75 en el habitaculo y lo tapaba (por los cristales se veia negro): ahora baja al suelo. En la pieza 0
  (la vista 1 no la dibuja; alli sigue la cabina, pieza 13, sin duplicar): cuadro con visera, consola de los
  circuitos temporales (la textura de la vista 1), tunel, caja del mando, paneles de las puertas con reposabrazos,
  la caja del condensador tras los asientos con su Y aditiva (siempre encendida, chisporroteo del canal 96, mas de
  noche), pilotos de la consola (canales 97 a 102), mazos de cables finos por el tunel, el salpicadero y detras de los
  asientos; asientos del STL con mas caras (260 en el normal, 70 en el ligero). Cristales algo mas claros (alfa 112 y
  tinte 0x343434; antes 140 y 0x4C4C4C). En el ligero, menos pilotos y mazos.
- **Llamas de las turbinas en vuelo** (pedido: "el fuego que sueltan las turbinas al volar"): por salida, dos quads
  cruzados (con tres no cabia el ligero en 8000 vertices) y tres discos escalonados que miran atras (de canto, desde la
  camara de detras, los quads no se ven), con una textura de llama propia de 32 x 64 dibujada en delorean_luces (nucleo blanco amarillento, cuerpo
  naranja, punta rojiza), con la ganancia bajando hacia la punta: con el canal TURBINA (revoluciones y ruido cada
  50 ms) la llama se alarga con el gas; el halo de la boca, el de la ronda 5. Impulsores bajo las ruedas mas
  brillantes, con un nucleo blanco azulado (solo en el normal) y un cono corto de luz hacia fuera de la rueda.

## Ronda 12 (2026-12-11): celdas nitidas, interior a la vista, llama legible y cabina cerrada

- **Freno**: sin escalonado (el usuario quiere los cuadros a la vez, separados por la junta). Cada quad encendido se
  calcula sobre la misma tira y las mismas coordenadas de textura que los pilotos, en el interior de su celda; ahora
  medio pixel de textura mas adentro por lado (de 2,5 a 14,5 de los 16 de la celda) para que a distancia de carrera el
  filtrado no empaste la junta. Blancas y ambar, apagadas con el freno.
- **Interior desde fuera**: cristales con alfa 86 (antes 112) y tinte neutro 0x262626 (0x343434); la oclusion horneada
  no oscurece el habitaculo mas de un 20 % (delorean_luz.hornea); asientos de 105 a 138 de gris y salpicadero, visera,
  tunel, puertas y caja del condensador mas claros; de noche, la Y y los circuitos temporales con mas brillo propio.
- **Llama**: eje hacia atras y 32 grados hacia abajo (desde la camara de persecucion el plano ancho se ve de arriba),
  dos planos (ancho 0,20 y estrecho 0,14) de cinco filas, 0,95 m (a fondo se ven 0,6-0,9 m: la ganancia cae hacia la
  punta), nucleo y halo ancho (0,34 m) tenue; sin los discos naranja y rojo de la ronda 11 (los vertices pasan a la
  longitud).
- **Vista 1** (pedido: "acerca la camara mas al parabrisas y que se note que no hay huecos; parece que las puertas
  esten abiertas"): ojo -0,34 / 0,87 / 0,21 (antes 0,33; tools/delorean_camara.py, PARAM.DAT del modelo 11). Cabina
  cerrada (pieza 13, solo la vista 1): panel de cada puerta del suelo al alfeizar y de la mampara a detras del
  asiento, marco entre el montante A y la ventanilla, montante por fuera en el plano de la luna, ventanilla de marco a
  marco, luna hasta el montante, forro y marco superior hasta el riel. Prueba `delorean_huecos.py --cabina` y
  `test_cabina_cerrada`: desde el ojo, fov horizontal de 70 grados con giros de +-10 en guinada y cabeceo, 15552 rayos;
  ninguno sale sin tocar la cabina o sus cristales (antes 1600).

## Ronda 13 (2026-12-12): vuelo fuera de la calzada, plata del Daytona y rotulo del titulo

- **Vuelo fuera de la calzada** (pedido: "que pueda salirse de pista volando como lo haria en carretera ... si se sale al
  arcen fuera de carretera no bajaria su velocidad"): fuera el pasillo (la calzada menos 2 m que hacia de muro); en
  vuelo, los mismos muros y limites que en el suelo (muro_original con la colision del original; si no, los limites de la
  ruta y los muros entre calzadas). Debajo, siempre el asfalto liso (comun/boost.c boost_sup_vuelo: ni frenada ni
  agarre de fuera de pista, ni polvo ni tierra; la "fuera" de puntos y misiones mira esa misma superficie). Aterrizar
  fuera de la calzada vale: al tocar, la fisica de esa superficie. El Firebird no cambia (su salto conserva el pasillo
  de boost_pasillo).
- **Altura fuera de la calzada**: VUELO.DAT lleva ahora dos perfiles (dos bloques VLO1 seguidos): el de siempre (sobre
  la calzada menos 1 m) y, detras, el de todo el ancho rodable (los limites de la ruta menos 1 m por lado: el muro de la
  orilla, a menos de 0,3 m del limite, no cuenta; lo para la colision). boost_hover_techo usa el segundo cuando el centro
  del coche no esta sobre la calzada (boost_calzada en su x). Decidido con datos: con un solo perfil de todo el ancho
  (lo primero que se probo), en PALM las farolas y palmeras del arcen (3-5 m, entre 0,4 y 21 m fuera de la calzada)
  bajaban el vuelo sobre la calzada a 0,35 m durante cientos de metros (Flycast: "libre 1.0"); con dos, sobre la
  calzada vuela como antes y fuera baja a lo que dejan los obstaculos del arcen (no los atraviesa).
- **Plata del Daytona** (pedido: "la paleta de color metalizado con brillo" del 365 GTS/4 Daytona): en SALON.DAT, la
  primera fila de COLORES DEL COCHE es el registro 1 (modelo 1, ficha 0: COCHE00.DAT) con el color 4; coche_color(4) da
  cex_col[8 x ranura + 3]: la pintura del Daytona (CEX2 tipo 2) es la ranura 0, juego 0, color 4 = 0xEBEBEB (sus mallas
  de tipo 1, ranura 1: 0x808080). El DeLorean la lleva como pintura fija con el mapa de reflejo propio del Daytona
  (--ferrari COCHE00.DAT), brillo 0,75 y f0 0,6, especular blanco; tres variantes del mapa (--reflejo): nitido (el del
  Daytona tal cual, 256 x 256), leve (gaussiana de 5 / 256, 128 x 128) y difuso (14 / 256), sin levantar ni bajar. Por
  defecto el nitido: el mas parecido al Daytona de la seleccion (RGB en docs/DELOREAN_STATUS.md).
- **Rotulo del titulo** (pedido: "en la pantalla de inicio, PORT BY ARKRETRO"): comun/menu.c, pantalla TITULO, abajo y
  centrado (y 446, bajo el INICIO), con la fuente del menu (el grupo COMUN se sube tambien en el titulo) en el azul
  oscuro del logo. Codigo comun: vale igual para la clasica. No habia texto de creditos en el titulo.
- .text 818564 -> 818628 B (+64: sin el pasillo del vuelo, con el segundo perfil de VUELO.DAT, boost_sup_vuelo y el rotulo).

## Ronda 14 (2026-12-12): brazos de las ruedas, capo, morro y RAM

- **Brazos de las ruedas plegadas** (referencia del usuario: "fijate en las ruedas"): por rueda, dos barras grises de la
  carroceria del paso de rueda a la bisagra del pliegue (10 cm hacia dentro y 6 por debajo del centro de la rueda: el
  eje de coche_anima_matrices), la bisagra cruzada y, en el normal, los dos tirantes del buje (piezas 4-7, giran con
  la rueda). Rodando quedan dentro de la rueda y del paso; en vuelo, a la vista. El neumatico ya era negro de perfil
  alto con la llanta de turbina del STL.
- **Capo** ("fijate en el capo"): menos especular en sus vertices (0,74 frente a 0,96: el acero cepillado mas oscuro
  que los costados), dos nervios finos a lo largo, la tapa de llenado y el canto delantero oscuro sobre la calandra.
- **Morro**: cajas del equipo en las aletas, junto a los faros; faros de noche blancos frios (0xE4EEFF). El paragolpes
  de dos labios con sus intermitentes y la zaga (bobinas, rotulo, pilotos) ya estaban.
- **Ligero** (8000 vertices): sin visera, cuadro ni tunel vistos desde fuera, sin pedales en la cabina (no se ven desde
  el ojo) y asientos de 50 caras; sin los tirantes del buje. 7970 vertices.
- **RAM**: VUELO.DAT (15 KB) se lee la primera carrera con el DeLorean (vuelo_carga, desde boost_carrera, como
  DLSFX.DAT) y alli se queda, no al arrancar. En pausa se calla el zumbido del vuelo (vuelve al seguir).

## Pendiente / no verificado

Ver docs/DELOREAN_STATUS.md.
