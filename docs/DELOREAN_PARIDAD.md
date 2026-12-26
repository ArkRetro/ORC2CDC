# Paridad del DeLorean con el Firebird (ficha 10, la del 328 GTS)

Visto solo en Flycast. "Datos" = comprobado sobre los ficheros; "Flycast" = visto en el emulador.

| Elemento | Estado |
|---|---|
| Modelo normal (menú, Salón) y ligero (carrera) | Flycast: COCHE10.DAT en la selección y el Salón, COCHE10L.DAT en carrera |
| Ruedas: giro, dirección, suspensión (pivotes ANI1 propios) | Datos (cuatro pivotes distintos, piezas 8-11 y bujes 4-7); Flycast en carrera |
| Ruedas plegadas en el vuelo (Hover Conversion, 0,7 s cada transición) | Flycast (binarios de prueba: despegue, vuelo y aterrizaje de lado) y anfitrión (test_boost) |
| Luces de freno, noche y faros | Ronda 2: aditivas en grupos G_FRENO / G_NOCHE / G_FARO; Flycast de noche (LASV): pilotos encendidos |
| Testigo de freno en la vista 1 | Datos (G_FRENO, pieza 13); no capturado encendido |
| Sombras (SVL1 y plana) y fantasma (GHO1) | Datos; la sombra se ve en carrera; el fantasma no se ha visto en una Contrarreloj |
| Matrícula BLOSTETIME | Flycast: legible en la cámara de persecución |
| Menú: logotipo "DELOREAN DMC-12", lista "DELOREAN", sin botón Y | Flycast |
| Salón: logotipo, fila de FERRARIS, filas de colores fuera | Flycast (página FERRARIS); la compra con una licencia sin el truco, no |
| Color fijo acero | Datos (KIT1 bandera 4 y MNU2 -3) |
| Ocupantes con animaciones de coche cerrado y sentados en meta | Datos (KT2 modelo 15, bandera 8); la meta no se ha corrido en esta revisión |
| Turbo boost con crucero por zonas | Flycast (registro "BOOST: crucero si/no") |
| Acelerón | No (no pedido): bandera 32 sin poner |
| Taxi, Firebird y demás Ferrari | Sus ficheros no cambian (ver DELOREAN_STATUS.md) |
