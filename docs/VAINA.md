# La vaina de carreras (Rev 2.15.45)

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
5. **Derrape.** El de OutRun (`fis.temporizador`), con su disparo y su recuperacion.
6. **Turbo de 20 s guiado** (X): el del taxi (`comun/turbo_taxi.c`) con 16 s de empuje (campo nuevo `empuje`) + 4 de
   caida, hasta 400 km/h, con la guia de los acelerones (`ecto_guia_*`: pasillo duro y atraviesa el trafico, como en la
   2.15.42). La barra (`vaina_carga`) se llena en 70 s con el tiempo, 28 s mas rapido al trazar bien (sin derrape, sin
   muro, en el asfalto, a mas de 180 km/h) y 7 s mas con el rebufo.
7. **Choques** con muros y trafico: los de `or2_choque_muro` y del trafico, como los demas coches.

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

La de persecucion (vistas 2 y siguientes) 2,7 m mas alta y 6,5 m mas atras, mirando 6 m mas adelante y hacia dentro
de la curva (hasta 2,2 m, suavizado): se ven los dos motores y la cabina enteros, tambien con la cabina desplazada al
maximo.

## Velocimetro propio

`tools/vaina_comun.py velocimetro_rgba`: esfera hexagonal oscura de bordes cian, marcas cada 20 km/h, cifras cada 100
(0 a 400), ventana para las cifras; 128 x 128 ARGB4444 (32 KB de VRAM) en el `COCHE09` de las dos vainas (la textura
`kit.rot` de la cola KT2). La demo la dibuja a 176 px abajo a la izquierda, con el anillo de 40 segmentos (cian,
magenta por encima de 330, rojo en el turbo), por dentro la barra del turbo (ambar, parpadea llena) y las cifras con
la fuente del HUD. El tacometro, KMH, la caja y la marcha de OutRun no se dibujan (`hud_estado_t.velo_propio`); el resto
del HUD queda igual.

## Sonido

No se saca nada del disco. Preparado como KITT: `VAINA.DAT` (un `VOZ1` de `tools/kitt_voces.py --vaina` con WAV del
usuario, ids 0x1c0 el turbo, 0x1c1 la salida, 0x1c2 tras un golpe de muro, 0x1c3..0x1c7 al azar cada 25 s trazando
bien) se sube al AICA por trozos solo con la vaina (`sfx_voces_coche_carga`); sin el fichero, el pitido de siempre en
el turbo. La musica, como las demas tarjetas (`tools/menu_tema.py`).

## ELEGIR COCHE y modos

`tools/retrocars.py` lleva la vaina en `COCHES` (ficha 9, modelo 5, origen el sitio 14, logotipo dibujado
«VAINA RC», sin hueco en OUTRUN2SP). Desde la 2.15.45 sabe AÑADIR coches a un `MENU.DAT` ya compactado (discos de la
2.15.40 o posteriores): los coches que ya tiene salen de su sitio, el nuevo con la ficha de prestaciones del Firebird y
su logotipo (192 x 25), y el atlas prueba varios ordenes de empaquetado; SALON, SPFE, TABLERO, RANKSP y RUTASP no
cambian. Se elige en OutRun, Coast 2 Coast, INFARTO y contrarreloj (la misma pantalla). En OUTRUN2SP no: su mapa de la
ruta (RUTASP) solo tiene 4 cuadros de coche que tomar y el frontal pide redibujar sus tarjetas; queda pendiente. Los
records de la vaina salen con el rotulo FERRARI (no hay cuadro para un quinto rotulo en TABLERO/RANKSP).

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
