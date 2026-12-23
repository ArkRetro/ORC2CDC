/* ecto.c - la ley de la caza del Ecto-1 (ver ecto.h). Sin nada de la consola. */
#include <math.h>
#include "ecto.h"

void ecto_inicia(ecto_t *e)
{
    e->fase = 0; e->t = 0.0f; e->puerta = 0.0f; e->asiento = 0.0f; e->arrastre = 0.0f; e->premio = 0.0f; e->objetivo = -1;
    e->t_rayo = ECTO_T_RAYO;
    e->cazado = 0; e->cazas = 0; e->hecho = 0; e->acelera = 0;
}

int ecto_elige(const float (*rel)[2], const unsigned char *vale, int n)
{
    int i, mejor = -1; float d2m = ECTO_ALCANCE * ECTO_ALCANCE;
    const float tg = tanf(ECTO_CONO);
    for (i = 0; i < n; i++) {
        const float x = rel[i][0], z = rel[i][1], d2 = x * x + z * z;
        if (!vale[i] || z < ECTO_MINIMO || d2 > d2m || fabsf(x) > z * tg) continue;
        d2m = d2; mejor = i;
    }
    return mejor;
}

float ecto_t_rayo(float d)
{
    float u;
    if (!(d > ECTO_CERCA)) return ECTO_T_RAYO;
    u = (d - ECTO_CERCA) / (ECTO_ALCANCE - ECTO_CERCA); if (u > 1.0f) u = 1.0f;
    return ECTO_T_RAYO + (ECTO_T_RAYO_MAX - ECTO_T_RAYO) * u;
}

int ecto_listo(const ecto_t *e) { return e->fase == 0 && e->premio <= 0.0f; }

float ecto_tramo(float u, float a, float b)
{
    u = (u - a) / (b - a);
    if (!(u > 0.0f)) return 0.0f;
    if (u >= 1.0f) return 1.0f;
    return u * u * (3.0f - 2.0f * u);
}

void ecto_pierde(ecto_t *e)
{
    if (e->fase >= 1 && e->fase <= 3) {     /* sin premio: el asiento vuelve (si habia salido) y la puerta se cierra */
        if (e->asiento > 0.0f) { e->fase = 4; e->t = (1.0f - e->asiento) * ECTO_T_ENTRA; }
        else { e->fase = 5; e->t = (1.0f - e->puerta) * ECTO_T_CIERRA; }
    }
    e->objetivo = -1; e->arrastre = 0.0f;
}

int ecto_paso(ecto_t *e, int boton, int objetivo, float dt)
{
    int empieza = 0;
    if (!(dt > 0.0f)) dt = 0.0f;
    if (dt > 0.25f) dt = 0.25f;
    e->cazado = 0; e->acelera = 0;
    if (e->premio > 0.0f) { e->premio -= dt; if (e->premio < 0.0f) e->premio = 0.0f; }
    switch (e->fase) {
    case 0:
        if (boton && e->premio <= 0.0f && objetivo >= 0) {
            e->fase = 1; e->t = 0.0f; e->objetivo = objetivo; e->arrastre = 0.0f; e->hecho = 0; e->t_rayo = ECTO_T_RAYO; empieza = 1;
        }
        break;
    case 1:                                 /* la puerta se abre */
        e->t += dt; e->puerta = e->t / ECTO_T_ABRE;
        if (e->puerta >= 1.0f) { e->puerta = 1.0f; e->fase = 2; e->t = 0.0f; }
        break;
    case 2:                                 /* el asiento sale */
        e->t += dt; e->asiento = e->t / ECTO_T_SALE;
        if (e->asiento >= 1.0f) { e->asiento = 1.0f; e->fase = 3; e->t = 0.0f; }
        break;
    case 3: {                               /* el rayo: el coche llega */
        float u;
        e->t += dt; u = e->t / (e->t_rayo > 0.05f ? e->t_rayo : ECTO_T_RAYO);
        if (u >= 1.0f) { e->arrastre = 1.0f; e->cazado = 1; e->hecho = 1; e->cazas++; e->fase = 4; e->t = 0.0f; }
        else e->arrastre = u * u * (3.0f - 2.0f * u);
        break;
    }
    case 4:                                 /* el asiento entra */
        e->t += dt; e->asiento = 1.0f - e->t / ECTO_T_ENTRA;
        if (e->asiento <= 0.0f) { e->asiento = 0.0f; e->fase = 5; e->t = 0.0f; }
        break;
    default:                                /* la puerta se cierra; cerrada, el premio (si se cazo) */
        e->t += dt; e->puerta = 1.0f - e->t / ECTO_T_CIERRA;
        if (e->puerta <= 0.0f) {
            e->puerta = 0.0f; e->fase = 0; e->t = 0.0f; e->objetivo = -1; e->arrastre = 0.0f;
            if (e->hecho) { e->acelera = 1; e->premio = ECTO_T_PREMIO; e->hecho = 0; }
        }
        break;
    }
    return empieza;
}

float ecto_guia_peso(float peso, int on, float dt)
{
    if (on) return 1.0f;
    peso -= dt / ECTO_GUIA_T_SUELTA;
    return peso > 0.0f ? peso : 0.0f;
}

void ecto_guia_paso(const ecto_guia_t *g, float *x, float *a, float *d, float a_libre, float d_libre, float v, float giro, float dt)
{
    const float p = g->peso, k = dt / (ECTO_GUIA_T_ENDEREZA + dt), x0 = *x, c = ECTO_GUIA_CORRIGE * dt;
    float ag, xn;
    if (!(p > 0.0f)) { *a = a_libre; *d = d_libre; return; }
    if (giro > 1.0f) giro = 1.0f; else if (giro < -1.0f) giro = -1.0f;
    giro = fabsf(giro) <= ECTO_GUIA_ZONA ? 0.0f : (giro - (giro > 0.0f ? ECTO_GUIA_ZONA : -ECTO_GUIA_ZONA)) / (1.0f - ECTO_GUIA_ZONA);
    giro += g->aparta;                                      /* (Rev 2.15.42) hacia el hueco del trafico */
    if (giro > 1.0f) giro = 1.0f; else if (giro < -1.0f) giro = -1.0f;
    ag = *a - *a * k;                                       /* hacia la carretera */
    *a = a_libre + (ag - a_libre) * p;
    *d = d_libre + (*d - *d * k - d_libre) * p;
    xn = x0 + (v * sinf(*a) + giro * (g->lateral > 0.0f ? g->lateral : ECTO_GUIA_LATERAL) * p) * dt;
    if (x0 < g->x_lo) xn = x0 + c < g->x_lo ? (xn > x0 + c ? xn : x0 + c) : (xn > g->x_lo ? xn : g->x_lo);
    else if (xn < g->x_lo) xn = g->x_lo;
    if (x0 > g->x_hi) xn = x0 - c > g->x_hi ? (xn < x0 - c ? xn : x0 - c) : (xn < g->x_hi ? xn : g->x_hi);
    else if (xn > g->x_hi) xn = g->x_hi;
    *x = xn;
}
