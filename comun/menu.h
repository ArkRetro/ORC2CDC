#ifndef MENU_H
#define MENU_H
#include <stdint.h>
/* Menus del modo principal (MENU.DAT, tools/conv_menu.py) con el flujo del original:
     titulo -> (licencia: elegir / crear / editar) -> menu principal -> un jugador -> coche -> cambio -> musica ->
     carrera; menu principal -> OUTRUN2SP, rankings, opciones (sin multijugador); LICENSE (X) desde los menus.
   Se dibuja en la lista TR a 640x480. Las licencias y opciones se guardan en la VMU (A1). */
enum { MENU_SIGUE, MENU_CARRERA, MENU_DEMO };
int menu_precarga(void);                                 /* las tablas de MENU.DAT, lo primero al arrancar */
int menu_tablas(int en);   /* 0: al empezar la carrera suelta las piezas que no son de la pausa (bytes); 1: al volver al menu las lee */
/* pantalla de carga propia al empezar un modo (demo/pcarga.c; ver menu.c): sube sus texturas (0 bien), la dibuja
   (dentro de la lista TR; avance 0..1, la barra), las baja / vuelve a subir y la quita (VRAM y las piezas que
   menu_tablas(0) le dejo) */
int menu_carga_entra(void);
void menu_carga_dibuja(float avance);
void menu_carga_baja(void);
int menu_carga_sube(void);
void menu_carga_sale(void);
int menu_inicia(void);                      /* abre MENU.DAT (solo tablas en la RAM) y lee la VMU; 0 bien */
/* entra en el titulo: texturas a la VRAM bajo demanda (antes hay que dejar el hueco: hud_baja_tex) */
void menu_entra(int manual, int pista, int npistas);
void menu_suma_tiempo(int cuadros);           /* licencia +0x10C += crono total de la carrera (4505D0) */
void menu_marca_cambios(void);              /* Rev 2.9.4: +3F4 |= 2 de la licencia activa */
void menu_suma_millas(uint32_t millas);       /* licencia +0x24 += millas OutRun de la carrera (4EF510) */
int menu_paso(unsigned botones_nuevos);     /* una vez por paso de logica (60 Hz); MENU_CARRERA / MENU_DEMO al acabar */
void menu_dibuja(void);                     /* dentro de la lista TR */
void menu_sale(void);                       /* libera toda la VRAM del menu */
int menu_modo(void);                        /* variante del modo: 1 OutRun, 2 Heart Attack (INFARTO), 7 Time Attack */
int menu_ta_codigo(int *bandera);            /* CONTRARRELOJ: codigo del curso [656234] (0x2a6758) o -1; bandera: +0x20c bit 0 */
int menu_ha_juego(void);                     /* INFARTO: juego de cursos del tablero (0 OutRun 2, 1 OutRun 2 SP) o -1 */
int menu_prologo(void);                                         /* (Rev 2.15.83) OUTRUN de OutRun 2 con MADRID DREAM delante: 0 no, 1 de dia, 2 de noche */
int menu_madrid(void);                                          /* MADRID DREAM: 0 no, 1 de dia, 2 de noche (madrid.h) */
int menu_juego_cursos(void);                /* juego de cursos de los tableros (raiz +0x208 bits 0..1; 0x2a6978) */
/* COAST 2 COAST (variante 6): las misiones que se pueden elegir (indice de Races.bin, clave y subclave), la elegida
   (-1: otro modo) y la nota de la mision en la licencia (495A20) */
void menu_pon_misiones(int n, const int16_t *idx, const uint8_t *clave, const uint8_t *sub, const uint8_t *tipo,
                       const uint8_t *jugable);
/* RAM para las tablas de C2C.DAT (las pantallas de COAST 2 COAST) mientras se ven: tam bytes; 0 la devuelve */
extern void *(*menu_hueco)(uint32_t tam);
int menu_mision(void);
void menu_nota_mision(int clave, int sub, int nota);
int menu_nota_de(int clave, int sub);         /* licencia +0x1D7 + 5 clave + subclave (7 sin jugar) */
void menu_elige_mision(int idx);             /* 495A60: la mision siguiente para REINTENTAR */
int menu_sp(void);                          /* 1: OUTRUN2SP del menu principal ([780260] = 0, frontal de recreativa) */
void menu_entra_sp(void);                   /* OUTRUN2SP tras la carrera: el frontal de recreativa (49AF90: modo 10) */
int menu_preset(void);                      /* OUTRUN2SP: preset del curso (43F950: 0 OutRun 2 SP, 1 OutRun 2) */
int menu_manual(void);                      /* cambio elegido: 0 AT, 1 MT */
int menu_pista(void);                       /* musica elegida */
int menu_coche3d(void);                     /* 1 si hay que dibujar el coche 3D (seleccion de coche, ficha quieta) */
int menu_coche(void);                       /* COCHEnn.DAT del coche elegido (nn, o -1 si su modelo no esta) */
int menu_modelo(void);                      /* modelo del original (car+0x11, 0..29) del coche elegido */
int menu_color(void);                       /* color elegido de esa ficha: 1..8 (car+0x12 del original; boton Y) */
int menu_en_salon(void);
float menu_giro(void);                      /* giro del coche de la seleccion (radianes, +100/65536 de vuelta por paso) */
void menu_fichas(const uint8_t *ficha_modelo, int n);   /* modelo de cada COCHEnn.DAT (0xFF si no hay) */
unsigned menu_vram(void);                   /* bytes de VRAM del menu en uso */
void menu_libera_vram(void);                /* echa las pantallas guardadas que no hacen falta ahora */
/* opciones de la licencia activa (las del original: +D8 vista, +DC unidades, +E0 dificultad) */
int menu_vista(void);                       /* 0 parachoques, 1 interior, 2 exterior */
int menu_mph(void);                         /* 0 km/h, 1 mph */
int menu_vibracion(void);                   /* 0..10 (licencia +CC): escala de la vibracion */
int menu_formato(void);                     /* rama config: 0 4:3, 1 16:9 anamorfico (licencia +E8) */
int menu_fantasmas(void);                   /* 1 con el coche fantasma de CONTRARRELOJ (licencia +E9 = 0, Si) */
int menu_disposicion(void);                 /* 0..10: Config A..K (licencia +EA) */
int menu_sensibilidad(void);                /* 0..7: fila de la velocidad de la direccion (licencia +EB; 4) */
void menu_aplica_pantalla(void);            /* la posicion de la imagen de la licencia (+EE, +EF) */
int menu_dificultad(void);                  /* 0 muy facil .. 4 muy dificil (licencia +E0, TIM_DIF) */
const uint8_t *menu_licencia(void);         /* la licencia activa (registro de 0x40C) o NULL */
int menu_taxi_comprado(void);               /* 1 si el taxi esta disponible: bit 0xd0 o nombre ENTIRETY */
int menu_guarda_vmu(void);                  /* licencias y rankings de OUTRUN2SP a la VMU; 0 bien */
int menu_foto(void);                        /* licencia +0x20 (la foto: PC [7C2400], el piloto y la acompanante) */
/* ganchos para otros modulos (voces del locutor, video): se llaman al entrar en cada pantalla (evento 0) y al elegir
   una opcion (evento 1, valor = opcion); NULL = nada */
enum { MP_TITULO, MP_MENU, MP_MODO, MP_COCHE, MP_CAMBIO, MP_MUSICA, MP_LICENCIA, MP_EDITOR, MP_OPCIONES, MP_RANKING,
       MP_MULTI, MP_C2C, MP_SALON };
extern void (*menu_gancho)(int pantalla, int evento, int valor);
/* lo pone quien dibuja el coche 3D de la seleccion: libera su VRAM (se vuelve a cargar cuando haga falta). El menu lo
   llama cuando una pantalla no cabe: las texturas del coche quedan en medio de la VRAM del menu y la parten (la
   pantalla de musica, 3 texturas de 256 KB, no encontraba hueco seguido) */
extern void (*menu_suelta_coche)(void);
/* volumen de efectos y de musica de la licencia activa (+D4, +D0; 0..10) al controlador de sonido y a la musica */
void menu_aplica_audio(void);
/* menu de pausa de la carrera (ver menu.c): menu_pausa_entra sube sus texturas (0 bien; si no, la pausa sigue sin
   dibujarse); menu_pausa_paso una vez por paso de logica en pausa; menu_pausa_dibuja dentro de la lista TR, encima de
   todo; menu_pausa_sale libera su VRAM */
enum { PAUSA_SIGUE, PAUSA_CONTINUA, PAUSA_REINTENTA, PAUSA_ABANDONA };
int menu_pausa_entra(void);
int menu_pausa_paso(unsigned botones_nuevos);
void menu_pausa_dibuja(void);
void menu_pausa_sale(void);
unsigned menu_pausa_vram(void);                          /* VRAM que pedira la pausa (bytes; 0 si ya esta subida) */
int menu_nota_camp(int tipo, int lista, int nota);   /* 0x22edd8: nota de la etapa del campeonato en su casilla */
int menu_camp(int *lista);                  /* nodo del mapa del campeonato elegido (0 la salida) y su casilla; -1 ninguno */
extern int (*menu_camp_puede)(int grupo);   /* 0 si el campeonato del grupo (0 SP, 1 OutRun 2, 2 mixto) se puede correr */
int menu_campeonato(void);                /* campeonato de COAST 2 COAST elegido (46C520): 1 SP, 0 OutRun 2, 2 mixto; -1 ninguno */
/* ficheros propios en la VMU (el fantasma de la CONTRARRELOJ): 0 bien o VE_* (comun/vmuesc.h); bytes leidos o -1 */
int menu_vmu_guarda(const char *nombre, const char *desc, const uint8_t *datos, int n);
int menu_vmu_lee(const char *nombre, uint8_t *buf, int cap);
/* credito del port (PORT BY ARKRETRO): el rotulo y el sello del codigo que lo dibuja; si no cuadran, pantalla fija
   con el aviso y el juego se detiene (al arrancar y al empezar cada carrera; docs/DREAMCAST.md) */
void credito_comprueba(void);
#endif
