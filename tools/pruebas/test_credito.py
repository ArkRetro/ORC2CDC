"""tools/sella_credito.py y el credito del port (PORT BY ARKRETRO, comun/menu.c; docs/DREAMCAST.md, "Credito del port").

- La huella CRED_H de comun/menu.c es la FNV-1a de las 16 letras que guardan las mascaras CO(...) del binario normal,
  y la de PRUEBA_ARKR_ROTO no cuadra.
- La herramienta sella un ELF sintetico (direccion, largo y huella del tramo cred_*/credito_*), --comprueba dice
  bien, y un byte cambiado en el tramo o una funcion ajena dentro de el se notan.
- Si hay un demo/demo.elf enlazado (make -C demo), su sello cuadra con su codigo."""
import os, re, struct, subprocess, sys, tempfile, unittest
from pathlib import Path
import comun  # noqa: F401  (tools/ en sys.path)
import sella_credito as sc

RAIZ = Path(__file__).resolve().parents[2]
HERRAMIENTA = RAIZ / 'tools' / 'sella_credito.py'


def mascaras():
    """(letras del binario normal, letras de PRUEBA_ARKR_ROTO, CRED_H, funcion de la mascara) de comun/menu.c"""
    s = (RAIZ / 'comun' / 'menu.c').read_text(encoding='utf-8')
    m = re.search(r'#define CRED_M\(i\) \((0x[0-9A-Fa-f]+)u \+ (0x[0-9A-Fa-f]+)u \* \(i\)\)', s)
    a, b = int(m.group(1), 16), int(m.group(2), 16)
    bloque = s[s.index('cred_ofus[16] = {'):s.index('};', s.index('cred_ofus[16] = {'))]
    roto = bloque[bloque.index('#ifdef PRUEBA_ARKR_ROTO'):bloque.index('#else')]
    normal = bloque[:bloque.index('#ifdef')] + bloque[bloque.index('#else'):]
    letras = lambda t: [(c, int(i)) for c, i in re.findall(r"CO\('(.)', (\d+)\)", t)]
    h = int(re.search(r'#define CRED_H (0x[0-9A-Fa-f]+)u', s).group(1), 16)
    return letras(normal), letras(roto), h, (lambda i: (a + b * i) & 0xFF)


def elf_sintetico(funcs, cod=None):
    """ELF32 little endian con .text en 0x1000 (cod), cred_sello (12 bytes) en .rodata (0x2000) y los simbolos
    funcs = [(nombre, direccion, tam)] (FUNC)"""
    cod = cod if cod is not None else bytes(range(256)) * 2
    rod = b'\0' * 12
    strtab = b'\0'; nombres = {}
    for n in ['_cred_sello'] + [f[0] for f in funcs]:
        nombres[n] = len(strtab); strtab += n.encode() + b'\0'
    sym = b'\0' * 16 + struct.pack('<IIIBBH', nombres['_cred_sello'], 0x2000, 12, 0x11, 0, 2)
    for n, d, t in funcs:
        sym += struct.pack('<IIIBBH', nombres[n], d, t, 0x12, 0, 1)
    shstr = b'\0.text\0.rodata\0.symtab\0.strtab\0.shstrtab\0'
    off = 0x34; partes = []
    def pon(b):
        nonlocal off
        o = off; partes.append(b); off += len(b); return o
    o_text, o_rod, o_sym, o_str, o_shs = pon(cod), pon(rod), pon(sym), pon(strtab), pon(shstr)
    sh = b'\0' * 40
    sh += struct.pack('<10I', 1, 1, 6, 0x1000, o_text, len(cod), 0, 0, 4, 0)
    sh += struct.pack('<10I', 7, 1, 2, 0x2000, o_rod, len(rod), 0, 0, 4, 0)
    sh += struct.pack('<10I', 15, 2, 0, 0, o_sym, len(sym), 4, 1, 4, 16)
    sh += struct.pack('<10I', 23, 3, 0, 0, o_str, len(strtab), 0, 0, 1, 0)
    sh += struct.pack('<10I', 31, 3, 0, 0, o_shs, len(shstr), 0, 0, 1, 0)
    cab = b'\x7fELF\x01\x01\x01' + b'\0' * 9 + struct.pack('<HHIIIIIHHHHHH', 2, 42, 1, 0x1000, 0, off, 0, 0x34, 0, 0,
                                                             40, 6, 5)
    return cab + b''.join(partes) + sh


class Credito(unittest.TestCase):
    def test_huella_del_rotulo(self):
        normal, roto, h, mask = mascaras()
        self.assertEqual([i for _, i in normal], list(range(16)))
        texto = ''.join(c for c, _ in normal)
        self.assertEqual(texto, 'PORT BY ARKRETRO')
        self.assertEqual(sc.fnv1a(texto.encode()), h)
        alterado = texto[:15] + roto[0][0]
        self.assertNotEqual(sc.fnv1a(alterado.encode()), h)
        # lo que guarda el binario: ninguna letra en claro
        guardado = bytes(ord(c) ^ mask(i) for c, i in normal)
        self.assertNotIn(b'PORT', guardado)
        self.assertEqual(bytes(b ^ mask(i) for i, b in enumerate(guardado)), b'PORT BY ARKRETRO')

    def test_fnv1a(self):
        self.assertEqual(sc.fnv1a(b''), 0x811C9DC5)
        self.assertEqual(sc.fnv1a(b'a'), 0xE40C292C)

    def _herramienta(self, ruta, *extra):
        return subprocess.run([sys.executable, '-I', str(HERRAMIENTA), *extra, ruta], capture_output=True, text=True)

    def test_sella_y_comprueba(self):
        funcs = [('_cred_fnv', 0x1010, 0x20), ('_credito_comprueba', 0x1030, 0x40), ('_cred_dibuja', 0x1070, 0x10)]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'a.elf')
            Path(p).write_bytes(elf_sintetico(funcs))
            self.assertEqual(self._herramienta(p, '--comprueba').returncode, 1)     # sin sellar
            r = self._herramienta(p)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            datos = Path(p).read_bytes()
            ini, tam, h, pos, nf = sc.calcula(datos)
            self.assertEqual((ini, tam, nf), (0x1010, 0x70, 3))
            cod = (bytes(range(256)) * 2)[0x10:0x80]
            self.assertEqual(h, sc.fnv1a(cod))
            self.assertEqual(struct.unpack_from('<III', datos, pos), (0x1010, 0x70, h))
            self.assertEqual(self._herramienta(p, '--comprueba').returncode, 0)
            self.assertEqual(self._herramienta(p).returncode, 0)                    # otra vez: lo mismo
            self.assertEqual(Path(p).read_bytes(), datos)
            # un byte del tramo cambiado: el sello ya no cuadra
            b = bytearray(datos); b[0x34 + 0x40] ^= 1
            Path(p).write_bytes(bytes(b))
            self.assertEqual(self._herramienta(p, '--comprueba').returncode, 1)

    def test_tramo_ajeno(self):
        funcs = [('_cred_fnv', 0x1010, 0x20), ('_otra', 0x1030, 0x10), ('_cred_dibuja', 0x1040, 0x10)]
        with self.assertRaises(SystemExit) as e:
            sc.calcula(elf_sintetico(funcs))
        self.assertIn('_otra', str(e.exception))

    def test_elf_del_demo(self):
        elf = RAIZ / 'demo' / 'demo.elf'
        if not elf.exists():
            self.skipTest('sin demo/demo.elf (make -C demo)')
        r = self._herramienta(str(elf), '--comprueba')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        ini, tam, h, pos, nf = sc.calcula(elf.read_bytes())
        self.assertGreaterEqual(nf, 5)
        self.assertLess(tam, 1024)


if __name__ == '__main__':
    unittest.main()
