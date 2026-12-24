# Blost-movil (RetroCars, Rev 2.15.69)

El septimo coche de RetroCars, pedido por el usuario con su paquete `Blost-movil_r1` (Race.glb). Uso personal, experimental y no
comercial. Los modelos y los datos no van en el repositorio, solo las herramientas.

**Credito**: la geometria de base es de Dsk001, con licencia CC BY 4.0 (lo dice el paquete). El credito sale en ELEGIR COCHE, debajo del
nombre, y tiene que seguir ahi en cualquier copia. Sin emblemas de terceros: el volante, el salpicadero y los rotulos son propios.

## Datos
- `tools/conv_movil.py <dir con Race.glb> <salida> --donante COCHE10.DAT --param PARAM.DAT`: COCHE14.DAT = COCHE14L.DAT (el disco los
  guarda una vez) y el ojo de la vista interior en PARAM.DAT. 6124 triangulos, 9204 vertices, 272 KB de texturas.
- `tools/movil_cabina.py`: salpicadero con velocimetro ambar (0-400, con aguja que marca), barras, radar, volante, dos asientos y tunel.
- `tools/movil_sonido.py <salida>`: MSFX.DAT (arranque, tres capas del motor, el rugido y la retencion) y MTURB.DAT (el encendido de la
  tobera). Todo sintetizado, sin grabaciones.
- `retrocars.py`, `sp_tarjetas.py` con `--blost-movil`: MENU, COCHES, TABLERO y SPFE (hueco 6). RUTASP y RANKSP como con BlosTeam-A.
- Ficha 14, modelo 8 (el unico libre con escena propia en el mapa de OUTRUN2SP; no caben mas coches ahi).

## Lo que se corrigio del modelo para que nada se vea deformado
- El tabique y las bandejas que cruzaban el habitaculo, la capa interior del cristal y la chapa que no se ve desde ningun lado.
- Dos manchas en la cola: el reves de la chapa atravesaba la de fuera 1-4 mm.
- Un escalon de 1 cm entre las dos mitades del capo (una raya larga) y la rendija entre el capo y el parabrisas (una tapa negra).
- Los montantes detras del cristal, sin reflejo, y las ventanillas de atras tintadas: se veia la calle a traves de las dos.

## Juego (demo/main.c, `es_movil()`)
- Fisica, barra (derrape y rebufo), boton del claxon y 20 s de turbo a 400 km/h: los de BlosTeam-A, sin tocar su codigo ni sus tiempos.
- Distinto: sin ariete ni halo. La guia aparta el coche del trafico y, si no hay hueco, lo atraviesa, como el aceleron del taxi.
- El fuego (`vaina_fuego_dibuja`, una tobera): naranja con el gas; azul, mas ancho y mas largo, con el turbo.
- El rugido suena en el GO y cada vez que se pisa el gas por debajo de 260 km/h.
- La camara de persecucion, 0,80 m mas alta y 1,60 m mas atras (`MOVIL_CAM`): con la de siempre no se veia la tobera.

## Comprobado (Flycast; no en una consola)
OUTRUN, COAST 2 COAST y OUTRUN2SP, vista interior, menu, barra cargando con derrapes, turbo a 400 km/h, y BlosTeam-A y el DeLorean como antes.
Quedan 110 KB libres en el GD-ROM.
