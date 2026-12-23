# menu.sh: el recorrido de nav.sh desde la pelicula de inicio hasta la carrera (lo cargan nav.sh, nav3.sh y pal.sh;
# P = prefijo de las capturas)
P=${P:-nv}
# (con todos los arboles en CURSO.DAT, curso_huecos tarda minutos en Flycast: cada gd_busca relee el directorio)
espera_log 'VIDEO MVTS.VQV: precarga' 900; espera 3; foto ${P}_1     # pelicula de inicio
tecla Return; espera_log 'MVTS.VQV: (saltado|fin)' 60; espera 4; foto ${P}_2   # titulo
tecla Return; espera_log 'musica: MUS30' 30; espera 5; foto ${P}_3    # licencia (crear una nueva)
tecla x; espera 5                                                    # editor de la licencia: nombre de fabrica
tecla Down; espera 1; tecla Down; espera 1; tecla Down; espera 1    # LISTO
tecla x; espera 6; foto ${P}_4                                       # menu principal
if [ -n "${MENU_SP:-}" ]; then                                       # MENU_SP=1: OUTRUN2SP (uno a la derecha; sin
    tecla Right; espera 3; foto ${P}_5                               # MULTIPLAYER): el frontal de recreativa (fsp.c)
    tecla x; espera_log 'FSP: frontal' 30; espera 5; foto ${P}_6     # elige coche (el coche 3D)
    for _c in $(seq 1 ${SP_COCHE:-0}); do tecla Right; espera 2; done; [ "${SP_COCHE:-0}" = 0 ] || foto ${P}_6c   # (Rev 2.15.61) SP_COCHE=n: n a la derecha
    tecla x; espera 5; foto ${P}_7                                   # elige transmision
    tecla x; espera 5; foto ${P}_8                                   # elige modo de juego (OutRun, lado 0 "Recorrido
    if [ "${SP_LADO:-1}" = 1 ]; then                                 # OutRun2SP": preset 0, arbol 1); SP_LADO=0 sin el R
        tecla v; espera 3; foto ${P}_8b                              # gatillo R: el otro lado ("OutRun2": preset 1, arbol 0)
    fi
    for _f in $(seq 1 ${SP_FILA:-0}); do xdotool keydown Right; sleep 0.1; xdotool keyup Right; espera 2; done   # SP_FILA=n: n filas a la derecha (3 / 4: los 15
    [ "${SP_FILA:-0}" = 0 ] || foto ${P}_8c                          # recorridos de OutRun / Contrarreloj, presets 2 / 3)
    tecla x; espera 5; foto ${P}_9                                   # elige la musica (o la configuracion: Contrarreloj)
    if [ -n "${SP_CONF:-}" ]; then tecla x; espera 5; foto ${P}_9b; fi   # SP_CONF=1: la Contrarreloj pide antes la
                                                                     # configuracion del coche (la pulsacion de arriba)
    tecla x; espera 1; foto ${P}_carga                               # la pantalla de carga (el mapa, demo/pcarga.c)
    espera_log 'VRAM: zona del curso' 90; espera ${ESPERA_CARRERA:-15}
else
tecla x; espera 5; foto ${P}_5                                       # un jugador
for _m in $(seq 1 ${MODO_JUEGO:-0}); do tecla Right; espera 1; done # MODO_JUEGO=n: n modos a la derecha (1 OUTRUN, 2 INFARTO, 3 CONTRARRELOJ)
if [ "${MODO_JUEGO:-0}" = 0 ]; then                                  # COAST 2 COAST (C2C.DAT): categorias, mapa y detalle
    tecla x; espera_log 'C2C: C2C.DAT' 30; espera 4; foto ${P}_5b    # categorias (Flagman 1)
    if [ -n "${C2C_RECORRE:-}" ]; then                               # C2C_RECORRE=1: tambien los otros botones
        tecla Right; espera 2; foto ${P}_5c                          # Flagman 2 (bloqueado sin notas)
        tecla Down; espera 2; foto ${P}_5d                           # Jennifer (campeonato)
        tecla x; espera 2                                            # (bloqueado: no se entra)
        tecla Up; espera 1; tecla Left; espera 2                     # de vuelta a Flagman 1
    fi
    tecla x; espera 3; foto ${P}_5e                                  # mapa de Flagman 1 (cursor en la 1)
    if [ -n "${C2C_RECORRE:-}" ]; then tecla Right; espera 2; foto ${P}_5e2; fi   # al nodo 2 si esta abierto (si no, quieto)
    tecla x; espera 3; foto ${P}_5f                                  # detalle: la carrera 1-1
    if [ -n "${C2C_RECORRE:-}" ]; then                               # B al mapa, B a las categorias, y otra vez
        tecla c; espera 2; tecla c; espera 3; foto ${P}_5g; tecla x; espera 3; tecla x; espera 3
    fi
fi
if [ "${MODO_JUEGO:-0}" = 1 ] || [ "${MODO_JUEGO:-0}" = 2 ]; then   # OUTRUN / INFARTO: el juego de cursos del tablero 0x24
    tecla x; espera_log 'TABLERO: clave 0x24' 30; espera 4           # (TB_JUEGO=n: n a la derecha; 1 OutRun 2 SP, en
    for _j in $(seq 1 ${TB_JUEGO:-0}); do tecla Right; espera 3; done; foto ${P}_5t   # OUTRUN 2 / 3 los cursos seguidos,
fi                                                                   # con candado sin -DPRUEBA_TABLERO_TODO)
if [ "${MODO_JUEGO:-0}" = 3 ]; then                                  # CONTRARRELOJ: los tableros 0x24 (juego), 0x25
    tecla x; espera_log 'TABLERO: clave 0x24' 30; espera 4           # (CURSO / ETAPA) y 0x26 (la primera meta), como
    tecla x; espera_log 'TABLERO: clave 0x25' 30; espera 4           # salidas.sh (antes MODO_JUEGO=3 se quedaba en la
    tecla x; espera_log 'TABLERO: clave 0x26' 30; espera 4; foto ${P}_5t   # seleccion de coche)
fi
tecla x; espera 6; foto ${P}_6                                       # coche
if [ -n "${COCHE_DER:-}" ]; then                                    # COCHE_DER=n: n fichas a la derecha en el carrusel (con
    for _c in $(seq 1 $COCHE_DER); do tecla Right; espera 1; done   # -DPRUEBA_COCHES_TODOS para las cerradas), Y (el color:
    espera 5; foto ${P}_6k; tecla d; espera 3; foto ${P}_6y         # en una ficha de color fijo no cambia nada ni sale su aviso)
    tecla v; espera 4; foto ${P}_6t; tecla v; espera 4              # y R: la variante "_t" de la ficha, ida y vuelta
fi
if [ "${MODO_JUEGO:-0}" = 0 ] && [ -n "${C2C_RECORRE:-}" ]; then     # B: del coche al detalle de la mision y otra vez A
    tecla c; espera 5; foto ${P}_6b; tecla x; espera 6; foto ${P}_6c
fi
tecla x; espera 5; foto ${P}_7                                       # cambio
tecla x; espera 6; foto ${P}_8                                       # musica
tecla x; espera 1; foto ${P}_carga                                   # la pantalla de carga (demo/pcarga.c)
espera_log 'VRAM: zona del curso' 90; espera ${ESPERA_CARRERA:-15}  # carga y salida de la carrera
fi
