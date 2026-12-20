/* voces.c: cuando habla la acompanante (y el locutor) en la carrera del modo OutRun (ver voces.h).

   Como lo hace el original (ELF de PS2 y la decompilacion del port de PC: race_robots.cpp, la acompanante, funcion
   0x39 del coche; race_hud_navi.cpp, el HUD; race_end_modes.cpp, GOAL / TIME OVER). El juego de PS2 es el mismo
   codigo: 0x2059c0..0x205cac (cola y comentarios) y 0x202e60..0x203d94 (reacciones) leen las mismas tablas, y la
   funcion de sonido de la carrera es 0x11C090 (424940 del PC). Las tablas vienen en VOCES.DAT.
   - Cola de comentarios (488130 / 4881C0): 8 entradas {voz, retardo, prioridad, estado}. Una entrada nueva no entra
     si la ultima puesta aun tiene retardo y prioridad mayor o igual, ni si la cola esta llena. Cada cuadro la primera
     entrada suena (estado 1 -> 2) y luego se le resta el retardo (120 cuadros en todas) hasta pasar a la siguiente.
   - Zona (488BD0, solo modo OutRun): al pasar el checkpoint (EXTEND TIME) se arma; cuando el coche lleva mas de 40
     posiciones de carretera en la etapa nueva se pone en la cola el comentario de su zona (nivel 1..4 en el arbol).
   - Derrapes (4882B0 / 488C90 / 488220): un derrape cuenta al llegar a 120 cuadros seguidos; el numero de derrapes de
     la carrera elige el comentario (uno exacto, un rango o, desde el 14, uno al azar entre varios) y un derrape largo
     dice otro a los 360 y a los 600 cuadros. Al dejar de derrapar se rearma.
   - Reacciones (489A90): al empezar un choque de los estados 1, 2 y 5 dice una de "aire" (la del estado); al pasar a
     la recuperacion, una de "aterriza" (estados 2 y 5: choque grande) o de "salto" (el resto), cada lista por turno; y
     al terminar un choque del estado 7, una de "salto". Si ademas en ese cuadro choca con otro coche estando en un
     choque (car+4 & 0x4000000 y +2F0 & 2), una de las 5 de "choque" al azar con una espera de 90 cuadros. La lista de
     "aire" es 0x40eba8 con los personajes 9 y 10 (work+8 de la acompanante en 489A90) y si no 0x40ebb8; la
     acompanante es la de la pareja de la carrera (487F50, voces_acompanante: en el juego de la consola la elige la
     licencia; en OUTRUN2SP el 9 en las variantes 1, 3, 4 y 5 y el 6 en el resto). Las voces son las mismas para
     todas (SPANISH: 0x11f048 elige el juego de voces por la variante, no por el personaje, y en espanol todos los
     juegos de 0x3527a0 dan SPANISH).
     Las de asustada y trompo el original solo las dice en Coast 2 Coast (variantes 3 y 4); desde la Rev 2.9.3 tambien
     aqui (DESVIACION pedida), con la bocina (0x163) y 0x71 / 0x78 en el sorteo de los derrapes.
   - INFARTO (variante 2, voces_modo(1)): sin los comentarios de zona (488BD0 solo OutRun) ni de derrapes (488C90
     solo 1, 3, 4); las listas de aterrizaje / salto del INFARTO (PC 5C0FB0 / 5C0FD0 = PS2 0x40ea30 / 0x40ea40, delante
     de sus listas de movimientos 0x40ea48 / 0x40ea88 como las del OutRun 0x40eb10 / 0x40eb20 / 0x40eb28) son
     iguales que las del OutRun (0x969, 0x962, 0x15f, 0x160 / 0x967, 0x967) y con las mismas cuentas (2 / 2 en
     +0x34 / +0x3c de las dos listas de movimientos): CONFIRMADO, se usan las mismas. Sus voces son las de VOCESH.DAT (comun/infarto.c).
   - Locutor: al empezar el modo GAME (0x1b83e8: cuando no viene de RESTART) la voz 0x82; con el EXTEND TIME el efecto
     0x4d y la voz 0x16c (4B93E0 / 0x1be78c); GOAL 0x16b (49C9C0) y TIME OVER 0x155 (499020); el aviso de poco tiempo
     (4B9CD0 / 0x1c00d8) es el efecto 0x18d cuando quedan 600 cuadros o menos, cada 16, 8 o 4 cuadros (por debajo de
     420 y de 240).
   Todo va por pasos de logica (60 por segundo), como el original. */
#include <kos.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "sfx.h"
#include "voces.h"

typedef struct { uint16_t id, retardo; int16_t prio, nada; int32_t a, b, c; } com_t;   /* como en VOCES.DAT */
typedef struct {
    com_t zona[8], derrapes[12], largo[4];
    uint16_t asustada[2], trompo[2], choque[5], aire9[3], aire[3], aterriza[4], salto[2], n_aterriza, n_salto, nada;
} tablas_t;

enum { R_NADA, R_AIRE, R_ATERRIZA, R_SALTO };

static const tablas_t *T;
static struct { int id, retardo, prio, estado; } cola[8];
static int cabeza, cola_fin, pend_n;
static const com_t *pend[8];
static int zona_arma, zona_pend, checkpoint;
static int vueltas, derr_cuadros, derr_visto, derrapando, com_vuelta, com_l1, com_l2;
static int reaccion, espera, turno_salto, turno_aterriza, listo;
static int infarto;                                     /* variante 2: sin comentarios del modo OutRun */
static int acomp = 9;                                   /* la acompanante (work+8 de 489A90): elige la lista de "aire" */
void voces_modo(int ha) { infarto = ha; }
void voces_acompanante(int k) { acomp = k; }
static int kitt_bolsa[16], kitt_n, kitt_espera, kitt_pend, kitt_ult = -1;   /* Rev 2.15.38: KITT (mas abajo) */
static void kitt_calla(void);

int voces_inicia_en(void *buf, uint32_t cap)
{
    uint32_t tam;
    if (listo) return 0;
    if (sfx_voces_inicia_en(buf, cap)) return -1;
    T = sfx_voces_tablas(&tam);
    if (!T || tam < sizeof(tablas_t)) return -1;
    listo = 1;
    return 0;
}

/* 488130 */
static void pon_cola(const com_t *e)
{
    int ult = (cabeza + 7) & 7;
    if (cola[ult].retardo > 0 && cola[ult].prio >= e->prio) return;
    if (((cabeza + 1) & 7) == cola_fin) return;
    cola[cabeza].id = e->id; cola[cabeza].retardo = e->retardo; cola[cabeza].prio = e->prio; cola[cabeza].estado = 1;
    cabeza = (cabeza + 1) & 7;
}

/* 4881C0 */
static void toca_cola(void)
{
    if (cola_fin == cabeza) return;
    if (cola[cola_fin].estado == 1) { sfx_voz(cola[cola_fin].id); cola[cola_fin].estado = 2; return; }
    if (--cola[cola_fin].retardo) return;
    cola_fin = (cola_fin + 1) & 7;
}

/* Rev 2.9.3 (pedido: "todas las voces de la chica"): 0x71 y 0x78 estan en ORC.PAK (comentarios de la misma serie que
   los de derrapes 0x6e..0x77) pero ninguna tabla del PS2 las usa. DESVIACION: entran en el sorteo de los derrapes
   desde el 14 (la lista de varios al azar), con el mismo retardo y prioridad */
static const com_t extra_derr[2] = { { 0x71, 120, 0, 0, -1, 14, -1 }, { 0x78, 120, 0, 0, -1, 14, -1 } };
static void pon_pendiente(void)
{
    if (pend_n <= 0) return;
    if (pend_n >= 2 && pend_n <= 6) { pend[pend_n++] = &extra_derr[0]; pend[pend_n++] = &extra_derr[1]; }
    pon_cola(pend[rand() % pend_n]);
    pend_n = 0;
}

void voces_carrera(void)
{
    memset(cola, 0, sizeof cola);
    cabeza = cola_fin = pend_n = 0;
    zona_arma = zona_pend = checkpoint = 0;
    vueltas = derr_cuadros = derr_visto = derrapando = com_vuelta = com_l1 = com_l2 = 0;
    reaccion = R_NADA; espera = 0;
    kitt_calla(); kitt_ult = -1;
    if (listo) sfx_voz_calla();
}

void voces_salida(void) { if (listo) sfx_voz(0x82); }

void voces_checkpoint(void)
{
    if (!listo) return;
    sfx_voz(0x4d);
    sfx_voz(0x16c);
    checkpoint = 1;
}

/* Rev 2.9.3 (pedido: claxon en X): 489A90 del PC en el modo OutRun ([82F23C], la bocina): la voz 0x163 si no espera
   otra reaccion (+80 <= 0) y 90 pasos de espera. El PS2 no tiene bocina; la voz 0x163 esta en su banco HC.PAK (la
   anade tools/conv_sonido.py a VOCES.DAT). En el INFARTO, como el PC, nada */
void voces_bocina(void)
{
    if (!listo || infarto) return;
    if (espera <= 0) { sfx_voz(0x163); espera = 90; dbglog(DBG_INFO, "VOCES: bocina, voz 0x163\n"); }
}
/* Rev 2.15.38: las voces de KITT del Firebird (pedido del usuario: "frases aleatorias con la voz de KITT en espanol
   cuando se apretaba el claxon"), como el disco que compilo el 2026-12-08 (su codigo no estaba en el repositorio; se
   rehace desde su 1ST_READ.BIN: docs/RETROCARS.md, "Voces de KITT (Rev 2.15.38)"). Las muestras, en KITT.DAT
   (tools/kitt_voces.py), ids 0x1a0..0x1b1: 16 del claxon, 0x1af del turbo boost y 0x1b1 del aceleron.
   - Claxon: una al azar de las 16 sin repetir hasta agotarlas (bolsa barajada; al rebarajar, la primera no es la
     ultima que sono); si KITT aun habla (su espera: lo que dura la frase y 30 cuadros mas) no corta: se apunta y suena
     una al acabar la espera (como mucho una pendiente).
   - Turbo boost (despegue) y aceleron: su frase en el acto (cortan a la anterior y olvidan la pendiente).
   - Mientras dura la espera, el motor y el derrape bajan a 0,35 (sfx_motor_duck). Van por el canal de la acompanante:
     KITT la corta y ella le corta a el (como entonces). */
static const uint16_t kitt_claxon_id[16] = { 0x1a0, 0x1a1, 0x1a2, 0x1a3, 0x1a4, 0x1a5, 0x1a6, 0x1a7, 0x1a8, 0x1a9, 0x1aa,
                                            0x1ab, 0x1ac, 0x1ad, 0x1ae, 0x1b0 };
static void kitt_di(int id, const char *que)
{
    sfx_voz(id); sfx_motor_duck(1); kitt_espera = sfx_voz_cuadros(id) + 30; kitt_pend = 0;
    dbglog(DBG_INFO, "VOCES: KITT %s 0x%x (%d cuadros)\n", que, id, kitt_espera);
}
void voces_kitt_claxon(void)
{
    int k, j, t;
    if (!listo || !sfx_voz_hay(kitt_claxon_id[0])) return;
    if (kitt_espera > 0) { kitt_pend = 1; return; }
    if (kitt_n <= 0) {                                  /* la bolsa: barajada (Fisher-Yates), se saca por el final */
        for (k = 0; k < 16; k++) kitt_bolsa[k] = k;
        for (k = 16; k > 1; k--) { j = rand() % k; t = kitt_bolsa[k - 1]; kitt_bolsa[k - 1] = kitt_bolsa[j]; kitt_bolsa[j] = t; }
        if (kitt_claxon_id[kitt_bolsa[15]] == kitt_ult) { t = kitt_bolsa[0]; kitt_bolsa[0] = kitt_bolsa[15]; kitt_bolsa[15] = t; }
        kitt_n = 16;
    }
    kitt_ult = kitt_claxon_id[kitt_bolsa[--kitt_n]];
    kitt_di(kitt_ult, "claxon");
}
void voces_kitt_turbo(void) { if (listo && sfx_voz_hay(0x1af)) kitt_di(0x1af, "turbo"); }
void voces_kitt_aceleron(void) { if (listo && sfx_voz_hay(0x1b1)) kitt_di(0x1b1, "aceleron"); }
int voces_kitt_hay(void) { return listo && sfx_voz_hay(kitt_claxon_id[0]); }
/* (Rev 2.15.45) las voces de la vaina (VAINA.DAT, tools/kitt_voces.py --vaina; las pone el usuario): 0x1c0 al encender el
   turbo, 0x1c1 en la salida, 0x1c2 tras un golpe de muro y 0x1c3..0x1c7 al azar al trazar bien; sin el fichero, nada */
void voces_vaina(int k) { if (listo && k >= 0 && k < 8 && sfx_voz_hay(0x1c0 + k) && kitt_espera <= 0) kitt_di(0x1c0 + k, "vaina"); }
static void kitt_paso(void)
{
    if (kitt_espera > 0 && !--kitt_espera) {
        sfx_motor_duck(0);
        if (kitt_pend) { kitt_pend = 0; voces_kitt_claxon(); }
    }
}
static void kitt_calla(void) { kitt_n = kitt_espera = kitt_pend = 0; sfx_motor_duck(0); }

void voces_meta(void) { if (listo) sfx_voz(0x16b); }
void voces_tiempo_fuera(void) { if (listo) sfx_voz(0x155); }
void voces_para(void) { if (listo) sfx_voz_calla(); kitt_pend = kitt_espera = 0; sfx_motor_duck(0); }

void voces_tiempo(int t)
{
    int mascara, objetivo;
    if (!listo) return;
    if (t < 0) t = 0;
    if (t > 600) return;
    if (t <= 240) { mascara = 3; objetivo = 2; }
    else if (t <= 420) { mascara = 7; objetivo = 5; }
    else { mascara = 15; objetivo = 12; }
    if ((t & mascara) == objetivo) sfx_voz(0x18d);
}

static int turno(int *k, int n) { int r = *k; if (++*k >= n) *k = 0; return r; }

/* las reacciones de 489A90 que tienen voz en el modo OutRun */
static void reacciona(const voces_coche_t *c)
{
    static const uint8_t grande[7] = { 0, 1, 0, 0, 1, 0, 0 };
    int k = c->choque - 1;
    if (c->t_choque > 0.0f) {                                   /* choque en curso */
        if (reaccion != R_AIRE) {
            if (k == 0 || k == 1 || k == 4) { reaccion = R_AIRE; sfx_voz((acomp == 9 || acomp == 10 ? T->aire9 : T->aire)[k == 0 ? 0 : k == 1 ? 1 : 2]); }
            else if (k == 6) reaccion = R_AIRE;
        }
    } else if (c->t_recup > 0.0f) {                             /* recuperacion */
        if (reaccion != R_ATERRIZA && reaccion != R_SALTO) {
            if (k >= 0 && k <= 6 && !grande[k]) { reaccion = R_SALTO; sfx_voz(T->salto[turno(&turno_salto, T->n_salto)]); }
            else { reaccion = R_ATERRIZA; sfx_voz(T->aterriza[turno(&turno_aterriza, T->n_aterriza)]); }
        }
    } else if (reaccion == R_AIRE && c->choque == 7) {          /* fin del estado 7 (animacion de 48A6BC) */
        reaccion = R_SALTO; sfx_voz(T->salto[turno(&turno_salto, T->n_salto)]);
    } else reaccion = R_NADA;
    if (c->contacto && c->t_choque > 0.0f && espera <= 0) { sfx_voz(T->choque[rand() % 5]); espera = 90; }
    /* Rev 2.9.3 (pedido: "todas las voces de la chica"): asustada (5C1540, alternando) y trompo (5C1548, alternando,
       150 pasos de espera) que el original solo dice en COAST 2 COAST (variantes 3 y 4). DESVIACION: tambien aqui.
       Asustada: al pasar muy cerca de un coche del trafico deprisa (la DC no tiene car+4 & 0x1000: lo marca demo/main.c);
       trompo: al empezar un choque del estado 7 (el trompo de 48A6BC) */
    {   static int ant_trompo, alt_a, alt_t;
        int trompo = c->t_choque > 0.0f && c->choque == 7;
        if (c->susto && c->t_choque <= 0.0f && espera <= 0) { sfx_voz(T->asustada[alt_a]); alt_a ^= 1; espera = 90; }
        if (trompo && !ant_trompo && espera <= 0) { sfx_voz(T->trompo[alt_t]); alt_t ^= 1; espera = 150; }
        ant_trompo = trompo;
    }
}

void voces_paso(const voces_coche_t *c)
{
    const com_t *e;
    if (!listo) return;
    kitt_paso();
    reacciona(c);
    if (infarto) { if (espera > 0) espera--; checkpoint = 0; return; }   /* 488BD0 / 488C90: solo OutRun (y red) */
    /* 488BD0 zona */
    if (checkpoint) zona_arma = 1;
    else if (zona_arma && c->en_etapa > 40.0f) {
        for (e = T->zona; e < T->zona + 8 && e->prio >= 0; e++)
            if (e->a == c->zona) { zona_arma = 0; pon_cola(e); break; }
    }
    pon_pendiente();
    /* 488C90 numero de derrapes */
    if (derr_visto && !com_vuelta && T->derrapes[0].prio >= 0) {
        for (e = T->derrapes; e < T->derrapes + 12 && e->prio >= 0; e++) {
            if (e->a != -1) {
                if (e->a == vueltas) { pon_cola(e); com_vuelta = 1; break; }
            } else if (e->b != -1 && e->c != -1) {
                if (e->b <= vueltas && e->c >= vueltas) { pon_cola(e); com_vuelta = 1; break; }
            } else if (e->b <= vueltas) {
                com_vuelta = 1;
                if (pend_n < 8) pend[pend_n++] = e;
            }
        }
    }
    pon_pendiente();
    /* 488220 derrape largo */
    if (T->largo[0].prio >= 0)
        for (e = T->largo; e < T->largo + 4 && e->prio >= 0; e++) {
            if (!com_l1 && e->a == derr_cuadros) { pon_cola(e); com_l1 = 1; }
            else if (!com_l2 && e->a == derr_cuadros) { pon_cola(e); com_l2 = 1; }
        }
    toca_cola();
    /* 4882B0 cuenta de derrapes */
    if (c->derrape && !derrapando) derrapando = 1;
    if (derrapando) {
        derr_cuadros++;
        if (derr_cuadros >= 120 && !derr_visto) { derr_visto = 1; vueltas++; }
    }
    if (!c->derrape && derrapando) derr_visto = derrapando = derr_cuadros = com_vuelta = com_l1 = com_l2 = 0;
    if (espera > 0) espera--;
    checkpoint = 0;
}
