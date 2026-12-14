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
| Ecto-1 | 11 | 3 | 2 / 17 | 6 | bit 7 de la licencia (el de su ficha de antes) |
| Taxi | 7 | 0 | 3 / 18 | 0 | se compra en el Salon (o ENTIRETY) |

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
  en los demas (`comun/fsp.c`: no se pueden elegir; suena el aviso de bloqueado). Ningun hueco lleva voz de coche (las
  del frontal dicen el nombre de un Ferrari: mejor sin voz).
- `SALON.DAT`: en SAL1 el sitio de la seleccion de cada registro pasa al del carrusel compactado (las filas de los
  Ferrari quedan sin coche: cerradas y sin coche 3D).

El coche de la presentacion (arranque, atraccion y respaldo si falla la carga) es el Firebird: `FICHA_INI` de
`demo/main.c` (= `FICHA_PRESENTACION` de la tabla; si no esta en `COCHES.DAT`, la primera ficha con coche).

### Anadir un coche nuevo

1. Su `COCHEnn.DAT` / `COCHEnnL.DAT` en una ficha libre (0..14) de los datos.
2. Una linea en `COCHES` de `tools/retrocars.py`: ficha, modelo (la columna de fisica que usa), nombre, nombre corto
   de la lista, banderas del kit (informativas), color fijo, desbloqueo (-1 siempre, `None` el de su sitio de origen,
   o un bit de la licencia), `origen` (el sitio del carrusel original cuya ficha de prestaciones lleva: el del Ferrari
   cuya fisica hereda), `logo` (`None`: el del sitio de origen; un texto: se dibuja) y `sp` (hueco 0..9 de OUTRUN2SP o
   `None`).
3. `tools/retrocars.py` sobre los datos con el MENU.DAT de 15 coches (el de la 2.15.39; la herramienta no acepta uno ya
   compactado) y los ficheros a la carpeta de datos nueva. Sin tocar el codigo.

### Pendiente (no hecho en la 2.15.40)

- OUTRUN2SP: los huecos sin coche se ven (con la tarjeta, el rotulo y la foto del Ferrari de antes) aunque no se
  pueden elegir; ocultarlos pide recortar las escenas sprani del grupo COCHE de SPFE.DAT. Los cuatro coches de
  RetroCars llevan aun la tarjeta del Ferrari de su hueco: faltan sus rotulos y fotos propios (redibujados en su
  sitio en VQ, como `tools/salon_coche.py`, con una imagen sacada de su propio modelo).
- Salon: las filas de los Ferrari siguen en la lista (sin coche 3D y cerradas).
- RANKSP (`demo/nombre.c`, icono por coche solo para los modelos 0..9) y RUTASP (siluetas): sin los iconos de los
  coches de RetroCars.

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
| (rama feature/retrocars-delorean) | DeLorean DMC-12 en la ficha 10 (328 GTS), turbo boost con crucero (469K) |

Requisitos de cada revision: RAM libre al arrancar >= 450K, "VOZ: VOCES.DAT, 35 muestras" y ningun "Out of memory" en el
registro de arranque.
