/* Musica por streaming desde el GD: ficheros MUSn.ADP (ADPCM de Yamaha estereo intercalado por nibbles, 44,1 kHz) o
   MUSn.PCM (16 bits estereo intercalado a 44,1 kHz; tools/c/musica.c con PCM=1). Un hilo lee del GD por DMA en trozos de 32 KB a un anillo de 992 KB (unos 23 s de ADPCM a 44 KB/s; 6 s de PCM);
   snd_stream de KallistiOS lo vacia desde musica_poll (una vez por cuadro). La pista vuelve a empezar al acabar. */
#include <kos.h>
#include <dc/sound/stream.h>
#include "registro.h"
#include "gd.h"
#include "musica.h"

#ifndef MUS_FREC
#define MUS_FREC 44100
#endif
/* (Mod 2.15.39) musica remuestreada de una en una (tools/musica_frec.py, las canciones del Mod a 22 050 Hz para que el
   disco quepa en el GD-ROM): el fichero empieza por un sector 'MFRQ' + u32 frecuencia; el lector lo salta (no llega al
   AICA) y la pista suena a esa frecuencia. Sin el, MUS_FREC */
#define MUS_MARCA 0x5152464Du                                 /* 'MFRQ' */
static volatile uint32_t frec;
/* (Rev 2.15.20) 992 KB en vez de 1 MB: 32 KB de BSS que pasan a ser RAM libre al arrancar (el .text del Mod estaba a 92
   bytes de un escalon de 8 KB del enlazado y la RAM libre en 455K, con el minimo en 450K). Son 23,2 s de ADPCM en vez de
   24. No es potencia de dos: los contadores escrito / leido (uint32, bytes totales) dan la vuelta a los 4 GB (unas 27 h
   seguidas de la misma orden de musica) y ahi el modulo saltaria una vez */
#define ANILLO (992 * 1024)
#define TROZO (32 * 1024)
static uint8_t anillo[ANILLO] __attribute__((aligned(32)));
static uint8_t salida[2 * TROZO] __attribute__((aligned(32)));
static uint8_t lectura[TROZO] __attribute__((aligned(32)));
static volatile uint32_t escrito, leido;                     /* bytes totales escritos y leidos del anillo */
static volatile int activa, pausa_lectura, fin_hilo, arranca, una, leida;   /* una: sin bucle (leida: ya esta entera en el anillo) */   /* arranca: sonara cuando haya colchon */
static int t_arranca;
static uint32_t lba0, tam, pos;
static snd_stream_hnd_t hs = SND_STREAM_INVALID;
static kthread_t *hilo;
static int volumen = 255, adpcm;                            /* musica_nivel: el de la opcion de musica */
static mutex_t m_poll = MUTEX_INITIALIZER;                   /* snd_stream_poll desde el bucle o desde el lector */
#ifdef DIAG_SND
/* prueba (-DDIAG_SND): las ordenes de la musica, el anillo sin datos y los huecos entre llamadas a musica_poll */
#define DGM(...) dbglog(DBG_INFO, "DIAGMUS %u ms " __VA_ARGS__)
#define DGT ((unsigned)(timer_us_gettime64() / 1000))
static volatile int dg_vacio, dg_lector; static uint64_t dg_poll;
#else
#define DGM(...) ((void)0)
#endif

#define POLL_TARDE_US 150000u
static volatile uint64_t t_poll;                             /* la ultima llamada a musica_poll del bucle */
static void *lector(void *arg)
{
    (void)arg;
    gd_hilo_fondo();
    while (!fin_hilo) {
        /* el anillo tiene ~24 s de ADPCM (44 KB/s): durante una carga (pausa_lectura o lecturas de otro hilo hace
           menos de 300 ms) no se lee; con el anillo casi vacio se lee igualmente */
        int vacio = escrito - leido < 128 * 1024;
        registro_guarda();                                      /* la consola serie, si el bucle se ha parado */
        /* carga larga (el bucle no llama a musica_poll) o (sonido2) el bucle parado mas de POLL_TARDE_US sin pausa de
           lectura: el cambio de etapa del INFARTO tras la hoja del recuento (libera la etapa, recentra, lee SEG) estuvo
           3,4 s sin llamar (-DDIAG_SND), mas que el bufer ADPCM del AICA (32 KB por canal = 1,48 s): el AICA repetia
           lo que tenia y la musica se cortaba y volvia en otro sitio */
        if (activa && !arranca && (pausa_lectura || timer_us_gettime64() - t_poll > POLL_TARDE_US)) {
            mutex_lock(&m_poll); if (activa && !arranca) snd_stream_poll(hs); mutex_unlock(&m_poll);
#ifdef DIAG_SND
            if (!pausa_lectura) dg_lector++;
#endif
        }
        if (!activa || leida || ANILLO - (escrito - leido) < TROZO || (!vacio && (pausa_lectura || gd_ocupado(300)))) { thd_sleep(10); continue; }
        {
            uint32_t n = TROZO, i, w;
            if (pos + n > tam) n = (tam - pos + 2047) & ~2047u;
            if (gd_lee(lba0 + pos / 2048, n / 2048, lectura)) { thd_sleep(50); continue; }
            if (pos + n > tam) n = tam - pos;
            pos += n; i = 0;
            if (pos == n && n >= 2048 && ((uint32_t *)lectura)[0] == MUS_MARCA) { frec = ((uint32_t *)lectura)[1]; i = 2048; }
            for (w = escrito - i; i < n; ) {                    /* al anillo (puede dar la vuelta) */
                uint32_t o = (w + i) % ANILLO, k = n - i;
                if (k > ANILLO - o) k = ANILLO - o;
                memcpy(anillo + o, lectura + i, k); i += k;
            }
            escrito = w + n;
            if (pos >= tam) { pos = 0; if (una) leida = 1; }
        }
    }
    return NULL;
}

static void *datos(snd_stream_hnd_t h, int pide, int *dados)
{
    uint32_t hay = escrito - leido, n = pide, i;
    (void)h;
    if (n > 2 * TROZO) n = 2 * TROZO;
    if (n > hay) n = hay & ~31u;
    if (!n) { *dados = 0;
#ifdef DIAG_SND
        dg_vacio++;
#endif
        return NULL; }
    for (i = 0; i < n; ) {
        uint32_t o = (leido + i) % ANILLO, k = n - i;
        if (k > ANILLO - o) k = ANILLO - o;
        memcpy(salida + i, anillo + o, k); i += k;
    }
    leido += n; *dados = n;
    return salida;
}

void musica_inicia(void)
{
    snd_stream_init();
    hs = snd_stream_alloc(datos, SND_STREAM_BUFFER_MAX);
    hilo = thd_create(0, lector, NULL);
}

/* una vez, sin volver a empezar (401000(0, pista, 0): la musica de la meta) */
int musica_pon_una(int n)
{
    int r = musica_pon(n);
    una = 1;
    return r;
}
int musica_pon(int n)
{
    char nom[16];
    musica_para();
    una = 0; leida = 0;
    thd_sleep(30);
    sprintf(nom, "MUS%d.ADP", n); adpcm = 1;                     /* ADPCM de Yamaha a 44,1 kHz o, si no, PCM */
    if (gd_busca(nom, &lba0, &tam)) {
        sprintf(nom, "MUS%d.PCM", n); adpcm = 0;
        if (gd_busca(nom, &lba0, &tam)) return -1;
    }
    dbglog(DBG_INFO, "musica: %s (%u KB)\n", nom, (unsigned)(tam >> 10));
    DGM("pon %s\n", DGT, nom);
    pos = 0; escrito = leido = 0; arranca = 1; t_arranca = 0; frec = MUS_FREC; activa = 1;
    /* empieza a sonar en musica_poll cuando el lector tiene colchon: antes se esperaba aqui hasta 3 s y el menu se
       quedaba sin dibujar (pantalla de musica en blanco al cambiar de tema) */
    return 0;
}

static void empieza(void)
{
    /* 44,1 kHz como el original: SOUNDCD.IRX (0x1640..0x1650) pone el pitch 0xEB3 (44100 / 48000 x 0x1000) a las
       dos voces del flujo de musica; a 48 kHz sonaba un 8,8 % acelerada */
    if (adpcm) snd_stream_start_adpcm(hs, frec, 1);       /* (MUS_FREC: 18000 en el disco de CD-R, con la musica remuestreada; o la de la cabecera) */
    else snd_stream_start(hs, 44100, 1);
    snd_stream_volume(hs, volumen);
    arranca = 0;
}
void musica_para(void)
{
    DGM("para (activa %d)\n", DGT, activa);
    if (activa) { mutex_lock(&m_poll); if (!arranca) snd_stream_stop(hs); activa = 0; arranca = 0; mutex_unlock(&m_poll); }
}
void musica_poll(void)
{
#ifdef DIAG_SND
    { uint64_t t = timer_us_gettime64(); if (activa && dg_poll && t - dg_poll > 100000) DGM("poll tras %u ms sin llamar (anillo %u KB)\n", DGT, (unsigned)((t - dg_poll) / 1000), (unsigned)((escrito - leido) >> 10));
      if (dg_lector) { DGM("el lector llamo %d veces por el bucle parado\n", DGT, dg_lector); dg_lector = 0; }
      /* lo que el AICA saca del anillo por segundo (a 22 050 Hz, la mitad que a 44 100: musica_frec) */
      { static uint64_t t0; static uint32_t l0; if (!activa || arranca) t0 = 0;
        else if (!t0 || t - t0 > 10000000) { if (t0) DGM("consumo %u B/s (frecuencia %u Hz)\n", DGT, (unsigned)((uint64_t)(leido - l0) * 1000000 / (t - t0)), (unsigned)frec); t0 = t; l0 = leido; } }
      dg_poll = t; if (dg_vacio) { DGM("anillo sin datos %d veces (anillo %u KB, leida %d)\n", DGT, dg_vacio, (unsigned)((escrito - leido) >> 10), leida); dg_vacio = 0; } }
#endif
    t_poll = timer_us_gettime64();
    if (!activa) return;
    mutex_lock(&m_poll);
    if (arranca) {                                              /* colchon antes de sonar (con tope si el GD falla) */
        if (escrito >= (adpcm ? 64u : 256u) * 1024 || ++t_arranca > 180) empieza();
    } else snd_stream_poll(hs);
    mutex_unlock(&m_poll);
}
void musica_pausa_lectura(int p) { pausa_lectura = p; }
/* 0x100210 del original: volumen del flujo de musica = nivel * 0x3fff (nivel = opcion de musica / 10; 1 = el maximo de
   la SPU2); en el AICA, nivel * 255 (volumen lineal) */
#ifndef PRUEBA_MEZCLA
#define PRUEBA_MEZCLA 0         /* prueba de la mezcla (sfx.c): bit 0 calla la musica */
#endif
void musica_nivel(float n)
{
    int v = (int)(n * 255.0f + 0.5f);
    if (PRUEBA_MEZCLA & 1) v = 0;
    v = v < 0 ? 0 : v > 255 ? 255 : v;
    if (v == volumen) return;
    DGM("nivel %d -> %d\n", DGT, volumen, v);
    volumen = v;
    mutex_lock(&m_poll); if (activa && !arranca) snd_stream_volume(hs, volumen); mutex_unlock(&m_poll);
}

/* los temas de mas del selector (musica.h). (Rev 2.15.64) los de tarjeta propia van seguidos: el tema 29 + i, la pista 70 + 2 i
   y su avance, la siguiente (antes, uno a uno: ocupaba mas con cada cancion) */
_Static_assert(MUSICA_TEMA_EXTRA2 == 30 && MUSICA_TEMA_EXTRA3 == 31 && MUSICA_TEMA_EXTRA4 == 32 && MUSICA_TEMA_EXTRA5 == 33 && MUSICA_TEMA_EXTRA6 == 34 && MUSICA_TEMA_EXTRA7 == 35 && MUSICA_TEMA_EXTRA8 == 36
               && MUSICA_PISTA_EXTRA2 == 72 && MUSICA_PISTA_EXTRA3 == 74 && MUSICA_PISTA_EXTRA4 == 76 && MUSICA_PISTA_EXTRA5 == 78 && MUSICA_PISTA_EXTRA6 == 80 && MUSICA_PISTA_EXTRA7 == 82 && MUSICA_PISTA_EXTRA8 == 84
               && MUSICA_AVANCE_EXTRA == 71 && MUSICA_AVANCE_EXTRA8 == 85, "los temas de mas, seguidos");
int musica_pista_tema(int k)
{
    return MUSICA_ES_EXTRA(k) ? MUSICA_PISTA_EXTRA + 2 * (k - MUSICA_TEMA_EXTRA) : k == MUSICA_TEMA_ALL_I_WANT ? MUSICA_PISTA_ALL_I_WANT : k;
}
int musica_avance_tema(int k) { return MUSICA_ES_EXTRA(k) ? MUSICA_AVANCE_EXTRA + 2 * (k - MUSICA_TEMA_EXTRA) : 0x21 + k; }
int musica_tema_pista(int n)
{
    const int i = n - MUSICA_PISTA_EXTRA;
    return i >= 0 && i <= MUSICA_PISTA_EXTRA8 - MUSICA_PISTA_EXTRA && !(i & 1) ? MUSICA_TEMA_EXTRA + i / 2 : n == MUSICA_PISTA_ALL_I_WANT ? MUSICA_TEMA_ALL_I_WANT : n;
}
