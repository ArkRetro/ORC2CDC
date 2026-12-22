#!/usr/bin/env bash
# vaina_acelera.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.55, docs/VAINA.md) la aceleracion de un coche (COCHE_DER, por defecto 4,
# la vaina) en OUTRUN con un binario -DPRUEBA_VAINA -DPRUEBA_ACELERA (gas a fondo desde la salida, el volante al centro del carril
# y el trafico de delante aparcado): SEGUNDOS (por defecto 50) de lineas "VNC"; las mide tools/prueba/vaina_compara.py (punta,
# 0 a 100 y 0 a 200 km/h).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-92}; SAL=${3:-/dev/shm/prueba_vaina_acelera}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
foto a_00; espera 10; foto a_10; espera 20; foto a_30; espera $(( ${SEGUNDOS:-50} - 30 )); foto a_fin
