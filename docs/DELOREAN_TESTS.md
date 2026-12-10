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
