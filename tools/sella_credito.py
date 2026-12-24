#!/usr/bin/env python3
"""Sella el credito del port (PORT BY ARKRETRO) en el ELF enlazado del demo (comun/menu.c, docs/DREAMCAST.md).

Uso: sella_credito.py demo.elf            escribe el sello en el ELF (lo llama demo/Makefile al enlazar)
     sella_credito.py --comprueba demo.elf  solo mira si el sello cuadra (0 si cuadra, 1 si no)

El codigo del rotulo y de sus comprobaciones va en una seccion propia (.text.credito, funciones cred_* y credito_*),
que el enlazador deja seguida dentro de .text. Aqui se busca ese tramo por la tabla de simbolos, se calcula su huella
FNV-1a de 32 bits y se escriben direccion, largo y huella en la variable cred_sello (tres palabras de 32 bits, little
endian). Al arrancar y al empezar cada carrera el programa repite la cuenta sobre su propio codigo en la RAM.
Solo Python estandar (corre igual en windows/construye.sh)."""
import struct
import sys

PREFIJOS = ('_cred_', '_credito_')
SELLO = '_cred_sello'


def fnv1a(datos):
    h = 0x811C9DC5
    for c in datos:
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h


def lee_elf(datos):
    """secciones [(nombre, tipo, dir, desplazamiento, tam, link, entsize)] de un ELF32 little endian"""
    if datos[:4] != b'\x7fELF' or datos[4] != 1 or datos[5] != 1:
        raise SystemExit('sella_credito: no es un ELF32 little endian')
    shoff, = struct.unpack_from('<I', datos, 0x20)
    shentsize, shnum, shstrndx = struct.unpack_from('<HHH', datos, 0x2E)
    crudas = [struct.unpack_from('<IIIIIIIIII', datos, shoff + i * shentsize) for i in range(shnum)]
    nombres = crudas[shstrndx]
    def nom(o):
        i = nombres[4] + o
        return datos[i:datos.index(b'\0', i)].decode('ascii')
    return [(nom(s[0]), s[1], s[3], s[4], s[5], s[6], s[9]) for s in crudas]


def simbolos(datos, secs):
    """{nombre: (valor, tam, tipo)} de .symtab"""
    tab = [s for s in secs if s[1] == 2]
    if not tab:
        raise SystemExit('sella_credito: el ELF no tiene tabla de simbolos')
    _, _, _, off, tam, link, ent = tab[0]
    st = secs[link][3]
    r = {}
    for i in range(tam // ent):
        nm, val, sz, info, _, _ = struct.unpack_from('<IIIBBH', datos, off + i * ent)
        if not nm:
            continue
        j = st + nm
        n = datos[j:datos.index(b'\0', j)].decode('ascii', 'replace')
        r.setdefault(n, []).append((val, sz, info & 0xF))
    return r


def desplazamiento(secs, direccion, tam):
    """posicion en el fichero de [direccion, direccion + tam) (una seccion con contenido)"""
    for n, tipo, d, off, t, _, _ in secs:
        if tipo != 8 and d and d <= direccion and direccion + tam <= d + t:
            return off + direccion - d
    raise SystemExit('sella_credito: 0x%08x (+%d) fuera de las secciones del ELF' % (direccion, tam))


def calcula(datos):
    """(dir, tam, huella) del tramo sellado y la posicion de cred_sello en el fichero"""
    secs = lee_elf(datos)
    sims = simbolos(datos, secs)
    if SELLO not in sims:
        raise SystemExit('sella_credito: falta %s (comun/menu.c)' % SELLO)
    funcs = [(v, t, n) for n, l in sims.items() for v, t, ty in l if ty == 2 and t and n.startswith(PREFIJOS)]
    if not funcs:
        raise SystemExit('sella_credito: no hay funciones cred_*/credito_*')
    ini = min(v for v, _, _ in funcs)
    fin = max(v + t for v, t, _ in funcs)
    ajenas = sorted(n for n, l in sims.items() for v, t, ty in l
                    if ty == 2 and t and not n.startswith(PREFIJOS) and v < fin and v + t > ini)
    if ajenas:
        raise SystemExit('sella_credito: el tramo 0x%08x..0x%08x no es solo del credito: %s' % (ini, fin, ', '.join(ajenas)))
    if fin - ini > 4096:
        raise SystemExit('sella_credito: tramo de %d bytes: demasiado largo' % (fin - ini))
    cod = datos[desplazamiento(secs, ini, fin - ini):][:fin - ini]
    v, t, _ = sims[SELLO][0]
    if t != 12:
        raise SystemExit('sella_credito: %s mide %d bytes (12 esperados)' % (SELLO, t))
    return ini, fin - ini, fnv1a(cod), desplazamiento(secs, v, 12), len(funcs)


def main(args):
    solo_mira = '--comprueba' in args
    args = [a for a in args if a != '--comprueba']
    if len(args) != 1:
        print(__doc__.split('\n\n')[1])
        return 2
    datos = bytearray(open(args[0], 'rb').read())
    ini, tam, h, pos, nf = calcula(datos)
    sello = struct.pack('<III', ini, tam, h)
    if solo_mira:
        bien = bytes(datos[pos:pos + 12]) == sello
        print('credito: sello %s (0x%08x, %d bytes, huella 0x%08x)' % ('bien' if bien else 'MAL', ini, tam, h))
        return 0 if bien else 1
    datos[pos:pos + 12] = sello
    open(args[0], 'wb').write(datos)
    print('credito: sellado 0x%08x, %d bytes en %d funciones, huella 0x%08x' % (ini, tam, nf, h))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
