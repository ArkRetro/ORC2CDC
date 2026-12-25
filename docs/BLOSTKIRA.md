# BlostKira Bike (RetroCars, Rev 2.15.79)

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
- **Con casco y sin el**: los dos "colores" de la ficha (Y en ELEGIR COCHE). En el Salon, sin piloto. No se dibujan el conductor ni la
  copiloto del juego; a ella se la sigue oyendo.
- **Cel shading** (bloque CEL1): cada cara lleva su color y la clase de su normal; cada cuadro se elige un tono de tres por clase. El trazo
  negro es un casco invertido (textura con 0x4000, descarte de caras).
- **Curvas**: se tumba con la fuerza de lado, 30 grados en una curva normal y hasta 45. El derrape del juego se dibuja como derrapada de
  moto: medio cruce y contravolante. La conduccion no cambia.
- **Turbo**: la barra solo se carga derrapando; llena, X da 10 s de turbo semiguiado (el de los demas coches, hasta 400 km/h de velocimetro)
  con las ruedas en azul neon.
- **Noche**: el haz sale de un solo punto, el faro.
- **25 cuadros por segundo** (`MOTO_FPS`): tumbada, giro, direccion, ruedas y piloto cambian 25 veces por segundo aunque el juego vaya a mas.
  Su sitio en la carretera, la camara y el humo, a los del juego.

## Entrada en meta
Solo con la moto (`moto_meta_paso`, `moto_meta_camara`); tiempos, musica y rotulos son los del guion del original. Cruza la pancarta, se
atraviesa y derrapa hacia la camara hasta pararse. La pose (`conv_moto.esqueleto`, `pose_meta`) sale de un esqueleto: torso echado hacia
delante y hacia fuera, cada mano en su puno, cabeza delante del hombro mirando a la camara y la pierna izquierda abierta, con la bota en el
suelo. `TUMBA_META` tiene que ser igual que `MOTO_META_TUMBA`, o la bota no toca el suelo. Humo de las dos ruedas y del pie, chispas de la
bota, foco blanco azulado, resplandor del piloto trasero y arcos verdes en la rueda de delante.

## Cancion
KANEDABLOST, del usuario, con su tarjeta: la octava de la seccion RETROCARS (`menu_tema.py --sitio 20`, tema 36, MUS84 a 24 kHz / MUS85,
marca 'RC36'). No queda campo libre en MUSICA1 para otra marca, y el selector queda a menos de 1 KB de su limite de VRAM.

## Espacio
Un disco con todas las canciones se pasa unos 4 MB. `outrun_taxi.graba`, solo si no cabe y en este orden: `musica_frec.silencios` (trozos
enteros de silencio al final de las canciones del juego) y `musica_frec.remaster` (SPLASH WAVE REMASTER, de 44,1 a 29,4 kHz, como las
demas anadidas). Quedan ~0,4 MB.

Probado en Flycast; en consola real no se ha medido nada.
