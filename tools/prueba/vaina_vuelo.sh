#!/usr/bin/env bash
# vaina_vuelo.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.58, docs/VAINA.md) el vuelo de la vaina (VAINA_TURBO_VUELO). OUTRUN con
# la ficha COCHE_DER (4, la vaina) y gas; X (tecla s) dos veces al empezar (el claxon: silbidos); con un binario -DPRUEBA_VAINA
# -DPRUEBA_BOOST=3 -DPRUEBA_BOOST_T=5 la barra se llena en 5 s y despega sola cuando puede. Capturas cada segundo (v_00..) y el
# registro: VUELO (despegue, aterrizaje, coches sobrevolados, golpes), BOOST y VSILB. Con -DPRUEBA_BOOST=1 (sin el disparo de
# guion) y CLAXON_CADA=n, el claxon dispara el vuelo; con -DPRUEBA_VOLANTE el volante lo lleva el piloto (sigue la carretera).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-93}; SAL=${3:-/dev/shm/prueba_vaina_vuelo}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
xdotool keydown x; espera 2; tecla s; espera 1; tecla s
for i in $(seq -w 0 ${SEGUNDOS:-40}); do
  foto v_$i
  [ "${CLAXON_CADA:-0}" -gt 0 ] && [ $((10#$i % CLAXON_CADA)) = 0 ] && tecla s    # (CLAXON_CADA=n: X cada n s, el claxon dispara el vuelo)
  espera 1
done
xdotool keyup x
log 'VUELO|BOOST|VSILB|RAMMAPA|Out of' 20
