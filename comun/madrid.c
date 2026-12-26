/* MADRID DREAM en los menus (madrid.h): las dos tarjetas de MADCART.DAT ('MCT1', n y, desde el byte 32, n texturas VQ de
   256 x 256 RGB565; tools/madrid.py tarjetas) */
#include <kos.h>
#include <string.h>
#include <stdlib.h>
#include "gd.h"
#include "musica.h"
#include "madrid.h"

#define TAM_T (2048 + 16384)
static pvr_ptr_t vt[2]; static int estado;                  /* 0 sin mirar, 1 en la VRAM, -1 no se pudo */

int madrid_hay(void)
{
    static int hay = -1; uint32_t l, t;
    if (hay < 0) { hay = !gd_busca("MADCART.DAT", &l, &t) && t >= 32 + 2 * TAM_T; }
    return hay;
}
int madrid_prologo_hay(void)
{
    static int hay = -1; uint32_t a, b;
    if (hay < 0) hay = madrid_hay() && !gd_busca("BK902.DAT", &a, &b);
    return hay;
}
void madrid_sube(void)
{
    uint8_t *b; uint32_t t; int i;
    if (estado == 1) return;
    estado = -1;
    if (!madrid_hay()) return;
    musica_pausa_lectura(1); b = gd_carga("MADCART.DAT", &t); musica_pausa_lectura(0);
    if (!b) return;
    if (!memcmp(b, "MCT1", 4) && (vt[0] = pvr_mem_malloc(TAM_T))) {
        if ((vt[1] = pvr_mem_malloc(TAM_T))) { for (i = 0; i < 2; i++) pvr_txr_load(b + 32 + i * TAM_T, vt[i], TAM_T); estado = 1; }
        else { pvr_mem_free(vt[0]); vt[0] = NULL; }
    }
    free(b);
    if (estado != 1) dbglog(DBG_ERROR, "MADRID: sin VRAM para la tarjeta\n");
}
void madrid_suelta(void)
{
    if (estado == 1) { pvr_wait_ready(); pvr_mem_free(vt[0]); pvr_mem_free(vt[1]); vt[0] = vt[1] = NULL; }
    estado = 0;
}
static void cuadro(pvr_poly_cxt_t *c, float x, float y, float w, float h, uint32_t col, float z, float u, float v)
{
    pvr_poly_hdr_t hd __attribute__((aligned(32))); pvr_vertex_t p __attribute__((aligned(32))); int i;
    c->gen.culling = PVR_CULLING_NONE; c->depth.comparison = PVR_DEPTHCMP_GEQUAL;
    pvr_poly_compile(&hd, c); pvr_prim(&hd, sizeof hd);
    for (i = 0; i < 4; i++) {
        p.flags = i == 3 ? PVR_CMD_VERTEX_EOL : PVR_CMD_VERTEX; p.x = x + (i >> 1 ? w : 0); p.y = y + (i & 1 ? 0 : h); p.z = z;
        p.u = i >> 1 ? u : 0; p.v = i & 1 ? 0 : v; p.argb = col; p.oargb = 0; pvr_prim(&p, sizeof p);
    }
}
void madrid_caja(float x, float y, float w, float h, uint32_t argb, float z)
{
    pvr_poly_cxt_t c; pvr_poly_cxt_col(&c, PVR_LIST_TR_POLY); cuadro(&c, x, y, w, h, argb, z, 0, 0);
}
void madrid_tarjeta(int noche, float x, float y, float esc, float alfa, float z)
{
    uint32_t a = alfa >= 1 ? 255 : alfa <= 0 ? 0 : (uint32_t)(alfa * 255); pvr_poly_cxt_t c;
    if (!estado) madrid_sube();
    madrid_caja(x + 2, y + 2, 185 * esc, 220 * esc, (a * 110 / 255) << 24, z); madrid_caja(x, y, 185 * esc, 220 * esc, a << 24 | 0xffffff, z + .001f);
    if (estado != 1) { madrid_caja(x + 4 * esc, y + 4 * esc, 177 * esc, 212 * esc, a << 24 | (noche ? 0x241a50 : 0x3a7ad6), z + .002f); return; }
    pvr_poly_cxt_txr(&c, PVR_LIST_TR_POLY, PVR_TXRFMT_RGB565 | PVR_TXRFMT_TWIDDLED | PVR_TXRFMT_VQ_ENABLE, 256, 256, vt[noche & 1], PVR_FILTER_BILINEAR);
    cuadro(&c, x + 4 * esc, y + 4 * esc, 177 * esc, 212 * esc, a << 24 | 0xffffff, z + .002f, 1, 1);
}
