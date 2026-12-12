/* ecto.c - la ley de la caza del Ecto-1 (ver ecto.h). Sin nada de la consola. */
#include <math.h>
#include "ecto.h"

void ecto_inicia(ecto_t *e)
{
    e->fase = 0; e->t = 0.0f; e->puerta = 0.0f; e->arrastre = 0.0f; e->premio = 0.0f; e->objetivo = -1; e->cazado = 0; e->cazas = 0;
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

int ecto_listo(const ecto_t *e) { return e->fase == 0 && e->premio <= 0.0f; }

void ecto_pierde(ecto_t *e)
{
    if (e->fase == 1 || e->fase == 2) { e->fase = 3; e->t = (1.0f - e->puerta) * ECTO_T_CIERRA; }
    e->objetivo = -1; e->arrastre = 0.0f;
}

int ecto_paso(ecto_t *e, int boton, int objetivo, float dt)
{
    int empieza = 0;
    if (!(dt > 0.0f)) dt = 0.0f;
    if (dt > 0.25f) dt = 0.25f;
    e->cazado = 0;
    if (e->premio > 0.0f) { e->premio -= dt; if (e->premio < 0.0f) e->premio = 0.0f; }
    switch (e->fase) {
    case 0:
        if (boton && e->premio <= 0.0f && objetivo >= 0) {
            e->fase = 1; e->t = 0.0f; e->objetivo = objetivo; e->arrastre = 0.0f; empieza = 1;
        }
        break;
    case 1:
        e->t += dt; e->puerta = e->t / ECTO_T_ABRE;
        if (e->puerta >= 1.0f) { e->puerta = 1.0f; e->fase = 2; e->t = 0.0f; }
        break;
    case 2: {
        float u;
        e->t += dt; u = e->t / ECTO_T_RAYO;
        if (u >= 1.0f) {                    /* llega: cazado, premio y a recoger */
            e->arrastre = 1.0f; e->cazado = 1; e->cazas++; e->premio = ECTO_T_PREMIO; e->fase = 3; e->t = 0.0f;
        } else e->arrastre = u * u * (3.0f - 2.0f * u);
        break;
    }
    default:
        e->t += dt; e->puerta = 1.0f - e->t / ECTO_T_CIERRA;
        if (e->puerta <= 0.0f) { e->puerta = 0.0f; e->fase = 0; e->t = 0.0f; e->objetivo = -1; e->arrastre = 0.0f; }
        break;
    }
    return empieza;
}
