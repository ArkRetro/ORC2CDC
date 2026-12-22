#!/usr/bin/env bash
# vaina_derrape.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.55, docs/VAINA.md) los derrapes de OutRun con el gas a fondo. Modo
# OUTRUN con la ficha COCHE_DER (por defecto 4, la vaina), gas siempre; a cada lado: toque de freno de 0,15 s con el volante y el
# volante 1 s mas (soltar), lo mismo con contravolante de 0,3 s al final, y un volante largo de 2 s; despues un volante a fondo de
# 1,5 s sin freno. Con un binario -DPRUEBA_VAINA -DPRUEBA_DERRAPE_TRAZA la consola serie lleva las lineas "VND" (cada cuadro) que
# mide tools/prueba/vaina_derrape_vnd.py. Capturas en cada derrape.
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-92}; SAL=${3:-/dev/shm/prueba_vaina_derrape}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
: > "$SAL/giros.txt"
apunta() { echo "$* $(grep -a -c . "$SAL/flycast.txt")" >> "$SAL/giros.txt"; }
foto r_00; xdotool keydown x; espera ${ESPERA0:-12}
i=1
for t in "Left 1.0 -" "Right 1.0 -" "Left 1.0 Right" "Right 1.0 Left" "Left 2.0 -" "Right 2.0 -"; do
  set -- $t; l=$1; dur=$2; contra=$3
  espera ${ENTRE:-4}; apunta DERRAPE $l; xdotool keydown $l; sleep 0.1; xdotool keydown c; sleep 0.15; xdotool keyup c
  sleep 0.4; foto $(printf 'r_%02da' $i); sleep "$(python3 -I -c "print($dur - 0.4)")"; xdotool keyup $l
  [ "$contra" != - ] && { xdotool keydown $contra; sleep 0.3; xdotool keyup $contra; }
  apunta SUELTA; sleep 0.5; foto $(printf 'r_%02db' $i); i=$((i + 1))
done
for l in Left Right; do espera 3; apunta FUERTE $l; xdotool keydown $l; sleep 1.5; xdotool keyup $l; apunta SUELTA; foto r_f_$l; done
espera 3; xdotool keyup x
