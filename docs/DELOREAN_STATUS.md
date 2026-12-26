# Estado del DeLorean (2026-12-12, ronda 14)

Ficha 10 (la del 328 GTS) sustituida por el DeLorean DMC-12 con el equipo de Regreso al futuro II en todos los modos
del Mod, dentro del presupuesto de Dreamcast (docs/DELOREAN.md). Visto SOLO en Flycast (no emula el coste de relleno de
la PVR); en consola real, nada.

## Ronda 14 (brazos de las ruedas, capo, RAM, pausa)

- Flycast, binario de entrega: 468K libres al arrancar (453K en la ronda 13: VUELO.DAT ya no se lee al arrancar),
  VOZ 35, 778K en carrera, sin "Out of memory". VUELO.DAT y DLSFX.DAT se leen al empezar la primera carrera con el
  DeLorean.
- Normal 9444 vertices, 1004 mallas, texturas 94 KB; ligero 7970 vertices, 959 mallas, 98 KB. Huecos 0 / 0; cabina
  cerrada (0 rayos).
- Pausa: con PRUEBA_PAUSA (PALM; en vuelo del DeLorean; en el salto del Firebird) y con START de verdad en el binario
  de entrega, s, v, crono, tiempo, trafico y el vuelo (fase, t, h) quedan identicos durante la pausa y la imagen
  quieta; al seguir, el vuelo continua desde el mismo t (los 20 s que quedaban). Lo que corria en pausa: las luces
  animadas de KIT1 (kit_paso, con el reloj de la consola) y el zumbido del vuelo del DeLorean; ya no.

## Ronda 13 (vuelo fuera de la calzada, plata del Daytona, rotulo del titulo)

- Flycast, binario de entrega: 453K libres al arrancar (459K con VUELO.DAT de un bloque; 463K en la ronda 12: el
  segundo perfil, 9 KB mas, se lee al arrancar), VOZ 35, 778K en carrera, sin "Out of memory". .text 818628 B (+64).
- Vuelo (PRUEBA_BOOST=1027, volante a la derecha en el aire, PALM): despega a 102 km/h en x -1, se va a x 18-27 m
  (fuera de la calzada, hasta el limite rodable) y vuela 20 s entre 79 y 118 km/h sin frenar; bajo las palmeras del
  arcen baja a ras (0,35 m) y vuelve a 4 m; aterriza en x 14 a 129 km/h.
- Color: Daytona = ficha 0, COCHE00.DAT; juego 0 (ranura 0 de su pintura), color 4 del Salon = 0xEBEBEB. RGB medio en
  la seleccion de Flycast (cajas puestas a mano en cada captura: la plataforma gira y el encuadre no coincide del todo):
  Daytona costado 167 168 167, capo 219 220 220; DeLorean nitido 170 172 170 / 230 229 229; leve 132 134 132 /
  248 248 248; difuso 165 166 165 / 188 188 187. Por defecto, el nitido (texturas 94 / 98 KB, dentro de los 100).

## Ronda 11 (pilotos por celdas, interior, llamas)

- Normal 355104 B, 970 mallas, 9188 vertices, texturas 82048 B; ligero 332128 B, 965 mallas, 7978 vertices,
  texturas 86144 B. Huecos 0 / 0; calandra 98,1 / 97,6 %.
- Flycast: 463K al arrancar, VOZ 35, 788K en carrera, sin "Out of memory". DIAG_MS en PALM (PRUEBA_AUTO, s 5 a 60):
  datos_mod12 dib 18,77 ms, 26026 vertices; datos_mod13 (interior y pilotos) 19,16 ms, 26762 (+0,39 ms). Con el salto
  (PRUEBA_BOOST=3): 18,53 -> 18,54 ms (las llamas solo se dibujan en vuelo; la media del recorrido casi no cambia).
- Pendiente (necesita codigo en demo/main.c, no escrito): el encendido escalonado de las celdas del freno (del centro
  hacia fuera, 30 ms por celda). Propuesta: en kit_paso, bloque KIT_DELOREAN, guardar el instante en que se pisa el
  freno y poner kit.can[k] = 255 cuando han pasado 30 k ms (k = 0..5, una por columna, de dentro hacia fuera), 0 al
  soltar; en los datos, las celdas pasan de G_FRENO a esos canales. Calculo unos 70-90 B de .text (quedan unos 64 B
  antes del salto de 8K). Canales libres para el DeLorean: 0..31 (el escaner del Firebird; el DeLorean no lleva) y
  53..63.
- Interior: la Y del condensador esta siempre encendida con un chisporroteo (canal 96, cambia cada 0,28 s): el
  parpadeo lento pedido tambien necesitaria un canal nuevo en main.c.

## Ronda 10 (chapa de planos, gris metalizado, cero huecos)

- Normal 299296 B, 802 mallas, 7870 vertices, texturas 63616 B; ligero 311680 B, 857 mallas, 7405 vertices,
  texturas 84096 B.
- Huecos: 0 de 32 vistas en el normal y en el ligero (antes 19 y 17). Calandra y faros 98,1 % / 97,6 %.
- Color: 0x676D73 (gris metalizado oscuro de los Ferrari), REFLEJO_SUELO 12, REFLEJO_GANA 0,75. RGB medio del
  costado en la seleccion de Flycast: antes (datos_mod11, plata) 145 152 156; ahora 97 101 104; F430 en ese gris,
  96 96 96. Capo, por el reflejo del cielo: 151 157 158 -> 143 144 145.
- La ajustada al STL (rondas 8 y 9) queda tras --ajustada, sin entregar; la curvatura analitica sobre los planos,
  cancelada por el usuario.

## Ronda 9 (tono, faros, siluetas)

- Normal 375904 B, 976 mallas, 10478 vertices, texturas 63616 B; ligero 332256 B, 953 mallas, 8005 vertices,
  texturas 84096 B (dentro del presupuesto: menos de 1000 / 8000).
- Tono: ACLARA 0, REFLEJO_GANA 1,0, REFLEJO_SUELO 34. En vuelo, de lado, la sombra sigue saliendo del codigo
  (luz_aplica / coche_color con CARRO_BRILLO y cex_lv); main.c sin tocar.
- Calandra y faros visibles (`delorean_huecos.py --calandra`): normal 98,1 % de frente, 96,1 / 96,4 % en 3/4;
  ligero 97,7 / 95,9 / 95,8 % (antes 59,8 / 60 %).
- IoU de la chapa contra el STL (pieza 0, sin ruedas), normal / ligero, antes (ronda 8) -> ahora: perfil
  0,875 / 0,870 -> 0,938 / 0,933; planta 0,958 / 0,951 -> 0,960 / 0,957; frente 0,921 / 0,940 -> 0,932 / 0,942.
  No llega al 0,97 pedido en perfil y planta.
- Huecos (32 vistas): normal 10, ligero 20 con agujeros pequenos (el mayor 30 cm2; la mayoria de 2 a 7 cm2), en la
  junta de la luna con el techo y en el contrafuerte. No esta a cero.
- No hecho: equipo de la cubierta rediezmado por componente, frente horneado, tapa de gasolina, lamas de las
  ventanillas traseras, retrovisores del STL, hombro del neumatico.

## Ronda 7 (la tecnica de los Ferrari)

- Normales suavizadas con bisel en el hombro y abombado leve, oclusion horneada, calandra, faros, ruedas, cristales con
  reflejo, equipo por colores (docs/DELOREAN.md). Normal 869 mallas, 7676 vertices, 73 KB de texturas; ligero 907
  mallas, 6982 vertices, 93 KB.
- El reflejo es ya el del F430 de verdad (COCHE05.DAT); en la ronda 6 se leyo el COCHE13.DAT, el Dino 246.
- Pendiente: en vuelo, de lado y desde abajo, la chapa sigue algo oscura con el mapa de la etapa.

## Ronda 6 (carroceria de planos, gris de los Ferrari)

- Carroceria rehecha de planos rectos (docs/DELOREAN.md); del STL solo el equipo de la pelicula. Normal 339488 B,
  988 mallas, 7985 vertices; ligero 316704 B, 925 mallas, 6993 vertices; texturas 90 / 92 KB.
- Flycast (binario de entrega, por el menu real): 463K libres al arrancar, 790K al empezar la carrera, VOZ 35, sin
  "Out of memory"; Salon, seleccion, PALM de dia, LASV de noche frenando y vuelo de lado vistos.
- No casa con las fotos: el equipo de la cubierta sigue siendo el del STL simplificado; sin grano cepillado; las
  rejillas de lamas del cristal trasero no estan (las tapa el equipo); los intermitentes de los paragolpes, el
  rotulo DELOREAN del paragolpes trasero y las manetas no estan; en vuelo, visto de lado y desde abajo, el gris sale
  oscuro (refleja el suelo del mapa, como un Ferrari gris).

## Ronda 5 (exterior, brillo, sonido, musica, vuelo pilotable)

- Normal 407520 B, 1080 mallas, 10361 vertices, texturas 92 KB; ligero 347712 B, 1000 mallas, 7999 vertices,
  texturas 94 KB. Pilotos de freno por celdas, turbinas de la zaga (canal 104), astillas fuera, capo liso, acero frio.
- DLSFX.DAT 101,6 KB en el AICA, solo con el DeLorean y en la primera carrera con el (0 B de RAM principal al
  arrancar): en Flycast el log da `DLSFX: toca 3, 0, 1, 2` (estallido, despegue, zumbido, aterrizaje) en cada vuelo.
- Musica: tarjeta 16 de la lista 2 ("POWER OF LOVE (REMIX)"), MUS74/MUS75. No esta en el Salon (gratis, como las
  otras dos de mas).
- Vuelo pilotable: en SNOW despega en curva (deriva -2,1 grados) y derrapa en el aire (deriva hasta 8,8 grados, el
  contador de derrape a 35) a 4,00 m, con la velocidad que lleva el jugador (162..263 km/h, no fija). Sin rebufo en
  vuelo (el rebufo de la ronda anterior aun salia en el HUD; corregido y medido, ver DELOREAN_TESTS.md).
- RAM (binario de entrega por el menu real, tarjeta 16 elegida, carrera PALM -> ALPI): 463K libres al arrancar, 495K
  en el menu, 754K en carrera como poco; VOZ 35 muestras; ningun "Out of memory"; "musica: MUS74.ADP" en carrera.
  .text 876480 B (no cruza el limite de 8 KB: ver DELOREAN.md).
- Sin verificar: la compra en el Salon (no existe); el roce con el muro del pasillo en vuelo solo por codigo (la
  respuesta del muro del juego); quedan triangulos claros junto a la base de la luna; consola real.

## Ronda 4 (vista 1: encuadre, parabrisas y cristal; sin brazos)

- Fuera los brazos del piloto de la ronda 3 (codigo retirado). Ojo -0,34 / 0,87 / 0,33. Montantes, marco superior,
  techo, parasoles, retrovisor, marcos de las puertas y cristal translucido en la cabina de la vista 1. Visto en
  Flycast de dia (recta y curva), de noche (LASV) y en el tunel de SNOW.
- Ligero 344448 B, 1000 mallas, 7955 vertices. RAM 464K al arrancar; carrera 773K como poco. Cristal +0,3 ms.
- Sin verificar: el montante derecho y la parte de abajo del aro quedan fuera del encuadre (la vista mira al frente,
  sin cabeceo); la salida y la meta con la vista 1 sin el piloto solo vistas en la salida; consola real.

## Ronda 3 (brazos del piloto del juego en la vista interior)

- El original no dibuja la pareja en la vista interior de ningun coche; aqui, solo con el DeLorean, se dibujan los
  brazos y las manos del piloto del juego (piezas cuyos huesos son todos de brazo, docs/DELOREAN.md) en su postura de
  conducir, girando con el volante. Visto en Flycast en recta, en curva a los dos lados y frenando.
- Ficheros: ligero 349024 B, 960 mallas, 8183 vertices; normal sin cambios. PARAM.DAT con el ojo nuevo.
- RAM: 456K libres al arrancar (binario de entrega; "VOZ: VOCES.DAT, 35 muestras", sin "Out of memory"); en carrera
  806K al empezar y 773K como poco (binarios de prueba, PALM).
- Testigo de freno de la vista 1 encendido al frenar y pilotos traseros rojos (no naranjas) al frenar: vistos en Flycast.
- Sin verificar: la acompanante no se dibuja (solo el piloto); con otras parejas (CHRppaa.DAT distintas) el numero de
  piezas de brazo y su encaje en el aro, solo con CHR1109; las manos quedan algo por dentro del aro (la postura es la
  de conducir del modelo 11, como fuera); el corte del hombro (piezas con pesos del pecho fuera) no se ve desde el ojo
  en las pasadas hechas, pero no se ha mirado con la camara girando en vuelo; la pasada por el menu real con teclas no
  se ha repetido (solo el arranque).

## Ronda 2 (color, luces, interior, Hover Conversion)

- Ficheros: ligero 352416 B, 960 mallas, 8325 vértices (los ~330 de más sobre 8000 son los brazos, el suelo, los
  testigos de la vista 1 y los brillos del vuelo); normal 407520 B, 1080 mallas, 10361 vértices; texturas 92 KB (14);
  bloque fijo 291380 / 354628 de 507904 B (57 % / 70 %). VUELO.DAT 5292 B (nuevo).
- Flycast, binario de entrega por el menú real (licencia nueva, ENTIRETY, Salón, selección, OUTRUN con el DeLorean
  hasta ALPI): RAM libre al arrancar 464K (469K antes: VUELO.DAT y ~3 KB de código; .text 876448 B, a 96 B de un
  límite de 8 KB del enlazado), "VOZ: VOCES.DAT, 35 muestras", 496K en el menú, 788K al empezar la carrera, 755K como
  poco en las lecturas de la ruta, cambio de etapa PALM -> ALPI; ningún "Out of memory"; KIT1 banderas 5e.
- Flycast, binarios de prueba: en carrera 752-857K libres (mínimo 752K en LASV de noche, tras las lecturas de la ruta),
  sin "Out of memory"; vuelos de 20 s en PALM, LAKE, SNOW (túnel y curvas) y LASV de noche (tramo cubierto); bajadas
  ante lo que hay encima; aterrizaje antes de cada unión; ruedas horizontales con impulsores; rótulo HOVER CONVERSION.
- Coste del vuelo por cuadro: un boost_libre (recorre los tramos de la etapa: 0-220) y un boost_calzada por paso;
  no medido con DIAG_MS en esta ronda.

## No resuelto o no verificado (ronda 2)

- Cruzar checkpoints y bifurcaciones en el aire (pedido): no se hace; el vuelo aterriza antes de la unión (ver
  docs/DELOREAN.md, "Uniones"). La meta igual: aterriza antes.
- El testigo de freno del salpicadero y los pilotos de freno no se han capturado encendidos en la hoja (los de noche sí).
- La pasada por el menú real con teclas necesitó esperar más en el vídeo del título (el guion de las tandas se
  desincronizaba: pulsaba START antes de que el vídeo atendiera el mando); no es del juego.
- El tráfico debajo con la altura limitada (golpe y caída) y el apoyo al aterrizar sobre un vehículo con el vuelo
  largo: por lectura del código (es el de la ronda anterior), sin prueba propia.
- El tiempo agotado en el aire con el vuelo largo: por lectura del código y por la prueba de anfitrión del aterrizaje
  pedido.
- Las fotos de referencia se miraron; la silueta del STL no se ha retocado (casa con 05 y 10 a ojo).

## Ronda 1

## Medido

- Ficheros: ligero (carrera) 337536 B, 900 mallas, 7972 vértices, 5590 triángulos con área; normal (menú) 399904 B, 1000
  mallas, 10329 vértices, 7541 triángulos. Bloque fijo 279328 / 351136 de 507904 B (55 % / 69 %). Texturas 88 KB (12).
- Flycast, binario de entrega por el menú real: RAM libre al arrancar 469K (la de la Rev 2.15.23), "VOZ: VOCES.DAT, 35
  muestras", 502K en el menú, 793K al empezar la carrera con el DeLorean, 760K como poco en las lecturas de la ruta y
  819K tras el cambio de etapa (PALM -> ALPI); ningún "Out of memory". VRAM libre con el coche: 1183K en el Salón y
  1736K en carrera.
- Coste de dibujo en PALM (DIAG_MS, PRUEBA_AUTO, mismo binario y recorrido, medias de s 200 a 2900): DeLorean dib
  18,99 ms (máximo 23,83), 39,4 fps, 26703 vértices por cuadro en la escena; 328 GTS de la 2.15.23 dib 20,80 ms
  (26,22), 38,1 fps, 26916 vértices. Flycast no cuenta el relleno de la PVR: la cifra solo compara la CPU y el envío.
- Vista interior (binario de prueba, PARAM.DAT con el ojo nuevo): salpicadero, circuitos temporales, volante y testigos
  del salpicadero encendidos con la barra; con el ojo del 328 GTS el salpicadero quedaba fuera del encuadre.
- Salto: "BOOST: techo 3.20 m, cima 4.00 m, vuelo 2.433 s" (1,433 + 1 s de crucero); despegues con "crucero si" en
  LASV de noche a 182 y 237 km/h, ruedas plegadas sobre el autobús y aterrizaje con chispas ("CHISPA suelo").

## No resuelto o no verificado

- Consola real (relleno de la PVR, caché, GD-ROM) y otros emuladores.
- "BOOST: crucero no" (el salto del Firebird cuando la zona no da para el crucero) no se ha visto en Flycast: la prueba
  de despegar en el último punto de una zona (PRUEBA_BOOST=643 en LAKE) no llegó a despegar en 40 s. Solo por lectura
  del código (`boost_motivo` prueba las dos leyes) y por la tabla de zonas.
- La pasada por el menú real con teclas no salta (la barra no se llena conduciendo a ciegas); los saltos se vieron con
  binarios de prueba que la llenan solos.
- La ficha 10 es la del 328 GTS, no la del 512 BB: el DeLorean lleva su física, motor, tacómetro (el de Ferrari), caja
  de choque (más corta: el DeLorean sobresale) y cámara.
- Las escenas de meta y del final, el choque con vuelco, el fantasma de la Contrarreloj, INFARTO, COAST 2 COAST y
  OUTRUN2SP con este coche no se han corrido en esta revisión (los ocupantes y la meta sentada se midieron en la rama
  con la geometría de cabina que no ha cambiado).
- La compra en el Salón con una licencia sin el truco ENTIRETY y una VMU con un color del 328 GTS guardado.
- Pilotos de freno y faros de noche: por datos; en la captura nocturna se ven los pilotos de noche, el freno no se ha
  mirado aparte.
- El acero se ve muy claro en la selección (fondo blanco y la luz del menú); en carrera, bien.
- Las facetas del capó (simplificación del STL) siguen a la vista desde arriba.
