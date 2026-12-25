"""MADRID DREAM en CONTRARRELOJ: sus dos tablas de records (comun/rksp.c), y una partida anterior (74 tablas) se lee igual"""
import os, shutil, subprocess
import pytest
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
C = r'''
#include <stdio.h>
#include <string.h>
#include "rksp.h"
static uint8_t b[RKTA_BLOQUE], v[RKTA_BLOQUE];
int main(void)
{
    uint16_t n = 0x4a; uint32_t w;
    if (rkta_indice(0x54) != 0x4a || rkta_indice(0x55) != 0x4b || rkta_indice(0x56) != -1 || rkta_indice(0x53) != 0x49) return 1;
    if (rkta_inserta(0x53, 50000, 1, 0, 0, "ABC") != 0) return 2;
    rkta_bloque(b); memcpy(v, b, sizeof v); memcpy(v, &n, 2);
    if (rkta_pon(v, 4 + 0x4a * RKTA_FILAS * 8)) return 3;              /* la partida anterior */
    memcpy(&w, rkta_tablas() + 0x49 * RKTA_FILAS * 8, 4); if ((w & 0x7fffff) != 50000) return 4;
    if (rkta_inserta(0x54, 61000, 1, 0, 0, "ABC") != 0 || rkta_inserta(0x54, 60000, 1, 0, 0, "ABC") != 0 || rkta_inserta(0x55, 70000, 1, 0, 0, "ABC") != 0) return 5;
    if (rkta_inserta(0x54, 60500, 1, 0, 0, "ABC") != 1) return 6;
    if (rkta_bloque(b) != (int)sizeof b || rkta_pon(b, sizeof b)) return 7;
    memcpy(&w, rkta_tablas() + 0x4a * RKTA_FILAS * 8, 4); if ((w & 0x7fffff) != 60000) return 8;
    memcpy(&w, rkta_tablas() + 0x4b * RKTA_FILAS * 8, 4); return (w & 0x7fffff) == 70000 ? 0 : 9;
}
'''


@pytest.mark.skipif(not shutil.which('gcc'), reason='sin gcc')
def test_records(tmp_path):
    f = tmp_path / 'p.c'; f.write_text(C); e = str(tmp_path / 'p')
    subprocess.run(['gcc', '-I', os.path.join(RAIZ, 'comun'), str(f), os.path.join(RAIZ, 'comun', 'rksp.c'), '-o', e, '-lm'], check=True)
    assert subprocess.run([e]).returncode == 0
