# Estado del DeLorean (2026-12-10)

Ficha 10 (la del 328 GTS) sustituida por el DeLorean DMC-12 con el equipo de Regreso al futuro II en todos los modos
del Mod, dentro del presupuesto de Dreamcast (docs/DELOREAN.md). Visto SOLO en Flycast (no emula el coste de relleno de
la PVR); en consola real, nada.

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
