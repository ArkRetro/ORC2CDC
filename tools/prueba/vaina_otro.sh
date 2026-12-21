#!/usr/bin/env bash
# vaina_otro.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.49) primero una carrera con otro coche (la primera ficha, el
# Firebird; MODO_JUEGO por defecto 1 OUTRUN), 10 s de gas, ABANDONAR, de vuelta al menu y la siguiente carrera con la
# vaina (4 a la derecha en ELEGIR COCHE): su salida cuadro a cuadro (b_000.., una cada 0,2 s, gas y freno a toques).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-95}; SAL=${3:-/dev/shm/prueba_vaina_otro}; MODO_JUEGO=${MODO_JUEGO:-1}
arranca; marca
ESPERA_CARRERA=8; . "$D/menu.sh"
xdotool keydown x; espera 10; xdotool keyup x
tecla Return; espera 2; tecla Down; espera 0.5; tecla Down; espera 0.5; tecla x; espera 2; tecla x; espera 8; marca
tecla Return; espera 6
j=0; der=0
until tail -n +$((MARCA + 1)) "$SAL/flycast.txt" | grep -a -q 'VRAM: zona del curso'; do
  if [ $der = 0 ] && tail -n +$((MARCA + 1)) "$SAL/flycast.txt" | grep -a -q 'COCHE12.DAT modelo'; then
    for k in 1 2 3 4; do tecla Right; espera 1; done; der=1; espera 3; foto o_coche
  fi
  tecla x; espera 6; j=$((j + 1)); [ $j -lt 16 ] || { echo "no llega a la segunda carrera" >&2; ERROR=1; break; }
done
t=0; until grep -a -q 'COCHE09L.DAT' "$SAL/flycast.txt"; do espera 0.5; t=$((t + 1)); [ $t -lt 400 ] || break; done   # la carga de la vaina
L=$(grep -a -n 'COCHE09L.DAT' "$SAL/flycast.txt" | tail -1 | cut -d: -f1); echo "TANDA b $L" > "$SAL/giros.txt"
t=0; until tail -n +$((L + 1)) "$SAL/flycast.txt" | grep -a -q 'SALIDA: escena'; do espera 0.2; t=$((t + 1)); [ $t -lt 600 ] || break; done
xdotool keydown x; ( for k in 1 2 3 4 5 6; do xdotool keydown c; sleep 0.2; xdotool keyup c; sleep 0.4; done ) &
for i in $(seq -w 0 49); do foto b_$i; sleep 0.2; done
xdotool keyup x
montage "$SAL"/b_[0-4]?.png -tile 10x5 -geometry 192x144+1+1 "$SAL/hoja_b.png" 2> /dev/null || true
log 'VSFX|coche: ficha|RAMMAPA|Out of' 20
