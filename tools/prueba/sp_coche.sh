#!/usr/bin/env bash
# sp_coche.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.59) ELEGIR COCHE del frontal de OUTRUN2SP: una captura de cada coche del
# carrusel (sp_k0.. a la derecha), para ver hacia donde mira cada uno (SP_TAXI_GIRO).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-95}; SAL=${3:-/dev/shm/prueba_sp_coche}
arranca; marca
espera_log 'VIDEO MVTS.VQV: precarga' 900; espera 3                 # (los pasos de menu.sh hasta el frontal)
tecla Return; espera_log 'MVTS.VQV: (saltado|fin)' 60; espera 4
tecla Return; espera_log 'musica: MUS30' 30; espera 5
tecla x; espera 5; tecla Down; espera 1; tecla Down; espera 1; tecla Down; espera 1
tecla x; espera 6
tecla Right; espera 3
tecla x; espera_log 'FSP: frontal' 30; espera 6
for k in 0 1 2 3 4 5; do foto sp_k$k; espera 2; foto sp_k${k}b; tecla Right; espera 5; done
log 'coche: ficha|FSP|Out of' 20
