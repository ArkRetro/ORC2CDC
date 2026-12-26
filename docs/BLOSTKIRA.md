# BlostKira Bike (RetroCars, Rev 2.15.80)

El octavo vehiculo de RetroCars, la moto creada por el usuario (sus paquetes R1, sin piloto; R2, sin casco; R3, con casco). Uso personal,
experimental y no comercial. Los modelos, la cancion y las imagenes no van en el repositorio, solo las herramientas. Ficha 8, modelo 2 y
hueco 7 de OUTRUN2SP (con ella estan los ocho). Fisica del DeLorean.

Las marcas de terceros de los adhesivos del paquete no se usan: `conv_moto.atlas` dibuja otros propios (BLOSTKIRA, ARKRETRO, BLOSTE, RETRO...).

## Datos
- `tools/conv_moto.py <R3/Fuente> <R2/Fuente> <salida>`: COCHE08.DAT, desde el generador del propio autor (no se copia nada de el aqui).
  12 700 vertices: el fichero sin texeles y 4 bytes por vertice tienen que caber en COCHE_RAM (496 KB). `reteje` vuelve a tejer las tiras con
  triangulos de varios colores (el sombreado es plano: manda el ultimo vertice).
- `tools/moto_sonido.py <salida>`: KSFX.DAT y KTURB.DAT, sintetizados.
- `retrocars.py --blostkira` y `sp_tarjetas.py --blostkira` (desde la ISO) o `--anade-moto` (en un disco ya hecho).

## En el juego (demo/main.c, `moto_*`)
- **Con casco y sin el**: los dos "colores" de la ficha (Y en ELEGIR COCHE). En el Salon, sin piloto
  (pagina COCHES, ya comprada: `retrocars_graf.salon_moto` usa el registro 12, de un Ferrari que no se ve). No se dibujan el conductor ni la
  copiloto del juego; a ella se la sigue oyendo.
- **Cel shading** (bloque CEL1): cada cara lleva su color y la clase de su normal; cada cuadro se elige un tono de tres por clase. El trazo
  negro es un casco invertido (textura con 0x4000, descarte de caras).
- **Curvas**: se tumba con la fuerza de lado, 30 grados en una curva normal y hasta 45. El derrape del juego se dibuja como derrapada de
  moto: medio cruce y contravolante. La conduccion no cambia.
- **El mismo modelo en carrera y en la meta**: `coche_sin_cerca` no le quita los detalles pequenos (1 422 vertices de 12 722).
- **Turbo**: la barra solo se carga derrapando; llena, X da 10 s de turbo semiguiado (el de los demas coches, hasta 400 km/h de velocimetro)
  con las ruedas en azul neon.
- **Turbo, los rayos** (2.15.80): cuatro cintas en zigzag por rueda, turquesa con el nucleo casi blanco (`moto_rayo`).
- **Arriba y abajo** (2.15.80; cruceta o palanca, salvo que la disposicion de mandos ya las use): arriba, el piloto se agacha (`MOTO_AG_*`) y
  la moto acelera un 10% mas; abajo, en recta, con gas y sin freno, un caballito corto (`moto.ccab`).
- **La pierna fuera** (2.15.80): derrapando de `MOTO_PIE_D0` a `MOTO_PIE_D1` grados, la del lado de la curva, con la rodilla doblada y la bota
  plana a ras del asfalto (`pose_pierna`; va detras de los pesos en CEL1; un COCHE08.DAT de la 2.15.79 vale, sin ella).
- **Sombra** (2.15.80): 12 trozos del modelo y las dos ruedas, llevados por el sol a la calzada (`moto_som`, `moto_sombra_dibuja`), en prismas
  cerrados como los de la vaina. Sigue la tumbada, el caballito y la pierna. La de contacto (pieza 12), estrecha y difuminada.
- **Motor** (2.15.80): las capas arrancaban con volumen 0 y `sfx_muestra_bucle_en` no las ponia: solo se oia el ralenti. Van con las
  revoluciones y las marchas, y sus bucles estan 6 dB mas altos (`moto_sonido.FUERTE`).
- **Noche**: el haz sale de un solo punto, el faro.
- **25 cuadros por segundo** (`MOTO_FPS`): tumbada, giro, direccion, ruedas y piloto cambian 25 veces por segundo aunque el juego vaya a mas.
  Su sitio en la carretera, la camara y el humo, a los del juego.

## Entrada en meta
Solo con la moto (`moto_meta_paso`, `moto_meta_camara`); tiempos, musica y rotulos son los del guion del original. (Rev 2.15.81) El recorrido, el
giro y la camara tambien: cruza la pancarta vista desde atras (GOAL, del derecho), rebasa la camara, que se queda en la calzada mirando hacia
delante, y derrapa hacia el fondo hasta quedar de cara a ella, con la cabeza del piloto siguiendo a la camara (`mv.cy`, `mv.cx`). El giro del
guion va por `MOTO_META_GIRO` y la mirada de la camara, a la altura de la moto. La pose es la del render del autor (su paquete Kaneda_Meta_R1): `conv_moto.py` usa los
giros del torso y de la cabeza y las articulaciones de su `pose.py` tal cual, y se los pone al piloto de carrera (`esqueleto`, `pose_meta`,
`cabeza_meta`), que pasa de una pose a la otra sin cambiar de modelo. La moto, 26 grados hacia el lado de la bota.
`TUMBA_META`, `POSE_MAX` y `cabeza_meta` tienen que coincidir con demo/main.c (test_moto_pose_meta). Humo de las dos ruedas y del pie, brillo
y chispas naranjas en la bota, foco blanco azulado, resplandor rojo del piloto trasero y arcos verdes en la rueda de delante.

## Cancion
KANEDABLOST, del usuario, con su tarjeta: la octava de la seccion RETROCARS (`menu_tema.py --sitio 20`, tema 36, MUS84 a 24 kHz / MUS85,
marca 'RC36'). No queda campo libre en MUSICA1 para otra marca, y el selector queda a menos de 1 KB de su limite de VRAM.

## Espacio
Un disco con todas las canciones se pasa unos 4 MB. `outrun_taxi.graba`, solo si no cabe y en este orden: `musica_frec.silencios` (trozos
enteros de silencio al final de las canciones del juego) y `musica_frec.remaster` (SPLASH WAVE REMASTER, de 44,1 a 29,4 kHz, como las
demas anadidas). Quedan ~0,4 MB.

Probado en Flycast; en consola real no se ha medido nada.
