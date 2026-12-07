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

/* el vuelo: fase 0 en el suelo, 1 volando (la parabola), 2 cayendo (tras un golpe en el aire: caida libre desde donde
   estaba, sin cabeceo) */
typedef struct {
    int   fase;
    float t, T, cima;       /* tiempo de vuelo transcurrido y total, cima                                               */
    float h, vh, cab;       /* altura, velocidad vertical y cabeceo de ahora                                           */
    float v;                /* la velocidad del despegue (m/s): la del vuelo entero y la del aterrizaje               */
} boost_vuelo_t;
void boost_despega(boost_vuelo_t *b, float cima, float v);
/* un paso de dt s; devuelve 1 en el paso en que toca el suelo (fase vuelve a 0, h = 0) */
int  boost_vuelo_paso(boost_vuelo_t *b, float dt);
/* un golpe en el aire: de la parabola a la caida libre (BOOST_G), con la velocidad vertical que llevaba si bajaba */
void boost_golpe(boost_vuelo_t *b);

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

#ifdef __cplusplus
}
#endif
#endif
