/*
 * vaina.h - la vaina de carreras de OutRun RetroCars (Rev 2.15.45; DESVIACION pedida, docs/VAINA.md).
 *
 * Hibrido pedido por el usuario entre Star Wars Racer y OutRun: la fisica de carretera es la de OutRun del port
 * (comun/or2_fisica.c: agarre, radio de giro y derrape) con algo mas de agarre; los dos motores son el "coche" fisico
 * y la cabina va colgada de los cables: un cuerpo aparte, unido a los motores por un muelle amortiguado (pendulo de
 * dos grados de libertad: el giro alrededor de la bisagra entre las toberas, que la lleva de lado, y la guinada propia
 * sobre su centro). Al girar a la izquierda la cabina se va a la derecha (hacia fuera) y vuelve con un vaiven
 * amortiguado. Es solo visual: la colision y la carretera siguen siendo las de los motores.
 *
 * Aqui solo la ley, sin nada de la consola (se prueba en el anfitrion: tools/c/prueba_vaina.c); demo/main.c pone el
 * coche, el dibujo, la camara y el HUD.
 */
#ifndef VAINA_H
#define VAINA_H

#ifdef __cplusplus
extern "C" {
#endif

/* el marco comun de las dos vainas (tools/vaina_comun.py; metros, x derecha, y arriba, z atras) */
#define VAINA_MOTOR_X   0.86f
#define VAINA_MOTOR_Y   0.80f
#define VAINA_MOTOR_Z0 -2.70f
#define VAINA_MOTOR_Z1  1.00f
#define VAINA_CABINA_Z  3.55f
#define VAINA_CABINA_Y  0.66f
#define VAINA_BISAGRA_Y 0.80f
#define VAINA_BISAGRA_Z 1.00f
#define VAINA_CABLE_MX  0.66f   /* el cable en el motor: (+-0,66, 0,84, 0,92) */
#define VAINA_CABLE_MY  0.84f
#define VAINA_CABLE_MZ  0.92f
#define VAINA_CABLE_CX  0.44f   /* y en la cabina: (+-0,44, 0,84, 2,62) */
#define VAINA_CABLE_CY  0.84f
#define VAINA_CABLE_CZ  2.62f
#define VAINA_ARCO_X    0.42f   /* (Rev 2.15.46) el arco de energia: de la cara interior de un motor a la del otro */
#define VAINA_ARCO_Z   -1.24f   /* (Rev 2.15.47: en la faja naranja de la de serie, a 1,46 m de la toma; antes -1,60) */
#define VAINA_FLAP_MAX  0.611f  /* (Rev 2.15.47) rad que se abre el freno aerodinamico de cada motor (60 grados; 2.15.49: 35) */
#define VAINA_T_FLAP    0.10f   /* s: su constante de tiempo */
#ifndef VAINA_HUECO_85
#define VAINA_HUECO_85 1        /* (Rev 2.15.55) el hueco cabina-propulsores un 15 % menos (x 0,85 sobre el de la 2.15.49); 0 = el de la 2.15.49-54 */
#endif
#ifndef VAINA_HUECO_72
#define VAINA_HUECO_72 1        /* (Rev 2.15.59) otro 15 % menos (x 0,85 x 0,85 = 0,7225 sobre el de la 2.15.49): ~1,07 m la del disco; 0 = el de la 2.15.55-58 */
#endif
#if VAINA_HUECO_85 && VAINA_HUECO_72
#define VAINA_CABINA_CERCA (0.70f * 0.85f * 0.85f) /* (Rev 2.15.59) 1,26 -> ~1,07 m la del disco */
#elif VAINA_HUECO_85
#define VAINA_CABINA_CERCA (0.70f * 0.85f) /* (Rev 2.15.55) 2,11 -> 1,26 m la del disco (1,48 en la 2.15.49-54) */
#else
#define VAINA_CABINA_CERCA 0.70f /* (Rev 2.15.49) el hueco en z entre las toberas y el morro de la cabina, x esto (solo se recoloca) */
#endif

/* el pendulo: th'' = -W0^2 th - 2 Z0 W0 th' - KC a_lat / L (a_lat: la aceleracion lateral de los motores, + derecha) */
#define VAINA_L        (VAINA_CABINA_Z - VAINA_BISAGRA_Z)   /* 2,55 m de la bisagra al centro de la cabina */
#define VAINA_W0        6.0f    /* rad/s: ~0,95 Hz */
#define VAINA_Z0        0.32f   /* amortiguamiento: la vuelta deja ~1,5 vaivenes visibles */
#define VAINA_KC        0.24f   /* las curvas de OutRun a 300 km/h dan 30-50 m/s2: con 0,40, 0,17 rad (10 grados, 0,44 m); (2.15.49) x 0,6: el balanceo, un 40 % menos */
#define VAINA_KC_DERRAPE 1.6f   /* en el derrape, KC x esto */
#define VAINA_TH_MAX    0.228f  /* rad (13,2 grados; 22 hasta la 2.15.48): tope blando, nunca atraviesa los motores */
#define VAINA_W1        8.0f    /* la guinada propia: ph'' = -W1^2 ph - 2 Z1 W1 ph' - K1 (d giro / dt) */
#define VAINA_Z1        0.40f
#define VAINA_K1        0.05f
#define VAINA_PH_MAX    0.17f
#define VAINA_K_MUNDO   0.40f   /* peso de la lateral de la trayectoria */
#define VAINA_K_GIRO   36.0f   /* m/s2 equivalentes del volante a fondo a 290 km/h (80 m/s) */
#define VAINA_A_SAT     60.0f   /* m/s2: la lateral se satura suave (tanh) por encima */
#define VAINA_T_ALAT    0.08f   /* s: filtro de la aceleracion lateral */
#define VAINA_TILT_GIRO 0.20f   /* rad de inclinacion de los motores con el volante a fondo (solo visual) */
#define VAINA_TILT_MAX  0.30f
#define VAINA_T_TILT    0.12f

/* la pared blanda del borde: dentro de VAINA_ZONA_0 + VAINA_ZONA_V v m del borde del pasillo el rumbo de la
   velocidad se lleva hacia dentro, mas fuerte cuanto mas cerca y mas deprisa */
#define VAINA_ZONA_0    1.0f
#define VAINA_ZONA_V    0.012f  /* m por m/s */
#define VAINA_PARED_K0  1.4f    /* rad/s de giro hacia dentro al entrar en la zona */
#define VAINA_PARED_K1  4.0f    /* rad/s mas en el borde del pasillo */
#define VAINA_PARED_A0  0.03f   /* rad: rumbo hacia dentro que busca al entrar */
#define VAINA_PARED_A1  0.09f   /* y en el borde */

/* el turbo de 20 s: la barra se carga con el tiempo, al trazar bien y con el rebufo */
#define VAINA_CARGA_T     70.0f  /* s para llenarla solo con el tiempo */
#define VAINA_CARGA_LINEA 28.0f  /* s mas por trazar bien (sin derrape, sin muro, en el asfalto, deprisa) */
#define VAINA_CARGA_REB    7.0f  /* s mas con el rebufo */

typedef struct {
    float th, w;        /* la cabina alrededor de la bisagra: angulo (rad, + a la derecha) y su velocidad */
    float ph, wp;       /* su guinada propia sobre el centro (rad) */
    float alat;         /* aceleracion lateral de los motores filtrada (m/s2, + derecha) */
    float hv, wv;       /* rumbo de la velocidad del paso anterior (rad) y su giro filtrado (rad/s) */
    int   hv_ok;
    float tilt;         /* inclinacion visual de los motores (rad, + a la derecha) */
} vaina_pend_t;

void vaina_pend_inicia(vaina_pend_t *p);
/* un paso: rumbo de la velocidad (rad, + derecha), v (m/s), volante (-1..1), derrape (0/1) y dt (s) */
void vaina_pend_paso(vaina_pend_t *p, float rumbo, float v, float giro, int derrape, float dt);
/* desplazamiento lateral de la cabina (m, + derecha) */
float vaina_lateral(const vaina_pend_t *p);
/* la pared blanda: x del coche, pasillo [lo, hi], v (m/s), a (rumbo de la velocidad respecto a la carretera, rad,
   + derecha) y dt: el giro (rad) que hay que dar al rumbo en este paso (0 fuera de la zona) */
float vaina_pared(float x, float lo, float hi, float v, float a, float dt);
/* la carga del turbo (0..1) tras dt s */
float vaina_carga(float carga, float dt, int linea, int rebufo);

#ifdef __cplusplus
}
#endif

#endif
