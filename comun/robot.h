#ifndef ROBOT_H
#define ROBOT_H
/* El piloto y la acompanante en el coche del jugador (los "robots" ROB01 / ROB02 del original: sucesos 362 y 363 de
   la carrera, PS2 0x201b10 / 0x201c40 y 0x202c58 / 0x202de0; PC race_robots.cpp 4884D0 / 488DD0 y 4885A0 / 489A90).
   Datos: el bloque RBT1 de la CHRppaa.DAT de la pareja (tools/conv_chr.py): esqueletos, movimientos, piezas con sus pesos y las tablas
   de la logica del ELF de PS2. Ver robot.c. */
#include <stdint.h>

#define ROBOT_N 2                 /* 0 el piloto, 1 la acompanante */
#define ROBOT_HUESOS 56                /* el esqueleto mayor (bone.bin 3) tiene 53; detras, los nodos del osage (G00: 50 + 4) */
#define ROBOT_HUESOS_FIN 128           /* la pareja del final de recreativa: CHR_MAL (bone.bin 5: 115 + 6 del osage), en su
                                          RAM (robot_fin_ram) */

/* pieza del personaje (CHR_*.bin): rigida (un hueso), con pesos (hasta 4 matrices inv(enlace) M(hueso)) o una mano
   (puno o abierta, en su hueso) */
enum { RP_RIGIDA, RP_PESOS, RP_MANO_GU, RP_MANO_PA };
typedef struct { uint8_t per, tipo, n, r; uint16_t hueso[4], inv[4]; } rpieza_t;
typedef struct { uint16_t pieza, mat; } rmalla_t;                                 /* pieza y material (robot_material) */
typedef struct { int8_t nx, ny, nz, r; uint8_t w[4]; } rvert_t;                  /* normal x 127, pesos x 255 (la posicion: CHR.DAT) */

typedef struct {
    int   modelo;                 /* car+0x11 */
    int   s204;                   /* car+0x204: media del volante (4A4710; demo/main.c ani.s204) */
    int   fase;                   /* 0 cuenta atras (estado 8 del piloto), 1 carrera, 2 meta, 3 tiempo agotado */
    int   choque;                 /* car+2F0 >> 2 & 31 (estado de choque) */
    float t_choque, t_recup;      /* car+2C8 y car+2F8 */
    uint32_t sup;                 /* car+0x248: banderas del material bajo el coche (fis.sup_centro) */
    int   kmh;                    /* car+1F4 */
    int   s4e;                    /* car+0x4E (deriva) */
    int   clase_meta;             /* 44DC50 de la clave de la etapa (450380(8)): 0x1B, 0x1A / 0x1C eligen otra tabla de meta */
} robot_coche_t;

int   robot_inicia(const void *rbt, uint32_t bytes);       /* 0 = bien */
int   robot_listo(void);
/* el final de recreativa (demo/final.c): piezas de objeto de rob_disp (tipo 4 la cara, 5 / 6 los ojos, 7 / 8 las manos;
   el registro del objeto en inv[1]) y los movimientos de los sucesos 1 */
enum { RP_CARA = 4, RP_OJO0, RP_OJO1, RP_MANO0, RP_MANO1 };
int   robot_fin_mov(int p, uint32_t id, float ini, float fin, float vel, int32_t bucles);
void  robot_fin_calc(int p);
const uint32_t *robot_tabla(const char *k, uint32_t *n);  /* una tabla del RBT1 cargado (MORF...) */
uint32_t robot_fin_bytes(void);
void  robot_fin_ram(void *ram);                            /* RAM por hueso de la pareja del final (NULL: la de la carrera) */
void  robot_carrera(int modelo);                           /* init de los dos (salida) */
void  robot_paso(const robot_coche_t *c);
void  robot_extra(const void *chrh, uint32_t bytes);       /* CHRH.DAT del INFARTO (NULL: ninguno) */
void  robot_pide(int mov, uint32_t id, int cara, int fila, int para);   /* 487D60 / 487D90 / 487DD0 (acompanante) */                  /* un paso de logica (60 por segundo) */
const float (*robot_huesos(int p))[4][4];                  /* matrices de hueso en el marco del personaje */
const float (*robot_inversa(int p, int i))[4];             /* matriz inversa de enlace i del personaje p */
int   robot_mano_gu(int p);                                /* 1: el puno (513A30), 0: la mano abierta (513BA0) */
int   robot_brazos(int p, uint8_t *marca, int n);          /* los huesos de los brazos (de las manos al hombro) */
const float *robot_asiento(int modelo, int p);             /* +108 / +118 de la disposicion del coche */
int   robot_npiezas(void);
const rpieza_t *robot_pieza(int i);
const rmalla_t *robot_malla(int i);                        /* por malla del modelo de CHR.DAT */
const rvert_t  *robot_vert(int i);                         /* por vertice del modelo de CHR.DAT */
int   robot_nmat(void);
const float *robot_material(int i);                        /* difuso, ambiente y emision (9 floats, 1 = el 128 del GS) */
uint32_t robot_movimiento(int p);                          /* id del movimiento puesto (diagnostico) */
int   robot_personaje(int p);                              /* indice de la tabla de personajes (work+8) o -1 */
float robot_cuadro(int p);
int   robot_estado(int p);
int   robot_fin(int p);                                    /* 4F1E70 IsMotionEnd del movimiento puesto (487DF0 con p = 1) */
/* el banderero de la salida (ROB03): BAND.DAT (su propio RBT1, un personaje), leido por quien llama en el hueco de la
   union; el mundo es el de la demo */
typedef struct {
    float ojo[3], mira[3];        /* camara +F8 / +104 (las del paso anterior: el suceso va antes de la camara) */
    float coche[3];               /* car+14 del jugador */
    float B0[4][4];               /* car+B0 (filas: derecha, arriba, atras; traslacion) */
    int   t8367bc;                /* temporizador de la salida */
} robot_band_t;
int  robot_band_hay(void);                                 /* BAND.DAT cargado */
uint32_t robot_band_motor_tam(void);                       /* RAM de su motor (va delante de BAND.DAT en el hueco) */
int  robot_band_carga(void *mem, const void *rbt, uint32_t bytes);   /* 0 = bien */
void robot_band_suelta(void);                              /* deja de usar el hueco */
int  robot_b_npiezas(void);
const rpieza_t *robot_b_pieza(int i);
const rmalla_t *robot_b_malla(int i);
const rvert_t  *robot_b_vert(int i);
int  robot_b_nmat(void);
const float *robot_b_material(int i);
const float (*robot_b_huesos(void))[4][4];
const float (*robot_b_inversa(int i))[4];
void robot_band_inicia(int preset, const float *marco);    /* 0x2046f0; marco de la etapa de salida {x, y, z, giro} */
void robot_band_paso(const robot_band_t *e);               /* 0x204888 */
int  robot_band_activo(void);
int  robot_band_visible(void);                             /* work+4 & 0x8000: la tela se dibuja */
const float (*robot_band_mundo(void))[4];                  /* work+10 */
uint32_t robot_band_textura(void);                         /* la textura de la tela en CHR.DAT */
void robot_band_tela(float (*pos)[3], float (*nor)[3]);    /* 35 vertices (fila x 5 + columna) */
#endif
