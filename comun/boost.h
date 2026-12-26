/*
 * boost.h - el "turbo boost" del Firebird (bandera KIT_SALTO de KIT1): la ley de la barra de carga, la del salto y las
 * zonas donde se puede saltar (SALTO.DAT, tools/salto_zonas.py). DESVIACION pedida (docs/PARIDAD.md "Turbo boost: el
 * salto del Firebird"): el original no tiene nada de esto. Sin la bandera del coche el juego no llama a nada de aqui.
 *
 * Solo cuentas (sin KallistiOS ni estado del juego): se compila tambien en el anfitrion para las pruebas
 * (tools/pruebas/test_boost.py). Unidades del mundo de la fisica (m, m/s, s); el mundo del juego esta estirado: el
 * velocimetro marca v x 3,6 x hud (hud = 0,6276 en todos los coches), es decir, 1 m/s del mundo son 2,26 km/h del HUD.
 *
 * Reglas (pedidas por el usuario):
 *  - la barra (0..1) sube solo derrapando de verdad y no baja sola; llena, un boton lanza el salto;
 *  - el punto mas bajo del coche en la cima queda BOOST_SOBRE m por encima del techo del vehiculo de trafico mas alto
 *    de la carrera (cima = techo + 0,80 m), nunca mas;
 *  - el salto mantiene la velocidad (la del despegue durante todo el vuelo y al aterrizar);
 *  - solo en rectas, nunca en tuneles, nunca fuera de la pista: todo el vuelo dentro de un intervalo de SALTO.DAT.
 */
#ifndef BOOST_H
#define BOOST_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ---- la barra de carga ---- */
#define BOOST_T_LLENA    7.0f      /* s de derrape con la deriva trasera de referencia para llenarla                      */
#define BOOST_DESLIZ_MIN 8.4f      /* grados: por debajo no es un derrape (0x600 de RearGripCtrl: lo que lo mantiene)     */
#define BOOST_DESLIZ_REF 25.0f     /* grados: la deriva que carga a 1 / BOOST_T_LLENA                                     */
#define BOOST_RITMO_MIN  0.80f     /* el ritmo va con la deriva (deriva / REF) entre estos dos factores: 8,75 s con un     */
#define BOOST_RITMO_MAX  1.15f     /* derrape corto (20 grados o menos), 7 s a 25 y 6,1 s desde 28,75                     */
#define BOOST_KMH_CARGA  60.0f     /* km/h del velocimetro: mas despacio no carga (un trompo parado no cuenta)             */
/* un paso de logica de dt s: la carga nueva (0..1; no baja nunca aqui). derrapa = el temporizador de derrape de la
   fisica (event+D36) > 0; desliz = deriva trasera en grados (fis.desliz_grados); kmh = el velocimetro */
float boost_carga_paso(float carga, int derrapa, float desliz, float kmh, float dt);

/* ---- la ley del salto ---- */
#define BOOST_SOBRE      0.80f     /* m sobre el techo mas alto del trafico: el punto mas bajo del coche en la cima       */
#define BOOST_G          15.6f     /* m/s2: la gravedad del salto = 9,81 / hud (el mundo va estirado 1 / 0,6276: una caida
                                      con 9,81 se veria a camara lenta al lado de la velocidad del coche)                 */
#define BOOST_CABECEO    0.11f     /* rad (6,3 grados): morro arriba a un cuarto del vuelo, abajo a tres cuartos          */
#define BOOST_KMH_MIN    100.0f    /* km/h del velocimetro: mas despacio no despega                                       */
#define BOOST_MARGEN_T   0.30f     /* s de carrera tras aterrizar que tambien tienen que caber en la zona ...             */
#define BOOST_MARGEN_M   8.0f      /* ... mas estos metros                                                                */
#define BOOST_ALTO_COCHE 1.27f     /* m: el alto del Firebird (tools/conv_stl_coche.py --alto)                            */
#define BOOST_HOLGURA    0.30f     /* m: lo que tiene que sobrar entre el techo del coche en la cima y la altura libre de
                                      la tabla (que ya lleva otros 0,60 m: tools/salto_zonas.py HOLGURA)                  */
#define BOOST_BORDE      1.3f      /* m: en el aire el centro del coche no se acerca mas al borde de la calzada           */
#define BOOST_LATERAL    1.5f      /* m/s: lo que deja mover el volante de lado en el aire                                */
#define BOOST_CORRIGE    4.0f      /* m/s: lo mas deprisa que se lleva el coche hacia dentro si despego cerca del borde   */
#define BOOST_T_ENDEREZA 0.25f     /* s: constante con la que el rumbo y la deriva se alinean con la carretera en el aire  */
#define BOOST_ANG_MAX    0.14f     /* rad (8 grados): la deriva (carroceria cruzada) como mucho para poder despegar       */
#define BOOST_RUMBO_MAX  0.06f     /* rad (3,4 grados): el angulo de la velocidad con la carretera como mucho (a 128 m/s son
                                      7,7 m/s de lado: 1,9 m hasta que el vuelo lo endereza, dentro del pasillo)          */

/* cima (m, el punto mas bajo del coche) y tiempo de vuelo (s) para un trafico cuyo techo mas alto esta a `techo` m:
   cima = techo + BOOST_SOBRE; parabola h(t) = 4 cima u (1 - u) con u = t / T y T = sqrt(8 cima / BOOST_G) */
float boost_cima(float techo);
float boost_tiempo(float cima);
/* metros de pista que necesita el vuelo a v m/s: v x (T + BOOST_MARGEN_T) + BOOST_MARGEN_M */
float boost_distancia(float v, float t_vuelo);
/* altura del punto de apoyo (las ruedas, sin cabeceo) y cabeceo (rad, + morro arriba) en la fraccion u (0..1) del vuelo */
float boost_altura(float cima, float u);
float boost_cabeceo(float u);
/* el punto mas bajo del coche: la altura menos lo que baja el extremo con el cabeceo (medio = mitad del largo, m) */
float boost_bajo(float h, float cabeceo, float medio);

/* el vuelo: fase 0 en el suelo, 1 volando (la parabola), 2 cayendo tras un golpe en el aire (caida libre desde donde
   estaba, con la fisica normal del juego), 3 apoyado en el techo de un vehiculo o cayendo de el (sin fisica, como la
   parabola: la velocidad del despegue se conserva). El APOYO: si al bajar el coche tiene debajo un vehiculo (su huella
   solapa en planta) y la parabola lo llevaria por debajo de su techo, el techo hace de suelo: el coche se queda a esa
   altura (lo roza) mientras lo tenga debajo y cae, con la misma gravedad, al librarlo. Asi no hay golpe ni separacion
   de golpe (antes el choque normal lo sacaba de la caja 3-10 m en un paso) y la altura es continua */
#define BOOST_ROCE       0.05f     /* m: lo que queda el punto mas bajo del coche sobre el techo en el que se apoya        */
#define BOOST_APOYO_VENT 0.60f     /* m: un techo cuenta como apoyo si el coche esta por encima de el a menos de esto (lo
                                      mas que baja en un paso son 0,21 m: 12,8 m/s a 60 pasos por segundo)                */
#ifndef BOOST_APOYO_T               /* (las pruebas lo acortan para ver la retirada del apoyo)                             */
#define BOOST_APOYO_T    2.0f      /* s apoyado como mucho en un vuelo (el trafico va a 27,7 m/s y el coche despega a mas
                                      de 44: librar 22 m de camion y coche lleva 1,4 s como mucho)                        */
#endif
typedef struct {
    int   fase;
    float t, T, cima;       /* tiempo de vuelo transcurrido y total, cima                                               */
    float h, vh, cab;       /* altura, velocidad vertical y cabeceo de ahora                                           */
    float v;                /* la velocidad del despegue (m/s): la del vuelo entero y la del aterrizaje               */
    float t_apoyo;          /* s que lleva apoyado en techos en este vuelo                                             */
    int   apoyado;          /* 1 en el paso en que el techo lo sostiene                                                */
    float pliegue;          /* (fase 4) 0 ruedas verticales .. 1 horizontales                                         */
    int   baja;             /* (fase 4) aterrizando: ya no sube                                                       */
} boost_vuelo_t;
void boost_despega(boost_vuelo_t *b, float cima, float v);
/* un paso de dt s. apoyo: la altura minima del punto de apoyo en este paso (0: la calzada; si no, el techo que tiene
   debajo + BOOST_ROCE + lo que baja el extremo con el cabeceo). Devuelve 1 en el paso en que toca la calzada (fase
   vuelve a 0, h = 0) */
int  boost_vuelo_paso(boost_vuelo_t *b, float dt, float apoyo);
/* un golpe en el aire: de la parabola (o del apoyo) a la caida libre con fisica (fase 2), con la velocidad vertical
   que llevaba si bajaba */
void boost_golpe(boost_vuelo_t *b);
/* T incluye el tramo horizontal en la cima; crucero se mide en segundos. */
int boost_vuelo_crucero(boost_vuelo_t *b, float dt, float apoyo, float crucero);
/* s que tarda en llegar a la calzada en caida libre desde la altura h con la velocidad vertical vh */
float boost_t_caida(float h, float vh);
/* la caja de A solapa en planta con la de B alargada m metros por delante y por detras. Centros (ax, ay) y (bx, by) en
   el plano del mundo (x a la derecha, y adelante), rumbos en rad (+ a la derecha) y cajas como las de or2_forma_t
   (x0, alto, z0, x1, -, z1 en ejes del coche: x a la derecha, z hacia atras; x0 >= x1, z0 >= z1). Las esquinas de A
   en los ejes de B y su envolvente contra la caja de B: exacto con A alineado con B; girado, algo de mas (se apoya
   un instante antes). m cubre lo que avanza la huella en un paso: el apoyo se decide un paso antes de usarlo */
int boost_solapa(float ax, float ay, float ra, const float *ca, float bx, float by, float rb, const float *cb, float m);

/* ---- Hover Conversion: el vuelo largo del DeLorean (KIT_DELOREAN; docs/DELOREAN.md). Fase 4: sube a la altura
   objetivo (la cima, o menos si algo por encima lo limita: VUELO.DAT), vuela BOOST_HOVER_T s siguiendo la carretera con
   la velocidad del despegue y aterriza. Las ruedas se pliegan en BOOST_HOVER_PLIEGA s al despegar y se despliegan antes
   de tocar: hasta tenerlas verticales no baja de pliegue x BOOST_HOVER_VZ x BOOST_HOVER_PLIEGA m. El Firebird no pasa
   por aqui ---- */
#define BOOST_HOVER_T      20.0f   /* s de vuelo (de despegar a tocar)                                                     */
#define BOOST_HOVER_VZ     4.0f    /* m/s: lo mas deprisa que sube o baja                                                  */
#define BOOST_HOVER_PLIEGA 0.7f    /* s: plegar o desplegar las ruedas                                                     */
#define BOOST_HOVER_MIN    0.35f   /* m: la altura mas baja en vuelo (con algo muy bajo encima: rozando la calzada)        */
#define BOOST_HOVER_BORDE  2.0f    /* m: el centro del coche va a esto del borde de la calzada (VUELO.DAT cuenta lo que hay
                                      encima de la calzada menos 1,0 m por lado: tools/salto_zonas.py VUELO_BORDE)        */
#define BOOST_HOVER_ANTE   1.5f    /* s de vuelo por delante en los que se mira la altura libre (para bajar antes)         */
#define BOOST_T_REBUFO     10.0f   /* s de rebufo (el del HUD) que llenan la barra del DeLorean; se suma al derrape        */
void boost_hover_despega(boost_vuelo_t *b, float cima, float v);
/* un paso de dt s. objetivo: la altura a la que tiene que ir (ya con lo de delante); apoyo: como boost_vuelo_paso;
   baja: 1 para empezar a aterrizar ya (meta, union, tiempo agotado). Devuelve 1 al tocar la calzada */
int  boost_hover_paso(boost_vuelo_t *b, float dt, float objetivo, float apoyo, int baja);
/* 1 si a la altura h tiene que empezar a bajar (a BOOST_HOVER_VZ, desplegando) para tocar en t_resto s */
int  boost_hover_hay_que_bajar(float h, float t_resto);
/* la barra con el rebufo: rebufo = 1 con el rotulo "Rebufo" del HUD (fis.rebufo > 0,18 y deriva pequena) */
float boost_carga_rebufo(float carga, int rebufo, float kmh, float dt);

/* VUELO.DAT ('VLO1': tools/salto_zonas.py --vuelo): por etapa, tramos (u16 primer punto, u8 puntos - 1, u8 decimetros) */
typedef struct { const uint8_t *d; uint32_t tam, n; float tope, paso; } boost_libre_t;
int   boost_libre_abre(boost_libre_t *l, const void *d, uint32_t tam);
/* la altura libre mas baja sobre la calzada en [s, s + largo] (m desde el principio de la etapa); tope si nada */
float boost_libre(const boost_libre_t *l, int seg, float s, float largo);

/* ---- las zonas (SALTO.DAT 'SLT1': tools/salto_zonas.py) ---- */
typedef struct { const uint8_t *d; uint32_t tam, n; float libre; } boost_zonas_t;
/* 0 bien (d debe seguir vivo); -1 no es SLT1 o esta roto */
int  boost_zonas_abre(boost_zonas_t *z, const void *d, uint32_t tam);
/* 1 si el tramo [s, s + largo] (m desde el principio de la etapa SEGnn) cabe entero en un intervalo de la etapa */
int  boost_zona(const boost_zonas_t *z, int seg, float s, float largo);
/* metros de zona de la etapa e intervalos (para el registro) */
float boost_zona_metros(const boost_zonas_t *z, int seg, int *n);

/* ---- el pasillo: la calzada en las franjas de la colision de un punto de la ruta ---- */
#define BOOST_CARRETERA 0x00F00002u   /* materiales de calzada (1 << indice): asfalto 1, tablero 20 / 21, LASV 22, nieve 23 */
/* franjas: nb pares (desvio donde empieza, material) de izquierda a derecha, lim_der el limite derecho. Devuelve 1 y
   [xa, xb] = la tira seguida de franjas de calzada que contiene el desvio x; 0 si x no esta sobre calzada */
int  boost_calzada(const float *franjas, int nb, float lim_der, float x, float *xa, float *xb);
/* (DeLorean, ronda 13) la superficie bajo una rueda: en el vuelo largo (fase 4), siempre el asfalto liso (bandera 2:
   ni la frenada ni el agarre de fuera de pista, ni polvo, ni la tierra), dentro o fuera de la calzada; si no, sup */
uint32_t boost_sup_vuelo(int fase, uint32_t sup);

#ifdef __cplusplus
}
#endif
#endif
