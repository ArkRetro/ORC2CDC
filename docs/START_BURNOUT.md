# Acelerar antes del GO (Rev 3.9.22, clásica)

El jugador puede pisar el gas durante la cuenta atrás: el motor sube de vueltas, se oye y se ve en el
cuentarrevoluciones, el coche no se mueve hasta el GO y sale con las vueltas que lleve. `-DSALIDA_GAS=0` vuelve al
comportamiento de la 3.9.21.

## Causa

- `demo/main.c`, estado `CUENTA`: `coche_paso(&yo, 0, 0, 0, 1.0f / 60)`. El gas y el freno se leían del mando, pero no
  llegaban a la física hasta `CARRERA`. No había ninguna otra anulación: el sonido (`sfx_motor`) y el
  cuentarrevoluciones ya leían las rpm de la física durante la cuenta.
- Pasar el gas sin más no vale. `embrague_auto` suelta el embrague con el coche parado solo por debajo de 4500 rpm;
  por encima lo coge y el coche saldría antes de tiempo.

## Qué hace el original

Sacado del código, no de mediciones: decompilación pública del PC (`outrun2-decomp`, commit 260995b). No se ha ejecutado
el juego original ni se ha contrastado esto con el ELF de PS2.

| Cuadro de la escena | Modo | Pedales | Coche |
|---|---|---|---|
| 0-119 (presentación y "3") | START (0xF) | a cero (`OperationInput` 49FAD0) | quieto |
| 120-239 ("2" y "1") | GAME (0x10), 8367BC de 180 a 61 | se leen | retenido: `CommonPlCar` 4A8100 pone `+4 & 8` y `work+0 = 0` |
| 240 (GO) en adelante | GAME, 8367BC <= 60 | se leen | libre |

Con la retención puesta:

- `auto_clutch_control` deja el embrague a 0, borra el cambio a medias y pone el estado 1;
- `ActionForce2` (517410) no integra el cuerpo;
- `CopyCarWork` (4A1140) pone la velocidad a cero;
- el motor, el limitador y las marchas siguen con su cálculo normal.

Al soltarla no hay ninguna bonificación: actúan el embrague y los neumáticos de siempre.

## Cambio

- `comun/or2_fisica.h`: `or2_entrada_t.espera` y `or2_coche_t.retenido`.
- `comun/or2_fisica.c`: tres puntos. `embrague_auto` (embrague suelto si `retenido`), el cálculo de `retenido` tras las
  ruedas y la integración final (se salta y deja la velocidad a cero).
- `demo/main.c`: en `CUENTA` se pasan el gas y el freno desde el cuadro `SALIDA_GAS_DESDE` (120) y `espera` hasta el
  GO. El volante sigue a cero. La demo automática no lee el mando.
- **Diferencia a propósito con el original**: la retención empieza al tocar un pedal, no en el cuadro 120. Sin tocarlo,
  la física de la demo oscila unos milímetros con el coche parado, y retenerla cambiaría la salida de la 3.9.21.
- Humo, marca y chirrido del patinaje (`SALIDA_HUMO`, 0 los quita): las ruedas traseras ya patinaban en la salida,
  pero la demo solo pinta humo cuando derrapa. Ahora también con el patinaje longitudinal, solo en los 90 pasos tras el
  GO y solo si se salió con el gas pisado. La fórmula es la de 41D180 / 4260E0. El umbral del humo
  (`SALIDA_HUMO_MIN` 0,4) es **PROVISIONAL**: el valor de 74FF5C está en el ejecutable, que no tenemos.

No cambian la presentación, las cámaras, las voces, la música, los tiempos ni las posiciones. Sin memoria dinámica.

## Comportamiento

- Gas mantenido desde el "3" o antes: el motor responde al llegar el "2" (cuadro 120), como en el código original. Con
  `-DSALIDA_GAS_DESDE=0` respondería desde el principio de la escena; esa variante no se ha probado.
- A fondo, las rpm rebotan en el limitador (8000-9360).
- Al soltar, las vueltas caen con la fricción del motor, sin saltos.
- Gas y freno a la vez: el motor sube igual y el coche sigue quieto.
- Manual: se puede poner segunda antes del GO (ya se podía). A los 3 s va por detrás de la primera.

## Pruebas

Flycast, 17 casos seguidos en la misma partida, con REINTENTAR entre uno y otro (`tools/prueba/salida_gas.sh`, binario con
`-DPRUEBA_JUGADOR -DPRUEBA_SALIDA_GAS`). Etapa PALM, modelo 11. Los datos son los del **disco de RetroCars**, porque aquí
no están los de la clásica; la tabla de física (`PARAM.DAT`) es la que lee la clásica. "Antes" es la física de la 3.9.21
con el mismo gancho de prueba. Metros desde el GO.

| Caso | rpm en el GO: antes / ahora | s a 100 km/h: antes / ahora | m a los 3 s: antes / ahora | Deslizamiento máx. | Agarre mín. |
|---|---|---|---|---|---|
| 01 sin gas | 1534 / 1534 | - / - | 0,01 / 0,01 | 0,00 | 1,00 |
| 02 al 25 % | 1534 / 8235 | - / - | 16,54 / 19,58 | 0,00 | 1,00 |
| 03 al 50 % | 1534 / 8310 | - / - | 25,74 / 34,85 | 0,00 | 1,00 |
| 04 al 75 % | 1534 / 8784 | 4,87 / 4,52 | 45,01 / 52,33 | 0,00 | 1,00 |
| 05 al 100 % desde el principio | 1534 / 9177 | 3,24 / 3,19 | 59,36 / 61,00 | 0,39 | 0,52 |
| 06 a fondo en el "3" | 1534 / 9177 | 3,24 / 3,19 | 59,36 / 61,00 | 0,39 | 0,52 |
| 07 a fondo en el "2" | 1534 / 9041 | 3,24 / 3,17 | 59,36 / 61,58 | 0,41 | 0,48 |
| 08 a fondo en el "1" | 1534 / 9047 | 3,24 / 3,17 | 59,36 / 61,58 | 0,41 | 0,48 |
| 09 a fondo en el GO | 1534 / 1979 | 3,24 / 3,21 | 59,36 / 60,73 | 0,45 | 0,50 |
| 10 a fondo 0,5 s tras el GO | 1534 / 1534 | 3,70 / 3,70 | 41,54 / 41,54 | 0,45 | 0,50 |
| 11 suelta 40 cuadros antes, pisa en el GO | 1534 / 2753 | 3,24 / 3,17 | 59,36 / 62,13 | 0,45 | 0,50 |
| 11b suelta 15 cuadros antes, pisa en el GO | 1534 / 5337 | 3,24 / 3,09 | 59,36 / 65,06 | 0,49 | 0,43 |
| 12 gas y freno hasta el GO | 1534 / 8301 | 3,24 / 3,12 | 59,36 / 64,08 | 0,38 | 0,49 |
| 13 manual, a fondo desde el "2" | 1536 / 7928 | 3,22 / 3,14 | 60,06 / 63,44 | 0,54 | 0,36 |
| 13b manual, a fondo en el GO | 1536 / 2001 | 3,22 / 3,21 | 60,06 / 60,75 | 0,52 | 0,39 |
| 13c manual, segunda antes y gas | 1536 / 7928 | 3,62 / 3,55 | 52,97 / 55,56 | 0,61 | 0,48 |
| 13d manual, segunda antes, gas en el GO | 1536 / 2001 | 3,62 / 3,60 | 52,97 / 53,61 | 0,69 | 0,49 |

"-": no llega a 100 km/h en los 7 s medidos. Deslizamiento y agarre: ruedas traseras, 90 pasos tras el GO, solo ahora.

- **Sin tocar el gas antes del GO la salida es idéntica a la 3.9.21**: casos 01 y 10, iguales en todos los pasos leídos
  (rpm, marcha, embrague, velocidad, posición, ruedas y agarre). En el 01 se leyeron 657 de 660 pasos (la consola serie
  de Flycast pierde líneas) y en el 10 los 660. En PC, 30 modelos iguales byte a byte.
- **Retención**: 0,0061-0,0126 m en los 240 cuadros de la cuenta; antes, 0,0126 m sin gas. Es la oscilación de siempre
  con el coche parado.
- Repetir un caso da el mismo resultado (05 / 05b, 09 / 09b): a esa distancia no hay tráfico que lo cambie.
- **Gas justo en el cuadro del GO** (09): 0,03 s mejor que antes, porque ese cuadro ya lee el gas.

### ¿Ventaja o penalización?

Ventaja pequeña. Con el modelo 11, frente a pisar en el GO:

- a fondo todo el rato: 0,02-0,04 s menos hasta 100 km/h y 0,3-0,9 m más a los 3 s;
- soltar 15 cuadros antes del GO y volver a pisar: 0,12 s y 4,3 m. Es la mejor salida probada;
- segunda marcha antes del GO: 0,39-0,41 s peor hasta 100 km/h que en primera.

Con el modelo 0, también en Flycast: 0,02-0,07 s a fondo y 0,10 s soltando 15 cuadros antes. Con él, la segunda antes del
GO llega antes a 100 km/h (0,12 s), pero a los 3 s va 2 m por detrás.

En el banco de PC (`tools/c/prueba_salida.c`), los modelos 0-14 dan lo mismo: 0,02-0,07 s a fondo y 0,10-0,13 s soltando.

### Otras comprobaciones

- Mando (`tools/prueba/salida_mando.sh`, teclado de Flycast): gatillo R pisado desde la carga, 0 km/h y unas 8900 rpm en
  la cuenta, y humo al salir. Tras pausa y REINTENTAR, el botón A a golpes también sube el motor.
- Demo automática (`-DPRUEBA_AUTO`) con el gatillo pisado: 1500 rpm toda la cuenta, no lo lee.
- Durante la cuenta la pausa sigue sin abrirse, como antes.
- `sella_credito.py --comprueba`: bien. `.text` acaba en 0x8C0D28A4 y `.init` empieza en 0x8C0D4000. Pruebas de
  `tools/pruebas`: 38 bien y 4 saltadas. Sin "Out of memory" en ninguna pasada.

### Las 17 pruebas pedidas

01-05, 11 y 12: casos 01-05, 11 / 11b y 12. 06-10: casos 06-10. 13 y 14: casos 13-13d y 05. 15 y 16: REINTENTAR entre
casos y desde el menú de pausa. 17: modelos 11 y 0 en Flycast y 0-14 en el banco de PC.

## Rendimiento

Flycast, media de los casos 05-07 (`-DDIAG_SALIDA`), antes / ahora:

| | Lógica por cuadro dibujado | Dibujo |
|---|---|---|
| Cuenta (120-239) | 2,32 / 2,33 ms | 16,42 / 16,41 ms |
| Patinaje (275-300) | 2,37 / 2,42 ms | 23,39 / 23,47 ms |

- 1,50-1,56 pasos por cuadro dibujado en los dos.
- El humo de la salida cubre como mucho 1,5 pantallas, por debajo del tope de 2 que ya había. Su coste en la PowerVR real
  no está medido.
- Binario de serie: 896 bytes más de `.text` y 32 de `.bss`; las secciones empiezan en las mismas direcciones.

## Sin verificar

- Equivalencia con el juego original: no hay mediciones suyas. La lógica sale de leer la decompilación del PC.
- Consola real: ni el tacto del gatillo analógico ni los cuadros por segundo. Flycast solo da pulsaciones a fondo; los
  valores del 25, 50 y 75 % los puso el gancho de prueba.
- Sonido: no se ha escuchado (Flycast sin audio). El motor suena por la misma llamada y con las mismas rpm que en carrera.
- Coches y disco de la clásica: sin sus datos, no se ha podido probar con ellos ni montar su disco.
- Umbral del humo de la salida (ver arriba).
- El instante exacto en que GAME empieza a leer los pedales puede variar un cuadro (120 o 121).

## Cómo portarlo a rev-1.0

1. `comun/or2_fisica.h` y `.c`: los dos campos y los tres puntos de `retenido`. Si RetroCars modifica `embrague_auto` o
   la integración final, la retención va antes de sus cambios y su código no se toca.
2. `demo/main.c`: buscar `SALIDA_GAS` y `sal_patina`. Son el bloque de defines, `e.espera` en `coche_paso`, la línea de
   `fis.retenido` tras `c->derrape`, `salida_patina` con sus tres usos (humo, marcas y `sfx_derrape`), el bloque de
   `CUENTA` y el descuento de `sal_patina` en `CARRERA`.
3. Turbos: revisar todo lo que mire el gas, el freno o `fis.pedal_*` **dentro** de `coche_paso` o de la física. Desde
   ahora reciben valores en `CUENTA`. Si alguno acumula pulsaciones o tiempo, debe ignorarlas con `fis.retenido` o
   `sal_espera`. Los que lean el mando en `CARRERA` no notan el cambio.
4. Turbos que cambian la velocidad por su cuenta: con `retenido` la velocidad se pone a cero al final del paso.
5. Vehículos sin ruedas (la vaina): `salida_patina` debe devolver 0 para ellos.
6. Sonidos de motor propios: comprobar que siguen las rpm en `CUENTA`.
7. Repetir `salida_gas.sh` con y sin `-DSALIDA_GAS=0` y comparar con `salida_gas.py`: los casos 01 y 10 deben salir
   iguales.
