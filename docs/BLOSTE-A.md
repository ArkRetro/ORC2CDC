# BlosTeam-A (ficha 13; BLOSTE-A hasta la 2.15.63)

(Rev 2.15.64) El coche se llama ahora **BlosTeam-A**: `NOMBRE_BLOSTE` en `tools/retrocars.py` (ELEGIR COCHE, OUTRUN2SP y records) y
`NOMBRE_PLACA` en `tools/conv_bloste.py` (la matricula). El fichero, las opciones (`--bloste-a`) y los interruptores siguen con el nombre
de antes.

(Rev 2.15.62) Una furgoneta negra con la franja, el aleron y las llantas en rojo, focos en el techo y defensa: el coche que el
usuario ha modelado en Blender para su mod. En ELEGIR COCHE es la sexta tarjeta, «BlosTeam-A», con «Diseño: ArkRetro» debajo. El
modelo (Race.glb, Menu.glb, Van.png) es suyo y **no va al repositorio**; aqui solo estan el conversor y el codigo. Visto solo en
Flycast.

## Del GLB al juego (`tools/conv_bloste.py`)

    python3 -I tools/conv_bloste.py <dir con Race.glb, Menu.glb y Van.png> <salida> --ficha 13 --donante <COCHE10.DAT> --param <PARAM.DAT>
    python3 -I tools/v8_sintetico.py <salida>                       # BSFX.DAT (motor) y BARIE.DAT (MODO ARIETE)
    python3 -I tools/retrocars.py <datos> <salida> --vaina-disco --emblema <logo.png> --bloste-a

- 4.746 triangulos, 8.764 vertices en tiras; COCHE13.DAT 572 KB y COCHE13L.DAT 620 KB (Rev 2.15.67). Menu.glb pasa del tope de 11.000
  vertices por coche, asi que el menu usa tambien Race.glb (`--menu-glb` para forzarlo).
- Atlas: sin el logotipo que llevaba en la parrilla y el porton, y «RETROCARS» en la linea de arriba de la matricula.
- Luces de freno (Rev 2.15.64, `pon_freno`): el GLB solo trae las lentes, pintadas, y al frenar no cambiaba nada. Encima de cada lente
  roja de atras (`lentes_freno`: salen del modelo por su casilla del atlas y porque miran hacia atras; las de los costados no cuentan), en
  su plano, 6 mm por fuera y con su tamano, la lente encendida, su centro claro y un resplandor 1,3 veces mayor. Grupo `G_FRENO` de
  CEX2: las enciende `coche_luces` con el pedal, como en los demas coches. 24 vertices mas en tiras y ningun cambio en la demo.
- La pintura va con el mapa de entorno. El GLB saca su color de la paleta del atlas: cada color, su ranura de CEX2 (`PINTURAS`).
- `--param`: el ojo de la vista interior del modelo 4 (`bloste_cabina.OJO`, a 1,80 m).
- Los cristales, en la lista translucida (alfa 0,22; 0,38 hasta la 2.15.66), detras de lo opaco.
- La sombra sale solo de la chapa (`ALTO_SOMBRA`, 9 franjas): con las antenas y los focos dentro, el volumen era mas grande que el
  coche y se veia un recuadro oscuro delante del techo.
- `--bloste-a` anade la tarjeta (sin la opcion, `retrocars.py` da los 5 coches de siempre). Con seis coches el atlas de la
  pantalla no cabe en 512x256 y pasa a 512x512.

## El habitaculo (Rev 2.15.67, `tools/bloste_cabina.py`)

- Los asientos delanteros, el volante y el salpicadero del GLB eran bloques lisos: `quita_interior` los aparta al convertir (el GLB no se
  toca) y en su sitio va una cabina hecha aqui: tablero ancho, cuadro con visera (velocimetro, gasolina, temperatura, aceite y
  bateria), radio, mandos del aire, guantera, tapa del motor entre los asientos y dos asientos de capitan. Atlas de 256x256 dibujado
  por el modulo, sin fotos ni marcas.
- Referencias: el temperatura-velocimetro-gasolina-aceite de una GM serie G de 1983-89 sale de un anuncio de recambios; el resto es la
  distribucion comun de esas furgonetas y las medidas del modelo del usuario. No es copia de ningun cuadro concreto.
- El velocimetro marca de verdad: la aguja es la pieza 3 y gira con la velocidad del HUD (0 a 400 km/h, 225 a -45 grados; en
  `coche_anima_matrices`, `es_bloste`). En la vista interior, aguja y volante van fijos al salpicadero, sin la suspension: con ella la
  aguja se hundia en la esfera y desaparecia. Los otros cuatro relojes son dibujo fijo. El volante es la pieza 1 y gira con la direccion.
- Piloto y copiloto: sin `KIT_OCULTA`, sentados con `ASIENTO` (KT2) y las animaciones de coche cerrado (12, las del Firebird). La
  cabina se mide sobre sus huesos (-DPRUEBA_HUESOS): las manos en el aro y la cadera en el cojin. En la meta siguen sentados.
- Vista interior (pieza 13): solo la franja de abajo, con el velocimetro entero, para dejar ver la pista (pedido del usuario). No
  lleva techo, parasoles, retrovisor ni capo. No dibuja a los ocupantes, como en los demas coches.
- Desde la persecucion no se ve a los ocupantes: los tapan los respaldos y el techo. Si por delante, de lado y en la meta.

## En el juego (interruptores de `demo/main.c`)

| Interruptor | Que hace |
|---|---|
| `BLOSTE_FISICA 1` | la columna de fisica del DeLorean |
| `BLOSTE_V8 1` | su motor: un V8 sintetizado, sin grabaciones (BSFX.DAT, la mezcla por capas de la vaina). El motor de OutRun queda a 0 (`sfx_vuela` 3); el chirrido de las ruedas si suena |
| `BLOSTE_ARIETE 1` | el velocimetro propio, la barra de derrape y el MODO ARIETE |
| `BLOSTE_CAM 0.75f` | la persecucion 0,75 m mas alta y 1,5 m mas atras (el coche mide 2,37 m y tapaba la calzada) y el guion de la salida a 7 m como poco. 0 = la camara de siempre |

### Barra de derrape y MODO ARIETE

- El velocimetro, rojo y negro, es el de la vaina con otra esfera (la primera de las dos texturas de `kit.rot`), con la caja de
  cambios en el hueco de abajo (`velo_propio` 2). Marca km/h.
- La barra va en el borde, como la del vuelo de la vaina (`vvel_borde`, comun a las dos). Se llena con la trasera a mas de 8,4
  grados y mas de 60 km/h, tambien con el gas a fondo y rozando el muro (los trompos de un golpe no cuentan), y con el rebufo que
  senala el HUD: las leyes del turbo boost x `ARIETE_RITMO` (4 s de derrape a 25 grados; 5,7 s de rebufo). No baja sola.
- (Rev 2.15.66, pedido del usuario) Llena, parpadea y espera al boton del claxon (X; en las disposiciones que usan X, B). Con la
  barra llena esa pulsacion no toca el claxon: suena el turbo (BARIE.DAT 0, `v8_sintetico.turbo`). En las misiones de COAST 2
  COAST que piden la bocina, cuenta igual. En la 2.15.62-65 entraba solo y duraba 8 s.
- `ARIETE_T` (20 s), que la barra va descontando, con el aviso «MODO ARIETE».
- Turbo semiguiado: el aceleron del taxi (`turbo_taxi`, 400 km/h de velocimetro: sube en 3 s y cae en los 4 ultimos) con la guia
  comun (`comun/ecto.h`): la furgoneta sigue la carretera sin salirse y el volante la lleva de lado a `ARIETE_LATERAL` (7 m/s;
  los demas, 4). No se aparta del trafico, al reves que los demas. Si un golpe corta el turbo, vuelve hasta el final del modo.
- Halo (`ariete_halo`): una cupula rojiza translucida delante del morro, que late y parpadea en los 2 ultimos segundos. 204
  vertices sin textura (nada en la VRAM). En la vista interior queda en un tinte suave.
- En el modo, un coche del trafico tocado desaparece (`ariete_toca`, desde `traf_choques`) con un destello, chispas y una explosion corta (Rev 2.15.67, `v8_sintetico.explosion`, en canal propio), sin
  reaccion ni cambio de velocidad del jugador. Su plaza queda libre y `traf_aparece` abre otro mas adelante, como siempre.
- Los rivales y los coches de las misiones (`t->rc`, `t->ha`) no desaparecen, para no romper las misiones de COAST 2 COAST: con el
  turbo empujando se atraviesan, como con los demas acelerones.

## En OUTRUN2SP (`SP_BLOSTE` en `comun/fsp.c` y `tools/retrocars.py`)

    python3 -I tools/sp_tarjetas.py <SPFE.DAT original> <salida> --desde-original --vaina-disco --bloste-a \
        --conserva-de <SPFE.DAT de 5 tarjetas> --datos <datos> --menu <MENU.DAT>

Sexta tarjeta, con la plantilla comun. Con `--conserva-de`, las tarjetas, nombres y rotulos de los otros cinco se copian y se
comprueban pixel a pixel. El atlas sigue en 512x256. RUTASP.DAT (el coche del mapa) y RANKSP.DAT (el rotulo de los records) se
rehacen con `retrocars_graf.rutasp` / `ranksp`; RUTASP, siempre desde el de 4 coches (al de 5 no le quedan escenas libres con
seis). Sin su hueco en SPFE.DAT la lista acaba antes y no sale tarjeta vacia. `SP_BLOSTE_CAM` aleja el coche grande para que no
tape su rotulo. La ficha pequena de las pantallas siguientes lleva tambien su nombre (`ficha_resumen`); desde la
2.15.63, la de los otros cinco tambien (`fichas_resumen`; antes, la del Ferrari de cada hueco). La fisica, el motor, la barra y el MODO ARIETE son los mismos que en OUTRUN.

## Codigo

`comun/registro.c` lleva `printf`, `vprintf` y `fprintf` propios sobre `vsnprintf` (`REG_PRINTF_PROPIO`): los de newlib
enlazaban un segundo formateador entero de 12,8 KB. Una linea de mas de 767 bytes sale cortada.

## Probado en Flycast (2.15.62)

- Barra: un derrape de 4 s con el teclado (la trasera a 12-18 grados) la lleva de 48 a 1000 (de 1000) y entra el modo
  (`DERRAPA=1 bloste.sh` con -DPRUEBA_ARIETE=0).
- Golpe normal: de 135 a 68, de 164 a 69, de 188 a 72 y de 211 a 74 km/h. En el modo: 16 coches retirados en OUTRUN y la velocidad
  de los 0,1 s de antes y de despues sigue igual (de 203,6 a 205,3; de 215,4 a 217,0 km/h...); tambien en COAST 2 COAST y en
  OUTRUN2SP. Con -DPRUEBA_ARIETE=2 la barra se llena sola y con -DPRUEBA_ARIETE_BUSCA=2 un coche del trafico se pone a 22 m por
  delante cada 2 s: el contacto y la reaccion son los del juego.

## Probado en Flycast (2.15.66)

- MODO ARIETE con X en OUTRUN, COAST 2 COAST (vista interior) y OUTRUN2SP: 400,5 km/h en unos 3,5 s, 1201 pasos (20 s) y fin a
  293 km/h; de 1 a 3 coches retirados sin perder velocidad. `salida_gas.sh` con la ficha 13 da empuje 960 y caida 240 pasos.
- Barra con la ley de verdad (-DPRUEBA_ARIETE=0): sube derrapando y con el rebufo, sin ninguna bajada.
- Con `LADO=16 bloste.sh` (volante a los lados) la furgoneta se mueve hasta 5 m dentro de la calzada a 400 km/h, sin salirse.
- Taxi y Ecto-1 (`salida_gas.sh`): disparo, duraciones y maximas iguales que antes (360/240/61 y 400,49; 359/240/61 y 354,77).
- No probado en la consola. No medidos: Firebird, DeLorean (no cambia su codigo) ni la union con el turbo puesto.

## Probado en Flycast (2.15.67)

- OUTRUN, COAST 2 COAST, OUTRUN2SP (hasta la meta, los creditos y la vuelta al frontal) y el MODO ARIETE desde la vista interior (12
  coches retirados). RAM libre al arrancar 551K, como en la 2.15.66.
- La aguja frente al HUD: 35 capturas de 0 a 394 km/h, a la vista y en su sitio de la escala (en el medio segundo del cambio de vista la
  camara cruza la furgoneta y tapan los respaldos).
- Taxi y Ecto-1 (`salida_gas.sh`, casos T0 a T9): mismas cifras que en la 2.15.66 (360/240/61 y 400,49; 359/240/61 y 354,77).
- El golpe nuevo esta medido, no escuchado. No probado en la consola.

## Limites

- (Rev 2.15.67) La cabina va en COCHE13.DAT, COCHE13L.DAT y PARAM.DAT del disco: con un disco anterior, el programa de Windows pone el
  sonido nuevo, pero la furgoneta sigue sin cabina ni ocupantes.

- El programa de Windows no lo monta: lo toma de tu disco (y desde la 2.15.66 rehace BARIE.DAT).
- La caja de choque es la del modelo 4 de la tabla del juego, no la medida de la furgoneta.
