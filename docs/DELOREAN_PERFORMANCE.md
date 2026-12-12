# Coste del DeLorean

Medido sobre los ficheros con tools/audita_coche_ord7.py y tools/validate_delorean.py (bloque fijo = bytes - texturas
+ 4 x vértices, el mismo cálculo que el cargador de demo/main.c tras subir las texturas a la VRAM; el bloque es de
507904 bytes).

| Modelo | bytes | mallas (tiras) | vértices | triángulos con área | texturas | bloque fijo |
|---|---:|---:|---:|---:|---:|---:|
| DeLorean normal (menú, Salón) | 399904 | 1000 | 10329 | 7541 | 90112 | 351136 (69 %) |
| DeLorean ligero (carrera) | 337536 | 900 | 7972 | 5590 | 90112 | 279328 (55 %) |
| DeLorean ronda 6 normal / ligero | 339488 / 316704 | 988 / 925 | 7985 / 6993 | | 92288 / 94336 | |
| DeLorean ronda 5 normal / ligero | 407520 / 347712 | 1080 / 1000 | 10361 / 7999 | | 94336 / 96384 | 354656 / 283328 |
| 328 GTS normal / ligero (la ficha 10 de antes) | 578976 / 477728 | 1726 / 1761 | 13005 / 9318 | 8331 / 5545 | 156928 / 148224 | |
| F40 normal / ligero | 617632 / 538528 | 1727 / 1830 | 13331 / 10304 | 9877 / 6402 | 183424 (ligero) | |
| Firebird normal / ligero | 468672 / 404256 | 1083 / 932 | 10019 / 7964 | 7589 / 5489 | 135552 | |
| 512 BB (ficha 11) | sin cambios | | | | | |


Flycast (no emula el coste de relleno de la PVR): ver docs/DELOREAN_STATUS.md para la RAM libre (arranque, menú, carrera
y cambio de etapa), la VRAM libre con el coche cargado y el tiempo de dibujo en PALM frente al 328 GTS.

Ronda 5: DLSFX.DAT 104096 B en el AICA (fuera de la RAM principal). .text 876480 B (base 876512; sin el -Os de las
funciones de carga habria pasado a 878348 y costado un bloque de 8 KB). Turbinas: 2 quads y 2 aros de 7 puntos
aditivos; mascara de pilotos 64x16.
