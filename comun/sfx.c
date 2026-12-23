/* sfx.c: efectos del coche del jugador para KallistiOS (ver sfx.h).

   Como lo hace el original (decompilacion del port de PC, race_sound.cpp / pc_sound.cpp, y el ELF de PS2):
   - Motor: dos grupos ICS a la vez con el mismo x = indice de rpm (primer umbral de la tabla de 128 rpm mayor que las
     rpm actuales, limitado a 2..127): "con gas" (8 capas) y "sin gas" (7 capas). Volumen del canal:
         A = (x*0.4 + 80)/127 (max 1), B = max(A, 0.8)
         con gas   = A * C^0.3 * D * 51.5      sin gas = B * (1-C)^0.25 * D * 51.5      (0..127)
     con C = acelerador 0..1 y D = 0.37 (rampa de arranque del original ya terminada).
   - Derrape: grupo de 4 capas, x = deslizamiento*126; volumen sqrt(0.1*ruedas + 0.6) * D * 151.2 con las 4 ruedas
     en asfalto (= 56).
   - Golpe contra muro: grupo de 6 capas; al chocar x = 127 y baja 0.05*127 por cuadro (20 cuadros); volumen
     0.56*127 (muro normal).
   - Cada capa (0x11b600 del ELF): volumen = canal/144 * curva_vol(x)/127 * 2^-((15-aten)/2) * factor de la
     definicion (0x352748: motor 1,75, derrape 2, golpe 1) * general/144, de 0 a 0x3fff en la SPU2 (255 en el AICA,
     cuyo volumen es lineal: TL = 16 log2(255 / v) en el controlador de KallistiOS); tono = frecuencia de la muestra *
     2^((curva_pitch(x)/3 - nota*115)/4096) con curva_pitch = semitonos*1024 + fino*16. Las curvas se interpolan
     linealmente en el tramo x0 < x <= x1. Una capa con volumen 0 se apaga y vuelve a empezar la muestra al
     reaparecer (como el original).
   Aqui x es real (interpolando entre umbrales de rpm) para que el tono no vaya a saltos.
   Volumen general (sfx_master, el 0x11ae38 del original = trunc(opcion de efectos / 10 * 144), 144 por defecto): los
   ICS lo usan / 144 y los efectos SE (menus y voces) como el IRX, (vol * general) >> 7 (ver vol_se).
   Menus: sfx_menu(id) toca la muestra "se%03x" una vez (sin bucle) a su frecuencia y con el volumen de la tabla SE del
   IRX (u16 final de la muestra en SFX.DAT), alternando entre dos canales para que un efecto no corte al anterior.
   Voces (VOCES.DAT, tools/conv_sonido.py): las muestras del banco de voz del idioma (ORC.PAK y PERO.pak) y dos efectos
   de carrera (0x4d EXTEND TIME y 0x18d aviso de poco tiempo) a la RAM del AICA al arrancar (214 KB en espanol: caben
   junto a SFX.DAT y los buferes de la musica). sfx_voz(id) toca la del id a su frecuencia (12 kHz) con el volumen de
   la tabla SE del IRX (0x3fff) por el general, como los efectos de menu (vol_se: 0,875 del maximo con las opciones
   por defecto; la musica va al maximo, musica.c); las voces van por un canal propio (una voz nueva corta
   la anterior: SUPUESTO, el original las manda a la cola de sonido de la carrera) y los efectos de los bancos de voz
   (sfx_voz_se) por N_CANAL_SE canales sin cortarse unos a otros, como el IRX (ver elige_se). */
#include <kos.h>
#include <dc/sound/sound.h>
#include <dc/sound/sfxmgr.h>
#include <dc/sound/aica_comm.h>
#include <dc/spu.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include "gd.h"
#include "sfx.h"

#define MAX_CAPAS 8
#define MAX_MUESTRAS 48       /* ICS + menus + golpes entre coches (38 en SFX.DAT) */
#define D_ORIG 0.37f            /* factor de volumen del original tras su rampa inicial */
#define CANAL_MAX 144.0f        /* 0x11b768: el volumen del canal (0..127 de la carrera) se divide por 144 */
#define MASTER_MAX 144.0f       /* 0x11b7b0: volumen general (0x530fb4, 0x11ae38) / 144 */

enum { G_MOTOR_ACEL, G_MOTOR_SUELTA, G_DERRAPE, G_GOLPE, N_GRUPOS };
static const char *nombres_grupo[N_GRUPOS] = { "motor_acel", "motor_suelta", "derrape", "golpe" };
/* factor de cada definicion ICS (tabla de floats del ELF 0x352748, indice = definicion; 0x11b6f8): motor con y sin
   gas (definiciones 18 y 19) 1,75; derrape (0) 2,0; golpe contra muro (3) 1,0 */
static const float F_DEF[N_GRUPOS] = { 1.75f, 1.75f, 2.0f, 1.0f };

typedef struct {                /* como en SFX.DAT */
    char nombre[12];
    uint32_t desp, bytes, frec, ini, fin;
    uint8_t formato, bucle;
    uint16_t vol;               /* efectos de menu: volumen de la tabla SE (0..0x3fff) */
} muestra_dat_t;

typedef struct {
    uint8_t muestra;
    int8_t aten, nota;
    uint8_t nada;
    int8_t pitch[8][4];         /* x, semitonos, fino, 0 */
    int8_t vol[8][2];           /* x, v */
} capa_dat_t;

typedef struct {
    const capa_dat_t *c;
    float ganancia;             /* 2^-((15-aten)/2) */
    int canal;                  /* canal del AICA (-1 = sin canal) */
    int sonando;
    int vol, pan;
    uint32_t frec;
} capa_t;

typedef struct {
    int n;
    capa_t capa[MAX_CAPAS];
} grupo_t;

static uint8_t *dat;
static muestra_dat_t *mues;
static int n_mues;
static uint32_t base_spu[MAX_MUESTRAS];
static uint32_t ram_spu;
static grupo_t grupos[N_GRUPOS];
static float umbral_rpm[128];
static float vol_general = 1.0f;
static int master = 144;        /* volumen general del controlador de sonido (0..144; 144 = opcion de efectos a 10) */
#ifndef PRUEBA_MEZCLA
#define PRUEBA_MEZCLA 0         /* prueba de la mezcla: bit 1 calla los ICS (motor...), bit 2 los SE (menus, voces) */
#endif
static float golpe_x = -1.0f, golpe_vol;
static int listo;
#define N_CANAL_MENU 4          /* un golpe entre coches suena hasta 3 efectos en el mismo cuadro (4F65D0, 476040, 4F67A0) */
static int canal_menu[N_CANAL_MENU] = { -1, -1, -1, -1 }, menu_turno;
#define MAX_VOCES 160                                           /* VOCESH.DAT (INFARTO): 117 */

typedef struct {                /* como en VOCES.DAT */
    uint16_t id, vol;
    uint32_t desp, bytes, frec, n;
} voz_dat_t;

static voz_dat_t voz[MAX_VOCES];
/* Rev 2.9.9.c (modos "sp"): bloque 'VHG1' de VOCESH.DAT / VOCESHC.DAT (tools/conv_infarto.py vocesh): la mascara de
   los grupos (bancos HAM distintos) de cada muestra (0 = HC / PERH), el grupo por clase de mision y clave y la clase de
   cada mision (0x1af710). Sin el (ficheros de antes): id + 0x200 (grupo + 1) */
static uint64_t voz_msk[MAX_VOCES]; static uint8_t voz_ghk[4][15], voz_cls[48]; static int voz_vhg;
static uint32_t voz_spu, voz_tablas_tam;
static uint8_t *voz_tablas;
static int n_voz, canal_voz = -1, canal_voz_se = -1;
/* Los efectos de los bancos de voz (sfx_voz_se: el recuento de corazones 0xD5, el corazon del anillo 0xD7, el
   adelantamiento 0x50, el aviso 0xD4...). El original no los corta: 0x11C090 (= 424940
   del PC) los pone en una cola de 32 (0x531548; un id que ya espera en ella no entra) que 0x11C138 vacia de 6 en 6 con
   la orden 4 al IOP, y SOUNDCD.IRX (0x2070) da a cada uno una voz libre de la SPU2 (0x3AF4: de 48) sin parar ninguna.
   Aqui, N_CANAL_SE canales del AICA: el primero que ya acabo (por la duracion de la muestra) o, si suenan todos, el que
   antes acaba; el mismo id pedido otra vez antes de SE_DOBLE_US no vuelve a sonar (la cola de 0x11C090) */
#define N_CANAL_SE 6
#define SE_DOBLE_US 8000u
static int canal_se[N_CANAL_SE] = { -1, -1, -1, -1, -1, -1 }, se_id[N_CANAL_SE];
static uint64_t se_ini[N_CANAL_SE], se_fin[N_CANAL_SE];
#define CANAL_SE (-2)   /* toca_voz: un canal de efectos libre */
static int elige_se(int id, uint32_t n, uint32_t frec)
{
    uint64_t t = timer_us_gettime64(); int k, j = -1;
    for (k = 0; k < N_CANAL_SE; k++)
        if (canal_se[k] >= 0 && se_id[k] == id && t - se_ini[k] < SE_DOBLE_US) return -1;
    for (k = 0; k < N_CANAL_SE; k++) {
        if (canal_se[k] < 0) continue;
        if (se_fin[k] <= t) { j = k; break; }
        if (j < 0 || se_fin[k] < se_fin[j]) j = k;
    }
    if (j < 0) return -1;
    se_id[j] = id; se_ini[j] = t; se_fin[j] = t + (frec ? (uint64_t)n * 1000000u / frec : 0);
    return canal_se[j];
}
static char voz_idioma[9];

/* curva de volumen (0..127) en x */
static float curva_vol(const int8_t p[8][2], float x)
{
    int i;
    for (i = 0; i < 7; i++) {
        float x0 = p[i][0], x1 = p[i + 1][0];
        if (x0 < x && x <= x1)
            return p[i][1] + (p[i + 1][1] - p[i][1]) * (x - x0) / (x1 - x0);
    }
    return 0.0f;
}

/* curva de tono en x, en unidades del original (semitonos*1024 + fino*16) */
static float curva_pitch(const int8_t p[8][4], float x)
{
    int i;
    for (i = 0; i < 7; i++) {
        float x0 = p[i][0], x1 = p[i + 1][0];
        if (x0 < x && x <= x1) {
            float v0 = p[i][1] * 1024 + p[i][2] * 16, v1 = p[i + 1][1] * 1024 + p[i + 1][2] * 16;
            return v0 + (v1 - v0) * (x - x0) / (x1 - x0);
        }
    }
    return 0.0f;
}

static void manda(int canal, uint32_t orden, const muestra_dat_t *m, uint32_t base, uint32_t frec, int vol, int pan)
{
    AICA_CMDSTR_CHANNEL(tmp, cmd, chan);
    memset(tmp, 0, sizeof(tmp));
    cmd->cmd = AICA_CMD_CHAN;
    cmd->timestamp = 0;
    cmd->size = AICA_CMDSTR_CHANNEL_SIZE;
    cmd->cmd_id = canal;
    chan->cmd = orden;
    if (m) {
        chan->base = base;
        chan->type = m->formato == 2 ? AICA_SM_ADPCM : AICA_SM_16BIT;
        chan->length = m->fin;
        chan->loop = m->bucle;
        chan->loopstart = m->ini;
        chan->loopend = m->fin;
    }
    chan->freq = frec;
    chan->vol = vol;
    chan->pan = pan;
    snd_sh4_to_aica(tmp, cmd->size);
}

/* volumen de un efecto SE (menus, voces) en el AICA (0..255): SOUNDCD.IRX 0x2118 / 0x2380 lo multiplica por el
   general (0x4b74) y desplaza 7: (vol * master) >> 7. Con la opcion a 10 (master 144) y vol 0x3fff sale 0x47ff, que
   no cabe en los 15 bits con signo del volumen de la SPU2 (sceSdSetParam lo escribe tal cual): suena con la fase
   invertida y |0x47ff - 0x8000| / 0x4000 = 0,875 del maximo. Se pasa la amplitud resultante. */
static int vol_se(int vol)
{
    int s = (vol * master) >> 7, a;
    if (PRUEBA_MEZCLA & 4) return 0;
    s &= 0x7fff;
    a = s < 0x4000 ? s : 0x8000 - s;
    a = (a * 255 + 0x2000) / 0x4000;
    return a > 255 ? 255 : a;
}

/* lleva una capa a (x, volumen del canal 0..1 = canal / 144). 0x11b600: volumen de la SPU2 = 0x3fff * canal / 144 *
   curva / 127 * 2^-((15 - aten) / 2) * factor de la definicion * general / 144 (hasta 0x3fff); en el AICA, 255 */
static void pon_capa(capa_t *k, float x, float vcanal, float fdef)
{
    const muestra_dat_t *m = &mues[k->c->muestra];
    float g = vcanal * curva_vol(k->c->vol, x) * (1.0f / 127.0f) * k->ganancia * fdef * ((float)master / MASTER_MAX) *
              vol_general;
    int vol = (int)(g * 255.0f + 0.5f);
    uint32_t frec;
    if (k->canal < 0) return;
    if (PRUEBA_MEZCLA & 2) vol = 0;
    if (vol > 255) vol = 255;
    if (vol <= 0) {
        if (k->sonando) { snd_sfx_stop(k->canal); k->sonando = 0; }
        return;
    }
    frec = (uint32_t)(m->frec * exp2f((curva_pitch(k->c->pitch, x) * (1.0f / 3.0f) - k->c->nota * 115.0f) *
                                      (1.0f / 4096.0f)) + 0.5f);
    if (frec < 100) frec = 100;
    if (frec > 176400) frec = 176400;
    if (!k->sonando) {
#if defined(PRUEBA_VAINA)
        dbglog(DBG_INFO, "AICA %u canal %d empieza %.12s vol %d\n", (unsigned)(timer_us_gettime64() / 16667), k->canal, m->nombre, vol);   /* (Rev 2.15.48) */
#endif
        manda(k->canal, AICA_CH_CMD_START, m, base_spu[k->c->muestra], frec, vol, 128);
        k->sonando = 1; k->vol = vol; k->frec = frec; k->pan = 128;
        return;
    }
    {
        uint32_t o = 0;
        uint32_t df = frec > k->frec ? frec - k->frec : k->frec - frec;
        if (df * 512 > k->frec) o |= AICA_CH_UPDATE_SET_FREQ;     /* cambios de menos de ~0.2 %: no se mandan */
        if (vol != k->vol) o |= AICA_CH_UPDATE_SET_VOL;
        if (!o) return;
        if (o & AICA_CH_UPDATE_SET_FREQ) k->frec = frec;
        k->vol = vol;
        manda(k->canal, AICA_CH_CMD_UPDATE | o, NULL, 0, k->frec, k->vol, k->pan);
    }
}

static void pon_grupo(int g, float x, float vcanal)
{
    int i;
    if (x < 0.0f) x = 0.0f;
    if (x > 127.0f) x = 127.0f;
    for (i = 0; i < grupos[g].n; i++) pon_capa(&grupos[g].capa[i], x, vcanal, F_DEF[g]);
}

static void calla_grupo(int g)
{
    int i;
    for (i = 0; i < grupos[g].n; i++) {
        capa_t *k = &grupos[g].capa[i];
        if (k->sonando) { snd_sfx_stop(k->canal); k->sonando = 0; }
    }
}

/* (c2c9) frio, solo al cargar: -Os (el codigo cuenta en pasos de 8 KB de RAM) */
__attribute__((optimize("Os"))) int sfx_inicia(void)
{
    uint32_t tam, h[8], off, total, *cab;
    int g, i;
    if (listo) return 0;
    cab = gd_carga("SFX.DAT", &tam);
    if (!cab) return -1;
    memcpy(h, cab, sizeof(h));      /* 'SFX1', muestras, grupos, off_m, off_g, off_d, off_rpm, total */
    if (tam < 32 || memcmp(h, "SFX1", 4) || h[1] > MAX_MUESTRAS || h[7] > tam || h[5] > tam) { free(cab); return -1; }
    /* muestras a la RAM del AICA (un solo bloque); en la RAM principal solo quedan las tablas */
    snd_init();
    total = (tam - h[5] + 31) & ~31u;
    ram_spu = snd_mem_malloc(total);
    if (!ram_spu) { free(cab); return -1; }
    spu_memload(ram_spu, (uint8_t *)cab + h[5], (tam - h[5] + 3) & ~3u);
    dat = malloc(h[5]);
    if (!dat) { free(cab); return -1; }
    memcpy(dat, cab, h[5]);
    free(cab);
    n_mues = h[1];
    mues = (muestra_dat_t *)(dat + h[3]);
    memcpy(umbral_rpm, dat + h[6], sizeof(umbral_rpm));
    for (i = 0; i < n_mues; i++) base_spu[i] = ram_spu + mues[i].desp;
    /* grupos por nombre; un canal del AICA reservado por capa */
    memset(grupos, 0, sizeof(grupos));
    off = h[4];
    for (i = 0; i < (int)h[2]; i++) {
        const char *nm = (const char *)(dat + off);
        uint32_t nc;
        const capa_dat_t *c = (const capa_dat_t *)(dat + off + 16);
        memcpy(&nc, dat + off + 12, 4);
        for (g = 0; g < N_GRUPOS; g++) {
            int j;
            if (strncmp(nm, nombres_grupo[g], 12)) continue;
            grupos[g].n = nc > MAX_CAPAS ? MAX_CAPAS : (int)nc;
            for (j = 0; j < grupos[g].n; j++) {
                capa_t *k = &grupos[g].capa[j];
                k->c = &c[j];
                k->ganancia = exp2f(-(15 - c[j].aten) * 0.5f);
                k->canal = c[j].muestra < n_mues ? snd_sfx_chn_alloc() : -1;
            }
        }
        off += 16 + nc * sizeof(capa_dat_t);
    }
    for (i = 0; i < N_CANAL_MENU; i++) canal_menu[i] = snd_sfx_chn_alloc();
    listo = 1;
    return 0;
}

/* Rev 2.15.38 (voces de KITT, como el disco de 2026-12-08): mientras habla KITT el motor y el derrape bajan a 0,35 */
static float duck = 1.0f;
void sfx_motor_duck(int on) { duck = on ? 0.35f : 1.0f; }
/* (Rev 2.15.42) el DeLorean en el aire (demo/main.c lo pone cada cuadro): el motor y el derrape a 0 del todo (en 0,1 s)
   y, al tocar el suelo, de vuelta en 0,2 s (12 cuadros: sin chasquidos; pon_capa para el canal a 0 y lo arranca bajo) */
int sfx_vuela;
static float vuelo_g = 1.0f;

void sfx_motor(float rpm, float acelerador, int marcha)
{
    float x, a, b, c, va, vb;
    int i;
    (void)marcha;
    if (!listo) return;
    vuelo_g += sfx_vuela ? -1.0f / 6.0f : 1.0f / 12.0f;
    if (vuelo_g < 0.0f || sfx_vuela > 1) vuelo_g = 0.0f; else if (vuelo_g > 1.0f) vuelo_g = 1.0f;   /* (Rev 2.15.48: 2, la vaina: a 0 ya) */
    /* golpe: se apaga en 20 cuadros */
    if (golpe_x >= 0.0f) {
        pon_grupo(G_GOLPE, golpe_x * 127.0f, golpe_vol);
        golpe_x -= 0.05f;
        if (golpe_x < 0.0f) calla_grupo(G_GOLPE);
    }
    /* indice de rpm con parte fraccionaria */
    for (i = 0; i < 128 && !(rpm < umbral_rpm[i]); i++) ;
    if (i <= 0) x = 0.0f;
    else if (i >= 128) x = 127.0f;
    else x = i - 1 + (rpm - umbral_rpm[i - 1]) / (umbral_rpm[i] - umbral_rpm[i - 1]);
    if (x < 2.0f) x = 2.0f;
    c = acelerador < 0.0f ? 0.0f : acelerador > 1.0f ? 1.0f : acelerador;
    a = (x * 0.4f + 80.0f) * (1.0f / 127.0f);
    b = a;
    if (a > 1.0f) a = b = 1.0f;
    else if (b < 0.8f) b = 0.8f;
    va = a * powf(c, 0.3f) * D_ORIG * 51.5f;
    vb = b * powf(1.0f - c, 0.25f) * D_ORIG * 51.5f;
    if (va > 127.0f) va = 127.0f;
    if (vb > 127.0f) vb = 127.0f;
    va *= duck * vuelo_g; vb *= duck * vuelo_g;
#if defined(REG_DIAG) || defined(PRUEBA_AUTO)
    {   static float g0 = 1.0f; static int n;
        if (vuelo_g != g0 || (vuelo_g < 1.0f && !(++n & 31)))
            DIAGLOG(DBG_INFO, "MOTOR: vuelo %d g %d acel %d suelta %d (de 127)\n", sfx_vuela, (int)(vuelo_g * 100), (int)va, (int)vb);
        g0 = vuelo_g;
    }
#endif
    pon_grupo(G_MOTOR_ACEL, x, va * (1.0f / CANAL_MAX));
    pon_grupo(G_MOTOR_SUELTA, x, vb * (1.0f / CANAL_MAX));
}

/* (sonido2) el derrape ya no se enciende ni se apaga de golpe: antes, con intensidad <= 0,01 calla_grupo paraba los
   bucles de ruido en mitad de la onda y al volver arrancaban a todo volumen (rafagas rectangulares de 0,1-0,15 s en la
   grabacion de Flycast, con el recuento de corazones encima). Ahora el volumen del canal sube en DER_SUBE cuadros y
   baja en DER_BAJA; el grupo se para solo cuando ya esta a 0. El tono (x) se queda en el ultimo mientras baja. */
#define DER_SUBE 4.0f           /* ~67 ms a 60 Hz */
#define DER_BAJA 9.0f           /* ~150 ms */
static float der_g, der_x;
void sfx_derrape(float intensidad)
{
    float obj;
    if (!listo) return;
    if (intensidad > 1.0f) intensidad = 1.0f;
    obj = intensidad > 0.01f ? 1.0f : 0.0f;
    if (obj > 0.0f) der_x = intensidad * 126.0f;
    if (der_g < obj) { der_g += 1.0f / DER_SUBE; if (der_g > obj) der_g = obj; }
    else if (der_g > obj) { der_g -= 1.0f / DER_BAJA; if (der_g < obj) der_g = obj; }
#ifdef DIAG_SND
    { static int ant; int on = der_g > 0.0f; if (on != ant) dbglog(DBG_INFO, "DIAGSND %u ms derrape %s\n", (unsigned)(timer_us_gettime64() / 1000), on ? "si" : "no"); ant = on; }
#endif
    if (der_g <= 0.0f) { calla_grupo(G_DERRAPE); return; }
    pon_grupo(G_DERRAPE, der_x, der_g * sqrtf(0.4f + 0.6f) * D_ORIG * 151.2f * duck * (sfx_vuela == 3 ? 1.0f : vuelo_g) * (1.0f / CANAL_MAX));
}

void sfx_golpe(float fuerza)
{
    if (!listo) return;
    if (fuerza < 0.0f) fuerza = 0.0f;
    if (fuerza > 1.0f) fuerza = 1.0f;
    golpe_x = 1.0f;
    golpe_vol = 0.56f * 127.0f / CANAL_MAX * (0.4f + 0.6f * fuerza);    /* fuerza 1 = el original (canal 0,56 * 127) */
}

void sfx_volumen(float v) { vol_general = v < 0.0f ? 0.0f : v; }
void sfx_master(int m) { master = m < 0 ? 0 : m > 0x7fff ? 0x7fff : m; }

void sfx_para(void)
{
    int g;
    if (!listo) return;
    for (g = 0; g < N_GRUPOS; g++) calla_grupo(g);
    golpe_x = -1.0f; der_g = 0.0f;
}

int sfx_hay(int id)
{
    char nm[12]; int i;
    if (!listo) return 0;
    sprintf(nm, "se%03x", id & 0xfff);
    for (i = 0; i < n_mues && strncmp(mues[i].nombre, nm, 12); i++) ;
    return i < n_mues;
}
void sfx_menu(int id)
{
    char nm[12];
    int i, c, vol;
    if (!listo) return;
    sprintf(nm, "se%03x", id & 0xfff);
    for (i = 0; i < n_mues && strncmp(mues[i].nombre, nm, 12); i++) ;
    if (i >= n_mues) return;
    c = canal_menu[menu_turno];
    menu_turno = (menu_turno + 1) % N_CANAL_MENU;
    if (c < 0) return;
    vol = (int)(vol_se(mues[i].vol) * vol_general + 0.5f);
    if (vol > 255) vol = 255;
    if (vol <= 0) return;
    snd_sfx_stop(c);
#if defined(PRUEBA_VAINA)
    dbglog(DBG_INFO, "AICA %u canal %d empieza %.12s vol %d\n", (unsigned)(timer_us_gettime64() / 16667), c, mues[i].nombre, vol);   /* (Rev 2.15.48) */
#endif
    manda(c, AICA_CH_CMD_START, &mues[i], base_spu[i], mues[i].frec, vol, 128);
}

/* ---------------------------------------------------------------- voces */
/* lee un VOZ1 (VOCES.DAT o VOCESH.DAT) en el AICA; buf/cap: RAM prestada para el fichero (NULL: del monton). Las
   tablas de cuando habla se quedan con las del primero que las traiga (VOCESH.DAT no lleva) */
/* (c2c9) frio, solo al cargar: -Os (el codigo cuenta en pasos de 8 KB de RAM) */
__attribute__((optimize("Os"))) static int voces_lee(const char *fich, void *buf, uint32_t cap)
{
    uint32_t tam = 0, h[8], i, n;
    uint8_t *d;
    if (buf) { if (gd_carga_en(fich, buf, cap, &tam)) return -1; d = buf; }
    else if (!(d = gd_carga(fich, &tam))) return -1;
    memcpy(h, d, sizeof(h));    /* 'VOZ1', n, off_muestras, off_tablas, off_datos, total, idioma[8] */
    if (tam < 32 || memcmp(h, "VOZ1", 4) || h[1] > MAX_VOCES || h[5] > tam || h[4] > tam || h[3] > h[4] ||
        h[2] + 20 * h[1] > h[3]) { if (!buf) free(d); return -1; }
    if (voz_spu) { sfx_voz_calla(); snd_mem_free(voz_spu); voz_spu = 0; n_voz = 0; }
    voz_spu = snd_mem_malloc((h[5] - h[4] + 31) & ~31u);
    if (!voz_spu) { if (!buf) free(d); dbglog(DBG_ERROR, "VOZ: %s no cabe en el AICA\n", fich); return -1; }
    if (!voz_tablas && h[4] > h[3] + 32) {
        voz_tablas_tam = h[4] - h[3];
        if (!(voz_tablas = malloc(voz_tablas_tam))) { if (!buf) free(d); return -1; }
        memcpy(voz_tablas, d + h[3], voz_tablas_tam);
    }
    spu_memload(voz_spu, d + h[4], (h[5] - h[4] + 3) & ~3u);
    n = h[1];
    for (i = 0; i < n; i++) memcpy(&voz[i], d + h[2] + 20 * i, 20);
    voz_vhg = 0;
    if (tam >= h[5] + 8 + 8 * n + 60 + 48 && !memcmp(d + h[5], "VHG1", 4) && !memcmp(d + h[5] + 4, &n, 4)) {
        memcpy(voz_msk, d + h[5] + 8, 8 * n); memcpy(voz_ghk, d + h[5] + 8 + 8 * n, 60); memcpy(voz_cls, d + h[5] + 8 + 8 * n + 60, 48);
        voz_vhg = 1;
    }
    memcpy(voz_idioma, d + 24, 8); voz_idioma[8] = 0;
    n_voz = n;
    if (!buf) free(d);
    dbglog(DBG_INFO, "VOZ: %s, %u muestras, %u KB en el AICA%s\n", fich, (unsigned)n, (unsigned)((h[5] - h[4]) >> 10), voz_vhg ? " (bancos HAM por clase y clave)" : "");
    return 0;
}
static const char *voz_fich;
/* (Rev 2.9.9.b) buf/cap: RAM prestada para leer el fichero (el hueco de la union); NULL: del monton. VOCES.DAT (212 KB)
   ya no cabia seguido en el monton al arrancar ("Out of memory ... diff 217088" desde la 2.9.5) y la carrera se quedaba
   sin las voces de la copiloto */
int sfx_voces_inicia_en(void *buf, uint32_t cap)
{
    if (!listo || n_voz) return n_voz ? 0 : -1;
    if (voces_lee("VOCES.DAT", buf, cap)) return -1;
    voz_fich = "VOCES.DAT";
    canal_voz = snd_sfx_chn_alloc();
    canal_voz_se = snd_sfx_chn_alloc();
    { int k; for (k = 0; k < N_CANAL_SE; k++) canal_se[k] = snd_sfx_chn_alloc(); }
    return 0;
}
/* el juego de voces del modo (el original pide otros bancos por variante: ORC/PERO en OutRun, HC/PERH/HAM en el
   INFARTO); solo relee si cambia */
int sfx_voces_juego(const char *fich, void *buf, uint32_t cap)
{
    if (!listo || !voz_fich) return -1;
    if (!strcmp(voz_fich, fich)) return 0;
    if (voces_lee(fich, buf, cap)) { voces_lee(voz_fich, buf, cap); return -1; }
    voz_fich = fich;
    return 0;
}
int sfx_voces_inicia(void) { return sfx_voces_inicia_en(NULL, 0); }
static int voz_grupo = -1;
void sfx_voz_grupo(int g) { voz_grupo = g; }
/* (VHG1) el grupo del banco que pide el cargador de la etapa del PS2 (0x173a6c: 0x1b3be8 / 0x1b3c70) para la mision m y
   la clave k: base[0x1af710(m)] + k; -1 sin VHG1 */
int sfx_voz_grupo_ham(int m, int k)
{
    int c;
    if (!voz_vhg || k < 0 || k >= 15) return -1;
    c = m >= 0 && m < 48 ? voz_cls[m] & 3 : 0;
    return voz_ghk[c][k] == 0xff ? -1 : voz_ghk[c][k];
}

const void *sfx_voces_tablas(uint32_t *tam) { if (tam) *tam = voz_tablas_tam; return voz_tablas; }
const char *sfx_voces_idioma(void) { return voz_idioma; }

/* (C2C, campeonatos) las voces de los bancos de las peticiones de la etapa (comun/vozmis.c, VOCESM.DAT): se buscan
   antes que las de VOCESH.DAT con 10 bits de id (UFO.pak: 0x23f) */
static const voz_dat_t *voz_x; static volatile int n_voz_x; static uint32_t voz_x_spu; static int voz_x_suena;
/* (Rev 2.15.38) las voces de KITT (KITT.DAT, tools/kitt_voces.py): su propio bloque del AICA, solo con el Firebird */
#define KITT_MAX 24
static voz_dat_t kitt[KITT_MAX]; static int n_kitt; static uint32_t kitt_spu;
void sfx_voz_extra(const void *filas, int n, uint32_t base)
{
    if (voz_x_suena && n_voz_x) sfx_voz_calla();               /* (su memoria del AICA se va a reescribir) */
    n_voz_x = 0; voz_x = filas; voz_x_spu = base; n_voz_x = filas ? n : 0; voz_x_suena = 0;
}
#ifdef DIAG_SND
/* prueba (-DDIAG_SND): cada efecto o voz de los bancos de voz con su hora, su canal y si corta a otro que aun suena */
static uint64_t dg_fin[64]; static int dg_id[64]; static uint32_t dg_n[64];
static void diag_toca(int canal, int id, uint32_t n, uint32_t frec)
{
    uint64_t t = timer_us_gettime64(); int c = canal & 63;
    if (dg_fin[c] > t) dbglog(DBG_INFO, "DIAGSND %u ms canal %d 0x%x corta 0x%x al %d%%\n", (unsigned)(t / 1000), canal, id & 0x3ff,
                              dg_id[c], (int)(100 - (dg_fin[c] - t) * 100 / (dg_n[c] ? dg_n[c] : 1)));
    else dbglog(DBG_INFO, "DIAGSND %u ms canal %d 0x%x\n", (unsigned)(t / 1000), canal, id & 0x3ff);
    dg_n[c] = frec ? (uint32_t)((uint64_t)n * 1000000 / frec) : 0; dg_fin[c] = t + dg_n[c]; dg_id[c] = id & 0x3ff;
}
#define DIAG_TOCA(c, id, n, f) diag_toca(c, id, n, f)
#else
#define DIAG_TOCA(c, id, n, f) ((void)0)
#endif
static void toca_voz(int id, int canal)
{
#if defined(PRUEBA_VAINA)
    dbglog(DBG_INFO, "AICA %u canal %d voz %03x\n", (unsigned)(timer_us_gettime64() / 16667), canal, id & 0xfff);   /* (Rev 2.15.49) */
#endif
    int i, vol;
    muestra_dat_t m;
    const voz_dat_t *r; uint32_t base;
    if (canal < 0 && canal != CANAL_SE) return;
    for (i = 0; i < n_voz_x && voz_x[i].id != (id & 0x3ff); i++) ;
    if (i < n_voz_x) {
        vol = (int)(vol_se(voz_x[i].vol) * vol_general + 0.5f);
        if (vol > 255) vol = 255;
        if (vol <= 0) return;
        DIAGLOG(DBG_INFO, "VOZ 0x%x (peticion)\n", id & 0x3ff);
        if (canal == CANAL_SE && (canal = elige_se(id & 0x3ff, voz_x[i].n, voz_x[i].frec)) < 0) return;
        memset(&m, 0, sizeof m);
        m.formato = 2; m.fin = voz_x[i].n;
        DIAG_TOCA(canal, id, voz_x[i].n, voz_x[i].frec);
        snd_sfx_stop(canal); voz_x_suena = 1;
        manda(canal, AICA_CH_CMD_START, &m, voz_x_spu + voz_x[i].desp, voz_x[i].frec, vol, 128);
        return;
    }
    for (i = 0; i < n_kitt && kitt[i].id != (id & 0x1ff); i++) ;   /* (Rev 2.15.38) las de KITT.DAT, en su bloque */
    if (i < n_kitt) { r = &kitt[i]; base = kitt_spu; goto toca; }
    i = n_voz;
    if (voz_vhg) {                                              /* (VHG1) la del banco de la etapa, si no la de siempre */
        uint64_t b = voz_grupo >= 0 && voz_grupo < 64 ? (uint64_t)1 << voz_grupo : 0;
        if (b) for (i = 0; i < n_voz && !(voz[i].id == (id & 0x1ff) && (voz_msk[i] & b)); i++) ;
        if (i >= n_voz) for (i = 0; i < n_voz && !(voz[i].id == (id & 0x1ff) && !voz_msk[i]); i++) ;
    } else if (voz_grupo >= 0) {                                /* la del banco de la etapa (HAM: id + 0x200 (g + 1)) */
        int k = (id & 0x1ff) + 0x200 * (voz_grupo + 1);
        for (i = 0; i < n_voz && voz[i].id != k; i++) ;
    }
    if (i >= n_voz) for (i = 0; i < n_voz && voz[i].id != (id & 0x1ff); i++) ;
    if (i >= n_voz) return;
    r = &voz[i]; base = voz_spu;
toca:
    vol = (int)(vol_se(r->vol) * vol_general + 0.5f);       /* como los efectos SE (vol_se) */
    if (vol > 255) vol = 255;
    if (vol <= 0) return;
    if (canal == CANAL_SE && (canal = elige_se(id & 0x1ff, r->n, r->frec)) < 0) return;
    if ((id & 0x1ff) != 0x18d) DIAGLOG(DBG_INFO, "VOZ 0x%x\n", id & 0x1ff);   /* para las pruebas (consola) */
    memset(&m, 0, sizeof m);
    m.formato = 2; m.bucle = 0; m.ini = 0; m.fin = r->n;
    DIAG_TOCA(canal, id, r->n, r->frec);
    snd_sfx_stop(canal);
    manda(canal, AICA_CH_CMD_START, &m, base + r->desp, r->frec, vol, 128);
}

/* (0x4d y 0x18d, de carrera, siguen por su canal de siempre: fuera de lo que se arreglo, ver PARIDAD) */
void sfx_voz(int id) { if (n_voz || n_voz_x || n_kitt) toca_voz(id, (id & 0x1ff) == 0x4d || (id & 0x1ff) == 0x18d ? canal_voz_se : canal_voz); }
void sfx_voz_se(int id) { if (n_voz || n_voz_x) toca_voz(id, CANAL_SE); }   /* efectos de los bancos de voz (424940 directo) */

/* (Rev 2.15.38) si hay muestra para la voz del id (9 bits; KITT.DAT o el juego de voces cargado) y cuantos cuadros de
   60 Hz dura (0 si no esta) */
static const voz_dat_t *voz_fila(int id)
{
    int i; id &= 0x1ff;
    for (i = 0; i < n_kitt; i++) if (kitt[i].id == id) return &kitt[i];
    for (i = 0; i < n_voz; i++) if (voz[i].id == id) return &voz[i];
    return NULL;
}
int sfx_voz_hay(int id) { return voz_fila(id) != NULL; }
int sfx_voz_cuadros(int id) { const voz_dat_t *r = voz_fila(id); return r && r->frec ? (int)((r->n * 60u + r->frec - 1) / r->frec) : 0; }
/* KITT.DAT (un VOZ1 de tools/kitt_voces.py con los datos desde el sector 1): a su bloque del AICA en trozos de 32 KB
   (en la carrera no hay RAM para leerlo de una vez); solo con el Firebird (demo/main.c). 0 = bien */
#define KITT_TROZO 16
/* (Rev 2.15.45) lo mismo con otro fichero de voces del coche: VAINA.DAT de la vaina (tools/kitt_voces.py --vaina; las
   pone el usuario), en el mismo bloque (solo hay un coche en carrera) */
__attribute__((optimize("Os"))) int sfx_voces_coche_carga(const char *fich)
{
    uint32_t lba, tam, h[8], q = 0, n, td = 0; uint8_t *t; int e = 0;
    if (!listo) return -1;
    if (n_kitt) return 0;
    if (gd_busca(fich, &lba, &tam)) { dbglog(DBG_INFO, "VOCES: sin %s\n", fich); return -1; }
    if (!(t = memalign(32, KITT_TROZO * 2048))) return -2;
    if (gd_lee(lba, 1, t)) e = 3;
    else {
        memcpy(h, t, 32); n = h[1]; td = h[5] - h[4];
        if (memcmp(h, "VOZ1", 4) || !n || n > KITT_MAX || h[2] + 20 * n > 2048 || h[4] != 2048 || h[5] > tam || h[5] <= h[4]) e = 4;
        else if (!(kitt_spu = snd_mem_malloc((td + 31) & ~31u))) e = 5;
        else {
            memcpy(kitt, t + h[2], 20 * n);
            for (q = 0; q < td; q += KITT_TROZO * 2048) {
                uint32_t c = td - q > KITT_TROZO * 2048 ? KITT_TROZO * 2048 : td - q;
                if (gd_lee(lba + 1 + (q >> 11), (int)((c + 2047) >> 11), t)) break;
                spu_memload(kitt_spu + q, t, (c + 3) & ~3u);
            }
            if (q < td) { snd_mem_free(kitt_spu); kitt_spu = 0; e = 6; }
            else n_kitt = (int)n;
        }
    }
    free(t);
    if (e) { dbglog(DBG_ERROR, "VOCES: %s no (%d; AICA libre %u KB)\n", fich, e, (unsigned)(snd_mem_available() >> 10)); return -e; }
    dbglog(DBG_INFO, "VOCES: %s, %d voces, %u KB en el AICA (libre %u KB)\n", fich, n_kitt, (unsigned)(td >> 10), (unsigned)(snd_mem_available() >> 10));
    return 0;
}
int sfx_kitt_carga(void) { return sfx_voces_coche_carga("KITT.DAT"); }
void sfx_kitt_suelta(void)
{
    if (!kitt_spu) return;
    if (canal_voz >= 0) snd_sfx_stop(canal_voz);
    n_kitt = 0; snd_mem_free(kitt_spu); kitt_spu = 0;
}

/* una muestra suelta (ADPCM de Yamaha) por el canal de efectos de las voces: el efecto 0x96 de la escena de la meta
   (demo/meta.c). sfx_muestra_sube la deja en el AICA (0 si no cabe); vol: el de la tabla SE del IRX */
uint32_t sfx_muestra_sube(const void *adpcm, uint32_t bytes)
{
    uint32_t a;
    if (!listo || !bytes) return 0;
    if (!(a = snd_mem_malloc((bytes + 31) & ~31u))) return 0;
    spu_memload(a, (void *)adpcm, (bytes + 3) & ~3u);
    return a;
}
void sfx_muestra_baja(uint32_t a) { if (a) { if (canal_voz_se >= 0) snd_sfx_stop(canal_voz_se); snd_mem_free(a); } }
void sfx_muestra_toca(uint32_t a, uint32_t muestras, uint32_t hz, int vol_irx) { sfx_muestra_toca_en(canal_voz_se, a, muestras, hz, vol_irx); }
int  sfx_canal_nuevo(void) { return listo ? snd_sfx_chn_alloc() : -1; }
void sfx_canal_calla(int canal) { if (canal >= 0) snd_sfx_stop(canal); }
/* (Rev 2.15.46) el tono y el volumen de un canal que ya suena (el motor de la vaina, VSFX.DAT): hz de reproduccion
   (0: solo el volumen) */
void sfx_canal_tono(int canal, uint32_t hz, int vol_irx)
{
    int vol;
    if (!listo || canal < 0) return;
    vol = (int)(vol_se(vol_irx) * vol_general + 0.5f);
    manda(canal, AICA_CH_CMD_UPDATE | AICA_CH_UPDATE_SET_VOL | (hz ? AICA_CH_UPDATE_SET_FREQ : 0), NULL, 0, hz, vol > 255 ? 255 : vol < 0 ? 0 : vol, 128);
}
/* el volumen de un canal que ya suena (el fundido de la sirena del Ecto-1): vol_irx como en sfx_muestra_bucle_en */
void sfx_canal_volumen(int canal, int vol_irx) { sfx_canal_tono(canal, 0, vol_irx); }
void sfx_muestra_toca_en(int canal_voz_se, uint32_t a, uint32_t muestras, uint32_t hz, int vol_irx)
{
#if defined(PRUEBA_VAINA)
    dbglog(DBG_INFO, "AICA %u canal %d suelta %u muestras a %u Hz\n", (unsigned)(timer_us_gettime64() / 16667), canal_voz_se, (unsigned)muestras, (unsigned)hz);   /* (Rev 2.15.49) */
#endif
    muestra_dat_t m; int vol;
    if (!listo || !a || canal_voz_se < 0) return;
    vol = (int)(vol_se(vol_irx) * vol_general + 0.5f);
    if (vol > 255) vol = 255;
    if (vol <= 0) return;
    memset(&m, 0, sizeof m);
    m.formato = 2; m.bucle = 0; m.ini = 0; m.fin = muestras;
    DIAG_TOCA(canal_voz_se, 0x3ff, muestras, hz);
    snd_sfx_stop(canal_voz_se);
    manda(canal_voz_se, AICA_CH_CMD_START, &m, a, hz, vol, 128);
}

/* (DeLorean) una muestra ADPCM ya subida, en bucle entero, por un canal propio (el zumbido del vuelo largo) */
void sfx_muestra_bucle_en(int canal, uint32_t a, uint32_t muestras, uint32_t hz, int vol_irx)
{
#if defined(PRUEBA_VAINA)
    dbglog(DBG_INFO, "AICA %u canal %d bucle %u muestras a %u Hz\n", (unsigned)(timer_us_gettime64() / 16667), canal, (unsigned)muestras, (unsigned)hz);   /* (Rev 2.15.49) */
#endif
    muestra_dat_t m; int vol;
    if (!listo || !a || canal < 0) return;
    vol = (int)(vol_se(vol_irx) * vol_general + 0.5f);
    if (vol > 255) vol = 255;
    if (vol <= 0) return;
    memset(&m, 0, sizeof m);
    m.formato = 2; m.bucle = 1; m.ini = 0; m.fin = muestras;
    snd_sfx_stop(canal);
    manda(canal, AICA_CH_CMD_START, &m, a, hz, vol, 128);
}

void sfx_voz_calla(void)
{
    if (canal_voz >= 0) snd_sfx_stop(canal_voz);
    if (canal_voz_se >= 0) snd_sfx_stop(canal_voz_se);
    { int k; for (k = 0; k < N_CANAL_SE; k++) if (canal_se[k] >= 0) { snd_sfx_stop(canal_se[k]); se_fin[k] = 0; } }
}

/* Rev 2.9.3 (pedido del usuario: "claxon en X"): la bocina. DESVIACION: el PS2 no tiene bocina (el PC si: boton 2, y en
   el modo OutRun la acompanante contesta con la voz 0x163) ni muestra de bocina en ningun banco: el sonido es propio,
   sintetizado aqui (dos tonos de 400 y 500 Hz con armonicos impares suavizados, como una bocina de dos notas), en PCM de
   16 bits a 24 kHz: 2400 muestras = 10 ms x 10, un numero entero de periodos de los dos tonos para el bucle. Suena en
   bucle mientras se pulsa. */
#define BOC_HZ 24000
#define BOC_N 2400
static uint32_t boc_a; static int boc_canal = -1, boc_on;
static int bocina_prepara(void)
{
    int16_t *b; int i, k; const float PI2 = 6.2831853f;
    if (boc_a) return 0;
    if (!(b = malloc(BOC_N * 2))) return -1;
    for (i = 0; i < BOC_N; i++) {
        float t = (float)i / BOC_HZ, v = 0;
        for (k = 1; k <= 7; k += 2) {                           /* cuadrada suave: armonicos impares 1/k^1,5 */
            float g = 1.0f / (k * sqrtf((float)k));
            v += g * (sinf(PI2 * 400.0f * k * t) + 0.9f * sinf(PI2 * 500.0f * k * t));
        }
        v *= 6500.0f;
        if (v > 32000.0f) v = 32000.0f; else if (v < -32000.0f) v = -32000.0f;
        b[i] = (int16_t)v;
    }
    boc_a = snd_mem_malloc(BOC_N * 2);
    if (boc_a) spu_memload(boc_a, b, BOC_N * 2);
    free(b);
    if (!boc_a) return -1;
    boc_canal = snd_sfx_chn_alloc();
    return boc_canal < 0 ? -1 : 0;
}
void sfx_bocina(int on)
{
    muestra_dat_t m; int vol;
    if (!listo) return;
    on = on ? 1 : 0;
    if (on == boc_on) return;
    boc_on = on;
    if (!on) { if (boc_canal >= 0) snd_sfx_stop(boc_canal); return; }
    if (bocina_prepara()) return;
    vol = (int)(vol_se(0x2c00) * vol_general + 0.5f);
    if (vol > 255) vol = 255;
    if (vol <= 0) return;
    memset(&m, 0, sizeof m);
    m.formato = 1; m.bucle = 1; m.ini = 0; m.fin = BOC_N;
    manda(boc_canal, AICA_CH_CMD_START, &m, boc_a, BOC_HZ, vol, 128);
    dbglog(DBG_INFO, "SFX: bocina (canal %d, volumen %d)\n", boc_canal, vol);
}
