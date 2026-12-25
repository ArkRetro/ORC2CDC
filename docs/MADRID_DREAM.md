# MADRID DREAM (etapa propia de RetroCars)

Etapa de 5,40 km hecha entera por codigo, de dia y de noche. No sustituye a ninguna.

## Donde esta
| Modo | Sitio |
|---|---|
| OUTRUN | quinta posicion del tablero de cursos (derecha desde la ultima); arriba / abajo, de dia o de noche |
| CONTRARRELOJ | dos etapas mas al final de la lista, cada una con sus diez records (codigos 0x54 y 0x55) |
| OUTRUN2SP | "modo de juego": R pasa de OutRun2SP a OutRun2 y de ahi a la etapa; la cruceta, de dia o de noche |

En INFARTO y COAST 2 COAST no esta (decision del usuario).

## Ficheros
- `tools/madrid.py datos/ [salida/]` escribe SEG66 / SEG67 (dia y noche), BK900 / BK901 (la meta), COL66 (la colision, la
  misma para las dos), MADCART.DAT (las tarjetas), MADTAXI.DAT y CTAXI.DAT (taxis) y anade los arboles 400 y 401 a CURSO.DAT
  y el trafico a TAPD.DAT. `PVS=0` se salta la visibilidad precalculada (varios minutos) y `ZDEF=0` la compresion.
- `tools/madrid_traza.py`: trazado (planta, rasante y anchos). `tools/madrid_mon.py`: monumentos. `tools/madrid_tex.py`:
  texturas propias, dibujadas por codigo (las fachadas en sus dos versiones, los neones, los paneles y las tarjetas).
- Asfalto, bordillos, vallas, flechas, senales, publico, arboles, tunel, cielo, el arco START con sus semaforos, las gradas y las
  pantallas ARKRETRO salen de las etapas del disco de quien la genera: aqui no va ninguna textura ni malla. Los paneles con
  marcas ajenas de las gradas y del arco llevan rotulos propios. Las fotos de Madrid se usaron solo de referencia y no estan en
  el repositorio.
- `tools/zdef.py`: compresion sin perdida de ficheros que se leen enteros (SEG66 / 67, BK900 / 901 y FINE1, 5, 6 y 9); los
  descomprime `infla` (comun/gd.c) al leer. Es lo que hace sitio en el GD-ROM sin quitar nada.

## Taxis de Madrid
Blancos con la franja roja diagonal en las puertas delanteras, de la esquina de abajo a la del retrovisor (Ordenanza del Taxi
de Madrid, anexo V: RAL 3020, unos 10 cm; aqui algo mas ancha para que se lea). Sin el escudo municipal.
- Trafico: el modelo 7 (el taxi amarillo) va asi solo en MADRID DREAM (`taxi_madrid`), y alli uno de cada tres turismos es taxi.
- Crazy Taxi (ficha 7): segundo color, con Y en ELEGIR COCHE y en Elige coche de OUTRUN2SP. El amarillo es el de siempre y el
  modelo no cambia.

## Motor
- `demo/coli.c`: la palabra 10 de COL1 (0 en las del original) corre la rejilla de colision en z: la etapa pasa de los
  3072 m. Con 0 no cambia nada.
- `demo/main.c`: "FACIL" solo sale si la etapa tiene bifurcacion; en OUTRUN la etapa no entra en las tablas de records.
- `comun/rksp.h`: `RKTA_N` pasa de 0x4a a 0x4c; una partida anterior se lee igual (las dos filas nuevas, vacias).
- La noche usa las luces, la niebla y las banderas de METR (faros y pilotos encendidos).

## Medidas de referencia (Wikipedia en espanol)
Puerta de Alcala 43,97 x 21,95 m; Telefonica 89,3 m; Edificio Espana 117 m; Torre de Madrid 128 m sin antena; Almudena,
torres de 60 m y cupula de 73; Puerta de Europa 114 m y 15 grados; Cristal 249, Moeve 248, PwC 236, Emperador 224 y
Caleido 181 m. Las Cuatro Torres y Caleido van en arco en la meta (en Madrid estan en fila) para que se vean al acabar.

## Comprobado
Solo en Flycast: vueltas enteras de dia y de noche con el piloto automatico (salida, trafico, tunel y meta, 0 texturas
rebajadas), los tres menus, y el taxi blanco en los dos menus y en carrera. `test_madrid.py`, `test_madrid_menu.py` (records) y
`test_zdef.py`. **Sin comprobar**: la consola de verdad y los cuadros por segundo. 

## En el programa de Windows (Rev 2.15.82)
`madrid_al_disco` (windows/outrun_taxi.py) lanza `tools/madrid.py` sobre los datos ya convertidos, aparte, y solo si todo sale bien
los pasa al disco. La visibilidad va ya calculada en
`tools/madrid_vis.bin` (solo listas de tiras por seccion, de nuestra geometria; `guarda_visibilidad`); si la geometria no es esa, se
calcula (varios minutos). Al cambiar la etapa: generarla con `MADRID_VIS=0`, volver a guardarla y subir `VERSION`. Con un disco que ya lleva la de esta revision (`madrid.VERSION`, al final de MADCART.DAT) no hace nada.
