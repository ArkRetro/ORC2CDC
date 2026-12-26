# MADRID DREAM (etapa propia de RetroCars)

Etapa de 10,50 km hecha entera por codigo, de dia y de noche (R06, Rev 2.15.83; hasta la 2.15.82 eran 5,40). No sustituye a ninguna.
Desde la R06 es tambien la primera etapa de la campana de OUTRUN, delante de PALM BEACH.

## Donde esta
| Modo | Sitio |
|---|---|
| OUTRUN, curso OUTRUN2 | primera etapa: arriba / abajo en su tarjeta, MADRID DIURNO, MADRID NOCTURNO o SIN MADRID (el juego de siempre) |
| OUTRUN, etapa suelta | quinta posicion del tablero de cursos (derecha desde la ultima); arriba / abajo, de dia o de noche |
| CONTRARRELOJ | dos etapas mas al final de la lista, cada una con sus diez records (codigos 0x54 y 0x55) |
| OUTRUN2SP | "modo de juego": R pasa de OutRun2SP a OutRun2 y de ahi a la etapa; la cruceta, de dia o de noche |

En INFARTO y COAST 2 COAST no esta (decision del usuario).

## Recorrido (km)
0,0 Retiro · 0,45-0,90 Puerta de Alcala, rodeada por una glorieta de unos 260 grados · 1,3 Cibeles y su palacio · 1,9 Neptuno, Palace y Ritz ·
2,2 Prado y Botanico · 2,8 Atocha y Reina Sofia · 3,5 Sol · 3,9 Plaza Mayor (se cruza por dentro) · 4,1 San Miguel y Teatro Real ·
4,6 Metropolis · 5,1 Telefonica y Gran Via · 5,4 Callao y Capitol · 5,9 Plaza de Espana y Cervantes · 6,3 Debod · 6,5 Puerta de San Vicente ·
6,8 Palacio Real, Sabatini y Almudena · 7,3-8,1 tunel de la M-30 (800 m) · 8,4 Bernabeu · 9,4 KIO · 10,5 Cuatro Torres.
En la campana, desde ahi un paso inferior y un tunel hasta PALM BEACH; suelta, la meta de siempre.

## La campana con Madrid delante
- Arboles 402 (dia) y 403 (noche) de CURSO.DAT: el arbol 0 entero (las 15 etapas de OutRun, sin tocar) mas el nodo 15, Madrid, cuya
  unica rama es el 0 (PALM). Con SIN MADRID corre el arbol 0 de siempre.
- La union es propia: `tools/madrid_union.py`, BK902 / BK903 (dia y noche) y su colision, COLBK90. Dentro del tunel se suelta Madrid, se
  lee PALM y se funden el cielo, la niebla y la luz (180 cuadros), sin pantalla de carga.
- Madrid da 110 s, un control a los 5.150 m da 95 mas y al entrar en PALM se suma el tiempo de PALM. Los records y la tabla de
  OUTRUN cuentan solo desde PALM, asi que los de antes siguen valiendo y la VMU no cambia de formato.

## Ficheros
- `tools/madrid_mon2.py` (monumentos de la R06), `tools/madrid_calle.py` (arboles, farolas, vallas, marquesinas, bocas de metro, quioscos,
  terrazas, semaforos, banderas y vehiculos parados), `tools/madrid_tex2.py` (sus texturas), `tools/madrid_tex3.py`
  (las fachadas con relieve, a 256 x 256 y con mipmaps: el color y la altura se dibujan a la vez y de la altura salen las sombras) y `comun/madrid_fuentes.h` (hecho por el generador: el
  motor pone ahi el agua de Cibeles y Neptuno).
- `tools/prueba/madrid_via.py SEG66.DAT` avisa de cualquier cosa que quede encima de la calzada.
- `tools/madrid.py datos/ [salida/]` escribe SEG66 / SEG67 (dia y noche), BK900 / BK901 (la meta), BK902 / BK903 y COLBK90 (la union con PALM), COL66
  (la colision, la misma para las dos), MADCART.DAT (las tarjetas), MADTAXI.DAT y CTAXI.DAT (taxis) y anade los arboles 400 a 403 a CURSO.DAT
  y el trafico a TAPD.DAT. `PVS=0` se salta la visibilidad precalculada (varios minutos) y `ZDEF=0` la compresion.
- `tools/madrid_traza.py`: trazado (planta, rasante y anchos). `tools/madrid_mon.py`: monumentos. `tools/madrid_tex.py`:
  texturas propias, dibujadas por codigo (las fachadas en sus dos versiones, los neones, los paneles y las tarjetas).
- Asfalto, bordillos, vallas, flechas, senales, publico, arboles, tunel, cielo, el arco START con sus semaforos, las gradas y las
  pantallas ARKRETRO salen de las etapas del disco de quien la genera: aqui no va ninguna textura ni malla. Los paneles con
  marcas ajenas de las gradas y del arco llevan rotulos propios. Las fotos de Madrid se usaron solo de referencia y no estan en
  el repositorio.
- `tools/zdef.py`: compresion sin perdida de ficheros que se leen enteros (SEG66 / 67, BK900 a 903 y, desde la 2.15.83, los diez FINE); los
  descomprime `infla` (comun/gd.c) al leer. Es lo que hace sitio en el GD-ROM sin quitar nada.

## Taxis de Madrid
Blancos con la franja roja diagonal en las puertas delanteras, de la esquina de abajo a la del retrovisor (Ordenanza del Taxi
de Madrid, anexo V: RAL 3020, unos 10 cm; aqui algo mas ancha para que se lea). Sin el escudo municipal.
- Trafico: el modelo 7 (el taxi amarillo) va asi solo en MADRID DREAM (`taxi_madrid`), y alli uno de cada tres turismos es taxi.
- Crazy Taxi (ficha 7): segundo color, con Y en ELEGIR COCHE y en Elige coche de OUTRUN2SP. El amarillo es el de siempre y el
  modelo no cambia.

## Motor
- `demo/coli.c`: la palabra 10 de COL1 (0 en las del original) corre la rejilla de colision en z (16 bits bajos) y en x (16 altos): la etapa pasa de los
  3072 m por los dos lados. Con 0 no cambia nada.
- `demo/main.c`: "FACIL" solo sale si la etapa tiene bifurcacion; en OUTRUN la etapa no entra en las tablas de records.
- `comun/rksp.h`: `RKTA_N` pasa de 0x4a a 0x4c; una partida anterior se lee igual (las dos filas nuevas, vacias).
- La noche usa las luces, la niebla y las banderas de METR (faros y pilotos encendidos).

## Medidas de referencia (Wikipedia en espanol)
Puerta de Alcala 43,97 x 21,95 m; Telefonica 89,3 m; Edificio Espana 117 m; Torre de Madrid 128 m sin antena; Almudena,
torres de 60 m y cupula de 73; Puerta de Europa 114 m y 15 grados; Cristal 249, Moeve 248, PwC 236, Emperador 224 y
Caleido 181 m. Las Cuatro Torres y Caleido van en arco en la meta (en Madrid estan en fila) para que se vean al acabar.

## Comprobado (Rev 2.15.83)
Solo en Flycast: recorridos enteros de dia y de noche con el piloto automatico (10,5 km, control intermedio a los 65 s, tunel y paso a
PALM BEACH sin pantalla de carga), la campana hasta dos metas (por la izquierda y por la derecha), los menus de dia, de noche y SIN
MADRID, y la etapa suelta. Memoria: RAM libre >= 700 KB; VRAM libre 450 KB (dia) y 363 KB (noche) en la zona del curso, 0 texturas
rebajadas. El GD-ROM queda con 0,2 MB libres. **Sin comprobar**: la consola de verdad, los cuadros por segundo y Windows real.

## En el programa de Windows (Rev 2.15.82)
`madrid_al_disco` (windows/outrun_taxi.py) lanza `tools/madrid.py` sobre los datos ya convertidos, aparte, y solo si todo sale bien
los pasa al disco. La visibilidad va ya calculada en
`tools/madrid_vis.bin` (solo listas de tiras por seccion, de nuestra geometria; `guarda_visibilidad`); si la geometria no es esa, se
calcula (varios minutos). Al cambiar la etapa: generarla con `MADRID_VIS=0`, volver a guardarla y subir `VERSION`. Con un disco que ya lleva la de esta revision (`madrid.VERSION`, al final de MADCART.DAT) no hace nada.
