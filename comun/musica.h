#ifndef MUSICA_H
#define MUSICA_H
/* ALL I WANT (Crazy Taxi): tema 28 del selector (una tarjeta mas en la lista 2); su pista es MUS67.ADP (sin avance:
   en el selector suena entera). La conversion tema -> pista la hacen musica_pista_tema / musica_tema_pista (abajo), no
   musica_pon: la pista 28 es la del final de la recreativa (fin.c) y tiene que seguir siendo MUS28.ADP */
#define MUSICA_TEMA_ALL_I_WANT 28
#define MUSICA_PISTA_ALL_I_WANT 67
void musica_inicia(void);
int musica_pon(int n);              /* MUSn.PCM desde el principio (en bucle) */
int musica_pon_una(int n);          /* lo mismo, una sola vez (sin bucle) */
void musica_para(void);
void musica_poll(void);             /* una vez por cuadro */
void musica_pausa_lectura(int p);   /* deja libre el GD (cargas) */
void musica_nivel(float n);         /* volumen de la musica 0..1 (opcion de musica / 10, 0x100210 del original) */
/* Tema de mas del selector (SPLASH WAVE REMASTER de SUPNEO, tools/menu_musica.py; docs/PARIDAD.md "Tarjeta SPLASH
   WAVE REMASTER"): en la clasica el tema 28; en el Mod taxi el 29, la tarjeta de detras de ALL I WANT (la 14.a de la
   lista 2), solo si MENU.DAT la lleva (MUSICA_MARCA_EXTRA en el primer campo libre de la pantalla MUSICA2 de MNU1;
   tools/menu_musica.py la pone detras de ALL I WANT con la marca 'SWR2'). Sus pistas no son las del original (la 28 es
   la del final de la recreativa y la 61 = 0x21 + 28 la de los resultados de OUTRUN2SP): MUS70.ADP el tema y MUS71.ADP
   el avance */
#define MUSICA_TEMA_EXTRA 29
#define MUSICA_PISTA_EXTRA 70
#define MUSICA_AVANCE_EXTRA 71
#define MUSICA_MARCA_EXTRA 0x32525753u     /* 'SWR2' (detras de ALL I WANT; 'SWR1' es la de la clasica, en el 28) */
/* Otro tema de mas en el Mod (tools/menu_tema.py; docs/PARIDAD.md "Tarjeta KNIGHT RIDER"): el 30, la tarjeta 15 de la
   lista 2, detras de la de arriba, solo si MENU.DAT lleva tambien su marca ('TM15' en el segundo campo libre de
   MUSICA2). MUS72.ADP el tema y MUS73.ADP el avance. Siempre libre, para cualquier coche */
#define MUSICA_TEMA_EXTRA2 30
#define MUSICA_PISTA_EXTRA2 72
#define MUSICA_AVANCE_EXTRA2 73
#define MUSICA_MARCA_EXTRA2 0x35314D54u    /* 'TM15' */
/* (DeLorean, ronda 5) la tarjeta 16 de la lista 2, detras de la 15: tema 31, MUS74.ADP y avance MUS75.ADP, marca 'TM16'
   en el tercer campo libre de MUSICA2 (tools/menu_tema.py --sitio 15) */
#define MUSICA_TEMA_EXTRA3 31
#define MUSICA_PISTA_EXTRA3 74
#define MUSICA_AVANCE_EXTRA3 75
#define MUSICA_MARCA_EXTRA3 0x36314D54u    /* 'TM16' */
/* (Ecto-1, ronda 2) la tarjeta 17 de la lista 2, detras de la 16: tema 32, MUS76.ADP y avance MUS77.ADP, marca 'TM17'
   en el cuarto campo libre de MUSICA2 (tools/menu_tema.py --sitio 16) */
#define MUSICA_TEMA_EXTRA4 32
#define MUSICA_PISTA_EXTRA4 76
#define MUSICA_AVANCE_EXTRA4 77
#define MUSICA_MARCA_EXTRA4 0x37314D54u    /* 'TM17' */
/* (Rev 2.15.52) la tarjeta 18 de la lista 2, detras de la 17: tema 33, MUS78.ADP y avance MUS79.ADP (la cancion del
   usuario, tools/menu_tema.py --sitio 17), marca 'RC33' en el primer campo libre de MUSICA1; con ella el selector tiene la
   seccion RETROCARS (comun/menu.c MUSICA_RETROCARS) */
#define MUSICA_TEMA_EXTRA5 33
#define MUSICA_PISTA_EXTRA5 78
#define MUSICA_AVANCE_EXTRA5 79
#define MUSICA_MARCA_RC 0x33334352u        /* 'RC33' */
/* (Rev 2.15.64) la tarjeta 19, detras de la 18: tema 34, MUS80.ADP y avance MUS81.ADP (otra cancion del usuario, COASTAL
   DRIVE-A, tools/menu_tema.py --sitio 18), marca 'RC34' en el segundo campo libre de MUSICA1: la sexta de la seccion RETROCARS */
#define MUSICA_TEMA_EXTRA6 34
#define MUSICA_PISTA_EXTRA6 80
#define MUSICA_AVANCE_EXTRA6 81
#define MUSICA_MARCA_RC2 0x34334352u       /* 'RC34' */
/* (Rev 2.15.71) la tarjeta 20, detras de la 19: tema 35, MUS82.ADP y avance MUS83.ADP (otra cancion del usuario, PULSE BLOSTE
   KNIGHT, tools/menu_tema.py --sitio 19), marca 'RC35' en el tercer campo libre de MUSICA1: la septima de la seccion RETROCARS */
#define MUSICA_TEMA_EXTRA7 35
#define MUSICA_PISTA_EXTRA7 82
#define MUSICA_AVANCE_EXTRA7 83
#define MUSICA_MARCA_RC3 0x35334352u       /* 'RC35' */
/* (Rev 2.15.79) la tarjeta 21, detras de la 20: tema 36, MUS84.ADP y avance MUS85.ADP (la cancion de BlostKira Bike, del usuario:
   KANEDABLOST, tools/menu_tema.py --sitio 20), marca 'RC36' en el cuarto y ultimo campo libre de MUSICA1: la octava de la seccion */
#define MUSICA_TEMA_EXTRA8 36
#define MUSICA_PISTA_EXTRA8 84
#define MUSICA_AVANCE_EXTRA8 85
#define MUSICA_MARCA_RC4 0x36334352u       /* 'RC36' */
#define MUSICA_ES_EXTRA(k) ((unsigned)((k) - MUSICA_TEMA_EXTRA) <= MUSICA_TEMA_EXTRA8 - MUSICA_TEMA_EXTRA)   /* con tarjeta y avance propios (29..36) */
int musica_pista_tema(int k);       /* pista de carrera del tema k del selector (k; el 28, la 67; el 29, la 70; el 30, la 72) */
int musica_avance_tema(int k);      /* pista del avance del tema k (0x21 + k; el 29, la 71; el 30, la 73; el 28 no tiene) */
int musica_tema_pista(int n);       /* al reves (la 67: el 28; la 70: el 29; la 72: el 30) */
#endif
