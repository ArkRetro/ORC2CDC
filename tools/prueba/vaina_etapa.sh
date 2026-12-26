#!/usr/bin/env bash
# vaina_etapa.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.48) con un binario -DPRUEBA_FIN=500 -DPRUEBA_SIN_TIEMPO (la
# carrera empieza a 500 m del final de la etapa, sin tiempo): la vaina (COCHE_DER 4, MODO_JUEGO 1 OUTRUN) con gas y
# giros cortos durante SEG s (por defecto 90): el cambio de etapa (la rama de la izquierda: Left los primeros 20 s), los
# tuneles y el trafico. Capturas cada 3 s (e_00..).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-96}; SAL=${3:-/dev/shm/prueba_vaina_etapa}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
xdotool keydown x; t=0; i=0
while [ $t -lt ${SEG:-90} ]; do
  foto $(printf 'e_%02d' $i); i=$((i + 1))
  if [ $t -lt 20 ]; then xdotool keydown Left; sleep 0.4; xdotool keyup Left; fi
  espera 2.6; t=$((t + 3))
done
xdotool keyup x
log 'CURSO|ETAPA|RAMMAPA|VRAM|No se pud|Out of' 30
