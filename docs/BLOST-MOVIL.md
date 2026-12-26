# Blost-movil (RetroCars, Rev 2.15.69 a 2.15.73)

El septimo coche de RetroCars, pedido por el usuario con su paquete `Blost-movil_r1` (Race.glb). Uso personal, experimental y no
comercial. Los modelos y los datos no van en el repositorio, solo las herramientas.

**Credito**: la geometria de base es de Dsk001, con licencia CC BY 4.0 (lo dice el paquete). El credito sale en ELEGIR COCHE, debajo del
nombre, y tiene que seguir ahi en cualquier copia. Sin emblemas de terceros: el volante, el salpicadero y los rotulos son propios.

## Datos
- `tools/conv_movil.py <dir con Race.glb> <salida> --donante COCHE10.DAT --param PARAM.DAT`: COCHE14.DAT = COCHE14L.DAT (el disco los
  guarda una vez) y el ojo de la vista interior en PARAM.DAT. 6069 triangulos, 10782 vertices, 210 KB de texturas.
- `tools/movil_cabina.py`: el habitaculo (Rev 2.15.70, abajo).
- `tools/movil_sonido.py <salida>`: MSFX.DAT (arranque, tres capas del motor, el rugido y la retencion) y MTURB.DAT (el encendido de la
  tobera). Todo sintetizado, sin grabaciones.
- `retrocars.py`, `sp_tarjetas.py` con `--blost-movil`: MENU, COCHES, TABLERO y SPFE (hueco 6). RUTASP y RANKSP como con BlosTeam-A.
- Ficha 14, modelo 8 (el unico libre con escena propia en el mapa de OUTRUN2SP; no caben mas coches ahi).

## Lo que se corrigio del modelo para que nada se vea deformado
- El tabique y las bandejas que cruzaban el habitaculo, la capa interior del cristal y la chapa que no se ve desde ningun lado.
- Dos manchas en la cola: el reves de la chapa atravesaba la de fuera 1-4 mm.
- Un escalon de 1 cm entre las dos mitades del capo (una raya larga) y la rendija entre el capo y el parabrisas (una tapa negra).
- Los montantes detras del cristal, sin reflejo, y las ventanillas de atras tintadas: se veia la calle a traves de las dos.

## Rev 2.15.70: la cabina y la pintura, sobre las fotos del usuario
- Salpicadero en arco con dos relojes grandes (el velocimetro, con la aguja que marca; los demas son dibujo fijo), seis pequenos, una
  tableta con la ruta, visores verdes y botones; volante redondo de tres radios; consola con palanca, freno de mano y cables; asientos
  acolchados con arnes. No lleva los emblemas ni los rotulos de las fotos.
- El atlas es de 512 x 512 en VQ (67 KB; antes, 256 x 256 sin comprimir, 128 KB).
- La vista interior (`OJO`), 26 cm mas cerca del volante que la de la 2.15.69: mas carretera, aunque corte parte del volante. El montante
  izquierdo ya no cruza la pantalla.
- Pintura casi negra. `alisa` promedia las normales de la chapa (la forma no cambia): el reflejo salia arrugado.
- `reflejos`: el juego lee el mapa de entorno girado 180 grados respecto al visor de las fotos, asi que los brillos caian en los bajos y el
  techo quedaba mate. Ahora esta dibujado para el juego, y `visor_coche_ord7.como_el_juego` lo gira en las fotos de este coche. Los demas
  coches y sus fotos no cambian.
- La tobera apagada es negra con la brasa en el centro.

## Rev 2.15.71: la cabina cerrada
- `techo`: un marco de una pieza alrededor del parabrisas (montante, arco del techo y montante) con el forro de cuero cosido hacia la camara,
  y los largueros de los lados. Por donde pasa el borde lo dice `MARCO`, en pendientes desde el ojo: tapa una franja de cielo arriba y los
  bordes de los lados. Los marcadores se dibujan encima.

## Rev 2.15.72: el techo mas bajo y sin marco a los lados
- A peticion del usuario, `MARCO` pasa de 64 a 77 pixeles de techo en el centro (un 20 % mas) y ya no baja por los lados: el arco cruza la
  pantalla de borde a borde. El resto de la cabina, igual.

## Rev 2.15.73: la cabina pequena de la foto
- `MARCO`: el parabrisas es una visera curva y baja, con 146 pixeles de techo en el centro y mas hacia los lados; sin montantes.
- `ARCO`: el salpicadero, bajo y recto delante del piloto; a la derecha sube con la curva del cristal.
- `GIRO_BL`: el bloque de relojes, girado hacia el piloto: el velocimetro (su aguja marca, en cientos de km/h), el cuentavueltas y once
  pequenos, con pilotos entre ellos. Detras del volante, llaves y dos cajas de pilotos. Ya no estan la tableta ni los visores verdes.
- El lado de la copiloto, mas alto por dentro, y los cantos mas oscuros.

## Juego (demo/main.c, `es_movil()`)
- Fisica, barra (derrape y rebufo), boton del claxon y 20 s de turbo a 400 km/h: los de BlosTeam-A, sin tocar su codigo ni sus tiempos.
- Distinto: sin ariete ni halo. La guia aparta el coche del trafico y, si no hay hueco, lo atraviesa, como el aceleron del taxi.
- El fuego (`vaina_fuego_dibuja`, una tobera): naranja con el gas; azul, mas ancho y mas largo, con el turbo.
- El rugido suena en el GO y cada vez que se pisa el gas por debajo de 260 km/h.
- La camara de persecucion, 0,80 m mas alta y 1,60 m mas atras (`MOVIL_CAM`): con la de siempre no se veia la tobera.

## Comprobado (Flycast; no en una consola)
OUTRUN, COAST 2 COAST y OUTRUN2SP, vista interior, menu, barra cargando con derrapes, turbo a 400 km/h, y BlosTeam-A y el DeLorean como antes.
Quedan 0,5 MB libres en el GD-ROM (2.15.73).
