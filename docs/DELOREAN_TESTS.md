# Pruebas del DeLorean

TODO LO DE ESTE FICHERO SE HA VISTO SOLO EN FLYCAST (no emula el coste de relleno de la PVR ni la caché) y en el
anfitrión. En consola real no se ha probado nada.

## Anfitrión

`python3 -I tools/pruebas/ejecuta.py`: 62 pruebas en verde (5 saltadas por falta de datos). Nuevas: test_delorean.py
(unión de tiras con degenerados y su tope de 256 vértices, normales CEX2 al unir, alto del coche, cola KT2 de 13
palabras frente a la de 12 del Firebird, tabla del Salón del 328 GTS); test_boost.py `test_crucero_delorean` (1 s
nivelado en la cima, duración T + 1 y caída tras un golpe). test_windows.py vuelve a pasar (ninguna fuente del
sistema: todo con tools/fuentes.py).

Sin emulador, sobre los ficheros generados:

    python3 -I tools/validate_delorean.py <salida>/COCHE10.DAT <salida>/COCHE10L.DAT   # estructura y bloque fijo
    python3 -I tools/audita_coche_ord7.py <salida>/COCHE10L.DAT <datos de antes>/COCHE10L.DAT
    python3 -I tools/visor_coche_ord7.py <salida>/COCHE10L.DAT vistas.png              # seis vistas en reposo

## Flycast

Binario de entrega (sin defines) por el menú real con teclas: licencia nueva, truco ENTIRETY, Salón (página FERRARIS
con el DeLorean en 3D y sus rótulos), selección de coche en OUTRUN (logotipo, lista, coche girando, sin botón Y) y
carrera en PALM con el DeLorean (ligero). Registro: "VOZ: VOCES.DAT, 35 muestras", RAM libre al arrancar 469K, 502K
en el menú y 793K al empezar la carrera (760K como poco en las lecturas de la ruta), ningún "Out of memory"; KIT1
banderas 5e.

Binarios de prueba (compilados desde esta rama; los defines no van en la entrega):

| clave | defines | qué mira |
|---|---|---|
| noche | PRUEBA_AUTO PRUEBA_FICHA=10 PRUEBA_SIN_TIEMPO PRUEBA_CURSO=1 PRUEBA_NODO=7 PRUEBA_BOOST=199 PRUEBA_BOOST_S=700 PRUEBA_BOOST_LADO=7 DIAG_CHISPA | salto de noche visto de lado: ruedas plegadas, crucero, aterrizaje con chispas |
| inte | PRUEBA_AUTO PRUEBA_FICHA=10 PRUEBA_SIN_TIEMPO PRUEBA_BOOST=67 PRUEBA_VISTA=1 PRUEBA_VISTA_FIJA | vista interior (con el PARAM.DAT de tools/delorean_camara.py), testigos en vuelo |
| ult | PRUEBA_AUTO PRUEBA_FICHA=10 PRUEBA_SIN_TIEMPO PRUEBA_NODO=1 PRUEBA_BOOST=643 PRUEBA_BOOST_S=900 DIAG_CHISPA | despegue en el último punto de una zona ("crucero no"): no llegó a despegar |
| ms | PRUEBA_AUTO PRUEBA_FICHA=10 PRUEBA_SIN_TIEMPO DIAG_MS | coste de dibujo en PALM con el DeLorean y con el 328 GTS (mismos binario y recorrido; datos 2.15.23) |

Los guiones son los de las tandas del Firebird (pr.sh, camp.sh, vuelo.sh y menu2.sh) con las rutas de esta rama.

Resultado de la tanda: registro "BOOST: crucero si" en LASV (182 y 237 km/h) y en PALM (236 km/h), ruedas plegadas
sobre el autobús, "CHISPA suelo" al aterrizar; vista interior completa; coste de dibujo y RAM en docs/DELOREAN_STATUS.md.

## Ronda 2 (Hover Conversion, luces, interior)

Anfitrión: test_boost.py `test_hover` (20 s de despegar a tocar, sube y baja a 4 m/s como mucho, pliegue en 0,7 s,
ruedas verticales al tocar), `test_hover_obstaculos` (por debajo de lo libre menos el coche y la holgura en cada
paso, bajando antes), `test_hover_aterriza_antes` (aterrizaje pedido: unión, meta, tiempo) y `test_rebufo` (10 s);
test_salto_zonas.py `test_perfil_vuelo` (VUELO.DAT con la etapa sintética: viga, puente, señal, resplandor, túnel alto).
Las pruebas del salto del Firebird no cambian y siguen en verde (su ley no se ha tocado: bst.hover = 0).

Flycast (binarios de prueba, todos con PRUEBA_AUTO PRUEBA_FICHA=10 PRUEBA_SIN_TIEMPO y la barra que se llena sola):

| clave | defines extra | qué mira | resultado (registro BOOSTHOVER) |
|---|---|---|---|
| hov | PRUEBA_BOOST=3 PRUEBA_BOOST_T=4 | 150 s de PALM a LAKE | 6 vuelos de 20 s (o menos, antes de la unión), bajadas a 2,8 / 1,8 / 1,3 m bajo lo que hay encima al final de PALM, cambio de etapa en el suelo |
| hovl | + PRUEBA_BOOST_LADO=9 | despegue, vuelo y aterrizaje de lado | ruedas horizontales con impulsores cian |
| tun2 | PRUEBA_NODO=8 PRUEBA_S0=4736 PRUEBA_V=200 | SNOW: túnel (s 1052-1628, techo 11,5 m) y curvas | cruza el túnel a 4,0 m y baja a 2,3 m bajo dos obstáculos a 4,0 m |
| noc | PRUEBA_CURSO=1 PRUEBA_NODO=7 | LASV de noche | pilotos de noche, conducto azul, vuelo por el tramo cubierto (tun_dato 1) a 4,0 m |
| int2 | PRUEBA_VISTA=1 PRUEBA_VISTA_FIJA | vista interior | manos y mangas en el volante, suelo y mamparo (sin carretera bajo el salpicadero), pilotos que parpadean |

Binario de entrega por el menú real (menu_del.sh, con `hasta_menu` esperando 8 s en el vídeo del título antes de
START: con 3 s el primer START se perdía y el juego pasaba al vídeo de atracción): RAM, VOZ, Salón, selección, carrera
y cambio de etapa en docs/DELOREAN_STATUS.md.

## Ronda 5

- Anfitrion: 69 pruebas en verde (5 saltadas). Nuevas: `test_sonido` (DLSFX.DAT: cabecera, 4 muestras, tamano en el
  AICA) y `test_tarjeta_16` (la tarjeta 16 de la lista 2 en MENU.DAT). El derrape en vuelo y "el Firebird no cambia"
  no tienen prueba de anfitrion (la fisica es de demo/main.c): el Firebird no pasa por ninguna rama nueva (todas miran
  `bst.hover` o la fase 4, que solo pone el DeLorean) y test_boost sigue en verde.
- Flycast, binario de entrega por el menu real (menu_mus.sh: START hasta la musica del menu, ENTIRETY, OUTRUN, ficha
  10, tarjeta 16 de la lista 2): 463K al arrancar, 754K en carrera como poco, VOZ 35, sin "Out of memory", avance
  MUS75 en el selector y MUS74 en carrera, cambio de etapa a ALPI.
- Flycast, pruebas: hov8 (SNOW, PRUEBA_BOOST=35): despegue en curva (deriva -2,1), vuelo a 4,00 m derrapando (deriva
  hasta 8,8, derrape 35), 162-263 km/h; hov9l (PALM, de lado): `DLSFX: toca 3, 0, 1`, sin "Rebufo" en el HUD al pasar
  sobre el trafico; noc8 (LASV de noche): pilotos por celdas, de noche tenues y al frenar encendidos.

## Ronda 6

- Anfitrion: `test_carroceria_planos` (cada tira de acero es un plano con una sola normal, simetria, tiras de 256
  vertices como mucho, menos de 1700 / 1500 vertices de chapa). Conversion repetible byte a byte.
- Flycast: binario de entrega por el menu real (menu_del.sh con START hasta la musica del menu): 463K al arrancar,
  790K en carrera, VOZ 35, sin "Out of memory"; Salon (pagina FERRARIS, el DeLorean junto al 360 Spider plata),
  seleccion y PALM. Pruebas: noche en LASV (PRUEBA_CURSO=1 PRUEBA_NODO=7) y vuelo de lado (PRUEBA_BOOST=3
  PRUEBA_BOOST_LADO=7).

## Ronda 9

- Anfitrion: 73 pruebas, OK (5 saltadas). Nueva `test_calandra_visible`: una placa marcada se ve entera; con una
  chapa a 1 mm delante (z-fighting) o delante de media placa, no. Con DELOREAN_DAT, la calandra y los faros del
  COCHE10.DAT al menos al 90 % de su area proyectada de frente y en 3/4 delantero.
- `python3 -I tools/delorean_huecos.py --calandra COCHE10.DAT [imagen.png]`: porcentaje visible por vista (verde
  visible, rojo tapado en la imagen); codigo 1 si alguna baja del 90 %.
- Flycast: binario de entrega por el menu real (seleccion de 3/4 delantero y de frente, Salon), PALM de dia
  (DeLorean y Firebird), LASV de noche frenando, LASV de noche con la camara delante (PRUEBA_FRENTE=6, faros
  encendidos), vuelo de lado y vista 1.

## Ronda 10

- Anfitrion: 73 pruebas, OK (5 saltadas). `test_huecos` exige 0 vistas con huecos en el COCHE10.DAT de DELOREAN_DAT y
  en el COCHE10L.DAT de al lado; `test_calandra_visible` sigue por encima del 90 %.
- Flycast, binario de entrega por el menu real (menu10.sh: como el de siempre, y en la seleccion el F430 con Y hasta
  el gris): 463K al arrancar, 788K en carrera, VOZ 35, sin "Out of memory". Pruebas: PALM de dia, LASV de noche
  frenando y de frente (PRUEBA_FRENTE=6), vuelo de lado y vista 1.

## Ronda 11

- Anfitrion: 73 pruebas, OK (5 saltadas); huecos 0 en el normal y el ligero.
- Flycast: binario de entrega por el menu real (463K, VOZ 35, 788K en carrera); PALM de dia frenando, LASV de noche
  frenando y de frente (PRUEBA_FRENTE=5), vista 1, vuelo por detras (PRUEBA_BOOST=3) y de lado; DIAG_MS en PALM y con
  el salto, datos_mod12 frente a datos_mod13.

## Ronda 12

- Anfitrion: 74 pruebas, OK (5 saltadas). Nueva `test_cabina_cerrada` (caja cerrada: 0 rayos fuera; abierta por un
  lado: alguno; con DELOREAN_DAT, la cabina del COCHE10L.DAT: 0 de 15552). `python3 -I tools/delorean_huecos.py
  --cabina COCHE10L.DAT` da los rayos que salen.

## Ronda 13

- Anfitrion: 75 pruebas, OK (5 saltadas). Nueva `test_vuelo_fuera_de_calzada` (test_boost.py: boost_sup_vuelo, en vuelo
  la superficie es siempre el asfalto liso, tambien sobre arcen, hierba o arena; en el suelo, la de verdad).
- Flycast: titulo (titulo.sh), seleccion con el Daytona en sus colores (menu13.sh), las tres variantes del reflejo,
  PALM, LASV de noche y el vuelo fuera de la calzada (PRUEBA_BOOST=1027 PRUEBA_BOOST_MURO=1).

## Ronda 14

- Anfitrion: 75 pruebas, OK (5 saltadas); huecos 0 / 0; cabina cerrada.
- Flycast: pausa.sh (START de verdad en carrera con el binario de entrega: fotos antes, durante y despues), PRUEBA_PAUSA
  (PALM, cuadro 600; y PRUEBA_PAUSA=0 con PRUEBA_BOOST=3: en el aire, DeLorean y Firebird), seleccion, vuelo de lado
  y por detras, capo de frente (PRUEBA_FRENTE=4) y noche de frente.

