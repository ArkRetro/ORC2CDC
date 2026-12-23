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

- 5.062 triangulos, 8.754 vertices en tiras; COCHE13.DAT 452 KB y COCHE13L.DAT 502 KB. Menu.glb pasa del tope de 11.000
  vertices por coche, asi que el menu usa tambien Race.glb (`--menu-glb` para forzarlo).
- Atlas: sin el logotipo que llevaba en la parrilla y el porton, y «RETROCARS» en la linea de arriba de la matricula.
- Luces de freno (Rev 2.15.64, `pon_freno`): el GLB solo trae las lentes, pintadas, y al frenar no cambiaba nada. Encima de cada lente
  roja de atras (`lentes_freno`: salen del modelo por su casilla del atlas y porque miran hacia atras; las de los costados no cuentan), en
  su plano, 6 mm por fuera y con su tamano, la lente encendida, su centro claro y un resplandor 1,3 veces mayor. Grupo `G_FRENO` de
  CEX2: las enciende `coche_luces` con el pedal, como en los demas coches. 24 vertices mas en tiras y ningun cambio en la demo.
- La pintura va con el mapa de entorno. El GLB saca su color de la paleta del atlas: cada color, su ranura de CEX2 (`PINTURAS`).
- `--param`: la vista interior del modelo 4, a la altura del conductor de la furgoneta (`OJO`, 1,66 m; la del Ferrari, 1,17). Como el modelo no lleva
  pieza de habitaculo para esa vista, se ve la calzada sin salpicadero.
- Los cristales, en la lista translucida (alfa 0,38), detras de lo opaco.
- La sombra sale solo de la chapa (`ALTO_SOMBRA`, 9 franjas): con las antenas y los focos dentro, el volumen era mas grande que el
  coche y se veia un recuadro oscuro delante del techo.
- `--bloste-a` anade la tarjeta (sin la opcion, `retrocars.py` da los 5 coches de siempre). Con seis coches el atlas de la
  pantalla no cabe en 512x256 y pasa a 512x512.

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
  grados y mas de 60 km/h, tambien con el gas a fondo y rozando el muro (los trompos de un golpe no cuentan), con la ley del turbo boost x `ARIETE_RITMO` (4 s de derrape a 25 grados) y se vacia entera en `ARIETE_VACIA_T` (90 s).
- Llena, entra sola: «MODO ARIETE» en pantalla, su sonido y `ARIETE_T` (8 s), que la barra va descontando.
- En el modo, un coche del trafico tocado desaparece (`ariete_toca`, desde `traf_choques`) con un destello, chispas y un golpe, sin
  reaccion ni cambio de velocidad del jugador. Su plaza queda libre y `traf_aparece` abre otro mas adelante, como siempre.
- No cambian los muros, ni los rivales y los coches de las misiones (`t->rc`, `t->ha`): con esos, el choque normal, para no
  romper las misiones de COAST 2 COAST.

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

## Limites

- El programa de Windows no lo monta.
- La caja de choque es la del modelo 4 de la tabla del juego, no la medida de la furgoneta.
