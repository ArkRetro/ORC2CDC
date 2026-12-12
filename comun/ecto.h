/*
 * ecto.h - la "caza" del Ecto-1 (OutRun RetroCars; DESVIACION pedida, docs/ECTO1.md): con el claxon, se abre la
 * puerta delantera derecha, el copiloto asoma y lanza un rayo al coche de trafico mas cercano por delante; el coche
 * se acerca parpadeando y desaparece ("cazado"); el premio es un aceleron (comun/turbo_taxi.c) y 10 s con las luces
 * del techo a pleno, durante los que no se puede volver a cazar.
 *
 * Aqui solo la ley (sin nada de la consola: se prueba en el anfitrion, tools/c/prueba_ecto.c): la eleccion del
 * objetivo y la maquina de estados con sus tiempos. demo/main.c pone el trafico, el dibujo y el aceleron.
 */
#ifndef ECTO_H
#define ECTO_H

#ifdef __cplusplus
extern "C" {
#endif

#define ECTO_ALCANCE 480.0f     /* m, como mucho, del coche al objetivo (ronda 3: 60 -> 90 -> 480: con el binario de entrega,
                                   en PALM el trafico nace a ~400 m y casi nunca queda a menos de 90; el mas cercano gana) */
#define ECTO_CERCA   90.0f      /* m: hasta aqui el rayo dura ECTO_T_RAYO; mas lejos, algo mas (ecto_t_rayo) */
#define ECTO_CONO    0.43633f   /* rad (25 grados) a cada lado del morro */
#define ECTO_MINIMO  3.0f       /* m por delante, como poco (el que ya esta encima no vale) */
#define ECTO_T_ABRE  0.25f      /* s: la puerta se abre */
#define ECTO_T_SALE  0.30f      /* s: el asiento del copiloto sale por el hueco */
#define ECTO_T_RAYO  1.00f      /* s: el rayo arrastra al coche (hasta ECTO_CERCA m; ecto_t_rayo) */
#define ECTO_T_RAYO_MAX 2.50f   /* s: el rayo mas largo (desde ECTO_ALCANCE) */
#define ECTO_T_ENTRA 0.30f      /* s: el asiento vuelve a entrar */
#define ECTO_T_CIERRA 0.25f     /* s: la puerta se cierra */
#define ECTO_T_PREMIO 10.0f     /* s: luces a pleno y sin poder cazar */

typedef struct {
    int   fase;         /* 0 listo o en el premio, 1 abre la puerta, 2 sale el asiento, 3 rayo y arrastre, 4 entra
                           el asiento, 5 cierra la puerta (ronda 3: en este orden estricto) */
    float t;            /* tiempo de la fase (s) */
    float puerta;       /* 0 cerrada .. 1 abierta del todo */
    float asiento;      /* 0 dentro .. 1 fuera del todo */
    int   hecho;        /* la caza de esta secuencia llego a su fin (el premio se da al cerrar la puerta) */
    int   acelera;      /* 1 solo en el paso en que la puerta se cierra tras cazar: el aceleron y el premio */
    float t_rayo;       /* s que dura la fase 3 (ECTO_T_RAYO; demo/main.c la alarga con la distancia: ecto_t_rayo) */
    float arrastre;     /* 0 .. 1: lo que el objetivo lleva recorrido hacia el coche (suavizado) */
    float premio;       /* s que quedan de premio (0: se puede cazar) */
    int   objetivo;     /* plaza del coche objetivo (-1: ninguno) */
    int   cazado;       /* 1 solo en el paso en que el coche llega: quitarlo de la carretera */
    int   cazas;        /* cuenta (diagnostico) */
} ecto_t;

void ecto_inicia(ecto_t *e);

/* el objetivo entre n candidatos: rel[i] = {x a la derecha, z por delante} en m, en el marco del coche; vale[i] != 0
   si se puede cazar (trafico normal, entero); demo/main.c lo da en el marco de la carretera (x de lado, z por la ruta).
   El mas cercano por delante dentro del cono y del alcance; -1 si no hay. */
int ecto_elige(const float (*rel)[2], const unsigned char *vale, int n);

/* un paso (dt en s; no se llama en pausa). boton: el claxon se acaba de pulsar; objetivo: el de ecto_elige en este
   paso (solo se mira si se puede cazar). Devuelve 1 si empieza una caza. */
int ecto_paso(ecto_t *e, int boton, int objetivo, float dt);

/* el objetivo ya no esta (se fue de la escena, lo cerro el juego): se recoge sin premio */
void ecto_pierde(ecto_t *e);

/* lo que dura el rayo para un objetivo a d m por la ruta: ECTO_T_RAYO hasta ECTO_CERCA, y luego crece hasta
   ECTO_T_RAYO_MAX en ECTO_ALCANCE (el coche llega de lejos sin cruzar la pantalla de golpe) */
float ecto_t_rayo(float d);

/* 1 si ahora se podria cazar (para un aviso en el HUD) */
int ecto_listo(const ecto_t *e);

#ifdef __cplusplus
}
#endif

#endif
