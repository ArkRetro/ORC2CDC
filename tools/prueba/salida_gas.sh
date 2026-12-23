#!/usr/bin/env bash
# salida_gas.sh <disc.gdi> [pantalla] [salida/]: el gas en la cuenta atras (docs/START_BURNOUT.md). GDI con
# -DPRUEBA_JUGADOR -DPRUEBA_SALIDA_GAS (y -DPRUEBA_FICHA=n; con -DSALIDA_GAS=0, la referencia): la demo corre sola los
# casos de la tabla SG de demo/main.c (gas, freno y cambio por cuadros de la escena), reintenta entre uno y otro y
# vuelca la traza de cada paso (lineas SG). La tabla la hace tools/prueba/salida_gas.py. MAX=segundos (900); FOTOS=n: una captura
# cada segundo, n en total, desde la primera salida.
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"
GDI=${1:-}; PANTALLA=${2:-91}; SAL=${3:-/dev/shm/prueba_salida_gas}
arranca ${FLYCAST_OPC:-}; marca
espera_log 'SALIDA: arbol' 900
for i in $(seq 1 ${FOTOS:-0}); do foto sg_$(printf %03d $i); espera 1; done
espera_log '^STFIN|^ST 11 155[0-9] ' ${MAX:-1800}
grep -a -E '^(SG|SGCASO|ST|STCASO) ' "$SAL/flycast.txt" > "$SAL/traza.txt"
log 'SGCASO' 40
