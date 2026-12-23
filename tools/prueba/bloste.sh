#!/usr/bin/env bash
# bloste.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.62, docs/BLOSTE-A.md) BLOSTE-A (COCHE_DER=5) por el menu real y una captura cada
# CADA s (1) durante DURA s (60) de carrera (b_000..). GAS=1 (por defecto) con el acelerador pisado; DERRAPA=1: derrapes seguidos a un
# lado y a otro (toque de freno con el volante) para llenar la barra de verdad; VISTA=n: Y n veces al empezar. Con -DPRUEBA_ARIETE=<s> (la
# barra se llena sola en esos s; 0: solo las trazas ARV) y -DPRUEBA_ARIETE_BUSCA (el volante va a por el trafico) -DDIAG_CHOQUE se ven los
# (Rev 2.15.66) CLAXON=s y LADO=s: el boton del MODO ARIETE y el volante a los lados desde ese segundo
# choques: DIAGCHOQUE (velocidad antes -> despues) fuera del modo y ARIETE / ARV dentro. MODO_JUEGO 1 OUTRUN, 0 COAST 2 COAST.
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-93}; SAL=${3:-/dev/shm/prueba_bloste}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-5}
arranca; marca
. "$D/menu.sh"
for _ in $(seq 1 ${VISTA:-0}); do tecla d; espera 1; done
[ "${GAS:-1}" = 1 ] && xdotool keydown x
if [ "${DERRAPA:-0}" = 1 ]; then
  ( sleep 6; for _ in $(seq 1 30); do for l in Left Right; do
      xdotool keydown $l; sleep 0.1; xdotool keydown c; sleep 0.15; xdotool keyup c; sleep 1.2; xdotool keyup $l; done; done ) & DER=$!
fi
[ -n "${CLAXON:-}" ] && { ( sleep "$CLAXON"; for _ in $(seq 1 40); do tecla s; sleep 4; done ) & CLA=$!; }   # (Rev 2.15.66) CLAXON=s: X cada 4 s desde el segundo s
[ -n "${LADO:-}" ] && { ( sleep "$LADO"; for _ in $(seq 1 12); do for l in Left Right; do xdotool keydown $l; sleep 0.9; xdotool keyup $l; sleep 0.6; done; done ) & LAD=$!; }   # LADO=s: volante a un lado y a otro desde el segundo s
t0=$(date +%s%N); n=0
while [ $(( ($(date +%s%N) - t0) / 1000000000 )) -lt ${DURA:-60} ]; do foto $(printf 'b_%03d' $n); n=$((n + 1)); espera ${CADA:-1}; done
[ -n "${DER:-}" ] && kill $DER 2> /dev/null
[ -n "${CLA:-}" ] && kill $CLA 2> /dev/null; [ -n "${LAD:-}" ] && kill $LAD 2> /dev/null
xdotool keyup x
log 'coche: ficha|RAMMAPA|VOZ: VOCES|BSFX|BARIE|ARIETE|Out of|assert|ASSERT' 60
