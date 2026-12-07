/*
 * prueba_boost.c - banco de pruebas en el anfitrion para comun/boost.c (el turbo boost del Firebird)
 *
 * gcc -O2 -std=gnu99 -Wall -I../../comun prueba_boost.c ../../comun/boost.c -lm -o prueba_boost
 *   prueba_boost carga <derrapa 0|1> <deriva grados> <km/h> <dt>     pasos hasta llenar la barra (0: no se llena) y la carga
 *   prueba_boost ley <techo m>                                       cima, tiempo de vuelo y metros a 150 / 220 / 290 km/h
 *   prueba_boost curva <cima> <n>                                    n + 1 muestras: u, altura, cabeceo, punto mas bajo
 *   prueba_boost vuelo <cima> <v> <dt> [u del golpe]                 un vuelo paso a paso: t, fase, h, vh, cabeceo, v
 *   prueba_boost zona <SALTO.DAT>                                    de la entrada "seg s largo" por linea: 1 / 0
 *   prueba_boost calzada                                             de la entrada "x lim f0 m0 .. f9 m9": 1 xa xb / 0
 * La usa tools/pruebas/test_boost.py. Sin datos del juego.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "boost.h"

#define HUD 0.627604187f                                        /* el factor del velocimetro (PARAM.DAT 0x2438) */

int main(int n, char **a)
{
    if (n >= 6 && !strcmp(a[1], "carga")) {
        float c = 0.0f, dt = (float)atof(a[5]); int k, lleno = 0;
        for (k = 1; k <= 100000 && !lleno; k++) {
            float d = boost_carga_paso(c, atoi(a[2]), (float)atof(a[3]), (float)atof(a[4]), dt);
            if (d < c || d > 1.0f) { printf("ERROR la carga baja o pasa de 1\n"); return 1; }
            c = d; if (c >= 1.0f) lleno = k;
        }
        printf("%d %.6f\n", lleno, (double)c);
    } else if (n >= 3 && !strcmp(a[1], "ley")) {
        float cima = boost_cima((float)atof(a[2])), T = boost_tiempo(cima); int k;
        printf("%.6f %.6f", (double)cima, (double)T);
        for (k = 150; k <= 290; k += 70) { float v = (float)k / (3.6f * HUD); printf(" %.3f %.3f", (double)(v * T), (double)boost_distancia(v, T)); }
        printf("\n");
    } else if (n >= 4 && !strcmp(a[1], "curva")) {
        float cima = (float)atof(a[2]); int m = atoi(a[3]), k;
        for (k = 0; k <= m; k++) {
            float u = (float)k / (float)m, h = boost_altura(cima, u), c = boost_cabeceo(u);
            printf("%.6f %.6f %.6f %.6f\n", (double)u, (double)h, (double)c, (double)boost_bajo(h, c, 2.23f));
        }
    } else if (n >= 5 && !strcmp(a[1], "vuelo")) {
        boost_vuelo_t b; float dt = (float)atof(a[4]), ug = n >= 6 ? (float)atof(a[5]) : -1.0f; int k, toca = 0;
        memset(&b, 0, sizeof b);
        boost_despega(&b, (float)atof(a[2]), (float)atof(a[3]));
        printf("%.6f %d %.6f %.6f %.6f %.6f\n", (double)b.t, b.fase, (double)b.h, (double)b.vh, (double)b.cab, (double)b.v);
        for (k = 1; k <= 100000 && !toca; k++) {
            if (ug >= 0.0f && b.fase == 1 && b.t / b.T >= ug) boost_golpe(&b);
            toca = boost_vuelo_paso(&b, dt);
            printf("%.6f %d %.6f %.6f %.6f %.6f\n", (double)(k * dt), b.fase, (double)b.h, (double)b.vh, (double)b.cab, (double)b.v);
        }
    } else if (n >= 3 && !strcmp(a[1], "zona")) {
        static unsigned char d[65536]; boost_zonas_t z; FILE *f = fopen(a[2], "rb"); size_t t; int seg; float s, l;
        if (!f) return 2;
        t = fread(d, 1, sizeof d, f); fclose(f);
        if (boost_zonas_abre(&z, d, (uint32_t)t)) { printf("ROTO\n"); return 0; }
        printf("%u %.4f\n", (unsigned)z.n, (double)z.libre);
        while (scanf("%d %f %f", &seg, &s, &l) == 3) {
            if (l < -1.5f) { int c; float m = boost_zona_metros(&z, seg, &c); printf("%.3f %d\n", (double)m, c); }
            else printf("%d\n", boost_zona(&z, seg, s, l));
        }
    } else if (n >= 2 && !strcmp(a[1], "calzada")) {
        float x, lim, f[20], xa, xb; int k;
        for (;;) {
            if (scanf("%f %f", &x, &lim) != 2) break;
            for (k = 0; k < 20; k++) if (scanf("%f", &f[k]) != 1) return 0;
            if (boost_calzada(f, 10, lim, x, &xa, &xb)) printf("1 %.4f %.4f\n", (double)xa, (double)xb); else printf("0\n");
        }
    } else { fprintf(stderr, "uso: ver la cabecera de prueba_boost.c\n"); return 2; }
    return 0;
}
