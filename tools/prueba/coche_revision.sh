#!/usr/bin/env bash
# coche_revision.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.53) la revision de un coche de RetroCars (COCHE_DER = su
# tarjeta en ELEGIR COCHE: 0 Firebird, 1 DeLorean, 2 Ecto-1, 3 taxi, 4 vaina; MODO_JUEGO 1 OUTRUN, 0 COAST 2 COAST). La
# tarjeta (nv_6k), la salida (k_s0..k_s4), 20 s de gas con giros, un freno (k_00..k_06), X (turbo / salto / claxon,
# k_x), la vista Y dos veces (k_y1, k_y2: la de primera persona) y el registro (coche, musica, RAM, Out of memory). Con un
# binario -DPRUEBA_FIN=500 en OUTRUN hay un cambio de etapa en los primeros segundos.
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-97}; SAL=${3:-/dev/shm/prueba_coche}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-0}
arranca; marca
ESPERA_CARRERA=0; . "$D/menu.sh"
t=0; until grep -a -q 'SALIDA: escena' "$SAL/flycast.txt"; do espera 0.5; t=$((t + 1)); [ $t -lt 200 ] || break; done
for i in 0 1 2 3 4; do foto k_s$i; espera 1; done
xdotool keydown x
for i in 0 1 2 3 4 5 6; do
  l=$([ $((i % 2)) = 0 ] && echo Left || echo Right); xdotool keydown $l; sleep 0.6; xdotool keyup $l
  [ $i = 3 ] && { xdotool keydown c; sleep 0.5; xdotool keyup c; }
  espera 2; foto k_0$i
done
tecla s; espera 2; foto k_x; espera 3
tecla d; espera 2; foto k_y1; tecla d; espera 2; foto k_y2; tecla d; espera 1
xdotool keyup x
log 'coche: ficha|musica: MUS|RAMMAPA|VOZ: VOCES|etapa . liberada|VSFX|Out of|assert|ASSERT' 40
