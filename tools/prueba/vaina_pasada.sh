#!/usr/bin/env bash
# vaina_pasada.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.48, docs/VAINA.md) una pasada de errores con la vaina
# (COCHE_DER, por defecto 4; MODO_JUEGO, por defecto 0: COAST 2 COAST 1-1): GAS_S s de gas (por defecto 70) con giros de
# 1 s a cada lado cada 6 s y capturas cada 5 s (p_00..), pausa (p_pausa), ABANDONAR, de vuelta al menu y la siguiente
# carrera con OTRO coche (4 a la izquierda en ELEGIR COCHE: el Firebird) y 12 s de gas (o_00..o_03): sin restos de la
# vaina (ni rayo, ni cables, ni VSFX, ni la camara, ni los frenos). La consola serie: RAM, VRAM, AICA (-DPRUEBA_VAINA).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-95}; SAL=${3:-/dev/shm/prueba_vaina_pasada}; MODO_JUEGO=${MODO_JUEGO:-0}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
: > "$SAL/giros.txt"
xdotool keydown x; t=0; i=0
while [ $t -lt ${GAS_S:-70} ]; do
  foto $(printf 'p_%02d' $i); i=$((i + 1))
  l=$([ $((i % 2)) = 0 ] && echo Left || echo Right); xdotool keydown $l; sleep 1; xdotool keyup $l; espera 4; t=$((t + 5))
done
xdotool keyup x; echo "OTRO $(grep -a -c . "$SAL/flycast.txt")" >> "$SAL/giros.txt"
tecla Return; espera 2; foto p_pausa
tecla Down; espera 0.5; tecla Down; espera 0.5; tecla x; espera 2; tecla x; espera 8; marca
tecla Return; espera 6
j=0; izq=0
until tail -n +$((MARCA + 1)) "$SAL/flycast.txt" | grep -a -q 'VRAM: zona del curso'; do
  if [ $izq = 0 ] && tail -n +$((MARCA + 1)) "$SAL/flycast.txt" | grep -a -q 'COCHE09.DAT modelo'; then
    for k in 1 2 3 4; do tecla Left; espera 1; done; izq=1; espera 3; foto o_coche
  fi
  tecla x; espera 6; j=$((j + 1)); [ $j -lt 16 ] || { echo "no llega a la segunda carrera" >&2; ERROR=1; break; }
done
espera 12; xdotool keydown x
for k in 0 1 2 3; do espera 3; foto o_0$k; done
xdotool keyup x
log 'RAMMAPA|VRAM: zona|VSFX|coche: ficha|No se pud|Out of' 30
