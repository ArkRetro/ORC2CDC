#!/usr/bin/env bash
# vaina_deriva.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.46, docs/VAINA.md) la deriva de la vaina al corregir el
# rumbo. Modo OUTRUN con la vaina (COCHE_DER, por defecto 4), gas siempre y maniobras de correccion: curva y
# contravolante (1 s a un lado y 0,5 s al otro, a cada lado), soltar tras 1,5 s de curva, eslalon (4 x 0,4 s), cambio
# de carril (0,3 s y 0,3 s, a cada lado), un derrape con freno y volante a cada lado y la camara. Con un binario
# -DPRUEBA_VAINA la consola serie lleva las lineas "VNF" (cada cuadro) que mide tools/prueba/vaina_deriva.py.
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-92}; SAL=${3:-/dev/shm/prueba_vaina_deriva}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
: > "$SAL/giros.txt"
apunta() { echo "$* $(grep -a -c . "$SAL/flycast.txt")" >> "$SAL/giros.txt"; }
pulsa() { xdotool keydown "$1"; sleep "$2"; xdotool keyup "$1"; }
foto d_00; xdotool keydown x; espera 6; foto d_cam
for l in Left Right; do
  o=$([ $l = Left ] && echo Right || echo Left)
  espera 3; apunta CONTRA $l; pulsa $l 1.0; foto d_cv_${l}a; pulsa $o 0.5; apunta SUELTA; espera 0.4; foto d_cv_${l}b
done
for l in Left Right; do espera 3; apunta CURVA $l; pulsa $l 1.5; apunta SUELTA; foto d_su_$l; done
espera 3; apunta ESLALON Left; for k in 1 2; do pulsa Left 0.4; pulsa Right 0.4; done; apunta SUELTA; foto d_esl
for l in Left Right; do
  o=$([ $l = Left ] && echo Right || echo Left)
  espera 3; apunta CARRIL $l; pulsa $l 0.3; pulsa $o 0.3; apunta SUELTA
done
for l in Left Right; do
  espera 3; apunta DERRAPE $l; xdotool keydown $l; sleep 0.1; xdotool keydown c; sleep 0.3; xdotool keyup c; sleep 0.4; foto d_der_${l}
  sleep 0.6; xdotool keyup $l; apunta SUELTA; espera 0.5; foto d_der_${l}b
done
espera 3; apunta TURBO; tecla s; espera 2; foto d_turbo; espera 3; foto d_turbo2
espera 3; xdotool keyup x
