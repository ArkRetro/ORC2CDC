#!/usr/bin/env bash
# sp_fichas.sh <disc.gdi> <coche 0..5> [pantalla] [salida/]: (Rev 2.15.63) la ficha pequena del coche elegido en OUTRUN2SP (escena
# 2E0011 de SPFE.DAT): lo elige en el carrusel y captura las pantallas siguientes hasta la carga (fi_00.., una por segundo; A cada 8 s).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; K=${2:-0}; PANTALLA=${3:-95}; SAL=${4:-/dev/shm/prueba_sp_fichas}
arranca; marca
espera_log 'VIDEO MVTS.VQV: precarga' 900; espera 3                 # (los pasos de menu.sh hasta el frontal)
tecla Return; espera_log 'MVTS.VQV: (saltado|fin)' 60; espera 4
tecla Return; espera_log 'musica: MUS30' 30; espera 5
tecla x; espera 5; tecla Down; espera 1; tecla Down; espera 1; tecla Down; espera 1
tecla x; espera 6
tecla Right; espera 3
tecla x; espera_log 'FSP: frontal' 30; espera 6
for _ in $(seq 1 $K); do tecla Right; espera 4; done
foto coche; tecla x; espera 3
for i in $(seq -w 0 ${DURA:-33}); do [ $((10#$i % 8)) = 7 ] && tecla x; foto fi_$i; espera 1; done
log 'coche: ficha|FSP|Out of|VRAM' 20
