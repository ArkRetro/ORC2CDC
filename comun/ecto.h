/*
 * ecto.h - la "caza" del Ecto-1 (OutRun RetroCars; DESVIACION pedida, docs/ECTO1.md): con el claxon, se abre la
 * puerta de atras derecha (Rev 2.15.36; antes la delantera; Rev 2.15.37: corredera), el copiloto sale con su asiento y lanza un rayo al coche
 * de trafico mas cercano por delante; el coche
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
#define ECTO_PUERTA_U1 0.40f    /* (Rev 2.15.37) la puerta corredera: hasta aqui (de puerta 0..1) sale hacia fuera y la
                                   copiloto pasa atras; desde aqui se desliza hacia atras (ecto_tramo; demo/main.c) */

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
/* (Rev 2.15.37) de 0 a 1 mientras u va de a a b, suave (smoothstep); fuera, 0 o 1: los tramos de la puerta corredera */
float ecto_tramo(float u, float a, float b);

/* ---- (Rev 2.15.34) la guia del aceleron: pedido del usuario, "que con la aceleracion el ecto 1 no se salga de pista
   como ocurre con el Pontiac firebird". Como el vuelo del turbo boost (demo/main.c boost_vuela) pero en el suelo y con
   la fisica corriendo: mientras empuja el aceleron de la caza, el rumbo y la deriva se van hacia la carretera, el volante
   solo mueve el coche de lado (ECTO_GUIA_LATERAL m/s) y el desvio se queda en el pasillo [x_lo, x_hi] (la calzada menos
   ECTO_GUIA_BORDE, recalculada por delante a lo largo de la ruta en demo/main.c ecto_guia_pasillo). Sin derrape. Al
   acabar, el peso de la guia baja en ECTO_GUIA_T_SUELTA s y el control vuelve a la fisica sin tiron ---- */
#define ECTO_ACELERON       1.18f   /* el objetivo del aceleron: la punta x 1,18 (301 -> 355 km/h de velocimetro con la
                                       fisica del 512 BB; el del taxi, 400: +33 %). Un coche de 6,3 m de 1959 con guia */
#define ECTO_GUIA_BORDE     1.6f    /* m: el centro del coche no se acerca mas al borde de la calzada (medio ancho 1,03 m
                                       mas 0,57 de holgura para la zaga, de 6,3 m: el Firebird en el aire, 1,3) */
#define ECTO_GUIA_BORDE_LIM 2.4f    /* m: sin calzada detectable (ficheros sin franjas, union, bifurcacion), del limite
                                       transitable (el muro o el vacio) */
#define ECTO_GUIA_LATERAL   4.0f    /* m/s: lo que mueve el volante de lado (un carril de 3,5 m en 0,9 s, para esquivar el
                                       trafico, que se acerca a ~70 m/s; el Firebird en el aire, 1,5) */
#define ECTO_GUIA_ZONA      0.20f   /* zona muerta del volante (la del mando del original es 0,25) */
#define ECTO_GUIA_CORRIGE   8.0f    /* m/s: lo mas deprisa que se lleva el coche hacia dentro si queda fuera del pasillo (o si
                                       el pasillo se estrecha por delante: 8 m en ECTO_GUIA_ANTE) */
#define ECTO_GUIA_T_ENDEREZA 0.30f  /* s: constante con la que el rumbo y la deriva se alinean con la carretera */
#define ECTO_GUIA_ANTE      1.00f   /* s de camino por delante en los que se mira el pasillo (a 157 m/s, 157 m, 40 puntos) */
#define ECTO_GUIA_T_SUELTA  0.75f   /* s: del todo guiado al control normal, sin tiron */
#define ECTO_GUIA_ANCHO_MIN 1.0f    /* m: un pasillo mas estrecho no vale (se corta el aceleron) */

#define ECTO_GUIA_PREVE     6.0f    /* (Rev 2.15.42) m/s: el pasillo de cada punto por delante se ensancha esto por s de
                                       camino que falta (lo que el coche aun puede moverse de lado hasta alli): asi un
                                       desplazamiento de la calzada se nota antes y el borde del pasillo no salta (4,9 m
                                       fuera en la 2.15.34); menos que ECTO_GUIA_CORRIGE */
#define ECTO_GUIA_HUECO     2.8f    /* (Rev 2.15.42) m de lado entre el centro del coche y el de uno de trafico para pasar
                                       limpio (medio ancho 1,03 + 1,25 de un camion + holgura) */

/* (Rev 2.15.42) la guia es comun al aceleron del taxi, del Firebird y del Ecto-1 (demo/main.c: mientras turbo_taxi
   empuja o cae, con cualquier coche de turbo_taxi_es) */
typedef struct {
    float peso;         /* 0 control normal .. 1 del todo guiado */
    float x_lo, x_hi;   /* el pasillo de este paso */
    float lateral;      /* (Rev 2.15.66) m/s que mueve el volante de lado; 0: ECTO_GUIA_LATERAL */
    float aparta;       /* (Rev 2.15.42) -1..1: el volante que la guia anade para ir al hueco libre del trafico */
} ecto_guia_t;

/* el peso nuevo: con on, 1 en seguida; sin el, baja a 0 en ECTO_GUIA_T_SUELTA s */
float ecto_guia_peso(float peso, int on, float dt);

/* un paso: x (desvio), a (angulo de la velocidad con la carretera) y d (deriva) del coche. a_libre y d_libre son los
   de la fisica en este paso (lo que haria sin guia); v la velocidad (m/s), giro -1..1 (+ derecha). Con peso 1, a y d
   tienden a 0 y x se mueve con giro x ECTO_GUIA_LATERAL dentro del pasillo; con peso entre 0 y 1, la mezcla (y el
   pasillo sigue). Fuera del pasillo, vuelve a ECTO_GUIA_CORRIGE m/s como mucho */
void ecto_guia_paso(const ecto_guia_t *g, float *x, float *a, float *d, float a_libre, float d_libre, float v, float giro, float dt);

#ifdef __cplusplus
}
#endif

#endif
