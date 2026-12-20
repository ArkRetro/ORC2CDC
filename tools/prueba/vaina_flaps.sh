#!/usr/bin/env bash
# vaina_flaps.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.48, docs/VAINA.md) los flaps de la vaina (COCHE_DER, por
# defecto 4; MODO_JUEGO 1 OUTRUN): acelerando en recta (cerrados, f_gas), frenando en recta (los dos abiertos, f_freno),
# girando a la izquierda (el izquierdo abierto, f_izq) y a la derecha (el derecho, f_der), con el gas; y la camara en una
# curva larga a cada lado (f_curva_*) y en un derrape a cada lado (f_derrape_*).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-94}; SAL=${3:-/dev/shm/prueba_vaina_flaps}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
xdotool keydown x; espera 9; foto f_gas
xdotool keyup x; xdotool keydown c; sleep 0.5; foto f_freno; sleep 0.3; xdotool keyup c; xdotool keydown x; espera 3
xdotool keydown Left; sleep 0.5; foto f_izq; sleep 0.2; xdotool keyup Left; espera 2
xdotool keydown Right; sleep 0.5; foto f_der; sleep 0.2; xdotool keyup Right; espera 2
for l in Left Right; do xdotool keydown $l; sleep 1.2; foto f_curva_$l; sleep 0.8; xdotool keyup $l; espera 3; done
for l in Left Right; do
  xdotool keydown $l; sleep 0.1; xdotool keydown c; sleep 0.3; xdotool keyup c; sleep 0.4; foto f_derrape_$l
  sleep 0.6; xdotool keyup $l; espera 3
done
xdotool keyup x
log 'VAINA|RAM|No se pud|sin ' 10
