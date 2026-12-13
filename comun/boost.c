/*
 * boost.c - el "turbo boost" del Firebird: cuentas de la barra, del salto y de las zonas (ver boost.h).
 * Sin estado propio ni KallistiOS: lo llama demo/main.c (boost_*) y lo prueban tools/pruebas/test_boost.py y
 * tools/c/prueba_boost.c en el anfitrion.
 */
#include <math.h>
#include <string.h>
#include "boost.h"

static float limita(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
static uint32_t lee16(const uint8_t *p);

float boost_carga_paso(float carga, int derrapa, float desliz, float kmh, float dt)
{
    float d = fabsf(desliz);
    if (!derrapa || d < BOOST_DESLIZ_MIN || kmh < BOOST_KMH_CARGA || !(dt > 0.0f)) return carga;
    carga += dt / BOOST_T_LLENA * limita(d / BOOST_DESLIZ_REF, BOOST_RITMO_MIN, BOOST_RITMO_MAX);
    return carga > 1.0f ? 1.0f : carga;
}

float boost_cima(float techo) { return (techo > 0.0f ? techo : 0.0f) + BOOST_SOBRE; }
float boost_tiempo(float cima) { return sqrtf(8.0f * cima / BOOST_G); }
float boost_distancia(float v, float t_vuelo) { return v * (t_vuelo + BOOST_MARGEN_T) + BOOST_MARGEN_M; }
float boost_altura(float cima, float u) { u = limita(u, 0.0f, 1.0f); return 4.0f * cima * u * (1.0f - u); }
float boost_cabeceo(float u) { u = limita(u, 0.0f, 1.0f); return BOOST_CABECEO * sinf(6.28318531f * u); }
float boost_bajo(float h, float cabeceo, float medio) { return h - medio * fabsf(sinf(cabeceo)); }

void boost_despega(boost_vuelo_t *b, float cima, float v)
{
    b->fase = 1; b->t = 0.0f; b->cima = cima; b->T = boost_tiempo(cima); b->v = v;
    b->h = 0.0f; b->cab = 0.0f; b->vh = 4.0f * cima / b->T; b->t_apoyo = 0.0f; b->apoyado = 0;
}

static int toca(boost_vuelo_t *b) { b->fase = 0; b->h = b->vh = b->cab = 0.0f; b->apoyado = 0; return 1; }

int boost_vuelo_paso(boost_vuelo_t *b, float dt, float apoyo)
{
    return boost_vuelo_crucero(b, dt, apoyo, 0.0f);
}

int boost_vuelo_crucero(boost_vuelo_t *b, float dt, float apoyo, float crucero)
{
    b->apoyado = 0;
    if (b->fase == 1) {
        float u;
        float arco = b->T - crucero;
        b->t += dt;
        float pausa = limita(b->t - arco * 0.5f, 0.0f, crucero);
        u = (b->t - pausa) / arco;
        if (u < 1.0f) {
            float h = boost_altura(b->cima, u);
            if (h >= apoyo) {                                   /* la parabola, libre */
                b->h = h; b->cab = boost_cabeceo(u); b->vh = 4.0f * b->cima / arco * (1.0f - 2.0f * u);
                return 0;
            }
        } else if (!(apoyo > 0.0f)) return toca(b);
        b->fase = 3; b->h = apoyo; b->vh = 0.0f;                /* la parabola ya va por debajo del techo: se apoya */
        b->cab *= 0.8f; b->apoyado = 1; b->t_apoyo += dt;
        return 0;
    }
    if (b->fase == 2 || b->fase == 3) {
        b->vh -= BOOST_G * dt; b->h += b->vh * dt;
        b->cab *= 0.8f;                                         /* (se endereza en ~0,1 s) */
        if (b->h <= apoyo) {
            if (!(apoyo > 0.0f)) return toca(b);
            b->h = apoyo; b->vh = 0.0f; b->apoyado = 1; b->t_apoyo += dt;
        }
    }
    return 0;
}

void boost_golpe(boost_vuelo_t *b)
{
    if (b->fase != 1 && b->fase != 3 && b->fase != 4) return;
    b->fase = 2; b->apoyado = 0;
    if (b->vh > 0.0f) b->vh = 0.0f;                             /* subiendo: el golpe lo para; bajando: sigue cayendo */
}

/* ---- Hover Conversion (boost.h) ---- */
float boost_carga_rebufo(float carga, int rebufo, float kmh, float dt)
{
    if (!rebufo || kmh < BOOST_KMH_CARGA || !(dt > 0.0f)) return carga;
    carga += dt / BOOST_T_REBUFO;
    return carga > 1.0f ? 1.0f : carga;
}

void boost_hover_despega(boost_vuelo_t *b, float cima, float v)
{
    memset(b, 0, sizeof *b);
    b->fase = 4; b->cima = cima; b->T = BOOST_HOVER_T; b->v = v;
}

int boost_hover_hay_que_bajar(float h, float t_resto)
{
    /* bajando a BOOST_HOVER_VZ: el despliegue empieza a BOOST_HOVER_VZ x BOOST_HOVER_PLIEGA m y su suelo baja al mismo
       ritmo, asi que tarda h / BOOST_HOVER_VZ (mas lo de un paso) */
    return t_resto <= (h > 0.0f ? h : 0.0f) / BOOST_HOVER_VZ + 0.02f;
}

int boost_hover_paso(boost_vuelo_t *b, float dt, float objetivo, float apoyo, int baja)
{
    float obj, d, suelo;
    if (b->fase != 4) return 0;
    b->apoyado = 0; b->t += dt;
    if (baja || boost_hover_hay_que_bajar(b->h, b->T - b->t)) b->baja = 1;
    obj = b->baja ? 0.0f : (objetivo > BOOST_HOVER_MIN ? objetivo : BOOST_HOVER_MIN);
    d = limita(obj - b->h, -BOOST_HOVER_VZ * dt, BOOST_HOVER_VZ * dt);
    b->h += d; b->vh = d / dt;
    if (!b->baja) b->pliegue = limita(b->pliegue + dt / BOOST_HOVER_PLIEGA, 0.0f, 1.0f);
    else if (b->h <= BOOST_HOVER_VZ * BOOST_HOVER_PLIEGA) b->pliegue = limita(b->pliegue - dt / BOOST_HOVER_PLIEGA, 0.0f, 1.0f);
    suelo = b->baja ? b->pliegue * BOOST_HOVER_VZ * BOOST_HOVER_PLIEGA : 0.0f;   /* no toca con las ruedas plegadas */
    if (b->h < suelo) { b->h = suelo; b->vh = 0.0f; }
    if (apoyo > 0.0f && b->h < apoyo) { b->h = apoyo; b->vh = 0.0f; b->apoyado = 1; b->t_apoyo += dt; }
    b->cab = limita(b->vh * 0.02f, -0.08f, 0.08f);              /* morro arriba al subir, abajo al bajar */
    if (b->baja && b->h <= 0.0005f && b->pliegue <= 0.0f && !(apoyo > 0.0f)) { b->pliegue = 0.0f; return toca(b); }
    return 0;
}

__attribute__((optimize("Os"))) int boost_libre_abre(boost_libre_t *l, const void *d, uint32_t tam)
{
    const uint8_t *b = d; uint32_t n, k;
    memset(l, 0, sizeof *l);
    if (!b || tam < 16 || memcmp(b, "VLO1", 4)) return -1;
    memcpy(&n, b + 4, 4);
    if (n > 256 || 16 + 4 * n > tam) return -1;
    for (k = 0; k < n; k++) {
        uint32_t o = lee16(b + 16 + 4 * k) * 2, c = lee16(b + 18 + 4 * k);
        if (o && (o < 16 + 4 * n || o + 4 * c > tam)) return -1;
    }
    l->d = b; l->tam = tam; l->n = n; memcpy(&l->tope, b + 8, 4); memcpy(&l->paso, b + 12, 4);
    if (!(l->paso > 0.5f) || !(l->tope > 0.0f)) { memset(l, 0, sizeof *l); return -1; }
    return 0;
}

float boost_libre(const boost_libre_t *l, int seg, float s, float largo)
{
    const uint8_t *p; uint32_t o, c, k; int i0, i1; float m;
    if (!l->d || seg < 0 || (uint32_t)seg >= l->n) return l->d ? l->tope : 1e9f;
    m = l->tope;
    o = lee16(l->d + 16 + 4 * (uint32_t)seg) * 2; c = lee16(l->d + 18 + 4 * (uint32_t)seg);
    if (!o) return m;
    i0 = (int)floorf(s / l->paso); i1 = (int)floorf((s + (largo > 0.0f ? largo : 0.0f)) / l->paso);
    for (k = 0, p = l->d + o; k < c; k++, p += 4) {
        int a = (int)lee16(p), b = a + p[2];
        if (b >= i0 && a <= i1 && p[3] * 0.1f < m) m = p[3] * 0.1f;
    }
    return m;
}

float boost_t_caida(float h, float vh)
{
    if (!(h > 0.0f)) return 0.0f;
    return (vh + sqrtf(vh * vh + 2.0f * BOOST_G * h)) / BOOST_G;
}

/* SALTO.DAT: 'SLT1', u32 n, f32 libre, f32 k_max; n x (u16 desplazamiento / 2, u16 intervalos); intervalos (u16 s0,
   u16 s1 en octavos de metro) */
static uint32_t lee16(const uint8_t *p) { return p[0] | (uint32_t)p[1] << 8; }
int boost_zonas_abre(boost_zonas_t *z, const void *d, uint32_t tam)
{
    const uint8_t *b = d; uint32_t n, k;
    memset(z, 0, sizeof *z);
    if (!b || tam < 16 || memcmp(b, "SLT1", 4)) return -1;
    memcpy(&n, b + 4, 4);
    if (n > 256 || 16 + 4 * n > tam) return -1;
    for (k = 0; k < n; k++) {
        uint32_t o = lee16(b + 16 + 4 * k) * 2, c = lee16(b + 18 + 4 * k);
        if (o && (o < 16 + 4 * n || o + 4 * c > tam)) return -1;
    }
    z->d = b; z->tam = tam; z->n = n; memcpy(&z->libre, b + 8, 4);
    return 0;
}
static const uint8_t *zona_de(const boost_zonas_t *z, int seg, uint32_t *c)
{
    uint32_t o;
    *c = 0;
    if (!z->d || seg < 0 || (uint32_t)seg >= z->n) return NULL;
    o = lee16(z->d + 16 + 4 * (uint32_t)seg) * 2; *c = lee16(z->d + 18 + 4 * (uint32_t)seg);
    return o ? z->d + o : NULL;
}
int boost_zona(const boost_zonas_t *z, int seg, float s, float largo)
{
    uint32_t c, k; const uint8_t *p = zona_de(z, seg, &c); float a = s * 8.0f, b = (s + largo) * 8.0f;
    if (!p || !(largo >= 0.0f)) return 0;
    for (k = 0; k < c; k++, p += 4)
        if (a >= (float)lee16(p) && b <= (float)lee16(p + 2)) return 1;
    return 0;
}
float boost_zona_metros(const boost_zonas_t *z, int seg, int *n)
{
    uint32_t c, k, t = 0; const uint8_t *p = zona_de(z, seg, &c);
    if (n) *n = p ? (int)c : 0;
    if (!p) return 0.0f;
    for (k = 0; k < c; k++, p += 4) t += lee16(p + 2) - lee16(p);
    return (float)t * 0.125f;
}

int boost_calzada(const float *f, int nb, float lim_der, float x, float *xa, float *xb)
{
    int k, c = -1, a, b;
#define X0(k) f[2 * (k)]
#define X1(k) ((k) < nb - 1 ? f[2 * (k) + 2] : lim_der)
#define VALE(k) (X1(k) - X0(k) >= 0.01f)
#define CARR(k) ((BOOST_CARRETERA >> ((int)f[2 * (k) + 1] & 31)) & 1u)
    for (k = 0; k < nb; k++) if (VALE(k) && X0(k) <= x && x < X1(k)) c = k;
    if (c < 0 || !CARR(c)) return 0;
    for (a = c; ; ) {                                           /* hacia la izquierda, saltando las franjas vacias */
        for (k = a - 1; k >= 0 && !VALE(k); k--) ;
        if (k < 0 || !CARR(k) || fabsf(X1(k) - X0(a)) > 0.05f) break;
        a = k;
    }
    for (b = c; ; ) {
        for (k = b + 1; k < nb && !VALE(k); k++) ;
        if (k >= nb || !CARR(k) || fabsf(X0(k) - X1(b)) > 0.05f) break;
        b = k;
    }
    *xa = X0(a); *xb = X1(b);
    return 1;
#undef X0
#undef X1
#undef VALE
#undef CARR
}

int boost_solapa(float ax, float ay, float ra, const float *ca, float bx, float by, float rb, const float *cb, float m)
{
    float c0 = cosf(ra), s0 = sinf(ra), c1 = cosf(rb), s1 = sinf(rb), x0 = 1e9f, x1 = -1e9f, z0 = 1e9f, z1 = -1e9f; int i;
    for (i = 0; i < 4; i++) {
        float x = i < 2 ? ca[0] : ca[3], z = (i == 0 || i == 3) ? ca[2] : ca[5];
        float dx = ax + x * c0 - z * s0 - bx, dy = ay - x * s0 - z * c0 - by, lx = dx * c1 - dy * s1, lz = -dx * s1 - dy * c1;
        if (lx < x0) x0 = lx;
        if (lx > x1) x1 = lx;
        if (lz < z0) z0 = lz;
        if (lz > z1) z1 = lz;
    }
    return x1 > cb[3] && x0 < cb[0] && z1 > cb[5] - m && z0 < cb[2] + m;
}

uint32_t boost_sup_vuelo(int fase, uint32_t sup) { return fase == 4 ? 2u : sup; }
