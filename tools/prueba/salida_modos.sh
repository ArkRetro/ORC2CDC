#!/usr/bin/env bash
# salida_modos.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.63, docs/START_BURNOUT.md) por el menu de verdad (menu.sh: MODO_JUEGO 1 OUTRUN,
# 0 COAST 2 COAST, COCHE_DER=n; MENU_SP=1 SP_COCHE=n OUTRUN2SP), con el disco de serie: el gatillo R pisado desde la carga y una captura
# cada 0,2 s (a_000..) hasta unos segundos despues del GO. GAS=0: sin tocarlo.
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-94}; SAL=${3:-/dev/shm/prueba_salida_modos}; MODO_JUEGO=${MODO_JUEGO:-1}; ESPERA_CARRERA=0
arranca; marca
. "$D/menu.sh"
[ "${GAS:-1}" = 1 ] && xdotool keydown v
grep -a -q 'SALIDA: escena' "$SAL/flycast.txt" || espera_log 'SALIDA: escena' 200
for i in $(seq -w 0 ${FOTOS:-060}); do foto a_$i; sleep 0.12; done
xdotool keyup v
log 'coche: ficha|RAM|VOZ: VOCES|SALIDA:|VSFX|BSFX|Out of|assert' 40
