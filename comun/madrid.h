#ifndef MADRID_H
#define MADRID_H
#include <stdint.h>
/* MADRID DREAM (la etapa propia, tools/madrid.py; docs/MADRID_DREAM.md) en los menus: su tarjeta y sus codigos.
   eleccion: 0 ninguna, 1 de dia, 2 de noche; el arbol del curso es MADRID_ARBOL + eleccion y el codigo de la CONTRARRELOJ
   (records, RKTA) MADRID_TA + eleccion */
#define MADRID_ARBOL 399
#define MADRID_TA 0x53
#define MADRID_PROLOGO 401                                  /* (Rev 2.15.83) el curso de OUTRUN con la etapa delante de PALM: arboles 402 (dia) y 403 (noche) */
#define MADRID_SEG_NOCHE 67                                 /* SEG67.DAT usa la colision de SEG66.DAT */
int madrid_prologo_hay(void);                               /* 1: ademas, su union con PALM (BK902.DAT) */
int madrid_hay(void);                                       /* 1: el disco lleva la etapa (MADCART.DAT) */
void madrid_sube(void);                                     /* la tarjeta a la VRAM (lee del GD); madrid_tarjeta la sube sola */
void madrid_suelta(void);                                   /* la tarjeta fuera de la VRAM (al salir del menu) */
/* en la lista TR: la tarjeta de 185 x 220 con su marco en (x, y); la sube si hace falta */
void madrid_tarjeta(int noche, float x, float y, float esc, float alfa, float z);
void madrid_caja(float x, float y, float w, float h, uint32_t argb, float z);   /* un rectangulo liso */
#endif
