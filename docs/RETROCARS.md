# OutRun RetroCars (el Mod)

Producto de la rama `rev-1.0` (integracion en `mod-integra`). Es el port de OutRun 2006 Coast 2 Coast a Dreamcast con
coches anadidos: el taxi de Crazy Taxi en la ficha 7, el Pontiac Firebird (el coche fantastico) en la ficha 12, la del
550 Barchetta, y el DeLorean DMC-12 con el equipo de Regreso al futuro II en la ficha 10, la del 328 GTS
(`docs/DELOREAN.md`). La version Clasica (ramas `integra` / `rev-1.1`, "OUTRUN DC") no lleva nada de esto.

Los datos del juego no estan en el repositorio: el GDI se genera con `tools/mkgdi.py` a partir de los datos extraidos y
de los ficheros que regeneran las herramientas de abajo. Todo lo verificado lo esta en Flycast salvo que se diga otra
cosa; en consola real no se ha medido nada de lo que sigue.

## Pontiac Firebird (ficha 12)

Nombre en los menus: PONTIAC FIREBIRD. Siempre negro (el cambio de color esta desactivado). Matricula trasera KNIGHT con
BLOSTE en lugar del estado. Se compra en el Salon como el coche al que sustituye.

- **Modelo**: carroceria a escala 1,84 x 1,27 x 4,87 m, ruedas del 550, escaner rojo del morro animado (8 columnas, ida
  y vuelta en 0,9 s), pilotos traseros con lamas negras horizontales, cristales ahumados translucidos, habitaculo con
  asientos de respaldo alto, consola, salpicadero iluminado y volante de yugo; conductor y acompanante con las
  animaciones de coche cerrado (en la meta siguen sentados). Vista interior propia (vista 1).
- **Luces**: brillo de los emisores de los tuneles sobre la carroceria, faros, pilotos y freno como el resto de coches.
- **Musica**: tarjeta KNIGHT RIDER en la radio (no se elige sola).
- **Aceleron** (todos los modos, como el taxi): mantener el freno 1 segundo seguido y despues acelerar. Empuja hasta 400
  km/h de velocimetro en unos 3 s, lo mantiene hasta los 6 s y luego la punta baja poco a poco hasta la normal (301
  km/h). Al arrancar, chispas en las ruedas traseras. Un golpe lo corta.
- **Turbo boost** (solo en el modo OutRun):
  - la barra, encima del velocimetro, se llena derrapando (6 a 9 s de derrape acumulado segun lo abierto); no baja sola,
    se conserva entre etapas y tras un choque y empieza vacia en cada carrera;
  - llena, aparece "TURBO BOOST"; X salta (B en las disposiciones de mando que ya usan X). Con la barra sin llenar X
    sigue siendo la bocina. Si el rotulo sale atenuado, en ese punto no se puede saltar;
  - solo se salta si todo el vuelo cabe en una recta con calzada ancha, sin tunel, sin nada por encima (puentes,
    porticos, copas de arboles), sin bifurcacion ni meta: las zonas se precalculan en SALTO.DAT (22,9 % de la pista;
    casi nada en GHOS, CAPE, MAYA, AMAZ y FORE);
  - la cima deja los bajos del coche 0,80 m sobre el techo del vehiculo de trafico mas alto de la carrera (4,00 m con el
    autobus; 5,21 m en OUTRUN2SP, con el remolque del camion 43). Vuelo de 1,4 a 1,6 s;
  - la velocidad del despegue se conserva en el aire y al tocar; el gas y el freno no actuan en el aire y el coche sigue
    el eje de la carretera (el volante lo mueve poco, dentro de la calzada);
  - pasa limpio por encima del trafico; si salta tarde y lo alcanza por debajo del techo, golpe normal; si cae encima de
    un vehiculo, se apoya en su techo sin perder velocidad y baja al librarlo (2 s como mucho);
  - al tocar la calzada: chispas en las cuatro ruedas, golpe de camara, de suspension y sonido (Rev 2.15.23);
  - el aceleron deja de empujar al despegar: el vuelo lleva la velocidad de ese instante.

Detalle tecnico, medidas y lo no verificado: `docs/PARIDAD.md`, secciones "Pontiac Firebird", "Tarjeta KNIGHT RIDER",
"Turbo boost: el salto del Firebird" y "Turbo boost: el impacto del aterrizaje".

### Voces de KITT (Rev 2.15.38)

El disco de RetroCars que el usuario compilo el 2026-12-08 (17:36) llevaba frases de KITT en espanol en el Firebird;
su codigo nunca llego al repositorio (ninguna rama, commit ni stash) y la 2.15.37 salio sin ellas. Se rehizo desde su
1ST_READ.BIN (desensamblado, comparado funcion a funcion con el de 81c35d3, la revision de la que partia) y se probo
con el disco viejo y el nuevo en Flycast con el mismo recorrido (menu real, licencia nueva, ficha 12).

- **Las voces**: 18 muestras ADPCM de Yamaha a 12 kHz (volumen 0x3fff, 353 KB, 60,3 s), ids del original fuera de
  los del juego. Las 16 del claxon: 0x1a0 (1,90 s), 0x1a1 (2,28), 0x1a2 (3,68), 0x1a3 (3,76), 0x1a4 (3,40),
  0x1a5 (2,70), 0x1a6 (2,74), 0x1a7 (4,24), 0x1a8 (4,03), 0x1a9 (4,04), 0x1aa (3,74), 0x1ab (2,48), 0x1ac (4,03),
  0x1ad (5,22), 0x1ae (4,66) y 0x1b0 (2,87). Turbo boost: 0x1af (2,00 s). Aceleron: 0x1b1 (2,50 s). El "+15 %" de
  aquel disco no esta en el codigo (el volumen de las voces es el de siempre): va en las muestras, que llegan a fondo
  de escala; KITT.DAT las copia sin recodificar (las mismas que su VOCES.DAT, byte a byte).
- **Claxon (X)**: con el Firebird y sus voces, en carrera y en cualquier modo (el disco viejo solo en el modo OutRun),
  X recien pulsado dice una de las 16 al azar sin repetir hasta agotarlas (bolsa barajada; al rebarajar, la primera no
  es la ultima que sono) y la bocina no suena. Mientras KITT habla (lo que dura la frase y 30 cuadros mas) otra
  pulsacion no corta: se apunta y suena una al acabar (como mucho una pendiente).
- **Turbo boost**: al despegar, 0x1af en lugar del pitido de aceptar; con la barra llena y X donde no se puede saltar
  ("turbo bloqueado"), una frase del claxon en lugar del pitido de bloqueado; sin el pitido de la barra llena. Con la
  barra llena X sigue siendo el salto (bst.x_retiene) y no la bocina.
- **Aceleron** (freno 1 s y gas): al encenderse, 0x1b1.
  **Rev 2.15.43**: solo una vez por aceleron. Hasta la 2.15.42 la frase salia de "activo paso de 0 a 1"; en la cola
  del aceleron (estado 4 de comun/turbo_taxi.c, el segundo despues de la caida, con la velocidad a ras de la punta)
  `activo` va y viene cada 2-4 cuadros y la frase volvia a empezar unas 15 veces al terminar (en Flycast, con el
  registro de la sonda: "activo estado 4 t 50 ms ... inactivo estado 4 t 83 ms ..." y otra "VOCES: KITT aceleron
  0x1b1" con cada vuelta). Ahora sale cuando sube `turbo_taxi.disparos` (la secuencia freno y gas: una por aceleron);
  la cola, la guia y su retorno del control no dicen nada. El resto de reglas (bolsa del claxon, una pendiente, el
  turbo boost y el turbo bloqueado) y las frases no cambian. Sin coste en `.text` (mismo tamano).
- **Duck del motor**: mientras dura la espera de KITT, el motor y el derrape bajan a 0,35 (sfx_motor_duck).
- KITT va por el canal de la acompanante: la corta, y un comentario de ella le corta a el (como en el disco viejo).
- **Datos**: `KITT.DAT` (tools/kitt_voces.py, desde el VOCES.DAT de aquel disco o desde una carpeta de WAV con el id en
  el nombre); no va en el repositorio. Va aparte de VOCES.DAT para que llegue a todos los modos (C2C, INFARTO y los
  campeonatos cargan otros ficheros de voces) y para que el paso del sonido del compilador de Windows (que rehace
  VOCES.DAT desde la ISO) no lo borre. Se sube al AICA en trozos de 32 KB solo con el Firebird, despues del coche (y se
  suelta antes de las voces del modo): con otro coche el AICA queda como en la 2.15.37. Sin KITT.DAT, la bocina y los
  pitidos de siempre. `tools/kitt_voces.py --junta VOCES.DAT` hace en su lugar el VOCES.DAT de aquel disco.
- **Turbo boost, lo que la 2.15.37 tenia distinto** (comparado en Flycast con la misma prueba: carga de la barra sin
  derrape, X cada 0,7 s): aquel disco subia la cima un 10 % (4,40 m en vez de 4,00 con el autobus; vuelo 1,50 s en vez
  de 1,43; 109 m en vez de 107 a 165-170 km/h) y comprobaba la cima contra lo libre de SALTO.DAT con 0,10 m de
  holgura en vez de 0,30. Vuelve igual (solo el Firebird; el vuelo del DeLorean no cambia). La carga de la barra, el
  apoyo en el techo, el aterrizaje (velocidad conservada) y el aceleron no tenian diferencias.
- **Manejo del Firebird preparado** (modelo 28, ficha 27): aquel disco tambien llevaba, fuera del repositorio,
  agarre +10 %, rigidez de deriva +6 %, curva de derrape 12 y asistencia 0,6 ("FIREBIRD OR" en el registro). Vuelve
  igual. El Firebird de serie (modelo 13) no cambia.

## DeLorean DMC-12 (ficha 10)

Nombre en los menus: DELOREAN DMC-12 (DELOREAN en las listas, donde el nombre entero no se lee). Sustituye al 328 GTS
y hereda su fisica, motor, tacometro, caja de choque y camara (con el ojo de la vista interior propio, PARAM.DAT).
Acero fijo (sin cambio de color), matricula BLOSTETIME. Configuracion de Regreso al futuro II: Mr. Fusion, los dos
conductos traseros, ruedas que se pliegan en vuelo y habitaculo con los circuitos temporales en la vista interior.
Modelo de carrera 7972 vertices / 900 mallas, menu 10329 / 1000; 88 KB de texturas.

- **Turbo boost** (solo en el modo OutRun): el del Firebird, con un segundo de crucero a altura constante en la cima
  cuando la zona da para el vuelo entero; si no, el salto normal (nunca salta en menos sitios que el Firebird). Las
  ruedas se pliegan al subir y se despliegan al bajar; los testigos del salpicadero siguen la barra y el vuelo.
- Sin aceleron.

Detalle: `docs/DELOREAN.md` y los demas `docs/DELOREAN_*.md`.

## Ecto-1 (ficha 11)

Nombre en los menus: ECTO-1. Sustituye al 512 BB (modelo 3) y hereda su clase, prestaciones, fisica y sonido; blanco
fijo. La caza (Rev 2.15.32): con el claxon (X) se abre la puerta derecha, un rayo atrapa al coche de trafico mas cercano
por delante y el premio es un aceleron y 10 s de sirena y luces; la copiloto lleva el mono. Desde la Rev 2.15.34 el
aceleron va guiado (no se sale de la calzada, como el salto del Firebird) y llega a 354 km/h. Cadillac Miller-Meteor de 1959 del kit de impresion del usuario: aletas rojas, cromados,
banda blanca, equipo del techo con la escalera a la derecha, barras azules y rojas que destellan (KIT1, sin codigo
nuevo), emblema del usuario en las puertas y el porton, matricula BLOSTE-1, vista interior propia. Carrera 7941
vertices / 995 mallas, menu 10379 / 1095; 82 KB de texturas; RAM al arrancar 468K. Regenerar, medidas y lo no
verificado: `docs/ECTO1.md`.

## Regenerar los datos del Firebird

Desde `tools/`, con Python en modo aislado (`-I`) porque leen datos extraidos. `<stl>` es el modelo 3D de partida (no
esta en el repositorio), `<donante>` la carpeta de datos del Mod anterior al Firebird y `<datos>` la carpeta de datos
actual del Mod; cada orden escribe en una carpeta de salida distinta de la de entrada.

```
python3 -I conv_stl_coche.py <stl> <salida> --ficha 12 --donante <donante>
python3 -I menu_coche.py <donante>/MENU.DAT <salida> --ficha 12 --nombre "PONTIAC FIREBIRD" --color-fijo
python3 -I salon_coche.py <donante>/SALON.DAT <salida> --nombre "PONTIAC FIREBIRD" --sin-colores
python3 -I menu_tema.py <MENU.DAT de entrada> <salida> --cancion <mp3>      # (la ultima sobre MENU.DAT)
python3 -I salto_zonas.py <datos> <salida> --jobs 4 [--informe] [--png DIR]
```

`conv_stl_coche.py` pone por defecto las banderas del salto (16) y del aceleron (32) en el bloque KIT1 del coche;
`--sin-salto` y `--sin-aceleron` dan los ficheros anteriores byte a byte. La ficha 7 (el taxi) no se regenera nunca.

## DeLorean DMC-12 (ficha 10)

Del STL montado del usuario (3,3 millones de triangulos) a 7972 vertices / 900 mallas en carrera y 10329 / 1000 en el
menu, 88 KB de texturas. Ruedas animadas que se pliegan en el salto, luces, sombras, fantasma, matricula BLOSTETIME,
color fijo acero, ocupantes con animaciones de coche cerrado y sentados en meta, Salon y seleccion ("DELOREAN DMC-12").
Desde la 2.15.25: acero gris cepillado, luces de freno rojas (y testigo en el salpicadero), conducto y tiras cian,
interior sin manos (la 2.15.26 los llevaba; quitados en la 2.15.27), con montantes, marco del parabrisas, techo,
retrovisor y cristal translucido en la vista interior, suelo cerrado y pilotos siempre encendidos. Sin aceleron.

Hover Conversion (solo el DeLorean, bandera KIT_DELOREAN): la barra se carga con derrape y con rebufo; el rotulo es
"HOVER CONVERSION". Vuela hasta 20 s siguiendo la carretera (tambien en curvas) a la velocidad del despegue, dentro de la
calzada menos 2 m por lado, a la altura menor entre la cima del trafico y lo libre que da VUELO.DAT (perfil de altura
libre por etapa, 5292 B, `salto_zonas.py --vuelo`) menos el coche y 0,30 m, subiendo y bajando a 4 m/s como mucho. Las
ruedas se pliegan en horizontal en 0,7 s y se despliegan en la bajada. Aterriza 20 m antes de cada union y antes de la
meta (en las uniones hay objetos a 1-2 m sobre la calzada); el aterrizaje es el impacto de la 2.15.23. El Firebird no
cambia. Regenerar, medidas y lo no verificado: `docs/DELOREAN.md` y `docs/DELOREAN_STATUS.md`.

## Coches de RetroCars (tabla unica)

Desde la Rev 2.15.40 el jugador solo tiene los coches de RetroCars en todos los modos (OutRun, Coast 2 Coast con sus
misiones y campeonatos, INFARTO, contrarreloj, OUTRUN2SP y Salon): los Ferrari del jugador ya no van en el disco
(sus 22 `COCHEnn.DAT` / `COCHEnnL.DAT` y `COCHE15.DAT`, unos 11 MB). Los rivales de Coast 2 Coast (`RC00..29`) y el
trafico no cambian. La lista de coches esta en UNA tabla, `COCHES` de `tools/retrocars.py`:

| Coche | Ficha (`COCHEnn.DAT`) | Modelo (fisica) | Sitio en ELEGIR COCHE | Hueco de OUTRUN2SP | Desbloqueo |
|---|---|---|---|---|---|
| Pontiac Firebird | 12 | 13 | 0 / 15 | 2 | siempre |
| DeLorean DMC-12 | 10 | 11 | 1 / 16 | 1 | siempre |
| Ecto-1 | 11 | 3 | 2 / 17 | 3 | bit 7 de la licencia (el de su ficha de antes) |
| Taxi | 7 | 0 | 3 / 18 | 0 | se compra en el Salon (o ENTIRETY) |
| Vaina de carreras (Rev 2.15.45, docs/VAINA.md) | 9 | 5 | 4 / 19 | ninguno | siempre |

`python3 -I tools/retrocars.py <datos con el MENU.DAT de 15 coches> <datos de salida>` escribe:

- `MENU.DAT`: la pantalla ELEGIR COCHE (OutRun, C2C, INFARTO y contrarreloj usan la misma) con el carrusel
  compactado: un sitio por coche de la tabla, seguidos (los tramos `COCHEk` y `MUEVEk(k+1)` se rehacen, las fichas de
  prestaciones y los logotipos salen del sitio de origen de cada coche), la lista de abajo solo con sus nombres, una
  raya por coche en la fila de puntos y el escudo de la cabecera cambiado por uno propio de RetroCars (dibujado por la
  herramienta: escudo con banda de cuadros y las letras RC; sin logotipos de terceros). Las dos texturas de la pantalla
  (512x256 + 512x256) pasan a UNA de 512x256 con solo lo que se usa (-256 KB de VRAM en ELEGIR COCHE). En MNU2, el
  modelo, el desbloqueo y los colores van POR COCHE (de su sitio de origen; -1 = siempre abierto) y 0xFF en los sitios
  que sobran: `comun/menu.c` cuenta los coches por ahi (`n_coches`), sin numero fijo ni sitios siempre abiertos.
- `COCHES.DAT`: 0xFF en las fichas que no son de la tabla.
- `SPFE.DAT` (OUTRUN2SP): en FSP1 el modelo de cada hueco del frontal: el del coche de la tabla con ese hueco y 0xFF
  en los demas. Los huecos de la tabla van seguidos desde el 0 (`comprueba()` lo exige): `comun/fsp.c` deja mover el
  cursor solo hasta el ultimo hueco seguido con coche, y las tarjetas de la tira de los demas huecos no se dibujan
  (bit de visible a 0 en sus capas de las escenas del grupo COCHE, 0x17..0x1A y 0x41..0x44; las escenas no se
  recortan). Ningun hueco lleva voz de coche (las del frontal dicen el nombre de un Ferrari).
  Desde la 2.15.41 (`tools/retrocars_graf.py`) cada coche con `tarjeta` lleva sus graficos, redibujados en su sitio:
  la tarjeta pequena de la tira y la grande del elegido (el fondo azul de las tarjetas de los Ferrari sin nombre ni
  coche, el nombre corto con la fuente 14 del juego en naranja con borde marron y la foto del coche dibujada desde su
  `COCHEnn.DAT` con el visor de `tools/visor_coche_ord7.py`), el nombre grande de arriba y el rotulo de la derecha. El
  taxi (`tarjeta` False) conserva la suya. El atlas de las tarjetas (256x512 a 16 bits) pasa a 256x256 con solo las de
  los huecos con coche: -128 KB de VRAM en el frontal.
- `SALON.DAT`: en SAL1 el sitio de la seleccion de cada registro pasa al del carrusel compactado; COLORES: `k_modelo`
  a 0 en los registros de los Ferrari (`comun/menu.c` salta sus filas, como las del taxi); COCHES: `comun/menu.c`
  ensena solo los registros con `c_ficha` < 30 (los de la tabla). Sin restos: "FERRARIS" pasa a "COCHES" (fila de la
  pagina principal y titulo), "F50" de la variante OR del taxi a "TAXI" y su logotipo a CRAZY TAXI
  (`SALON_RESTOS`, por su rectangulo como `tools/salon_coche.py`); las imagenes de la pagina principal: COCHES con el
  DeLorean y el Firebird dibujados desde sus modelos, COLORES solo con las muestras de color (libro VQ nuevo, cada una
  tiene su textura).
- `TABLERO.DAT` (lista de records de la CONTRARRELOJ), `RANKSP.DAT` (rankings de OUTRUN2SP) y `RUTASP.DAT` (mapa de la
  ruta de OUTRUN2SP): el rotulo o las vistas del coche de cada modelo de la tabla, redibujados en cuadros de los
  Ferrari (el mas ancho para el nombre mas largo) y las tablas por modelo (`d30` de LST1; bloque nuevo `ICO1` de 16
  bytes detras de NOM1, que lee `demo/nombre.c` para los modelos 0..15; filas de RSP1 y TA50) apuntando a ellos. Un
  record guardado con un Ferrari (modelos que no son de la tabla) sale con el rotulo FERRARI; en RUTASP los Ferrari
  cuyo dibujo se ha tomado pasan al coche de siempre (0x340017 / 0x340009).
- `MENU.DAT`: ademas de ELEGIR COCHE, el escudo de Ferrari de las demas cabeceras (CABECERA_MENU, _MODO, _MUSICA,
  _LICENCI, _RANKING, _MULTI y _OPCIONE) pasa al escudo propio, en su sitio.

El coche de la presentacion (arranque, atraccion y respaldo si falla la carga) es el Firebird: `FICHA_INI` de
`demo/main.c` (= `FICHA_PRESENTACION` de la tabla; si no esta en `COCHES.DAT`, la primera ficha con coche).

### Anadir un coche nuevo

1. Su `COCHEnn.DAT` / `COCHEnnL.DAT` en una ficha libre (0..14) de los datos.
2. Una linea en `COCHES` de `tools/retrocars.py`: ficha, modelo (la columna de fisica que usa), nombre, nombre corto
   de la lista, banderas del kit (informativas), color fijo, desbloqueo (-1 siempre, `None` el de su sitio de origen,
   o un bit de la licencia), `origen` (el sitio del carrusel original cuya ficha de prestaciones lleva: el del Ferrari
   cuya fisica hereda), `logo` (`None`: el del sitio de origen; un texto: se dibuja), `sp` (hueco 0..9 de OUTRUN2SP o
   `None`; los huecos de la tabla, seguidos desde el 0) y `tarjeta` (False si el hueco ya lleva la suya; si no, la
   herramienta dibuja tarjeta, nombre y rotulo con la foto de su `COCHEnn.DAT`). Los rotulos de records y el coche del
   mapa de la ruta salen solos de `nombre`, `modelo` y `ficha` (hasta 4 coches de RetroCars en RUTASP: los cuadros de
   los Ferrari que se pueden tomar; mas, y la herramienta para con un error).
3. `tools/retrocars.py` sobre los datos de la 2.15.39 (MENU.DAT de 15 coches; SPFE, SALON, TABLERO, RANKSP y RUTASP sin
   tocar: la herramienta no acepta los ya cambiados) y la carpeta de datos nueva con los `COCHEnn.DAT` (de ahi salen
   las fotos). Sin tocar el codigo.

### Pendiente (no hecho en la 2.15.41)

- OUTRUN2SP: los sprites de los huecos sin coche (nombres y rotulos de los Ferrari) siguen en sus atlas VQ, que
  comparten con lo que se ve (unos 190 KB de texeles a 16 bits); solo la textura 14 (10 KB) es entera de un Ferrari.
  Las 4 tarjetas quedan a la izquierda de la tira (sus sitios del original); centrarlas pide mover las claves de las
  capas. Los colores de cada hueco (Y sostenido) son los del Ferrari de ese hueco.
- RUTASP: las vistas del coche en el mapa estan comprobadas en los datos (dibujadas fuera del juego), no en Flycast:
  la carrera de prueba acabo antes de que el mapa ensenara el coche.
- Salon: el coche 3D de la pagina de COCHES y los demas graficos del salon no cambian; los Ferrari ocultos siguen en
  SALON.DAT (sus texturas las comparten las filas que se ven: no hay ninguna que sea solo de ellos).
- El nombre corto de las tarjetas pequenas de OUTRUN2SP es pequeno (la tarjeta siguiente tapa la mitad derecha).

## Pantalla de inicio

Rev 2.15.43 (pedido del usuario: "modifiques tambien la pantalla de inicio ... para la version RetroCars, manteniendo
su animacion"): el logotipo "OutRun2006 / Coast 2 Coast" pasa a "OutRun2026 / RetroCars" (cromado, con una raya fina
encima), el diseno del usuario. La animacion, el cielo y la banda azul son los de siempre.

La pantalla de inicio son dos cosas, y cambian las dos:

- **La pelicula del titulo, `MVTS.VQV`** (la que sale al encender y, por inactividad, antes de la de atraccion;
  `comun/video.c`): 442 cuadros de 256x256 en VQ a 25 cuadros/s. El logotipo entra con estelas (copias a varias escalas
  que se juntan, la fila de arriba y la de abajo por separado), sube mientras entra la banda con el cielo que se mueve y
  al final se funde. Es lo que ensena la captura "actual" del usuario.
- **El logotipo quieto, textura del grupo `TITULO_LOGO` de `MENU.DAT`** (el titulo con START parpadeante, encima del
  blanco de `TITULO_FONDO`, y la pantalla de carga de `demo/pcarga.c`): 397x198 en una textura de 512x256 VQ ARGB1555,
  opaca, en (123, 97).

Los hace `tools/titulo_retrocars.py <imagen del usuario> <datos de entrada> <datos de salida>` (o
`tools/retrocars.py ... --titulo <imagen>`, que lo llama al final). La imagen es del usuario (una captura de la pantalla
entera con su logotipo, a cualquier tamano 4:3) y, como su logotipo de las vallas, va solo a los datos del disco: se
pasa como parametro y **no entra en el repositorio**. Como lo hace:

- Registra la imagen sobre la pantalla de 640x480 por la parte que no cambia ("OutRun" y las palmeras).
- Fila de arriba: la original (nitida; la imagen del usuario es una captura reescalada y suavizada) con, en cada hueco
  de "2006", la cifra original que mejor casa con la de la imagen (asi "2026" lleva el "2" original en el tercer
  hueco). Fila de abajo: la de la imagen, reducida con filtro de area, el blanco de alrededor a blanco puro (sin
  recuadro ni halos sobre el fondo blanco) y algo de nitidez.
- Pelicula: cada cuadro se explica como suma de copias del logotipo original (escala x / y, desplazamiento y peso de
  cada fila; las de la entrada buscadas con FFT y afinadas, las del logotipo quieto directas; el fondo, blanco o el gris
  del fundido, medido en las filas de arriba) y con las mismas copias del logotipo nuevo se rehace solo la zona donde
  los dos difieren (la tercera cifra y la fila de abajo); lo que el modelo no explica (el cielo) se queda. Los grupos de
  cuadros que cambian se recodifican con un libro nuevo (`conv_video.codifica_trozo`); el audio, los demas grupos y el
  tamano del fichero quedan igual. Mismos cuadros y tiempos: la animacion no cambia.

Ni codigo ni VRAM: misma textura y mismo tamano (`MENU.DAT` igual de largo, `MVTS.VQV` igual de largo). La clasica no
cambia (no lleva esta herramienta).

Windows (`OR_RetroCars`, `windows/outrun_taxi.py`): `MENU.DAT` ya era propio del Mod; `MVTS.VQV` entra en
`MOD_PROPIOS` (la de la ISO lleva el logotipo de siempre): los dos se quedan los del disco de RetroCars de la 2.15.43.
Con un disco de antes de la 2.15.40 (`tabla_coches` rehace `MENU.DAT` con `tools/retrocars.py` sin la imagen del
usuario, que no viaja) queda el logotipo de siempre.

Lo que no es igual: en los cuadros de la entrada (las estelas, ~2 s) el modelo de copias no explica todo el original
(queda algo de lo que no es una copia escalada del logotipo); alli la fila de abajo y la tercera cifra son las del
modelo, algo mas limpias que el resto. El icono de la VMU (`tools/conv_vmu.py`) sigue con el logotipo de siempre.

## Revisiones

| Revision | Cambios |
|---|---|
| 2.15.20 | Firebird: cristales ahumados, pilotos de lamas, interior y vista interior nuevos; anillo de musica de 992 KB (RAM libre al arrancar 487K) |
| 2.15.21 | Firebird: ocupantes adelantados (el respaldo los tapa) con animaciones de coche cerrado e interior mas realista (479K) |
| 2.15.22 | Firebird: turbo boost (barra, salto, SALTO.DAT), apoyo en el techo del trafico y aceleron del taxi (469K) |
| 2.15.23 | Firebird: impacto del aterrizaje del salto (chispas, camara, suspension, sonido) |
| 2.15.24 | DeLorean DMC-12 de Regreso al futuro II en la ficha 10 (328 GTS), con turbo boost y crucero |
| 2.15.25 | DeLorean: carroceria y luces segun fotos, interior (brazos, suelo, pilotos), Hover Conversion de 20 s con VUELO.DAT (464K) |
| 2.15.26 | DeLorean: brazos y manos del piloto del juego en la vista interior (ojo 41 cm atras), testigo de freno visible (456K) |
| 2.15.27 | DeLorean, vista interior: sin manos, ojo mas cerca del salpicadero, montantes, marco del parabrisas, techo y cristal (464K) |
| 2.15.28 | DeLorean: exterior (puertas enrasadas, sin astillas), acero mas metalico, pilotos de freno por celdas, vuelo pilotable con derrapes y despegue en curva, efectos de ruedas y turbinas, sonidos propios (DLSFX.DAT) y cancion en el selector (tarjeta 16) (463K) |
| 2.15.29 | DeLorean rehecho: chapa de planos limpia sin huecos, gris metalizado de los Ferrari (0x676D73) con reflejo difuminado, faros a la vista, freno por celdas independientes, interior visible desde fuera (asientos, consola, condensador), llamas de las turbinas y cabina de la vista interior cerrada con el ojo mas cerca de la luna (463K) |
| 2.15.30 | DeLorean: vuelo fuera de la calzada sin frenar (VUELO.DAT con dos perfiles), plata del 365 GTS/4 Daytona (0xEBEBEB) con su reflejo nitido; rotulo PORT BY ARKRETRO en el titulo (453K) |
| 2.15.31 | Pausa: las luces animadas de KIT1 y el zumbido del vuelo se paran; DeLorean: brazos de las ruedas plegadas, capo mas oscuro con nervios y tapa, cajas de las aletas, faros frios; VUELO.DAT se lee con la primera carrera del DeLorean (468K) |
| 2.15.32 | Ecto-1 en la ficha 11 (512 BB): Cadillac de 1959 del kit del usuario, luces del techo, emblema y matricula BLOSTE-1; la caza con el claxon (puerta, rayo, coche cazado, aceleron y 10 s de sirena), copiloto con el mono, sonido del rayo y de la sirena (ECSFX.DAT) y tarjeta GHOSTBUSTERS (REMIX) (MUS76 / MUS77) |
| 2.15.33 | Ecto-1: selector de musica arreglado (VRAM reservada antes de leer, textos de las tarjetas 15-17 en VQ, 115K de margen; las tres listas y la tarjeta GHOSTBUSTERS (REMIX) se ven), luces dentro de las lentes y barras del techo como luz, chasis cosido con normales continuas y capo en rejilla, la caza con el asiento del copiloto fuera y la copiloto (puerta, asiento, rayo, asiento, puerta, aceleron) y objetivo en el marco de la carretera hasta 480 m (457K) |
| 2.15.34 | Ecto-1: el equipo del techo claro (aluminio, sin los zocalos negros que se veian como una mancha detras de las barras) y el aceleron de la caza guiado en el suelo como el salto del Firebird (rumbo a la carretera, pasillo de la calzada recalculado por delante, volante de lado a 4 m/s, sin derrape ni muros), hasta la punta + 18 % (354 km/h) (457K) |
| 2.15.35 | Código: dbglog fuera de línea y 89 líneas de diagnóstico fuera del binario de entrega (DIAGLOG), -Os en cargas: .text 10,7 KB más corto, .init un bloque de 8 KB más abajo y 2,8 KB de margen. Ecto-1: el equipo del techo sin negro (baca gris, aluminio, rojo y amarillo vivos), baliza trasera blanca con franjas rojas, mangueras azules corrugadas y la cara de arriba de las aletas delanteras en rejilla (470K) |
| 2.15.36 | Ecto-1: la caza abre la puerta de atrás derecha (bisagra en su canto de detrás) y el asiento con la copiloto sale por ese hueco; vista 1 de capó (sin habitáculo); cuatro antiniebla ámbar en el paragolpes; frente del capó y ceja de los faros re-mallados sin esquirlas; nada flotante en el techo (sirena sobre la baliza, baliza con zócalo, depósito con cuna, bases de los focos) y prueba automática de piezas sueltas (tools/ecto1_flotantes.py) (470K) |
| 2.15.37 | Ecto-1: la puerta de atrás derecha es corredera (sale 24,5 cm y se desliza 1,22 m hacia atrás por fuera, sin bisagra; brazo y carril abajo, prueba de que no atraviesa la aleta, la escalera ni la manguera en todo el recorrido); la copiloto va delante y solo pasa atrás, por dentro, en la caza; asiento negro con volumen y un arma genérica simplificada (varita con empuñadura, manguera y caja) de cuya punta nace el rayo. Edificios de cerca (tools/edificios.py, también en la clásica y en el compilador de Windows): fuera la caja de lejos que el original solo dibuja de lejos y tapaba las torres de PALM, y UV en los cristales (476K) |
| 2.15.38 | Firebird: vuelven las voces de KITT del disco del 2026-12-08 (KITT.DAT aparte, solo con el Firebird): frase al azar sin repetir con el claxon en todos los modos, frase al despegar el turbo boost y al encender el aceleron, frase en lugar del pitido cuando el turbo esta bloqueado, motor y derrape a 0,35 mientras habla; el salto de aquel disco (cima +10 %) y el manejo del Firebird preparado. Tamaño para GDEMU: el disco se pasaba del GD-ROM en 37 458 KB (el 1ST_READ.BIN quedaba más allá del final y GDEMU no arrancaba; Flycast sí); ahora las 11 uniones del campeonato de Holly van dentro de UNIONES.PAK (-14 780 KB) y las canciones propias del Mod (ALL I WANT, KNIGHT RIDER, la del DeLorean y GHOSTBUSTERS, con sus avances) suenan a 22 050 Hz (-33 225 KB): 10 548 KB libres. La música del juego original no cambia. Si un disco no cabe, el compilador para con un error que dice cuánto sobra, también el de Windows, que además hace los dos recortes sobre tu disco (475K) |
| 2.15.39 | Credito del port: vuelve la comprobacion del rotulo PORT BY ARKRETRO (la del disco del 2026-12-08, mas robusta): texto con mascara y huella, el codigo que lo dibuja sellado al enlazar (tools/sella_credito.py), comprobado al arrancar, en el titulo y al empezar cada carrera; si no cuadra, pantalla fija "Copia modificada: falta el credito PORT BY ARKRETRO" y el juego se detiene, sin tocar la VMU (docs/DREAMCAST.md, "Credito del port"). Para el .text: -Os en traf_colores y 12 lineas informativas de dbglog a DIAGLOG (476K) |
| 2.15.40 | Sin los Ferrari del jugador en todos los modos: solo los coches de RetroCars (Firebird, DeLorean, Ecto-1 y taxi), en una tabla unica (`tools/retrocars.py`, seccion "Coches de RetroCars (tabla unica)"). ELEGIR COCHE con un sitio por coche (carrusel compactado, lista y puntos solo con ellos, desbloqueo y colores por coche; el Firebird y el DeLorean abiertos con una licencia nueva) y escudo propio de RetroCars en la cabecera; sus dos texturas en una (-256 KB de VRAM). El Firebird es el coche del arranque, de la atraccion (sin las voces de KITT alli) y de respaldo. OUTRUN2SP: los huecos sin coche de RetroCars no se pueden elegir y ningun coche lleva voz. Salon: los registros de los coches de RetroCars al sitio nuevo. Fuera del disco los 22 COCHE Ferrari y COCHE15 (GD-ROM: 22 270 KB libres); el compilador de Windows los quita tambien de tu disco (591K) |
| 2.15.41 | OUTRUN2SP con solo los 4 coches de RetroCars: el cursor llega hasta el ultimo hueco con coche y las tarjetas de los demas huecos no se dibujan; el Ecto-1 pasa al hueco 3; tarjetas, nombres y rotulos propios (fuente del juego y foto dibujada desde el modelo de cada coche, `tools/retrocars_graf.py`) y el atlas de tarjetas a la mitad (-128 KB de VRAM en el frontal). Salon sin filas Ferrari (COCHES: los 8 registros de RetroCars; COLORES: los del taxi), sin "FERRARIS" ni "F50" y con imagenes propias en la pagina principal. Records: rotulos de los coches de RetroCars en la lista de la CONTRARRELOJ y en los rankings de OUTRUN2SP (tambien los modelos 10..15: bloque ICO1) y FERRARI para los records de antes; el coche del mapa de la ruta. Escudo propio en todas las cabeceras del menu (592K) |
| 2.15.42 | Acelerones del taxi (tambien el de serie), del Firebird y del Ecto-1 con la misma guia (la del Ecto-1, `comun/ecto.c`): mientras empuja y cae (10 s) se puede girar pero el coche no sale del pasillo de la calzada (tope duro, sin rebote; el pasillo se adelanta a los estrechamientos y por delante busca la franja del centro), la guia lo aparta hacia el hueco libre del trafico y, si no lo hay, lo atraviesa sin choque; el control vuelve en 0,75 s. DeLorean: en el aire el motor y el derrape a volumen 0 (en 0,1 s; solo suenan los efectos del vuelo) y al tocar el suelo vuelven en 0,2 s. Duraciones, velocidades y disparos sin cambios. `.init` sigue en 0x8c0d8000 (592K) |
| 2.15.43 | Firebird: la frase de KITT del aceleron suena una vez al encenderse y nada al terminar (antes se repetia en la cola del aceleron: seccion "Voces de KITT"). Carroceria y habitaculo sin piezas sueltas (`tools/coche_revisa.py`, las comprobaciones del Ecto-1 generalizadas; `tools/pruebas/test_coche_revisa.py`): retrovisor interior con su brazo hasta el techo, palanca unida a su pomo, matricula a 4 mm del parachoques (1 cm antes), fuera las tiras de los bajos que el colapso dejaba flotando (`conv_stl_coche.sueltos`) y las cuchillas de la decimacion volteadas (`stl_malla.voltea_cuchillas`: de 171 a 50 en carrera y de 125 a 29 en el ligero). Carrera 9985 vertices / 1066 mallas, ligero 7940 / 937. `--sin-limpieza`: la carroceria y la matricula de la 2.15.42 (el retrovisor y la palanca siguen arreglados) |
| 2.15.44 | Firebird: el salto del turbo boost un 30 % sobre la cima (5,21 m con el autobus en vez de 4,40; vuelo 1,63 s en vez de 1,50), recortado a lo libre de SALTO.DAT; en Flycast con el autobus al 22 % del vuelo la 2.15.43 chocaba (golpe a 3,44 m) y la 2.15.44 lo salta (593K) |
| 2.15.45 | Vaina de carreras en la ficha 9 (quinta tarjeta de ELEGIR COCHE, siempre abierta; docs/VAINA.md): la de serie «VAINA RC», original (`tools/vaina_serie.py`), o la del disco de Star Wars Episode I Racer del propio usuario, convertida en su PC (`tools/conv_vaina.py`; en el repositorio y el paquete solo el conversor; `--racer` en el compilador de Windows). Fisica hibrida: la de OutRun con mas agarre, punta 330 km/h, pared blanda en el borde de la calzada (0 salidas con giros de hasta 3 s), fuera del asfalto al 60 %, turbo de 20 s guiado (X, barra que se carga con el tiempo, al trazar bien y con el rebufo), cabina colgada de los cables que se va hacia fuera en las curvas y vuelve con un vaiven (pendulo de dos grados de libertad, solo visual), cables dibujados en su sitio, camara mas alta y atras y velocimetro propio. Sin copiloto ni sus voces; VAINA.DAT preparado para voces del usuario. `tools/retrocars.py` anade coches a un MENU.DAT ya compactado. `.init` en 0x8c0da000 (un salto de 8 KB) |
| 2.15.46 | La vaina (docs/VAINA.md): los propulsores enderezan (`endereza` en or2_paso: al soltar o contravolantear la deriva y la guinada sobrante se apagan; medido cuadro a cuadro en Flycast con `tools/prueba/vaina_deriva.sh`: enderezado de 0,33-1,15 s con hasta 21 grados de sobrepaso y 2 vaivenes a 0,15-0,20 s sin sobrepaso ni eses; 0 salidas); el derrape de OutRun sale con freno + volante tambien con el gas a fondo (antes no salia), con tope de 30 grados y recuperacion en 0,28-0,45 s; camara de persecucion mas cerca (1,8 m arriba y 3,8 atras, antes 2,7 y 6,5); arco de energia entre los motores con el rayo de la caza del Ecto-1 (`rayo_dibuja` comun, colores propios azul y violeta, mas vivo en el turbo; 0 de VRAM, 108 vertices); sonido propio con un audio del usuario (VSFX.DAT de `tools/vaina_sonido.py`, solo en los datos de su disco; `--vaina-audio` en el compilador de Windows): arranque, motor en bucle que sube de tono y volumen con la velocidad, el gas y el turbo, aceleracion y frenada, sin el motor de OutRun. `.text` otra vez bajo el salto de 8 KB (`.init` en 0x8c0da000): noinline en las matrices (m_tras / m_rot / m_por) y otros, FRIO en cargas, DIAGLOG en registros que no lee ningun guion |
| 2.15.47 | La vaina (docs/VAINA.md, seccion 2.15.47): el arco sin el recuadro gris (la cinta plana del resplandor de `rayo_dibuja`, apagada en la vaina; la caza del Ecto-1 igual) y con el zigzag al doble, naciendo dentro de la cara real de cada motor; la geometria real de cada vaina (`vaina_geo`: arco, anclajes de los cables, boca de la tobera, planta) en vez de las medidas fijas; cables a sus anclajes reales, mas gruesos y oscuros (en la del disco quedaban sueltos); sombra propia (prismas cerrados bajo motores y cabina que siguen sus matrices, en vez de los bloques SVL1 extruidos por el sol); fuego aditivo sin bordes en las toberas que crece con el gas, la velocidad y el turbo; frenos aerodinamicos animados (piezas 6/7: cerrados al acelerar, abiertos al frenar, el del lado del giro), con un freno propio por motor en la de serie (la del disco, pendiente: sin el disco no se pueden separar sus flaps); camara a 1,4 m arriba y 3,0 m atras (antes 1,8 / 3,8). `sscanf` / `siscanf` propios y vacios (solo los pedian fs_pty y tzset_r): -29 KB de .text, `.init` en 0x8c0d4000 |
| 2.15.48 | La vaina (docs/VAINA.md, seccion 2.15.48): flaps de la del disco separados de su propia geometria (tres placas por motor alrededor de la toma, bisagra detras: piezas 6 / 7 y las de ruedas 8-11, con phi y sentido en ANI1; `vaina_matrices` las abre hacia fuera, 60 grados); la del disco a 0,88 de su tamano (antes 0,68: motores de 4,82 m, 9,3 x 3,1 m) con la camara, la geometria real y la pared blanda por la escala (`vaina_escala`); sonido: el motor y el derrape de OutRun callados desde el primer cuadro (`sfx_vuela` = 2: antes sonaban 0,1 s en la salida), VSFX sin pitidos (picos estrechos filtrados en `tools/vaina_sonido.py`, bucle nuevo de 3 s, tono como mucho x 1,45 y filtrado, acelerar y frenar una vez por accion); sin humo, marcas ni tierra de ruedas con la vaina (tambien en la escena de la salida); camara de la salida (el guion x 1,6 x escala, sin meterse en los motores, y el desplazamiento entrando suave); la del disco con el rotulo «VAINA» (`retrocars.py --vaina-disco`), ficha de prestaciones propia (7 / 10 / 6) y su rotulo en los records (TABLERO). Pruebas nuevas: vaina_salida, vaina_flaps, vaina_pasada y vaina_etapa; vaina_deriva.py y vaina_mide.py ignoran las lineas cortadas |
| 2.15.49 | La vaina (docs/VAINA.md, seccion 2.15.49): flaps a 35 grados; la cabina mas cerca de los propulsores (el hueco toberas-morro x 0,7, solo recolocada en su matriz: cables, sombra y pendulo la siguen); la camara un 30 % mas cerca (y mirando un poco mas abajo); el balanceo de la cabina un 40 % menos (13,2 grados de tope); sin el derrape de la salida (eran los efectos del guion de la escena de salida, `salida_mudo`) y las sueltas de VSFX solo desde 0,5 s tras el ¡Ya! y a mas de 30 km/h; la camara del reves: sin la camara del guion de la salida con la vaina y el punto al que mira siempre 4 m por delante del ojo. Registro del AICA con muestras sueltas, bucles y voces; pruebas vaina_otro.sh y VISTA= / CUENTA_FRENO= en vaina_salida.sh |
| 2.15.50 | La vaina (docs/VAINA.md, seccion 2.15.50): se conduce exactamente como el Ferrari de su modelo (5): fuera `vaina_entrada` (agarre, derrape propio, enderezado, deriva maxima, punta de 330) y `vaina_pared_paso` (pared blanda, freno fuera del asfalto); su turbo de 20 s desactivado (`VAINA_TURBO` 0, el codigo se queda). Solo visual: cabina colgada, flaps, fuego, arco, cables, sombra y VSFX. Camara exterior 2,5 m detras de la cola de la cabina y 2,2 m de alto; primera persona en el hueco entre motores y cabina. Comparada con la referencia `-DPRUEBA_VAINA_FERRARI` (`vaina_compara.py`, lineas VNC). .text -1,8 KB |
| 2.15.51 | La vaina (docs/VAINA.md, seccion 2.15.51), todo con interruptor: sin la correccion por la carretera de la capa arcade (`sin_curvatura`, `VAINA_SIN_CURVATURA`) y el pendulo con el rumbo del coche (`VAINA_PEND_PSI`); flaps al girar x 0,35 (`VAINA_FLAP_GIRO`); cables, arco y fuego con la matriz entera del coche y en ELEGIR COCHE (`VAINA_CABLE_MATRIZ`, `VAINA_CABLES_MENU`); fuego en capas (`VAINA_FUEGO2`); motor por capas del audio del usuario (`VSF_CAPAS`, `vaina_sonido.py --capas`); emblema original ArkRetro en la tarjeta (`tools/vaina_emblema.py`, `retrocars.py --emblema`). La musica del usuario como tema 33: pendiente (la lista 2 esta llena) |
| 2.15.52 | El logo del usuario en la tarjeta de la vaina (`retrocars.py --emblema <png>`, Windows `--logo`; el emblema procedural de respaldo) y la seccion RETROCARS del selector de musica (`MUSICA_RETROCARS`): una cuarta lista con ALL I WANT, KNIGHT RIDER, POWER OF LOVE, GHOSTBUSTERS y la cancion del usuario NEON COAST OVERDRIVE (tema 33, `menu_tema.py --sitio 17`, Windows `--musica-rc`); los temas conservan su numero; R en ciclo por las cuatro y L hacia atras. .text con ~1,2 KB libres (noinline en helpers repetidos) |
| 2.15.53 | Cables y arco de la vaina donde se dibuje entera (`VAINA_CABLES_ESCAPARATE`); las cuatro tarjetas movidas a RETROCARS con su rotulo (`menu_tema.py --sitio 17`, `ROTULO_MOVIDAS`); revision de los cinco coches de RetroCars en ELEGIR COCHE, OUTRUN (con cambio de etapa) y C2C (`tools/prueba/coche_revision.sh`) |
| 2.15.54 | Seccion RETROCARS con carrusel y radio propios (`MUSICA_L3` / `MUSICA_T3`, `MUSICA_RC_L3`): solo sus 5 temas, da la vuelta y el aleatorio solo los sortea; derrape de la vaina con d4a solo dentro del derrape (`VAINA_SIN_CURVATURA 3`, `tools/prueba/vaina_derrape.py`); el cuadro naranja del propulsor (mallas 42/43 del disco opacas) a la lista translucida (`conv_vaina.py --fuego-disco`) |
| (rama feature/retrocars-delorean) | DeLorean DMC-12 en la ficha 10 (328 GTS), turbo boost con crucero (469K) |

Requisitos de cada revision: RAM libre al arrancar >= 450K, "VOZ: VOCES.DAT, 35 muestras" y ningun "Out of memory" en el
registro de arranque.
| 2.15.55 | Vaina: hueco cabina-propulsores x 0,85 (`VAINA_HUECO_85`), derrape propio con toque de freno y gas a fondo, angulo con el volante y salida limpia (`VAINA_DERRAPE` 7, `vaina_derrape.sh`), +10 % de empuje (`VAINA_ACEL`); rotulos RETROCARS legibles con las letras del original en verde oscuro (`menu_tema.py --rotulo-rc`); los otros 4 coches sin cambios (`coche_revision.sh`) |
| 2.15.56 | El estado del derrape de la vaina en el coche (`VAINA_DERRAPE_RESET`, `or2_coche_t.dv`): a cero en cada salida, reinicio y cambio de coche; en el cambio de etapa, solo lo pendiente (`or2_derrape_reinicia`); prueba `tools/prueba/vaina_reinicio.sh` |
| 2.15.57 | La vaina conduce y derrapa como el DeLorean (`VAINA_FISICA_DELOREAN`): su columna de fisica y sin los ajustes propios; `VAINA_DERRAPE 0` y `VAINA_ACEL 1,0` por defecto (el 7 y el 1,10 siguen detras de sus interruptores) |
| 2.15.58 | Turbo volador de la vaina (`VAINA_TURBO_VUELO`: el vuelo del DeLorean, 10 s, solo en OUTRUN) y su claxon (`VSILB.DAT`, `tools/vaina_silbidos.py`: cortes de un audio del usuario o sintetizados; `--vaina-silbidos` en el programa de Windows) |
| 2.15.59 | Taxi de OUTRUN2SP con el capo a la izquierda (`SP_TAXI_GIRO`); vuelo de la vaina sin sonidos del DeLorean, con sus capas (`VAINA_VUELO_SONIDO`); barra del vuelo en el borde del velocimetro (`VAINA_VELO_VUELO`); motor de la vaina +5 dB (`VSF_NIVEL`, `tools/vaina_niveles.py`); hueco x0,85 otra vez (`VAINA_HUECO_72`) |
| 2.15.60 | El claxon de la vaina silba en cada X (`VAINA_SILBIDO_SIEMPRE`, `tools/prueba/vaina_claxon.sh`); tarjeta del taxi en OUTRUN2SP volteada (`tools/sp_tarjetas.py`); despegue de la vaina con los audios del usuario (`VAINA_DESPEGUE_SFX`, `tools/vaina_despegue.py`) |
| 2.15.61 | La vaina en OUTRUN2SP (`SP_VAINA`) y las cinco tarjetas con la misma plantilla desde el SPFE.DAT original (`tools/sp_tarjetas.py --desde-original`, programa de Windows `--spfe-original`); el disco sigue con 4 hasta que el usuario lo monte con su original |
| 2.15.62 | BLOSTE-A, el coche del usuario, en la ficha 13 (docs/BLOSTE-A.md): `tools/conv_bloste.py`, fisica del DeLorean, motor V8 sintetizado (`tools/v8_sintetico.py`), velocimetro rojo y negro con la barra de derrape y MODO ARIETE (`BLOSTE_ARIETE`), `retrocars.py --bloste-a`; `printf` propio sobre `vsnprintf` (-12 KB de .text, `.init` en 0x8c0d2000); tambien en OUTRUN2SP, sexta tarjeta (`SP_BLOSTE`, `sp_tarjetas.py --bloste-a`) |
| 2.15.63 | Acelerar antes del GO (`SALIDA_GAS`, docs/START_BURNOUT.md), sin que los turbos vean los pedales de la cuenta atras; la ficha pequena del coche elegido en OUTRUN2SP, con el nombre de cada uno en vez del Ferrari de su hueco (`retrocars_graf.fichas_resumen`; `sp_tarjetas.py --fichas --bloste-a` sobre un SPFE.DAT ya hecho) |
| 2.15.64 | La furgoneta pasa a llamarse BlosTeam-A en todas partes (`retrocars.NOMBRE_BLOSTE`; tambien en la matricula) y sus luces de freno se encienden, sobre las lentes rojas de atras (`conv_bloste.pon_freno`); COASTAL DRIVE-A, la sexta cancion de la seccion RETROCARS (`menu_tema.py --sitio 18`: tema 34, MUS80 / MUS81, marca 'RC34') |
| 2.15.65 | COASTAL DRIVE-A con la melodia corregida por el usuario (MUS80, 174,5 s, y su avance MUS81); solo cambian esos dos ficheros, el programa de la Dreamcast es el de la 2.15.64 |
| 2.15.66 | El MODO ARIETE de BlosTeam-A (docs/BLOSTE-A.md): la barra carga derrapando y con el rebufo y no baja; llena, lo enciende el boton del claxon: 20 s con el turbo semiguiado (`ARIETE_T`, `ARIETE_LATERAL`), el halo rojizo del morro (`ariete_halo`) y su sonido de turbo en vez del claxon (BARIE.DAT, `v8_sintetico.py`; el programa de Windows lo hace) |
| 2.15.67 | BlosTeam-A por dentro (docs/BLOSTE-A.md, `tools/bloste_cabina.py`): salpicadero con velocimetro que marca, volante que gira, asientos y el piloto y la copiloto sentados; la vista interior ensena solo la franja de abajo. El golpe del MODO ARIETE es una explosion corta, en su canal |
| 2.15.68 | Lo de la clasica 3.9.23 y 3.9.24 (docs/PARIDAD.md): el Salon, con su cabecera y su franja de abajo (`spr_hay`, `sa_repone`), y olas en el agua lisa de las zonas (`agua_textura`, 8 KB de VRAM). Solo cambia el programa de la Dreamcast; los datos son los de la 2.15.67 |
| 2.15.69 | Blost-movil, el septimo coche (docs/BLOST-MOVIL.md), en la ficha 14: `tools/conv_movil.py`, interior propio (`tools/movil_cabina.py`), sonidos sintetizados (`tools/movil_sonido.py`), turbo de 20 s a 400 km/h con la barra del derrape, guiado, y fuego en la tobera; `retrocars.py --blost-movil`, `sp_tarjetas.py --blost-movil` |
| 2.15.70 | Blost-movil: cabina nueva sobre las fotos del usuario (`tools/movil_cabina.py`, atlas de 512 en VQ), vista interior adelantada hacia el volante y pintura negra brillante con las normales alisadas (`tools/conv_movil.py`). Solo cambian datos: el programa de la Dreamcast es el de la 2.15.69 |
| 2.15.71 | Blost-movil: la cabina cerrada, con techo y montantes en la vista interior (`movil_cabina.techo`). PULSE BLOSTE KNIGHT, la septima cancion de la seccion RETROCARS (`menu_tema.py --sitio 19`, tema 35, MUS82 / MUS83, marca 'RC35'). Para que quepa: NEON COAST OVERDRIVE y COASTAL DRIVE-A de 44,1 a 29,4 kHz, desde sus MP3, y sus avances a 22,05 kHz (`--frec`, `--frec-avance`), y dos visores de la radio en VQ (`visores_vq`) |
| 2.15.72 | Blost-movil, vista interior: el techo baja un 20 % mas (de 64 a 77 pixeles en el centro) y sin el marco de los lados: el arco sale por los bordes de la pantalla (`movil_cabina.MARCO`). Solo cambian COCHE14 / COCHE14L |
| 2.15.73 | Blost-movil, vista interior rehecha sobre otra foto del usuario: techo mucho mas bajo y parabrisas en visera curva (146 pixeles en el centro), panel de llaves y pilotos detras del volante y bloque de relojes girado hacia el piloto (`movil_cabina`: `MARCO`, `ARCO`, `GIRO_BL`). El velocimetro con aguja pasa a ese bloque. Solo cambian COCHE14 / COCHE14L |
| 2.15.74 | Mas fluido: el dibujo del piloto y la copiloto y los reflejos del coche cuestan menos (docs/PARIDAD.md, "Ocupantes y reflejos mas rapidos"). Solo cambia el programa de la Dreamcast; los datos son los de la 2.15.73 |
| 2.15.75 | El programa de Windows hace RetroCars desde la ISO de PS2; lo propio va cifrado en el programa ("RetroCars desde la ISO de PS2", abajo). El selector de musica quita las canciones que no estan en el disco |
| 2.15.76 | El programa de Windows saca el taxi, Axel y ALL I WANT directamente del disco de Crazy Taxi del usuario (`tools/crazytaxi_lee.py`): ya no hace falta un RetroCars anterior, que sigue valiendo en su lugar. El ejecutable del juego no cambia. |
| 2.15.77 | El programa de Windows busca las canciones del usuario tambien en `canciones/` (al lado del .bat) y, si falta alguna, avisa antes de empezar y pide su carpeta (`carpeta_canciones`). El ejecutable del juego no cambia |
| 2.15.78 | Estetica exterior nueva de los cinco coches propios (revision R1 del autor: carrocerias, pinturas, cristales y mapas de reflejo), con las normales del reflejo y las luces animadas al dia (`tools/retoca_coche.py`). Un disco 2.15.62 o posterior recibe tambien los coches (`paquete_rc.pon_al_dia`). El ejecutable del juego no cambia |
| 2.15.79 | BlostKira Bike, el octavo vehiculo, la moto del usuario (docs/BLOSTKIRA.md): cel shading, se tumba en las curvas, turbo de 10 s, entrada en meta propia y movimientos a 25 cuadros por segundo. KANEDABLOST, la octava cancion de la seccion RETROCARS. Los rotulos de los records se reparten otra vez por su ancho. Un disco 2.15.69 o posterior recibe la moto, y desde el 2.15.71, la cancion |
| 2.15.80 | BlostKira Bike: camara exterior un 15% mas cerca, caballito (abajo, en recta), piloto agachado y 10% mas de aceleracion (arriba), pierna del lado de la curva fuera en los derrapes grandes, rayos turquesa en las ruedas durante el turbo, sombra con su silueta y el motor oyendose en carrera. El turbo guiado de todos los RetroCars deja elegir rama en las bifurcaciones (`eg_rama_*`). El arreglo de las capas del motor (`vsf_paso`) vale tambien para los demas coches con ese sonido. Cambian el ejecutable, COCHE08.DAT y KSFX.DAT |
| 2.15.81 | BlostKira Bike, la entrada en meta: el recorrido y la camara del guion del original. GOAL se cruza y se lee del derecho, la moto derrapa hacia el fondo y acaba de cara a la camara, a la que el piloto sigue con la cabeza. Solo cambia el ejecutable |
| 2.15.82 | MADRID DREAM, la etapa propia, de dia y de noche, en OUTRUN, CONTRARRELOJ y OUTRUN2SP; taxis de Madrid en su trafico y segundo color del Crazy Taxi (docs/MADRID_DREAM.md). El programa la hace en el PC con los datos del disco (`madrid_al_disco`) y comprime sin perdida FINE1, 5, 6 y 9 |
| 2.15.83 | MADRID DREAM R06: 10,5 km, glorieta en la Puerta de Alcala, Paseo del Prado, Atocha, Sol, Plaza Mayor, Plaza de Espana, Debod y tunel de la M-30 de 800 m; primera etapa de la campana de OUTRUN (de dia, de noche o sin ella) con tunel hasta PALM BEACH. Fachadas y monumentos con texturas nuevas (relieve y sombras, 256 x 256 con mipmaps). Trafico propio en toda la etapa y agua en las fuentes. Se comprimen sin perdida los diez FINE. Conduccion, coches, musica y VMU no cambian (docs/MADRID_DREAM.md) |

## Estetica R1 (Rev 2.15.78)

El autor retoco COCHE10 a 14 (y sus L) sobre la 2.15.74: mismas mallas, vertices y texturas; cambian posiciones, colores y el mapa de
reflejo. `tools/retoca_coche.py <original> <retocado> <salida>` termina cada uno:

- las normales del reflejo giran lo que ha girado la chapa en cada punto (hasta 43 grados en unas pocas caras del Blost-movil);
- las luces animadas (KIT1) toman el color retocado: en carrera el juego no usa el del vertice, y el azul nuevo del Ecto-1 no se veia.

El mapa de reflejo del DeLorean, el Ecto-1, el Firebird y la BlosTeam-A es el de OutRun atenuado con las bandas de luz del autor encima.
En el paquete van solo las bandas (hueco `R`); al abrirlo se suman al mapa de la ISO y se comprime otra vez: queda a 1,9 - 2,9 de 255 (RMS)
del retocado a mano. No se guarda la diferencia byte a byte porque la VQ no sale identica en todos los ordenadores.

## RetroCars desde la ISO de PS2 (Rev 2.15.75)

`windows/outrun_taxi.py` (OR_RetroCars.bat) hace el GD-ROM desde los juegos del usuario. Lo propio va dentro del programa,
cifrado, y solo se abre con su ISO.

| De donde sale | Que |
|---|---|
| ISO de PS2 (SLES-53998 v1.02), obligatoria | etapas, uniones, trafico, menus, sonidos, musica: `tools/regenera.py`, como en la clasica |
| Crazy Taxi de Dreamcast (.gdi, version americana 10S 51035), obligatorio | COCHE07.DAT (taxi y Axel) y MUS67.ADP (ALL I WANT y las demas pistas): `tools/crazytaxi_lee.py` |
| En su lugar, un GD-ROM de RetroCars del usuario | esos dos ficheros y, si las lleva, la vaina y MUS72 a MUS77 |
| Star Wars Episode I Racer de Dreamcast, opcional | la vaina con su piloto (`tools/conv_vaina.py`); sin el, la del GD-ROM o la de serie |
| Carpeta `canciones` (o `extras`), opcional | `knight_rider`, `power_of_love`, `ghostbusters` (mp3 / wav...) y `splash_wave_remaster.mp3` con `supneo.jpg` |
| `programa/paquete/retrocars.orc`, cifrado | lo propio: COCHE08, COCHE10 a 14, sonidos, KITT.DAT, MUS78 a 85, el logo, la fila del titulo (y donde va en cada cuadro de la pelicula: buscarlo son ~50 minutos de procesador) y tres caratulas |

**El taxi** (`tools/crazytaxi_lee.py`, rehecho: el de antes se perdio). Contra el COCHE07.DAT de la 2.15.74: mallas, vertices, colores,
pivotes y texturas identicos byte a byte, menos la matricula de atras (la de antes tenia encima restos de otro rotulo; ahora se lee
limpia; en Windows cambia ademas el suavizado de las letras de las dos matriculas, por la version de Pillow). MUS67.ADP son las nueve pistas de SONG01.AFS seguidas (7, 0, 1, 2, 3, 4, 5, 6, 8), 621,8 s; no es identico al de antes
(correlacion entre 0,98 y 0,9995 en los cinco tramos medidos). Otras versiones del juego: se para y lo dice.

**El paquete** (`tools/paquete_rc.py`). `crea` se niega a meter nada de los juegos. Los coches propios usaban unas texturas de los
de OutRun (reflejo, neumaticos), y el Firebird tambien sus ruedas, pinzas y sombra: van a cero y se rellenan con los COCHEnn.DAT
que `conv_coche.py` saca de la ISO (por huella; si no, por sitio). Ninguna imagen usada solo de referencia va en el.

    python3 -I tools/paquete_rc.py crea retrocars.orc --datos <datos de RetroCars> --recursos <dir> --iso-datos <datos de la ISO>
    PAQUETE_RC=retrocars.orc PROGRAMA=taxi NOMBRE="OUTRUN RETROCARS" bash windows/construye.sh <salida>

Cifrado: LZMA, flujo SHAKE-256 y HMAC-SHA256; la clave maestra va envuelta con PBKDF2 sobre PARAM.DAT, SALIDA.DAT y FAROS.DAT de la
ISO (con una basta). Es una puerta, no una proteccion contra copia: quien tenga la ISO, o esos ficheros de un disco ya hecho,
puede abrirlo, y el disco que sale no va cifrado.

**El montaje** (`tools/retrocars_iso.py`): MENU, SALON, SPFE, TABLERO, RANKSP, RUTASP, COCHES, PARAM, TRAFC y MVTS, siempre desde
los de la ISO (`trabajo_iso/base`), asi se puede cortar y volver a lanzar. Las canciones que faltan no salen: `carrusel` y
`comun/menu.c` (`rc_filtra`) hacen la misma cuenta, por el fichero MUSnn.ADP.

**Comprobado** (tambien sin ningun disco de RetroCars, solo con Crazy Taxi) sobre los datos de un disco clasico ya convertido (hacen de salida de la ISO): TABLERO, RANKSP, RUTASP, COCHES, PARAM
y TRAFC identicos a los de la 2.15.74, los coches propios tambien (el Firebird, a menos de 0,0001 m) y MVTS con 418 de sus
442 cuadros iguales y los otros 24 con una diferencia media pequena. La vaina del disco de Racer, identica byte a byte. Con todas las canciones quedan 0,7 MB libres. El rotulo del taxi en ELEGIR COCHE se dibuja de nuevo y no
es identico. **Sin comprobar**: la conversion entera desde la ISO de verdad (no estaba en el entorno), y por tanto que las tres
llaves salgan iguales de ella, y Windows y la consola de verdad.
