# La vaina de carreras (Rev 2.15.45; Rev 2.15.46: deriva, camara, arco y sonido; Rev 2.15.47: arco, cables, sombra, fuego, frenos y camara; Rev 2.15.48: flaps y tamano de la del disco, sonido, humo, camara de la salida y revision; Rev 2.15.49: flaps a 35, cabina mas cerca, camara mas cerca, menos balanceo, derrape de la salida y camara del reves; Rev 2.15.50: conduccion del Ferrari y camaras nuevas; Rev 2.15.51: auditoria: curva, cables, flaps, fuego, motor por capas y emblema; Rev 2.15.52: logo del usuario y seccion RETROCARS de la musica; Rev 2.15.53: cables en los escaparates y revision de los coches)

Coche nuevo de RetroCars en la ficha 9 (`COCHE09.DAT` / `COCHE09L.DAT`, modelo de fisica 5, quinta tarjeta de
ELEGIR COCHE, siempre abierta, color fijo). Hay dos vainas que comparten TODO el codigo de la demo (bandera
`KIT_VAINA` = 256 en KIT1) y el marco de piezas (`tools/vaina_comun.py`):

| | Vaina de serie, «VAINA RC» | Vaina del disco del usuario |
|---|---|---|
| Herramienta | `tools/vaina_serie.py` (procedural) | `tools/conv_vaina.py` (conversor) |
| Fuente | ninguna: se dibuja en el codigo | el disco de Star Wars Episode I Racer para Dreamcast del usuario, en su PC |
| En el repositorio / paquete | el codigo | SOLO el codigo: ningun modelo, textura, tabla ni volcado |
| Se reparte | si | no (cada usuario la saca de su disco) |

El compilador de Windows (`windows/outrun_taxi.py`) hace una u otra: con `--racer <disco>` (o eligiendo el disco en
el dialogo que sale despues de la ISO) la del disco; sin el, la de serie.

## Vaina de serie («VAINA RC»)

Diseno propio de RetroCars, sin fuentes externas ni copia de ninguna vaina concreta:

- dos motores largos de seccion redonda (3,7 m, radio 0,42 m) en grafito, con el labio de la toma y una faja en
  naranja, el hueco de la toma oscuro con un cono naranja, una cuchilla dorsal inclinada hacia atras y hacia fuera
  (canto naranja) y la tobera oscura con un brillo ambar aditivo;
- una cabina abierta en forma de trineo (2,1 x 1,24 m): crema por fuera, banda naranja en la borda, interior gris
  oscuro, espejo de popa y dos orejetas para los cables;
- un piloto generico: mono gris azulado, casco blanco con visera oscura y franja naranja, brazos a dos palancas;
- los cables los dibuja la demo (abajo). 93 mallas / 1678 vertices el normal, 88 / 1312 el de carrera; 34 KB de
  texturas (el velocimetro y el brillo de la tobera).

## Conversor del disco (`tools/conv_vaina.py`)

`python3 -I tools/conv_vaina.py <disco> <salida>/ [--donante <datos>/COCHE12.DAT] [--vaina n]`. `<disco>`: la imagen
CDI (pista de datos de la ultima sesion, sectores de 2048, 2336 o 2352 bytes), una ISO de esa pista o una carpeta con
los dos bloques del disco. `--vaina n`: cual (0, la primera).

### Formato leido

- Sistema de ficheros ISO 9660 de la pista de datos (se busca el descriptor de volumen y el LBA de inicio de la pista).
- Bloque de modelos: big-endian; `u32 n`, `n` pares (mascara de punteros, datos) y el final. Cada registro: etiqueta de
  4 letras, lista de nodos que el juego coloca en tiempo de ejecucion (acabada en `0xFFFFFFFF`), secciones opcionales
  (`AltN`: otras raices) y `HEnd`, y el arbol.
- Nodo (28 bytes de cabecera: tipo, dos mascaras de visibilidad, banderas, hijos, puntero a la lista de hijos):
  grupos (`0x5064` / `0x5065`), selector de nivel de detalle (`0x5066`: distancias y un hijo por nivel), transformacion
  3x4 (`0xD064`, y `0xD065` con pivote) y grupo de mallas (`0x3064`, sus hijos son mallas).
- Malla: material -> textura (formato y tamano N64, indice en el bloque de texturas con la marca `0x0A`), caja, lista
  de dibujo de tipo N64 (`0x01` carga de vertices, `0x05` / `0x06` uno o dos triangulos, `0xDF` fin; lo demas se salta)
  y vertices de 16 bytes (posicion s16, UV s16 con 4096 = 1, cuatro bytes de color o normal).
- Bloque de texturas: `u32 n`, `n` pares (pixeles, paleta). Paleta de 4 u 8 bits (RGBA5551, el alfa en el bit 0),
  intensidad de 4/8 bits, IA y RGBA de 32 bits.
- Cada vaina son dos registros: la cabina con su piloto (`MAlt`) y los motores (`Podd`), en el orden del disco.

### Arreglos tecnicos (sin rediseno)

- Solo el nivel de detalle cercano (el hijo 0 de cada selector).
- Los motores de detalle cuelgan de una rama con escala 0,016 que el juego sustituye al colocarlos: se quita esa escala
  y cada motor se pone en su sitio del marco comun (el izquierdo es la copia espejada que trae el disco).
- Fuera las piezas que el juego estira en tiempo de ejecucion (los cables unitarios, los planos de los haces) y la
  cubierta de lejos de la cabina; los cables los dibuja la demo.
- Ejes del disco (x derecha, y adelante, z arriba) a los del juego y una sola escala (0,68: el motor de 5,5 m queda de
  3,7 m) para todo, sin deformar; cabina centrada en su sitio.
- Triangulos degenerados fuera (48 en la primera vaina), luz horneada con normales recalculadas, caras sin textura con
  el color medio de su textura de pieza.
- Resultado con el disco de prueba: motores 0,69 x 0,73 x 3,72 m, cabina 1,09 x 0,50 x 1,84 m, 849 triangulos, 32
  texturas (157 KB a 16 bits), 700 mallas en carrera.
- El piloto es el que trae la cabina; no hay copiloto ni los ocupantes de OutRun (`KIT_OCULTA`).

### Lo que NO se saca del disco

Ni voces, ni musica, ni el velocimetro.

## El marco comun

Ejes del juego (x derecha, y arriba, z hacia atras), metros; `tools/vaina_comun.py` y `comun/vaina.h` (la prueba
`tools/pruebas/test_vaina.py` comprueba que coinciden):

| | |
|---|---|
| Motores (piezas 4 y 5 de ANI1) | eje a x = +-0,86, y = 0,80; de z = -2,70 (toma) a 1,00 (tobera) |
| Cabina con el piloto (pieza 2) | centro (0, 0,66, 3,55); 2,10 x 1,24 m |
| Bisagra del pendulo | (0, 0,80, 1,00): entre las toberas |
| Cables | de (+-0,66, 0,84, 0,92) en cada motor a (+-0,44, 0,84, 2,62) en la cabina |
| Menu y Salon | el modelo normal a 0,62 (encuadres de un coche de 4,5 m) |

## Fisica (hibrido Star Wars Racer + OutRun)

Pedido del usuario: «mas agarre, el giro acorde a la carretera de OutRun, que se pueda derrapar, el manejo de giro en
las turbinas y, como la vaina va unida con cables, al girar a la izquierda la cabina vira a la derecha por la tension
de los cables y la fuerza centrifuga».

1. **Base OutRun.** Los motores son el coche fisico: `or2_paso` (la misma fisica, radio de giro, derrape y choques que
   los coches del port) con la caja de colision del modelo 5. Agarre x `VAINA_AGARRE` = 1,18 (campo nuevo `agarre` de
   `or2_entrada_t`, multiplica el agarre de cada neumatico).
2. **Punta.** 330 km/h de velocimetro (`VAINA_PUNTA_KMH`): +10 % sobre el Firebird (301), para que se note sin pisar
   el terreno del turbo (400) ni el choque fuerte, que en el port depende de la velocidad fisica. Se hace con la capa
   del aceleron del taxi (`turbo_acel` / `turbo_tope` de `or2_entrada_t`): con gas, por encima del 62 % de la punta,
   9 m/s2 x gas x min(1, 3 (vp - v) / (vp - 0,62 vp)), y el tope en vp.
3. **Pared blanda** (`vaina_pared`, sin aceleron): sobre el pasillo de `ecto_guia_pasillo` (la calzada menos 1,6 m,
   mirando por delante; se recalcula cada 3 pasos), dentro de una zona de z = 1,0 + 0,012 v m del borde el rumbo de la
   velocidad se lleva hacia dentro, a un rumbo objetivo de 0,03 + 0,06 u rad (u = penetracion / z, hasta 1,5) con un
   giro de hasta (1,4 + 4,0 u) rad/s. Se giran `fis.vx`, `fis.vy` y `fis.psi` lo mismo: la deriva no cambia.
4. **Fuera del asfalto** (mu de la superficie del centro < 0,9): la punta x 0,60 y, por encima, una frenada de
   0,9 x 4 (v - vp) / vp por s (como mucho -10 % por paso); la pared blanda devuelve al asfalto.
5. **Derrape.** El de OutRun (`fis.temporizador`), con su disparo y su recuperacion. (Rev 2.15.46) RearGripCtrl solo lo
   dispara con el gas por debajo de 250/255: con la vaina, en el primer cuadro del toque de freno con el volante a mas de
   la mitad (y a mas de 120 km/h) el gas cede al 90 %, asi sale con freno + volante tambien con el gas a fondo; el agarre
   del derrape (`VAINA_AGARRE_DERRAPE`) pasa de 0,78 a 0,90 y la deriva nunca pasa de 30 grados (`VAINA_DERIVA_MAX`).
6. **Turbo de 20 s guiado** (X): el del taxi (`comun/turbo_taxi.c`) con 16 s de empuje (campo nuevo `empuje`) + 4 de
   caida, hasta 400 km/h, con la guia de los acelerones (`ecto_guia_*`: pasillo duro y atraviesa el trafico, como en la
   2.15.42). La barra (`vaina_carga`) se llena en 70 s con el tiempo, 28 s mas rapido al trazar bien (sin derrape, sin
   muro, en el asfalto, a mas de 180 km/h) y 7 s mas con el rebufo.
7. **Choques** con muros y trafico: los de `or2_choque_muro` y del trafico, como los demas coches.
8. **Los propulsores enderezan** (Rev 2.15.46, `endereza` en `comun/or2_fisica.c`, campos `endereza`, `endereza_giro` y
   `deriva_max` de `or2_entrada_t`; 0 en los demas coches). Medido en la 2.15.45 (Flycast, lineas `VNF` cada cuadro): al
   contravolantear o en un cambio de carril el morro seguia girando tras soltar (guinada de hasta 2,2 rad/s), la deriva
   llegaba a 21 grados SIN derrape (el temporizador a 0) y tardaba hasta 1,15 s en volver, con 1 o 2 vaivenes. La causa:
   la deriva trasera interna de la capa arcade de OutRun (`d46`/`d48`, la bicicleta cinematica de CorneringCtrl) no se
   apaga al soltar ni al cambiar de signo el volante y, con el agarre x 1,18, la mezcla por |sin deriva| (`d54`) deja que
   la sigan los neumaticos: la guinada sobrante se queda. Ni la pared blanda (gira velocidad y morro lo mismo) ni la
   cabina (solo visual) tocaban la deriva. Ahora, despues de ActionForce2 y fuera del derrape: al soltar el volante
   (|volante| < 0x1800/0x7f00) o contravolantear (el volante contra la guinada), el morro y la velocidad se juntan a
   12/s (el morro 3/5 del camino, la velocidad 2/5), la guinada y `d46`/`d48` se apagan lo mismo; mientras se gira, a
   4/s (agarre); en el derrape de OutRun solo al soltar o contravolantear (al 60 %).

### La cabina colgada (`comun/vaina.c`, solo visual)

Pendulo de dos grados de libertad, integrado a 60 Hz con Euler semi-implicito:

- forzamiento: a = 0,40 a_tray + 36 g min(v/80, 1,2), saturado con 60 tanh(a/60). a_tray = v d(rumbo)/dt (v la del
  velocimetro en m/s, filtrada 0,08 s); g el volante (-1..1): los propulsores mandan.
- giro alrededor de la bisagra (lleva la cabina de lado):
  th'' = -W0^2 th - 2 Z0 W0 th' - KC a / L, con L = 2,55 m, W0 = 6,0 rad/s (0,95 Hz), Z0 = 0,32, KC = 0,40 (x 1,6 en el
  derrape); tope blando |th| <= 0,38 rad (0,94 m de lado), rebote de -0,2.
  Con el volante a la izquierda (g < 0) a < 0 y th > 0: la cabina se va a la DERECHA.
- guinada propia sobre su centro: ph'' = -W1^2 ph - 2 Z1 W1 ph' - K1 d(giro)/dt, W1 = 8, Z1 = 0,4, K1 = 0,05, |ph| <= 0,17.
- balanceo de la cabina -0,45 th; motores inclinados hacia la curva 0,20 g + 0,006 a (tope 0,30 rad, filtro 0,12 s) y
  guinada -0,25 de eso.
- la colision y la carretera siguen siendo las de los motores; los cables se dibujan cada cuadro de su anclaje en cada
  motor al de la cabina (en su posicion real, con 6 cm de comba): se inclinan y se tensan con ella.

### Camara

(Rev 2.15.46, pedido: «mas cerca de la vaina») La de persecucion (vistas 2 y siguientes) 1,8 m mas alta y 3,8 m mas atras
que la de los coches, mirando 2 m mas adelante y hacia dentro de la curva (hasta 2,2 m, suavizado). Probadas en Flycast
con capturas en recta, curva a cada lado y derrape: 1,0 / 2,0 m (la cabina se corta abajo), 1,5 / 3,4 m (se corta con
la cabina al maximo), 2,0 / 4,8 m (entera) y 1,8 / 3,8 m mirando 2 m adelante (entera, motores mas grandes): la ultima.
En la 2.15.45 era 2,7 / 6,5 m mirando 6 m adelante.

## El arco entre los motores (Rev 2.15.46)

Un arco de energia entre las caras interiores de los dos motores, a 1,1 m de la toma (`VAINA_ARCO_X` = 0,42,
`VAINA_ARCO_Z` = -1,60 en el marco comun), delante de la cabina. Pedido del usuario: reutilizar el rayo de la caza del
Ecto-1. `ecto_rayo_dibuja` se parte en `rayo_dibuja(a, b, lado, colores, amplitud, fase, destello)` (las cuatro cintas
aditivas de cara a la camara, cortadas en el plano cercano, color por vertice, sin textura) y la caza la llama igual que
antes (mismos colores, amplitud 1, su fase y el destello del lanzador: comprobado en Flycast con una caza antes y
despues). La vaina la llama desde `vaina_cables_dibuja` con los extremos de las matrices reales de los motores (se
inclinan al girar), colores propios (resplandor azul electrico, nucleo cian blanco, hilos violeta y azul), amplitud 0,32
(0,55 en el turbo, y alfa entero en vez de ~0,6), la onda sobre el eje de la vaina y la fase que salta cada 3 cuadros
(se regenera); sin destello. Coste: 0 de VRAM (no hay textura) y 108 vertices en la lista TR por cuadro (como el rayo
del Ecto-1), solo con la vaina en carrera. Lo llevan las dos vainas.

## Velocimetro propio

`tools/vaina_comun.py velocimetro_rgba`: esfera hexagonal oscura de bordes cian, marcas cada 20 km/h, cifras cada 100
(0 a 400), ventana para las cifras; 128 x 128 ARGB4444 (32 KB de VRAM) en el `COCHE09` de las dos vainas (la textura
`kit.rot` de la cola KT2). La demo la dibuja a 176 px abajo a la izquierda, con el anillo de 40 segmentos (cian,
magenta por encima de 330, rojo en el turbo), por dentro la barra del turbo (ambar, parpadea llena) y las cifras con
la fuente del HUD. El tacometro, KMH, la caja y la marcha de OutRun no se dibujan (`hud_estado_t.velo_propio`); el resto
del HUD queda igual.

## Sonido

No se saca nada del disco de Racer. Voces como KITT: `VAINA.DAT` (un `VOZ1` de `tools/kitt_voces.py --vaina` con WAV del
usuario, ids 0x1c0 el turbo, 0x1c1 la salida, 0x1c2 tras un golpe de muro, 0x1c3..0x1c7 al azar cada 25 s trazando
bien) se sube al AICA por trozos solo con la vaina (`sfx_voces_coche_carga`); sin el fichero, el pitido de siempre en
el turbo. La musica, como las demas tarjetas (`tools/menu_tema.py`).

### El motor propio (Rev 2.15.46): VSFX.DAT

Cortado de un audio del usuario (material suyo, como DLSFX.DAT o las voces de KITT: el audio y VSFX.DAT van SOLO a los
datos de su disco; en el repositorio y el paquete solo `tools/vaina_sonido.py`; en el compilador de Windows,
`--vaina-audio <audio>`). `python3 -I tools/vaina_sonido.py <audio> <salida>/ [--trozos ...] [--wav]`: mono, 16 kHz,
ADPCM de Yamaha, -3 dBFS de pico, el formato `DLS1` de DLSFX.DAT (`tools/delorean_sonido.py`); las sueltas con 20 ms de
entrada y salida y el bucle con sus ultimos 0,4 s fundidos con lo que sigue (empalma sin chasquido). `--wav` deja lo
mismo en PCM para escucharlo.

Tramos elegidos del audio del encargo (94 s, 44,1 kHz, estereo, sin silencios), por su espectrograma, envolvente y tono
(analisis en ventanas de 0,5 s y espectrograma normalizado por banda):

| Muestra | Segundos | Lo que es | Medida |
|---|---|---|---|
| 0 arranque | 34,9-37,3 | tras un tramo mas bajo (-22 a -24 dB), un chasquido y un barrido de armonicos que sube (de unos 220 a 270 Hz) | 2,4 s, 19 KB |
| 1 motor (bucle) | 88,8-90,6 | un peine de armonicos horizontal: tono fijo, -19 a -23 dB | 1,8 s, 14 KB |
| 2 aceleracion | 47,9-50,2 | los armonicos suben despacio, -13 a -16 dB | 2,3 s, 18 KB |
| 3 frenada | 2,6-5,0 | barridos que bajan, -11 a -15 dB | 2,4 s, 19 KB |

VSFX.DAT: 71.296 bytes. Se sube al AICA al empezar una carrera con la vaina (`vsf_empieza`, con el cargador comun
`dls1_carga` de DLSFX / ECSFX / VSFX) y se baja al empezar una con otro coche; medido: 740 KB libres en el AICA despues de
subirlo (con las 35 voces de VOCES.DAT). Con el, el motor y el derrape de OutRun (el Ferrari) callan (`sfx_vuela`, como el
DeLorean en el aire) y `vsf_paso`, cada cuadro:

- el arranque al primer cuadro de la carrera (la cuenta atras) y, al acabar, el bucle;
- el bucle de 16 kHz a hz x (0,72 + 0,62 v/330 + 0,10 con gas a fondo + 0,22 en el turbo) y volumen
  0x1400 + 0x1600 v/330 + 0x0a00 con gas (`sfx_canal_tono`, nuevo: tono y volumen de un canal que suena);
- la frenada al pisar el freno por encima de 100 km/h y la aceleracion al pisar a fondo por debajo de 150 km/h, por un
  segundo canal;
- en pausa, FIN, META y fuera de la carrera, callado.

Medido en Flycast (sin audio: registro `VNA` con tono y volumen cada 0,1 s y `VSFX: toca`): 11.520 Hz / 0x1400 parada,
16.200-17.600 Hz a 100-150 km/h, 22.140-22.470 Hz / 0x3200-0x32bd a 300-330, 25.700-28.700 Hz / 0x3400 en el turbo
(330-400 km/h); el arranque a 0 km/h, la aceleracion en la salida y la frenada en los derrapes (a 300 km/h). Sin
VSFX.DAT, el sonido de siempre.

## ELEGIR COCHE y modos

`tools/retrocars.py` lleva la vaina en `COCHES` (ficha 9, modelo 5, origen el sitio 14, logotipo dibujado
«VAINA RC», sin hueco en OUTRUN2SP). Desde la 2.15.45 sabe AÑADIR coches a un `MENU.DAT` ya compactado (discos de la
2.15.40 o posteriores): los coches que ya tiene salen de su sitio, el nuevo con la ficha de prestaciones del Firebird y
su logotipo (192 x 25), y el atlas prueba varios ordenes de empaquetado; SALON, SPFE, TABLERO, RANKSP y RUTASP no
cambian. Se elige en OutRun, Coast 2 Coast, INFARTO y contrarreloj (la misma pantalla). En OUTRUN2SP no: su mapa de la
ruta (RUTASP) solo tiene 4 cuadros de coche que tomar y el frontal pide redibujar sus tarjetas; queda pendiente. (Rev
2.15.48) Los records de la vaina, con su rotulo (TABLERO tiene 15 cuadros; RANKSP es de OUTRUN2SP, donde no esta).

## Rev 2.15.47: arco, cables, sombra, fuego, frenos aerodinamicos y camara

Pedidos del usuario: «el rayo queda mal integrado y recortado, no llega a tocar los propulsores y hay un recuadro gris
que lo rodea»; «la camara debe estar mas cerca»; «tambien estan mal los cables que unen la vaina y las sombras»;
«revisa el efecto de fuego de los propulsores atras, y los flaps ... deben animarse, cerrados al acelerar y abiertos al
frenar, si se gira a la izquierda queda abierto el izquierdo y viceversa». Solo dibujo y modelo: ni la fisica ni el
sonido cambian.

**Geometria real** (`vaina_geo`, una vez por cada carga del coche, `FRIO`): de los vertices de la vaina cargada (listas
opaca y recortada, motor derecho y cabina; el izquierdo es su espejo) salen el extremo del arco (la cara de dentro del
motor a la altura del eje en `VAINA_ARCO_Z`, 3 cm hacia dentro), el anclaje del cable en el motor (la cara de dentro, de
0,10 a 0,45 m antes de la tobera), el de la cabina (lo alto del morro, a 0,22 m de la punta y al 32 % del ancho), el
centro y el radio de la boca de la tobera y la planta de cada pieza para la sombra. Con la de serie: arco a |x| 0,50,
cable de (0,58, 0,80, 0,75) a (0,40, 0,75, 2,72). La 2.15.46 usaba las medidas fijas del marco comun, que en la del
disco no tocan nada (motores mas finos, cabina mas baja y estrecha).

**Arco.** El recuadro gris era la cinta del resplandor (la primera de `rayo_dibuja`): una cinta de color plano de 14 cm
a cada lado del eje, aditiva; de cerca, con la camara nueva, ocupaba un rectangulo de ~0,84 x 0,28 m que aclaraba el
asfalto de forma uniforme y con los bordes rectos. La vaina la apaga (color 0: `rayo_dibuja` no manda las cintas con
color 0; la caza del Ecto-1 no cambia, sus cuatro colores no son 0). Queda el nucleo cian blanco (mas vivo) y los dos
hilos violeta y azul con la onda al doble (amplitud 0,65; 0,85 en el turbo), que se regenera cada 3 cuadros. Los
extremos van 3 cm dentro de la cara real de cada motor, en la faja naranja de la de serie (`VAINA_ARCO_Z` = -1,24,
antes -1,60) y con las matrices de los motores (inclinacion y balanceo): lo que queda dentro lo tapa el propio motor, y
el rayo nace y muere justo en su piel. No lo recorta el plano cercano (la camara queda a mas de 2 m).

**Cables.** De los anclajes reales (arriba), con 8 cm de comba (antes 6), 3 cm de ancho (antes 2,2) y oscuros con un
canto claro. En la del disco quedaban sueltos en el aire, sin llegar a la cabina. (Arreglo de paso: la geometria se
vuelve a medir en cada carga del coche; el modelo del menu, a escala 0,62, y el de carrera pueden ocupar la misma
direccion y la primera medida se quedaba con las del menu: cables cruzados en las curvas.)

**Sombra.** La de la 2.15.45-46 eran los volumenes SVL1 del coche (envolventes de motores y cabina en 3 franjas cada uno,
extruidas 25 m por el sol, en la matriz del cuerpo): bloques escalonados sueltos al lado de los motores y la de la
cabina quieta en su sitio aunque la cabina se mueva. Ahora `vaina_sombra_dibuja`: un prisma vertical cerrado (planta de
8 lados, de 0,3 m sobre el suelo a 1,5 m por debajo, en la lista OP_MOD como la del coche) bajo cada motor y bajo la
cabina, con la planta de su caja real y su matriz (los motores inclinados, la cabina con el pendulo). 84 triangulos de
volumen. Los demas coches siguen con la suya.

**Fuego de las toberas** (`vaina_fuego_dibuja`, las dos vainas): en la boca de cada tobera (centro y radio reales,
matriz del motor) un resplandor en abanico y dos llamas hacia atras por el eje del motor, una naranja y un nucleo
amarillo blanco; todo aditivo con el centro de color y los bordes a 0 (sin recuadros). Largo 0,25 + 0,9 gas + 0,5 v/330
(+1,1 en el turbo) m, brillo 0,30 + 0,45 gas + 0,25 v/330 (+0,4), azul en el turbo, parpadeo de +-18 % cada 2 cuadros.
114 vertices en la lista TR. El brillo ambar fijo del modelo de serie se queda.

**Frenos aerodinamicos** (piezas 6 y 7 de ANI1, antes vacias y aplastadas). Logica comun (`vaina_carrera`, solo visual):
abertura = min(1, freno + volante hacia ese lado) por motor, con constante de 0,1 s, por `VAINA_FLAP_MAX` = 1,05 rad
(60 grados): cerrados al acelerar, los dos abiertos al frenar, el izquierdo al girar a la izquierda y el derecho a la
derecha. `vaina_matrices` los cuelga de la matriz de su motor y los gira en su bisagra (el pivote de ANI1, borde de
delante) hacia arriba. La de serie lleva un freno propio en cada motor (`freno_aero` de `tools/vaina_serie.py`, diseno de
RetroCars): una placa curva de grafito sobre lo alto del motor detras del labio de la toma, con el canto de atras
naranja y la cara de abajo oscura (bisagra en (+-0,86, 1,23, -2,42), hasta z = -1,70). La del disco: pendiente (hay que
separar en `tools/conv_vaina.py` los flaps de su modelo como piezas 6 / 7 con el pivote en la bisagra, y el disco no
estaba en el contenedor); sin esas piezas no se mueve nada.

**Camara.** 1,4 m arriba y 3,0 m atras, mirando 2 m adelante (antes 1,8 / 3,8). Probadas en Flycast con capturas en
recta, curva a cada lado y derrape a cada lado: 1,8 / 3,8 (la de antes), 1,4 / 3,0 (entera, motores y cabina mas
grandes) y 1,2 / 2,6 mirando 1,8 (la cabina se corta abajo en los derrapes): la del medio.

**Coste.** .text +4 KB, compensados con `sscanf` y `siscanf` propios y vacios (`comun/registro.c`): solo los pedian
`fs_pty` de KallistiOS (al abrir /pty/xx) y `tzset_r` de newlib (con la variable TZ), que el juego no usa, y con ellos
entraban el escaner de formatos y strtod de newlib (-29 KB de .text). `.init` baja de 0x8c0da000 a 0x8c0d4000 (tres
bloques de 8 KB). VRAM: 0 (sin texturas nuevas; la de serie suma 4 + 4 mallas, 146 vertices). TA: 114 vertices
del fuego y 84 triangulos de volumen por cuadro, solo con la vaina.

## Rev 2.15.48: flaps y tamano de la vaina del disco, sonido, humo, camara de la salida y revision

Pedidos del usuario: «revisa errores, haz los flaps y tamano de vaina» y, tras probar la 2.15.47, «el sonido de la vaina
esta mal, se oye todavia el Ferrari al derrapar al inicio, quita el humo al derrapar, hay fallos de camara al iniciar
carrera, el sonido de la vaina al acelerar y frenar se oyen pitidos molestos».

**Flaps de la vaina del disco** (`flaps_motor` de `tools/conv_vaina.py`). De la geometria del propio disco, sin cambiar
su forma ni anadir nada: en cada motor, las mallas con textura que empiezan en el borde de delante (la toma), miden mas
del 25 % y acaban antes del 60 % del largo, son placas finas y estan por fuera del cuerpo del motor (su centro a mas del
70 % del radio del cuerpo medido detras), de la textura que mas se repite entre ellas. En la primera vaina del disco
son tres placas por motor alrededor de la toma (arriba, abajo por fuera y abajo por dentro, a 0, +-115 grados), de 1,3 m
(1,7 m en carrera), sujetas por detras con un brazo cada una (el brazo se queda en el motor). La bisagra, el centro de su
borde de atras; se abren girando el borde de delante hacia fuera alrededor de la tangente. Las de arriba van en las
piezas 6 / 7 de ANI1 y las otras dos de cada motor en las piezas de las ruedas, que la vaina no usa (8, 9 el izquierdo,
10, 11 el derecho; `vaina_comun.P_FLAP_MAS`); en la tabla de ANI1, ademas de la bisagra, phi (la direccion en la que se
abre) y el sentido (+1: bisagra detras; 0 / -1: delante, la de serie, cuyo fichero no cambia). `vaina_matrices` las
cuelga de la matriz de su motor y las gira T(bisagra) Rz(-phi) Rx(+-60 grados x abertura) Rz(phi) T(-bisagra); las piezas
de ruedas sin sentido (la de serie) se aplastan como antes. La logica es la de la 2.15.47: cerrados al acelerar, abiertos
los dos al frenar y el del lado del giro en proporcion al volante, con constante de 0,1 s. Comprobado en Flycast
(`tools/prueba/vaina_flaps.sh`: acelerando, frenando en recta, a la izquierda y a la derecha) y en el anfitrion con
los flaps cerrados y a 60 grados: el borde de la bisagra queda a la misma distancia del motor en los dos extremos (la del
disco: no flotan mas que alli) y ningun vertice entra en el cuerpo del motor.

**Tamano de la vaina del disco.** Medida en su disco (1 unidad = 1 cm, como la escala de la rama de los motores): motores
de 5,47 x 1,01 x 1,08 m (con los flaps), cabina de 2,70 x 1,60 x 0,73 m, 10,6 m de largo total y 3,5 m de ancho. La
2.15.47 la dejaba a 0,68: motores de 3,72 x 0,69 m y cabina de 1,84 x 1,09 x 0,50 m (7,2 x 2,4 m en total), mas pequena que
la de serie (motores de 3,7 x 0,84 m, cabina de 2,1 x 1,24 m, 7,3 x 2,6 m) y con los motores mas cortos que un coche de
OutRun (unos 4,5 m). Ahora el modelo de carrera entero, mallas y pivotes, va x 0,88 / 0,68 (`ESCALA_CARRERA`; el marco
comun crece igual alrededor del coche fisico): motores de 4,82 x 0,89 x 0,95 m (un coche grande), cabina de 2,38 x 1,41 x
0,64 m, 9,3 m de largo y 3,1 m de ancho (1,34 m de hueco entre motores), que cabe de sobra en la calzada. El modelo del
menu sigue a 0,62 del marco (mismo encuadre en ELEGIR COCHE). La demo lee la escala de la cabina en ANI1
(`vaina_escala`, 1 la de serie) y con ella: la geometria real (`vaina_geo`: tolerancias y valores por defecto x escala;
el arco, los cables, el fuego y la sombra salen de ahi), la camara (desplazamiento x escala) y la pared blanda (el pasillo
2,2 m mas estrecho a cada lado por cada 1 de escala de mas: 0,65 m la del disco). La colision sigue siendo la del modelo 5.

**Sonido.**
- *El Ferrari en la salida.* Registro de los canales del AICA (binario `-DPRUEBA_VAINA`: `AICA <cuadro> canal <c>
  empieza <muestra>` en `comun/sfx.c`, en los ICS y en los SE) desde la cuenta atras, `tools/prueba/vaina_salida.sh`.
  Antes: en el primer cuadro de la carrera empezaban `ics14` / `ics15` (el motor con y sin gas) e `ics42` (el derrape):
  `sfx_vuela` = 1 los bajaba a 0 en 6 cuadros (0,1 s) y se oia el patinazo de la salida. Ahora la vaina pone
  `sfx_vuela` = 2: el motor y el derrape de OutRun a 0 desde el primer cuadro. Despues: ninguna muestra `ics` en toda la
  pasada (salida, derrape, REINTENTAR y su salida); quedan los SE de los choques (`se04a`, `se04b`, `se04c`, `se05e`: el
  golpe con el trafico y el muro, no son del coche) y los del menu (`se001`, `se040`, `se217`). El cambio de marcha no
  tiene sonido propio en el port; el turbo de la vaina usa sus voces (o el pitido 0x4d).
- *Pitidos de VSFX.* Analisis de los WAV (espectro en ventanas de 2048, picos estrechos sobre la mediana de su entorno):
  el bucle de 88,8-90,6 s tenia un tono puro de 2,2 kHz a +47 dB sobre su entorno (y 1,5 kHz), que con el tono subido
  hasta x 1,66 era un silbido de 1,5-3,6 kHz; la aceleracion (1,8 kHz, +42 dB) y la frenada (1,9 kHz, +36 dB) tambien
  tenian el suyo; y las sueltas sonaban en cada pulsacion del pedal (con el teclado, rafagas). Ahora
  `tools/vaina_sonido.py` (`sin_pitidos`) baja en cada ventana los picos estrechos por encima de 700 Hz a 6 dB sobre
  su entorno y apaga en rampa lo de mas de 5,5 kHz; el bucle es otro tramo, 75,5-78,5 s (3 s, el tramo de 3 s menos tonal
  del audio: maximo 8,5 dB por ventana de 0,5 s, frente a 18-23 dB el de antes); arranque 34,9-37,3, aceleracion
  47,9-50,2 y frenada 2,6-5,0 s se quedan (son los que tienen la subida y la bajada), ya sin el tono puro (picos de
  26-29 dB sobre su entorno, en ventanas sueltas). VSFX.DAT: 80.896 bytes. En `vsf_paso`: tono del bucle como mucho
  x 1,45 (`VSF_TONO_MAX`; 23 kHz) y siguiendo al objetivo con un filtro de ~0,1 s (el volumen igual), la frenada baja
  el bucle (-0,10) y las sueltas suenan una vez por accion (el pedal suelto 0,5 s antes y la anterior acabada).

**Sin humo.** La vaina flota: `efectos_paso` no hace humo, marcas, tierra ni agua de ruedas con ella, tampoco en la
escena de la salida (`efectos_posado`, que va con una copia del coche y no pasaba por el corte del vuelo). Las chispas
de los roces con el muro se quedan.

**Camara de la salida.** Capturas cada 0,2 s desde la escena de la salida (`tools/prueba/vaina_salida.sh`, hoja48):
antes, la camara del guion de la salida (hecha para un coche de 4,5 m) se metia en los motores durante la cuenta (el
motor llenaba la pantalla) y al acabar la escena el desplazamiento de la vaina entraba de golpe (+1,4 m arriba, 3,0 m
atras). Ahora el guion, con la vaina, va x 1,6 x escala alrededor del coche (`VAINA_GUION`: los motores enteros de
lado), el desplazamiento entra y sale con un filtro de ~0,25 s (en cada carrera ya puesto desde el primer cuadro) y
tambien vale fuera del guion en la salida; el lado hacia la curva no se mueve en la salida. La del disco mira 1,5 m
detras del punto de los coches en vez de 2 m delante (`VAINA_CAM_MIRA_E`: su cabina, mas grande y mas atras, se cortaba
abajo en las curvas y los derrapes; probado 0 y -1,5 m). REINTENTAR: la misma salida.

**ELEGIR COCHE y records.** `tools/retrocars.py --vaina-disco` (el compilador de Windows lo pasa con `--racer`): la
tarjeta de la del disco con el rotulo neutro «VAINA» (la de serie sigue con «VAINA RC»); las dos con ficha de
prestaciones propia (`barras` de la tabla: manejo 7, velocidad maxima 10, aceleracion 6 puntos de 10, en lugar de los
del Firebird: los mismos sprites de punto en su sitio). Sobre un MENU.DAT ya compactado tambien rehace TABLERO.DAT
(`retrocars_graf.tablero_anade`): el modelo de la vaina toma un cuadro libre de la escena de los rotulos (tiene 15; la
tabla usa 5) con su nombre, en vez del de los Ferrari de antes.

**Pruebas.** `tools/prueba/vaina_deriva.py` y `vaina_mide.py` ignoran las lineas VNF / VNA que la consola serie de
Flycast corta o junta (solo las que traen todos sus campos). Nuevas: `vaina_salida.sh` (salida cuadro a cuadro, derrape,
REINTENTAR; registro del AICA), `vaina_flaps.sh` (flaps y camara en curva y derrape) y `vaina_pasada.sh` (una carrera,
ABANDONAR y la siguiente con otro coche). `test_vaina.py`: los flaps de un motor sintetico (tres placas).

## Rev 2.15.49: flaps a 35 grados, cabina y camara mas cerca, menos balanceo, el derrape de la salida y la camara del reves

Pedidos del usuario: «bajalos a 35 grados, acerca la vaina a los propulsores un 30 %, acerca la camara a la vaina un 30 %,
reduce el balanceo de la vaina cuando se gira un 40 % y elimina el sonido del derrape en la vaina cuando comienza una
carrera. Por algun error al comienzo de carrera la camara empieza mirando hacia atras» (y su pista: el largo de la
vaina, mas que el de cualquier coche portado).

- **Flaps:** `VAINA_FLAP_MAX` 1,05 -> 0,611 rad (60 -> 35 grados). En el anfitrion, cerrados y a 35 grados: el borde de la
  bisagra a la misma distancia del motor que en el disco (9,3-10,3 cm) y ningun vertice dentro del cuerpo del motor.
- **Cabina mas cerca de los propulsores:** el hueco en z entre la linea de las toberas y el morro de la cabina x 0,7
  (`VAINA_CABINA_CERCA`; el morro lo mide `vaina_geo`, `vna.cab_z0`). Solo se recoloca: una traslacion en la matriz de la
  cabina (pieza 2) de `vaina_matrices`, antes de su guinada y balanceo, asi que los cables (sus anclajes van con esa
  matriz y siguen unidos), la sombra (la planta de la cabina con su matriz) y el pendulo la siguen. La del disco: el
  hueco pasa de 2,11 a 1,48 m; la de serie, de 1,50 a 1,05 m. Valen las dos vainas (el codigo es comun).
- **Camara un 30 % mas cerca:** al final del desplazamiento de la vaina, el ojo a `VAINA_CAM_CERCA` = 0,7 de su distancia
  (y altura) al centro de la vaina, las dos vainas; con el ojo mas cerca el punto al que mira baja (`VAINA_CAM_BAJA`, 0,9 m
  x escala) para que la cabina siga en el cuadro. Probado tambien mover el punto atras 2 y 4 m: la camara se quedaba
  mirando al lado o atras (ver el punto siguiente).
- **Balanceo un 40 % menos:** `VAINA_KC` 0,40 -> 0,24 y `VAINA_TH_MAX` 0,38 -> 0,228 rad (22 -> 13,2 grados); la frecuencia
  (`VAINA_W0`) y el amortiguamiento (`VAINA_Z0`) igual. Medido (vaina.sh): la cabina se va como mucho 53 cm (91 antes).
- **El derrape de la salida.** Registro del AICA desde la carga hasta mas de 5 s despues del ¡Ya!, con el gas a fondo y el
  freno a toques en la cuenta atras (`vaina_salida.sh` con `CUENTA_FRENO=1`; nuevas lineas `AICA ... suelta / bucle / voz`
  para las muestras sueltas, los bucles y las voces). Antes (2.15.48), ademas del arranque de VSFX (38.400 muestras a
  16 kHz) y la voz de la cuenta, diez muestras sueltas a 30 kHz en los canales 39-44 durante la cuenta: los efectos del
  guion de la salida (`salida_efecto` de `demo/meta.c`, la escena de OutRun del coche que patina y acelera: el «derrape
  inicial»), que no pasan por el motor ni por el derrape de `comun/sfx.c` y por eso no los callaba `sfx_vuela`. Ahora,
  con la vaina, `salida_mudo` (meta.h) los calla. Despues, en OutRun y en C2C: el arranque de VSFX, la voz de la cuenta
  (082; 1e7 en C2C), el bucle de VSFX desde el ¡Ya! y los SE de los golpes; nada mas. Ademas las sueltas de VSFX
  (aceleracion y frenada) no suenan hasta 0,5 s despues del ¡Ya! ni por debajo de 30 km/h.
- **La camara del reves.** En las pruebas de la 2.15.48 (OutRun, C2C, REINTENTAR, otro coche y despues la vaina) la
  persecucion nunca salio del reves con la vista de siempre; lo que se ve al empezar es la camara del guion de la
  salida, que nace delante del coche mirando hacia atras y lo rodea. Lo mismo con la vaina a x 0,68 y a x 0,88 (con el
  binario de la 2.15.48): el guion no depende del largo del coche. La pista del usuario se confirma en parte: la camara de
  OutRun no lee la caja del COCHE09 (usa las tablas del modelo 5, un coche), pero las compensaciones de la vaina larga si
  pueden darle la vuelta: la de la 2.15.48 llevaba el punto al que mira 1,5 m detras del coche (`VAINA_CAM_MIRA_E`) y,
  con el ojo mas cerca (las pruebas de 2 y 4 m mas atras), el punto quedaba junto o detras del ojo y la camara miraba al
  lado o atras. Ahora: (1) con la vaina no hay camara de la salida (ni guion ni vista 30): la persecucion desde el primer
  cuadro de la cuenta; (2) el punto al que mira va siempre, como poco, 4 m por delante del ojo a lo largo del coche
  (`VAINA_CAM_DELANTE`), en cualquier vista. Comprobado cuadro a cuadro en OutRun, C2C, REINTENTAR, otro coche y despues
  la vaina, y con las vistas Y.
- `.text`: `salida_entra` con `FRIO` (una vez por carrera) para no pasar de 0x8c0d4000.

## Rev 2.15.50: la vaina se conduce como el Ferrari de su modelo; camaras nuevas

Pedido del usuario: «hay que cambiar drasticamente la conduccion de la vaina porque se vuelve injugable. Vamos a tomar la
conduccion normal de un Ferrari manteniendo alguna animacion en los propulsores y vaina pero que no afecten al
desplazamiento o giro ... La camara de primera persona se situara delante de la vaina y detras de los propulsores ...
La camara exterior debes colocarla mas pegada a la parte trasera de la vaina». **Sustituye** a la fisica de las
secciones de arriba (Fisica 1-8, la pared blanda, la deriva de la 2.15.46, el turbo de 20 s): lo de alli queda como
historia.

**Fisica: la del Ferrari del modelo 5, sin excepciones.** `or2_paso` sin ninguna entrada propia de la vaina:
- quitado de `demo/main.c`: `vaina_entrada` (agarre x 1,18 y x 0,90 en su derrape, el disparo propio del derrape con el gas
  al 90 %, `endereza` / `endereza_giro` / `deriva_max`, la capa de la punta de 330 km/h) y `vaina_pared_paso` (la pared
  blanda sobre `ecto_guia_pasillo` y el freno fuera del asfalto a 0,60 de la punta), con sus constantes;
- el turbo de 20 s guiado, desactivado con `VAINA_TURBO` 0 (el codigo se queda: `turbo_taxi_es()` ya no da 3 para la vaina,
  la barra no se carga y X no lo dispara; con -DVAINA_TURBO=1 vuelve);
- se queda sin uso, pero en su sitio: los campos `agarre`, `endereza`, `endereza_giro` y `deriva_max` de `or2_entrada_t` y su
  codigo en `comun/or2_fisica.c` (0 en todos los coches: no hacen nada), y `vaina_pared` / `vaina_carga` en `comun/vaina.c`
  (las pruebas del anfitrion);
- se queda (solo visual o sonido): la cabina colgada (`vaina_pend_paso`, de la trayectoria y el volante, sin tocarlos), los
  flaps (35 grados), el fuego, el arco, los cables, la sombra, VSFX, sin humo, marcas ni el motor del Ferrari, y los
  efectos del guion de la salida callados. La tarjeta de ELEGIR COCHE sigue con su ficha (7 / 10 / 6): no toca la fisica.

Comparado en Flycast con la misma prueba y la referencia (`-DPRUEBA_VAINA_FERRARI`: el mismo coche con `es_vaina()` = 0;
lineas `VNC` cada 0,1 s con cualquier coche; `tools/prueba/vaina_compara.py`): `vaina.sh`, vaina / referencia: punta 205 /
206 km/h, 0 a 100 en 4,1 / 4,0 s, 0 a 200 en 21,1 / 20,3 s, choques 111 / 100 muestras, fuera del asfalto 47 / 43;
`vaina_deriva.sh`: 0 a 100 en 4,0 / 4,0 s, punta 209 / 227 y 0 a 200 en 29,0 / 17,1 s porque en esa pasada la vaina choco mas
con el trafico (83 / 54 muestras; el trafico cambia cada vez). El codigo de la fisica es el mismo para los dos.

**Camara exterior** (vistas 2 y siguientes), de las medidas reales de la vaina (`vaina_marcas`: la cola de la cabina ya
recolocada, la escala): el ojo `VAINA_CAM_D` = 2,5 m (x escala) detras de la cola de la cabina y `VAINA_CAM_H` = 2,2 m de
alto, en la direccion en la que la camara de OutRun deja el ojo (con su retraso en las curvas; si quedara delante, detras
del coche), mirando 9 m por delante del coche: la cabina en primer plano y los motores delante. Probadas 1,5 / 1,8 (la
cabina grande, se corta por un lado en los derrapes), 2,5 / 2,2 (entera siempre: la elegida) y 3,5 / 2,6.

**Primera persona** (vistas 0 y 1, con Y): el ojo en el medio del hueco entre las toberas y el morro de la cabina, 0,6 m
(x escala) sobre el centro de la cabina (un poco por encima de los motores), mirando adelante; la vaina se dibuja entera
(`coche_modo`: no la vista interior de un coche). No entra en el arco (va delante, entre las tomas), ni en los cables (a
mas de 0,45 m de lado) ni en los motores; se ven sus colas a los lados. Antes era la vista interior de un coche, a ras,
entre los motores.

## Rev 2.15.51: auditoria (correccion en curva, cables, flaps, fuego, motor por capas, emblema)

Todo detras de un interruptor (`#define` con `#ifndef`, 1 = lo nuevo); con el interruptor a 0 queda lo de antes, que se
conserva en el codigo.

| Cambio | Interruptor | Prueba |
|---|---|---|
| Sin correccion por la carretera en la capa arcade: `or2_entrada_t.sin_curvatura` (solo la vaina): d4a a 0 en SlipAngleCtrl y sin ass_compulsive_move (alinear la velocidad con la carretera y la ayuda junto al borde). El rebote contra el muro, igual | `VAINA_SIN_CURVATURA` | `vaina_curva.sh` + `vaina_curva.py` (lineas VNG cada cuadro, -DPRUEBA_VOLANTE_FIJO=0.5f) |
| El pendulo con el rumbo propio del coche (-fis.psi), no el de la ruta | `VAINA_PEND_PSI` | la misma |
| Al girar, el flap como mucho x 0,35 del tope (~12 grados); al frenar, los 35 | `VAINA_FLAP_GIRO` 0,35 | `vaina_flaps.sh` |
| Cables, arco y fuego al mundo con la matriz entera del coche (`mod_coche`: cabeceo, balanceo, suspension; y la del menu), antes que el fuego en el TA, y `vaina_geo` otra vez si cambia la escala | `VAINA_CABLE_MATRIZ` | lineas VCB cada 1 s (error de los extremos frente a sus anclajes en mm, cuadros sin cables) |
| Cables y arco tambien en ELEGIR COCHE (el modelo del menu) | `VAINA_CABLES_MENU` | captura nv_6k |
| Fuego en capas: tinte azul blanco en la boca, halo ambar, llama media y nucleo blanco azulado, largo y brillo con el gas, parpadeo suave (154 vertices; 114 antes) | `VAINA_FUEGO2` | `vaina_flaps.sh` (gas, crucero, freno) |
| Motor por capas: ralenti, medio y alto (bucles de 3,5 s con 0,8 s de fundido del audio del usuario, dos pasadas de `sin_pitidos`), mezclados a potencia constante por velocidad y gas, cada uno con su tono acotado (x 0,85-1,30), el gas +0,06 | `VSF_CAPAS` (y VSFX.DAT de 6 muestras: `tools/vaina_sonido.py --capas`) | registro AICA (`vaina_salida.sh`), espectrogramas |
| Emblema original de la tarjeta (hexagono, dos propulsores con un arco electrico, rayas de velocidad y ARKRETRO con un trazo propio; azules y cian) | `tools/retrocars.py --emblema` (el compilador de Windows lo pasa con --racer) | `python3 -I tools/vaina_emblema.py emblema.png` |

**Medidas de la curva** (OutRun, gas a fondo, volante 0 de 0 a 30 s y 0,5 de 30 a 36 s; vaina 2.15.50 / vaina 2.15.51 /
referencia del modelo 5): con el volante a 0 en las curvas, d4a (la deriva que pide la carretera) de media 10.511 / 220 /
10.337 unidades; la guinada, mediana 1 / 1 / 1 mrad/s (el 62-71 % de los cuadros por debajo de 10; las colas, de 200-260
mrad/s, son los roces y rebotes con el muro). Es decir: el termino d4a se va, pero ya antes no hacia girar el morro en la
mediana; lo que si cambia es que la velocidad no se alinea con la carretera (ass_compulsive_move fuera), y la medida lateral
queda mezclada con los muros (no es concluyente). Con el volante a 0,5: guinada 293 / 176 / 291 mrad/s.

**Cables:** con la matriz entera el error de los extremos frente a sus anclajes de la malla es 0 mm en todas las
muestras (curvas, derrapes, muros, la salida y REINTENTAR). Los cuadros sin cables los cuenta ahora el dibujo (`ta_cabe`
lleno); la cuenta de la primera pasada contaba los pasos de logica sin cuadro dibujado y no valia.

**Musica del usuario (ARKRETRO Neon Coast Overdrive): no hecha en esta revision.** La lista 2 del selector esta llena: sus
tarjetas 14-17 (temas 29-32, MUS70-77) estan ocupadas y `comun/menu.c` / `comun/musica.h` no tienen un tema 33; hace falta
una tarjeta 18 (marca 'TM18' en el quinto campo libre de MUSICA2, `MUSICA_TEMA_EXTRA5`, `N_TEMAS` 33, `DESBLOQ_TEMA` y
`tools/menu_tema.py --sitio 17` con su cuadro del carrusel y su titulo), y no sustituir ninguna de las que hay.

## Rev 2.15.52: el logo del usuario en la tarjeta y la seccion RETROCARS del selector de musica

**Logo del usuario** (`tools/retrocars.py --emblema <png>`; sin el PNG, el emblema de `tools/vaina_emblema.py`, que se
queda de respaldo; el compilador de Windows: `--logo <png>`). Su imagen (la mascota, 1254 x 1254 con alfa) NO va al
repositorio. En la tarjeta de la vaina de ELEGIR COCHE: el logo a la izquierda (34 x 34) y VAINA a su derecha, en un
logotipo de 140 x 34 (`LOGO_EMBLEMA`): 48, 40, 36 y 32 de alto con 192 de ancho no caben en el atlas de 512 x 256 de la
pantalla (en el formato de la tarjeta, el de siempre del atlas). Se reduce con el alfa premultiplicado (sin halo oscuro en
el borde) y el fondo sigue transparente. VRAM: ninguna mas (el mismo atlas). GD: el MENU.DAT crece lo de sus piezas.

**Seccion RETROCARS** (`MUSICA_RETROCARS` en `comun/menu.c`; con 0, las tres listas de la 2.15.51). Con la tarjeta 18
(`tools/menu_tema.py --sitio 17`: tema 33, MUS78 / MUS79, marca 'RC33' en el primer campo libre de MUSICA1) el selector
tiene una cuarta lista, la 3, «MUSICA DE FONDO: RETROCARS» (su rotulo, un cuadro mas del grupo de MUSICA_LISTA en una
textura de MUSICA2), con los temas de los coches de RetroCars y la cancion del usuario: 28 ALL I WANT (el taxi), 30 KNIGHT
RIDER (el Firebird), 31 POWER OF LOVE (el DeLorean), 32 GHOSTBUSTERS (el Ecto-1) y 33 NEON COAST OVERDRIVE (ARKRETRO, con su
logo de caratula). La lista 2 se queda con los suyos (16-27 y 29, SPLASH WAVE REMASTER).
- Los temas no cambian de numero: las listas (`lista_tema`, `RC_TEMAS`) solo dicen en que orden se ven. Lo guardado es el
  numero del tema (`elegido`, la pista de `musica_pista_tema`): las partidas, el desbloqueo y la musica de cada coche
  siguen igual, sin migracion.
- La lista 3 usa el carrusel, la radio y los textos de la lista 2 (sus tarjetas, `lista_tarjeta`); entre tarjetas que no
  son vecinas salta (sin el movimiento) y pone su avance en ese momento.
- R recorre las cuatro listas en ciclo; L (nuevo) hacia atras, tambien con la RETROCARS.
- `tools/menu_tema.py --sitio 17` hace la tarjeta (con `--caratula` el logo del usuario y `--cancion` su cancion: MUS78
  212 s y el avance MUS79 de 26 s, ADPCM de Yamaha a 44,1 kHz, 10,5 MB). El compilador de Windows: `--musica-rc <mp3>`
  (y `--logo`); `tools/musica_frec.py` la pasa a 22 kHz como las otras canciones del Mod. Su cancion no va al repositorio.
- VRAM de MUSICA2: 1200 -> 1250 KB.

**(Rev 2.15.64) COASTAL DRIVE-A**, la sexta: `tools/menu_tema.py --sitio 18 --caratula <imagen> --cancion <mp3>` sobre un MENU.DAT con la
18: tema 34, MUS80 (174,5 s desde la 2.15.65; antes 181) y avance MUS81, a 44,1 kHz (8,4 MB; queda 1,1 MB en el GD), marca 'RC34' en el segundo campo libre de
MUSICA1 (sin ella, la seccion sigue con cinco: `n_rc` en `comun/menu.c`). La caratula es la imagen entera, 128 x 128 en VQ (6 KB). Con
otros 34 KB la lista no cabia en la VRAM del selector (`MUSICA_VRAM_MAX`): el visor de la 18 y la 19 y el rotulo de la seccion van en
VQ, cada uno con su libro (`VISOR_VQ`), y MUSICA2 queda en 1246 KB (antes 1250). La cancion y la imagen son del usuario: no van al
repositorio.
**La septima** (Rev 2.15.71): PULSE BLOSTE KNIGHT, `--sitio 19`: tema 35, MUS82 (198,4 s) y avance MUS83 (26 s desde 1:43), marca 'RC35' en
el tercer campo libre de MUSICA1. Sin ella el selector sigue con seis. MUS78, MUS80 y MUS82 a 29,4 kHz y sus avances a 22,05: 0,5 MB libres.

**Pendiente de la 2.15.51:** el recuento corregido de cuadros sin cables (lo cuenta el dibujo): 0 cuadros sin cables y 0
mm de error en `vaina.sh` con la vaina.

## Rev 2.15.53: cables donde se vea la vaina entera, rotulos de las tarjetas movidas y revision de los coches de RetroCars

- **Cables y arco en los escaparates** (`VAINA_CABLES_ESCAPARATE`; con 0, como la 2.15.52): se dibujan en cualquier cuadro en que
  el coche se dibuje entero (`cables_vaina_ok`, la misma condicion de `coche_dibuja` con `mod_coche`): ELEGIR COCHE, el Salon, el
  frontal de OUTRUN2SP, el final y la atraccion. Con la matriz entera del coche (`VAINA_CABLE_MATRIZ`) y `vaina_geo` al cargar el
  modelo o al cambiar la escala; los cables se piden al TA antes que el fuego. Busqueda: la vaina solo puede salir en ELEGIR COCHE
  (el Salon no la tiene, OUTRUN2SP no la ofrece, la atraccion y la presentacion son del Firebird, `FICHA_INI` 12, y el final es
  de OUTRUN2SP), asi que fuera de ELEGIR COCHE y la carrera no hay donde verla todavia.
- **Rotulo de las tarjetas movidas** (`tools/menu_tema.py --sitio 17`, `ROTULO_MOVIDAS`): ALL I WANT, KNIGHT RIDER, POWER OF LOVE y
  GHOSTBUSTERS llevan el rotulo pequeno de la seccion RETROCARS en lugar del de la lista 2 (el mismo sprite que la 18, centrado
  igual); `--quita` lo devuelve.
- `--quita` de la 18: todas las tablas (texturas, sprites, grupos, piezas, usos, pantallas, tramos) quedan iguales a las de
  antes; el fichero queda 32 bytes mas largo por el relleno a 32 bytes del bloque MNU2 (`menu_musica.Dat` lo lee con el relleno y
  lo vuelve a rellenar al escribir): no cambia nada de lo que se lee.
- **Revision de los coches** (`tools/prueba/coche_revision.sh`, binarios -DPRUEBA_COCHES_TODOS y -DPRUEBA_FIN=500): cada coche en
  ELEGIR COCHE, en OUTRUN (salida, gas, giros, freno, X, la vista Y, un cambio de etapa) y la salida de C2C. Resultados en el
  informe de la revision y en la hoja53.

## Rev 2.15.54: la seccion RETROCARS solo con sus temas, el derrape de la vaina y el cuadro naranja del propulsor

**Seccion RETROCARS (lista 3 del selector de musica).** Hasta la 2.15.53 la lista 3 reutilizaba el carrusel y la radio de
la lista 2 (`MUSICA_L2` / `MUSICA_T2`): se veian la fila de 18 puntos de la lista 2 y, al saltar entre tarjetas, las de
otros temas; el aleatorio (Y) sorteaba entre los temas 0..26 en cualquier lista. Ahora:

- `tools/menu_tema.py --sitio 17` anade al MENU.DAT un carrusel y una radio propios (`MUSICA_L3` / `MUSICA_T3`,
  `pon_l3`, `L3_CARRUSEL`): las cinco tarjetas de los temas 28, 30, 31, 32 y 33 (copias de las piezas quietas de las
  tarjetas 12, 14-17 de la lista 2), cinco puntos con el del tema encendido, `ENTRA`, `TEMAj` y `MUEVEj(j+1)`. `--quita`
  lo quita (las tablas vuelven a ser las de antes; comprobado tabla a tabla).
- `comun/menu.c` (`MUSICA_RC_L3`, 1 por defecto; 0 = como la 2.15.53): la lista 3 usa ese carrusel si el MENU.DAT lo trae
  (`l3_ok`), da la vuelta (derecha en el ultimo va al primero; izquierda en el primero, al ultimo) y el aleatorio solo
  sortea `RC_TEMAS`. La lista 2 no cambia. Los numeros de tema no cambian (el guardado sigue igual).
- Prueba (`musica_retrocars.sh` con `VUELTA=1 ALEATORIO=1`): la pasada completa a la derecha (5 tarjetas), la vuelta del
  4 al 0 y del 0 al 4, toda la lista a la izquierda; dos Y reales (temas 33 y 30) y 80 sorteos de prueba en el registro
  (28 x12, 30 x23, 31 x11, 32 x15, 33 x19: ningun otro tema).

**Derrape de la vaina.** Desde la 2.15.51 la vaina pone d4a (la deriva que pide la curva de la carretera) a 0 siempre, y
con ella el derrape de OutRun no se sostiene: se mete y se endereza en 0,3 s. Medido con `tools/prueba/vaina_derrape.py`
(nuevo: los derrapes de las lineas VNC, |deriva| >= 6 grados seguido, para cualquier coche) sobre `vaina_deriva.sh`:

| Variante | derrapes por pasada | km/h al entrar | duracion media | deriva max |
|---|---|---|---|---|
| antes (2.15.53, `VAINA_SIN_CURVATURA 1`), 2 pasadas | 1,5 | 128 | 0,33 s | 27,7 |
| modo 2 (d4a y `ass_compulsive_move` en el derrape), 1 pasada | 4 | 112 | 0,33 s | 22,1 (2 con choque) |
| **modo 3 (d4a solo en el derrape), 2 pasadas** | **6,5** | **163** | **0,48 s** | **26,6** |
| Ferrari (`-DPRUEBA_VAINA_FERRARI`), 1 pasada | 8 | 188 | 0,36 s | 25,2 |

`VAINA_SIN_CURVATURA` pasa a 3: dentro del derrape (d36 > 0) la vaina tiene la d4a de siempre (como el Ferrari); fuera,
0 como en la 2.15.51; `ass_compulsive_move` (la rectificacion que el usuario rechazo) no se aplica nunca. El modo 2
(tambien la alineacion dentro del derrape) queda detras del interruptor y no se elige (dos choques en su pasada). 1 =
la 2.15.51-53; 0 = como cualquier coche. Humo y marcas siguen quitados. Sin vaivenes de guinada en ninguna variante.
Las pasadas son pocas (el trafico cambia en cada una); es una medida orientativa, no estadistica.

**Cuadro naranja detras del propulsor.** No es el fuego de la demo: con `VAINA_FUEGO2=0` sigue. Son las mallas 42 y 43 de
cada motor del modelo del disco (texturas 116 y 117, RGBA32 de 32x32 con alfa: la llama y el destello de la tobera; la
43 es un cuadro plano de 0,45 x 0,45 mirando hacia atras). El disco las dibuja translucidas, pero no llevan la marca de
alfa de la malla y el conversor las mandaba a la lista opaca: el cuadro con textura. `tools/conv_vaina.py
--fuego-disco` (`FUEGO_DISCO`): `translucido` (por defecto: a la lista 2 con su alfa), `quita` (fuera; queda el fuego de
la demo) u `opaco` (la 2.15.53, mismo COCHE09L.DAT byte a byte). Solo cambia el conversor; los datos del disco siguen
fuera del repo.

**Medidas (binario de prueba, Flycast, una pantalla Xvfb por Flycast):** los 5 coches con `coche_revision.sh` en OUTRUN
(Firebird ficha 12, DeLorean 10, Ecto-1 11, taxi 7, vaina 9) y la vaina en C2C: 0 "Out of memory", 0 asserts, "VOZ:
VOCES.DAT, 35 muestras". RAM libre: arranque 565 K, menu 577-614 K, carrera OUTRUN 775-812 K, C2C 652 K. Binario de
serie: .text hasta 0x8c0d3c44 (956 bytes libres antes de .init, 0x8c0d4000), sello del credito bien, pytest 157 bien /
15 saltadas. GD: 11,1 MB libres.

## Rev 2.15.55: hueco cabina-propulsores x 0,85, derrape de la vaina, aceleracion +10 % y rotulos RETROCARS legibles

Pedidos del usuario: «reducir la distancia entre vaina y propulsores un 15 %, mejorar el derrape, aumentar aceleracion un 10 %,
en el selector de musica las letras verdes son ilegibles». Todo detras de un interruptor (1 / valor nuevo por defecto; 0 = la
2.15.54). Probado solo en Flycast (y la aceleracion tambien en el banco del PC). Hoja: hoja55.png (fuera del repositorio).

| Cambio | Interruptor | Prueba |
|---|---|---|
| Hueco x 0,85 (la del disco 2,11 -> 1,48 -> 1,26 m; la de serie 1,50 -> 1,05 -> 0,89 m) | `VAINA_HUECO_85` (`VAINA_CABINA_CERCA` 0,70 x 0,85) | `vaina_hueco.sh` (menu, exterior, vistas Y), `vaina.sh` (VCB) |
| Derrape de la vaina | `VAINA_DERRAPE` 7 (`or2_entrada_t.derrape`, `derrape_vaina` en `comun/or2_fisica.c`) | `vaina_derrape.sh` + `vaina_derrape_vnd.py` (lineas VND, `-DPRUEBA_DERRAPE_TRAZA`), `vaina_deriva.sh` |
| Aceleracion +10 % | `VAINA_ACEL` 1,10 (`or2_entrada_t.par_k`) | `tools/c/prueba_fisica` (`PAR_K`), `vaina_acelera.sh` (`-DPRUEBA_ACELERA`) |
| Rotulos RETROCARS | `tools/menu_tema.py --rotulo-rc original` (por defecto; `contorno`, `verde` = 2.15.54) | capturas de `musica_retrocars.sh` x2 |

**Hueco.** Todo sale de `VAINA_CABINA_CERCA`: la traslacion de la cabina en `vaina_matrices` (y con ella los anclajes de los
cables, la sombra y el menu) y `vaina_marcas` (la camara exterior va `VAINA_CAM_D` detras de la cola de la cabina ya
recolocada; la primera persona, en el medio del hueco). El pendulo gira en la bisagra y su largo (`VAINA_L`) no depende del
hueco; la colision no lo usa. `vaina.sh`: error de los cables 0 mm en 94 muestras y 0 cuadros sin cables. Sin intersecciones en
las capturas (ELEGIR COCHE, exterior recto y girando, las cuatro vistas Y).

**Derrape.** Con las trazas cuadro a cuadro (VND: volante, gas, freno, d36, d46, d48, d4a, s4e, guinada, km/h, deriva, rebote)
se vio que con el gas a fondo (un boton digital: 255) el derrape de OutRun (`d36`) no arranca nunca con el toque de freno, ni en
la vaina ni en el Ferrari: RearGripCtrl lo pide con el gas por debajo de 250. Los «derrapes» medidos hasta la 2.15.54 eran el
deslizamiento del volante. Y cuando arranca, con el volante a fondo la deriva crece sin tope (trompo, 55-113 grados). Ahora,
solo la vaina (`e.derrape`, 0 en los demas coches):
- bit 1, entrada: el toque de freno por encima de ~57 km/h con el volante girado (antes o hasta 20 cuadros despues) arranca el
  derrape aun con el gas a fondo;
- bit 2, angulo y sosten: dentro, la deriva d46 va a 10 + 15 x (volante hacia el derrape) grados (0,12 por cuadro;
  contravolante: 0, se cierra) y la delantera (d44) va con ella x 1,25, de modo que el radio lo marca el volante; mientras se
  gira hacia el lado del derrape el temporizador no baja de 12;
- bit 4, salida: 18 cuadros en que d46 y d48 se apagan x 0,85 (el morro con la velocidad, no con la carretera);
- bit 8 (no va en la de serie): entrar con el volante a fondo a mucha velocidad; en `vaina_deriva.sh` las curvas y
  contravolantes largos sin freno acababan en derrape y con mas choques.
Fuera del derrape no toca nada (sigue `VAINA_SIN_CURVATURA 3`; sin `ass_compulsive_move`). Humo y marcas, quitados.

| Variante (`vaina_derrape.sh`, 6 toques por pasada) | derrapes | km/h al entrar | perdida | deriva max | trompos | enderezado |
|---|---|---|---|---|---|---|
| 2.15.54, 2 pasadas | 0 de 12 | - | - | - | - | - |
| Ferrari, 2 pasadas | 0 de 12 | - | - | - | - | - |
| A: angulo 8 + 10 sin la delantera, 2 pasadas | 9 de 12 | 118-134 | 35-46 % | 95-113 | 8 | 0,07-0,11 s |
| C: delantera x 1,5, 1 pasada | 5 de 6 | 125 | 24,5 % | 55 | 2 | 0,13 s |
| **elegida (10 + 15, delantera x 1,25), 3 pasadas** | **19 de 18 (6/6, 6/6, 7/6*)** | **152-187** | **3-14 %** | **19-25** | **0** | **0,00-0,07 s** |

(*) una pasada con el bit 8, que se quito despues. Los derrapes duran lo que se gira hacia su lado (1,7-2,2 s en la prueba). Los
vaivenes contados (2-3,3) incluyen el contravolante de las maniobras 3 y 4; sin el, una oscilacion de vuelta al soltar. Hay
rebotes contra el muro en 2-4 de cada pasada (el volante a fondo 1-2 s seguidos); son pocas pasadas y el trafico cambia: es
orientativo.

**Aceleracion.** Multiplicar el par neto del motor no cambiaba nada (lo limitan el embrague y el agarre). `par_k` multiplica el
empuje de las ruedas motrices cuando tiran a favor de la marcha (el «empuje por marcha» del original). Banco (modelo 5, recta):
0-100 4,22 -> 3,87 s (-8,3 %), 0-200 9,73 -> 8,89 s (-8,6 %), 0-250 14,25 -> 12,89 s (-9,5 %), punta 300,5 km/h igual (limitador
en 6a). Flycast (`vaina_acelera.sh`): 0-100 4,1 -> 3,7 s; el 0-200 no es limpio por las curvas del recorrido. VSFX igual.

**Rotulos.** `--rotulo-rc original`: MUSICA DE FONDO:RETROCARS con las letras del rotulo MUSICA DE FONDO: OUTRUN2 del propio
MENU.DAT (con su acento; RETROCARS con sus R, E, T, O, C, A, S), sacadas al generarlo, en verde oscuro (0, 120, 56; ~5:1 sobre
el blanco), sin contorno como los del original. Vale para el rotulo de la lista 3 y el de las tarjetas (las 4 movidas y la 18).
`--quita` deja las mismas tablas con las tres opciones.

**Medidas:** los 5 coches con `coche_revision.sh` (y la vaina en C2C): 0 Out of memory, 0 asserts, 35 muestras de VOZ; RAM libre
arranque 574 K, menu 586-622 K, OUTRUN 784-820 K, C2C 661 K. `.text` hasta 0x8c0d38c4 (1852 B libres: `traf_inicia`,
`curso_lee`, `coches_lee` y `robot_lee` pasan a FRIO, codigo de una vez por carrera o al arrancar). Sello bien, pytest 158 / 14.

## Rev 2.15.56: el estado del derrape de la vaina se reinicia en cada carrera

`derrape_vaina` (comun/or2_fisica.c, 2.15.55) guardaba su estado (fuerte, sale, antes, lado, toque) en variables static
que solo bajaban el rebote y la grua: pasaban de una carrera a la siguiente, del cambio de etapa y del cambio de coche.
Con `VAINA_DERRAPE_RESET 1` (comun/or2_fisica.h, por defecto) el estado va en el coche (`or2_coche_t.dv[5]`), asi que
`or2_inicia` (que llaman `or2_coloca` en cada salida, el reinicio y tras elegir otro coche) lo deja a cero. En el cambio
de etapa, `or2_derrape_reinicia(&fis, 0)` quita solo lo pendiente (el toque de freno y el volante a fondo): el coche
sigue rodando y un derrape en marcha no se corta. Con 0, las static de la 2.15.55. Nada mas cambia.

Prueba: `tools/prueba/vaina_reinicio.sh` (binario -DPRUEBA_VAINA, lineas `VDR salida antes/despues`): primera carrera,
derrape, pausa y ABANDONAR; en la segunda salida el estado traia `lado = -1` del derrape de la primera y tras
`or2_coloca` queda `0 0 0 0 0`. `vaina_derrape.sh` (una pasada con cada interruptor): 6 derrapes con 6 toques en los
dos casos, 147 / 150 km/h, 0 trompos; la perdida y la duracion cambian con los choques del trafico (2 / 4). Los 5 coches
con `coche_revision.sh` y la vaina en C2C: 0 "Out of memory", 0 asserts, "VOZ: VOCES.DAT, 35 muestras"; RAM libre
arranque 565 K, menu 577-614 K, OUTRUN 775-812 K, C2C 652 K. .text 1692 bytes libres; sello bien; pytest 157 / 15.

## Rev 2.15.57: la vaina conduce y derrapa como el DeLorean

El usuario probo la 2.15.56 en su Dreamcast: con el derrape de la 2.15.55 (VAINA_DERRAPE 7) la vaina era injugable. Pide
que derrape igual que el DeLorean (ficha 10). `VAINA_FISICA_DELOREAN 1` (demo/main.c, por defecto): la vaina toma la
columna de fisica de PARAM.DAT del modelo de `VAINA_FICHA_FISICA` (10, el DeLorean) y en `coche_paso` no lleva nada suyo:
`VAINA_SIN_CURVATURA`, `VAINA_DERRAPE` y `VAINA_ACEL` quedan sin efecto. Lo medido: la vaina (modelo 5) y el DeLorean
(modelo 11) ya usaban la misma columna (la 5, traza `FISICA:` con -DPRUEBA_VAINA); lo que cambiaba la conduccion eran
esos ajustes propios. Sigue lo suyo: `fpar.modelo` (su forma contra el trafico), lo visual, la camara, el pendulo (solo
visual) y el sonido. Ademas, por defecto, `VAINA_DERRAPE 0` (el 7 sigue en el codigo, detras del interruptor) y
`VAINA_ACEL 1,0` (1,10 = +10 % de la 2.15.55; el usuario decide). Con 0 el interruptor nuevo vuelve a la 2.15.56 con
esos dos valores.

Medido en Flycast (una pasada de cada; el trafico cambia en cada una): aceleracion identica (punta 234, 0-100 en 3,0 s,
0-200 en 17,8 s los dos). Derrapes (`vaina_derrape.py`): `vaina_derrape.sh` 7 / 4 (vaina / DeLorean), 144 / 129 km/h,
0,56 / 0,50 s, deriva maxima 25,9 / 35,4; `vaina_deriva.sh` 11 / 3, 0,38 / 0,73 s, deriva maxima 27,0 / 27,0; 0 trompos.
Las diferencias son del trafico (no hay ninguna diferencia de fisica en la entrada). El derrape de OutRun (d36) no
arranca en ninguna con el gas a fondo (lo que se mide es el deslizamiento). La prueba con volante parcial
(`-DPRUEBA_VOLANTE_FIJO` + `-DPRUEBA_TOQUE_FIJO`, `tools/prueba/vaina_analogico.py`) no sirvio: daba lo mismo con 0,3 y
0,6 (el gancho no llega a aplicar el freno ni el volante en esa ventana; sin revisar). Los 5 coches y la vaina en C2C: 0
"Out of memory", 0 asserts, VOZ 35; RAM libre arranque 565 K, menu 577-614 K, OUTRUN 775-812 K, C2C 652 K. .text 1724
bytes libres; sello bien; pytest 157 / 15.

## Rev 2.15.58: el turbo volador de la vaina y su claxon

**Vuelo** (`VAINA_TURBO_VUELO 1`, demo/main.c; 0 = la 2.15.57; el turbo guiado de antes, `VAINA_TURBO`, sigue en el
codigo). La vaina usa el turbo boost del DeLorean con su vuelo largo: `bst_ban()` le da `KIT_SALTO | KIT_DELOREAN`, asi
que tiene la barra (se carga como la del DeLorean: derrapes y rebufo), X (el claxon) despega con la barra llena y vuela
`VAINA_VUELO_T` = 10 s (el DeLorean, `BOOST_HOVER_T` = 20) con la fisica de carretera, los muros y los limites como el
DeLorean y sin chocar con el trafico; al tocar, chispas en las cuatro ruedas (`chispa_suelo`), `sfx_golpe` y el golpe de
camara, tambien en la camara propia de la vaina (que ahora sube con el vuelo). Solo en OUTRUN, como el DeLorean (el turbo
boost no va en COAST 2 COAST). Medido con `tools/prueba/vaina_vuelo.sh` (-DPRUEBA_BOOST=1 o 3, -DPRUEBA_BOOST_T=5,
-DPRUEBA_VOLANTE; lineas `VUELO:`): 7 vuelos de 9,97 a 10,50 s, 0 golpes en el aire, la vaina a 4 m (camara de lado,
-DPRUEBA_BOOST_LADO). Sin medir: pasar justo por encima de un coche (en las pasadas, 0 coches a menos de 2 m de lado:
con el piloto la vaina se va hacia un lado en el aire y el trafico de la salida es escaso).

**Claxon** (`VSILB.DAT`, formato DLS1, hasta 6 muestras; `tools/vaina_silbidos.py`): con `--audio` los silbidos se cortan
de un audio del usuario por sus propios silencios (0,3 a 1,5 s, fundidos de 12 ms, mono 16 kHz, sin filtros); ese audio y
su VSILB.DAT no van al repositorio (programa de Windows: `--vaina-silbidos`). Sin audio, seis silbidos sintetizados
(tonos de FM en escalones, barridos y trinos: diseno propio). Cada X suena el siguiente; con la barra llena el mismo X
despega. AICA: 42 KB los cortes del usuario; libre tras VSFX, VSILB y DLSFX 524 K. Los otros coches con
`coche_revision.sh` y la vaina en C2C: 0 "Out of memory", 0 asserts, VOZ 35; RAM libre arranque 564-565 K, menu
577-614 K, OUTRUN 775-812 K, C2C 650-652 K. .text 1404 bytes libres; sello bien; pytest 157 / 15; GD 11,1 MB libres.

## Rev 2.15.59: correcciones de la 2.15.58 (taxi en OUTRUN2SP, sonido y barra del vuelo, volumen y hueco)

Todo detras de interruptores (demo/main.c y comun/vaina.h), sin borrar lo anterior:

- `SP_TAXI_GIRO 1`: en Elige coche de OUTRUN2SP el taxi (ficha 7) salia con el morro a la derecha; ahora la camara del menu da
  media vuelta solo para el en OUTRUN2SP y queda con el capo a la izquierda como el DeLorean, el Firebird y el Ecto-1. El
  modelo no se toca. La miniatura del carrusel ya miraba como las demas.
- `VAINA_VUELO_SONIDO 1`: con la vaina no se carga DLSFX.DAT y `dls_toca` no suena (ningun sonido del DeLorean). El vuelo
  suena con las capas de su motor (VSFX.DAT, de vaina_usuario.mp3): despegue de 1,5 s con la capa alta y el tono subiendo,
  vuelo con mas tono y un vibrato de 5 Hz, y al tocar `sfx_golpe` (el golpe generico del juego) y el motor de siempre. Con
  -DPRUEBA_VAINA, lineas `VSF: vuelo fase 1/2/0`.
- `VAINA_VELO_VUELO 1`: la barra del turbo boost suelta (cuadritos amarillos) no se dibuja con la vaina; en su lugar, 30
  segmentos en el borde de su velocimetro (carril oscuro y filo), cian al cargar, barra y filo parpadeando en blanco cuando
  esta llena y se puede despegar (LISTO), y cian palido vaciandose durante los 10 s del vuelo. Fuera, la barra de dentro del
  turbo viejo (con `VAINA_TURBO 0` no servia).
- `VSF_NIVEL 1,8`: el volumen de las capas en el AICA (+5 dB; el canal no pasa de 255). Medido con `tools/vaina_niveles.py`:
  las muestras de la vaina (RMS -14 a -17 dBFS) ya estaban al nivel de las del DeLorean y el Ecto-1 (-14 a -20); lo bajo era
  la mezcla. Mezcla offline a 200 km/h: RMS -16,9 -> -12,1 dBFS, pico -5,1 -> -0,3 (sin recorte); en vuelo, -15,4 -> -13,9
  (el techo de 255 limita la subida). Ningun sonido de otro coche.
- `VAINA_HUECO_72 1`: el hueco cabina-propulsores otro 15 % menos (x 0,85 x 0,85 sobre el de la 2.15.49: ~1,07 m la del
  disco). Cables, arco, sombra, menu y camaras se recolocan solos; `vaina.sh`: 0 mm de error y 0 cuadros sin cables.

Pruebas: `tools/prueba/sp_coche.sh` (nuevo), `vaina_vuelo.sh`, `vaina_hueco.sh`, `vaina.sh`, `coche_revision.sh`. .text 1052
bytes libres (FRIO en `meta_juego_paso`, `traf_abre`, `ruta_recentra` y `coche_suelta`); sello bien; pytest 157 / 15.

## Rev 2.15.60: el claxon silba siempre, la tarjeta del taxi en OUTRUN2SP y el despegue de la vaina

- **Claxon** (`VAINA_SILBIDO_SIEMPRE 1`): el silbido no sonaba con la barra llena ni en vuelo. Con la barra llena (o en el aire)
  X pasa a ser el boton del salto y `bst.x_retiene` deja `bocina_x` a 0; el silbido iba con `bocina_x` (asi desde la 2.15.58).
  Ahora sale de X antes de esa reserva (`vaina_x`). `tools/prueba/vaina_claxon.sh` (X cada 2 s, error si una X no silba):
  OUTRUN 20 X / 20 silbidos (5 en el suelo, 3 al despegar, 12 en vuelo); COAST 2 COAST 20 / 20 (en C2C no hay vuelo). Traza
  de prueba permanente: `VSILB: silbido k canal c (fase, modo)` y `VSILB: X sin silbido`.
- **Taxi en OUTRUN2SP**: la miniatura del carrusel (la tarjeta CRAZY TAXI) tenia el coche mirando a la derecha.
  `tools/sp_tarjetas.py --voltea-taxi` (sobre el SPFE.DAT ya hecho; dato del usuario, fuera del repositorio) voltea solo el
  dibujo del coche: el fondo de cada fila sale de la mediana de los lados y el coche se vuelve a poner volteado en su recuadro.
  El coche grande de esa pantalla gira (como todos): `SP_TAXI_GIRO` lo deja en la misma fase que los demas.
- **Despegue** (`VAINA_DESPEGUE_SFX 2`, variante `VAINA_DESPEGUE_VAR 0`): VDESP.DAT de `tools/vaina_despegue.py` con la grabacion
  del motor y los silbidos del usuario (A potente, B limpia, C con mas silbido; 1,6 s; motor subiendo de tono con filtro que se
  abre, golpe de empuje saturado, un silbido encima y la cola fundida con el motor de vuelo). Suena en el canal de las sueltas
  de VSFX; el silbido del claxon va en el suyo. El motor pasa al tono de vuelo en 0,3 s. Sin el aviso del menu al despegar.
  1 = el de la 2.15.59; 0 = nada.
- **La vaina en OUTRUN2SP: no hecha.** El SPFE.DAT del disco ya esta compactado (tools/retrocars.py, desde la 2.15.41) a las 4
  tarjetas de los coches con hueco: las de los huecos 4..9 no se dibujan y sus sprites apuntan a un texel vacio, y el fondo de
  tarjeta que usa retrocars_graf sale de las de los Ferrari, que ya no estan. Hace falta el SPFE.DAT original del disco del
  usuario (el camino del programa de Windows) o rehacer el atlas a mano.

.text 1052 bytes libres (FRIO en `salida_juego_paso`, `pt_bonus_etapa`, `col_en_hueco`, `traf_tap_arbol` y, por excepcion,
`vsf_paso`: la mezcla de sonido de la vaina, una vez por cuadro, sin dibujo ni fisica). Sello bien; pytest 157 / 15.

## Rev 2.15.61: la vaina en OUTRUN2SP y las cinco tarjetas con una sola plantilla

- **Tarjetas desde el SPFE.DAT original** (`tools/sp_tarjetas.py --desde-original <SPFE.DAT original> <salida> --datos <dir>
  --menu <MENU.DAT> [--mapa-y-records]`): parte siempre del original (con las tarjetas de los Ferrari) y monta con
  `retrocars_graf.spfe` (el metodo de la 2.15.41: el atlas compactado) las de los coches de `tools/retrocars.py` con hueco:
  taxi, DeLorean, Firebird, Ecto-1 y vaina, con la misma plantilla (marco y fondo del original, rotulo naranja de una linea,
  el coche en 3/4 mirando a la izquierda). `SP_TAXI_PLANTILLA`: la del taxi tambien (antes la suya: rotulo enorme y el coche
  cortado), su foto sin el taxista ni el volante (`foto(..., sin_piezas=(1, 2, 3))`) y el rotulo CRAZY TAXI.
  `retrocars_graf.foto_vaina`: la vaina con la cabina en el hueco de ahora (`VAINA_CERCA`), los dos cables y el arco.
  `SP_VAINA` (tools/retrocars.py): la vaina en el hueco 4. Con `--mapa-y-records`, RUTASP.DAT y RANKSP.DAT de `--datos` con
  los coches de ahora. Idempotente (mismos bytes si se repite). `--voltea-taxi` (el de la 2.15.60) ya no voltea dos veces
  (`retrocars_graf.mira_a_la_izquierda`: los pilotos rojos a la derecha de la carroceria).
- **Programa de Windows** (`windows/outrun_taxi.py sp_cinco`): con `--spfe-original RUTA` (o `<trabajo>/spfe_original/SPFE.DAT`)
  hace lo anterior sobre los datos; sin el original avisa y deja el SPFE.DAT de 4 tarjetas (la vaina no sale en SP).
- **Juego** (`SP_VAINA` en comun/fsp.c): la vaina (modelo 5) sale en el carrusel si SPFE.DAT trae su hueco (sin su tarjeta el
  hueco es 0xFF y no sale); con 0, nunca. En carrera de OUTRUN2SP (variante 1) funciona como en OUTRUN: fisica del DeLorean,
  silbidos, motor, despegue, velocimetro y vuelo (hay SALTO.DAT en sus etapas).

**Probado aqui con un SPFE.DAT original SINTETICO** (`tools/prueba/sp_original_sintetico.py`: el del disco de 4 tarjetas con 6 de
relleno; no es el del usuario). El disco 2.15.61 lleva el de 4 tarjetas; la vaina sale en SP cuando el usuario monte su disco con
el programa de Windows y su SPFE.DAT original. En Flycast con el de prueba: las 5 tarjetas, la vaina elegida en OUTRUN2SP, salida,
cambio de etapa y final; claxon 20 X / 20 silbidos (6 en el suelo, 6 al despegar, 8 en vuelo) y dos vuelos de 9,97 s.
pytest `test_sp_tarjetas.py`: 5 tarjetas en su sitio sin pisarse, el modelo de cada hueco, idempotente y sin original se queda
en 4. RAM libre en SP 486-551 K; VRAM del frontal 1824 K libre. .text 1052 bytes: `vsf_paso` sigue en -Os (sin margen para
quitarlo).

**El disco 2.15.61 ya trae las 5 tarjetas** (segunda entrega): SPFE.DAT de 5 compactado a 512x256, hecho con `--desde-original`
sobre el original reconstruido del SPFE.DAT de 4 tarjetas del propio disco, `--vaina-disco` (rotulo VAINA en el panel y los
records) y `--conserva-de` con el de 4 (DeLorean, Firebird y Ecto-1 copiadas pixel a pixel: 0 distintos); RUTASP.DAT y RANKSP.DAT
con la vaina. La tarjeta de la vaina: `foto_vaina` en 3/4 mas de frente (-155 grados, elevacion 18) para que entre entera y
llene como las demas, a 6x y reducida con Lanczos. `SP_VAINA_CAM 0,62` (demo/main.c): la camara de Elige coche de OUTRUN2SP mas
cerca de la vaina (alli salia pequena y lejos). Con el binario de serie y el disco final en Flycast: 5 tarjetas, la vaina elegida,
la salida y el cambio de etapa. Sin capturar: el mapa de la ruta y los records con la vaina (no se llego a la meta en la prueba).

### Pasos del usuario
1. Sacar SPFE.DAT del disco ORIGINAL del juego (el de antes de RetroCars, con las tarjetas de los Ferrari).
2. Montar el disco con el programa de Windows y `--spfe-original <ese SPFE.DAT>` (o dejarlo en `<trabajo>/spfe_original/`).
3. En OUTRUN2SP, Elige coche: cinco tarjetas; la quinta, VAINA RC.

## Medidas en Flycast

`tools/prueba/vaina.sh` (binario `-DPRUEBA_VAINA`: lineas `VNA` cada 0,1 s) y `tools/prueba/vaina_mide.py`. Modo
OUTRUN, PALM, gas siempre, giros de 0,3 / 1 / 2 / 3 s a cada lado, un derrape a cada lado (toque de freno de 0,15 s con
el volante), 5 s a la izquierda (fuera) y el turbo.

Despues (vaina de serie, Rev 2.15.45):

| Giro | km/h | min | perdida | salidas | margen (m) | recupera (s) | muro | cabina (cm) | hacia fuera | angulo | vaivenes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| izq 0,3 s | 168 | 168 | 0 % | 0 | 2,43 | 0 | 0 | +28 | si | 6,3 | 0 |
| der 0,3 s | 236 | 236 | 0 % | 0 | 3,18 | 0 | 0 | -50 | si | 11,3 | 1 |
| izq 1 s | 300 | 261 | 13,0 % | 0 | 2,58 | 0 | 0 | +50 | si | 11,5 | 1 |
| der 1 s | 307 | 261 | 15,0 % | 0 | 2,27 | 0,4 | 0 | -42 | si | 9,6 | 1 |
| izq 2 s | 301 | 261 | 13,3 % | 0 | 2,27 | 0 | 0 | +65 | si | 14,9 | 1 |
| der 2 s | 297 | 297 | 0 % | 0 | 3,28 | 0 | 0 | -51 | si | 11,7 | 1 |
| izq 3 s | 302 | 300 | 0,7 % | 0 | 0,96 | 0 | 0 | +66 | si | 15,0 | 2 |
| der 3 s | 301 | 258 | 14,3 % | 0 | 3,28 | 0 | 0 | +59 | no (*) | 13,5 | 1 |
| derrape izq | 300 | 297 | 1,0 % | 0 | 3,70 | 0 | 0 | +59 | si | 13,4 | 2 |
| derrape der | 302 | 297 | 1,7 % | 0 | 2,85 | 0 | 0 | -47 | si | 10,6 | 1 |
| 5 s izq (fuera) | 302 | 300 | 0,7 % | 0 | 1,84 | 0 | 0 | +60 | si | 13,7 | 1 |

(*) al soltar, la carretera seguia girando al otro lado: el maximo de la ventana es del vaiven de despues.
La vaina del disco da lo mismo (0 salidas, perdida maxima 12,6 %, 0 muros; tabla en el informe de la revision). La
cabina vuelve en 0,8-1,4 s con 1 o 2 vaivenes. Turbo: 400 km/h. RAM en carrera 799 K (serie) / 794 K (disco).

Antes (la vaina de la version del usuario, mismas pulsaciones; sin lineas VNA, medido en las capturas): en los giros
de 0,3 s izquierda y de 2 y 3 s a cada lado sale a la arena o a la hierba; en las curvas baja a 177-236 km/h desde
257-268; punta ~270.

Pendiente: en esta medida los toques de freno no dispararon el derrape de OutRun (`fis.temporizador` a 0 en todas las
muestras, deriva maxima 9,7 grados): el derrape existe (es el de or2_paso) pero con el agarre x 1,18 hace falta mas
freno o mas giro que en los coches; no esta medido.

### La deriva al corregir el rumbo (Rev 2.15.46)

`tools/prueba/vaina_deriva.sh` (binario `-DPRUEBA_VAINA`: lineas `VNF` CADA CUADRO con el rumbo de la velocidad y del
morro respecto a la carretera, la deriva, la guinada, el volante, el temporizador del derrape, los km/h, el giro de la
carretera y la cabina) y `tools/prueba/vaina_deriva.py`. Modo OUTRUN, PALM, gas siempre: curva y contravolante (1 s a un
lado y 0,5 s al otro), soltar tras 1,5 s de curva, eslalon (4 x 0,4 s), cambio de carril (0,3 + 0,3 s) a cada lado y un
derrape con freno y volante a cada lado. Enderezado: s desde que se suelta el volante hasta que la deriva queda por
debajo de 1,5 grados 0,2 s seguidos; sobrepaso: la deriva maxima del signo contrario tras soltar; eses: cambios de signo
de la deriva (de mas de 1 grado) tras soltar.

Antes (2.15.45, vaina de serie):

| Maniobra | km/h | deriva al soltar | deriva max | enderezado (s) | sobrepaso | eses | vaivenes de guinada | derrape (cuadros) | salidas | perdida |
|---|---|---|---|---|---|---|---|---|---|---|
| contravolante izq. | 169 | +3,7 | 4,9 | 0,18 | 0,1 | 0 | 1 | 0 | 0 | 0,0 % |
| contravolante der. | 289 | -9,1 | 9,7 | 0,33 | 0,8 | 0 | 1 | 0 | 0 | 0,0 % |
| soltar tras curva izq. | 313 | -6,9 | 10,1 | 0,23 | 0,4 | 0 | 1 | 0 | 0 | 4,2 % |
| soltar tras curva der. | 301 | +6,5 | 9,9 | 0,22 | 0,3 | 0 | 1 | 0 | 0 | 0,3 % |
| eslalon | 301 | +6,9 | 23,9 | 0,95 | 1,0 | 1 | 2 | 0 | 0 | 0,0 % |
| carril izq. | 308 | -5,6 | 9,6 | 0,47 | 6,0 | 1 | 1 | 0 | 0 | 2,6 % |
| carril der. | 300 | +0,3 | 21,5 | 1,15 | 21,5 | 0 | 2 | 0 | 0 | 0,0 % |
| derrape izq. | 302 | -5,2 | 6,1 | 0,23 | 0,3 | 0 | 1 | **0** | 0 | 3,3 % |
| derrape der. | 301 | +5,8 | 6,2 | 0,25 | 0,3 | 0 | 1 | **0** | 0 | 2,0 % |

Despues (2.15.46, vaina de serie):

| Maniobra | km/h | deriva al soltar | deriva max | enderezado (s) | sobrepaso | eses | vaivenes de guinada | derrape (cuadros) | salidas | perdida |
|---|---|---|---|---|---|---|---|---|---|---|
| contravolante izq. | 101 | +2,8 | 3,0 | 0,15 | 0,0 | 0 | 0 | 0 | 0 | 0,0 % |
| contravolante der. | 196 | -3,4 | 4,2 | 0,17 | 0,0 | 0 | 0 | 0 | 0 | 0,0 % |
| soltar tras curva izq. | 300 | -3,8 | 5,2 | 0,18 | 0,0 | 0 | 0 | 0 | 0 | 0,0 % |
| soltar tras curva der. | 307 | +4,2 | 5,2 | 0,18 | 0,0 | 0 | 0 | 0 | 0 | 2,3 % |
| eslalon | 301 | +5,0 | 5,6 | 0,20 | 0,1 | 0 | 1 | 0 | 0 | 0,3 % |
| carril izq. | 274 | +4,2 | 5,2 | 0,20 | 0,0 | 0 | 0 | 0 | 0 | 0,0 % |
| carril der. | 300 | -2,4 | 5,0 | 0,17 | 0,4 | 0 | 0 | 0 | 0 | 13,0 % (*) |
| derrape izq. | 279 | -29,7 | 29,8 | 0,45 | 2,5 | 1 | 1 | 113 | 0 | 0,0 % |
| derrape der. | 301 | +14,4 | 15,2 | 0,28 | 0,1 | 0 | 1 | 103 | 0 | 2,3 % |

La vaina del disco da lo mismo: enderezado 0,15-0,20 s sin sobrepaso ni eses al soltar o contravolantear, derrapes de
108-114 cuadros que se recuperan en 0,28-0,32 s, 0 salidas. (*) Las perdidas grandes de las dos tandas (13 % aqui, 15 y
37 % en dos maniobras de la del disco) son golpes con el trafico (de 306 a 191 km/h en 0,1 s, sin muro ni salida de la
calzada; el trafico cambia en cada pasada), no de la curva. RAM en carrera 800 K (serie) / 794 K (disco), al arrancar
551 K, "VOZ: VOCES.DAT, 35 muestras", 0 "Out of memory".

(Lo que quedaba pendiente aqui, el tamano de la del disco, su rotulo y la ficha de prestaciones: hecho en la 2.15.48.)
