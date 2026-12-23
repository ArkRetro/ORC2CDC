# Acelerar antes del GO (Rev 2.15.63, RetroCars)

El jugador puede pisar el gas durante la cuenta atrás: el motor sube de vueltas, se oye y se ve en el
cuentarrevoluciones, el coche no se mueve hasta el GO y sale con las vueltas que lleve. Es el cambio de la Rev 3.9.22
de la clásica (rama `salida11`), con los turbos y las mecánicas de RetroCars como estaban. `-DSALIDA_GAS=0` vuelve al
comportamiento de la 2.15.62.

## Turbos y mecánicas propias (auditoría)

Hecha sobre la 2.15.62 antes de cambiar nada. Las líneas son de `demo/main.c` de la 2.15.63; entre paréntesis, las de
la 2.15.62.

### Dónde corren

| Mecánica | Coches | Función y línea | ¿Corre en la cuenta atrás? |
|---|---|---|---|
| Acelerón de pedales | taxi (ficha 7), Firebird (12) | `turbo_taxi_paso`, desde `coche_paso`, 7077 (7040) | **Sí**. Hasta ahora veía gas 0 y freno 0 |
| Caza y acelerón del Ecto-1 | Ecto-1 (11) | `ecto_carrera` 15144 (15090), llamada en 21338 | La caza no. El acelerón sí corre, pero solo lo dispara la caza |
| Guía del acelerón | los tres anteriores | `coche_paso`, 7088-7098 | Solo actúa con el turbo empujando o cayendo |
| Turbo boost: salto | Firebird | `boost_paso` 15554 (15500), llamada en 21360 | No |
| Hover Conversion | DeLorean (10) | la misma `boost_paso`, `bst.hover` | No |
| Turbo volador | vaina (9) | la misma, `VAINA_TURBO_VUELO` | No |
| MODO ARIETE | BLOSTE-A (13) | `ariete_paso` 15010 (14956), llamada en 21444 | No |
| Alerones, fuego y péndulo | vaina | `vaina_carrera` 15043 (14989), llamada en 21394 | No |
| Motores propios | vaina, BLOSTE-A | `vsf_paso` 6908 (6889), una vez por cuadro | **Sí**. Van con la velocidad, no con las rpm |
| Salpicadero | Firebird, DeLorean, Ecto-1 | `kit_paso` 18270 (18216) | Sí. Lee las rpm |
| Voces de KITT | Firebird | con el disparo del acelerón, X y el salto | No |
| Derrape propio de la vaina | vaina | `derrape_vaina`, `comun/or2_fisica.c` | No (`VAINA_DERRAPE` 0 y pide 90 km/h) |
| Turbo guiado de 20 s | vaina | `VAINA_TURBO` 0 | Apagado desde la 2.15.50 |

Lo único que podía cambiar al dejar pasar los pedales es el acelerón: un segundo de freno en la cuenta lo habría armado.

### Cómo es cada una

| | Se activa con | Dura | Potencia y velocidad máxima | Recuperación y restricciones |
|---|---|---|---|---|
| Acelerón (taxi, Firebird) | freno >= 0,45 durante 1,00 s seguido, soltarlo y gas por encima de 0,50 antes de 1,20 s | sube 3 s, empuje 6 s en total, caída 4 s | hasta 110 m/s²; 400,5 km/h de velocímetro | 1 s de espera. Lo cortan un choque, la grúa o quedarse sin pasillo |
| Ecto-1 | X con un coche a menos de 480 m y 25° por delante; el turbo salta al acabar la caza | caza de 2,1 a 3,6 s; turbo igual que el acelerón | la punta x 1,18 (355 km/h) | 10 s de luces y sirena sin poder cazar. La secuencia de freno no lo dispara |
| Salto del Firebird | barra llena y X (B si X está ocupada) | el vuelo: según el techo del tráfico y la zona | conserva la velocidad del despegue | desde 100 km/h, en zonas de SALTO.DAT, sobre asfalto, sin choque y casi recto |
| Vuelo del DeLorean | barra llena y X | 20 s | conserva la velocidad del despegue, con la física de carretera | desde 100 km/h, sin túnel ni techo bajo, lejos de la unión |
| Vuelo de la vaina | igual | 10 s | igual | igual |
| MODO ARIETE (desde la 2.15.66) | barra llena y X | 20 s: sube 3 s, empuje hasta el segundo 16, caída 4 s | 400,5 km/h, con la guía del acelerón; el tráfico tocado desaparece | la barra no baja; no arranca durante un choque o la grúa. En la 2.15.62-65: solo, al llenarse la barra, 8 s sin cambiar la velocidad |

- **Barra del salto y del vuelo**: sube derrapando a más de 8,4° y 60 km/h (7 s a 25°) y no baja. La del DeLorean y la
  vaina, también con 10 s de rebufo. La de BLOSTE-A usa las mismas leyes, 1,75 veces más rápidas (el rebufo, desde la 2.15.66).
- **Entradas**: el acelerón, los pedales; la caza y los vuelos, X; las barras, el derrape de la física (`t_derrape`,
  `desliz_grados`), la velocidad del velocímetro y el rebufo. Ninguna lee las rpm.
- **Estados internos**: `turbo_taxi` (`estado`, `paso`, `t_freno`, `gas_ant`, `disparos`, `chispa_t`), `eg.peso`,
  `ecto` (`fase`, `premio`), `bst` (`carga`, `v.fase`, `x_retiene`, `puede`), `ari` (`carga`, `t`), `vna` (`gas`,
  `flap`, `p`), `vsf` (`x`, `vol_act`, `ga`, `fr`).
- **Se ponen a cero al empezar la carrera**: `turbo_taxi_prepara` 4371, `boost_carrera` 15355 y `ariete_carrera` 14989.
- **Efectos y animaciones**: chispas traseras del acelerón (1,40 s); puerta, asiento, rayo, luces y sirena del Ecto-1;
  cabeceo y golpe de cámara del salto; ruedas plegadas del DeLorean; alerones, fuego y cabina colgante de la vaina;
  destello del ariete; barras en el HUD o en el borde del velocímetro.
- **Sonidos**: voces de KITT; `DLSFX.DAT` (DeLorean); `VSFX`, `VSILB` y `VDESP.DAT` (vaina); `BSFX` y `BARIE.DAT`
  (BLOSTE-A); rayo y sirena del Ecto-1.

## Causa

- `demo/main.c`, estado `CUENTA`: `coche_paso(&yo, 0, 0, 0, 1.0f / 60)`. El gas y el freno se leían del mando, pero no
  llegaban a la física hasta `CARRERA`.
- Pasar el gas sin más no vale: con más de 4500 rpm `embrague_auto` coge el embrague y el coche saldría antes de tiempo.
- El original (decompilación pública del PC, no ejecutada ni contrastada con el ELF de PS2) lee los pedales desde el "2"
  y retiene el coche hasta el GO. No da ninguna bonificación al soltarlo. El detalle, con direcciones, está en este
  mismo documento de la rama clásica.

## Cambio

- `comun/or2_fisica.h` y `.c`: `or2_entrada_t.espera` y `or2_coche_t.retenido`. Mientras está retenido, embrague
  suelto, sin integración y velocidad a cero.
- `demo/main.c`, `CUENTA`: gas y freno desde el cuadro `SALIDA_GAS_DESDE` (120) y `espera` hasta el GO. El volante sigue
  a cero. La demo automática no lee el mando.
- La retención empieza al tocar un pedal, no en el cuadro 120: así, sin tocarlo, la salida es la de la 2.15.62.
- Humo, marca y chirrido del patinaje (`SALIDA_HUMO`) solo en los 90 pasos tras el GO y solo si se salió con gas. El
  umbral del humo (`SALIDA_HUMO_MIN` 0,4) es **PROVISIONAL**.

Propio de RetroCars:

- **Acelerón**: hasta el GO recibe gas 0 y freno 0, como en la 2.15.62. Ni cuenta freno, ni se arma, ni dispara. No se ha
  tocado `comun/turbo_taxi.c`. Lo demás no corre en la cuenta y no ha hecho falta tocarlo.
- **Freno en la cuenta**: no cuenta como derrape (`derrape` y `t_derrape` a cero mientras está retenido), así que no
  carga barras.
- **Vaina**: sin ruedas, `salida_patina` da 0: ni humo, ni marcas, ni chirrido.
- **Motores de la vaina y de BLOSTE-A**: siguen las rpm mientras el coche está retenido y pasan a la velocidad en los
  90 pasos tras el GO. Al tocar un pedal en la cuenta, el motor empieza a sonar sobre la muestra de arranque, sin esperar a
  que acabe (cubría el "2"). Las muestras, sus topes de tono y las «sueltas» no cambian.
- **Fuego de la vaina**: sigue al gas en la cuenta, con el mismo filtro que en carrera. Es la única señal visual que
  tiene, porque su velocímetro no lleva cuentarrevoluciones. Los alerones no se mueven.

No cambian la presentación, las cámaras, las voces, la música, los tiempos, las posiciones ni el HUD.

## Pruebas

Flycast, etapa PALM, cambio automático salvo donde se dice. "Antes" es el mismo código con `-DSALIDA_GAS=0`: sin pisar
el gas da la 2.15.62. Los pedales de cada caso los pone el gancho de prueba, cuadro a cuadro.

### La salida

`tools/prueba/salida_gas.sh` y `salida_gas.py` (binario con `-DPRUEBA_JUGADOR -DPRUEBA_SALIDA_GAS=1
-DPRUEBA_COCHES_TODOS -DPRUEBA_FICHA=n`), con REINTENTAR entre casos. Firebird:

| Caso | rpm en el GO: antes / ahora | s a 100 km/h: antes / ahora | m a los 3 s: antes / ahora | Deslizamiento máx. | Agarre mín. |
|---|---|---|---|---|---|
| 01 sin gas | 1534 / 1534 | - / - | 0,00 / 0,00 | 0,00 | 1,00 |
| 02 al 25 % | 1534 / 8401 | - / - | 14,90 / 17,36 | 0,00 | 1,00 |
| 03 al 50 % | 1534 / 8783 | - / - | 23,19 / 29,63 | 0,00 | 1,00 |
| 04 al 75 % | 1534 / 8218 | 5,71 / 5,50 | 38,73 / 43,11 | 0,00 | 1,00 |
| 05 al 100 % desde el principio | 1534 / 8216 | 4,24 / 4,17 | 46,56 / 48,91 | 0,59 | 0,37 |
| 06 a fondo en el "3" | 1534 / 8216 | 4,24 / 4,17 | 46,56 / 48,91 | 0,59 | 0,37 |
| 07 a fondo en el "2" | 1534 / 8034 | 4,24 / 4,15 | 46,56 / 49,31 | 0,67 | 0,34 |
| 08 a fondo en el "1" | 1534 / 9064 | 4,24 / 4,20 | 46,56 / 47,93 | 0,60 | 0,36 |
| 09 a fondo en el GO | 1534 / 1997 | 4,24 / 4,22 | 46,56 / 47,10 | 0,65 | 0,36 |
| 10 a fondo 0,5 s tras el GO | 1534 / 1534 | 4,72 / 4,72 | 32,20 / 32,20 | 0,65 | 0,36 |
| 11 suelta 40 cuadros antes, pisa en el GO | 1534 / 2796 | 4,24 / 4,19 | 46,56 / 48,19 | 0,65 | 0,36 |
| 11b suelta 15 cuadros antes, pisa en el GO | 1534 / 5505 | 4,24 / 4,12 | 46,56 / 50,41 | 0,66 | 0,34 |
| 12 gas y freno hasta el GO | 1534 / 8785 | 4,24 / 4,15 | 46,56 / 49,37 | 0,59 | 0,36 |
| 13 manual, a fondo desde el "2" | 1536 / 9113 | 4,25 / 4,22 | 46,44 / 47,77 | 0,71 | 0,29 |
| 13b manual, a fondo en el GO | 1536 / 2020 | 4,25 / 4,24 | 46,44 / 47,02 | 0,68 | 0,30 |
| 13c manual, segunda antes y gas | 1536 / 9113 | 4,15 / 4,10 | 44,41 / 45,62 | 0,69 | 0,43 |
| 13d manual, segunda antes, gas en el GO | 1536 / 2020 | 4,15 / 4,12 | 44,41 / 45,40 | 0,75 | 0,44 |

"-": no llega a 100 km/h en los 7 s medidos. Deslizamiento y agarre: ruedas traseras, 90 pasos tras el GO, solo ahora.

Los seis coches: segundos hasta 100 km/h y metros a los 3 s.

| Coche | Antes, a fondo | Ahora: en el GO | a fondo desde el "2" | suelta 15 cuadros antes | gas y freno |
|---|---|---|---|---|---|
| Taxi | 4,05 s, 47,0 m | 4,04 s, 47,5 m | 3,97 s, 49,6 m | 3,94 s, 50,8 m | 3,99 s, 49,4 m |
| Firebird | 4,24 s, 46,6 m | 4,22 s, 47,1 m | 4,15 s, 49,3 m | 4,12 s, 50,4 m | 4,15 s, 49,4 m |
| Ecto-1 | 4,12 s, 45,9 m | 4,10 s, 46,5 m | 4,00 s, 49,2 m | 3,97 s, 50,4 m | 4,02 s, 48,6 m |
| DeLorean | 3,24 s, 59,4 m | 3,21 s, 60,7 m | 3,17 s, 61,6 m | 3,09 s, 65,1 m | 3,12 s, 64,1 m |
| Vaina | 3,24 s, 59,4 m | 3,21 s, 60,7 m | 3,17 s, 61,6 m | 3,09 s, 65,1 m | 3,12 s, 64,1 m |
| BLOSTE-A | 3,24 s, 59,4 m | 3,21 s, 60,7 m | 3,17 s, 61,6 m | 3,09 s, 65,1 m | 3,12 s, 64,1 m |

El DeLorean, la vaina y BLOSTE-A dan lo mismo porque comparten la columna de física.

- **Sin tocar los pedales antes del GO, la salida es idéntica a la de antes** en los seis coches: casos 01 y 10, iguales
  en todos los pasos leídos (654 a 660 de 660; la consola serie de Flycast pierde líneas).
- En la cuenta el coche se mueve como mucho 1,3 cm, igual que antes sin pisar nada. El velocímetro marca 0.
- La ventaja frente a pisar en el GO es pequeña: hasta 0,10 s soltando 15 cuadros antes en el taxi y el Firebird, y
  0,12-0,13 s en los demás.
- El gas justo en el cuadro del GO gana 0,01-0,03 s respecto a antes, porque ese cuadro ya lo lee.

### Los turbos

12 casos más por coche (líneas `ST`, tabla con `salida_turbos.py`): gas, freno, los dos, o gas, freno y X a golpes en la
cuenta; y después del GO, cada turbo. En los seis coches, en la cuenta: ningún disparo, freno acumulado 0, barras a 0, ni
vuelo, ni caza, ni ariete.

| Turbo | Antes: gas en el GO | Ahora: gas en el GO | Ahora: a fondo desde el "2" |
|---|---|---|---|
| Acelerón, taxi: subida y empuje / caída / espera (pasos), máxima | 360 / 240 / 61, 400,49 km/h | igual | igual |
| Acelerón, Firebird | 360 / 240 / 61, 400,49 km/h | igual | igual |
| Ecto-1: caza | 209 pasos | igual | 210 (el rayo, un paso más: el objetivo está a otra distancia) |
| Ecto-1: turbo | 359 / 240 / 61, 354,77 km/h | igual | 359 / 240 / 61, 354,74 km/h |
| Firebird: salto | 98 pasos | igual | igual |
| DeLorean: vuelo | 1198 pasos | igual | igual |
| Vaina: vuelo | 598 pasos | igual | igual |
| BLOSTE-A: MODO ARIETE | 480 pasos | igual | igual |

60 pasos son un segundo. "Igual" es igual en duración y en el paso en que empieza.

- **Freno, o gas y freno, toda la cuenta y gas en el GO**: no dispara el acelerón, igual que antes.
- **Freno que sigue pisado tras el GO**: dispara en el mismo paso que antes (306), 66 pasos después del GO. Se arma un
  paso antes, porque el cuadro del GO ya lee el freno.
- **Secuencia repetida en otra carrera de la misma partida** (caso T11): igual que la primera. Con REINTENTAR los estados
  vuelven a cero.
- **Barras**: derrapando desde el mismo paso, 30,4 % en el Firebird, 25,7 % en el DeLorean y la vaina y 45,3 % en
  BLOSTE-A, antes y ahora. Si se sale con gas anticipado el coche llega más deprisa, el derrape es otro y la barra también:
  30,2, 25,3 y 58,9 %. Ninguna empieza a cargar hasta el derrape.
- **La de BLOSTE-A es la más sensible** porque carga con el ángulo de la trasera, sin pedir el temporizador del derrape.
  Control con el código de antes (`SALIDA_GAS=0`) y el mismo derrape, pisando el gas entre 0 y 20 cuadros después del GO:
  de 42,9 a 58,3 %. La diferencia sale de la trayectoria, no de la cuenta.
- **Punta sin turbo**: la que calcula el juego no cambia. Medida con el piloto: 301,6 (taxi), 300,0 (Firebird) y
  292,2 km/h (los otros tres sin tráfico). El Ecto-1 corre con tráfico, que varía con la salida: 273,0 y 270,5.
- **Motor de la vaina y de BLOSTE-A**: la mezcla sube de 0 a 0,8 con el gas en la cuenta y baja a la de la velocidad en 1,5 s.
  Sin gas, 0 hasta el GO.
- Para los saltos, los vuelos y el ariete la prueba llena la barra a mano en el paso 600 y pulsa X. El tráfico se aparta,
  salvo con el Ecto-1, que lo necesita.

### Disco completo, con el binario de serie

`tools/prueba/salida_modos.sh`, por el menú y con el gatillo R pisado desde la carga. Con (*), una compilación anterior al
último retoque del sonido de la vaina y BLOSTE-A; el resto, con el binario final:

| Modo | Coches |
|---|---|
| OUTRUN | Firebird, vaina, BLOSTE-A (*) |
| COAST 2 COAST (1-1) | DeLorean (*), vaina, BLOSTE-A |
| OUTRUN2SP | Ecto-1, vaina (*) |

0 km/h hasta el GO, aguja arriba en los que llevan cuentarrevoluciones, humo al salir y nada de humo en la vaina. RAM libre
al arrancar 553K, `VOZ: VOCES.DAT, 35 muestras` y ningún "Out of memory". El humo que se ve en el "2" es el de la escena de
presentación, que ya estaba.

- Mando (`salida_mando.sh`, Firebird): gatillo R mantenido, 8500-8700 rpm a 0 km/h. Tras pausa y REINTENTAR, el botón A a
  golpes: 4100 y 8000 rpm.
- Demo automática (`-DPRUEBA_AUTO`) con el gatillo pisado: 1500 rpm toda la cuenta.
- PC (`tools/c/prueba_salida.c`): sin gas, los modelos 0-14 iguales a la física de la 2.15.62 (30 de 30, con los dos
  redondeos).
- `sella_credito.py --comprueba`: bien.

### Las 27 pruebas pedidas

| Pedida | Dónde |
|---|---|
| 01-14 | casos 01-13d; la automática, todos menos los 13 |
| 15 y 16 | REINTENTAR entre casos y desde el menú de pausa |
| 17 | los seis coches |
| 18, 20-23 | la tabla de los turbos |
| 19 | freno y gas antes, durante y después del GO |
| 24 | solo por los valores de la mezcla; no se ha escuchado |
| 25 | capturas de la salida; las animaciones de los turbos solo por sus estados y tiempos |
| 26 | la vaina |
| 27 | REINTENTAR con cada coche: estados y barras a cero |

## Rendimiento

Flycast (`-DDIAG_SALIDA`), media de los casos 05-07, antes / ahora:

| | Lógica por cuadro dibujado | Dibujo |
|---|---|---|
| Taxi, cuenta (120-239) | 2,32 / 2,34 ms | 14,75 / 14,73 ms |
| Taxi, patinaje (275-300) | 2,34 / 2,33 ms | 21,24 / 21,15 ms |
| BLOSTE-A, cuenta | 2,33 / 2,35 ms | 15,59 / 15,58 ms |
| BLOSTE-A, patinaje | 2,27 / 2,35 ms | 22,12 / 22,41 ms |

Binario de serie: 1440 bytes más de `.text` que la 2.15.62 y nada más de `.bss`. `.text` acaba en 0x8C0D1E64 y quedan
412 bytes hasta `.init` (0x8C0D2000). Sin memoria dinámica nueva.

## Sin verificar

- Equivalencia con el juego original: no hay mediciones suyas.
- Consola real: ni el tacto del gatillo ni los cuadros por segundo. Flycast solo da pulsaciones a fondo; el 25, 50 y 75 %
  los puso el gancho.
- Sonido: no se ha escuchado (Flycast sin audio).
- El taxi con el disco de serie: hay que comprarlo en el Salón, así que solo se ha probado con el binario de prueba.
- INFARTO y CONTRARRELOJ: usan el mismo código, no se han pasado.
- Umbral del humo de la salida: PROVISIONAL.
