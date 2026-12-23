#!/usr/bin/env bash
# vaina_reinicio.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.56, docs/VAINA.md) el estado del derrape de la vaina se pone a
# cero al empezar la siguiente carrera. Como abandona.sh con la vaina (COCHE_DER, por defecto 4): gas, toque de freno con el
# volante (derrape) y en pleno derrape pausa (START) y ABANDONAR; de vuelta por el menu hasta la segunda carrera. Con un
# binario -DPRUEBA_VAINA la consola serie lleva "VDR salida antes/despues: fuerte sale antes lado toque" en cada salida.
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"
GDI=${1:-}; PANTALLA=${2:-91}; SAL=${3:-/dev/shm/prueba_vaina_reinicio}; COCHE_DER=${COCHE_DER:-4}
arranca ${FLYCAST_OPC:-}; marca
. "$D/menu.sh"
xdotool keydown x; espera 12
xdotool keydown Left; sleep 0.1; xdotool keydown c; sleep 0.15; xdotool keyup c; sleep 0.45; foto vr_derrape
tecla Return; xdotool keyup Left; xdotool keyup x; espera 2; foto vr_pausa
tecla Down; espera 0.5; tecla Down; espera 0.5; tecla x; espera 2
tecla x; espera 8; marca
tecla Return; espera 6
i=1
until tail -n +$((MARCA + 1)) "$SAL/flycast.txt" | grep -a -q 'VRAM: zona del curso'; do
    tecla x; espera 6; i=$((i + 1))
    [ $i -lt 14 ] || { echo "no llega a la segunda carrera" >&2; ERROR=1; break; }
done
espera 12; foto vr_segunda
log 'VDR|coche: ficha|RAMMAPA|Out of' 30
