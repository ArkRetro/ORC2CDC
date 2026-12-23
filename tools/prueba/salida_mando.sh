#!/usr/bin/env bash
# salida_mando.sh <disc.gdi> [pantalla] [salida/]: el gas en la cuenta atras con el mando de verdad (GDI con
# -DPRUEBA_JUGADOR; -DPRUEBA_FISICA da las rpm cada segundo): 1) gatillo R pisado desde la pantalla de carga, fotos
# hasta unos 2 s despues del GO (a_00..); 2) pausa, REINTENTAR y el boton A a golpes en la cuenta y tras el GO (b_00..).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"
GDI=${1:-}; PANTALLA=${2:-91}; SAL=${3:-/dev/shm/prueba_salida_mando}
arranca ${FLYCAST_OPC:-}; marca
fotos() { local i; for i in $(seq -w 0 $2); do foto $1_$i; sleep 0.12; done; }
espera_log 'SALIDA: escena' 900
xdotool keydown v; fotos a 32; xdotool keyup v
tecla Return; espera 2; foto pausa
tecla Down; espera 0.5; tecla x; espera 2; marca; tecla x
espera_log 'SALIDA: escena' 200
( sleep 3.2; for i in 1 2 3 4; do xdotool keydown x; sleep 0.25; xdotool keyup x; sleep 0.25; done ) & GOLPES=$!
fotos b 34; wait $GOLPES
log 'SALIDA:|FISICA:' 60
