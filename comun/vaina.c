/* vaina.c - la ley de la vaina de carreras (comun/vaina.h; docs/VAINA.md). Sin nada de la consola */
#include <math.h>
#include <string.h>
#include "vaina.h"

static float lim(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static float dif(float a) { while (a > 3.14159265f) a -= 6.2831853f; while (a < -3.14159265f) a += 6.2831853f; return a; }

void vaina_pend_inicia(vaina_pend_t *p) { memset(p, 0, sizeof *p); }

void vaina_pend_paso(vaina_pend_t *p, float rumbo, float v, float giro, int derrape, float dt)
{
    float wv, a, kc, acc, wv0;
    if (!(dt > 0.0f)) return;
    if (dt > 0.05f) dt = 0.05f;
    if (!p->hv_ok) { p->hv = rumbo; p->hv_ok = 1; }
    wv = dif(rumbo - p->hv) / dt; p->hv = rumbo;
    wv0 = p->wv;
    p->wv += (wv - p->wv) * lim(dt / VAINA_T_ALAT, 0.0f, 1.0f);
    a = v * p->wv;                                              /* centripeta: + hacia la derecha al girar a la derecha */
    /* lo que tira de la cabina: la lateral de los motores (la curva de la carretera) y, sobre todo, el giro que piden los
       propulsores (el volante): con el volante a la izquierda los motores tiran a la izquierda y la cabina, colgada de
       los cables, se va a la derecha aunque la carretera ya gire */
    a = VAINA_K_MUNDO * a + VAINA_K_GIRO * giro * lim(v / 80.0f, 0.0f, 1.2f);
    a = VAINA_A_SAT * tanhf(a / VAINA_A_SAT);
    p->alat += (a - p->alat) * lim(dt / VAINA_T_ALAT, 0.0f, 1.0f);
    kc = VAINA_KC * (derrape ? VAINA_KC_DERRAPE : 1.0f);
    /* la cabina, hacia fuera: con a_lat a la izquierda (< 0), th crece (a la derecha) */
    acc = -VAINA_W0 * VAINA_W0 * p->th - 2.0f * VAINA_Z0 * VAINA_W0 * p->w - kc * p->alat / VAINA_L;
    p->w += acc * dt; p->th += p->w * dt;
    if (p->th > VAINA_TH_MAX) { p->th = VAINA_TH_MAX; if (p->w > 0.0f) p->w *= -0.2f; }
    if (p->th < -VAINA_TH_MAX) { p->th = -VAINA_TH_MAX; if (p->w < 0.0f) p->w *= -0.2f; }
    /* la guinada propia: se queda atras al cambiar el giro (cola de un cuerpo arrastrado) */
    acc = -VAINA_W1 * VAINA_W1 * p->ph - 2.0f * VAINA_Z1 * VAINA_W1 * p->wp - VAINA_K1 * (p->wv - wv0) / dt;
    p->wp += acc * dt; p->ph = lim(p->ph + p->wp * dt, -VAINA_PH_MAX, VAINA_PH_MAX);
    /* los motores se inclinan hacia la curva (solo visual) */
    p->tilt += (lim(VAINA_TILT_GIRO * giro + 0.006f * p->alat, -VAINA_TILT_MAX, VAINA_TILT_MAX) - p->tilt) * lim(dt / VAINA_T_TILT, 0.0f, 1.0f);
}

float vaina_lateral(const vaina_pend_t *p) { return VAINA_L * sinf(p->th); }

float vaina_pared(float x, float lo, float hi, float v, float a, float dt)
{
    float z = VAINA_ZONA_0 + VAINA_ZONA_V * (v > 0.0f ? v : 0.0f), p, u, obj, k, d;
    if (hi - lo < 2.0f * z) z = (hi - lo) * 0.5f;               /* pasillo estrecho: la zona, como mucho, hasta el centro */
    if (z < 0.2f) z = 0.2f;
    if ((p = x - (hi - z)) > 0.0f) {                             /* cerca del borde derecho: el rumbo hacia la izquierda */
        u = lim(p / z, 0.0f, 1.5f);
        obj = -(VAINA_PARED_A0 + (VAINA_PARED_A1 - VAINA_PARED_A0) * u);
        if (a <= obj) return 0.0f;
        k = (VAINA_PARED_K0 + VAINA_PARED_K1 * u) * dt;
        d = obj - a; return d < -k ? -k : d;
    }
    if ((p = (lo + z) - x) > 0.0f) {                             /* y el izquierdo */
        u = lim(p / z, 0.0f, 1.5f);
        obj = VAINA_PARED_A0 + (VAINA_PARED_A1 - VAINA_PARED_A0) * u;
        if (a >= obj) return 0.0f;
        k = (VAINA_PARED_K0 + VAINA_PARED_K1 * u) * dt;
        d = obj - a; return d > k ? k : d;
    }
    return 0.0f;
}

float vaina_carga(float carga, float dt, int linea, int rebufo)
{
    carga += dt * (1.0f / VAINA_CARGA_T + (linea ? 1.0f / VAINA_CARGA_LINEA : 0.0f) + (rebufo ? 1.0f / VAINA_CARGA_REB : 0.0f));
    return carga > 1.0f ? 1.0f : carga;
}
