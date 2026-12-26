#!/usr/bin/env bash
# vaina.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.45, docs/VAINA.md) modo OUTRUN con la vaina (COCHE_DER, por
# defecto 4: la quinta ficha), gas siempre y tandas de giro de duracion fija (0,3 / 1 / 2 / 3 s a cada lado), un
# derrape (freno + giro) a cada lado, un rato con el volante a fondo hacia un lado (fuera del asfalto) y el turbo (S = X
# del mando). Capturas antes, en medio y despues de cada giro; con un binario -DPRUEBA_VAINA la consola serie lleva las
# lineas "VNA" que mide tools/prueba/vaina_mide.py (salidas de la calzada, velocidad minima en curva, recuperacion,
# cabina y muros). VAINA_ANTES=1: lo mismo sobre otro disco (sin las lineas VNA; solo capturas).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-91}; SAL=${3:-/dev/shm/prueba_vaina}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
: > "$SAL/giros.txt"
apunta() { echo "$* $(grep -a -c . "$SAL/flycast.txt")" >> "$SAL/giros.txt"; }   # (la linea de la consola en ese momento)
foto v_00; xdotool keydown x; i=1
espera 6
for t in "Left 0.3" "Right 0.3" "Left 1.0" "Right 1.0" "Left 2.0" "Right 2.0" "Left 3.0" "Right 3.0"; do
  espera 3; foto $(printf 'v_%02da' $i); set -- $t; h=$(python3 -c "print($2/2)")
  apunta GIRO $1 $2; xdotool keydown "$1"; sleep $h; foto $(printf 'v_%02dm' $i); sleep $h; xdotool keyup "$1"; apunta SUELTA
  foto $(printf 'v_%02db' $i); i=$((i+1))
done
for l in Left Right; do
  espera 3; apunta DERRAPE $l; xdotool keydown $l; xdotool keydown c; sleep 0.15; xdotool keyup c; sleep 0.75; foto $(printf 'v_%02dd' $i)
  sleep 0.8; xdotool keyup $l; apunta SUELTA; i=$((i+1))
done
espera 3; apunta FUERA Left; xdotool keydown Left; sleep 5; foto v_fuera; xdotool keyup Left; apunta SUELTA; espera 4; foto v_vuelve
espera 2; apunta TURBO; tecla s; espera 3; foto v_turbo1; espera 6; foto v_turbo2
espera 4; foto v_fin; xdotool keyup x
