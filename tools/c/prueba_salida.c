/*
 * prueba_salida.c - banco en PC de la salida: el gas en la cuenta atras (docs/START_BURNOUT.md)
 *
 * gcc -O2 -std=gnu99 -Wall -I../../comun prueba_salida.c ../../comun/or2_fisica.c -lm -o prueba_salida
 * ./prueba_salida PARAM.DAT [modelo (6)] [caso: traza de ese caso]      REDONDEO=cero: como la FPU de la PS2 / SH4
 *
 * Cuadros de la escena: 0 empieza, 60 "3", 120 "2" (empieza GAME: se leen los pedales), 180 "1", 240 GO. La demo llama a
 * or2_paso igual (demo/main.c, estado CUENTA). -DANTES: contra una or2_fisica anterior, sin or2_entrada_t.espera.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <fenv.h>
#include "or2_fisica.h"
#define GO 240
static const struct { const char *nom; int desde, hasta, otra; float gas, freno; int manual, sube; } CASO[] = {
    { "01 sin gas antes; a fondo en GO+30", 270, 9999, 9999, 1, 0, 0, -1 },
    { "02 25 % desde el principio", 0, 9999, 9999, 0.25f, 0, 0, -1 },
    { "03 50 % desde el principio", 0, 9999, 9999, 0.5f, 0, 0, -1 },
    { "04 75 % desde el principio", 0, 9999, 9999, 0.75f, 0, 0, -1 },
    { "05 100 % desde el principio", 0, 9999, 9999, 1, 0, 0, -1 },
    { "06 100 % en el 3", 60, 9999, 9999, 1, 0, 0, -1 },
    { "07 100 % en el 2", 125, 9999, 9999, 1, 0, 0, -1 },
    { "08 100 % en el 1", 185, 9999, 9999, 1, 0, 0, -1 },
    { "09 100 % en el GO", 240, 9999, 9999, 1, 0, 0, -1 },
    { "11 a fondo 130-200, suelta, GO", 130, 200, 240, 1, 0, 0, -1 },
    { "11b a fondo 130-225, suelta, GO", 130, 225, 240, 1, 0, 0, -1 },
    { "12 gas y freno hasta el GO", 130, 9999, 9999, 1, 1, 0, -1 },
    { "13 manual, 100 % desde el 2", 130, 9999, 9999, 1, 0, 1, -1 },
    { "13b manual, 100 % en el GO", 240, 9999, 9999, 1, 0, 1, -1 },
    { "13c manual, 2a antes del GO y gas", 130, 9999, 9999, 1, 0, 1, 180 },
    { "13d manual, 2a antes, gas en el GO", 240, 9999, 9999, 1, 0, 1, 180 },
};
static float f[65536];
static or2_choques_t ch;
int main(int argc, char **argv)
{
    FILE *q = argc > 1 ? fopen(argv[1], "rb") : NULL;
    int modelo = argc > 2 ? atoi(argv[2]) : 6, traza = argc > 3 ? atoi(argv[3]) : -1, col, k, i;
    or2_param_t p; size_t n;
    if (!q) { fprintf(stderr, "uso: %s PARAM.DAT [modelo] [caso]\n", argv[0]); return 1; }
    n = fread(f, 1, sizeof f, q); fclose(q);
    if (getenv("REDONDEO") && !strcmp(getenv("REDONDEO"), "cero")) fesetround(FE_TOWARDZERO);
    or2_carga_choques(f, (uint32_t)n, &ch); col = or2_columna_modelo(&ch, modelo);
    if (col < 0 || or2_carga_param(f, 200, col, &p)) { fprintf(stderr, "modelo %d: sin columna\n", modelo); return 1; }
    p.modelo = modelo;
    if (!memcmp((char *)f + n - 652, "PAR2", 4)) or2_carga_par_manual(&p, (const float *)((char *)f + n - 648));
    or2_carga_curvas(&p, f + 200 * OR2_COLUMNAS, f + 200 * OR2_COLUMNAS + 162);
    if (traza < 0) printf("modelo %d (columna %d): masa %.0f, corte %.0f rpm\n%-37s rpm GO   max antes  mueve | s a 100 | m a 1s  2s   3s    5s | patina: cuadros  max  agarre min\n",
                          modelo, col, (double)p.masa, (double)(p.w_corte * 9.54929638f), "caso");
    for (k = 0; k < (int)(sizeof CASO / sizeof CASO[0]); k++) {
        or2_coche_t c; or2_entrada_t e; float d = 0, dant = 0, dt[4] = { 0 }, smax = 0, emin = 1, t100 = 0; int rgo = 0, rmax = 0, npat = 0;
        or2_coloca(&c, &p, 0, 0); memset(&e, 0, sizeof e); e.mu = 1; e.en_suelo = 1; e.manual = CASO[k].manual;
        for (i = 0; i < GO + 600; i++) {
            int pisa = (i >= CASO[k].desde && i < CASO[k].hasta) || i >= CASO[k].otra, lee = i >= 120;
            float pr, om, sl;
#ifdef ANTES
            lee = i > GO;
#else
            e.espera = i >= 120 && i < GO;
#endif
            e.acelerador = lee && pisa ? CASO[k].gas : 0; e.freno = lee && pisa && i < GO ? CASO[k].freno : 0;
            e.cambio_pide = i == CASO[k].sube || (e.manual && i > GO && c.rpm > 8300 && !c.cambio && c.embrague >= 255 && c.marcha < p.marchas);
            or2_paso(&c, &p, &e, 0);
            if (i < GO) { dant += c.vel_mf; if (c.rpm_i > rmax) rmax = c.rpm_i; } else d += c.vel_mf;
            if (i == GO) rgo = c.rpm_i;
            pr = fabsf(c.r[2].vel / p.radio[1] * cosf(c.r[2].desliz * 9.58738019e-05f)); om = fabsf(c.r[2].omega);
            sl = om > pr && c.velocidad > 0.2f ? (om - pr) / om : 0;
            if (i >= GO && c.r[2].esc < 0.999f && sl > 0) { npat++; if (sl > smax) smax = sl; if (c.r[2].esc < emin) emin = c.r[2].esc; }
            if (!t100 && c.velocidad_hud >= 100) t100 = (i - GO + 1) / OR2_HZ;
            if (i == GO + 60) dt[0] = d;
            if (i == GO + 120) dt[1] = d;
            if (i == GO + 181) dt[2] = d;
            if (i == GO + 301) dt[3] = d;
            if (k == traza) printf("%d gas %d/%d fr %d rpm %d hud %d m%d emb %d/%d v %.9g kmh %.2f w %.9g esc %.4f desl %.3f lim %.2f s %.9g psi %.9g alt %.9g\n",
                                   i, c.pedal_ac, c.ac_motor, c.freno_op, c.rpm_i, c.rpm_suave, c.marcha, c.embrague, c.emb_estado, (double)c.vy, (double)c.velocidad_hud,
                                   (double)c.r[2].omega, (double)c.r[2].esc, (double)sl, (double)c.limitador, (double)(dant + d), (double)c.psi, (double)c.alt);
        }
        if (traza < 0) printf("%-37s %5d  %5d  %7.4f m | %5.2f  | %4.2f %5.2f %5.2f %6.2f |  %3d  %.2f  %.2f\n", CASO[k].nom, rgo, rmax, (double)dant, (double)t100, (double)dt[0],
                              (double)dt[1], (double)dt[2], (double)dt[3], npat, (double)smax, (double)emin);
    }
    return 0;
}
