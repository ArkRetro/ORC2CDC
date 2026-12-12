/*
 * prueba_boost.c - banco de pruebas en el anfitrion para comun/boost.c (el turbo boost del Firebird)
 *
 * gcc -O2 -std=gnu99 -Wall -I../../comun prueba_boost.c ../../comun/boost.c -lm -o prueba_boost
 *   prueba_boost carga <derrapa 0|1> <deriva grados> <km/h> <dt>     pasos hasta llenar la barra (0: no se llena) y la carga
 *   prueba_boost ley <techo m>                                       cima, tiempo de vuelo y metros a 150 / 220 / 290 km/h
 *   prueba_boost curva <cima> <n>                                    n + 1 muestras: u, altura, cabeceo, punto mas bajo
 *   prueba_boost vuelo <cima> <v> <dt> [u del golpe]                 un vuelo paso a paso: t, fase, h, vh, cabeceo, v
 *   prueba_boost apoyo <cima> <v> <dt> <techo> <t0> <t1> [u golpe]   lo mismo con un techo de esa altura debajo entre t0
 *                                                                    y t1 s: t, fase, h, vh, cabeceo, v, apoyado, t_apoyo
 *   prueba_boost aceleron <punta> <objetivo> <dt> <t suelta> <pausa> [arm]   el aceleron (comun/turbo_taxi.c) paso a paso:
 *                                                                    freno 1,1 s y gas; a los <t suelta> s del disparo (< 0:
 *                                                                    nunca) el coche despega (turbo_taxi_suelta) y pasa
 *                                                                    <pausa> s en el aire (sin pasos); "arm": despega armado,
 *                                                                    antes del gas. t, estado, tope, acel, chispa, activo, v
 *   prueba_boost sobre <cima> <v> <vt> <medio largo> <techo> <d0> <dx>   un vuelo con un vehiculo (a vt m/s, de ese medio
 *                                                                    largo y ese techo) d0 m por delante y dx m al lado al despegar,
 *                                                                    con el orden del juego (el apoyo se decide un paso antes): clase
 *                                                                    (0 no lo toca, 2 golpe, 3 se apoya), holgura minima sobre el techo
 *                                                                    mientras lo tiene debajo (mirada 10 veces por paso), lo metido a
 *                                                                    lo largo al detectar el golpe, s apoyado y mayor cambio de altura
 *   prueba_boost hover <cima> <v> <dt> [baja s] [s0,s1,libre ...]   el vuelo largo del DeLorean (Hover Conversion) paso a
 *                                                                    paso con esos obstaculos (un VUELO.DAT de una etapa hecho
 *                                                                    aqui, puntos de 4 m) y el alto 1,38: t, fase, h, pliegue,
 *                                                                    s, libre en s; "baja s": aterrizaje pedido desde esa s
 *   prueba_boost rebufo <s> <dt>                                     la barra tras <s> s de rebufo a 200 km/h
 *   prueba_boost zona <SALTO.DAT>                                    de la entrada "seg s largo" por linea: 1 / 0
 *   prueba_boost sup fase sup                                        la superficie bajo la rueda (en vuelo, 2)
 *   prueba_boost calzada                                             de la entrada "x lim f0 m0 .. f9 m9": 1 xa xb / 0
 * La usa tools/pruebas/test_boost.py. Sin datos del juego.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "boost.h"
#include "turbo_taxi.h"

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
    } else if (n >= 5 && !strcmp(a[1], "hover")) {
        float cima = (float)atof(a[2]), v = (float)atof(a[3]), dt = (float)atof(a[4]), s = 0.0f, baja_s = n >= 6 ? (float)atof(a[5]) : -1.0f;
        static uint8_t buf[4096]; boost_libre_t l; boost_vuelo_t b; int k, nt = 0, toca = 0;
        memset(buf, 0, sizeof buf); memcpy(buf, "VLO1", 4);
        { uint32_t n1 = 1; float tope = 12.0f, paso = 4.0f; memcpy(buf + 4, &n1, 4); memcpy(buf + 8, &tope, 4); memcpy(buf + 12, &paso, 4); }
        for (k = 6; k < n; k++) {                               /* cada obstaculo: tramos de 256 puntos como mucho */
            float s0, s1, li; int i0, i1;
            if (sscanf(a[k], "%f,%f,%f", &s0, &s1, &li) != 3) continue;
            for (i0 = (int)(s0 / 4.0f), i1 = (int)(s1 / 4.0f); i0 <= i1; i0 += 256) {
                int j = i1 - i0 < 255 ? i1 - i0 : 255; uint8_t *q = buf + 20 + 4 * nt++;
                q[0] = (uint8_t)i0; q[1] = (uint8_t)(i0 >> 8); q[2] = (uint8_t)j; q[3] = (uint8_t)(li * 10.0f);
            }
        }
        buf[16] = 10; buf[17] = 0; buf[18] = (uint8_t)nt; buf[19] = 0;   /* la etapa 0: desde el byte 20 */
        if (boost_libre_abre(&l, buf, 20 + 4 * nt)) { printf("ERROR VLO1\n"); return 1; }
        boost_hover_despega(&b, cima, v);
        for (k = 1; k <= 100000 && !toca; k++) {
            float obj = boost_libre(&l, 0, s, v * BOOST_HOVER_ANTE) - 1.38f - BOOST_HOLGURA;
            if (obj > cima) obj = cima;
            s += v * dt;
            toca = boost_hover_paso(&b, dt, obj, 0.0f, baja_s >= 0.0f && s >= baja_s);
            printf("%.6f %d %.6f %.6f %.3f %.3f\n", (double)(k * dt), b.fase, (double)b.h, (double)b.pliegue, (double)s, (double)boost_libre(&l, 0, s, 0.0f));
        }
    } else if (n >= 4 && !strcmp(a[1], "rebufo")) {
        float c = 0.0f, t = (float)atof(a[2]), dt = (float)atof(a[3]); int k;
        for (k = 0; k * dt < t - 1e-6f; k++) c = boost_carga_rebufo(c, 1, 200.0f, dt);
        printf("%.6f %.6f\n", (double)c, (double)boost_carga_rebufo(0.5f, 0, 200.0f, dt));
    } else if (n >= 5 && (!strcmp(a[1], "vuelo") || !strcmp(a[1], "crucero"))) {
        float crucero = !strcmp(a[1], "crucero") ? 1.0f : 0.0f;
        boost_vuelo_t b; float dt = (float)atof(a[4]), ug = n >= 6 ? (float)atof(a[5]) : -1.0f; int k, toca = 0;
        memset(&b, 0, sizeof b);
        boost_despega(&b, (float)atof(a[2]), (float)atof(a[3]));
        b.T += crucero;
        printf("%.6f %d %.6f %.6f %.6f %.6f\n", (double)b.t, b.fase, (double)b.h, (double)b.vh, (double)b.cab, (double)b.v);
        for (k = 1; k <= 100000 && !toca; k++) {
            if (ug >= 0.0f && b.fase == 1 && b.t / b.T >= ug) boost_golpe(&b);
            toca = boost_vuelo_crucero(&b, dt, 0.0f, crucero);
            printf("%.6f %d %.6f %.6f %.6f %.6f\n", (double)(k * dt), b.fase, (double)b.h, (double)b.vh, (double)b.cab, (double)b.v);
        }
    } else if (n >= 8 && !strcmp(a[1], "apoyo")) {
        boost_vuelo_t b; float dt = (float)atof(a[4]), te = (float)atof(a[5]), t0 = (float)atof(a[6]), t1 = (float)atof(a[7]);
        float ug = n >= 9 ? (float)atof(a[8]) : -1.0f; int k, toca = 0;
        memset(&b, 0, sizeof b);
        boost_despega(&b, (float)atof(a[2]), (float)atof(a[3]));
        for (k = 1; k <= 100000 && !toca; k++) {
            float t = (float)k * dt, ap = t >= t0 && t < t1 && b.h > te && b.h - te < BOOST_APOYO_VENT + 1.0f ? te + BOOST_ROCE : 0.0f;
            if (ug >= 0.0f && (b.fase == 1 || b.fase == 3) && t / b.T >= ug) boost_golpe(&b);   /* (ug: del tiempo del vuelo previsto) */
            toca = boost_vuelo_paso(&b, dt, ap);
            printf("%.6f %d %.6f %.6f %.6f %.6f %d %.6f\n", (double)t, b.fase, (double)b.h, (double)b.vh, (double)b.cab, (double)b.v, b.apoyado, (double)b.t_apoyo);
        }
        printf("%.6f\n", (double)boost_t_caida(te + BOOST_ROCE, 0.0f));
    } else if (n >= 7 && !strcmp(a[1], "aceleron")) {
        turbo_taxi_t tt; float punta = (float)atof(a[2]), dt = (float)atof(a[4]), ts = (float)atof(a[5]), pausa = (float)atof(a[6]), v = punta * 0.8f, t = 0.0f, td = -1.0f;
        int arm = n >= 8 && !strcmp(a[7], "arm"), hecho = 0, k;
        memset(&tt, 0, sizeof tt); turbo_taxi_inicia(&tt, punta, (float)atof(a[3]));
        for (k = 0; k < 4000 && t < 30.0f; k++) {
            float gas = t < 0.2f ? 1.0f : t < 1.3f ? 0.0f : 1.0f, freno = t >= 0.2f && t < 1.3f ? 1.0f : 0.0f, lim;
            if (arm && !hecho && tt.estado == 1) { hecho = 1; turbo_taxi_suelta(&tt); t += pausa; }
            if (!arm && !hecho && td >= 0.0f && ts >= 0.0f && t - td >= ts) { hecho = 1; turbo_taxi_suelta(&tt); t += pausa; printf("%.4f %d %.4f %.4f %.4f %d %.4f\n", (double)t, tt.estado, (double)tt.tope, (double)tt.acel, (double)tt.chispa_t, tt.activo, (double)v); }
            turbo_taxi_paso(&tt, gas, freno, v, dt);
            if (td < 0.0f && tt.estado == 2) td = t;
            v += (tt.acel != 0.0f ? tt.acel : freno > 0.0f ? -8.0f : v < punta ? 6.0f : tt.activo ? 0.0f : -3.0f) * dt;   /* (un coche de juguete) */
            lim = tt.activo && tt.tope > 166.666672f ? tt.tope : 166.666672f;
            if (v > lim) v = lim;
            if (v < 0.0f) v = 0.0f;
            t += dt;
            printf("%.4f %d %.4f %.4f %.4f %d %.4f\n", (double)t, tt.estado, (double)tt.tope, (double)tt.acel, (double)tt.chispa_t, tt.activo, (double)v);
        }
    } else if (n >= 9 && !strcmp(a[1], "sobre")) {
        boost_vuelo_t b; float v = (float)atof(a[3]), vt = (float)atof(a[4]), lk = (float)atof(a[5]), techo = (float)atof(a[6]), sv = (float)atof(a[7]), dx = (float)atof(a[8]);
        const float MEDIO = 2.2f, dt = 1.0f / 60; float ca[7] = { 0.95f, 1.27f, 2.2f, -0.95f, 0.0f, -2.2f, 0.0f }, cb[7] = { 0.9f, 0.0f, 0.0f, -0.9f, 0.0f, 0.0f, 0.0f };
        float s = 0.0f, apoyo = 0.0f, hol = 1e9f, met = 0.0f, dh = 0.0f, s_a, sv_a, bj_a = 0.0f, h_a = 0.0f; int clase = 0, encima = 0, dentro = 0, k, j;
        cb[1] = techo; cb[2] = lk; cb[5] = -lk;
        boost_despega(&b, (float)atof(a[2]), v);
        for (k = 0; k < 100000 && b.fase; k++) {
            float bajo, apn = 0.0f; int toca;
            s_a = s; sv_a = sv;
            toca = boost_vuelo_paso(&b, dt, apoyo);            /* (boost_vuela: con el apoyo del paso anterior) */
            s += v * dt; sv += vt * dt;
            bajo = boost_bajo(b.h, b.cab, MEDIO);
            if (fabsf(b.h - h_a) > dh) dh = fabsf(b.h - h_a);
            for (j = 1; j <= 10 && k > 0; j++) {               /* entre los dos pasos: lo tiene debajo y no se hunde */
                float f = (float)j / 10, si = s_a + (s - s_a) * f, vi = sv_a + (sv - sv_a) * f, bi = bj_a + (bajo - bj_a) * f;
                int so = boost_solapa(dx, si, 0.0f, ca, 0.0f, vi, 0.0f, cb, 0.0f);
                if (so && !dentro) encima = bi >= techo - 1e-3f;
                if (so && encima && bi - techo < hol) hol = bi - techo;
                dentro = so;
            }
            if (toca) break;
            /* traf_choques: por encima del techo pasa (y si lo tiene justo debajo, ese techo es el suelo del paso siguiente); si no, el golpe */
            if (bajo > techo) {
                if ((b.fase == 1 || b.fase == 3) && bajo - techo < BOOST_APOYO_VENT && boost_solapa(dx, s, 0.0f, ca, 0.0f, sv, 0.0f, cb, fabsf(v - vt) * dt + 0.3f)) apn = techo;
            } else if (boost_solapa(dx, s, 0.0f, ca, 0.0f, sv, 0.0f, cb, 0.0f)) {
                clase = 2; met = fminf(s + MEDIO - (sv - lk), sv + lk - (s - MEDIO)); break;
            }
            apoyo = apn > 0.0f ? apn + BOOST_ROCE + (b.h - bajo) : 0.0f;
            if (b.apoyado) clase = 3;
            bj_a = bajo; h_a = b.h;
        }
        printf("%d %.4f %.4f %.4f %.4f\n", clase, (double)(hol > 1e8f ? 99.0f : hol), (double)met, (double)b.t_apoyo, (double)dh);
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
    } else if (n >= 4 && !strcmp(a[1], "sup")) {              /* (ronda 13) prueba_boost sup fase sup: la superficie */
        printf("%u\n", (unsigned)boost_sup_vuelo(atoi(a[2]), (uint32_t)strtoul(a[3], NULL, 0)));
    } else { fprintf(stderr, "uso: ver la cabecera de prueba_boost.c\n"); return 2; }
    return 0;
}
