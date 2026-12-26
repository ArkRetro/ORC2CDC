#!/usr/bin/env bash
# vaina_hueco.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.55, docs/VAINA.md) capturas del hueco entre la cabina y los propulsores:
# ELEGIR COCHE (las de menu.sh, nv_6*), la carrera en la vista de siempre (recta y con el volante a cada lado) y cada vista de Y
# (D en el teclado), con un giro en cada una. Para ver que no hay intersecciones (cabina, cables, arco, motores y camara).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-92}; SAL=${3:-/dev/shm/prueba_vaina_hueco}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
. "$D/menu.sh"
xdotool keydown x; espera 6; foto h_ext
xdotool keydown Left; sleep 0.6; foto h_ext_izq; xdotool keyup Left; espera 1.5
xdotool keydown Right; sleep 0.6; foto h_ext_der; xdotool keyup Right; espera 1.5
for k in 1 2 3 4; do
  tecla d; espera 1.5; foto h_vista$k; xdotool keydown Left; sleep 0.5; foto h_vista${k}_izq; xdotool keyup Left; espera 1.5
done
xdotool keyup x
