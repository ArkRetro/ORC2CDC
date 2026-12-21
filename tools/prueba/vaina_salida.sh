#!/usr/bin/env bash
# vaina_salida.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.48, docs/VAINA.md) la salida con la vaina (COCHE_DER, por
# defecto 4; MODO_JUEGO 1 OUTRUN) cuadro a cuadro: desde la escena de la salida una captura cada 0,2 s durante 14 s
# (a_000..; gas a fondo desde la cuenta atras: el patinazo de la salida), un derrape (freno + volante), la pausa,
# REINTENTAR y la salida otra vez (b_000..). Hojas hoja_a.png / hoja_b.png. Con un binario -DPRUEBA_VAINA la consola
# serie lleva las lineas "AICA <cuadro> canal <c> empieza <muestra>" (comun/sfx.c): con la vaina no puede salir ninguna
# muestra del coche de OutRun (motor, derrape) desde la cuenta atras.
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-93}; SAL=${3:-/dev/shm/prueba_vaina_salida}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}
arranca; marca
ESPERA_CARRERA=0; . "$D/menu.sh"
tanda() {   # tanda prefijo linea: capturas cada 0,2 s desde la escena de la salida (despues de esa linea de la consola), gas desde la primera
    local t=0; until tail -n +$(($2 + 1)) "$SAL/flycast.txt" | grep -a -q 'SALIDA: escena'; do espera 0.2; t=$((t + 1)); [ $t -lt 600 ] || return 1; done
    echo "TANDA $1 $(grep -a -c . "$SAL/flycast.txt")" >> "$SAL/giros.txt"
    for _v in $(seq 1 ${VISTA:-0}); do tecla d; sleep 0.2; done   # (Rev 2.15.49) VISTA=n: n veces Y (otra vista de persecucion)
    xdotool keydown x
    if [ -n "${CUENTA_FRENO:-}" ]; then   # (Rev 2.15.49) CUENTA_FRENO=1: el freno a toques (0,2 s cada 0,6 s) los primeros 4 s, con el gas
        ( for k in 1 2 3 4 5 6; do xdotool keydown c; sleep 0.2; xdotool keyup c; sleep 0.4; done ) &
    fi
    for i in $(seq -w 0 69); do foto ${1}_$i; sleep 0.2; done
    montage "$SAL"/${1}_[0-6]?.png -tile 10x7 -geometry 192x144+1+1 "$SAL/hoja_$1.png" 2> /dev/null || true
}
: > "$SAL/giros.txt"
tanda a 0
espera 2; echo "DERRAPE $(grep -a -c . "$SAL/flycast.txt")" >> "$SAL/giros.txt"
xdotool keydown Left; sleep 0.1; xdotool keydown c; sleep 0.3; xdotool keyup c; sleep 0.6; foto a_derrape; sleep 0.5; xdotool keyup Left
espera 2; xdotool keyup x
tecla Return; espera 2; foto re_pausa
tecla Down; espera 0.5; tecla x; espera 2; foto re_conf
L=$(grep -a -c . "$SAL/flycast.txt"); tecla x
tanda b $L
espera 1; xdotool keyup x
log 'VSFX|VAINA|RAM|No se pud|sin ' 20
