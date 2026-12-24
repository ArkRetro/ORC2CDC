# Dreamcast real: lo que Flycast no ensena

Notas para que la demo funcione en una consola de verdad (GDEMU, GD-ROM), no solo en el emulador. Flycast no se
cuelga cuando el TA desborda sus buferes, no lleva los registros de uso del TA, no cuesta lo mismo de CPU y no tiene
los tiempos de busqueda de un lector de GD. Las cifras de este documento son de nuestros propios datos convertidos;
no contienen nada del juego.

## 1. Memoria de video (8 MB)

KallistiOS reparte la VRAM asi (`pvr_buffers.c`): dos juegos (doble bufer: el TA llena uno mientras la PowerVR
dibuja el otro), cada uno con

| Parte | Tamano por juego |
|---|---|
| bufer de parametros (vertices), `TA_VB_BYTES` | 1920 KB (1792 hasta el 2026-11-12) |
| OPB: 300 teselas x (opacos 32 + modificadores opacos 8 + translucidos 8 + recorte 16 palabras) = 76,8 KB, por 1 + 4 de reserva | 384 KB |
| matriz de teselas | 7 KB |
| imagen 640x480 a 16 bits | 600 KB |
| **total** | **~2783 KB** |

Texturas: 8 MB - 2 x 2783 KB = unos 2,4 MB (antes, con 1 MB de vertices y 5 OPB de reserva, 3,8 MB).

### Texturas VQ

`tools/vq.py` comprime en VQ de la PowerVR las texturas de la etapa, el coche y el trafico (`tools/modelo.py`, formato
ORD6): libro de hasta 256 entradas de 4 texeles de 16 bits (2 KB) + 1 byte por bloque de 2x2 (1/8 de la textura de
16 bits mas el libro). Detalles:

- Orden: el de la textura twiddled de 16 bits; cada 4 texeles seguidos forman un bloque de 2x2 (tambien en las
  rectangulares), como hace `pvrtex` de KallistiOS.
- Libro reducido para las de menos de 64x64 (N entradas, las ultimas): la textura se direcciona `2048 - 8 N` bytes
  antes de sus datos (`sube_modelo` en `demo/main.c`; mismo truco que el formato .DT de pvrtex).
- Codificador: k-means ponderado (numpy) sobre los vectores distintos, arranque k-means++, tope de iteraciones y de
  tiempo; el libro se cuantifica al formato y se reasigna. Las de menos de 32x32 y las que superan un error RMS de 9
  (escala 0-255, frente a la misma textura en 16 bits; `VQ_UMBRAL`) se quedan sin comprimir. `VQ=0` lo desactiva
  (cabecera ORD5); `VQ_PNG=dir` guarda cada textura antes y despues.
- `conv_tramo.py` ademas descarta las texturas que no usa ninguna malla.

| Fichero | Antes | Despues |
|---|---|---|
| SEG00.DAT | 1801 KB | 496 KB |
| SEG03.DAT | 2541 KB | 644 KB |
| SEG07.DAT | 2398 KB | 563 KB |
| COCHE.DAT (el de antes: era el 512 BB) | 439 KB | 133 KB |
| COCHE00-14.DAT (texturas de cada uno) | | 86-151 KB |
| TRAF0-8.DAT (suma) | 573 KB | 140 KB |

Error RMS medio 4,4-4,8 (maximo 9). VRAM libre medida (Flycast, `DIAG_VTX`, con el coche de 17 texturas): en
carrera 845 KB con SEG00 y la union (BKI.DAT, 118 KB de texturas) ya subida, 1347 KB al liberar SEG00 y 697-715 KB
con la union y la etapa siguiente (SEG03 644 KB, SEG05 626 KB); en los menus la cache de pantallas
(`comun/menu.c`) ocupa lo que haya libre y echa las pantallas viejas.

### Segunda pasada de la VQ (plan de recursos, 2026-11-12)

Lo que `vq.elige` dejaba en 16 bits por pasar de `VQ_UMBRAL` (9) eran sobre todo texturas con ruido fino (rocas y
montes de SNOW / GHOS / CLOU, gente de las metas, hojas, muros): 13360 KB en los 62 SEGnn.DAT, 2220 en las uniones y
496 en las parejas, hasta 354 KB por etapa en la VRAM. Ahora (decision del port, por clase de textura):

- `vq.elige16` (tools/vq.py): si la primera pasada no la acepta, se codifica desde los propios texeles de 16 bits que
  se iban a guardar y se acepta hasta `UMBRAL2` = 24, el de las metas desde el 2026-11-08 (`UMBRAL_META`). Medido en
  todas las del arbol del modo OutRun: error 9-17 (128x128 y mayores 9-15). `modelo.comprime` la usa en etapas,
  uniones, trafico, personajes, banderero y objetos de las uniones (tambien en las copias de `ajusta_texturas`, que no
  tienen imagen de 8 bits); los coches del jugador no (`conv_coche.py`: `mod.vq2 = None`; sus 16 bits son insignias y
  logotipos que se ven de cerca en la seleccion). Las de menos de 32x32 se quedan (el libro pesa mas que lo que
  ahorran) y las de mipmaps no cambian (ya eran VQ).
- Codificador determinista: semilla fija y, en la segunda pasada, sin tope de tiempo (k-means acaba por su
  tolerancia en menos de 1 s en todas). Partir de los 16 bits guardados hace que `tools/revq.py` sobre unos datos ya
  hechos y la conversion desde la ISO den los mismos bytes: comprobado con BAND.DAT (conv_chr.py con el modelo.py
  nuevo = revq.py del de antes; con `VQ2=0` sale el de antes byte a byte). `regenera_datos.sh` pasa revq.py a las
  etapas y uniones antes de empaquetarlas y a los modelos sueltos: sin nada que hacer con datos nuevos; con los de
  antes basta borrar SEGS.PAK y UNIONES.PAK (asi se hicieron los de ahora, sin repetir la visibilidad).
- HUD.DAT (`conv_hud.py`, `vq_avisos`): los dos atlas de los avisos (cuenta atras, META, Se acabo el tiempo, Tiempo
  extra, <- FACIL, rebufo: 512x256 de 576 colores y 256x128 de 208, letras grandes con degradado) en VQ ARGB4444,
  error 9,0 y 7,2: 288 -> 44 KB de VRAM toda la carrera (en todos los modos). Las cifras, tacometros, marchas,
  paneles y el mapa se quedan con su paleta exacta (comun/hud.c): la VQ emborrona las cifras pequenas y ahorraria
  menos de 10 KB por textura. Los menus (MENU.DAT: fuentes y textos, `SIN_VQ`) tampoco cambian; no estan en la VRAM
  de la carrera.

| | antes | ahora |
|---|---|---|
| texturas de 16 bits de 32x32 o mas: etapas / uniones / parejas (GD, todas) | 13360 / 2220 / 496 KB | 0 / 0 / 0 |
| peor combinacion del modo OutRun en la zona (BK08 / BK09 + IMPE, `tools/vram.py`) | 1127 KB | 1013 KB |
| peor de OUTRUN2SP | 1286 KB (BK19 + LASV) | 941 KB (PRIN + BK27) |
| IMPE + su meta BK13 | 1033 KB | 921 KB |
| HUD de carrera (con el tacometro del Testarossa) | 522 KB | 278 KB |
| pareja CHR0505 / CHR1109 | 85 / 22 KB | 28 / 19 KB |
| objetos de la union BO13 | 32 KB | 6 KB |
| SEGS.PAK / UNIONES.PAK | 262,0 / 20,0 MiB | 256,4 / 19,8 MiB |

Calidad: el mismo cuadro congelado de SNOW (`-DPRUEBA_AUTO -DPRUEBA_NODO=8 -DDIAG_CONGELA=600`, el mismo binario con
los datos de antes y los de ahora) cambia en el 31 % de los pixeles (montes y nieve) con una diferencia media de 3,2
(suma de R, G y B, 0-765); ampliado al doble no se distingue. La pancarta META y la gente de la meta de IMPE, igual a
la vista. Las texturas sueltas antes / despues se ven con `VQ_PNG`.

### Edificios de cerca: la caja de lejos y los cristales (2026-12-13)

Video del usuario (PALM, modo OutRun, 0'16-0'21, a 240-340 km/h): los edificios grandes de la derecha, junto a la
carretera, salian como bloques gris oscuro emborronados, sin ventanas. Reproducido en Flycast con la entrega
(`-DPRUEBA_AUTO`, cuadro congelado `-DDIAG_CONGELA=1010`). No eran texturas rebajadas (`VRAM: ... 0
rebajadas`, zona libre 724 KB en PALM) ni la VQ o los mipmaps de las fachadas: lo que se veia era otra malla. Causa:

- **LOD del original por secciones.** Cada torre de cristal de PALM esta dos veces en el bloque: la de cerca (cristal,
  forjados, ventanas; p. ej. los nodos 513, 514 y 520) y una caja de lejos de 3 caras unos metros por fuera (nodo 145,
  textura 82: un collage de 128x64 de fachadas, con el color de los vertices oscuro). El original solo dibuja los nodos
  de la mascara de la seccion del coche (`tools/conv_viso.py`): la caja desde las secciones 311-422 (a 700 m o mas) y
  la torre desde la 82-187 y la 283-309, nunca las dos. La demo dibuja lo que deja ver su PVS: las dos, y la caja opaca
  tapaba la torre (lo medido: el nodo de la torre visible y 171 tiras de su cristal enviadas, nada en la imagen).
- **Cristales sin UV.** El cristal (t95 de PALM, 474 mallas, lista de recorte) es un mapa esferico de la ciudad vista
  desde abajo (circulo opaco, fuera alfa 0) cuya UV calcula el VU1 en cada cuadro; en el fichero viene a (0, 0), fuera
  del circulo: sin la caja, el cristal no se veria.

Arreglo, solo datos (sin codigo, sin texturas nuevas: la VRAM no cambia):
`python3 -I tools/edificios.py --datos tu.iso datos/ datos/ trabajo/` (y `--info` para verlo sin escribir).
1. Los nodos que el original solo dibuja de lejos (siempre a 150 m o mas en las secciones de su mascara, con la ruta
   pasando a menos de 150 m y con su version de cerca dentro de su esfera) salen de la PVS fuera de esas secciones (16
   m de margen, `pvs_original.aplica`). La PVS se hizo con la caja tapando: donde dejaba ver la caja, las mallas de la
   version de cerca que el original dibuja ahi vuelven a ella.
2. Los cristales llevan UV fijas con el reflejo visto desde la carretera (normal de la tira, ojo en la ruta a 3 m;
   centro del mapa = cielo): lo alto refleja el cielo y lo bajo la ciudad. No se mueve con el coche (como los cristales
   del trafico).

Etapas: el mismo mecanismo en 46 de las 62 (las cajas de lejos: PALM 32 nodos y su copia de mision 33, BEAC 1, METR 6,
CAPE 7...; los cristales: PALM y BEAC con sus copias de mision, SANF (SEG25), NEWY (SEG30) y las etapas al reves SEG34, SEG50,
SEG57 y SEG62). Ningun fichero crece
(la mayor, SEG46: 8140 -> 8135 KB; el hueco de la etapa no cambia). Verificado en Flycast (PALM y BEAC, mismo cuadro
antes y despues); la consola real no.

### RAM y cargas durante la carrera

El curso entero (15 etapas, 10 bifurcaciones y 5 metas, `CURSO.DAT`) se lee mientras se conduce (`curso_paso` en
`demo/main.c`): un hilo lee el fichero del GD y lo coloca en el marco de la carrera (`modelo_coloca`) y el bucle sube
las texturas al terminar. Nunca hay mas de dos a la vez: etapa + union hasta UNION_LIBERA (300 m) dentro de la union
(y con la rama elegida), y union + etapa siguiente despues. Las etapas van siempre en el mismo hueco fijo de RAM (el
tamano del mayor SEGnn.DAT: 7842 KB, SEG13, desde la PVS y el plano del agua) y la union en otro (el mayor BKkk.DAT: 1480 KB),
reservados al arrancar. Fuera de la carrera el hueco de la union se presta (ver RAM del arranque y del menu, abajo).
La ruta es una ventana: al soltar una etapa se quitan sus puntos (`ruta_recorta`) y el marco se recentra en el
principio de la union (`curso_recentra`), asi que ni la RAM de la ruta ni las coordenadas crecen de etapa en etapa.
La colision del suelo (COLnn.DAT, PARIDAD.md Suelo del original) va en el hueco de la etapa detras de su SEGnn.DAT,
en lo que le sobra (el hueco no crece: 7842 KB); la de METR (COL13, 208 KB), que no cabe detras de SEG13, y la de la
union (el mayor COLBK*, 184 KB) van en dos huecos que solo existen en la carrera (`col_reserva` en `curso_reinicia`,
`col_suelta` en `curso_al_menu`): reservarlos al arrancar dejaba sin RAM las tablas de MENU.DAT (~1 MB, "Out of
memory" y menus en gris). Medido (Flycast, menu real): al arrancar 823 KB libres como antes; al empezar la carrera, con
los dos huecos, 450 KB libres.
BKD.DAT (la ruta de la rama derecha de cada bifurcacion, 105 KB) va en lo que sobra del hueco de la etapa detras de
su SEGnn.DAT y su COLnn.DAT (`der_sitio`; cabe en todas las etapas con bifurcacion, la de mas: SEG48 deja 644 KB):
del monton, con ~250 KB libres pero troceados, no habia 108 KB seguidos y la carrera se paraba al final de PALM (s
~2410, ~27 s desde la salida: "Out of memory" al leer BKD.DAT tras BK00.DAT y "No se pudo leer la etapa siguiente";
reproducido en Flycast con el Dino 246 por `tools/prueba/conduce.sh`, 2026-11-10). La etapa se suelta despues de la
decision de la rama, cuando BKD.DAT ya esta suelto.

Medido en Flycast (`DIAG_VTX`, pruebas encadenadas por las dos rutas y por IMPE, 2026-11-08):

| | Valor |
|---|---|
| RAM libre en carrera (con los dos huecos reservados) | 2510-2650 KB; peor momento: union + ruta derecha recien leida |
| VRAM libre, etapa + union | 287-640 KB (GHOS + BK09: 287 KB; 256 KB con el coche de mas texturas, COCHE04 180 KB, y el trafico nuevo de 261 KB) |
| VRAM libre, union + etapa siguiente | 155-741 KB (BK09 + IMPE, la etapa de texturas mayor (890 KB): 155 KB; peor caso con COCHE04 y el trafico nuevo: **124 KB**) |
| VRAM libre, IMPE + su meta BK13 (COCHE04, trafico nuevo) | 150 KB |
| VRAM libre con solo la union (etapa soltada) | 1044-1108 KB |
| Lectura de una bifurcacion BKkk.DAT (1,5 MB) | 0,85-0,96 s |
| Lectura de una meta BKkk.DAT (0,4-0,8 MB) | 0,31-0,45 s |
| Lectura de BKD.DAT (ruta derecha) | 0,11-0,12 s |
| Lectura y colocacion de una etapa SEGnn.DAT (2,9-6,1 MB) | 2,07-2,84 s |

En un GD real las lecturas seran mas lentas: entre la peticion de la etapa siguiente y el final de la union quedan
~1000 m (~12 s a 300 km/h); si la carretera se acaba antes de que llegue la lectura, el bucle espera
(`carga_espera`). Texturas de las metas: las de mas de error RMS 9 se aceptan en VQ hasta 24 (`UMBRAL_META` de
`tools/conv_union.py`, error medio 3,6-5,8, maximo 14,7): sin eso la meta de TULI (812 KB) o METR (712 KB) no cabia
con su etapa. Datos del curso en el GD: 15 SEGnn.DAT (62 MB), 15 BKkk.DAT + BKD.DAT (17 MB).

Peor caso de VRAM medido el 2026-11-08 (Flycast, `-DPRUEBA_FICHA=4 -DPRUEBA_NODO=9 -DPRUEBA_RAMA=0`): 124 KB libres
con la bifurcacion de GHOS y la etapa IMPE subidas, el coche de mas texturas y el trafico de 261 KB. Cabe sin recortar
nada; las otras combinaciones posibles (INDU/CLOU -> METR, METR + su meta) suman menos texturas. Si un coche o el
trafico crecen mas de ~120 KB, el margen se acaba ahi (primero: compartir las texturas repetidas de cs_BK_PALM, que
van duplicadas en cada BKkk.DAT, o pasar a VQ las pequenas que aun no lo estan). Desde 2026-11-08 los BKkk.DAT ya no
llevan cs_ENVBK_PALM (es del reflejo): 146-222 KB de texturas cada uno.
Despues (coches montados como el original y trafico con su LOD 0): el coche de mas texturas es COCHE06 (187 KB, +7
sobre los 180 de COCHE04) y el trafico 297 KB (+32): en ese peor caso quedan unos 85 KB (calculado, sin medir).
Medido el 2026-11-08 con el trafico con sus 5 LOD (328 KB) y COCHE06 (Flycast, `-DPRUEBA_FICHA=6 -DPRUEBA_NODO=9
-DPRUEBA_RAMA=0 -DPRUEBA_FIN=400`): BK09 + GHOS 220 KB libres, BK09 + IMPE (SEG16) **88 KB**, IMPE + su meta BK13
**79 KB** (el peor). No hay sitio para agrandar el bufer de parametros (cada 64 KB mas son 128 KB).

### Entorno (cielo, sol, luz; 2026-11-08)

- VRAM: SOL.DAT (sol y destello, siempre subido) 11 KB (8 texturas VQ). El cielo ya solo lleva los objetos que dibuja
  el original: las etapas y uniones bajan 3-20 KB de texturas (BK09 -3, SEG16 IMPE -10, BK13 -10); SNOW (SEG06) +66 y
  BK08 +67 (antes no tenia cielo), lejos del peor caso. Neto en el peor caso: BK09 + IMPE -2 KB, IMPE + BK13 -9 KB.
  Medido en Flycast (`DIAG_VTX`, COCHE06, `-DPRUEBA_NODO=9 -DPRUEBA_RAMA=0 -DPRUEBA_FIN=400` y `-DPRUEBA_NODO=13
  -DPRUEBA_FIN=400`, con los datos de dcwork de ese momento): BK09 + IMPE 68 KB libres, IMPE + BK13 66 KB.
- TA: el cielo dibuja menos mallas (antes todos los registros del bloque); el fundido de la union dibuja dos capas
  (como mucho ~500 vertices de cielo, 2 s); el sol con destello ~120 vertices cuando se ve. Sin cambios en el reparto.
- CPU: la luz de la pintura del coche (coche_luz) se rehace solo si la luz en el marco del coche cambia (como mucho cada
  4 cuadros): 1700-5000 vertices; la luz de la escena va en los ficheros (0 en carrera).

## 2. Presupuesto del TA

### Lo que se midio en la consola

Demo 12c en GDEMU, primer cuadro de carrera (diagnostico `pvr_colgado`):
`tri 22012 vtx 24656 err 000C`, `VB 1048576/1048576`, `OPB 141568/460800`. El bufer de parametros de 1 MB se lleno
entero (error 0x0C: bits 2 y 3) con 24656 vertices contados (sin los del HUD): **mas de 42,5 bytes por vertice**.
El OPB iba al 30 %.

### La cuenta por tira (formato de los parametros del TA)

Formato de los parametros que guarda el TA para nuestros poligonos (cabecera tipo 0, vertice tipo 3: textura, UV de
32 bits, color empaquetado; el coche ademas con color de desplazamiento):

- el TA corta cada tira en trozos de hasta 6 triangulos (8 vertices) que comparten 2 vertices;
- cada trozo: palabras ISP/TSP/TCW (12 bytes) + sus vertices de 24 bytes (x, y, z, u, v, color; 28 con color de
  desplazamiento);
- tira de n vertices con k = techo((n - 2) / 6) trozos: `24 (n - 2) + 60 k` bytes (`28 (n - 2) + 68 k` con
  desplazamiento; `ta_teo` en `demo/main.c`): 25,5 bytes por vertice en una tira de 8 (la mejor), 28 un triangulo
  suelto, 27 un cuadrilatero, ~34 en tiras largas (10 bytes por triangulo de cabeceras).
- OPB: una palabra por trozo y por tesela de 32x32 que toca; el primer bloque de cada tesela esta en la zona fija y
  los siguientes salen de la reserva comun (bloques de 32 o 16 palabras, la ultima enlaza).

Con esta cuenta el cuadro que colgo la consola ocupaba unos 780 KB (22012 triangulos y 24656 vertices: unas 1322
tiras de 18,6 vertices de media, ~4300 trozos): la consola gasto al menos 1,34 veces mas. Lo que mandamos hoy, medido
en Flycast (`DIAG_VTX`: `tiras` y `teo` son las tiras aceptadas y su cuenta), son tiras cortas: 3000-5000 tiras por
cuadro, 5,7 vertices por tira de media en las etapas (SEG00/SEG03/BK00: 28 bytes teoricos por vertice; resto medio de
3,5 triangulos sin usar en el ultimo trozo), 8,4 en el coche (30 bytes) y 7,1 en el trafico (29 bytes); un cuadro de
carrera entero sale a 29-31 bytes teoricos por vertice.

### El tope (demo/main.c, `ta_*`)

Se cuentan **todas** las tiras del cuadro: etapa, coche, trafico, efectos y el volumen de la sombra (`ta_cabe`, antes
de enviar cada tira, y `sombra_dibuja`: si no cabe no se envia) y lo 2D (HUD, menus y textos: `ta_prim`; `hud.c` y `menu.c` se compilan con `-Dpvr_prim=ta_prim`
desde `demo/Makefile`). Cada tira 3D cuesta `ta_teo` x `ta_f` / 256 con `ta_f` = 448 (1,75): con eso el cuadro que
colgo la consola costaria 56 bytes por vertice, el mismo margen que antes (1,3 x 42,5), y lo que la consola guarda
mejor (tiras de 8) cuesta menos y lo que guarda peor (triangulos sueltos del recorte cercano, tiras de 9-13) mas. Lo 2D
cuesta `ta_bpv` = 56 bytes por vertice. En la consola, `ta_f` sube solo si el TA gasta mas (registro
`TA_ITP_CURRENT` del cuadro anterior / lo teorico x 1,2; `ta_bpv` en proporcion); Flycast no lo actualiza.
Rev 2.9.9 (PARIDAD.md, Rev 2.9.9: que no falten edificios): `ta_f` = 400 (1,5625) por defecto y solo sigue al
registro con cuadros que llenan el 25 % del bufer o mas, con un 10 % de margen (`TA_F_SEGURO`); el tope de vertices de
la etapa es 24000 y, si el reparto no cabe, `corte_nodos` quita nodos enteros (no mallas sueltas).
Para medirlo en la consola sin cable serie (revision 44): en la pausa, Y (la pantalla de medidas) escribe en la
primera linea `TA <real>K/<teorico>K x<real / teorico> max<el mayor desde el arranque> f<ta_f>`; en Flycast sale
"TA sin registro". Medido hasta ahora: solo el 1,34 de abajo (demo 12c). Con `-DTA_F_MIN=n` (n / 256 = el factor) se
simula en Flycast una consola que gasta mas: con 576 (2,25) PALM pierde las ventanas de los edificios lejanos y quedan
las cajas lisas de las fotos de la consola (sin los grupos de nodos de la revision 44: PARIDAD.md, Revision 44).
Si ni lo que rodea la camara cabe (la clase 0 de distancia del reparto), el reparto pasa a prio_d = -1 (todo por la
clase de LOD, la 0 siempre) y, como ultimo recurso, `ta_lej_tope` deja de enviar las mallas de la etapa mas lejanas
(lo de cerca primero; PARIDAD.md, Correccion lote 1). Con 768 (3 x) el coche y la pareja solos se llevan ~1,3 MB.

| Tope por cuadro | Valor |
|---|---|
| total | `TA_VB_BYTES - TA_MARGEN` = 1920 - 64 = 1856 KB (1728 hasta el 2026-11-12) |
| 2D (va al final, no se corta) | max(64 KB, 2 x lo 2D del cuadro anterior x ta_bpv) |
| 3D (`ta_lim`) | total - 2D = 1664 KB |
| etapa (`ta_tope_etapa`) | libre = 3D - max(coche+trafico+efectos del cuadro anterior + 2 coches de trafico con LOD 0, coche + 3 coches de trafico con LOD 0); etapa = libre - min(objetos de la union pedidos en el cuadro anterior, libre / 2) |
| objetos de la union (`ta_bo_tope`, revision 44 lote 1) | lo que deja la etapa sin tocar la reserva de lo demas; cada objeto entero o nada |

Antes la reserva era 1,25 x lo del cuadro anterior: con el coche de ~600 KB se perdian ~150 KB de la etapa; un coche de
trafico que se acerca pasa de su LOD 3-4 al 0 (~50 KB), y como mucho dos cambian de un cuadro al siguiente.

Medido (Flycast, `-DDIAG_VTX -DDIAG_SIN_CPU`, PRUEBA_AUTO a 100 km/h, 60 s en PALM, LAKE, ALPI, CAST y la union de
PALM, 2026-11-08): cuadros de 14588-29624 vertices, 3D contado hasta **1530 KB de 1664** (antes 1500), 53,1-54,5 bytes
contados por vertice (antes 56 fijos) y 30,4-31,1 teoricos; ninguna tira rechazada (sin `TOPE` ni `CORTO`). Si la
consola gastara de verdad 1,34 x lo teorico, el peor cuadro llenaria 0,9 MB del bufer de 1,75 MB; si gastara 56 bytes
por vertice (la hipotesis de antes), 1,62 MB. El numero de vertices por cuadro es el de antes (24000-29000): lo ganado
para la etapa sale del trafico (LOD) y de la reserva, no de apretar el margen.

Optimizaciones que conservan la imagen (medidas con `ta_teo` sobre los .DAT y en Flycast):

- cuenta por tira en vez de 56 bytes por vertice: 53,1-54,5 bytes contados por vertice en carrera (un 3-5 % mas de
  vertices con el mismo margen);
- tiras mas largas: no ganan nada en este formato. El TA ya trocea en 6 triangulos; unir dos tiras con triangulos
  degenerados no quita trozos (cada trozo lleva su cabecera) y anade 2-3 vertices: no se hace;
- duplicados exactos (misma textura y posiciones): 14 mallas / 56 vertices en SEG00, 16 / 237 en SEG03, 47 / 188 en
  BK00 (<= 0,5 %); en el trafico ninguno salvo lo que el LOD 1 repite del 0 (ya una sola vez). No compensa;
- culling: la PowerVR va sin culling (`PVR_CULLING_NONE`) como el GS de la PS2, que no tiene; con culling se perderian
  las caras que el original ve por detras. Se queda;
- texeles del trafico fuera de la RAM tras subirlos (`compacta_modelo`): -330 KB de RAM (no cambia el TA);
- compartir texturas: ahorra VRAM, no TA; hecho entre cada meta y su etapa (seccion 1, Memoria de video del curso).

Coches del jugador (`tools/conv_coche.py`): tope de 11000 vertices dibujados a la vez por coche. Montados enteros como
el original (46A560, con las uniones de tiras que no dibuja el VU1 ya quitadas) dibujan 9320-12080, y el F40 17376 (su
pieza +14 es una copia entera de la carroceria que la carroceria tapa). Por encima del tope se quita solo lo que no se
ve desde las camaras del juego (seleccion, carrera con deriva y, si cabe, una vuelta baja): 10 de los 15 pasan por ahi
y quedan en 10348-11195 (desde las piezas animadas, PARIDAD.md Coches: piezas animadas, el vaciado mira 6 posturas: 10035-11674, cinco por encima de 11000; COCHE06 +6 KB de VRAM por el disco caliente: BK09 + IMPE con COCHE06 medido con DIAG_VTX en Flycast, 67 KB libres); el render desde esas camaras sale igual que el del original entero (0,00-0,09 % de pixeles
distintos, de la compresion VQ). El original no tiene LOD para el coche del jugador (46AE70 dibuja la disposicion de
5B2F68 entera; los 5 LOD del registro de 4866C0 de los modelos 0..29 son para cuando ese coche lo dibuja 4AE0F0, el de
los otros coches): en carrera es lo que mas gasta del TA (~600 KB de 1664). Las luces van todas en el fichero (pilotos,
con luces, freno y luz de faros: 76-490 vertices) pero solo se dibuja un juego (`coche_luces`). El reflejo no anade
vertices (una pasada con color de desplazamiento: 4 bytes mas por vertice y 8 por trozo, ya en `ta_teo`) y cuesta en
la CPU unas 4000 transformaciones de normal por cuadro (`coche_entorno`). VRAM: COCHEnn.DAT 127-187 KB. Un coche cada
vez (`coche_carga` en `demo/main.c`: libera RAM y VRAM del anterior; en el menu, si no cabe, echa la cache de
pantallas).

Trafico: con los 5 LOD del original (`tools/conv_trafico.py`; registro de 4866C0, descriptores de 4ADBC0 / 4ADD80 /
4ADF00) y el LOD por distancia de 46DF50 (en SLES-53998 0x1dd728; `traf_lod` en `demo/main.c`): LOD 1 desde 40 m, 2
desde 50, 3 desde 85 y 4 desde 130 (z de la camara; +35 m los modelos 0x1f y 0x27, +25 el 0x28). Vertices por LOD:
823-1089 / igual / 341-517 / 69-207 / 20-68. En carrera el trafico pasa de ~9500 vertices (11 coches con el LOD 0) a
~1000-1500. Con la densidad del original (2026-11-08, PARIDAD.md: Trafico: densidad del original) hay 16 plazas
pero en carrera 3-4 coches de media y como mucho 7-10 (antes siempre 11): el TA lo reparte `ta_cabe` como antes. El original ademas baja el LOD de los mas cercanos si la suma de poligonos pasa de su tope (46E170, tope
de 46E110: 12000 menos lo del coche + 5000 + 44C520): no hace falta (cabe con el tope del TA) y no se porta. VRAM del
trafico 328 KB (antes 297: texturas de los LOD 2-4); RAM: los TRAFn.DAT pasan de 543 a 730 KB, pero ahora sueltan sus
texeles tras subirlos (`compacta_modelo`, como el coche): quedan ~400 KB en la RAM (antes 543). Las mallas que repite
el LOD 1 del LOD 0 van una vez (mascara de LOD en el campo del nodo).

OPB: 4 juegos de reserva (307 KB por cuadro); en la consola se midieron 141568 bytes en total (65 KB de reserva) en
el cuadro que se colgo (incompleto). Si el registro `TA_OPB_POS` pasa del 70 % del OPB, `ta_freno` baja el tope de la
etapa por cuartos.

Bufer de parametros mas grande: cada 64 KB mas son 128 KB de VRAM (doble bufer); en el peor caso quedan 290 KB libres
(seccion 1, desde 2026-11-09; antes 79 KB): no se toco hasta el plan de recursos (2026-11-12: 1920 KB, abajo). Quitar juegos de reserva del OPB daria sitio (154 KB por juego) pero el OPB crece
con la geometria y en la consola solo se ha medido un cuadro: no se toca.

Distancia y que se dibuja de la etapa (ver PARIDAD.md, seccion Graficos): lo del original. Planos 0,1 y 4000 (camara
de PS2, 0x178580), LOD por tamano en pantalla de cada nodo (404B00: se dibuja hasta z = r 2^(umbral-1) / tan(fov_v /
2), umbral 6 o 7) y recorte por esfera de nodos y tiras (`nodos_visibles`, `dibuja_rango`). Lo que el original dibuja
no cabe en el TA de la Dreamcast; medido en Flycast con `-DDIAG_SIN_TOPE` (sin tope; solo para medir, en la consola se
colgaria), salida de PALM a 100 km/h, cada 60 cuadros:

| s (m) | vertices etapa (original) | coche + trafico + efectos | total |
|---|---|---|---|
| 667 | 47365 | 20990 | 68355 |
| 906 | 33299 | 19631 | 52930 |
| 1100 | 24021 | 19299 | 43320 |
| 1452 | 21038 | 20425 | 41463 |
| 1952 | 5944 | 19534 | 25478 |

(con el trafico del LOD 0; ahora coche + trafico + efectos son ~11500.)

Reparto del tope de la etapa (`nodos_visibles_todos`), como lo veria el jugador (desde el 2026-11-13 con
`REPARTO_CERCA` 0,25, el coste por vertice en la clase de LOD, la clase 0 antes que lo cercano y histeresis por nodo:
docs/PLAN.md, Popping; lo de abajo es el reparto de antes, que sigue con sus defines):

- clase de distancia de cada nodo visible por la parte mas cercana de su esfera (4 log2(z - r): pasos del 19 %); se
  dibujan enteras las clases cercanas mientras quepan en 3/4 del tope: lo cercano y la calzada siempre;
- de lo de mas alla, primero se quita lo que el LOD del original quitaria antes: clase de LOD por p = z / (r 2^(umbral
  - 1) / tan(fov_v / 2)), la fraccion de la distancia de LOD de 404B00 (8 log2(p): pasos del 9 %); se quedan los nodos
  grandes (montes, mar, calzada lejana) y se van los pequenos y lejanos;
- lo que la niebla del original (scn_env_fog) ya tapa (63/64 o mas en la parte mas cercana) va a la ultima clase: es
  lo primero que se quita. No se anade ningun fundido propio a la distancia del recorte: la niebla es la del original
  (el fundido de 0,55 lejos a lejos solo si la CPU acorta `lejos`, como antes);
- histeresis: los cortes bajan en el mismo cuadro si no cabe y suben de una clase en una, cada 4 cuadros y con 2 clases
  de holgura: lo del limite no aparece y desaparece de un cuadro a otro;
- el coste estimado de cada clase es la cuenta teorica de sus nodos (`relleno[0]`, al leer el fichero) x `ta_f` x
  `prio_alfa` (lo enviado / lo estimado del cuadro anterior: 0,5-0,9, porque las mallas se recortan una a una); si aun
  asi una tira no cabe, baja el corte y sube `prio_alfa` un 15 %.

Antes se quitaba todo lo que estuviera mas alla de `corte_d` (que bajaba un 20 % si algo no cabia y subia un 6 % por
cuadro: las mallas del limite parpadeaban). Medido (Flycast, mismas pruebas; "distancia efectiva" = la del nodo
quitado mas cercano, por la parte mas cercana de su esfera; antes `corte_d`):

| Prueba | distancia efectiva antes: min / mediana (m) | despues: min / mediana (m) | vertices de la etapa antes / despues (media) |
|---|---|---|---|
| PALM | 60 / 166 | 130 / 224 | 5837 / 15208 |
| LAKE | 119 / 278 | 513 / 660 | 5692 / 15042 |
| ALPI | 111 / 200 | 196 / 387 | 5731 / 11584 |
| CAST | 92 / 185 | 129 / 258 | 5286 / 15730 |
| union de PALM | 85 / 291 | 193 / 655 | 5198 / 13234 |

Mas alla de esa distancia ya no falta todo, como antes, sino solo lo pequeno: los nodos grandes siguen hasta su LOD del
original. `lejos` solo baja (50 m cada 30 cuadros, minimo `LEJOS_MIN` 600 m) si la CPU pasa de `CPU_MS_CORTA` (22 ms
desde el 2026-11-11, antes 15) y vuelve a subir por debajo de `CPU_MS_ALARGA` (18, antes 11,5). Con 15 ms, en Flycast
(PALM, 15,5 + 2,1 ms por cuadro) bajaba a 1100-2200 m en 30 s; con 22 se queda en los 4000 m del original con los
mismos vertices (los limita el TA) y los mismos cuadros por segundo (55,5 / 56). Ver PARIDAD.md, Fundido de entrada.

### Bufer de parametros de 1920 KB: mas distancia (plan de recursos, 2026-11-12)

La VRAM que deja la segunda pasada de la VQ (seccion 1) va al bufer de parametros: `TA_VB_BYTES` 1792 -> 1920 KB
(+128 KB por cuadro, 256 KB de VRAM con el doble bufer). Lo que se dibuja sigue siendo lo del original y en su orden
(`nodos_visibles_todos`: clases de distancia, el LOD de 404B00, la PVS, la niebla); solo hay mas sitio, asi que el
corte llega mas lejos. El tope de la etapa y el resto de cuentas salen solos del bufer (tabla de arriba).

Medido en Flycast (`-DPRUEBA_AUTO -DPRUEBA_FICHA=6 -DPRUEBA_NODO=9 -DPRUEBA_RAMA=0 -DPRUEBA_FIN=400
-DPRUEBA_SIN_TIEMPO -DDIAG_VTX -DDIAG_MS -DDIAG_SIN_CPU`: el piloto de GHOS a la meta de IMPE con COCHE06, el peor
coche y la peor combinacion de VRAM; medianas de las lineas DIAG; antes = 5e6e27a con los datos de antes, despues =
los datos de la VQ y el bufer nuevo):

| | GHOS antes | GHOS despues | IMPE antes | IMPE despues |
|---|---|---|---|---|
| tope de la etapa (KB) | 718 | 846 | 712 | 846 |
| usado por la etapa (KB) | 585 | 582 | 595 | 670 |
| vertices de la etapa | 11985 | 11981 | 12182 | 13731 |
| se dibuja entero hasta (`cerca`, m) | 362 | 512 | 430 | 608 |
| lo primero que se quita (`quitados desde`, m) | 400 | 532 | 484 | 770 |
| zona libre con BK09 + IMPE (KB) | 185 | 266 | | |
| fuera de la zona (KB) | 57-78 | 84-105 | | |

INFARTO (lo mismo con `-DPRUEBA_VARIANTE=2`, pareja CHR1105): zona de 1184 KB, BK09 + IMPE con 170 KB libres en la
zona y 133-154 fuera (con los 92 KB de HAHUD.DAT); IMPE se dibuja entero hasta 560 m y se quita desde 598. Con la
pareja de mas texturas (CHR1919, 54 KB, 29 mas que CHR1105) quedarian ~141 KB: por eso no se ha subido mas (cada
64 KB mas de bufer son 128 de VRAM). En la consola el tope real lo pone ademas la CPU (`CPU_MS_CORTA`, seccion CPU).

### Visibilidad precalculada (PVS, 2026-11-09)

Mucho de lo que el original dibuja de la etapa no se ve (arboles y casas detras de montes, murallas y edificios): se
dibujaba y gastaba TA y CPU. Ahora la conversion calcula que mallas se pueden ver desde cada seccion de la ruta
(`tools/pvs.py` + `tools/c/pvs.c`, llamado desde `conv_tramo.py` y `conv_union.py` al escribir cada SEGnn.DAT /
BKkk.DAT) y la demo no envia las demas (`pvs_paso` en `demo/main.c`); el reparto (`nodos_visibles_todos`) se hace
despues con el coste de lo que queda de cada nodo, asi que lo que sobra va a la distancia.

- Muestras del ojo: cada punto de la ruta (4 m) y la ruta prolongada 32 m en linea recta por cada punta (FIN_EXTRA,
  desde el 2026-11-13), a lo ancho del limite transitable mas 3 m a cada lado (cada 4 m como mucho) y a 0,6, 3,3 y
  6 m sobre el suelo del perfil; en la bifurcacion tambien por la rama derecha (BKD.DAT). Desde
  cada una se dibujan por software cuatro caras alrededor (todos los rumbos: vale para el derrape, los trompos y las
  vistas; cabeceo de -45 a +60 grados), 256 x 350 pixeles por cara de 90 grados.
- Tapan los triangulos de nodos que el LOD de 404B00 dibuja seguro desde ahi (con la fov mas abierta, 100 grados) y
  que no son de una rama de la union ni carteles: los opacos (lista 0) enteros y, desde el 2026-11-13, los de recorte
  (lista 1: fachadas con ventanas, follaje) donde el texel de la UV del pixel y sus ocho vecinos son opacos (mascara
  de la textura; la PowerVR con PT_ALPHA_REF 0x80 y el filtro bilineal no abre ahi ningun hueco); lo transparente no
  tapa. Los triangulos de area nula no pintan. El z-buffer se erosiona un pixel. Cada malla (cada tira de un nodo) se ve si algun pixel que toca (rasterizado
  conservador, con la 1/z mas cercana del triangulo en el pixel) no queda detras; los carteles por su esfera. Se
  recorta contra el plano cercano.
- Secciones de 8 m (2 puntos); a cada una van las muestras cuyo punto de la ruta mas cercano es suyo o de una vecina
  (las de la ruta prolongada, a la de su punta). Los huecos de 8 secciones o menos en los que una malla no se ve se
  rellenan (visible). Hasta el 2026-11-13 las 2 primeras y 2 ultimas secciones llevaban todo (el ojo podia estar en la
  etapa de antes o en la de despues); ahora la demo no usa la PVS con el ojo a mas de 32 m de una punta (`PVS_FIN`).
- Fichero (ORD7 compatible): nsecciones con el bit 31; por seccion las mallas que cambian respecto a la anterior (XOR),
  en bytes (diferencias). La demo lleva la mascara de la seccion del punto de la ruta mas cercano al ojo y la mueve
  aplicando listas (adelante o atras) y lleva por nodo los bytes teoricos y vertices de lo visible. Si el ojo esta
  fuera de lo muestreado (mas de 3 m fuera del limite, mas de 6 m sobre el suelo, mas de 32 m mas alla de una punta
  de la ruta, otra rama u otra etapa), ese modelo se dibuja entero como antes. `-DSIN_PVS` lo desactiva (para comparar); `DIAG_VTX` imprime `pvs` (en uso en etapa,
  union, siguiente) y `-N` (vertices de nodos en la vista que quita).
- RAM: cada SEGnn.DAT crece lo que su PVS, con un tope de 300 KB (`MAX_KB`: si no cabe se rellenan huecos mayores;
  METR, SEG13, el mayor, queda en 235 KB con huecos de 128 secciones y le quedan 70 % de las mallas en vez de 41 %;
  SEG04 258 KB con 64); las uniones 1-12 KB. El hueco de la etapa es el del SEGnn.DAT mayor (seccion 1): 7796 KB con
  este juego de datos (el anterior, sin PVS, ya tenia un SEG13 de 7829 KB); en carrera, con la union de METR leida,
  1156 KB libres (Flycast, `DIAG_VTX`). Mas la mascara (1 bit por malla, <= 6 KB) y 8 bytes por nodo. CPU: aplicar una
  lista por seccion (unos 400 bytes) y una prueba de bit por malla.
- Conversion: 2-9 min por etapa y 15-50 s por union con 4 nucleos (la de todo el curso, ~1 h 30 min).

Medido en Flycast (`DIAG_VTX`, `-DDIAG_SIN_CPU`, PRUEBA_AUTO a 100 km/h, congelado en el paso 300 del crono para que
las dos versiones esten en el mismo sitio; misma posicion con y sin `-DSIN_PVS`):

| Prueba (s) | vertices de la etapa enviados sin / con PVS | TA de la etapa sin / con (KB) | nodos en vista y LOD (lo que dibujaria el original), vertices sin / con PVS | distancia efectiva sin / con | pixeles distintos sin tope / con tope (fuera del coche) |
|---|---|---|---|---|---|
| PALM (1656 m) | 16422 / 11676 | 808 / 586 | 20238 / 15216 | 4000 / 4000 (sin el, recorte de la clase de LOD 62) | 0 / 0 |
| LAKE (2838 m) | 9309 / 7994 | 453 / 391 | 12259 / 9622 | 4000 / 4000 | 0 / 0 |
| ALPI (2504 m) | 14437 / 7083 | 706 / 360 | 17497 / 8238 | 4000 / 4000 | 0 / 0 |
| CAST (2462 m) | 15790 / 8840 | 781 / 443 | 88518 / 12469 | **192 / 4000** | 0 / 469 (la muralla del fondo que sin PVS se recortaba) |
| FORE (2187 m) | 16499 / 8504 | 810 / 430 | 20681 / 10972 | 4000 / 4000 | 0 / 0 |
| union de PALM (262 m dentro) | 9946 / 9946 | 486 / 486 | 14938 / 14938 | 4000 / 4000 | 0 / 0 |

En la union (bifurcacion, abierta) no se quita nada: desde alguna muestra se ve todo (BKkk.DAT de bifurcacion: 100 %
de las mallas; las metas 47-98 %). Media de las mallas que quedan por seccion (conversion): PALM 74 %, LAKE 60 %, ALPI
35 %, CAST 23 %, FORE 45 %, DESE 31 %, CLOU 35 % (de todas las del fichero; de lo que esta en la vista desde el
centro de la ruta: PALM 82 %, LAKE 78 %, ALPI 56 %, CAST 37 %, FORE 49 % de los vertices).

En marcha (sin congelar, 2 min desde PRUEBA_FIN; las dos versiones no pasan exactamente por los mismos sitios):

| Prueba | vertices de la etapa enviados (media) sin / con | lo que dibujaria el original sin / con PVS (media) | distancia efectiva min / mediana sin -> con (m) | cuadros sin ningun corte sin / con |
|---|---|---|---|---|
| PALM | 13781 / 13605 | 35359 / 30751 | 128 / 443 -> 161 / 527 | 28 / 35 % |
| LAKE | 14111 / 13934 | 32971 / 26539 | 173 / 671 -> 206 / 926 | 37 / 45 % |
| ALPI | 13116 / 11223 | 29159 / 18072 | 193 / 450 -> 192 / 4000 | 38 / 62 % |
| CAST | 15535 / 14343 | 62104 / 25118 | 131 / 257 -> 160 / 550 | 10 / 38 % |
| FORE | 12785 / 10099 | 28364 / 17495 | 225 / 641 -> 321 / 4000 | 49 / 70 % |
| final de PALM y su union | 12937 / 11314 | 30787 / 22022 | 128 / 647 -> 160 / 4000 | 43 / 60 % |

(distancia efectiva: la del nodo quitado mas cercano por el reparto, 4000 si no se quita nada). Donde el tope ya
cortaba, lo ganado va a la distancia (mismos vertices, mas lejos); donde no, se envian menos vertices.

Imagen: capturas congeladas (5 por prueba) con y sin PVS, en dos modos: con el reparto normal y sin tope ni reparto
(`-DDIAG_SIN_TOPE` y los cortes de `nodos_quita` quitados en la copia de prueba), comparadas pixel a pixel fuera del
coche del jugador (su luz y el piloto del cartel cambian solos aun congelado): 0 pixeles distintos en las seis pruebas
sin tope y en cinco con tope; en CAST con tope, lo distinto es lo que el PVS deja meter (una muralla del castillo al
fondo). Capturas en el scratchpad (`pvs/*_tope.png`, `pvs/*_todo.png`).

### PVS: puntas de la ruta, recorte que tapa y lo que no se ve nunca (2026-11-13)

Demo 38: en la salida de PALM los edificios de la calle de la derecha (de 80-100 m en adelante) salian palidos, azul
y blanco. Causa: con el ojo en la seccion 1 de SEG00 (las dos primeras secciones llevaban todo) la etapa entera estaba
en la vista: 71131 vertices desde la camara de la salida (`DIAG_VTX`: orig 78447) para un tope de la etapa de unos
16000; el reparto (prio_d 24: entero hasta 76 m; prio_p 5) quitaba lo de mas alla que no fuera muy grande: los bajos y
las tiendas (nodo 548, opaco) se iban y las fachadas con ventanas de la lista de recorte (nodo 550: alfa 0 en las
ventanas, el original las dibuja asi y se ve lo de detras) se quedaban flotando, con el cielo a traves y debajo. No era
la niebla del limite (igual con `-DSIN_NIEBLA_LIMITE`), ni la del original (densidad 0,0002 en PALM), ni la VQ, ni
texturas rebajadas (0), ni el LOD de 404B00 (igual sin el).

Cambios (`tools/pvs.py`, `tools/c/pvs.c`, `pvs_paso`):
- Sin secciones llenas: muestras tambien en la ruta prolongada 32 m por cada punta; la demo no usa la PVS con el ojo
  mas alla (`PVS_FIN`).
- Los triangulos de recorte tapan donde su textura tapa seguro (mascara erosionada un texel).
- Prueba por triangulo; los de area nula no se prueban. Con `PVS_QUITA=1` (solo etapas, `conv_tramo.py`) se calcula
  que triangulos no se ven nunca desde un volumen ancho (8 m fuera del limite, hasta 12 m de alto, 64 m mas alla de las
  puntas) y salen del fichero (tiras partidas, texturas sin uso fuera). En PALM son 122 de 109980 triangulos (0,1 %),
  ninguna textura: lo que no se ve desde ningun sitio casi no existe en los datos del original y no cambia ni la RAM
  ni la VRAM; dobla el tiempo de la conversion y no tiene la guarda de `pvs_paso` para las camaras de las escenas, asi
  que va apagado.
- Culling: los materiales de las etapas de PS2 (tabla 4 del registro, +04) llevan las banderas de los del PC (408F90:
  bit 1 dos caras; el PC pone CULL_CW en el resto): en las 66 etapas 458 de 8991 materiales y 4425 de 80503 tiras son
  de dos caras. Pero el original de PS2 no recorta caras: el GS no puede y el microcodigo del VU1 (PARIDAD.md, Tiras
  del VU1) solo pone el ADC por el bit 1 de la y y por el recorte. La demo sigue con `PVR_CULLING_NONE` (con culling
  se perderian caras que el original ve por detras); la PVS ya quita las caras de atras de lo cerrado, que tapan las
  de delante. En la PowerVR el culling no ahorra TA (los vertices se envian igual), solo relleno.

Medido (datos regenerados; la conversion de las 62 etapas, ~4 h con dos a la vez):
- Conversion, de lo que queda por seccion (vertices de nodos del fichero): media de las 62 etapas 43,5 -> 39,5 %; las
  dos primeras y las dos ultimas secciones de 100 % a 9-79 % (PALM: salida 71131 -> 56506 vertices en la vista desde
  la camara de la carrera, 100 m despues 58114 -> 49333); las listas de las 62 etapas 2093 KB menos en el disco (SEG46,
  la mayor y la que fija el hueco de la etapa: 8314 -> 8309 KB; SEG13 crece 46 KB, en sus 284 KB de listas). La VRAM y
  las texturas no cambian. Las 262 uniones (regeneradas tambien, ~1 h 15 min): 99,1 % de media antes y despues (abiertas:
  desde alguna muestra se ve casi todo); UNIONES.PAK 10 KB menos.
- Flycast (`DIAG_VTX`, `-DPRUEBA_AUTO -DPRUEBA_NODO=n`, 100 s desde el principio de la etapa, el mismo binario con los
  datos de antes y los de ahora):

| Etapa | vertices de la etapa enviados | TA de la etapa (KB) | lo que dibujaria el original tras la PVS: media (maximo) | nodos quitados por el reparto (media) | mas cercano quitado, mediana (m) | entero hasta (m, media) |
|---|---|---|---|---|---|---|
| PALM (0) | 13958 / 13894 | 681 / 680 | 41732 (98059) / 40679 (97383) | 253 / 243 | 112 / 119 | 456 / 500 |
| ALPI (2) | 10375 / 10521 | 517 / 523 | 16376 (38540) / 16472 (38671) | 17 / 17 | 4000 / 4000 | 1836 / 1664 |
| FORE (4) | 9816 / 7687 | 482 / 381 | 15728 (75303) / 9442 (19459) | 58 / 2 | 4000 / 4000 | 2056 / 3061 |
| SNOW (8) | 10443 / 9952 | 503 / 480 | 22725 (66868) / 21009 (45600) | 122 / 102 | 3900 / 3950 | 1761 / 1889 |
| IMPE (13) | 11511 / 11604 | 563 / 568 | 27065 (75113) / 25264 (67621) | 116 / 103 | 2286 / 2286 | 1056 / 1020 |

  (las dos pasadas no van exactamente por los mismos sitios; el maximo es el de las primeras secciones). Donde el tope
  cortaba lo ganado va a la distancia (PALM: lo entero de 456 a 500 m); donde no, se envia menos (FORE: -22 %).
- Imagen: (1) por software, con prueba de alfa y la PVS de la seccion (ids de malla, 640 x 480, ojo al azar en el
  volumen de la carrera y la ruta prolongada, rumbo y cabeceo al azar; `pvs_paso` con su guarda): 0 pixeles distintos
  de los ficheros de antes enteros en 60 vistas de SEG00 y SEG01 y 40 de SEG04, 08, 13, 22, 29, 37 y 46, y en 120
  vistas desde las camaras de la escena de la salida de PALM (`DIAG_SALIDA`: ojo a menos de 2,4 m del eje y entre 0,75
  y 3,95 m de alto); (2) Flycast congelado en el crono 900 (`DIAG_CONGELA`, sin tope ni reparto) en las cinco etapas:
  0 pixeles distintos fuera del coche y del rotulo Rebufo del HUD, que parpadea (en el tunel de SNOW la luz cambia de
  un cuadro a otro: dos de las tres capturas iguales a las de `-DSIN_PVS`, la otra cambia igual con cualquier dato).
- Salida de PALM (nav.sh): los edificios de la calle de la derecha salen enteros con el reparto de antes
  (`-DREPARTO_CERCA=0.75f`) y con el de ahora.

El diagnostico `pvr_colgado()` (si `pvr_wait_ready` falla 5 veces seguidas escribe en la imagen el estado, los
vertices, el registro de errores y el uso de VB y OPB) se queda: es lo que permite medir en la consola.

### Sombra del coche y marcas de las ruedas (2026-11-08)

La sombra del coche del jugador va como en el original: volumenes de sombra (+08 y +10 de la disposicion) extruidos
por la luz del sol (PARIDAD.md, Sombras y marcas). En la PowerVR es un volumen modificador en la lista OP_MOD en modo
"cheap shadow" (`sombra_dibuja` en `demo/main.c`): lo opaco y lo recortado de la escena y del trafico (cabeceras con el
bit de modificador; el coche del jugador no) que queda dentro se multiplica por 160/255.

- OPB: la lista OP_MOD necesita sus bloques en cada tesela. Se pasan los translucidos de 16 a 8 palabras y los
  modificadores opacos llevan 8: `{32, 8, 8, 0, 16}` = 64 palabras por tesela, lo mismo que antes
  (`{32, 0, 16, 0, 16}`): la VRAM del OPB no cambia (384 KB por juego). Los translucidos con mas de 7 punteros en una
  tesela enlazan bloques de la reserva comun (4 juegos), que en la consola iba al 30 % en el cuadro medido.
- TA: cada triangulo del volumen son 40 bytes teoricos (palabra ISP y 9 floats) x `ta_f`; el volumen va entero o no va
  (`ta_cabe` no puede cortarlo: un volumen sin su ultimo triangulo no se cierra). Medido (Flycast, `DIAG_VTX`, campo
  `sombra`): 118-186 triangulos por cuadro, 4-7 KB teoricos (7-12 KB contados). Solo los dibuja el coche del jugador
  (el trafico lleva su sombra plana). Con los trozos convexos (2026-11-12): 172-186 en el F40 (9 volumenes), 324-332
  (13 KB teoricos) en el 512 BB (20 volumenes, que antes no tenia sombra: el cargador solo admitia 8).
- Paridad: la PowerVR decide dentro / fuera por par / impar de las caras del volumen delante de cada pixel (Flycast
  igual: plantilla con XOR), el original cuenta (+1 / -1 en la plantilla). Con las mallas tal cual, donde la silueta
  extruida se dobla (entre el capo y la cabina) la sombra salia par (vacia); por eso cada parte conexa va en trozos
  convexos (`tools/conv_coche.py volumenes` / `rebanadas`): 6-20 volumenes por coche (hasta SVOL_MAX = 32), y la
  PowerVR junta los volumenes (sombra si el pixel esta dentro de alguno). Antes cada parte iba entera como su
  envolvente: en la carroceria la envolvente unia por debajo los bultos de las ruedas y su cara de abajo quedaba en la
  calzada. Las cuentas de la RAM: SVL1 crece 1,6-7 KB por coche; COCHE04 (el F40) queda en 423,6 KB del bloque fijo de
  424 (antes 420,5).
- Marcas (`efectos_paso` / `efectos_dibuja`): anillos del original de 256 + 64 + 64 cuadrilateros (4 vertices, 108
  bytes teoricos cada uno; solo los de menos de 250 m delante): 41 KB teoricos como mucho. Texturas: EFECTOS.DAT, 3 de
  64x32 ARGB4444 (12 KB de VRAM).
- VRAM: la sombra plana +0C anade su textura (128x32) a cada COCHEnn.DAT: COCHE06 pasa de 187 a 196 KB (el de mas
  texturas). Medido el 2026-11-08 (Flycast, `-DPRUEBA_FICHA=6 -DPRUEBA_NODO=9 -DPRUEBA_RAMA=0 -DPRUEBA_FIN=400`):
  BK09 + IMPE (SEG16) **51 KB libres** (antes 88: -9 del coche, -12 de EFECTOS.DAT y el resto de otros cambios del
  mismo dia en el arbol); IMPE + su meta BK13 (antes 79) queda, por la misma diferencia, en unos 42 KB (sin medir).
  Si hace falta sitio: la sombra plana es negra con 16 niveles de alfa (cabria en 4 bits con paleta: 2 KB en vez de
  8) y lo mismo las marcas.

### Suelos: listas del estado del GS, mezcla aditiva y mipmaps (2026-11-09)

Ver PARIDAD.md, Suelos. Coste medido (Flycast, `DIAG_VTX`, datos regenerados con `tools/conv_union.py`):

- VRAM: los mipmaps de las texturas cuadradas del suelo (6-27 por etapa) suman un tercio de los indices de su VQ (el
  libro no crece) o de sus texeles si son de menos de 32x32; si la VQ con niveles pasa del error RMS 9 la textura va
  sin mipmaps. Texturas por fichero: SEG00 492 -> 519 KB, SEG03 556 -> 469 (la calzada y lo que era 4444 por error
  pasa a VQ 565), SEG05 623 -> 634, SEG06 726 -> 753, SEG10 665 -> 700, SEG13 775 -> 505, SEG16 880 -> 893, BK09 213
  -> 215, BK13 214 -> 217. Peor caso medido (COCHE06, `-DPRUEBA_FICHA=6`): IMPE + su meta BK13 (`-DPRUEBA_NODO=13
  -DPRUEBA_FIN=400`) **51 KB libres** (antes 67 KB), BK09 + IMPE (`-DPRUEBA_NODO=9 -DPRUEBA_RAMA=0 -DPRUEBA_FIN=400`)
  **53 KB** (antes 69 KB). Si hace falta sitio, lo primero: quitar los mipmaps de IMPE (13 KB) o las ideas de la
  sombra plana (arriba).
- TA y OPB: los mismos vertices y casi las mismas cabeceras (3 texturas de PALM llevan una entrada por lista). Pasan
  de la lista transparente a la de recorte o a la opaca miles de tiras (mallas transparentes de los ficheros: PALM 6925
  -> 295, METR 5933 -> 4546, CAPE 601 -> 84) y al reves las que el original mezcla (ALPI 992 -> 1793, INDU 269 ->
  1042). Los translucidos ordenados (autosort) son los caros para la PowerVR; los de recorte tienen 16 palabras por
  tesela en el OPB (los translucidos 8).
- CPU: nada (las listas, la mezcla y los mipmaps van en los ficheros y en las cabeceras).
- Mipmaps de la PowerVR: solo texturas cuadradas twiddled o VQ; datos de 16 bits con 6 bytes de relleno y los niveles
  de 1x1 a la base (el de lado 2^k en 0x6, 0x8, 0x10, 0x30, 0xB0...); VQ con el libro y los indices de los niveles
  seguidos (0x0, 0x1, 0x2, 0x6, 0x16, 0x56... tras el libro; el de 1x1 un bloque de 2x2 de su color). La direccion de
  la textura es la de siempre (con el libro reducido, 2048 - 8 N bytes antes).

### Piloto y acompanante (CHR.DAT, 2026-11-09)

Ver PARIDAD.md (Coches: el piloto y la acompanante). Medido en Flycast (`DIAG_VTX`, que ahora da `rob` = vertices de
los personajes y us de CPU del cuadro anterior):

| | Valor |
|---|---|
| Vertices dibujados | 2698 por cuadro (piloto 1238, acompanante 1460; 325 tiras de 8,3 de media; una de las dos manos) |
| TA | 80 KB teoricos (`ta_teo`), 139 KB contados (x 1,75); van en lo "que no es la etapa": el reparto de `ta_cabe` quita de la etapa lo que no cabe (PALM con el 360 Spider: 16800-17040 vertices de etapa sin ellos, 12630-13640 con ellos; total del cuadro igual, 26300-27600; sin `TOPE` ni `CORTO`) |
| VRAM | 22 KB (7 texturas, 5 en VQ; de 106 KB en 16 bits), siempre subidas |
| RAM | CHR.DAT 177 KB en el monton (199 KB menos los texeles; 2026-11-10: 219 KB con los 20 movimientos de la meta del piloto) + ~76 KB de tablas fijas (motor: 2 x 31 KB; matrices de las piezas 9 KB); META.DAT 110 KB desde el arranque (escena de la meta, demo/meta.c) y 30 KB del AICA (efecto 0x96) solo durante la meta |
| CPU (Flycast) | 3,2 ms por cuadro: 0,76 la logica y el motor (dos esqueletos de 53 y 50 huesos con IK), 2,45 la mezcla y la luz por vertice (una pasada de ftrv por matriz; color por tabla de 33 valores de n.l por material) |

2026-11-11 (la pareja de la carrera, PARIDAD.md Coches: la pareja de la carrera): ya no hay CHR.DAT sino CHRPAR.DAT y
una CHRppaa.DAT por pareja (28). En la RAM un bloque fijo de 272 KB desde el arranque (la mayor sin texeles, CHR1919:
269 KB; la de OUTRUN2SP 214 KB: 58 KB menos de RAM libre que antes con cualquier pareja; medido en Flycast al arrancar:
en uso 13006 KB, libre 938 KB, 742 KB seguidos en la cima, ya con el frontal de recreativa). La pareja se lee en el hueco de la union al empezar la
carrera si cambia; VRAM de 7 KB (CHR1809 / 0918) a 85 KB (CHR0505) segun la pareja, en pvr_mem, entre carreras.
Vertices de 2063 (CHR1809) a 4614 (CHR1919) frente a 3102 de la de OUTRUN2SP; 194 matrices como mucho (CHR_MT 200).

RAM (antes de 2026-11-11): CHR.DAT se lee al arrancar, antes que los huecos y la ruta (lo que se pide despues troceaba el monton), y nada mas
se pide luego (tablas fijas). Aun asi la ruta de la carrera, que se pedia otra vez (`realloc`, ~700 KB seguidos) al
salir de una etapa con mas puntos que la anterior, ya no cabia: la cima del monton quedaba 177 KB mas arriba y el
hueco era de 664 KB (prueba GHOS: "RUTA: sin 704 KB contiguos (RAM libre 904 KB)"). Ahora `ruta_pon` suelta la ruta
vieja antes de pedir la nueva y la primera vez la pide con 300 puntos de mas (`RUTA_HOLGURA`, 66 KB; las etapas
tienen 1156-1375 puntos): la de salida de cualquier carrera cabe en el mismo bloque. RAM libre medida (Flycast,
`-DPRUEBA_AUTO -DPRUEBA_FICHA=6 -DPRUEBA_RAMA=0 -DPRUEBA_FIN=400`):

| Momento | Sin personajes | Con personajes |
|---|---|---|
| INDU: BK07 + BKD (el peor) | 882 KB | 709 KB |
| METR (SEG13) y su meta BK11 | 979-982 KB | 806-809 KB |
| GHOS: BK09 + BKD | 901 KB | 721 KB |

VRAM del peor caso (mismas pruebas): IMPE + su meta BK13 51 KB sin personajes, 29 KB con ellos
(`-DPRUEBA_NODO=13 -DPRUEBA_FIN=300`); GHOS -> IMPE: SEG16 subida con BK09 aun en VRAM 53 / 30 KB. OJO, de antes y sin
relacion con los personajes (pasa igual sin CHR.DAT): en esa misma prueba (`-DPRUEBA_NODO=9`), al pedir despues la meta
BK13 sale "Sin memoria de video para la etapa" (la VRAM queda troceada al soltar BK09; empezando en IMPE, BK13 sube
con 51 KB libres). PENDIENTE: compartir las texturas repetidas de cs_BK_PALM o subir las uniones en un hueco fijo de
VRAM.

### Memoria de video del curso y del HUD (2026-11-09)

**Fallo.** En la ruta GHOS -> IMPE la meta BK13 no subia ("Sin memoria de video para la etapa" y la carrera parada en
un bucle; tambien sin CHR.DAT). Reproducido en Flycast con el codigo y los datos de antes (`-DPRUEBA_AUTO
-DPRUEBA_FICHA=6 -DPRUEBA_NODO=9 -DPRUEBA_RAMA=0 -DPRUEBA_FIN=400 -DDIAG_VTX`): al pedir BK13 en IMPE (s 9812) habia
**253 KB libres** y BK13 necesita 219 KB, pero no contiguos. Causa: cada textura de las etapas y uniones se pedia a
`pvr_mem` (el dlmalloc de KallistiOS) una a una: GHOS abajo, BK09 encima; se suelta GHOS (hueco de 771 KB); IMPE
(893 KB) llena ese hueco y sigue por encima de BK09; se suelta BK09 y queda un hueco de 217 KB entre trozos de IMPE:
lo libre quedaba repartido en huecos menores que las texturas grandes de BK13. Empezando en IMPE (sin pasar por GHOS)
BK13 si subia. Ademas el margen era minimo: 29-31 KB en IMPE + BK13, BK09 + IMPE y BK08 + IMPE (COCHE06, personajes).

**Medida en host.** `tools/vram.py datos/ [--zona KB]` suma las texturas de cada .DAT como la demo (antes, un bloque de
`pvr_mem` por textura: tamano + 4 redondeado a 32, `request2size` de pvr_mem_core.c; ahora, alineadas a 32 en la zona
del curso) para todas las combinaciones del arbol (etapa + su union, union + etapa de cada rama), lo que se repite
entre la union y su etapa y lo fijo (coche, trafico, personajes, sol). Lo que no esta en esos .DAT se midio aparte: HUD
de carrera 776 KB (23 texturas, casi todas ARGB4444 sin comprimir), letreros 144 KB, efectos 14 KB, pausa ~39 KB (solo
en pausa).

**Cambios** (ninguno cambia lo que se ve, salvo el ultimo recurso del punto 4, que no se da en ninguna combinacion):

1. Zona del curso (`demo/main.c`: `ar_reserva`, `vram_pide`, `sube_tramo`). Al empezar la carrera (`curso_reinicia`,
   ya subidos el coche y el HUD) se pide a `pvr_mem` un solo bloque con lo libre menos `CURSO_VRAM_RESERVA` (48 KB) y
   lo que pedira la pausa (`menu_pausa_vram`); si `pvr_mem` estuviera troceado, el mayor bloque que cabe (busqueda a
   32 KB). Las etapas se suben desde abajo y las uniones desde arriba. Nunca hay mas de una etapa y una union, y cada
   una se suelta entera antes de que entre la siguiente de su lado (la etapa que se deja antes de pedir la siguiente;
   la union UNION_LIBERA m despues de llegar a la etapa nueva, antes de pedir la siguiente union): no queda ningun
   hueco y cabe cualquier combinacion que sume menos que la zona. Las texturas van alineadas a 32 sin la cabecera de
   dlmalloc (3-6 KB menos por combinacion). Las grandes se suben primero (por si alguna tuviera que ir a `pvr_mem`).
   Al volver al menu (`curso_al_menu`, 60 ms despues, cuando la PowerVR ya no las lee) se sueltan la union, la etapa
   siguiente, las texturas de la etapa y la zona: el menu no dibuja la etapa y asi tiene esa VRAM para sus pantallas
   (antes, tras una carrera acabada en IMPE, el menu tenia 1117 KB menos; al arrancar, los 525 KB de PALM menos; en el
   menu de arranque ahora quedan 1521 KB libres con COCHE06). La etapa de salida sigue en su hueco de la RAM y se
   vuelve a subir desde ahi (sin leer el GD). Las cabeceras guardadas del cielo (`cielo_cab`, por direccion) se borran
   al soltar texturas: con la zona las direcciones se reutilizan siempre.
2. La meta comparte con su etapa las texturas iguales (`tex_igual`: mismo tamano, formato y bytes). Cada meta (BKkk de
   las etapas finales) lleva el cielo de su etapa y parte de cs_BK_<zona> que ya estan en la etapa: TULI 114 KB, METR
   186, RUIN 74, IMPE 94, CAPE 131. Las dos se quedan hasta el final de la carrera. En las bifurcaciones no se
   comparte: la etapa se suelta antes que la union, y las de cs_BK_PALM (comunes a todas las uniones, 22 texturas,
   130 KB) no ahorran nada porque nunca hay dos uniones a la vez.
3. HUD de carrera con paleta (`comun/hud.c`, `pal_reparte`). 17 de sus texturas ARGB4444 tienen 16 colores distintos
   o menos (paneles, cifras de puntos y crono, marchas, mapa de ruta, la parte pequena de cada tacometro) y 19 entre 17 y
   256 (cifras del tiempo, tacometros, rebufo, avisos de bifurcacion y tiempo extra): vienen de texturas de PS2 con
   CLUT. Se suben con indices de 4 u 8 bits y una paleta ARGB4444 de la PowerVR con exactamente sus colores (los
   tacometros comparten banco, las cifras del tiempo tambien: 4 bancos de 8 bits y 8 de 4 de las 1024 entradas), asi
   que cada texel da el mismo valor de 16 bits que antes: **-254 KB** (776 -> 522 KB con el tacometro del Testarossa).
   Se quedan como estaban la de los avisos de salida y meta (512x256, 576 colores), las ARGB1555 de la velocidad (sus
   colores no caben exactos en una paleta 4444) y las VQ. Comprobado en Flycast con la misma imagen congelada antes y
   despues (`-DPRUEBA_AUTO -DPRUEBA_GUION`, crono 300): 0 pixeles distintos en paneles, cifras, tacometro y marchas
   (los 7001 distintos son el coche, cuya luz cambia sola aun congelado, la aguja y el punto que parpadea en el mapa).
4. Si aun asi algo no cabe (no pasa en ninguna combinacion; la consola podria diferir): la textura va a `pvr_mem` fuera
   de la zona; si tampoco, `vram_apuro` echa lo prescindible (las texturas del HUD que no se han dibujado en 8
   cuadros, que vuelven solas el cuadro en que se quieren dibujar, y lo pendiente de liberar del HUD y los menus) y
   reintenta; como ultimo recurso la textura se sube rebajada (`tex_rebaja`: 1/2, 1/4... de lado en 16 bits, cada
   texel la media de los que cubre: se ve borrosa) y si ni eso cabe, una gris de 8x8. La carrera ya no se para por la
   VRAM (antes: mensaje y bucle infinito). `CURSO: GOAL` y `DIAG` dicen cuantas texturas se rebajaron (`reb`).

No hicieron falta (no se han hecho): quitar los mipmaps de IMPE (~13 KB), subir el umbral de VQ ni paletas en las
texturas de las etapas.

VRAM por combinacion (KB; con COCHE06, el coche de mas texturas, trafico, HUD, personajes, efectos y sol). Antes: suma
con la cabecera de dlmalloc; libre = 1146 - suma (lo que quedaba para el curso: 29-31 KB medidos en las tres peores),
sin contar que estaba troceada. Despues: lo que ocupa en la zona (sin lo compartido) y libre = zona (1312 KB medidos) -
ocupado + 87 KB fuera de la zona (reserva y pausa). Calculado con `tools/vram.py`; las cifras en negrita se midieron
en Flycast (`DIAG_VTX`, lineas `VRAM:` y `CURSO:`) y coinciden con el calculo a 1-2 KB:

| Combinacion | Etapa | Union | Antes: suma | Antes: libre | Compartido | Despues: en la zona | Despues: libre |
|---|---|---|---|---|---|---|---|
| PALM + BK00 | 525 | 157 | 681 | 465 | 0 | 675 | 724 |
| BK00 + LAKE | 474 | 157 | 631 | 515 | 0 | 625 | 774 |
| BK00 + ALPI | 639 | 157 | 796 | 350 | 0 | 790 | 609 |
| LAKE + BK01 | 474 | 157 | 631 | 515 | 0 | 625 | 774 |
| BK01 + CAST | 421 | 157 | 578 | 568 | 0 | 574 | 825 |
| BK01 + FORE | 703 | 157 | 859 | 287 | 0 | 856 | 543 |
| ALPI + BK02 | 639 | 217 | 856 | 290 | 0 | 850 | 549 |
| BK02 + FORE | 703 | 217 | 919 | 227 | 0 | 916 | 483 |
| BK02 + DESE | 314 | 217 | 531 | 615 | 0 | 528 | 871 |
| CAST + BK03 | 421 | 217 | 638 | 508 | 0 | 634 | 765 |
| BK03 + CLOU | 569 | 217 | 785 | 361 | 0 | 783 | 616 |
| BK03 + INDU | 590 | 217 | 807 | 339 | 0 | 801 | 598 |
| FORE + BK04 | 703 | 217 | 919 | 227 | 0 | 916 | 483 |
| BK04 + INDU | 590 | 217 | 807 | 339 | 0 | 801 | 598 |
| BK04 + SNOW | 756 | 217 | 973 | 173 | 0 | 969 | 430 |
| DESE + BK05 | 314 | 217 | 531 | 615 | 0 | 528 | 871 |
| BK05 + SNOW | 756 | 217 | 973 | 173 | 0 | 969 | 430 |
| BK05 + GHOS | 771 | 217 | 988 | 158 | 0 | 985 | 414 |
| CLOU + BK06 | 569 | 169 | 737 | 409 | 0 | 735 | **664** (medido) |
| BK06 + TULI | 682 | 169 | 851 | 295 | 0 | 846 | **553** (medido) |
| BK06 + METR | 509 | 169 | 678 | 468 | 0 | 673 | 726 |
| INDU + BK07 | 590 | 217 | 807 | 339 | 0 | 801 | **598** (medido) |
| BK07 + METR | 509 | 217 | 726 | 420 | 0 | 721 | **678** (medido) |
| BK07 + RUIN | 418 | 217 | 634 | 512 | 0 | 632 | 767 |
| SNOW + BK08 | 756 | 217 | 973 | 173 | 0 | 969 | **430** (medido) |
| BK08 + RUIN | 418 | 217 | 634 | 512 | 0 | 632 | **767** (medido) |
| BK08 + IMPE | 898 | 217 | 1115 | 31 | 0 | 1109 | **290** (medido) |
| GHOS + BK09 | 771 | 217 | 988 | 158 | 0 | 985 | **414** (medido) |
| BK09 + IMPE | 898 | 217 | 1115 | 31 | 0 | 1109 | **290** (medido: 202 en la zona + 87) |
| BK09 + CAPE | 587 | 217 | 804 | 342 | 0 | 799 | **600** (medido) |
| TULI + BK10 | 682 | 232 | 914 | 232 | 114 | 795 | **604** (medido) |
| METR + BK11 | 509 | 251 | 760 | 386 | 186 | 568 | **831** (medido) |
| RUIN + BK12 | 418 | 222 | 640 | 506 | 74 | 564 | **835** (medido) |
| IMPE + BK13 | 898 | 219 | 1117 | 29 | 94 | 1017 | **382** (medido: 294 en la zona + 87) |
| CAPE + BK14 | 587 | 191 | 778 | 368 | 131 | 643 | **756** (medido) |

Peor caso: BK08 + IMPE y BK09 + IMPE, **290 KB libres** (antes ~30), e IMPE + BK13 **382 KB** (antes 29 y troceada).
Con un coche de menos texturas la zona es mayor (lo que le sobra al coche).

Verificacion en Flycast (`-DPRUEBA_AUTO -DPRUEBA_FICHA=6 -DPRUEBA_FIN=400 -DPRUEBA_V=250 -DPRUEBA_SIN_TIEMPO -DDIAG_VTX`;
`PRUEBA_SIN_TIEMPO`, nuevo, no deja que se acabe el tiempo para llegar a la meta saliendo de 400 m antes del final de
la etapa del nivel 3), las cinco metas hasta GOAL, cada una dos o tres carreras seguidas (GOAL, menu, carrera otra
vez: mismas cifras en cada vuelta, sin perder VRAM): GHOS -> IMPE (`-DPRUEBA_NODO=9 -DPRUEBA_RAMA=0`, el fallo de
antes), SNOW -> IMPE (`8`, `1`), CLOU -> TULI (`6`, `0`), INDU -> METR (`7`, `0`), SNOW -> RUIN (`8`, `0`) y GHOS ->
CAPE (`9`, `1`): 0 texturas rebajadas, ninguna fuera de la zona; lo libre medido coincide con `tools/vram.py` a
1-2 KB (tabla). Ultimo recurso: `-DPRUEBA_NODO=13 -DPRUEBA_FIN=2000 -DPRUEBA_VRAM_KB=700` (zona de 700 KB y el resto de
la VRAM ocupada salvo la reserva): IMPE no cabe, el apuro echa el HUD (522 KB, aun sin dibujar), 26 texturas van
rebajadas o grises (edificios borrosos), el HUD vuelve al dibujarse y la carrera llega a GOAL sin pararse.

### RAM del arranque y del menu (2026-11-09)

**Fallo** (recorrido completo por el menu, sin `PRUEBA_*`): (1) la pelicula de inicio no salia ("VIDEO MVATTR.VQV:
sin memoria (anillo 0x0 de 384 KB ... RAM libre 235 KB)"); (2) las pantallas de coche, cambio y musica salian vacias
("menu: pantalla 3/4/5 sin VRAM (libre 1949K ...)" con 1,9 MB de VRAM libres); (3) en la carrera no se dibujaba la
carroceria del coche ("coche: ficha 9 fuera de la VRAM (la pide el menu)" y nunca se volvia a cargar). Las pruebas con
`PRUEBA_AUTO` / `PRUEBA_FICHA` no pasan por la pelicula ni por el menu y no lo veian.

**Causa: una sola, RAM.** No era VRAM. Lo residente fue creciendo hasta que el monton del arranque y del menu se quedo
sin bloques grandes seguidos: los personajes (88803b4: CHR.DAT 177 KB + 76 KB de tablas; con el codigo de 4d90759 y
los mismos datos la pelicula aun salia, con el anillo minimo de 512 KB; con el de 88803b4 ya no) y luego BO.DAT
(d98608f, 74 KB). Medido en Flycast al arrancar (lineas temporales con `ram_kb` y `mallinfo`):

| Paso | En uso (KB) | Libre (KB) |
|---|---|---|
| Programa y BSS (anillo de la musica 1 MB, etc.) | 90 | 14180 |
| CHR.DAT, CURSO.DAT, huecos de etapa (7832) y union (1480), SEG00 en su hueco | 9622 | 4648 |
| TRAFn.DAT (730), BO.DAT y la ruta (~770 con la holgura) | 11185 | 3085 |
| texeles del trafico a la VRAM (`compacta_modelo`) | 10930 | 3341 |
| coche (COCHE09 sin texeles) | 11301 | 2970 |
| HUD.DAT entero (1211) | 12488 | 1782 |
| musica, efectos, voces | 12589 | 1681 |
| MENU.DAT (tablas: 974) y VMU | **13563** | **699** (235 en huecos del monton, ~464 seguidos arriba) |

Con 699 KB libres en trozos: la pelicula pide 512 KB seguidos (y 192 KB de margen); `hudd_sube` de una pantalla del
menu lee del GD sus sectores (100-400 KB seguidos: "Out of memory ... diff 352256") y devolvia -3, que el menu tomaba
por falta de VRAM: a los 2 cuadros echaba el coche 3D (`menu_suelta_coche`, que no servia de nada) y a los 90 dejaba
la pantalla vacia; al salir, `coche_carga` volvia a leer el COCHEnn.DAT entero (450-580 KB seguidos), fallaba sin
avisar y la carrera salia sin carroceria (el piloto y la acompanante, que van aparte, si). Los dos "pvr_mem: ERROR --
out of PVR memory" eran la busqueda a saltos de la zona del curso (`ar_reserva`) con la VRAM partida por eso.

**Arreglo** (sin cambiar nada de lo que se ve):

1. El hueco de la union (1480 KB) no se usa fuera de la carrera: se presta (`presta_union` / `union_prestable` en
   `demo/main.c`: ni union en el ni lectura en marcha hacia el) al arrancar y en cada cuadro del menu, y se retira al
   empezar la carrera, antes de `curso_reinicia`. Lo usan, uno cada vez y desde el hilo principal:
   - las peliculas (`video_bufer`, comun/video.c): anillo de 1 MB y los dos de audio dentro (antes 512 KB del monton);
   - las subidas del menu (`hudd_bufer`, comun/hud.c): los sectores leidos de MENU.DAT y los indices de las texturas
     con paleta del HUD (en la carrera, sin prestamo, como antes: la pausa los pide al monton, 39 KB);
   - `coche_carga`: el COCHEnn.DAT se lee en el hueco y solo lo que queda sin los texeles (300-400 KB) se copia al
     monton (`compacta_modelo_de`; antes hacian falta los 450-580 KB del fichero entero seguidos). Si no cabe ni eso,
     el coche no se queda en el hueco (error -5 y log).
2. `curso_al_menu` suelta tambien los objetos de la union (`bo_quita`: hasta 360 KB de RAM de BOnn.DAT y su VRAM fuera
   de la zona), que antes seguian ocupando en el menu hasta la carrera siguiente.
3. El menu distingue la causa (`sube_err`: "sin RAM", "sin VRAM", "lectura del GD") y solo echa el coche 3D si lo que
   falta es VRAM.
4. Si la RAM no da para un BOnn.DAT en la carrera (los objetos animados de la union), no salen y la carrera sigue
   ("BO: no se pudo leer"); antes `curso_paso` lo tomaba por la etapa siguiente y paraba el juego
   ("No se pudo leer la etapa siguiente").

Medido en Flycast (2026-11-09, recorrido completo por el menu con `nav.sh`: START y A en cada pantalla, coche por
defecto del guardado de la VMU, ficha 13):

| | Valor |
|---|---|
| RAM al arrancar (linea `RAM:` del log) | en uso 13563 KB, libre 699 KB (235-239 en huecos); hueco de la union prestado |
| Pelicula de inicio | anillo de 1024 KB, precarga de 43 cuadros en 430 ms, sin faltas de audio |
| Menu | todas las pantallas (titulo, principal, modo, coche, cambio, musica), ningun "sin RAM/VRAM" |
| VRAM en el menu | 1968 KB libres tras el coche de arranque; 863 KB con el coche 3D (COCHE13) y las pantallas subidas |
| VRAM en la carrera (PALM + BK00, COCHE13) | zona del curso 1344 KB, fuera 75 KB; 737 KB libres con la union |
| RAM en la carrera | 552-720 KB libres (peor: BK09 + BKD + BO01); con el dirigible (BO11, 283 KB, `-DPRUEBA_BO=11`) 291 KB |
| Otro coche por el menu tras abandonar una carrera (pausa, ABANDONAR) | COCHE14 leido en el hueco prestado; carrera con el 365 GTS/4 |

VRAM del curso con los objetos de etapa de d98608f (pancarta CHECK POINT y carteles en cada SEGnn.DAT, +17-41 KB de
texturas por etapa; `tools/vram.py`, COCHE06): peor BK08 / BK09 + IMPE 1127 KB en la zona (antes 1109), IMPE + BK13
1033 (antes 1017). Medido (`-DPRUEBA_AUTO -DPRUEBA_FICHA=6 -DPRUEBA_NODO=9 -DPRUEBA_RAMA=0 -DPRUEBA_FIN=400 -DPRUEBA_V=250
-DPRUEBA_SIN_TIEMPO -DDIAG_VTX`, dos carreras seguidas GHOS -> IMPE -> GOAL): zona 1312 KB; BK09 + IMPE **272 KB**
libres (185 en la zona + 87; antes 290), IMPE + BK13 **366 KB** (279 + 87; antes 382), 0 texturas rebajadas,
ninguna fuera de la zona salvo la del objeto de la union.

### Objetos animados de las uniones en la cola del hueco de la union (2026-11-09)

Fallo (Flycast, PRUEBA_AUTO con COCHE09): el dragon (BO11.DAT, conjunto 11, el de la etapa limpia) no se leia:
"Out of memory ... diff 282624" con 288 KB libres en total pero la cima del monton en ~135 KB (lo demas, troceado).
Ahora: BOnn.DAT compacto (cuadros 1..3 en int16, BO11 167 KB) y leido en la cola del hueco de la union, donde empiezan
los texeles del BKnn.DAT (ya estan en la VRAM): 217-230 KB libres ahi en las 15 uniones; si no cabe, al
monton como antes. El monton no cambia (medido en la carrera desde el menu: "BO11.DAT en 0.15 s ... RAM libre 278K"
frente a 279K antes de leerlo), y fuera de la carrera (pelicula, menus) no se usa: el prestamo del hueco de la union
(presta_union) no se toca. libera_modelo no libera un modelo que este dentro del hueco de la union.

### Piezas del HUD y de los menus a 24 bytes (2026-11-09)

**Que crecio.** La RAM libre al arrancar paso de 699 KB (4f60223) a 367-391 KB: casi todo de c5790a9 (seleccion de
musica completa), que llevo las tablas de MENU.DAT (en la RAM siempre, tambien en la carrera) de 974 a 1270 KB (30895
piezas de 40 bytes: 1207 KB). El resto de commits (pajaros, dragon, modos) suman unos 30 KB. Medido en Flycast con el
recorrido real del menu: c5790a9 391 KB al arrancar y 359 / 286 KB libres al leer BK00 / BKD; 53fbf08 367 KB y 327 /
253 KB.

**Arreglo** (comun/hud.c `hudd_abre`, sin cambiar los ficheros): cada pieza se guarda en la RAM en 24 bytes (x, y, ax,
ay en 1/8 de pixel, angulo en 1/64 de grado, escalas en 1/512, alfa en 1/255) en vez de los 40 del fichero; en un
fichero parcial (MENU.DAT, HAHUD.DAT) lo de detras de las piezas (usos, tacometros, MNU1 / MNU2) se baja y el bloque se
encoge (realloc). Error maximo medido sobre todas las piezas de MENU.DAT y HUD.DAT: 0,06 px, 0,007 grados, 0,0005 de
escala, 0,002 de alfa: no se ve a 640x480. Ahorro: 483 KB (MENU.DAT) + 16 KB (HUD.DAT, sin reclamar: va dentro del
fichero entero).

| Medido (Flycast, menu real, OutRun) | antes (53fbf08) | despues |
|---|---|---|
| RAM libre al arrancar | 367 KB (235 en huecos) | 843 KB (239 en huecos) |
| leyendo BK00 / BKD / BO01 | 327 / 253 / 253 KB | 811 / 738 / 737 KB |
| despues de soltar la etapa y leer SEG05 | 364 KB | 849 KB |

Las pantallas del menu (titulo, principal, modo, coche, cambio, musica) se ven igual (capturas en el scratchpad
`modos/p_hoja.png`).

### Modos INFARTO y CONTRARRELOJ (2026-11-09)

- RAM: el modo OutRun queda igual salvo ~17 KB (codigo de comun/infarto.c, la cola de voces mas larga y un bufer de 4 KB
  para las tablas de coches). En el INFARTO, al empezar su carrera: las tablas de INFARTO.DAT (13 KB; las de coches,
  51 KB, se leen del GD de 2 en 2 sectores en cada accion -14, ~10 por etapa) y las de HAHUD.DAT (hudd_abre parcial,
  ~22 KB), que se liberan al volver al menu. Medido en Flycast (recorrido real del menu, PALM -> BK00 -> LAKE, 2026-11-09):
  OutRun 342 / 269 / 248 KB libres al leer BK00 / BKD / BO01 (sin estos cambios 359 / 286 / 265), INFARTO 313 / 240 /
  220. Con el HUD de los corazones dentro de HUD.DAT (+31 KB siempre en la RAM) la lectura de BKD fallaba
  ("No se pudo leer la etapa siguiente"): por eso van aparte. El margen ya era poco (la RAM del arranque bajo de 699 KB
  a ~375 KB con los cambios de la musica del menu): cualquier aumento puede volver a romper la lectura de la union.
- AICA: el juego de voces del modo se cambia al empezar la carrera (sfx_voces_juego): VOCES.DAT (207 KB) o VOCESH.DAT
  (740 KB, 117 muestras); se lee entero en el hueco de la union aun prestado, asi que no pide RAM.
- VRAM: HAHUD.DAT es una textura VQ de 128 x 512 (10 KB) que se sube despues de reservar la zona del curso (va fuera
  de la zona). Dentro de HUD.DAT partia la zona del curso (1344 -> 832 KB): no se hace. (2026-11-12: hoy son 46
  texturas VQ, 41 KB siempre subidos y el rotulo de la nota; la zona deja 92 KB para ellas en el INFARTO: Carreras
  seguidas, abajo.)
- TA: el CONTRARRELOJ no abre trafico (menos vertices y CPU que el OutRun).

### Mapa de la RAM y datos repetidos (Fase 1 del plan, 2026-11-10)

**Como se mide.** `ram_mapa` (demo/main.c) escribe en la consola serie lineas `RAMMAPA <donde>`: en uso, libre, lo
libre SEGUIDO en la cima del monton (el trozo de arriba del monton, `keepcost` de `mallinfo`, mas lo que queda hasta
el final de la RAM: lo que puede pedir un bloque grande) y lo que hay en huecos entre bloques. Sale al arrancar, en el
menu (al salir hacia la carrera), al empezar la carrera (con el modo) y tras cada lectura del curso (union, BKD,
objetos, etapa siguiente). `tools/prueba/menu.sh` elige el modo con `MODO_JUEGO=n` (n veces a la derecha en ELEGIR
MODO: 2 INFARTO, 3 CONTRARRELOJ).

**Que ocupaba que** (16 MB; el programa con su BSS, 2,2 MB, lleva el anillo de la musica de 1 MB):

| Bloque | Antes (KB) | Ahora (KB) |
|---|---|---|
| hueco de la etapa (el mayor SEGnn.DAT de todos los arboles) | 7842 (4 etapas de las misiones no cabian) | 8224 (caben todas: SEG46) |
| hueco de la union (prestado fuera de la carrera) | 1480 (7 uniones no cabian) | 1730 (caben todas: las del cielo de FLOR_R) |
| HUD.DAT | 1183 (el fichero entero: sus texturas estaban en la RAM y en la VRAM) | 48 (solo las tablas) |
| MENU.DAT, tablas | 775 siempre | 775 en el menu, 53 en la carrera (solo las piezas de la pausa) |
| trafico (9 modelos sin texeles), ruta, coche, CHR, BO, audio | ~2100 | igual (+14 de los pilotos del freno del trafico) |
| colisiones (solo en la carrera) | 186 + 208 | 186 + 220 (con las etapas nuevas) |

Minimo del hueco de la union (demo 40): fuera de la carrera lleva tambien las tablas del frontal de recreativa de
OUTRUN2SP (`hueco_fsp`: FSP_HUECO_TAM 960 KB al final y FSP_RESTO 600 KB para su coche 3D y los prestamos). Con las
uniones por registros (una sola etapa de geometria, demo 39) el mayor BKnn bajo de 1730 a 1506 KB y `fsp_entra`
fallaba ("FSP: sin el hueco para SPFE.DAT"): en el menu no se podia elegir OUTRUN2SP. `curso_huecos` no lo deja por
debajo de 1560 KB (54 KB mas que el mayor BKnn; 170 KB menos que en la demo 38). Flycast: RAM al arrancar libre 1129
KB (1183 en la demo 39), resultados.sh entra en el frontal, corre, acaba el tiempo y vuelve al frontal.

**Datos repetidos encontrados y lo que se hizo.**

1. HUD.DAT estaba dos veces: sus 41 texturas (1135 KB) en la RAM todo el tiempo y ademas en la VRAM durante la
   carrera. Ahora `hud_carga` (comun/hud.c) abre el fichero como parcial (las tablas, con las piezas por grupo) y lee el
   fichero entero una sola vez al arrancar en el hueco de la union prestado, para contar los colores de las paletas
   (`pal_reparte`) y subir las texturas; despues `hudd_sube` las lee del GD (al empezar cada carrera, en el hueco
   prestado: 1,2 MB, ~1 s de GD; en un apuro de VRAM en carrera, la textura suelta, del monton). Los indices de las
   texturas con paleta se escriben encima de los texeles leidos (`sube_tex`, temporal): ya no piden RAM.
2. Las tablas de MENU.DAT se quedaban enteras en la carrera, donde el menu solo dibuja la pausa. `menu_tablas(0)` al
   empezar la carrera suelta las piezas de los grupos que no usan ninguna textura de la pantalla de pausa
   (`hudd_grupos_suelta`: 722 KB) y `menu_tablas(1)` las vuelve a leer del GD al volver al menu
   (`hudd_grupos_carga`: la region de piezas, 1,2 MB a trozos de 16 KB; no con REINTENTAR). Un grupo sin piezas no
   se dibuja.
3. VRAM, texturas iguales entre una union y su etapa (el cielo de la etapa y parte de cs_BK_<zona>): antes solo las
   compartia la meta. Ahora todas las uniones (`sube_tramo` con la etapa de comparacion) y, como en una bifurcacion la
   etapa se suelta antes que la union, `tex_muda` pasa las compartidas al lado de la union justo antes de soltarla
   (copia de VRAM a VRAM; si no caben en lo libre, espera 40 ms a la PowerVR y las muda de arriba abajo sin pisar lo
   que falta por leer). De las 14 combinaciones de las misiones que no cabian en la zona (1312 KB, `tools/vram.py
   datos/ --zona 1312 --solo-mal`, que ahora lee tambien los ficheros empaquetados) quedan 5, todas "union + LASV"
   (SEG54, 1160 KB de texturas; la union no tiene ninguna textura igual a la etapa siguiente): BK87, BK129 y BK138
   (3-4 KB), BK135 (51 KB) y BK241 (286 KB: la union con el cielo de FLOR). En esas `sube_tramo` rebaja las que no
   caben, como antes. PENDIENTE: no tienen arreglo compartiendo; hace falta VRAM de otro sitio (p. ej. no cargar el
   trafico en los modos sin trafico: 328 KB).
4. Lo demas mirado y sin duplicados que quitar: los modelos (coche, trafico, CHR, BO, sol) ya no guardan texeles en
   la RAM tras subirlos (`compacta_modelo`); la etapa de salida se queda entera en su hueco (se vuelve a subir sin leer
   el GD); el coche del menu y el de la carrera son el mismo modelo.

**Medido** (Flycast, recorrido real del menu; antes = 408d978 con los datos de todos los arboles):

| KB | antes: libre (seguido en la cima) | ahora: libre (seguido en la cima) |
|---|---|---|
| al arrancar | 632 (172) | 1153 (934) |
| menu | ~650 | 1172 (934) |
| carrera OutRun, al empezar | sin RAM para las colisiones ("Out of memory", 465 libres en trozos) | 1462 (934) |
| carrera OutRun, peor tras una lectura | - | 1436 (934) |
| carrera INFARTO, al empezar / peor | 66 tras BK00 | 1293 / 1268 (934) |
| carrera CONTRARRELOJ | como OutRun | 1462 (934) |

El objetivo (300 KB seguidos en carrera en todos los modos) se cumple con 934 KB. En la carrera las colisiones y las
tablas de HAHUD.DAT caen en los huecos que dejan las piezas de MENU.DAT (la cima no baja). Cuadro congelado
(`-DPRUEBA_AUTO -DDIAG_CONGELA=600`, mismo display de Xvfb): identico pixel a pixel antes / despues, y el estado
(s, x, v, camara) igual hasta el ultimo decimal.

PENDIENTE (del punto 3 del plan): las cargas del curso aun piden bloques pequenos al monton en la carrera (cabeceras
y tablas por textura de `sube_tramo`, `vis` / PVS / `tr` de cada modelo, la ruta); con ~900 KB seguidos de sobra no
fragmentan nada que haga falta, pero no van en huecos fijos.

### Resultados, entrada de nombre y GAME OVER de OUTRUN2SP sin el monton (2026-11-11)

Tras la carrera de OUTRUN2SP los modos 25 (RUTASP.DAT), 26 (RANKSP.DAT, NOM5x.DAT, NOMTX.DAT) y 27 (GOVSP.DAT) abrian
sus bancos como parciales con las tablas en el monton, entre la carrera y la vuelta al frontal (MENU.DAT y SPFE.DAT
necesitan sus bloques seguidos). Medido sobre los ficheros (tablas: lo que deja en la RAM un hudd_abre parcial):

| Fichero | Disco (KB) | Tablas en la RAM (bytes) | Textura mayor (KB) |
|---|---|---|---|
| RUTASP.DAT | 878 | 103232 | 66 |
| RANKSP.DAT | 326 | 88448 | 66 |
| NOM5A..E.DAT | 702-878 | 113120-115520 | 130 |
| NOMTX.DAT | 125 | 2928 + 2832 de piezas | 66 |
| GOVSP.DAT | 242 | 256 + 102432 de piezas (un grupo) | 66 |

Ahora van en RAM fija (`hueco_fin` en demo/main.c, `fin_sp_t.ram` / `nombre_t.ram`): el mayor de lo libre del hueco
de la union (entero sin union subida; con ella, detras de sus texeles, de BOnn.DAT y del banderero: 459-473 KB en las
uniones de bifurcacion menos hasta 220 KB de objetos, 1,1-1,5 MB en las de la meta) y de la cola del hueco de la etapa
(detras de la etapa o la siguiente, su colision y BKD.DAT: 1,4-5 MB en el arbol 1, 174 KB con SEG13 en el 0). Ya no
corre curso_paso y de esos huecos solo se lee lo que se dibuja detras de las pantallas (opacas) y la colision de la
etapa; un hueco con una lectura en marcha no se usa. Cada modo pone sus tablas desde el principio (el anterior ya esta
cerrado: RUTASP.DAT se cierra antes de abrir los del 26, y estos antes de GOVSP.DAT), una detras de otra
(`hudd_tablas_fijas` / `spr_abre_en`: tablas y piezas de los grupos, nunca del monton; si no caben, el hudd_abre falla)
y presta lo que sobra a hud.c para los sectores de las subidas de texturas (`hudd_bufer`). Sin la RAM o si no cabe, el
modo se salta al siguiente con su linea de error. El guardado de la VMU del final del 26 (`vmu_guarda`: ~15 KB de
datos, el paquete de 21 KB y el bufer de fs_vmu) se pide y se suelta en la misma llamada: el monton queda igual
(medido con mallinfo antes y despues: en uso, libre y cima identicos).

Ademas `curso_al_menu` suelta los huecos de las colisiones (186 + 220 KB) en el primer cuadro del menu, antes de que
`menu_tablas(1)` vuelva a leer las piezas de MENU.DAT en ese mismo cuadro; antes las piezas se iban a la cima y tras el
fin del tiempo la cima seguida bajaba de 719 a 453 KB en el frontal (tambien sin este cambio: era el orden de la vuelta,
no las tablas de los modos 25..27).

Medido (Flycast, `resultados.sh` y `MENU_SP=1 abandona.sh`; lineas `RAMMAPA resultados` y `RAMMAPA vuelta al
frontal` / `vuelta al menu` nuevas):

| KB: libre (seguido en la cima) | antes | ahora |
|---|---|---|
| menu, antes de la carrera (-8 KB en todo: el programa) | 916 (719) | 907 (711) |
| al pasar al modo 25 | 1230 (719) | 1222 (711), RAM fija 1756 en la cola de la etapa (la de la union: 469) |
| en uso de mas durante los modos 25 / 26 / 27 | 101 / 210 / 100 (sus tablas) | 2 / 3 / 1 (lo pequeno de cada banco) |
| vuelta al frontal tras el fin del tiempo | 1296 (453) | 1288 (711) |
| vuelta al frontal tras ABANDONAR (OUTRUN2SP) | - | 1289 (711) |
| vuelta al menu tras ABANDONAR (consola; el menu antes: 926 (711)) | - | 926 (711) |

### Carreras seguidas: RAM y VRAM entre una carrera y la siguiente (2026-11-12)

**Fallo.** Tras una meta, al empezar la segunda carrera: "Out of memory" (un malloc de 950272 bytes justo despues de
"MENU: 722K de piezas sueltas para la carrera"), cuatro "pvr_mem: ERROR -- out of PVR memory; texture heap probably
corrupted" y la zona del curso con 536 KB "fuera de la zona" en vez de ~80-100. Visto con `-DPRUEBA_AUTO` (meta ->
titulo -> carrera en el mismo cuadro) y, en el recorrido real, con **meta -> millas -> continuar -> A (REINTENTAR)**
y con REINTENTAR de la pausa: el camino de la consola real del usuario. Las carreras sueltas no lo veian.

**Causas** (medidas con `-DDIAG_PVRMEM`, nuevo: envuelve pvr_mem_malloc / pvr_mem_free, que en KallistiOS son debiles,
con quien pidio cada bloque, y cada `RAMMAPA` escribe ademas el mapa de la VRAM, lineas `PVRMAPA`, con los bloques por
direccion, quien los pidio y los huecos; un free de un bloque no pedido sale como "PVRMEM: libera ... no pedido"):

1. **La carrera empezaba con el curso de la anterior aun subido.** `curso_al_menu` suelta la union, la etapa
   siguiente, los objetos de la union, la zona y META.DAT 60 ms despues de dejar la carrera (la PowerVR puede estar
   dibujando el ultimo cuadro), y con REINTENTAR (modo 30) la carrera empieza en el mismo cuadro sin pasar por ella:
   - la union (la de la meta, BK13) seguia en su hueco, que asi no se presta (`union_prestable`): el HUD, que las
     millas habian bajado de la VRAM (`fin_entra`), se leia del GD al monton (`hudd_sube`: los sectores de sus 23
     texturas, 928 KB seguidos, que no hay: "Out of memory") y `hud_ok = 0` dejaba **esa carrera y todas las
     siguientes sin HUD** (en su lugar el marcador de pruebas: una caja oscura con texto arriba en el centro, en el
     INFARTO a y = 104);
   - la zona de la carrera anterior aun estaba pedida al reservar la nueva (`ar_reserva` en `curso_reinicia` la suelta
     y la pide otra vez, pero con el HUD fuera quedaba un hueco de 522 KB entre lo fijo y la zona): el bloque de lo
     libre menos la reserva no cabia ("out of PVR memory" de la busqueda a saltos de 32 KB) y la zona salia de 1408
     KB con 524-536 KB "fuera de la zona";
   - el `t0` de `curso_al_menu` (estatico) se quedaba puesto: en la vuelta al menu siguiente soltaba la VRAM del curso
     en el primer cuadro, sin esperar a la PowerVR.
   Ademas con REINTENTAR en el INFARTO las texturas de HAHUD.DAT (pedidas detras de la zona de la carrera anterior)
   seguian subidas al reservar la zona nueva.
2. **La VRAM de la carrera dependia de lo que se hubiera hecho antes.** `coche_carga` desde la pantalla de coche sube
   el coche con las pantallas del menu subidas: sus 38 texturas (COCHE13) caian en los huecos entre ellas y 23 KB
   quedaban justo debajo de los efectos, en medio del sitio del HUD. En la carrera el HUD (522 KB) ya no cabia alli: 32
   KB de el iban detras de los efectos y quedaban huecos de 6-19 KB sueltos fuera de la zona (en el modo OutRun la zona
   salia igual, 1312 KB, por el redondeo a 32 KB; cada cambio de coche podia trocear mas). En el INFARTO la primera
   carrera desde el menu ya salia troceada: dos "out of PVR memory" en la busqueda de la zona, zona de 1152 KB y 223 KB
   fuera. Los efectos (EFECTOS.DAT, 15 KB, siempre subidos) se subian al arrancar despues del HUD: partian lo libre en
   dos.
3. **INFARTO: el rotulo sin su texto.** HAHUD.DAT va fuera de la zona: corazones, panel y filas (41 KB) y el rotulo de
   la nota (marco de 6 KB y texto de hasta 18 KB, el que entra y el que sale a la vez: `hudd_baja` lo suelta 3 cuadros
   despues), mas los objetos de la union (hasta 32 KB) y el banderero (13 KB), en una reserva de 48 KB (mas el
   redondeo de la zona). Si el texto del rotulo no subia ("HAHUD: sin VRAM para HA_Tnn") se dibujaba su marco solo,
   con el tinte blanco: un rectangulo blanco con bandas oscuras. Y tras REINTENTAR (causa 1) el HUD de carrera entero
   faltaba y en su lugar salia el marcador de pruebas (caja oscura y texto) arriba en el centro. Las dos cosas encajan
   con el rectangulo que el usuario vio en la consola en una carrera del INFARTO; en Flycast no se ha visto el marco
   solo (no se acaba la VRAM de fuera con estas rutas). La pancarta CHECK POINT es de la etapa (en la zona del curso,
   ver abajo) y sale bien en todas las carreras medidas.
4. **RAM: el coche cambiaba de sitio en el monton.** `coche_carga` soltaba el bloque del coche (el COCHEnn.DAT sin
   texeles, 284-373 KB, y sus colores por vertice, hasta 47 KB) y pedia otro con memalign. La vuelta al frontal de
   OUTRUN2SP suelta el coche (`menu_entra_sp`: su VRAM, para el frontal) y lo vuelve a leer: el bloque nuevo, del
   mismo tamano, no cabia en el hueco del anterior (memalign pide algo mas) y las piezas de MENU.DAT leidas entre medias
   ocupaban parte: iba a la cima. Medido (`MENU_SP=1`, tres carreras seguidas con el fin del tiempo): lo seguido en la
   cima al empezar la carrera 696 -> 369 -> 696 KB segun la vuelta. Lo mismo al cambiar de coche en el menu.

**Arreglos** (nada de lo que se ve cambia; todo es del port):

1. `curso_al_menu_ya` (demo/main.c) al empezar cualquier carrera (`rm != MENU_SIGUE`): si lo de la anterior sigue
   subido (`curso_subido`) espera a la lectura en marcha y a la PowerVR (40 ms) y lo suelta como `curso_al_menu`
   (`curso_fuera`); despues `presta_union(1)`, asi las voces, el coche, la pareja y el HUD se leen en el hueco de la
   union como desde el menu. Con HAHUD.DAT abierto (REINTENTAR en el INFARTO) sus texturas se bajan y vuelven a subir
   detras de la zona nueva. `cm_t0` vuelve a 0 al soltar. Si aun asi el HUD no subiera, ya no se apaga: sus texturas
   se suben solas al querer dibujarlas (`hudd_fin_cuadro`, como tras un apuro).
2. `vram_ordena` al empezar cada carrera, antes del HUD: copia las texturas de la pareja y el coche al hueco de la
   union (198 KB con CHR1109 + COCHE13), las suelta y las vuelve a pedir en orden: quedan seguidas detras de lo fijo
   del arranque (texto, trafico, sol y efectos, que ahora se suben antes que la pareja, el coche y el HUD), con el HUD
   detras y la zona detras del HUD. Lo libre de la carrera queda en un trozo: la zona y lo de fuera solo dependen del
   coche, la pareja y el tacometro, no de lo que se hizo antes.
3. INFARTO: `ar_extra` = 92 KB (`HA_VRAM_RESERVA`: de HAHUD.DAT las texturas 0 y 40..45, siempre subidas, 41 KB, y
   dos veces el mayor marco, 37..39, y el mayor texto, 1..36: 2 x (6 + 18) KB; con la cabecera de pvr_mem) se guardan
   fuera de la zona ademas de la reserva; el marco del rotulo solo se dibuja con su texto (`hudd_uso_residente`) y si
   uno no subio se vuelve a intentar cada 30 cuadros. `hudd_sube` ya no lee el GD si pvr_mem no tiene la VRAM de lo
   que falta (los reintentos no leen cada cuadro).
4. El coche en un bloque fijo de RAM (`coche_bloque`, `COCHE_RAM` = 424 KB: el mayor, COCHE04, 373 + 47 KB), pedido una
   vez al arrancar justo despues del de la pareja (`chr_bloque`), antes que los huecos del curso: cada coche se copia
   ahi desde el hueco de la union y sus colores por vertice van detras; `libera_modelo` no lo suelta. Si un coche no
   cupiera, al monton como antes (con aviso). Cuesta lo que el bloque pasa del coche del arranque (COCHE09, 369 KB con
   sus colores): RAM al arrancar 891 KB libres (696 seguidos en la cima) -> 836 (598), con `-DDIAG_PVRMEM`; a cambio la
   cima ya no cambia con el coche ni con las vueltas al menu o al frontal.

**Medido** (Flycast, `-DDIAG_PVRMEM -DPRUEBA_PILOTO_MENU -DPRUEBA_NODO=13 -DPRUEBA_FIN=300 -DPRUEBA_SIN_TIEMPO`: el menu
real con el piloto conduciendo, cada carrera desde IMPE a 300 m de la meta):

Recorridos (todos por el menu real, uno detras de otro en la misma sesion): meta -> millas -> continuar A
(REINTENTAR); meta -> continuar B -> titulo -> peliculas de la demo de atraccion (MVTS, MVATTR) -> menu; pausa
ABANDONAR -> millas -> GAME OVER -> menu; pausa REINTENTAR -> millas -> modo 30; INFARTO (`MODO_JUEGO=2`, desde PALM a
1200 m del final para ver la pancarta de ALPI) con REINTENTAR y ABANDONAR; OUTRUN2SP (`MENU_SP=1`, sin
`PRUEBA_SIN_TIEMPO`): fin del tiempo -> resultados -> nombre -> GAME OVER -> frontal, y REINTENTAR de la pausa.
Cifras al empezar cada carrera (KB; RAM: lo libre y lo seguido en la cima, linea `RAMMAPA carrera`; VRAM: linea
`VRAM: zona del curso`):

| Carrera | antes (f1cbd18): zona / fuera; RAM | ahora: zona / fuera; RAM |
|---|---|---|
| OutRun, la primera desde el menu (COCHE13 elegido en el menu) | 1312 / 98, el coche y el HUD partidos, huecos sueltos; 1211 (696) | 1312 / 98, todo seguido; 1137 (598) |
| OutRun tras meta -> continuar A (REINTENTAR) | "Out of memory" (950272), 4 "pvr_mem: ERROR", 1408 / 524 y **sin HUD** desde ahi | 1312 / 98; 1137 (598) |
| OutRun tras meta -> continuar B -> titulo (y las peliculas de la demo de atraccion) -> menu | (sin HUD, de la anterior) | 1312 / 98; 1137 (598) |
| OutRun tras pausa ABANDONAR -> millas -> GAME OVER -> menu | - | 1312 / 98; 1137 (598) |
| OutRun tras pausa REINTENTAR (millas, modo 30) | - | 1312 / 98; 1137 (598) |
| OutRun con otro coche elegido en el menu (COCHE14), dos carreras | - | 1344 / 80 (el coche, 15 KB menos de VRAM); 1135 (598) |
| INFARTO, la primera desde el menu (PALM) | 2 "pvr_mem: ERROR", 1152 / 223 | 1184 / 191 (los 92 KB de HAHUD.DAT incluidos) |
| INFARTO tras REINTENTAR / ABANDONAR -> menu (PALM, 4 carreras) | 1248 / 76 (sin sitio para el rotulo: ver abajo) | 1184 / 191 en las 4 |
| INFARTO, `seguidas.sh` con `MODO_JUEGO=2` (IMPE + BK13 hasta la meta, los mismos 7 recorridos) | - | 1184 / 191; 968 (598) en las 5 con COCHE13, 1216 / 173; 967 (598) con COCHE14; IMPE + BK13: 151 KB libres en la zona y 150 fuera, 0 rebajadas |
| OUTRUN2SP, la primera desde el frontal (preset 1) | 1344 / 90; 1197 (696) | 1344 / 90; 1143 (598) |
| OUTRUN2SP tras fin del tiempo -> resultados -> nombre -> GAME OVER -> frontal (preset 0), dos veces, y tras REINTENTAR de la pausa | 1344 / 90; 1182 (**369**), 1181 (696): el coche, segun la vuelta | 1344 / 90; 1127 (598) en las tres |

En todas: 0 "Out of memory", 0 "pvr_mem: ERROR", 0 "PVRMEM: libera ... no pedido" (ningun free doble de VRAM), 0
texturas rebajadas o grises, el HUD en todas (capturas). La vuelta al menu deja la RAM como antes de la primera carrera
(846 (598) frente a 837 (598): las piezas de MENU.DAT ya leidas) y lo seguido en la cima no cambia en ninguna. Mapa de
la VRAM al empezar cada carrera (PVRMAPA, OutRun): texto 144 KB, trafico y sol 347, efectos 15, pareja y coche 198 (183
con COCHE14), HUD 522, zona 1312 (1344), banderero 13 y lo libre de fuera, sin un hueco entre ellos. La pancarta CHECK
POINT de ALPI y el HUD del INFARTO (corazones, panel, filas, rotulos) salen bien en todas las carreras seguidas
(capturas). Con el codigo de antes y la zona cogiendo todo menos la reserva (`-DPRUEBA_VRAM_KB=1100`, el caso sin
trocear), lo libre de fuera bajaba a 22 KB al empezar ALPI en el INFARTO (los 19 KB del peor caso conocido): sin sitio
para el texto de un rotulo nuevo (18 KB) mientras el anterior espera a soltarse; con la reserva de HAHUD.DAT quedan 92
KB mas. En Flycast no salio el marco solo en esa prueba (el piloto no provoco un cambio de rotulo en ese momento).

Coste: la zona del INFARTO es 92 KB menor que la del OutRun con el mismo coche (1184 frente a 1312 con COCHE13 y la
pareja del INFARTO, 35 KB mayor). Con el peor coche y la peor pareja (COCHE06, CHR0505: 49 KB mas) quedaria en
1120-1152 KB: BK08 / BK09 + IMPE (1127 KB) podria rebajar alguna textura pequena (se ve borrosa, nunca gris ni
blanca salvo si no cabe ni a 8x8). Las cifras de RAM son con `-DDIAG_PVRMEM` (48 KB de tabla, que la demo normal no
lleva); las de antes y despues del bloque del coche (arreglo 4) no se comparan directamente: el bloque son 55 KB fijos.

### Camiones de OUTRUN2SP (2026-11-13)

Los camiones con remolque (TRAFK0..2.DAT: modelos 39 / 40, 41 y 43, docs/PARIDAD.md OUTRUN2SP: Camiones) tienen la
geometria y los 5 LOD del original (LOD 0 de 1852 / 1902 / 2118 vertices) y las texturas en VQ (156 KB de VRAM; en 16
bits serian 664). No van con el resto del trafico (cargado al arrancar, RAM y VRAM fijas en todos los modos): solo se
cargan al empezar una carrera de OUTRUN2SP (`camion_carga`, demo/main.c), cuando el hueco de la union aun esta
prestado: cada fichero se lee en el hueco, sus texturas suben a la VRAM detras del HUD (antes de la pantalla de carga y
de la zona del curso: sin huecos) y lo demas (mallas y vertices) se copia a un bloque del monton de su tamano justo; el
40 usa los datos del 39 (la misma cabeza). Al volver al menu la RAM se suelta en el primer cuadro (con las colisiones,
`camion_suelta_ram`) y la VRAM con el curso (`curso_fuera`, cuando la PowerVR ya no la lee); en REINTENTAR, con el
curso de la carrera anterior. El minimo reservado del TA para el trafico (`ta_traf_teo`) pasa al del camion mientras
estan cargados.

Medido en Flycast (sp.sh, OUTRUN2SP preset 1, la misma ELF con y sin los TRAFKn.DAT):

| | sin camiones | con camiones |
|---|---|---|
| RAM al empezar la carrera (`RAMMAPA carrera`: libre, seguido en la cima, en huecos) | 1431 / 894 / 536 KB | 1163 / 894 / 269 KB (-268, todo de los huecos) |
| VRAM: zona del curso (fuera de ella) | 1344 KB (86) | 1184 KB (88): -160 |
| la carga (linea `CAMION:`) | - | RAM 267 KB, VRAM 158 KB |
| cuadros por segundo (lineas MS de `DIAG_MS`, media de cada 30) | 44,6 | 44,4 con `-DPRUEBA_CAMION` (todo el trafico al azar son camiones); 44,8 sin el en ALAS |

Con `PRUEBA_CAMION` (el peor caso: hasta 10 camiones a la vez) el dibujo del trafico pasa de 458 a 1233 us por cuadro
y la logica de 2,70 a 3,03 ms (los pesados, +320 0 / 1, se asientan siempre con los tres puntos de 46E4B0, como en el
original); 11 de 202 medidas bajan de 43 (42,9..36,5) en los tramos con varios camiones cerca y una lectura de
etapa, 0 de 168 sin camiones (sin contar la primera, la de la carga). Lo que la zona del curso pierde (160 KB) deja en la peor combinacion de BEAC -> SANF 374 KB
libres en la zona, 0 texturas rebajadas. `resultados.sh` (fin del tiempo, modos 25..27 y vuelta al frontal, con
`-DDIAG_PVRMEM`): los camiones (48 bloques, 156 KB) entre el HUD y la zona sin huecos; el frontal con 1861 KB de VRAM
libres antes y despues de la carrera; RAM del frontal 1077 (846) antes y 1086 (846) despues; 0 "Out of memory", 0
"pvr_mem: ERROR", 0 frees dobles.

### Pantalla de carga al empezar un modo (demo 41, 2026-11-13)

demo/pcarga.c (que se ve y por que: PARIDAD.md, Menu principal sin MULTIPLAYER y pantallas de carga). Sin RAM fija:
- El mapa de OUTRUN2SP (CARGASPn.DAT): sus tablas y las piezas de su grupo (hudd_tablas_fijas, 28..45 KB) en los
  ultimos 64 KB del hueco de la union (hueco_pcarga, como las del frontal de recreativa: union_fsp), que se presta igual
  que antes a las lecturas de la carga (voces, coche, pareja; hasta cap_union - 64 KB) y vuelve entero a la carrera al
  quitar la pantalla. Antes las piezas (16 KB) iban al monton.
- La propia: lo del titulo y el medidor de la pausa de MENU.DAT, que ya esta en la RAM; menu_tablas(0) deja ademas las
  piezas de los grupos del titulo (72 bytes) hasta que se quita la pantalla.
- VRAM: 64 KB (titulo y pausa) o la escena del mapa (VQ, ~110 KB). Lo que se queda en la VRAM para la carrera
  (coche, pareja, vram_ordena, HUD, camiones, coches del rival) se sube sin ella: pcarga_pausa la baja (en la pantalla
  se queda su ultimo cuadro) y pcarga_sigue la vuelve a subir del GD con el hueco de la union aun prestado (los
  sectores); entre medias y hasta quitarla no se pide VRAM, asi que al quitarla (antes de ar_reserva) la VRAM queda
  como sin pantalla. Con las texturas subidas al principio y por encima de lo de la carrera (primera prueba) el
  dlmalloc de pvr_mem ponia lo de despues en otros huecos y la zona de OUTRUN2SP bajaba de 1344 a 1312 KB (un "out of
  PVR memory" de ar_reserva al buscarla).
- Se dibuja desde el hilo del juego: entre los pasos de la carga, tras cada lectura del GD de ese hilo y en gd_cede
  (gd_latido; como mucho uno cada 16 ms) y sin parar durante el minimo (3 s). Nada de otro hilo: hud.c y el TA no son
  de dos hilos a la vez. musica_poll en cada cuadro.
- Flycast (antes del reinicio del contenedor, sobre 3c501b8 + estos cambios; nav.sh / abandona.sh con COCHE13 y
  CHR1109, sp.sh / resultados.sh con COCHE07): zona del curso 1312 KB (libre 1405, fuera 93) en OutRun y 1344 KB (libre
  1430, fuera 86) en OUTRUN2SP, y RAMMAPA de la carrera (OutRun: en uso 12483 KB, libre 1420, cima 899, huecos 521)
  iguales con y sin la pantalla; en la segunda carrera de abandona.sh tambien.

### CPU de dibujo (2026-11-10)

Medido con un cuadro congelado (`-DDIAG_CONGELA=600`: un paso de logica por cuadro hasta el paso 600, asi el estado no
depende de los fps, y despues siempre el mismo cuadro; sin temblor de la carroceria ni histeresis del corte del TA) con
`-DDIAG_MS -DDIAG_SIN_CPU`, y perfil por muestreo del SH4 (`-DDIAG_PERFIL`, `demo/perfil.c`: el TMU1 a 20 kHz cuenta el
PC en cubos de 16 bytes; con DIAG_CONGELA vuelca los 400 mas llenos a los 300 cuadros congelados, para `addr2line`). Las
capturas del cuadro congelado se comparan pixel a pixel antes / despues: solo cambian el punto que parpadea del mapa
del HUD y la linea del mar en el horizonte de PALM (cambian igual entre dos capturas del mismo binario).

Lo que costaba (PALM, 25,3 ms): el recorrido de las mallas de la etapa (31 %: ~30000 mallas por cuadro para dibujar
~3000), el bucle de vertices (28 %, ~50 instrucciones por vertice: GCC no usa fmov con predecremento y recargaba la
direccion de la Store Queue de `pvr_dr_addr` en cada vertice), el piloto (7 %) y `nodos_visibles` (4 %).

- Tramos de nodo (`modelo_t.tr`, `tramos_nodo`): las mallas van por textura y dentro por nodo (unas 8 seguidas del mismo
  nodo); al leer el modelo se guarda por lista el fin y el nodo de cada tramo (4 bytes por tramo: 15 KB en SEG00, 18 KB
  en SEG13, del monton) y `dibuja_rango` salta de una vez los tramos de nodos no visibles. Mismas mallas en el mismo
  orden (dentro del tramo se sigue mirando malla a malla). Sin RAM para la tabla, como antes.
- Bucle de vertices en ensamblador (`sq_vtx`, `sq_vtx_ofs`, `sq_pt`): 27 instrucciones por vertice (xyz con `fmov.s
  @Rn+` y `ftrv`, u / v / color copiados como palabras, 1/w con FSRRA como `inv_w`, el vertice escrito en la SQ de atras
  adelante con `mov.l` / `fmov.s @-Rn` y la direccion de la SQ en un registro; `pref` 72 bytes por delante del vertice
  para la cache de la consola). Los mismos valores llegan a la PowerVR.
- Coche y trafico: si el modelo entero no esta delante del plano cercano, cada malla se mira por su esfera (contiene
  sus vertices en los 15 coches, los 9 de trafico y CHR.DAT): w del centro con la matriz cargada menos r por lo que
  mas cambia w por metro; si pasa de 1,5 x cerca, directa. Piloto: las piezas rigidas (un hueso) sin acumular pesos, y
  las tiras sin recorte por `sq_pt` (tambien `dibuja_malla`).

- `dibuja_etapa`: el recorrido de las etapas y uniones con tabla de tramos (lo mismo que `dibuja_rango` con recorte:
  mismas mallas, mismo orden, mismas pruebas) con el ojo y los ejes en variables locales, el cartel una vez por tramo
  y `dibuja_malla_directa` en linea (una llamada por malla costaba tanto como sus vertices).
- `ta_teo_tab`: el coste teorico del TA de cada tira (`ta_teo`) por tabla para n <= 256.

| Flycast, CPU de dibujo (ms) | congelado antes | congelado despues | carrera antes: dib + log, fps | carrera despues: dib + log, fps |
|---|---|---|---|---|
| PALM | 25,4 | 15,5 | 26,3 + 2,9, 33 | 15,9 + 1,9, 53 |
| LAKE | 23,0 | 13,5 | 23,6 + 3,8, 36 | 14,4 + 2,5, 55 |
| INDU | 29,9 | 17,6 | 27,1 + 3,2, 32 | 15,6 + 2,0, 53 |
| METR | 33,9 | 18,9 | 30,6 + 3,1, 29 | 17,5 + 2,0, 49 |
| CAPE | 23,8 | 13,4 | 23,0 + 2,7, 38 | 14,4 + 1,8, 57 |

Carrera: el piloto 45 s desde la salida (`-DPRUEBA_AUTO -DDIAG_MS -DDIAG_SIN_CPU`, media de los MS); "log" baja porque
con mas fps hay menos pasos de logica por cuadro. Los vertices y el presupuesto del TA no cambian (mismas tiras, misma
cuenta `ta_cabe`). Lo que queda (PALM congelado): la etapa 6,5 ms (2 de vertices), el coche 2,7, el piloto 2,2,
`nodos_visibles` 1,5 y el principio del cuadro 1,6 (`coche_entorno`, matrices). En la consola el recorte de la
distancia por CPU (`ms + ms_log > CPU_MS_CORTA`, entonces 15) se activara menos: mas cerca de la distancia del original.

Flycast no cuenta la cache ni las esperas de la memoria: en la consola el recorrido de las mallas de antes leia ~950 KB
de `malla_t` por cuadro, asi que lo ganado alli deberia ser al menos lo mismo.

Segunda pasada (2026-11-10; perfil del cuadro congelado de PALM: el recorrido de la etapa 21 %, los bucles de vertices
20 %, `ta_cabe` en linea 8 %, el piloto 9 %, `nodos_visibles` 6 %, `coche_entorno` 3,7 %; ademas ~25 % es la consola
serie de la propia medida). Lo que se hizo, con las mismas cuentas en el mismo orden (imagen igual):
- `dibuja_etapa`: las cuentas del TA (`ta_cabe`: `ta_vb`, `ta_et`, `ta_teo_3d`, `ta_tiras`) y de los vertices
  (`vtx_env`, `tri_enviados`, el tope `VTX_ETAPA_MAX`) en variables locales para las mallas directas, con una sola
  comparacion contra lo que queda (`ta_resto`: c > resto es lo mismo que ta_vb + c > ta_lim o ta_et + c >
  ta_tope_etapa); se vuelcan antes de `dibuja_malla` (las recortables y los carteles) y al final. El principio de cada
  tramo es el fin del anterior (sin releer la tabla).
- `nodos_visibles`, el piloto rigido (`robot_dibuja`) y `coche_entorno`: el ojo, los ejes, la luz y los coeficientes en
  variables locales (las escrituras en `pw`, `vis` o los vertices obligaban a releerlos en cada vuelta).
- `DIAG_PERFIL`: los cubos fijos de 16 bits (con calloc en carrera ya no habia RAM).

| Flycast, cuadro congelado (ms) | dib antes | dib despues | etapa antes / despues | nodos_visibles antes / despues |
|---|---|---|---|---|
| PALM | 15,54 | 14,99 | 6,55 / 6,06 | 1,54 / 1,46 |
| LAKE | 13,36 | 12,99 | 5,12 / 4,78 | 0,58 / 0,55 |
| INDU | 17,36 | 16,69 | 8,28 / 7,68 | 1,62 / 1,53 |
| METR | 18,85 | 18,05 | 9,10 / 8,43 | 1,93 / 1,82 |
| CAPE | 13,30 | 12,91 | 5,03 / 4,68 | 0,95 / 0,90 |

(`-DPRUEBA_AUTO -DDIAG_CONGELA=600 -DDIAG_MS -DDIAG_SIN_CPU -DDIAG_PERFIL -DPRUEBA_NODO=0/1/7/11/14`, media de las
lineas MS/PRF del cuadro congelado.) En carrera (PALM, el piloto ~70 s desde la salida, `-DPRUEBA_AUTO -DDIAG_MS
-DDIAG_SIN_CPU`, media de 43 lineas MS): dib 15,71 -> 15,08 ms, 53,4 -> 55,6 fps. Capturas del cuadro congelado antes / despues iguales pixel a pixel en las cinco
(lo unico distinto, el punto que parpadea en el mapa, cambia igual entre dos capturas del mismo binario). Lo que queda:
el bucle de vertices (27 instrucciones por vertice), el piloto (2,1 ms: la mezcla de pesos y la tabla de color por
vertice), el coche (2,7 ms) y el principio del cuadro (1,6 ms: `coche_entorno` ~0,6 ms, una normal int8 a float por
vertice).

### Rendimiento: SH4ZAM (2026-11-13)

**Desde la Rev 2.9.2.c ya no se usa ni se instala: lo sustituye Little Bloste (comun/lbloste.h, codigo propio; docs/LBLOSTE.md),
con las mismas cuentas en los mismos tres sitios. Lo de abajo queda como historia.**

[SH4ZAM](https://github.com/gyrovorbis/sh4zam) (libreria de matematicas del SH-4 de Falco Girgis, licencia MIT;
v0.10.0+10, commit 7e57d5c) se instala de kos-ports: `cd /opt/toolchains/dc/kos-ports/sh4zam && make install
GIT_CHANGESET=7e57d5c` (si no hay kos-ports: `git clone https://github.com/KallistiOS/kos-ports
/opt/toolchains/dc/kos-ports`; `tools/instala_entorno.sh` hace las dos cosas). Deja las cabeceras en
`kos-ports/include/sh4zam` (KallistiOS ya pone esa ruta en `KOS_CFLAGS`) y `libsh4zam.a` en `kos-ports/lib`. En el
repositorio no hay codigo suyo: `comun/shz.h` la incluye y solo se usan funciones en linea (no hace falta
`-lsh4zam`); va compilada dentro del 1ST_READ.BIN, asi que `windows/construye.sh` copia su licencia en LICENCIAS.txt.
`-DSIN_SH4ZAM` vuelve a las cuentas en C de antes (y compila sin la libreria); cada uso se quita tambien solo
(`SIN_SHZ_ROBOT`, `SIN_SHZ_ENTORNO`, `SIN_SHZ_NODOS`). Todo en precision simple (KallistiOS: `-m4-single`, literales
con f).

Lo que se usa (todo con FTRV, la matriz de la XMTRX por un vector en una instruccion):
- `m_mul` (comun/robot.c, el esqueleto de los personajes en la logica: 4F2520 / 51B6D0) y `m_por` (demo/main.c,
  `robot_matrices`: inversa por hueso, base del asiento, ojos): el producto de matrices de filas como
  `shz_xmtrx_load_unaligned_4x4(b)` + `shz_xmtrx_apply_unaligned_4x4(a)` + store (en columnas la memoria de filas es
  la traspuesta: (a b)^T = b^T a^T). Antes 64 fmul + 48 fadd en C.
- `coche_entorno` (las UV del mapa de entorno de la carroceria, una normal int8 por vertice): las filas (0,5, a) y
  (0,5, b) por (1, x, y, z), un FTRV por vertice; la XMTRX se carga una vez por malla.
- `nodos_visibles` (esferas de los nodos contra la vista): xv, yv y zv con un FTRV de (dx, dy, dz, 0) por las filas
  der, arr y ade; la XMTRX de quien llama se guarda y se repone.

Probado y descartado: FIPR (`shz_dot8f`, el producto escalar de 4) en el recorte de mallas de `dibuja_etapa` (zv, xv,
yv): +0,21 ms en PALM congelado (8022 -> 8231 us: GCC tiene que mover los dos vectores a fv0 / fv4 en cada malla y el
recorrido ya no cabe en los registros) y 67 pixeles distintos (un borde de malla). SH4ZAM tampoco usa FIPR para el
producto escalar si no se pide (`SHZ_SH4_DOT_FIPR`). La XMTRX no se puede usar alli: tiene la vista para los vertices.
No se tocan: la carrera (`mat_trans` de KallistiOS y el bucle de vertices en ensamblador, ya con FTRV y FSRRA),
`robot_dibuja` (ya FTRV por vertice; lo que queda es la luz entera y la mezcla de pesos) ni las raices de osage, la
camara, las sombras y el trafico: FSRRA (`shz_inv_sqrtf_fsrra`) solo quitaria latencia de fdiv / fsqrt, que Flycast no
cuenta (cuenta los ciclos de emision de cada instruccion, 1 para fdiv, fsqrt y FSRRA: sh4_cycles.cpp), asi que no se
puede medir aqui, y cambiaria el resultado (FSRRA da ~1 / 2^22 de error) en la animacion del pelo o la sombra.

Medido en Flycast (cuadro congelado `-DPRUEBA_AUTO -DDIAG_CONGELA=600 -DDIAG_MS -DDIAG_SIN_CPU -DDIAG_PERFIL
-DPRUEBA_NODO=0/1/11`, mediana de las lineas MS / PRF del cuadro congelado; antes = el mismo codigo con -DSIN_SH4ZAM,
que da la misma imagen pixel a pixel que el binario anterior):

| Flycast, cuadro congelado (ms) | dib antes | dib despues | ini (coche_entorno, robot_matrices) antes / despues | nodos_visibles antes / despues |
|---|---|---|---|---|
| PALM | 18,10 | 17,76 | 1,93 / 1,77 | 1,76 / 1,58 |
| LAKE | 12,64 | 12,45 | 1,92 / 1,76 | 0,58 / 0,55 |
| METR (noche) | 20,80 | 20,38 | 1,93 / 1,77 | 1,62 / 1,36 |

Logica (`log` de las lineas MS de antes de congelar, un paso por cuadro y el mismo estado en los dos): -0,06 / -0,07
ms por paso (el esqueleto: `m_mul`). En carrera (`-DPRUEBA_AUTO -DDIAG_MS -DDIAG_POS`, el piloto desde la salida de
PALM hasta el fin del tiempo en CAST, media de las lineas MS por zona; 45 cuadros por segundo fijos en los dos):

| Flycast, carrera (ms) | dib antes / despues | log antes / despues | fps |
|---|---|---|---|
| PALM | 16,74 / 16,46 | 2,56 / 2,47 | 44,6 / 44,6 |
| LAKE | 16,00 / 15,77 | 2,93 / 2,81 | 44,7 / 44,7 |
| CAST | 15,27 / 15,15 | 2,31 / 2,25 | 44,9 / 44,8 |
`final.sh` (OUTRUN2SP hasta la meta D y el final con la pareja, `-DDIAG_MS`; medias de las lineas MS por tramo): la
carrera dib 16,76 -> 16,39 ms, la escena de la meta (la pareja junto al coche) dib 13,14 -> 12,92 y log 1,52 -> 1,45,
el final (modo 24, FINCHR0D) dib 32,37 -> 32,17 y log 10,79 -> 10,56 (24,5 cuadros por segundo en los dos: el final ya
iba asi). `nav3.sh` (COAST 2 COAST, la 1-1 en BEAC, mediana de las lineas MS): dib 16,75 -> 16,50, log 2,52 -> 2,45,
44,8 fps en los dos. Los personajes, el coche y el final se ven igual (capturas de las dos pruebas); en las dos falta
'FIN: modo 27' a tiempo en final.sh antes y despues (llega despues de los 60 s del script).

Imagen: los cuadros congelados antes / despues solo cambian en la pintura del coche, de 6 a 12 pixeles por captura y
en 1 nivel de 255 (las UV del mapa de entorno: Flycast hace el FTRV en doble y redondea al final; en C se redondea
tras cada suma). Lo demas, igual pixel a pixel (en LAKE 2 pixeles de un arbol al fondo cambian tambien entre dos
capturas del mismo binario). Los nodos y las mallas dibujadas, los vertices y el reparto del TA, iguales.

Fisica: la posicion del coche (`DIAG_POS`, cada 300 pasos) sale igual bit a bit antes / despues hasta el paso 3900
(65 s, s 5888 m, la entrada en LAKE); desde ahi se separa porque SEG03 termina de leerse en otro paso (s 5445 / 5452:
la lectura del GD va en su hilo y acaba segun el tiempo de los cuadros) y el piloto automatico se va 0,4 m por
delante; al fin del tiempo en CAST el coche esta en s 20065 antes y 20130 despues. Es lo que pasa con cualquier cambio
de tiempo de CPU: el mismo codigo de antes con el perfil del SH4 (`-DDIAG_PERFIL`, que solo cambia el tiempo) se
separa en el mismo paso 3900 (SEG03 en s 5461). Dos arranques del mismo binario dan las mismas posiciones bit a bit
hasta el final (s 20130,1 los dos).

### 45 cuadros por segundo fijos (plan de recursos, 2026-11-12)

Pedido del usuario: la tasa fija a 45 (decision del port: el original presenta un cuadro por campo cuando llega, hasta
60 / 50). `FPS_OBJETIVO` (demo/main.c, 45; 60 o mas lo quita) solo en carrera (cuenta, carrera, meta, fin del tiempo,
pausa y fin de carrera); los menus, las peliculas y las cargas van como antes.

- Ritmo por campos, sin esperas por tiempo: el cuadro k empieza en el campo g_k = base + techo(k x campos / 45)
  (`pres_espera`, arriba del bucle: genwait sobre la cuenta de campos del manejador del vblank) y se presenta en
  g_k + 2. KallistiOS cambia de imagen en el primer vblank tras acabar el render (`pvr_vblank_handler`); `vbl_antes`,
  registrado antes que el de la PowerVR, le esconde el render acabado hasta su campo (render_completed a 0 y
  render_busy para que no empiece otro encima) y `vbl_despues` lo devuelve. `pvr_scene_finish` va envuelto
  (`-Wl,--wrap`, demo/Makefile) para apuntar el campo de cada cuadro en una cola (tambien los de video.c y sp.c, que
  no esperan): los renders se presentan en orden, uno por cuadro. `pvr_state` es de pvr_internal.h de KallistiOS
  (main.o se compila con su ruta).
- 60 Hz: 3 cuadros cada 4 campos (duran 1, 1 y 2 campos); 50 Hz: 9 cada 10 (8 de 1 campo y 1 de 2). 45 no divide ni
  60 ni 50: el espaciado desigual es inevitable y se repite igual cada 4 / 10 campos (un leve tiron regular) en vez de
  los saltos sueltos de cuando la CPU no llega. Si un cuadro empieza mas de un campo tarde, la cuenta vuelve a
  empezar en ese campo (no se encadenan cuadros para alcanzarla; `tarde` en las lineas MS de `DIAG_MS`).
- La logica no cambia: el reloj de 59,94 pasos por segundo del original (`PERIODO_60`) da a cada cuadro los pasos del
  tiempo pasado desde el anterior, y como cada cuadro empieza en su campo salen 1, 1, 2 a 60 Hz (un paso por campo,
  como 0x1078c8) y a 50 Hz 1,2 de media (59,94 por segundo, como su 6 por 5 x 1000/1001). Fisica, crono, tiempo,
  animaciones y sonido van por pasos: igual a 45 que a 60.
- CPU: `CPU_MS_CORTA` / `CPU_MS_ALARGA` 22 / 18 -> 21 / 17 ms (el cuadro tiene 22,2; la medida ya cuenta las
  interrupciones y el hilo de carga, no las esperas de la PowerVR ni la del campo).

Medido en Flycast (`-DPRUEBA_AUTO -DDIAG_MS -DDIAG_VTX`, el piloto en PALM): a 60 Hz 44,8 cuadros por segundo en IMPE
(GHOS 42,7 con la carga de la union), a 50 Hz (consola PAL, eleccion 50Hz) 43,5-46,9 por cada 30 cuadros (media 45,0;
el reloj en ms de la medida), 0 cuadros tarde, `lejos` en los 4000 m del original; dibujo 15,8-17,2 + logica 1,8-2,3
ms. Con `-DPRUEBA_CRONO` el crono del HUD frente al reloj de la consola (lineas CRONO): 600 pasos en 9,982 s reales a 50 Hz y 1800 en 30,038 s a 60 Hz (59,94 pasos por segundo: 10,010 / 30,030 s), el crono del HUD 9,966 / 29,900 s como a 60 cuadros por segundo. `seguidas.sh`
(7 carreras seguidas por el menu real con el bufer de 1920 KB y los datos de la VQ): zona 1312 KB (1344 con COCHE14)
y RAM iguales antes de cada una, 0 "Out of memory", 0 "pvr_mem: ERROR", 0 frees dobles, 0 texturas rebajadas.
Flycast no mide el tiempo del SH4 de la consola: en la consola el recorte por CPU puede acortar `lejos` si el cuadro
pasa de 21 ms.

### Cambios de etapa: tirones (2026-11-11)

Queja del probador (demo 31, consola real): "en algunos cambios de etapa hay glitches en el cielo y alguna
ralentizacion". Medido en Flycast con `-DPRUEBA_AUTO -DDIAG_PICO` (us de cada parte de `curso_paso`, cuadros de mas
de 28 ms) y el GD frenado (`-DDIAG_GD_LENTO=1000`, con 150 ms por salto de la cabeza; ver abajo lo que supone), de
PALM a LAKE y a CAST. Lo que paraba el bucle y lo hecho:

| Causa | Medido / de donde sale | Arreglo |
|---|---|---|
| Consola serie | KallistiOS manda dbglog / printf por el SCIF a 115200 baudios con espera activa (scif_write_buffer + scif_flush), haya cable o no: ~87 us por caracter. Las lineas del cambio de etapa (VRAM 150 caracteres, CURSO 110, BO, ENTORNO, CHECKPOINT) paraban el bucle: `curso_paso` 27,8 ms al llegar la union y 23 ms con los objetos (Flycast); sin ellas 4,2 ms | `comun/registro.c`: manejador de dbgio delante del SCIF. En carrera las lineas van a un anillo de 4 KB y cada cuadro sale lo que cabe en la cola del SCIF sin esperar (3 x 8 bytes); fuera de la carrera, como antes. No se pierde nada: si el anillo se llena o el bucle se para (error) se vacia esperando |
| Texturas a la VRAM | `sube_tramo` subia la etapa (435-526 KB en el modo OutRun, hasta 1,2 MB) o la union (155 KB) de una vez por las Store Queues | a trozos: `sube_inicia` / `sube_trozo`, 32 KB por cuadro (una textura grande, por partes); el modelo no tiene tablas (`tv`) hasta el final y nadie lo dibuja a medias. Mismas direcciones, cabeceras y rebajas que de una vez (16 trozos de menos de 0,4 ms en Flycast) |
| Hilo de carga | recompone la etapa de SEGS.PAK (3-8 MB de copias; las de los flujos de vertices ahora por palabras, sin una llamada a memcpy por cada 20 o 4 bytes: el ORD7 recompuesto es el mismo, huella de DIAG_PAK igual en SEG00, SEG03 y BK00) y la coloca (`modelo_coloca`) con el bucle en marcha; el planificador de KallistiOS solo cambia de hilo en el tic de 10 ms (el hilo en marcha no entra en la busqueda, sea cual sea su prioridad): el bucle, despertado por el vblank, esperaba hasta 10 ms | `gd_cede` (gd.c): el hilo cede el turno (thd_pass) cuando lleva 2 ms seguidos; el bucle entra con 2 ms de retraso como mucho |
| META.DAT | lectura sincrona en el bucle al llegar la union de la meta (113 KB: ~0,3 s en la consola) | la lee un hilo (`meta_lee`); `meta_lista` solo dice que si cuando esta entera |

Lo que queda en un cuadro (Flycast, tiempos del SH4 emulado): la ruta de la union 3,5 ms y la de la etapa 6,7 ms
(`ruta_anade` + `ruta_prepara`: atan2 de todos los puntos), soltar la etapa 4,9 ms (`ruta_recorta` 1,0 +
`curso_recentra` 3,7: todos los vertices de la union). Caben en un cuadro; no se han repartido.

Despues (Flycast, PALM -> LAKE -> union siguiente, GD sin frenar): ningun cuadro de mas de 28 ms durante las
cargas, `curso_paso` 7,2 ms como mucho (al acabar de subir la etapa: su ruta), SEG03 leido en 4,2 s y el fundido en
su sitio (s 5629). En la consola no se ha medido.

Lo que NO se arregla con codigo: el tiempo de lectura. Una etapa son 2,8-8,2 MB (SEGnn recompuesto) y se pide al
soltar la anterior (300 m dentro de la union). Flycast ya emula el tiempo de lectura del GD (sin el define BK00, 1,45
MB, tarda 1,05 s y SEG03, 4,6 MB, 3,1 s: ~1,4 MB/s) y asi el fundido de PALM -> LAKE empieza en su sitio (s 5629).
Con `-DDIAG_GD_LENTO=1000` encima (en total ~0,5 MB/s, un lector lento) SEG03 tarda 9,6 s (11 s con el hilo
cediendo el turno: en Flycast el bucle no tiene tiempo libre y la carga se queda con menos CPU) y SEG08 (CAST, 6,6
MB) 15,5 s: el coche llega a 60 m del final de la carretera sin la etapa y el bucle la espera (`carga_espera`: 0,68 s
parado en LAKE -> CAST a fondo) y el fundido del entorno, que no empieza hasta tener el cielo nuevo, sale tarde (ver
PARIDAD.md, Cambios de etapa). No hay medida de la velocidad de lectura de la consola del probador (GDEMU).

### Guardado en la VMU (revision 42, 2026-11-13)

Fallo en una Dreamcast PAL real con la revision 41: no se guardaba nada en la VMU (el gestor de memoria de la BIOS no
ensenaba el fichero) mientras Flycast decia "menu: guardado /vmu/a1/OR2C2C (9852 bytes, 20 bloques): bien". La VMU
estaba en el puerto A y su LCD ensenaba el logo (la unidad se detecta y las tramas maple de la LCD llegan).

Lo que se ha mirado:
- **El "bien" era falso.** `fs_vmu` (KallistiOS, `kernel/arch/dreamcast/fs/fs_vmu.c`) guarda todo en RAM y escribe de
  verdad en `fs_close` (`vmu_write_close` -> `vmufs_write`); `fs_write` solo copia a la RAM y el registro miraba eso.
  Cualquier fallo de la escritura real (lectura de la raiz, bloques, FAT, directorio) pasaba sin verse y el +3F4 de las
  licencias se borraba igual.
- **El formato es correcto para la BIOS.** `tools/comprueba_vmu.py` lee la imagen de la VMU (la A1 de Flycast) como la
  BIOS: raiz (0x55, FAT 254, directorio 253 x 13, 200 bloques), cadenas de la FAT del sistema y del fichero, bloques
  libres, entrada del directorio (tipo 0x33, proteccion 0, primer bloque 199 hacia abajo, nombre, fecha BCD con el dia
  de la semana, 20 bloques, cabecera en el bloque 0, relleno a 0) y la cabecera VMS (descripciones de 16 / 32 rellenas
  con espacios, id de aplicacion con ceros, 2 iconos, velocidad 30, eyecatch tipo 2 de 512 + 72 x 56 bytes, reservado a
  0, CRC-16 CCITT de la BIOS (0x1021, inicio 0, sobre cabecera + iconos + eyecatch + datos con el CRC a 0) igual al
  guardado, longitud de datos dentro del fichero, paleta con alfa). Todo bien: lo que escribe KallistiOS es un fichero
  que la BIOS ensena, asi que en la consola la escritura no llego a hacerse (o se corto).
- **Maple.** La LCD y la memoria de una VMU usan la misma trama maple de la unidad (`dev->frame`). `vmu_draw_lcd`
  (KallistiOS) la toma con `maple_frame_trylock` y vuelve sin esperar; `vmu_block_read` / `vmu_block_write` la toman con
  `maple_frame_lock` (esperan a que quede libre), mandan una trama por cuadro (las tramas salen en el vblank: cada
  bloque son 4 fases de 128 bytes y un BSYNC, ~5 cuadros) y esperan la respuesta como mucho 100 ms; un bloque que falla
  se repite 4 veces con 100 ms entre medias. Todo pasa en el hilo principal (la LCD se compone en el bucle,
  `vmu_lcd_paso`), asi que una escritura de LCD no puede colarse entre fases, pero si quedar en vuelo justo antes del
  primer bloque. Las lecturas del GD (musica) y la PowerVR no usan el bus maple (otra DMA): no lo ocupan.
- **Unidad.** Se fijaba /vmu/a1. Bien para el caso del usuario, pero no si la VMU esta en la segunda ranura o en otro
  mando.

Arreglo (comun/menu.c `vmu_escribe` / `vmu_guarda` / `vmu_lee`, comun/vmu.c `vmu_lcd_pausa`):
- Se escribe con `vmufs_write` (la misma funcion que usaba `fs_close`) y se mira su resultado; despues se relee
  (`vmufs_read`) y se compara byte a byte. Si algo falla se repite hasta 3 veces (250 ms entre medias; -7, sin sitio, no
  se repite). El registro dice la unidad, el intento y el resultado: "menu: guardado OR2C2C en a1 (9852 bytes, 20
  bloques), intento 1: bien, releido igual (0)" o el codigo de error (-1 raiz / directorio / FAT ilegibles o sin VMU, -4
  un bloque, -5 la FAT, -6 el directorio, -7 sin sitio, -20 releido distinto, -21 no se puede releer). El fichero va
  rellenado con ceros hasta el bloque (antes `vmufs_write` lo rellenaba solo desde la RAM de `fs_vmu`).
- Las marcas de "cambios sin guardar" (+3F4 bit 1) solo se borran si el guardado fue bien: si falla, se vuelve a
  intentar en el siguiente punto de guardado del menu.
- Mientras se guarda la LCD no recibe nada (`vmu_lcd_pausa(1)`: ademas espera, como mucho 200 ms, a que las escrituras
  de LCD ya encoladas tengan respuesta; al acabar se le reenvia la imagen) y la lectura de la musica del GD esta parada
  (`musica_pausa_lectura`, como antes).
- Unidad: adaptacion de plataforma (el PS2 tiene sus ranuras de tarjeta): al arrancar se busca el fichero en todas las
  VMU (`maple_enum_type(n, MAPLE_FUNC_MEMCARD)`, puertos A..D, ranuras 1 y 2) y se guarda en la que lo tenia; si ninguna
  lo tiene, en la primera VMU enchufada (A1 normalmente). Como hacen los juegos de la consola.
- Y en el menu principal y en el de un jugador guarda a mano (DESVIACION pedida por el usuario, ver PARIDAD.md): en la
  consola real se ve si guarda ("Exito al guardar." con el sonido de aceptar) o no ("Error al guardar!" con el de
  bloqueado), sin registro serie.

Verificado en Flycast (`tools/prueba/vmu.sh`): primer arranque con la VMU vacia, licencia nueva, guardado ("intento 1:
bien, releido igual"), Y en el menu principal (otro guardado y el aviso), `tools/comprueba_vmu.py` sobre la VMU A1 de
Flycast: "resultado: bien" (CRC 40f3 sobre 9852 bytes, 20 bloques desde el 199, 180 libres); segundo arranque con la
misma VMU: "menu: OR2C2C en a1, 10240 bytes, licencia 0" y el titulo lleva al menu principal sin crear licencia.

Sin hardware no se puede comprobar: por que fallaba la escritura en la consola (Flycast responde siempre a tiempo; en
la VMU real la escritura de flash tarda y puede devolver errores que el emulador no da). Con este arreglo, si vuelve a
fallar, la consola lo dice en pantalla con Y; con un cable serie (dcload / BBA) el registro da el codigo exacto. Para
mirar una VMU real con el comprobador hace falta un volcado de sus 128 KB (p. ej. con un DreamShell / VMU tool).

#### Revision 44: escritura propia, codigo de error y pantalla de diagnostico

Con la revision 43 (vmufs_write + relectura) la consola PAL del usuario seguia diciendo "Error al guardar!" (VMU en A1,
con la LCD funcionando; en Flycast guarda bien). Sin cable serie no se sabia el codigo, asi que ahora sale en pantalla.

Lo mirado en KallistiOS (`/opt/toolchains/dc/kos`, HEAD d81aa3fd de 2026-10-24; upstream hasta 6b1248c4 de 2026-11-01
no trae nada de la escritura de la VMU: solo fs_vmu y el tamano de la cabecera VMS):
- `vmu_block_write_internal` (hardware/maple/vmu.c): 4 fases de 128 bytes (BWRITE, fase en el byte 1 del id de bloque)
  y la confirmacion (BSYNC = "get last error", orden 13, fase 4). Se manda, pero su respuesta no se mira; si una fase
  devuelve algo que no es OK, se apunta el error y se siguen mandando las demas y la confirmacion. Cada respuesta se
  espera 100 ms (`genwait_wait`); las tramas solo salen en el vblank (`maple_queue_flush` desde `maple_vbl_irq_hnd`),
  asi que cada orden cuesta un vblank (20 ms a 50 Hz) y un bloque 5. Si no vuelve, la trama se marca libre sin sacarla
  de la cola. `vmu_block_write` repite 4 veces con 100 ms fijos. Nada relee lo escrito.
- `MAPLE_RESPONSE_AGAIN` lo reenvia solo la interrupcion de DMA (`maple_dma_irq_hnd`); `MAPLE_RESPONSE_FILEERR` y
  `MAPLE_RESPONSE_NONE` (una VMU ocupada grabando su flash no contesta en el tiempo del bus, 1 ms) llegan a la funcion
  como fallo de esa fase.
- El sondeo de enchufado (`vbl_autodetect`, un DEVINFO por vblank a un puerto y sus subunidades) usa la trama del mando
  (unidad 0), no la de la VMU; una VMU se da por quitada tras 30 sondeos sin respuesta (`MAPLE_DEV_VALID_TIMEOUT`), y
  la estructura del dispositivo no se libera. La LCD y la memoria usan la misma trama de la VMU (`dev->frame`):
  `vmu_draw_lcd` la toma con trylock y la suelta la interrupcion al volver. La vibracion va en otra unidad.
- `vmufs_write` (fs/vmufs.c): raiz, directorio y FAT leidos; si el fichero existe, se comprueba el sitio (libres + los
  suyos) y se borra en memoria; los bloques se buscan libres de arriba abajo (no hace falta que sean seguidos en los
  ficheros de datos; solo los juegos de VMU van seguidos desde el 0), despues la FAT y el directorio. Codigos -1 raiz /
  directorio / FAT, -4 bloque, -5 FAT, -6 directorio, -7 sin sitio.
- El fichero OR2C2C ocupa 20 bloques (icono de 2 cuadros, eyecatch de 72 x 56 con paleta, licencias y rankings): una
  VMU con otras partidas puede no tener 20 libres (una VMU nueva tiene 200). Era la causa mas probable y no se veia.

Arreglo (comun/vmuesc.c, comun/menu.c, comun/vmu.c):
- Escritura propia (`vmuesc_escribe`) sobre las tramas maple: cada orden se espera hasta 1 s (en tramos de 20 ms), si
  no vuelve se saca de la cola; se mira la respuesta de cada fase y de la confirmacion; cada bloque se relee y se
  compara; un bloque que falla se repite hasta 6 veces con pausas de 30, 60, 120, 240 y 480 ms; las lecturas, 3 veces.
  Los datos van a bloques libres (el fichero viejo sigue entero hasta grabar la FAT y el directorio); solo si no hay
  sitio se reutilizan los del viejo. Al final se relee todo (FAT, directorio y el fichero por su cadena). Todo bajo el
  mutex de vmufs y desde un hilo (nunca desde una interrupcion: `VE_IRQ`). Si falla, el guardado entero se repite una
  vez (500 ms despues) salvo sin sitio, directorio lleno o sin formato.
- Antes de escribir: la LCD parada (`vmu_lcd_pausa` espera a las tramas de LCD en vuelo) y 100 ms mas, la lectura de
  la musica del GD parada.
- Con Y el guardado va en un hilo: el menu se sigue dibujando con "Guardando datos." (en una VMU real son unos
  segundos) y la entrada del menu esta parada hasta que acaba.
- Si falla: "Error al guardar!" (0x31D) y debajo el codigo; sin sitio, "No hay espacio suficiente para guardar." (la
  primera frase de TEXT.PS2 0x30D; hace falta el MENU.DAT nuevo de conv_menu.py, si no sale 0x31D) y el codigo. El
  aviso de error dura 6 s mas que el de bien.
- L + R + Y en el menu principal o el de un jugador: pantalla de diagnostico (letra de la BIOS sobre la imagen; A, B o
  START para salir).

Codigo del error (`vmuesc_codigo`), p. ej. `E-13 FB I2 L180 N20 U1 PA1 M-1 W0 K199 R10`:

| Campo | Significado |
|---|---|
| E | resultado: -1 sin VMU, -2 sin memoria (consola), -3 VMU sin formato o FAT rota, -7 sin sitio, -8 directorio lleno, -10 no se lee la raiz, -11 no se lee la FAT, -12 no se lee el directorio, -13 no se puede escribir un bloque de datos, -14 no se puede escribir la FAT, -15 no se puede escribir el directorio, -20 releido distinto, -21 no se puede releer, -30 desde una interrupcion |
| F | fase en que fallo: R raiz, T leer FAT, D leer directorio, S comprobar sitio, B bloques de datos, F grabar FAT, E grabar directorio, V relectura final (X: ninguna) |
| I | intento del guardado entero (1 o 2) |
| L | bloques libres en la FAT (-1: no se llego a leer) |
| N | bloques que hacen falta (20) |
| U | VMU enchufadas (unidades con memoria) |
| P | unidad usada: puerto A..D y ranura 1 / 2 (PX0: ninguna) |
| M | ultima respuesta maple mala: -1 no contesta, -2 funcion mala, -3 orden mala, -4 "otra vez", -5 error de fichero, 7 bien, 8 datos, T no volvio en 1 s, 98 leido pero distinto, 97 datos de otro bloque |
| W | orden que fallo: 0..3 fase de escritura, 4 confirmacion, 5 lectura, 6 comparacion (-1 ninguna) |
| K | bloque en que fallo (-1 ninguno) |
| R | repeticiones de bloques y lecturas (tambien si al final fue bien) |

Pantalla de diagnostico (`vmuesc_pantalla`): las VMU (puerto, funciones, function_data[0], `valid`), la unidad que se
usaria, y paso a paso con el tiempo y la respuesta maple: 1 leer la raiz (formato: FAT, directorio, bloques), 2 leer la
FAT (bloques libres), 3 leer el directorio (ficheros, huecos, OR2C2C y si caben 20 bloques), 4 en el bloque libre mas
alto: leerlo, escribir otro contenido con la ruta propia ("escribir r/ms" de las 4 fases y de la confirmacion: 7 es
bien), releer y comparar, 5 restaurarlo con `vmu_block_write` de KallistiOS (con la propia si KOS falla) y releer. Al
final "TODO BIEN", "VMU BIEN, SIN SITIO" (todo funciona pero no caben los bloques del fichero: borrar partidas) o "HAY
FALLOS". El bloque de prueba esta libre en la FAT: no se toca ningun fichero.

MENU.DAT: el texto 0x30D va en el MNU2 (conv_menu.py, TEXTOS_GUARDAR); con un MENU.DAT de antes el menu pone 0x31D
tambien sin sitio (el codigo E-7 lo dice igual). Para tenerlo: borrar MENU.DAT de datos/ y volver a pasar
tools/regenera.py (solo rehace ese paso, ~1 min). El nuevo solo cambia el MNU2 (32 bytes mas; texturas iguales).

Verificado en Flycast: `tools/prueba/vmu.sh` (licencia nueva guardada y Y: "vmuesc: OR2C2C en a1: 0 ... 2840 ms", el
segundo guardado en los bloques libres 179..160 y el viejo liberado; `comprueba_vmu.py`: resultado bien, 180 libres;
segundo arranque: licencia leida) y `tools/prueba/vmu_diag.sh` (VMU con 10 libres: "E-7 FS I1 L10 N20 U2 PA1 M0 W-1
K-1 R0" y "No hay espacio suficiente para guardar."; la pantalla de diagnostico con todos los pasos bien: fases 7 en
10-20 ms cada una, KOS 85 ms por bloque). En Flycast la VMU contesta siempre a la primera; lo que haga la real lo dira
esta pantalla.

## 3. Otros riesgos de la consola real

| Riesgo | Estado |
|---|---|
| Lecturas del GD de la musica mezcladas con las cargas | KallistiOS las serializa, pero en un GD real la cabeza saltaria entre ficheros en cada trozo (~100-200 ms por salto). `gd.c` marca las lecturas que no son del hilo de la musica (`gd_hilo_fondo`, `gd_ocupado`) y el lector espera 300 ms tras cada una (salvo con el anillo casi vacio). Con la carga de etapas en segundo plano leen dos hilos: cada lectura de `gd.c` va entera bajo un mutex propio y se repite si falla (con ordenes solapadas KallistiOS devolvia ERR_SYS en Flycast). Las cargas de etapa (bifurcacion, vuelta a SEG00) van entre `musica_pausa_lectura(1/0)`; mientras tanto el lector alimenta el AICA (`snd_stream_poll` con un mutex), porque el bucle no llama a `musica_poll`. El anillo de 1 MB son ~21 s de ADPCM a 48 kHz. `musica_pon` ya no espera sin fin el colchon (3 s como mucho). |
| Store Queues (`pvr_dr`) y otros hilos | `pvr_list_begin` toma el mutex de las SQ (`sq_lock`) hasta `pvr_list_finish`; `snd_stream` y `pvr_txr_load` tambien lo toman. El hilo de la musica solo usa SQ (via `snd_stream_poll`) durante las cargas, fuera de las listas. Correcto. |
| Tiras sin fin (EOL) | los efectos saltaban vertices sueltos detras del plano cercano y la tira se quedaba abierta antes de la siguiente cabecera (parametro ilegal para el TA real). Ahora cada cuadrilatero va entero o no va (`pt_cuad`). |
| Cache y DMA del GD | `cdrom_read_sectors_ex` invalida la cache sobre el destino; todos los destinos van alineados a 32 y en multiplos de 2048 (`gd_carga`, `hud.c`, el lector de musica). Sin DMA hacia memoria que la CPU toque a la vez. |
| `snd_sh4_to_aica` | en esta version de KallistiOS no espera al ARM; `sfx.c` solo manda cambios (frecuencia > 0,2 % o volumen), unas pocas ordenes por cuadro. |
| Flujos de audio en canales >= 32 | KallistiOS arranca los dos canales de un `snd_stream` estereo con un mapa de 32 bits (`aica_cmd_t.cmd_id`, `aica_sync_play` del ARM): con canales >= 32 nunca suenan. La musica pide su flujo antes que `sfx.c` (canales 0 y 1); la pelicula recibe el 33 y el 34 y `video.c` los enciende a mano (ver Peliculas). Cualquier flujo nuevo pedido despues de `sfx_inicia` tiene el mismo problema. |
| Musica a 48 kHz | el AICA reproduce cada canal con su paso (OCT/FNS); 48 kHz es un paso algo mayor que 1 sobre la salida de 44,1 kHz: valido. |
| Alineaciones | blob de texturas a 32 (cada textura en multiplos de 32, `pvr_txr_load` copia de 32 en 32), vertices de 24 bytes (floats a 4), texturas VQ en direcciones multiplo de 8. |
| CPU | Flycast no reproduce el tiempo del SH4; el acortado de seguridad de `lejos` usa el reloj real (`ms + ms_log`), asi que se ajusta solo en la consola. |
| Video | VGA: 640x480 a 60 Hz. Sin VGA: NTSC entrelazado a 60 Hz (el generico de KallistiOS). En una consola PAL (flash: Europa) sin VGA se pregunta a 50 Hz: A = 60 Hz, B o nada en 10 s = 50 Hz (`elige_video`). La logica va a 60 pasos por segundo con el reloj (salto de cuadros), asi que a 50 Hz va a la misma velocidad. Probado en Flycast con region Europa y emision PAL. |
| Plano de fondo (z de recorte) | KallistiOS pone ISP_BACKGND_D = 1e-4 (`pvr_set_zclip`): en la consola real no se dibuja nada con 1/w menor (mas alla de 10 km). El cielo del fundido de la union iba a z fija 1e-5 y desaparecia en la consola (Flycast no lo recorta); ahora 1,2e-4.. (ver PARIDAD.md, Cielo de la union en la consola real). |
| Vertices enormes | la PowerVR calcula los planos de z, color y UV de cada triangulo en coma flotante desde sus vertices: con vertices a millones de pixeles (el cielo, que rodea la camara, recortado en el plano cercano de 0,1 m) pierde la precision (bandas y texturas rotas; Flycast usa la GPU y no lo muestra). El cielo se recorta en w = 50 m (`CIELO_CERCA`). |
| Arranque desde GDEMU | `tools/mkgdi.py`: IP.BIN de `makeip` con areas JUE (sin region), soporte VGA (perifericos E000F10), 1ST_READ.BIN sin desordenar (GD, no CD-R) al final de la pista 3 (LBA 45000). |

### Peliculas (comun/video.c, 2026-11-09)

Fallo en la consola (GDEMU, PAL, RGB): "muestra el nombre del titulo, se congela y no hay audio"; se daba por bueno en
Flycast. **Causa, reproducida en Flycast con el video.c y los .VQV de antes y los datos actuales:** el flujo de audio
de la pelicula recibia los canales 33 y 34 del AICA (sfx.c ya habia reservado del 2 al 32) y KallistiOS no los
enciende (ver la tabla de arriba: KEYONB a 0 en el registro del canal, posicion 0, snd_stream no pide datos nunca).
El anillo de audio (128 KB, 2,7 s a 48 kHz) se llenaba, el lector del GD se paraba esperando sitio y el video se
quedaba en el cuadro 76 (~3 s: con la pelicula de titulo primero, justo cuando aparece el rotulo) sin sonido. Las
demas hipotesis no hacian falta para explicarlo, pero se han cubierto igual:

| Hipotesis | Comprobado / hecho |
|---|---|
| (a) caudal | Antes 0,9 MB/s (512x256, libro por cuadro, audio a 48 kHz, cuadros alineados a sector). Ahora ~440 KB/s (256x256, libro por grupo de hasta 12 cuadros y en cada corte de plano, audio a 32 kHz, registros de tamano variable): MVATTR 441 KB/s, MVTS 436 KB/s. Calidad (PSNR contra el MPEG a 640x480, cuadros de 8, 20 y 38 s de attr50): 35,4 dB antes, 33,7 ahora; rotulo de ts50: 31,1 y 27,1 dB (mas blando, legible). Las .VQV van al final del disco (`mkgdi.py`, peso 2: LBA ~533000-549000), la zona mas rapida en un GD de velocidad angular constante. |
| (b) lector | Lecturas de 64 sectores (128 KB) seguidas, por DMA a destinos alineados a 32 que nunca dan la vuelta al anillo; `gd.c` cuenta los fallos (`gd_errores`) y con ERR_DISC_CHG / ERR_NO_DISC reinicia la unidad antes de repetir. El lector va con prioridad 9 (el bucle 10). |
| (c) dos snd_stream | El flujo de la pelicula usa la llamada directa (`snd_stream_set_callback_direct`: el SH4 copia el audio a la RAM del AICA con `spu_memload_sq`), sin el DMA del G2 ni el semaforo `stream_sem` que comparte con la musica, y nunca devuelve 0 (con 0 snd_stream rellena por DMA): si falta audio rellena con silencio (0x80). Si el AICA no pide datos en 2,5 s el audio se tira y el video sigue. |
| (d) CPU | El bucle se para en `pvr_wait_ready` cada cuadro; el lector duerme cuando el anillo esta lleno. Musica parada y sin leer (`musica_para`, `musica_pausa_lectura(1)`) durante la pelicula. |
| (e) primer cuadro | Precarga de 1,5 s (o el anillo lleno) pintando en negro; con tope de 10 s. |

RAM: desde 2026-11-09 los anillos van en el hueco de la union prestado (`video_bufer`, ver RAM del arranque y del
menu): anillo de video de 1 MB (~2,3 s) + 2 x 64 KB de audio, sin pedir nada al monton. Sin bufer prestado, como
antes: lo que quepa en el monton dejando 192 KB libres (512 KB-1 MB). VRAM: 2 texturas de 18 KB.

Diagnostico para el probador (como `pvr_colgado`): si no llega un cuadro nuevo en 1 s, o la PowerVR no termina 20
cuadros seguidos, la pelicula se para, escribe sobre la imagen (cuadros leidos/vistos/reloj, KB/s del GD leyendo y de
media, peor lectura, errores del GD y del lector, estado del lector, audio y sus canales, faltas de audio) y a los
12 s (o con START) sigue al titulo. Un hilo vigilante (prioridad 8) escribe lo mismo con el paso en que esta
("COLGADO en 'snd_stream_poll'", etc.) si el bucle no da senales en 1,5 s: el hilo principal bloqueado dentro de
KallistiOS. La letra es la de la BIOS copiada al empezar (bfont espera a que el GD quede libre: con el GD colgado se
bloquearia). En Flycast el texto sale sobre negro (Flycast no copia a la VRAM lo que dibuja la PowerVR); en la
consola sale sobre el ultimo cuadro. Ademas cada pelicula deja en la consola serie la precarga, los canales del audio
y un resumen con el caudal medido.

Medido en Flycast (2026-11-09, las dos peliculas enteras con audio, sin faltas): lectura 1860 KB/s (64 sectores en
69-72 ms), media 438 KB/s. Lector limitado con `-DPRUEBA_VIDEO_KBS=470`: igual, sin faltas de audio; a 300 KB/s la
imagen va a saltos (siempre el ultimo cuadro leido) pero no se para; a 20 KB/s: diagnostico "sin cuadros nuevos en
1 s" y al titulo. `-DPRUEBA_VIDEO_COLGADO=100` duerme el bucle en el cuadro 100: el vigilante escribe el diagnostico.
SIN VERIFICAR en la consola: el caudal real del GDEMU/GD con la pelicula fuera del disco (el diagnostico lo dira si no
llega).

## Espacio del GD-ROM (2026-11-10)

mkgdi.py: track03 desde el LBA 45000 hasta 549150 - 32: (549118 - 45000) x 2048 = 1 032 433 664 bytes (984 MiB). Los
datos de antes de C2C ocupaban 599 MiB (musica 450 MiB, etapas del modo OutRun 78 MiB). Las 47 etapas que faltaban
(15 de OutRun 2 SP, 30 al reves, PALM_T, BEAC_T; conv_union.py etapa_ficheros: SEGnn + COLnn) son unos 250 MiB; el
arbol de OUTRUN2SP (10 bifurcaciones de ~1,4 MiB y 5 metas de 0,3..0,8 MiB) 18 MiB; las misiones 0..7 de Races.bin
(15 uniones LRBK / SUMOEND) ~16 MiB. Quedan ~100 MiB: no caben las 230 uniones que faltan para todas las misiones
(~280 MiB: cada union lleva la luz de su etapa cocida en los vertices, el cielo de la etapa y los carteles de sus
destinos). PALM_BT / BEAC_BT / PALM_BR / BEAC_BR no se convierten (ningun curso de Races.bin ni csc_data los usa).

Uniones empaquetadas (2026-11-10, tools/pak_union.py, comun/gd.c): las 262 uniones de todos los arboles (BK00..BK261:
modo OutRun, OUTRUN2SP y las 94 misiones de Races.bin) ocupaban 334,5 MiB como ORD7 sueltos; casi todo se repite entre
ellas (las 194 LRBK son el mismo cs_LRBK_PALM con la luz de la zona cocida en el color de los vertices, los mismos
porticos con dos carteles de destino y el cielo de su etapa). UNIONES.PAK guarda una vez cada trozo distinto (corte por
contenido, ~1,3 KB de media; los vertices en dos flujos, x y z u v y color, porque la luz solo cambia el color) y cada
BKnn.DAT queda en un descriptor de < 4 KB con las operaciones que recomponen el ORD7 de antes byte a byte (pak_union.py
lo comprueba al escribir; gd_carga_en lo hace en la consola, gd_tam da el tamano recompuesto para el hueco de la
union). 334,5 MiB -> 21,6 MiB (paquete 21,1 MiB). Datos: 887 MiB con 47 uniones -> 854 MiB con las 262 (130 MiB
libres). Lectura: las operaciones van por orden de origen en el paquete con una ventana de 64 KB (memoria temporal; 16
KB o un sector si no hay), asi que la cabeza solo avanza; como mucho 13 saltos de mas de 64 KB por union (~1,3..2,6 s
mas en un GD real, a 100-200 ms por salto; la union se pide 2500 m antes del final de la etapa, mas de 25 s antes).
En Flycast BK30: 0,95 s suelta, 1,46 s empaquetada; BK100 0,96 / 1,56 s. Sin memoria del monton: la ventana es lo que
sobra del hueco de la union detras del fichero (o el sector de gd.c) y el descriptor un sector fijo (2 KB de RAM): con
una ventana pedida a malloc el hueco que dejaba hacia fallar BKD.DAT detras de BK135 (misma RAM libre, otro reparto).
Comprobado: `-DDIAG_PAK` imprime la huella del ORD7 recompuesto en la consola (`pak_union.py --huella` la del suelto):
BK100 1aa403be y BK101 8593a659 iguales; cuadro congelado (DIAG_CONGELA) de BK30 igual pixel a pixel; en BK100 76
pixeles distintos, todos del tiempo de carga (el punto que parpadea en el mapa del curso, un coche del trafico y una
farola a lo lejos), no de la union.
RAM: con todos los arboles en CURSO.DAT los huecos crecerian a 8224 KB (SEG46, arboles 125, 177, 187, 192) y 1730 KB
(las 7 uniones con el cielo de FLOR_R: BK145, 161, 166, 219, 225, 241, 253): "Out of memory" al arrancar. curso_huecos
los deja en 7842 / 1480 KB (HUECO_*_MAX, los de antes) y avisa de los 14 ficheros que no caben; esas carreras se paran
con su error. VRAM (tools/vram.py --zona 1344, todos los arboles): BK241 + LASV -254 KB y BK135 + LASV -19 KB (la demo
sube entonces fuera de la zona o rebaja). En las metas de las misiones META.DAT no cabe (8 KB: "META: sin META.DAT")
tambien con las uniones sueltas. PENDIENTE todo eso.
Al convertir mas uniones: `conv_union.py iso dir/ --arboles=1,100,...,193 [--parte=k/n]` sobre los ORD7 sueltos y despues
`pak_union.py dir/ salida/` con todas (el paquete se rehace entero).

Ficheros enteros iguales (2026-11-10, tools/mkgdi.py): se enlazan y genisoimage los escribe una vez (las entradas del
directorio apuntan al mismo LBA): 9 COLBKnn.DAT de las misiones y 3 descriptores de union, 214 KB.

Etapas empaquetadas (2026-11-10, `pak_union.py --pak=SEGS.PAK --prefijo=SEG --tope=7842`): lo mismo con las SEGnn.DAT
(las 62 etapas de todos los arboles; las de las misiones repiten modelo, texturas y geometria de su zona con otra luz).
Byte a byte se repetian 29 MiB entre etapas (corte por contenido; alineado a sectores solo 2,3 MiB) y apenas nada en
lo demas (musica 3 MiB en sectores de silencio, coches 0,7, voces 0,3, colisiones 0,3; ficheros enteros iguales: 9
COLBK de 16 KB y 3 descriptores de union). 60 etapas: 289,1 -> 262,1 MiB (SEGS.PAK 262,0 MiB); SEG13 y SEG46 van
sueltas (no dejan sitio en el hueco a la ventana y al descriptor). Datos: 852,7 -> 825,6 MiB (**27,1 MiB menos**).
El descriptor de una etapa ocupa varios sectores (hasta 1007 operaciones, 12 KB): `pak_lee` lo lee al final del hueco
de la etapa y usa de ventana (hasta 128 KB) lo que queda entre el fichero y el descriptor; despues la colision va detras
del fichero como antes. `gd_tam` da el tamano recompuesto (curso_huecos) y guarda los tamanos (512 ficheros) para no
leer un sector por pregunta. Comprobado con `-DDIAG_PAK` y `pak_union.py --huella` de los sueltos: SEG00 850e04b1,
SEG03 032199a3, SEG08 b1637383 iguales (y el empaquetador recompone y compara las 60). Lectura en Flycast: hasta 14
saltos de mas de 64 KB por etapa; SEG03 2,68 -> 3,82 s y SEG08 3,80 -> 5,47 s con la ventana de 64 KB (varios Flycast
a la vez), SEG03 3,52 s con la de 128 KB; en un GD real ~1,4..2,8 s mas por los saltos; la etapa se pide al soltar la anterior, ~1000 m (~12 s a 300 km/h) antes de necesitarla.

### El limite y las cifras de ahora (2026-12-13, GDEMU)
El track03 tiene que caber hasta FIN_GD = 549150 - 32: del LBA 45000 al 549118 son 504 118 sectores = 1 032 433 664
bytes = **1 008 236 KB**. tools/gdi.py pone los datos, el relleno de ceros 0.0, las peliculas (.VQV) y el 1ST_READ.BIN
el ultimo, terminando en el sector 549118 (la BIOS solo lo arranca cerca del final). Antes, si no cabia, `escribe` no
ponia el relleno y escribia en silencio un track03 mas grande, con el 1ST_READ.BIN pasado el final: Flycast lo
arrancaba, GDEMU no. Ahora falla (`gdi.NoCabe`, un SystemExit: el programa de Windows lo da como ERROR) diciendo cuantos
KB sobran, sin escribir nada, y la linea "gdi en ..." dice lo que queda libre (tools/pruebas/test_gdi.py).
Medido con gdi._mide (datos + 1ST_READ.BIN):
- Clasica Rev 3.9.19 (datos de la 3.9.19, 980 ficheros, 1ST_READ.BIN de integra 1832a49, 865 360 B): 485 420
  sectores, **libres 18 698 sectores = 37 396 KB (36,5 MB)**: pasa de los 8 MB de margen pedidos, asi que no se
  recorta nada (ni uniones ni musica; sus BK498..508 ya son descriptores de UNIONES.PAK). El programa de Windows de
  la clasica (outrun2dc.py -> regenera.py) monta los mismos ficheros desde la ISO; si alguna vez no cupiera, gdi.py
  falla con los KB que sobran.
- RetroCars Rev 2.15.38 (datos_mod25, 992 ficheros, 1ST_READ.BIN 879 316 B): 522 847 sectores = 1 045 694 KB,
  **37 458 KB de mas**; ese disco (y el del 2026-12-08, 1 043 904 512 B) no arrancaba en GDEMU. Lo que lleva de mas
  frente a la clasica: las canciones propias (MUS67 26 778 KB, MUS74 17 020, MUS72 11 994, MUS76 7 326, MUS73 / 75 / 77
  1 119 cada una: 67 474 KB), las 11 uniones del campeonato de Holly BK498..508 sueltas (ORD7 enteras, 15 702 KB; en la
  clasica son descriptores de UNIONES.PAK) y KITT, el Ecto-1, el DeLorean y el Firebird (~3 MB).
- RetroCars Rev 2.15.39 (rama mod-integra, no en esta; datos_mod26): **libres 5 274 sectores = 10 548 KB (10,3 MB)**:
  1. BK498..508 dentro de UNIONES.PAK, como en la clasica y como las saca el programa de Windows desde la ISO
     (`pak_union.py --anade datos/`, anade_sueltas: rehace el paquete con las 262 de antes, comprueba que sale igual
     byte a byte con sus descriptores, y pone detras los trozos nuevos; descriptores de 660..1284 B). Estaban sueltas
     porque sus descriptores apuntaban al UNIONES.PAK de la clasica (docs/PARIDAD.md "Cielos de las uniones"): se
     cambiaron por los ORD7 enteros. Paquete +900 KB, **-14 780 KB** en el track03.
  2. Sobrantes: ninguno que quitar. COCHE15.DAT es igual que COCHE07.DAT (ya va una vez: "ficheros repetidos"); los
     datos de OutRunners (CORE.ASSETS, SPRITES.Z, TILES4.Z, PCM.BIN, AICA_*.BIN, SPLASH.BIN) los lee OUTRUNNERS.BIN
     (or_programa_lanza); FING* / FINH* / FINALG.DAT (394 KB, tambien en la clasica) no los nombra el codigo, pero no
     llegan para nada y se dejan.
  3. Las canciones propias del Mod (y solo esas: MUS67, MUS72..77) a 22 050 Hz con tools/musica_frec.py: el ADPCM
     decodificado como el AICA (tools/c/musica.c, modo adp), ffmpeg a 22 050 Hz y otra vez a ADPCM, con un sector de
     cabecera 'MFRQ' + u32 frecuencia delante. comun/musica.c (lector) salta ese sector y la pista suena a su frecuencia
     (sin cabecera, MUS_FREC como siempre). **-33 225 KB**. 22 050 es la mitad exacta y deja 2,3 MB sobre los 8 MB de
     margen pedidos; el minimo que los daba era ~23 900 Hz (casi el mismo ancho de banda: 11 frente a 12 kHz).
  El programa de Windows (outrun_taxi.py, espacio_gd) hace 1 y 3 sobre los ficheros del disco del usuario antes del
  GD-ROM; el de la clasica (outrun2dc.py) y regenera.py --gdi solo tienen la comprobacion de gdi.py.

## Credito del port: PORT BY ARKRETRO (2026-12-14)

Pedido del usuario: "lo del rotulo de Port by Arkretro es por seguridad, tanto en clasica como en RetroCars, mas que
nada porque otros usuarios estan usando mi Port y modificandolo". La pantalla de inicio lleva el rotulo PORT BY ARKRETRO
(abajo y centrado, fuente del menu, azul 0x23457E; en la clasica llega con este cambio, igual que en RetroCars) y el
programa comprueba que sigue ahi. Si alguien modifica el
1ST_READ.BIN para quitar o cambiar el credito, el juego no sigue.

Que se comprueba (comun/menu.c, funciones `cred_*` y `credito_comprueba`):
- **El texto**: no esta en claro en el binario (cada letra guardada con su propia mascara); se descifra al usarlo y su
  huella FNV-1a de 32 bits tiene que ser la del rotulo. Cambiar una letra cualquiera lo detecta.
- **El codigo que lo dibuja**: el dibujo (texto, sitio, tamano, color y fuente) y las comprobaciones van en una seccion
  propia, `.text.credito`. Al enlazar, `tools/sella_credito.py` (lo llama `demo/Makefile` justo despues de `kos-cc`)
  calcula la huella FNV-1a de ese tramo y escribe direccion, largo y huella en `cred_sello`. El programa repite la cuenta
  sobre su propio codigo en la RAM. Un binario sin sellar, o con un solo byte cambiado en ese tramo, no pasa.
- **Que se dibuja de verdad**: el titulo marca que el rotulo se ha pintado; sin esa marca, START no sale del titulo (y
  pasado un segundo en el titulo, salta el aviso).

Cuando: al arrancar (justo despues de poner el modo de video, antes de leer los datos), en cada cuadro del titulo (el
texto, al dibujarlo), al pulsar START en el titulo y al empezar cada carrera. Son unos cientos de bytes de cuentas en
momentos de carga: nada en el bucle de la carrera.

Si falla: linea `CREDITO: copia modificada...` en la consola serie, la PowerVR se para, el sonido se apaga y queda una
pantalla fija con "Copia modificada: falta el credito PORT BY ARKRETRO / El juego se detiene." (letra de la BIOS ya
copiada, `vmuesc_aviso`). El juego se queda ahi. No escribe en la VMU ni toca nada fuera del propio programa.

Como se construye: no hace falta ningun paso aparte. `make -C demo` (tambien `windows/construye.sh`, que compila el
demo con el mismo Makefile) sella el ELF; `python3 -I tools/sella_credito.py --comprueba demo/demo.elf` dice si el
sello cuadra. Prueba de anfitrion: `tools/pruebas/test_credito.py` (huella del rotulo y herramienta sobre un ELF
sintetico y sobre `demo/demo.elf` si esta compilado). Prueba en Flycast: un binario con `-DPRUEBA_ARKR_ROTO` (el rotulo
alterado) tiene que dar la pantalla del aviso al arrancar.

Limites: frena las copias modificadas a mano sobre el binario publicado (cambiar el texto, la llamada que lo dibuja o
un byte del codigo sellado). Quien tenga el codigo fuente puede quitar la comprobacion y compilar: esto protege el
binario, no las fuentes.

## 4. Pruebas

- Entorno y datos desde cero (contenedor nuevo): `tools/instala_entorno.sh` (KallistiOS d81aa3f con kos-chain stable,
  GCC 15.2; SH4ZAM 7e57d5c de kos-ports, Rendimiento: SH4ZAM; Flycast Release sin Vulkan; paquetes de apt y pip) y `tools/regenera_datos.sh <iso> <datos/>` (todos los
  conversores, 4 pasos a la vez con un hilo cada uno, intermedios en /dev/shm; idempotente). Regenerado el 2026-11-10:
  513 ficheros, 852,7 MiB (62 SEG + 62 COL, 262 descriptores BKnn + UNIONES.PAK de 20,1 MiB, 62 MUS; con SEGS.PAK desde
  el 2026-11-10: 514, 825,6 MiB); huellas de
  BK100 / BK101 sueltas 1aa403be / 8593a659, las de arriba; ~2 h 40 min en 4 nucleos. Pruebas en Flycast:
  `tools/prueba/` (nav.sh, nav3.sh, pal.sh; ver su README). Con todos los arboles el arranque tarda minutos en
  Flycast antes de la pelicula: curso_huecos hace miles de gd_busca y cada una relee el directorio del GD (PENDIENTE:
  guardarlo una vez).

- Programa de Windows (2026-11-13): `windows/construye.sh [salida/]` hace OutRun2DC.zip (Python 3.13 embebido,
  numpy / scipy / Pillow / imageio-ffmpeg de PyPI, tools/c compilado con mingw-w64, el 1ST_READ.BIN de demo/ y el
  IP.BIN de makeip; nada del disco). El usuario abre OutRun2DC.bat, elige su ISO y una carpeta, y
  `windows/outrun2dc.py` llama a `tools/regenera.py` (el orquestador en Python que sustituye al bash de
  regenera_datos.sh, que ahora solo lo llama) y a `tools/gdi.py` (el GD-ROM sin genisoimage ni makeip: igual byte a
  byte que el de genisoimage salvo las fechas y el identificador de la aplicacion; mkgdi.py tambien lo usa).
  tools/nativo.py: las partes en C (cc en Linux, las DLL / EXE del paquete en Windows con OR2_NATIVO) y ffmpeg (sin
  ffprobe: cuadros por segundo y duracion de `ffmpeg -i`). Las DLL van sin FMA (-ffp-contract=off, cualquier x86-64);
  en Linux pvs.c sigue con -march=native. Los pasos corren con PYTHONHASHSEED=0 (conv_sp.py cambiaba de una vez a otra:
  NOM5*, RANKSP, RUTASP, SPFE). Probado en Linux (regenera.py contra datos de regenera_datos.sh: los mismos bytes en
  coches, menus, HUD, musica, sonido, peliculas, SEG43 y SEGS.PAK, curso y uniones) y el paquete en wine 11.21 (todo el
  recorrido hasta el GD-ROM): igual salvo los coches (orden de las caras de qhull en los volumenes de sombra, la misma
  envolvente), MVTS.VQV (90 bytes de 7,9 MB: numpy / scipy de Windows) y las listas PVS de las etapas (113 -> 114 KB en
  SEG43: el FMA de -march=native en Linux; la pvs.c de Linux sin FMA da los mismos bytes que la DLL).

- `cd demo && make` sin avisos; `make CPPFLAGS=-DDIAG_VTX` imprime por la consola serie cada 60 cuadros los
  vertices (total y etapa), la CPU, la distancia, la VRAM libre, el presupuesto del TA (3D, etapa y su tope, 2D,
  `ta_f`), las tiras aceptadas y su cuenta teorica (`tiras`, `teo`), lo que dibujaria el original de la etapa (`orig`,
  vertices de los nodos visibles), los cortes del reparto (`cerca`, `clase`, `alfa`), el nodo quitado mas cercano
  (`desde`, su radio) y la niebla; en la consola, lo que gasto de verdad el TA (`real`, `opb`). `-DDIAG_SIN_CPU` deja
  `lejos` fijo (para medir en Flycast, que no da el tiempo del SH4). `-DDIAG_SIN_COCHE` no dibuja el coche del jugador
  (para ver al piloto y a la acompanante); `-DDIAG_RUTA` cuenta las reservas de la ruta y el monton si una falla.
- En la consola: si se cuelga, foto del texto de `pvr_colgado`; con `DIAG_VTX` y un cable serie, las lineas `DIAG`.
