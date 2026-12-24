#!/usr/bin/env bash
# musica_retrocars.sh <disc.gdi> [pantalla] [salida/]: (Rev 2.15.52, docs/VAINA.md) la seccion RETROCARS del selector de
# musica: el menu hasta ELEGIR MUSICA (MODO_JUEGO 1 OUTRUN, la vaina: COCHE_DER 4), R (gatillo derecho, V) cuatro veces
# con una captura de cada lista (m_l0..m_l4: vuelve a la primera), L (gatillo izquierdo, F) una vez (m_atras), y en la
# seccion RETROCARS todos sus temas (NTEMAS, 7 desde la 2.15.71; 6 desde la 2.15.64; 5 con un disco anterior: m_rc0..m_rc5 y m_rc0b..: dos cuadros
# seguidos de la radio), A en el ultimo (COASTAL DRIVE-A) y la carrera: la consola serie dice que pista suena (musica: MUSnn).
D=$(cd "$(dirname "$0")" && pwd); . "$D/comun.sh"; set +e
GDI=${1:-}; PANTALLA=${2:-97}; SAL=${3:-/dev/shm/prueba_musica_rc}; MODO_JUEGO=${MODO_JUEGO:-1}; COCHE_DER=${COCHE_DER:-4}; U=$((${NTEMAS:-7} - 1))
arranca; marca
espera_log 'VIDEO MVTS.VQV: precarga' 900; espera 3
tecla Return; espera_log 'MVTS.VQV: (saltado|fin)' 60; espera 4
tecla Return; espera_log 'musica: MUS30' 30; espera 5
tecla x; espera 5; tecla Down; espera 1; tecla Down; espera 1; tecla Down; espera 1
tecla x; espera 6
tecla x; espera 5
for _m in $(seq 1 $MODO_JUEGO); do tecla Right; espera 1; done
tecla x; espera_log 'TABLERO: clave 0x24' 30; espera 4
tecla x; espera 6
for _c in $(seq 1 $COCHE_DER); do tecla Right; espera 1; done; espera 4; foto m_coche
tecla x; espera 5; tecla x; espera 6; foto m_l0
for i in 1 2 3 4; do tecla v; espera 3; foto m_l$i; done
tecla f; espera 3; foto m_atras                                      # L: de la 0 a la 3 (RETROCARS)
echo "RC $(grep -a -c . "$SAL/flycast.txt")" > "$SAL/giros.txt"
for i in $(seq 0 $U); do
  [ $i = 0 ] || { tecla Right; espera 3; }
  foto m_rc$i; sleep 0.15; foto m_rc${i}b; espera 2
done
echo "ELIGE $(grep -a -c . "$SAL/flycast.txt")" >> "$SAL/giros.txt"
if [ "${VUELTA:-0}" = 1 ]; then                                    # (Rev 2.15.54) da la vuelta: derecha del ultimo al 0, izquierda
  tecla Right; espera 3; foto m_vu_d0                                # del 0 al ultimo y toda la lista hacia la izquierda
  for i in $(seq $U -1 0); do tecla Left; espera 3; foto m_vu_i$i; done
  tecla Left; espera 3; foto m_vu_i${U}b
fi
if [ "${ALEATORIO:-0}" = 1 ]; then tecla d; else tecla x; fi       # (Rev 2.15.54) D = Y: aleatorio (log ALEATORIO)
espera_log 'VRAM: zona del curso' 120; espera 12; foto m_carrera
xdotool keydown x; espera 20; xdotool keyup x; foto m_carrera2
log 'musica:|menu: lista|RAMMAPA|VOZ: VOCES|Out of' 40
