#!/usr/bin/env bash
# vaina_claxon.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.60, docs/VAINA.md) el silbido del claxon de la vaina en cada X: en el
# suelo, al despegar y en vuelo. Modo MODO_JUEGO (1 OUTRUN, 0 COAST 2 COAST) con la vaina; X (tecla s) cada 2 s durante SEGUNDOS
# (40). Con un binario -DPRUEBA_VAINA -DPRUEBA_BOOST=1 -DPRUEBA_BOOST_T=5 (la barra se llena en 5 s y X despega) la consola serie
# lleva "VSILB: silbido k canal c (suelo|despegue|vuelo, OUTRUN|C2C)" y, si una X no suena, "VSILB: X sin silbido". Al final,
# ERROR si hay alguna X sin silbido o menos silbidos que pulsaciones en carrera (menos 1: la primera puede caer en la cuenta).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-96}; SAL=${3:-/dev/shm/prueba_vaina_claxon}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
xdotool keydown x; espera 4
n=0; for i in $(seq 1 $(( ${SEGUNDOS:-40} / 2 ))); do tecla s; n=$((n + 1)); espera 1.7; done
xdotool keyup x
s=$(grep -a -c 'VSILB: silbido' "$SAL/flycast.txt"); m=$(grep -a -c 'VSILB: X sin silbido' "$SAL/flycast.txt")
echo "CLAXON: $n pulsaciones, $s silbidos, $m sin silbido" | tee -a "$SAL/giros.txt"
[ "$m" -gt 0 ] || [ "$s" -lt $((n - 1)) ] && { echo "ERROR: el claxon no silba en cada X" >&2; ERROR=1; }
log 'VSILB|VDESP|VUELO|VSF: vuelo|RAMMAPA|Out of' 60
