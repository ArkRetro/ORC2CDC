/*
 * or2_fisica.h - Reimplementacion C99 (solo float) del manejo de los coches
 * de OutRun 2006 Coast 2 Coast, a partir de la decompilacion C++ del PC
 * (src/driving) y de la tabla de parametros por coche del ELF de PS2.
 *
 * Modelo: plano de guinada (2D). Cuatro ruedas con el modelo de neumatico
 * del juego (fuerza lateral "deadbeat", circulo de friccion suavizado),
 * transmision automatica real (embrague, cortes de cambio, limitador),
 * y las capas arcade del original: RearGripCtrl, SlipAngleCtrl,
 * CorneringCtrl (bicicleta cinematica), CalcPlBody_2nd (mezcla, limitador
 * de fuerza, ass_compulsive_move) y la supresion de arrastre en derrape.
 *
 * Convenciones del API (exterior):
 *   - angulos en radianes, positivo = giro a la DERECHA (horario visto
 *     desde arriba). Internamente se usa la convencion del PC (+ = izquierda).
 *   - velocidad en m/s "del mundo del juego". OJO: el mundo de OR2 esta
 *     escalado; el velocimetro muestra v*3.6*P[0x2438] (aprox 0.63), ver
 *     campo velocidad_hud.
 *   - El paso interno es fijo a 60.2 Hz (como el original, cuyo modelo de
 *     neumatico es "deadbeat" para ese paso). or2_paso acumula dt.
 *
 * No contiene datos del juego: la tabla se carga en tiempo de ejecucion.
 */
#ifndef OR2_FISICA_H
#define OR2_FISICA_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define OR2_COLUMNAS     19      /* columnas (coches) de la tabla           */
#define OR2_FILA_BYTES   0x4c    /* 19 floats por fila                       */
#define OR2_FILAS_MIN    130     /* filas validas: 0x0000..0x264c            */
#define OR2_PAR_MUESTRAS 160     /* muestras de la curva de par              */
#define OR2_FRENO_MUESTRAS 256   /* muestras de la curva de presion de freno */
#define OR2_HZ           60.2f

typedef struct {
    /* --- carroceria / geometria --- */
    float masa;            /* 0x0000 kg                                     */
    float k_inercia[3];    /* 0x004c,0x0098,0x00e4 inercia = masa*k (x,y,z) */
    float batalla;         /* 0x0130 m                                      */
    float via[2];          /* 0x017c,0x01c8 via delantera/trasera m         */
    float reparto;         /* 0x0214 d: carga del = d/(1+d)                 */
    float alt_cg;          /* 0x0260 altura del CG sobre el origen (w+224)   */
    float toe[2];          /* 0x07b8,0x0804 rad                             */
    float comp_base[2];    /* 0x0850,0x089c complianza fija rad/kgf         */
    float comp_trac[2];    /* 0x08e8,0x0934 * fuerza motriz +               */
    float comp_fren[2];    /* 0x0980,0x09cc * fuerza motriz -               */
    float comp_dir[2];     /* 0x0a18,0x0a64 * |volante|                     */
    float comp_lev[2];     /* 0x0ab0,0x0afc * (1-acelerador)                */
    float radio[2];        /* 0x0b48,0x0b94 radio rueda m                   */
    float inercia_rueda[2];/* 0x0c78,0x0cc4 kgf m s^2                       */
    float rod_fija[2];     /* 0x0d10,0x0d5c coef. rodadura * carga          */
    float rod_cuad[2];     /* 0x0da8,0x0df4 perdida = F^2 / este            */
    float mu_max[2];       /* 0x0e40,0x0e8c                                 */
    float mu_min[2];       /* 0x0ed8,0x0f24                                 */
    float rigidez[2];      /* 0x0f70,0x0fbc rigidez de deriva kgf/rad       */
    float curva_der[2];    /* 0x1008,0x1054 agarre objetivo en derrape      */
    /* --- motor / transmision --- */
    int   marchas;         /* 0x10a0 (entero)                               */
    float rel_extra;       /* 0x10ec                                        */
    float rel[8];          /* 0x1184.. rel[1..6] (rel[0]=0 punto muerto)    */
    float rel_final;       /* 0x134c                                        */
    float w_baja2;         /* 0x1398 rad/s bajar 2->1                       */
    float w_baja;          /* 0x13e4 rad/s bajar marchas intermedias        */
    float w_baja_top;      /* 0x1430 rad/s bajar desde la ultima            */
    float w_baja_freno;    /* 0x147c rad/s bajar frenando                   */
    float w_sube;          /* 0x14c8 rad/s subir marcha                     */
    float cilindros;       /* 0x1514                                        */
    float diametro;        /* 0x1560 m                                      */
    float carrera;         /* 0x15ac m                                      */
    float w_ralenti;       /* 0x15f8 rad/s                                  */
    float w_corte;         /* 0x1644 rad/s limitador                        */
    float w_max;           /* 0x1690 rad/s                                  */
    float inercia_motor;   /* 0x16dc kgf m s^2                              */
    float par_mult;        /* 0x1728                                        */
    float embrague_cap;    /* 0x1774 kgf m                                  */
    float freno_g;         /* 0x17c0 freno total = freno_g*masa kgf         */
    float freno_rep[2];    /* 0x180c,0x1858 reparto                         */
    float empuje[8];       /* 0x24d0.. (fila 123+marcha) multiplicador      */
    /* --- direccion --- */
    float dir_k1;          /* 0x18a4                                        */
    float dir_k2;          /* 0x18f0                                        */
    float radio_giro;      /* 0x193c m                                      */
    /* --- aerodinamica --- */
    float area;            /* 0x1988                                        */
    float cx;              /* 0x19d4                                        */
    /* --- RearGripCtrl --- */
    float grip_baja;       /* 0x1c34                                        */
    float grip_media;      /* 0x1c80                                        */
    float grip_sube;       /* 0x1ccc                                        */
    float grip_amin;       /* 0x1d18                                        */
    float grip_amax;       /* 0x1d64                                        */
    /* --- SlipAngleCtrl --- */
    float c0_der[2];       /* 0x1db0,0x1e48                                 */
    float c1_der[2];       /* 0x1dfc,0x1e94                                 */
    float c0_nor[2];       /* 0x1ee0,0x1f78                                 */
    float c1_nor[2];       /* 0x1f2c,0x1fc4                                 */
    float k_guinada;       /* 0x2010                                        */
    float max_dslip;       /* 0x205c                                        */
    float arrastre_lat;    /* 0x20a8 (1 = arrastre lateral fuera de derrape)*/
    float ass_base;        /* 0x20f4                                        */
    float ass_fuera;       /* 0x2140                                        */
    float ass_dentro;      /* 0x218c                                        */
    float ass_borde;       /* 0x21d8                                        */
    float adj_fuera;       /* 0x22bc                                        */
    float ass_sin;         /* 0x2224                                        */
    float ass_tiempo;      /* 0x2270                                        */
    float adj_pend;        /* 0x2308                                        */
    float adj_opu;         /* 0x2354                                        */
    float adj_opu_k;       /* 0x23a0                                        */
    float adj_dentro;      /* 0x23ec                                        */
    float hud;             /* 0x2438 factor del velocimetro                 */
    /* --- curvas (fuera de la tabla de parametros) --- */
    float par_idx;         /* muestras por rad/s                            */
    float par_gan;         /* ganancia                                      */
    float par[OR2_PAR_MUESTRAS];
    float freno[OR2_FRENO_MUESTRAS];
    int   curvas_reales;   /* 1 si se cargaron del ejecutable               */
    /* segunda curva de par (la del cambio manual: PS2 0x3db7a8, tabla de  */
    /* punteros 0x3db118 [automatico, manual], la elige event+0x13)        */
    float par_m_idx, par_m_gan;
    float par_m[OR2_PAR_MUESTRAS];
    int   par_m_ok;
    int   modelo;          /* car+0x11 (0..29; >= 15 preparados): lo pone  */
                           /* quien llama (0 por defecto)                  */
    /* --- suspension (CalcSuspensionForce 4A1B70, ColiCar 519830) --- */
    float sus_anclaje[2];  /* 0x0390,0x03dc altura del anclaje de la rueda */
    float sus_centro[2];   /* 0x0428,0x0474 extension de reposo del muelle */
    float sus_inf[2];      /* 0x04c0,0x050c tope de compresion             */
    float sus_sup[2];      /* 0x0558,0x05a4 extension maxima               */
    float sus_muelle[2];   /* 0x0688,0x06d4 rigidez N/m                    */
    float sus_estab[2];    /* 0x0720,0x076c barra estabilizadora           */
    /* --- derivados --- */
    float dir_g;           /* angulo geometrico de direccion (unid. 16 bit) */
    float cg_del, cg_tras; /* distancia CG-eje m                            */
    float forma[4][3];     /* work+690: esquinas de la carroceria contra los muros (marco del PC: */
                           /* x derecha, y arriba, z atras, desde el CG; 4A1FC0)                  */
    float carga_est[2];    /* carga estatica por rueda kgf                  */
    float sube[8], baja[8], baja_fr[8]; /* umbrales m/cuadro               */
    float v_tope;          /* e+0xE64: punta al corte (0x1644) con la fila  */
                           /* 0x1300 (6a relacion), m/cuadro; la usa el     */
                           /* choque fuerte contra el muro (CwCrushStatus)  */
} or2_param_t;

/* --- choques (PARAM.DAT, bloques MAP1 / CHQ1 / POS1 de tools/conv_param.py) --- */
#define OR2_ESTADOS_CHOQUE 20
#define OR2_CLASES         7
typedef struct { int n; const float *k; } or2_canal_t;   /* n claves de 4 floats: t, valor, tang. sal., tang. ent. */
typedef struct {
    int      ok;
    uint32_t mapa[4][16];        /* columna de la tabla por modelo (5051D0); [1] = el normal                */
    float    umbral[2];          /* velocidad de cierre (m/cuadro): 80 y 280 km/h del modelo / 216.72        */
    float    rest[3];            /* restitucion por banda de cierre (bajo, medio, alto)                      */
    /* la otra tabla del preset [78024C] 1 o 3 (cursos de OutRun 2 SP; PC 6AC8A0 / 6AC8B4, PS2 0x35b9d8 / 0x35b9f0
       por 0x191d20 / 0x191d70); la elige or2_choques_preset. Sin el bloque CHA1: la misma */
    float    umbral_sp[2], rest_sp[3];
    int      sp;                 /* 1: preset 1 o 3 */
    uint32_t estado_traf[8];     /* estados de choque del trafico (4F76E0)                                   */
    float    masa[3];            /* factor de masa: jugador, coche, pesado (clases 0..2)                     */
    float    reparto[OR2_CLASES * OR2_CLASES];  /* minimo del reparto de la separacion [clase A * 7 + B] */
    float    dur[OR2_ESTADOS_CHOQUE], recup[OR2_ESTADOS_CHOQUE];
    or2_canal_t pose[OR2_ESTADOS_CHOQUE][6];  /* desplazamiento x,y,z y giro x,y,z (unidades del PC)       */
    /* efectos del golpe entre coches (4F65D0 / 4F67A0): id de SE por [tipo * 4 + familia]; tipo 0 roce, 3 golpe
       (1 y 2 los usa el golpe de los rivales); familia 0 coche, 1 camion (modelos 39..43), 2 autobus (31). Los pone
       quien llama (bloque SEC1 de TRAFC.DAT, tools/conv_trafico.py); se_ok = 0: sin efectos. */
    uint32_t se[16];
    int      se_ok;
} or2_choques_t;

/* Un coche en la prueba de choque entre coches (4F9450: 4F9000 / 4F8E70 / 4F86C0), en el plano: mundo x a la
   derecha y y adelante (m), rumbo + a la derecha (rad). La caja es la del descriptor de 520950 del modelo en ejes
   del coche (x a la derecha, z hacia atras; x0 >= x1, z0 >= z1); el original prueba cada esquina de una caja del
   otro coche desde su sitio del cuadro anterior hasta el de ahora contra los cuatro bordes de la mia. */
typedef struct {
    float x, y, rumbo;      /* ahora                                                                  */
    float xa, ya, rumbo_a;  /* en el cuadro anterior (+16C.., +17C..)                                 */
    float caja[7];          /* x0, y0 (alto), z0, x1, y1, z1, r                                       */
    float radio;            /* 4866C0 +0x18: radio de la prueba de cercania                           */
    float pose_y;           /* +2DC: altura de la animacion de choque (m)                             */
} or2_forma_t;

/* Resultado de or2_contacto(a, b): registros de 4F9000 como los guarda el original (A+0x36C.. y A+0x514..) */
typedef struct {
    int   toca;             /* 1 si alguna esquina ha entrado                                         */
    int   borde_a[4];       /* borde de la caja de A que ha cruzado la esquina i de B: 0 x0 (derecha), 1 z1 (morro),
                               2 x1 (izquierda), 3 z0 (cola); -1 ninguno (A+0x378 + i*0x34)            */
    float s_a[4];           /* sitio en ese borde: 0 en el extremo x0 / z0, 1 en x1 / z1 (A+0x37C..)   */
    int   borde_b[4];       /* lo mismo con las esquinas de A en la caja de B                         */
    float s_b[4];
    int   esq_a[4];         /* esquinas de A (0 der.-cola, 1 der.-morro, 2 izq.-morro, 3 izq.-cola) que han entrado
                               en la caja de B (A+0x514..)                                             */
    int   esq_b[4];
    float sep[2];           /* 4F8490: separacion entera (m, mundo); B se mueve (1 - reparto) x sep y A - reparto x sep */
} or2_contacto_t;

/* Lo que el juego sabe del otro coche en un contacto (convencion exterior: mundo x a la derecha del rumbo 0,
   y hacia delante; velocidades en m/s). */
typedef struct {
    float dx, dy;           /* posicion del otro menos la mia (m)                                    */
    float vx, vy;           /* velocidad del otro (m/s); a la salida, la nueva                       */
    int   clase;            /* clase del otro (+324: 0..2 pesados, 3..4 coches de calle, 5 el jugador) */
    /* para or2_choque_coche / or2_choque_trafico (los demas campos no los usa or2_rebufo) */
    int   id;               /* identidad del otro (la de +DA0: el mismo coche durante 120 cuadros)    */
    int   k320;             /* +320 del modelo (3 los coches de calle; 0..2 autobus y camiones)       */
    int   modelo;           /* +11 (familia del efecto de 4F65D0)                                     */
    int   se;               /* +31C (familia del efecto de 4F67A0)                                    */
    float t_choque;         /* +2C8 del otro (s que le quedan del estado de choque; 0 = ninguno)      */
    float t_recup;          /* +2F8 del otro                                                         */
    int   b58;              /* +B58 (0x12: estado especial del original; 0xB / 0xC tras un golpe)     */
    int   d22;              /* +D22 del otro: cuadros hasta poder sonar otra vez; entrada y salida    */
    float lado_26c;         /* +26C del otro (lo usa el estado 3 de 4F6FE0)                           */
    const or2_contacto_t *k;/* el contacto (A = el jugador, B = el otro)                             */
    /* salidas */
    float reparto;          /* fraccion de la separacion que se lleva A (el jugador); B, el resto     */
    int   golpe;            /* estado de choque que toma el otro (16..19, hit_476040) o -1            */
    int   cambia_vel;       /* 1 si se ha cambiado la velocidad del otro (4F7BF0)                     */
    int   reaccion;         /* 1 si el jugador ha entrado en el estado 7 (salto y derrape)           */
    int   impulso;          /* 1 si se ha cambiado la velocidad del jugador (+4 0x4000000)           */
    int   roce;             /* 1 si el otro se ha quedado en roce (+4 0x400000: sin cambio de velocidad) */
    int   roce_a;           /* 1 si el jugador se ha quedado en roce (su +4 0x400000; cuentas de 44EDE0) */
    int   se_n, se_id[3];   /* efectos que suenan (ids de SE con las banderas de 424940)              */
} or2_otro_t;

typedef struct {
    float stick;            /* -1..1, + = derecha                           */
    float acelerador;       /* 0..1                                          */
    float freno;            /* 0..1                                          */
    float rumbo_carretera;  /* rad, rumbo de la carretera junto al coche     */
    float rumbo_adelante;   /* rad, rumbo de la cuerda hacia un punto ~40 m  */
                            /* por delante (equivale a d4e del original)     */
    float dist_izq;         /* m hasta el borde izq. (>0 dentro), 0 = n/d    */
    float dist_der;         /* m hasta el borde der.                         */
    float mu;               /* adherencia del firme (1.0 asfalto, 0.7 tierra)*/
                            /* 0 se interpreta como 1.0                      */
    int   en_suelo;         /* 0 = en el aire: sin fuerzas de neumatico      */
    int   manual;           /* 1 = cambio manual (cambio_pide decide)        */
    int   cambio_pide;      /* +1 subir, -1 bajar (solo en el paso en que se */
                            /* pulsa)                                        */
    /* grua (PlWrecker) mientras c->grua > 0: punto de la carretera donde se  */
    /* recoloca el coche, relativo al coche (mundo: x der., y adelante, m) y  */
    /* rumbo de la carretera alli (rad, + derecha). grua_ok = 0: sin punto.  */
    int   grua_ok;
    float grua_dx, grua_dy, grua_rumbo;
    /* superficie (atributo de colision del poligono bajo cada rueda y bajo el centro, como wheel+0x14 y
       event+0x248 del original): bandera 1 << indice de material de la COLI. 0 = sin dato (se usa mu para las
       cuatro ruedas y no hay resistencia de tierra). Ver or2_mu_superficie y OR2_SUP_TIERRA. */
    uint32_t sup[4];
    uint32_t sup_centro;
    /* volumen del volante ya procesado (volume0, -128..127, de or2_volante); si volumen_ok = 0 se usa  */
    /* stick * 127                                                                                     */
    int   volumen, volumen_ok;
    int   nivel;            /* nivel de la etapa (0..4): CheckWanderer acepta el material 7 en el 0  */
    /* suelo bajo cada rueda (calc_ground_coli_face: wheel+3C) respecto al plano del suelo del coche (m, +   */
    /* arriba); suelo_ok = 0: el plano en las cuatro (car_sus_coli_check sobre un suelo plano)            */
    float suelo_rueda[4];
    int   suelo_ok;
    int   sin_ayuda_tierra; /* 1 = sin CheckWanderer (la variante de juego 0)                        */
    /* turbo del taxi (ficha 7 / modelo 0): capa arcade longitudinal, solo el jugador.  acel en m/s2
       (+ empuja, - frena) y tope en m/s (0 = el tope normal de la fisica). */
    float turbo_acel;
    float turbo_tope;
    float agarre;           /* (Rev 2.15.45) x el agarre de los neumaticos (0 = 1: todos menos la vaina) */
    /* (Rev 2.15.46) la vaina: 1/s con que la deriva y la guinada sobrante se apagan fuera del derrape al soltar o
       contravolantear (endereza) y mientras se gira (endereza_giro); 0 = nada (los demas coches) */
    float endereza, endereza_giro, deriva_max;   /* (deriva_max: rad, tope de la deriva; 0 = sin tope) */
    /* (Rev 2.15.51) 1 = sin la correccion por la carretera de las capas arcade (solo la vaina): la deriva que pide la curvatura
       (d4a a 0 en SlipAngleCtrl) y ass_compulsive_move (alinear la velocidad con la carretera y la ayuda junto al borde). El
       rebote contra el muro sigue igual. 0 = como el original (todos los demas coches). (Rev 2.15.54) 2 = solo fuera del derrape
       (dentro, d4a y ass_compulsive_move como el original); 3 = d4a solo dentro del derrape, ass_compulsive_move nunca */
    int sin_curvatura;
    /* (Rev 2.15.55) solo la vaina (0 en los demas coches: nada cambia). par_k: x la fuerza de empuje de las ruedas motrices
       cuando tira a favor de la marcha (el empuje por marcha del original; 0 = 1; la vaina 1,10: +10 % de aceleracion, sin tocar la
       curva de par, las marchas ni el freno). Multiplicar el par del motor no cambiaba nada: la aceleracion va limitada por el
       embrague y el agarre, no por el par. derrape: el derrape de OutRun para la
       vaina (bits: 1 entrada con el toque de freno y el gas a fondo, 2 angulo y sosten con el volante, 4 salida amortiguada, 8 entrada
       con el volante a fondo a mucha velocidad; ver or2_fisica.c derrape_vaina) */
    float par_k;
    int derrape;
    int espera;             /* (Rev 2.15.63) 1 = cuenta atras de la salida leyendo ya los pedales (modo GAME con 8367BC > 60: +4 & 8 de
                               CommonPlCar 4A8100): con gas o freno retiene el coche (or2_coche_t.retenido); docs/START_BURNOUT.md */
} or2_entrada_t;

/* materiales de tierra/arena/hierba (2, 3, 4 y 15): mu 0,7 y resistencia de rodadura (SetRunningResistance) */
#define OR2_SUP_TIERRA 0x801cu
/* materiales de muro (CbwColiWall): 5, 6, 14, 16..19 y 24 */
#define OR2_SUP_MURO   0x010f4060u

typedef struct {
    float carga_ref, carga; /* kgf                                           */
    float vel;              /* m/s modulo de la velocidad en la rueda        */
    float omega, omega_t;   /* rad/s                                         */
    float freno, agarre, comp, toe_ang, toe_comp;
    float esc;              /* +E4 escala del circulo de friccion (1 = sin saturar)                 */
    /* suspension: +28 posicion de la rueda (cuerpo), +18/+1C extension actual/anterior, +20 velocidad, */
    /* +24 fuerza del muelle (kgf, x 6 por el apriete contra el suelo); aire = bandera +0 bit 0          */
    float y28, ext, ext_ant, ext_vel, f_sus;
    int   aire;
    float f_lat, f_lon, resist;
    float mu;               /* +E8 adherencia del firme bajo la rueda (GetRoadMu + assMuControl)    */
    float r_tierra;         /* +94 resistencia fuera del asfalto (kgf, contra la velocidad de rueda)*/
    int16_t ang, ang_vel, desliz; /* unidades 65536 = 2pi (+ izquierda)    */
    float fx, fy;           /* fuerza total en el cuerpo (kgf), x adel y izq */
    float vdx, vdy;         /* direccion de la velocidad de la rueda (cuerpo)*/
} or2_rueda_t;

typedef struct {
    /* --- salidas (convencion exterior) --- */
    float velocidad;        /* m/s                                           */
    float velocidad_hud;    /* km/h como el velocimetro del juego            */
    float rumbo_vel;        /* rad, rumbo de la velocidad (+ derecha)        */
    float rumbo_cuerpo;     /* rad, rumbo del morro                          */
    float beta;             /* rad, rumbo_cuerpo - rumbo_vel                 */
    float guinada;          /* rad/s (+ derecha)                             */
    float angulo_rueda;     /* rad, angulo de las ruedas delanteras (+ der.) */
    int   derrape;          /* 1 mientras el temporizador de derrape >= 12   */
    int   temporizador;     /* event+0xd36 (cuadros)                         */
    float desliz_grados;    /* deriva trasera (event+0x4e) en grados (+der.) */
    int   marcha;           /* 0 = punto muerto                              */
    float rpm;              /* rpm del motor                                 */
    int   rpm_suave;        /* rpm filtradas para HUD/sonido (event+0x20c)   */
    int   cambio;           /* estado de cambio event+0x296 (1 sube, 3 baja) */
    /* --- estado interno (convencion PC: + = izquierda) --- */
    float vx, vy;           /* velocidad mundo m/s (x der., y adelante)      */
    float psi;              /* rumbo del cuerpo                              */
    float w;                /* guinada rad/s                                 */
    float acum;             /* acumulador de tiempo                          */
    float vel_mf;           /* event+0x1c4 m/cuadro                          */
    int   kmh;              /* event+0x1f4                                   */
    int16_t rumbo_v16;      /* event+0x160                                   */
    int16_t s32, s4c, s4e, s168, s16a, d44, d46, d48, d4a, d4c, d4e;
    int8_t  d36;
    float d38, d3c, d40, d54, d58;
    int   pedal_ac, pedal_fr, pedal_ac_ant, pedal_fr_ant;   /* volumenes del mando 1 y 2 (0..255)  */
    int   freno_op;         /* event+0x38: el freno de OperationInput (255 mientras +2F8 > 0)        */
    int   stick16;          /* event+0x202                                   */
    /* motor / transmision */
    float w_motor;          /* event+0x21c rad/s                             */
    float par_neto;         /* event+0x214                                   */
    float limitador;        /* event+0x2a0                                   */
    float emb_frac;         /* event+0x22c                                   */
    float emb_par;          /* event+0x228                                   */
    int   embrague;         /* event+0x3c 0..255                             */
    int   emb_estado;       /* event+0x297                                   */
    int   ac_motor;         /* event+0x34 (acelerador efectivo)              */
    int   ac_guardado;      /* event+0x29c                                   */
    int   rpm_i, rpm_ant;   /* event+0x48, 0x210                             */
    or2_rueda_t r[4];       /* 0 del-izq, 1 del-der, 2 tras-izq, 3 tras-der  */
    /* cambio manual y ayudas (RearGripCtrl / CheckShiftWarning / CheckWanderer) */
    int   d90;              /* +D90 cuadros de rigidez de deriva x 0,01 por debajo de 20 km/h        */
    int   d94, d98, d9c;    /* +D94.. temporizadores de la reduccion con el motor al corte (manual)  */
    int   manual;           /* +13 cambio manual (copia de or2_entrada_t.manual)                     */
    int   e7c, e80, e84;    /* +E7C cuenta del aviso de cambio, +E80 aviso, +E84 cambio automatico   */
    int   e88, e8c, e90;    /* +E88/+E8C ayuda de vuelta a la carretera, +E90 fuera del asfalto     */
    float e94, e98;         /* +E94 lado (+26C) al salir, +E98 cuadros hasta el borde               */
    /* cuerpo vertical (ActionForce2 en 3D reducido a altura, cabeceo y balanceo sobre un suelo plano) */
    float alt, v_alt;       /* altura del CG sobre el suelo (m) y su velocidad (m/s)                 */
    float cabeceo, w_cab;   /* giro alrededor del eje x del cuerpo (rad, + morro arriba) y velocidad  */
    float balanceo, w_bal;  /* giro alrededor del eje z del cuerpo (rad, + lado derecho arriba)      */
    float rueda_y[4];       /* +134 + i*0xC: altura de cada rueda en el modelo (m), para el dibujo   */
    int   vol_ant;          /* volumen del volante del cuadro anterior (filtro 4537C0)               */
    float vol_dig;          /* +7D6884 rampa de la cruceta (-1..1)                                   */
    /* choques (crash state +2C8.., rebote +282..+290, paso derrapando +1030) */
    int   choque;           /* estado de choque (+2F0 >> 2 & 31), valido si t_choque > 0             */
    float t_choque;         /* +2C8 tiempo que queda (s)                                             */
    float t_pose;           /* +2D0 tiempo de la animacion                                           */
    float t_recup;          /* +2F8 recuperacion                                                     */
    int   lado;             /* +2F0 >> 7: 1 = animacion reflejada                                    */
    float pose_t[3];        /* +2D8 desplazamiento del cuerpo (m, x der., y arriba, z atras)         */
    float pose_r[3];        /* +2E4 giro del cuerpo (rad: cabeceo, guinada, balanceo; PC)            */
    int   c282, c283, c284; /* frenada tras golpe, cuadros de rebote, espera de rebote              */
    int   rebote;           /* +290 tipo de rebote (0 simple, 1 siguiendo la carretera)              */
    int16_t h286, h288;     /* rumbo objetivo de la velocidad y giro pendiente del cuerpo            */
    float v28c;             /* velocidad al empezar el rebote (m/cuadro)                             */
    int   roce;             /* cuadros desde el ultimo roce con el muro (work+0x244 bit 3)           */
    int   paso;             /* +1030 cuadros en que se atraviesa el trafico derrapando               */
    int   golpe_sonido;     /* se pone a 1 en cada golpe contra el muro (para el sonido), lo borra quien lo lee */
    int   d22;              /* +D22 cuadros hasta que puede sonar otro golpe entre coches (4F65D0: 60)  */
    int   da0, da4;         /* +DA0 / +DA4 ultimo coche rozado (-1 ninguno) y cuadros que lo recuerda  */
    float ofs;              /* +26C desplazamiento lateral del ultimo paso (m, <0 izquierda)          */
    float rebufo;           /* +E68 mejor puntuacion de rebufo (0..1; >0.18 = rebufo en el HUD)       */
    float rebufo_k;         /* +E6C fraccion de resistencia del aire que se quita                     */
    int   rebufo_n;         /* +E70 rampa (0..180 cuadros)                                            */
    uint32_t rebufo_marca;  /* salida de or2_rebufo: bit i = el otro i ha sido el mejor hasta ese momento con  */
                            /* mas de 0,18 y |+162| < 1500 (el original le pone +B72 = 180: rebufo reciente) */
    /* choque fuerte contra el muro (CwCrushStatus 5038D0) y grua (PlWrecker 504900 / WrecPlBody 4A0C70) */
    int   grua;             /* +D68 cuadros que le quedan a la grua (0 = inactiva)                    */
    int   grua_ini;         /* +D6A cuadros con que empezo                                            */
    int   recolocar;        /* 1 en el paso en que la grua deja el coche en la carretera: el juego    */
                            /* lo pone en el punto de la grua (lo borra quien lo lee)                 */
    float corr_lat;         /* RebPlBody_Sub2 4A0320: desplazamiento lateral pedido durante el rebote */
                            /* (m, + derecha de la carretera); lo suma y lo borra el juego            */
    /* las pone quien llama antes de or2_choque_muro */
    uint32_t muro_clase;    /* +2A8: clases de la COLI que pisa la forma del coche contra el muro (0 = no se sabe) */
    int   atrapa;           /* sitio (+64) dentro de un tramo de la etapa: 1 atrapamiento del choque (PS2 0x3dee58),
                               2 del roce (0x3dfed8), 4 desvio del estado 1 al 5 (0x3d2f38); 0 en la union (+5C)  */
    int   nivel_etapa;      /* nivel de la etapa del ultimo paso (crush_threshold de CbwColiWall, PS2 0x1994c4)  */
    uint32_t muro_mascara;  /* work+670 de CbwColiWall (bit 31 - k: el punto k de la forma ha entrado en el muro);    */
                            /* 0 = no se sabe (el lado del choque fuerte sale entonces de la normal)                   */
    int   dv[5];            /* (Rev 2.15.56) el estado del derrape de la vaina (or2_fisica.c derrape_vaina: fuerte, sale,
                               antes, lado, toque); con el coche, asi que or2_inicia / or2_coloca lo dejan a cero al empezar
                               cada carrera o reiniciarla y al cambiar de coche (VAINA_DERRAPE_RESET 0: las static de antes) */
    int   retenido;         /* event+4 & 8: retenido en la cuenta atras con el motor vivo (or2_entrada_t.espera)       */
} or2_coche_t;

/* Copia los campos de una columna. tabla = floats LE tal cual (filas*19).
 * Devuelve 0 si va bien, <0 si error. Deja curvas aproximadas: llamar
 * despues a or2_carga_curvas con las reales si se tienen. */
int  or2_carga_param(const float *tabla, int filas, int columna, or2_param_t *p);

/* Curvas reales (PS2 SLES_539.98): par = 162 floats (indice, ganancia,
 * 160 muestras), freno = 256 floats. Cualquiera puede ser NULL. */
void or2_carga_curvas(or2_param_t *p, const float *par162, const float *freno256);

void or2_inicia(or2_coche_t *c, const or2_param_t *p);
/* Coloca el coche con un rumbo (rad, + derecha) y velocidad (m/s). */
void or2_coloca(or2_coche_t *c, const or2_param_t *p, float rumbo, float velocidad);
/* Avanza dt segundos (pasos internos de 1/60.2 s). dt<=0: un paso exacto. */
void or2_paso(or2_coche_t *c, const or2_param_t *p, const or2_entrada_t *e, float dt);
/* Volante del mando (pc_input_analog_453860 / PS2 0x1b3fb8 + 0x1b42e0): eje analogico -128..127 (0 =
   centro), cruceta izquierda/derecha, opcion de velocidad de la direccion (0..7, 4 por defecto; 8 fuera de
   la carrera) y mando con volante (1: zona muerta 1/128 y sin filtro). Devuelve el volumen -127..127 que va
   a or2_entrada_t.volumen. Una llamada por cuadro de logica. */
int  or2_volante(or2_coche_t *c, int eje, int izq, int der, int opcion, int en_carrera, int es_volante);
/* Segunda curva de par (cambio manual), 162 floats como en or2_carga_curvas. */
void or2_carga_par_manual(or2_param_t *p, const float *par162);
/* mu de una bandera de superficie (GetRoadMu 500B30 sin el servicio de red: 1 -> 0, tierra -> 0,7, resto 1) */
float or2_mu_superficie(uint32_t sup);

/* Bloques de choques detras de las curvas en PARAM.DAT (datos = todo el fichero). 0 si va bien. Los punteros
   de las animaciones apuntan dentro de datos, que debe seguir vivo. */
int  or2_carga_choques(const void *datos, uint32_t tam, or2_choques_t *q);
/* 'CHA1' al final de PARAM.DAT (conv_param.py): la tabla del preset 1 / 3 (0 bien); y la eleccion por el preset */
int  or2_carga_choques_sp(const void *bloque, uint32_t tam, or2_choques_t *q);
void or2_choques_preset(or2_choques_t *q, int preset);
/* Columna de la tabla de un modelo (byte car+0x11) en la partida normal; -1 si no hay datos. */
int  or2_columna_modelo(const or2_choques_t *q, int modelo);

/* Prueba de choque entre dos coches (4F9450, pareja de cajas 0): cercania por radios (radio A + radio B), altura
   de la animacion (+2DC menos medio radio por encima del alto de la caja del otro: no se tocan) y las esquinas de
   cada caja contra los bordes de la otra (4F9000). Devuelve k->toca. */
int  or2_contacto(const or2_forma_t *a, const or2_forma_t *b, or2_contacto_t *k);
/* 4F9450: fraccion de la separacion que se lleva A: vB / (vA + vB) con el minimo de la tabla [clase A * 7 + B]
   (el jugador es la clase 5); va y vb en cualquier unidad */
float or2_reparto(const or2_choques_t *q, int clase_a, int clase_b, float va, float vb);
/* Contacto del jugador (A, clase 5) con otro coche (B) ya probado con or2_contacto (o->k): 4F9450 (reparto de la
   separacion), 4F6FE0 (reaccion del jugador: roce, estado 7, golpe al otro), 4F76E0 (reaccion del otro: roce),
   4F7BF0 (intercambio de velocidad), 4F6820 (tope del estado 7) y los efectos de 4F65D0 / 4F67A0 / 476040.
   Cambia la velocidad y el estado del jugador y devuelve lo del otro en o. Una vez por cuadro, con el ultimo
   coche que ha tocado (el original solo reacciona con ese; la separacion es con todos). */
void or2_choque_coche(or2_coche_t *c, const or2_param_t *p, const or2_choques_t *q, or2_otro_t *o);
/* Contacto entre dos coches de trafico (A el de menor indice, B el otro; a->k = el contacto de A con B): reparto
   (a->reparto, el de A), 4F76E0 para los dos e intercambio de velocidad (4F7BF0); a->vx.. y b->vx.. son la
   velocidad de cada uno (m/s, mundo) y a la salida la nueva si cambia_vel. */
void or2_choque_trafico(const or2_choques_t *q, or2_otro_t *a, or2_otro_t *b);

/* Contacto con el muro (CbwColiWall 5041B0: CalcFrictionStatus / CwReboundStatus): nx, ny = normal del muro
   hacia la calzada (mundo, unitaria), pen = penetracion (m). Llamar cada cuadro de contacto, despues de
   or2_paso. Devuelve 1 si ha sido un golpe (rebote), 0 si un roce y 2 si ademas es un choque fuerte (estados 1,
   2 o 5: animacion, perdida de velocidad y grua; ver c->grua y or2_entrada_t.grua_*). */
int  or2_choque_muro(or2_coche_t *c, const or2_param_t *p, float nx, float ny, float pen);

/* PlWrecker inmediato (504900 fase 1): ningun punto de la forma de la carroceria pisa suelo. Quien llama pone el
   coche en el centro de la carretera; esto deja la velocidad (0, o reducida en los estados 2 y 5 del choque) por el
   rumbo de la carretera alli (rad, + derecha) y sin giro */
void or2_grua_inmediata(or2_coche_t *c, const or2_param_t *p, float rumbo);
#ifndef VAINA_DERRAPE_RESET
#define VAINA_DERRAPE_RESET 1                                   /* (Rev 2.15.56) 1: el estado de derrape_vaina en el coche (c->dv), a cero
                                                                   con or2_inicia; 0: en variables static (2.15.55: solo las bajaban
                                                                   el rebote y la grua, y pasaban de una carrera a la siguiente) */
#endif
void or2_derrape_reinicia(or2_coche_t *c, int todo);   /* (Rev 2.15.56) a cero el derrape de la vaina: todo, o solo lo
                                                          pendiente (el toque de freno y el volante a fondo: cambio de etapa) */

/* Rebufo (CheckSlipStream 4A4D20): los n coches cercanos (dx, dy, vx, vy de or2_otro_t). Llamar una vez por
   cuadro antes de or2_paso. Quita resistencia del aire y sube el corte en la ultima marcha. */
void or2_rebufo(or2_coche_t *c, const or2_otro_t *otros, int n);

/* Estado de choque de otro coche (el trafico): avanza su animacion. t = tiempo transcurrido del estado.
   Devuelve 0 cuando ha acabado; tr y gr = desplazamiento y giro (rad) del cuerpo. lado refleja la animacion. */
int  or2_pose(const or2_choques_t *q, int estado, float t, int lado, float tr[3], float gr[3]);
float or2_canal(const float *k, int n, float t);   /* 513650: Hermite sobre n claves {t, valor, tangentes} */

#ifdef __cplusplus
}
#endif
#endif
