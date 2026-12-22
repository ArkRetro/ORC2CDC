#!/usr/bin/env bash
# vaina_curva.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.51, docs/VAINA.md) la correccion en curva. Con un binario
# -DPRUEBA_VAINA -DPRUEBA_VOLANTE_FIJO=0.5f (gas a fondo y el volante fijo sin mando: 0 de 0 a 30 s de carrera y 0,5 de 30
# a 36 s): la vaina (COCHE_DER 4) o la referencia (-DPRUEBA_VAINA_FERRARI) en OUTRUN, 45 s de carrera; la consola serie
# lleva las lineas "VNG" de cada cuadro (volante, guinada, d46, d48, d4a, giro de la carretera, km/h, x) que mide
# tools/prueba/vaina_curva.py. Capturas cada 5 s (c_00..).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-93}; SAL=${3:-/dev/shm/prueba_vaina_curva}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
ESPERA_CARRERA=0; . "$D/menu.sh"
for i in $(seq -w 0 10); do foto c_$i; espera 5; done
log 'VNG|RAMMAPA|Out of' 3
