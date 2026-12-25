"""el descompresor de comun/gd.c (infla), compilado para el PC, contra tools/zdef.py: byte a byte, con la ventana de un
sector y con la de 64 KB; y con ficheros cortados o estropeados no se sale de sus bufferes (sanitizers)"""
import os, shutil, subprocess, sys, zlib
import numpy as np
import pytest
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(R, 'tools'))
import zdef
pytestmark = pytest.mark.skipif(not shutil.which('gcc'), reason='sin gcc')
CAB = '''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define PAK_TROZO 16384u
static FILE *F; static void gd_cede(void) {}
static int lee(uint32_t l, uint32_t n, uint8_t *b) { fseek(F, l * 2048L, SEEK_SET); memset(b, 0, n * 2048); return !fread(b, 1, n * 2048, F); }
'''
FIN = '''
int main(int c, char **a) { static uint8_t s[2048]; uint32_t tam, tz, w = atoi(a[3]); uint8_t *d, *v = malloc(w * 2048); int r; FILE *g; F = fopen(a[1], "rb");
 fseek(F, 0, SEEK_END); tz = ftell(F); lee(0, 1, s); memcpy(&tam, s + 4, 4); d = calloc(1, tam); zf.v = v; zf.ns = w; zf.p = s + 16; zf.e = s + 2048; zf.lba = 1;
 zf.fin = (tz + 2047) / 2048; r = infla(d, tam); g = fopen(a[2], "wb"); fwrite(d, 1, tam, g); fclose(g); fclose(F); free(d); free(v); return r ? 3 : 0; }'''


@pytest.fixture(scope='module')
def prog(tmp_path_factory):
    d = tmp_path_factory.mktemp('z'); t = open(os.path.join(R, 'comun', 'gd.c'), encoding='utf-8').read()
    (d / 't.c').write_text(CAB + t[t.index('static struct { uint32_t lba, fin, ns, bits;'):t.index('static int zdef_lee(')] + FIN)
    subprocess.run(['gcc', '-O1', '-Wall', '-Werror', '-fsanitize=address,undefined', '-fno-sanitize-recover', '-o', str(d / 't'), str(d / 't.c')], check=True); return d


def casos():
    r = np.random.RandomState(1); return {'ceros': bytes(300000), 'ruido': b'ab' * 5000 + r.randint(0, 256, 70000, np.uint8).tobytes(), 'mezcla': (np.cumsum(r.randint(-2, 3, 400000)) & 255).astype(np.uint8).tobytes(), 'corto': b'hola' * 40}


@pytest.mark.parametrize('n', list(casos()))
def test_igual(prog, n):
    b = casos()[n]; z = zdef.comprime(b); assert z[:4] == b'ZDEF' and zdef.expande(z) == b; (prog / 'z').write_bytes(z)
    for w in ('1', '32'): assert subprocess.run([str(prog / 't'), str(prog / 'z'), str(prog / 'o'), w]).returncode == 0; assert (prog / 'o').read_bytes() == b


def test_estropeado(prog):
    b = casos()['mezcla']; z = bytearray(zdef.comprime(b)); r = np.random.RandomState(2)
    for k in range(25):
        q = bytearray(z)
        if k % 2: q = q[:r.randint(100, len(z) - 5000)]
        else:
            for i in r.randint(16, len(z), 5): q[i] ^= 1 << r.randint(8)
        (prog / 'z').write_bytes(q); assert subprocess.run([str(prog / 't'), str(prog / 'z'), str(prog / 'o'), '4']).returncode in (0, 3)
