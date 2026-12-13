/* consola serie sin esperas en carrera (registro.c) */
#ifndef REGISTRO_H
#define REGISTRO_H
void registro_inicia(void);          /* al arrancar: el manejador delante del SCIF (si la salida es el SCIF) */
void registro_diferido(int si);      /* 1: las lineas al anillo (carrera); 0: se vacia y se escribe como antes */
void registro_paso(void);            /* cada cuadro: saca lo que cabe en la cola del SCIF sin esperar */
void registro_guarda(void);          /* desde otro hilo (la musica): si el bucle se para, vacia lo pendiente */

/* (Rev 2.15.35) dbglog fuera de linea. El de KallistiOS es una macro que mete en cada llamada la comprobacion del
   nivel y el printf: ~700 llamadas en el binario. reg_dbglog (registro.c) hace lo mismo (mismo nivel, misma salida)
   desde un solo sitio. Este fichero entra en todos los .c del demo con -include (demo/Makefile), antes de kos.h: la
   guarda de kos/dbglog.h impide que se vuelva a definir. */
#include <kos/dbglog.h>
void reg_dbglog(int lvl, const char *fmt, ...) __attribute__((format(printf, 2, 3)));
#undef dbglog
#define dbglog(lvl, ...) reg_dbglog((lvl), __VA_ARGS__)
/* DIAGLOG: lineas de diagnostico que solo sirven mirando el registro de Flycast y que no lee ningun guion de prueba.
   Fuera del binario de entrega (no se compilan: ni codigo ni texto); dentro con -DREG_DIAG o en los binarios de
   prueba (PRUEBA_AUTO). Los argumentos se siguen comprobando (if (0)). Lo que leen las pruebas y rel.sh (RAMMAPA,
   VOZ, VRAM: zona del curso, TABLERO, musica, ECTO, TURBO...) y los errores de memoria siguen con dbglog. */
#if defined(REG_DIAG) || defined(PRUEBA_AUTO)
#define DIAGLOG(lvl, ...) dbglog(lvl, __VA_ARGS__)
#else
#define DIAGLOG(lvl, ...) do { if (0) reg_dbglog((lvl), __VA_ARGS__); } while (0)
#endif
#endif
