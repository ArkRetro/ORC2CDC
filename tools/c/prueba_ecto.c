/*
 * prueba_ecto.c - banco de pruebas en el anfitrion de comun/ecto.c (la caza del Ecto-1) y de turbo_taxi_dispara
 *
 * gcc -O2 -std=gnu99 -Wall -I../../comun prueba_ecto.c ../../comun/ecto.c ../../comun/turbo_taxi.c -lm -o prueba_ecto
 *   prueba_ecto elige              de la entrada "x z vale" por linea: la plaza elegida (-1: ninguna)
 *   prueba_ecto caza <dt> <s> <pulsa cada s> <pausa t0> <pausa t1> [pierde t]
 *                                  s segundos de pasos con el claxon cada tanto y un objetivo siempre a mano; entre t0 y
 *                                  t1 no hay pasos (la pausa); por paso: t fase puerta arrastre premio cazado cazas asiento acelera
 *   prueba_ecto trayo <d>          lo que dura el rayo (s) para un objetivo a d m (ecto_t_rayo)
 *   prueba_ecto tramo <u> <a> <b>  (Rev 2.15.37) ecto_tramo: los tramos de la puerta corredera
 *   prueba_ecto aceleron <punta> <objetivo> <v> <dt>   el aceleron disparado a v m/s: t estado tope acel activo v
 *   prueba_ecto guia <x> <a> <d> <giro> <lo> <hi> <v> <dt> <t_on> <t> [a_libre d_libre]
 *                                  (Rev 2.15.34) la guia del aceleron: t s de pasos con el pasillo [lo, hi], el volante
 *                                  fijo y la guia pedida los t_on primeros s; la fisica "libre" propone a_libre y d_libre
 *                                  (por defecto, los de entrada: un coche que no endereza solo). Por paso: t peso x a d
 * La usa tools/pruebas/test_ecto1.py. Sin datos del juego.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ecto.h"
#include "turbo_taxi.h"

int main(int argc, char **argv)
{
    if (argc >= 2 && !strcmp(argv[1], "elige")) {
        float rel[64][2]; unsigned char vale[64]; int n = 0, v;
        while (n < 64 && scanf("%f %f %d", &rel[n][0], &rel[n][1], &v) == 3) vale[n++] = (unsigned char)v;
        printf("%d\n", ecto_elige((const float (*)[2])rel, vale, n));
        return 0;
    }
    if (argc >= 3 && !strcmp(argv[1], "trayo")) { printf("%.4f\n", ecto_t_rayo((float)atof(argv[2]))); return 0; }
    if (argc >= 5 && !strcmp(argv[1], "tramo")) { printf("%.6f\n", ecto_tramo((float)atof(argv[2]), (float)atof(argv[3]), (float)atof(argv[4]))); return 0; }
    if (argc >= 7 && !strcmp(argv[1], "caza")) {
        const float dt = (float)atof(argv[2]), s = (float)atof(argv[3]), cada = (float)atof(argv[4]), p0 = (float)atof(argv[5]), p1 = (float)atof(argv[6]);
        const float pierde = argc > 7 ? (float)atof(argv[7]) : -1.0f;
        ecto_t e; float t, sig = cada; int perdido = 0;
        ecto_inicia(&e);
        for (t = 0; t < s; t += dt) {
            int boton = 0;
            if (t >= p0 && t < p1) { printf("%.4f %d %.4f %.4f %.4f %d %d %.4f %d\n", t, e.fase, e.puerta, e.arrastre, e.premio, 0, e.cazas, e.asiento, 0); continue; }
            if (t >= sig) { boton = 1; sig += cada; }
            ecto_paso(&e, boton, 7, dt);
            if (pierde >= 0 && !perdido && t >= pierde && e.fase >= 1 && e.fase <= 3) { ecto_pierde(&e); perdido = 1; }
            printf("%.4f %d %.4f %.4f %.4f %d %d %.4f %d\n", t, e.fase, e.puerta, e.arrastre, e.premio, e.cazado, e.cazas, e.asiento, e.acelera);
        }
        return 0;
    }
    if (argc >= 6 && !strcmp(argv[1], "aceleron")) {
        turbo_taxi_t tt; float v = (float)atof(argv[4]), dt = (float)atof(argv[5]), t;
        turbo_taxi_inicia(&tt, (float)atof(argv[2]), (float)atof(argv[3]));
        turbo_taxi_dispara(&tt, v);
        for (t = 0; t < 12.0f; t += dt) {
            turbo_taxi_paso(&tt, 1.0f, 0.0f, v, dt);        /* sin freno: el Ecto-1 no lo arma con el pedal */
            v += tt.acel * dt; if (v > tt.tope) v = tt.tope;
            printf("%.4f %d %.3f %.3f %d %.3f\n", t, tt.estado, tt.tope, tt.acel, tt.activo, v);
        }
        return 0;
    }
    if (argc >= 12 && !strcmp(argv[1], "guia")) {
        float x = (float)atof(argv[2]), a = (float)atof(argv[3]), d = (float)atof(argv[4]), giro = (float)atof(argv[5]);
        const float v = (float)atof(argv[8]), dt = (float)atof(argv[9]), t_on = (float)atof(argv[10]), dura = (float)atof(argv[11]);
        const float al = argc > 13 ? (float)atof(argv[12]) : a, dl = argc > 13 ? (float)atof(argv[13]) : d;
        ecto_guia_t g; float t;
        g.peso = 0.0f; g.aparta = 0.0f; g.lateral = argc > 14 ? (float)atof(argv[14]) : 0.0f; g.x_lo = (float)atof(argv[6]); g.x_hi = (float)atof(argv[7]);
        for (t = 0; t < dura; t += dt) {
            g.peso = ecto_guia_peso(g.peso, t < t_on, dt);
            ecto_guia_paso(&g, &x, &a, &d, argc > 13 ? al : a, argc > 13 ? dl : d, v, giro, dt);
            printf("%.4f %.4f %.5f %.6f %.6f\n", t, g.peso, x, a, d);
        }
        return 0;
    }
    fprintf(stderr, "uso: ver la cabecera\n");
    return 2;
}
