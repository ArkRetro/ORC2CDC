# Fallo del programa de Windows a las ~17 h: "OSError: cannot open resource" (fuentes)

Informe tecnico de la incidencia de la Rev 3.9.7 (paquete OutRun2DC de windows/construye.sh) y de los arreglos de la
rama `win_fuentes` (sobre integra 8a419b0, Rev 3.9.14) y `win_fuentes_mod` (sobre mod-integra, Mod 2.15.14).

## 1. La incidencia

Dos usuarios, en PC distintos con Windows 10 / 11, la ISO SLES_539.98 VER 1.02 PAL: tras unas 17 horas los dos fallan
con

    File "...\programa\python\Lib\site-packages\PIL\ImageFont.py", line 298, in __init__
        self.font = core.getfont(
    OSError: cannot open resource

## 2. Causa raiz (confirmada)

Traceback reconstruido (lo que escribe `trabajo\registro\matricula.txt`; la ventana solo decia `FALLO matricula`):

    $ ...\python.exe -u ...\programa\tools\matricula.py ...\trabajo\datos ...\trabajo\matricula --texto BL-05-TE
    Traceback (most recent call last):
      File "...\programa\tools\matricula.py", line 212, in <module>
        main()
      File "...\programa\tools\matricula.py", line 192, in main
        nb, hechas = trata(b, texto, f)
      File "...\programa\tools\matricula.py", line 162, in trata
        if ya_pintada(np.ascontiguousarray(der), texto): return None, 'ya'
      File "...\programa\tools\matricula.py", line 146, in ya_pintada
        p = pinta(der, texto)
      File "...\programa\tools\matricula.py", line 107, in pinta
        f = ImageFont.truetype(FUENTE, 100)
      File "...\PIL\ImageFont.py", line 880, in truetype
        return freetype(font)
      File "...\PIL\ImageFont.py", line 877, in freetype
        return FreeTypeFont(font, size, index, encoding, layout_engine)
      File "...\PIL\ImageFont.py", line 298, in __init__
        self.font = core.getfont(
    OSError: cannot open resource

- Script: `tools/matricula.py`, `FUENTE = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'`, una ruta que solo
  existe en Linux (paquete fonts-dejavu-core). `pinta()` hace `ImageFont.truetype(FUENTE, 100)` para cada textura
  candidata (ya en la primera: `ya_pintada()` pinta para ver si la matricula ya esta). En Windows la ruta es
  `C:\usr\share\fonts\...`, no existe, y FreeType contesta "cannot open resource".
- Paso: `tools/regenera.py` `entrega()`, paso 5 `matricula` (`post('matricula', ...)`), llamado al final de
  `regenera()`.
- Por que a las ~17 h: `entrega()` va despues de todas las fases largas: los pasos en paralelo (curso, uniones de
  los tres arboles, etapas, coches, musica, peliculas...), el empaquetado (`revq`, `libros`, `pak`, `pakta`,
  `pakren`, `segpak`, `viso`, `repsec`), `revq` / `libros` de los modelos sueltos, `lodgrande` y `remip`; luego los
  pasos 1-4 de la entrega (aligera, cielos, maya, vallas). El primer uso de una fuente es el paso 5.
- Por que no salto en Linux: todas las pruebas y entregas se hicieron en Linux (Ubuntu con fonts-dejavu-core), donde
  el fichero esta. Ninguna prueba de la Rev 3.9.7 ejecuto el paquete en Windows (no hay Windows ni Wine aqui) y el
  paquete no llevaba ninguna fuente; nada comprobaba los recursos antes de empezar.

`tools/sombra_ruta.py` tenia la misma ruta en 2 sitios (`mapa()` y `tira()`) con `except Exception: load_default()`
(un fallback callado que cambiaba la letra sin avisar). Solo se usan con `--mapas` (mapas de revision): la entrega
(paso 8, `sombra_ruta.py D t --jobs N`) no pasa por ahi, asi que no fallaba, pero se ha quitado igual.

## 3. Inventario de fuentes y recursos del sistema

| Donde | Que | Fase | Antes | Ahora |
|---|---|---|---|---|
| tools/matricula.py `pinta()` | DejaVuSans-Bold.ttf de /usr/share/fonts, 100 pt | entrega paso 5 (clasica y Mod) | **falla en Windows** | `fuentes.cargar` (tools/fuentes/) |
| tools/sombra_ruta.py `mapa()`, `tira()` | la misma, W/40 y 16 pt, fallback a load_default | solo `--mapas` (revision) | fallback callado | `fuentes.cargar`, sin fallback |
| tools/sombra_ruta.py `tira()` | `ImageFont.load_default()` (rotulos pequenos) | solo `--mapas` | la de Pillow (va dentro de Pillow) | igual, una vez por llamada |
| tools/matricula.py `main --hoja` | `ImageDraw.text` sin fuente (la de Pillow) | solo `--hoja` | - | igual |
| Mod: tools/menu_allwant.py `_emoji_taxi()` | `C:\Windows\Fonts\seguiemj.ttf` 512 pt (Segoe UI Emoji) | `menu_config()` -> conv_menu.py (lista 2, ALL I WANT), con la ISO | ruta fija de C:; en Linux falla y la PAUSA no se pone (AVISO) | `fuentes.sistema('seguiemj.ttf', OR2_FUENTE_EMOJI)`: Fonts de %WINDIR% en cualquier unidad, las del usuario, WSL; preflight del Mod |
| Mod: tools/menu_allwant.py `escudo(texto=True)` | `C:\Windows\Fonts\arialnb.ttf` | nadie la llama con texto=True | - | `fuentes.sistema('arialnb.ttf')` |
| Mod: tools/conv_crazytaxi.py `_placa_ark_retro()` | Arial Bold / Arial de C: o /mnt/c, fallback callado a load_default | herramienta a mano (datos de Crazy Taxi), no va en la entrega | fallback callado | `fuentes.sistema`, error claro |
| tools/nativo.py `ffmpeg()` | imageio-ffmpeg (paquete) o `ffmpeg` del sistema | conv_video, conv_menu (cuadro de la pelicula), menu_musica | en el paquete, el de imageio-ffmpeg | igual; el preflight lo arranca |
| tools/libros.py | pvrtex: OR2_NATIVO o `$KOS_BASE/utils/pvrtex` | libros VQ | paquete: nativo/pvrtex.exe | igual; el preflight lo comprueba |
| tools/conv_video, conv_viso, lod_grande, lod_veg, reparto_sec | temporales en /dev/shm si existe, si no el del sistema | varias | en Windows, %TEMP% | igual; el preflight prueba la carpeta temporal |
| tools/aligera.py `tabla_decor()` | decor_tabla.h (tools/ en el paquete, demo/ en el repo) | entrega paso 1 | - | `with open`; el preflight lo busca |
| tools/regenera.py `main()` | trabajo en /dev/shm/or2_regenera (solo la linea de ordenes de Linux) | - | - | igual (outrun2dc.py da la carpeta) |

No hay mas `ImageFont.truetype` / `FreeTypeFont` en tools/, windows/, comun/ ni demo/ (la prueba
`test_ninguna_ruta_de_fuentes_del_sistema` lo vigila con tokenize: ninguna cadena con `/usr/share/fonts` o la carpeta
Fonts de Windows, y ningun `truetype(` fuera de tools/fuentes.py). La Segoe UI Emoji y las Arial son de Microsoft y no
se pueden redistribuir: se siguen tomando del Windows del usuario (la tarjeta ALL I WANT sale igual), pero localizadas
bien y comprobadas antes de empezar.

## 4. Arreglos

**Fuentes en el paquete.** `tools/fuentes/DejaVuSans-Bold.ttf` (DejaVu 2.37, copia exacta de fonts-dejavu-core: sha1
`0298a9683ea927e703857d9f0359763ba84db137`, el mismo que /usr/share/fonts de aqui) y `tools/fuentes/LICENSE`
(Bitstream Vera; los cambios de DejaVu son de dominio publico). `windows/construye.sh` copia la carpeta a
`programa/tools/fuentes/`, la cita en LICENCIAS.txt y comprueba que dibuja antes de hacer el zip.

**tools/fuentes.py.** `ruta(nombre)` con pathlib respecto al propio modulo (repo, paquete y WSL; `OR2_FUENTES` para
pruebas); `cargar(nombre, tam)` lee el fichero con `Path.read_bytes()` y lo abre con
`ImageFont.truetype(io.BytesIO(datos), tam)` (ningun descriptor abierto, y la ruta no pasa por FreeType, que en
Windows no entiende rutas fuera de la pagina ANSI); cache `functools.lru_cache(maxsize=32)` por (fichero, tamano) y de
los bytes por fichero; `FuenteNoEncontrada` (subclase de FileNotFoundError) con la ruta exacta, sin fallback;
`sistema(nombre, variable)` para las que no se pueden llevar; `comprueba()` para el preflight (sha1, abre y dibuja).

**Fugas de recursos** (scripts de la entrega y de menu_config / extras):
- `pak_union.lee / escribe / mapa`: `mapa()` cierra el fichero en cuanto crea el mmap (que lleva su propio
  descriptor); en aligera, cielos_bk, vallas y remip, el `fp` del PAK quedaba abierto si un paso fallaba entre el
  `open` y el `fp.close()`, y las lecturas / escrituras eran `open(...).read()` / `.write()` sueltos.
- `Image.open` con `with` en vallas (logo), sombra_ruta (fondos), menu_musica y fsp_musica (el jpg de la tarjeta).
- regenera.py (el proceso que vive 17 h): `lee()` con `with` en vez de `open(...).read()` sueltos; comparaciones de
  SOMBRA / LAMPARAS / MENU con `iguales()` (tamano primero).
- matricula.py: lectura con `with`; la hoja (`--hoja`) se cierra.
- Revisados sin cambios: subprocess (todos con `run` o `Popen` + `wait`), conv_cascadas (mmap dentro de `with`),
  sombra_ruta (ProcessPoolExecutor con `with`), conv_menu y menu_musica (TemporaryDirectory con `with`).
En CPython los `open().read()` sueltos se cierran al soltar la referencia, asi que no eran la causa; lo que si podia
pasar en Windows es un PAK abierto (mmap + fichero) que impide reemplazarlo tras un fallo.

**Rutas con espacios y Unicode.** Todo va con listas de argumentos (sin shell) y rutas absolutas; el preflight prueba
en la carpeta de trabajo y en la temporal un nombre con espacios, `ñ`, `ú`, `€` y kanji, escritura, `os.replace` y
`os.listdir`. En Windows, ademas, que la ruta se pueda escribir en la pagina ANSI (`mbcs`): `musica.exe` y
`pvrtex.exe` (mingw, `main(argc, argv)`) reciben las rutas asi; una carpeta con caracteres fuera de esa pagina se
rechaza antes de empezar con un mensaje claro. El .bat ya entrecomilla `%~dp0` y pasa `%*` tal cual.

**ISO.** `outrun2dc.comprueba_iso` (y el preflight) leen SYSTEM.CNF: `BOOT2` tiene que arrancar `SLES_539.98`; `VER`
distinta de 1.02 o `VMODE` distinto de PAL dan AVISO; los tres valores se escriben en el informe y en
`trabajo/registro/programa.txt` (`ISO: SYSTEM.CNF BOOT2 = cdrom0:\SLES_539.98;1, VER = 1.02, VMODE = PAL`).

**Preflight** (`tools/preflight.py`; `outrun2dc.py ... --solo-preflight`, y en el Mod `outrun_taxi.py`): Python;
numpy, scipy, Pillow con FreeType, imageio-ffmpeg y su ffmpeg (`-version`); las fuentes del paquete; en el Mod con la
ISO, la Segoe UI Emoji (error en Windows, AVISO fuera); `nativo/` (pvs.dll, visible.dll, reflejo.dll, musica.exe,
pvrtex.exe: cabecera MZ y, en Windows, las dll se cargan con ctypes y los exe se lanzan) o, sin paquete, los .c y `cc`;
55 scripts de tools/ (compilan) y decor_tabla.h; 1ST_READ.BIN e IP.BIN; el logo (Pillow lo abre); la ISO; espacio
(4 GB menos lo ya convertido; antes solo AVISO) y la carpeta. Falla en segundos (0,4 a 1,3 s aqui) con la lista de
todo lo que falla.

**Checkpoints** (`tools/marcas.py`). La fase principal de `regenera()` ya salta lo hecho: cada paso mira sus ficheros
en `datos/` (`hay()`), las uniones `trabajo/u0/.hecho` y los paquetes; `revq`, `libros`, `lodgrande` se repiten
(idempotentes, minutos) y `remip` mira si ya esta (`remipado`). Los 9 pasos de `entrega()` y la PAUSA de
`menu_config()` dejan ahora al acabar bien `trabajo/marcas/<grupo>_<n>_<paso>.json` (escrito con temporal +
`os.replace`) con la `version` (sha1 del script, de los modulos comunes, de regenera.py y de sus entradas: el logo, el
texto y la fuente de la matricula, la ISO) y la huella de los datos antes y despues (sha1 del contenido de cada
fichero, con cache por tamano y fecha en `huellas.json`). Al relanzar: si la cadena de marcas acaba en los datos de
ahora, se salta hasta el primer paso que no esta hecho o cuya version ha cambiado; si los datos han cambiado por otro
lado, se repiten todos (son repetibles). Reanudar = volver a ejecutar con la misma ISO y carpeta (LEEME.txt).

**Registro de errores.** `regenera.ejecuta_post` (los pasos de entrega, menu_config y el empaquetado) y los pasos en
paralelo, si fallan, llaman a `registra_fallo`: `trabajo/registro/errores.txt` (y el informe) con fecha, paso, script,
orden, registro y el traceback del subproceso, que ya dice el recurso: matricula.py anade (`add_note`) el coche y la
textura, imprime cada coche antes de tratarlo, y `FuenteNoEncontrada` lleva la ruta exacta. outrun2dc.py y
outrun_taxi.py escriben en programa.txt tambien los errores inesperados con su traceback.

## 5. Pruebas (`python3 tools/pruebas/ejecuta.py -v`)

21 pruebas, todas bien (2 se saltan sin las variables de los datos del juego):

- `test_fuentes`: import de `fuentes` (modulo y carpeta conviven), sha1 igual al de /usr/share/fonts, render desde
  BytesIO identico al de la ruta, cache LRU limitada, sin descriptores (y la carpeta se puede mover con la fuente
  cargada), errores claros (fuente que falta, rota, del sistema), `comprueba()`.
- Estres: 20.000 `fuentes.cargar` + render + resize (tamanos 100, 64, 16 y 32..71): descriptores 4 -> 4 -> 4 (inicio,
  tras 2.000, final); RSS 27.464 kB -> 38.988 kB (calentamiento, en las 2.000 primeras) -> 39.520 kB al final, plano
  desde la 4.000; cache 19.987 aciertos, 13 fallos, 13 entradas de 32.
- `test_windows` (entorno de Windows simulado: `PIL.ImageFont.core.getfont` y `os.path` no ven nada bajo
  /usr/share/fonts): la matricula.py de 8a419b0 falla con `OSError: cannot open resource` (el error de los usuarios);
  la de ahora pinta; sombra_ruta sin la ruta ni el fallback; ninguna ruta de fuentes del sistema en tools/.
- `test_preflight_marcas`: preflight en "prueba ruta ñandú/datos con espacios" bien y sin dejar nada; con fuentes,
  ISO, logo, espacio y 1ST_READ que faltan, falla en menos de 1 s con todas las rutas; nativos que faltan; SYSTEM.CNF
  de la ISO real (`OR2_ISO_PRUEBA`): BOOT2 `cdrom0:\SLES_539.98;1`, VER 1.02, VMODE PAL. Marcas: un paso que falla,
  se relanza y sigue en el, todo hecho no repite nada, otra version de un paso lo repite (y los de detras), datos
  cambiados por fuera repiten todo.
- `test_matricula_datos` (`OR2_MATRI`): matricula.py nueva sobre `vallas/datos` y `vallas/datos_mod` (las carpetas de
  antes de la matricula, solo lectura), salida en una carpeta temporal con espacios y ñ: 30 de 30 COCHE iguales byte a
  byte a `matri/out_dat` y 30 de 30 a `matri/out_mod` (5 s y 3 s). Sobre `d3913/datos` y `d3913/datos_mod` (ya
  pintados): los 31 coches "ya lleva BL-05-TE", nada que escribir.
- De punta a punta (fuera del repo): el paso `matricula` con `ejecuta_post` + marcas en
  `$S/prueba ruta ñandú/datos con espacios/e2e`: sin la fuente, falla y `errores.txt` dice paso, script, coche
  (COCHE00.DAT), textura 12 (128x32, 0xff0100) y la ruta exacta de la fuente; relanzado, sigue en `matricula` (el
  paso anterior no se repite) y los 30 coches salen iguales a la entrega; otra vez, 3 de 3 hechos.
- Paquetes: `outrun2dc.py --solo-preflight` del paquete, con el Python de Linux, la ISO por un enlace
  "mi ISO ñandú (copia).iso" y la carpeta "prueba ruta ñandú/datos con espacios": correcto (ver el informe de entrega).

## 6. Lo que no se ha podido probar aqui

- Windows de verdad: no hay Windows ni Wine (y no se instala), asi que el paquete no se ha ejecutado con su Python
  embebido: ni la carga de las dll con ctypes ni el arranque de los .exe del preflight, ni las rutas en la pagina
  ANSI, ni los dialogos de PowerShell, ni la Segoe UI Emoji real (no esta aqui: la tarjeta ALL I WANT del Mod se ha
  comprobado solo en el codigo, la misma fuente y tamano por BytesIO). El fallo y su arreglo se han reproducido
  simulando que /usr/share/fonts no existe.
- WSL: solo por el codigo (pathlib, /mnt/c/Windows/Fonts en `fuentes.dirs_sistema`).
- Una conversion entera de 17 h con los checkpoints: se ha probado el mecanismo (unitario y con el paso real de la
  matricula), no una entrega() completa de los 9 pasos sobre una copia de los datos (falta de tiempo y disco).

## 7. RetroCars de punta a punta (rama `winfix`, 2026-12-15, sobre mod-integra e6a9e78, Rev 2.15.41)

Pedido: "el programa de Windows debe funcionar perfectamente en Windows". Sin Windows ni Wine: el flujo Python de
`windows/outrun_taxi.py` se ha ejecutado entero en Linux con un paquete montado como lo monta `windows/construye.sh`
(programa/tools, programa/dc con el 1ST_READ.BIN de la HEAD compilado y sellado, sin programa/nativo: las partes en C
compiladas para Linux desde tools/c), en carpetas con espacios y ñ, y se ha revisado el codigo de lo que corre en Windows.

### Ejecuciones (Linux, 4 nucleos, la ISO PAL v1.02)

| Entrada | ISO | Tiempo | GD-ROM libre | Igual que la entrega (datos_mod30 + 1ST_READ de la HEAD) |
| --- | --- | --- | --- | --- |
| GD-ROM de la entrega 2.15.41 (disc.gdi) | si | 772 s | 22 388 KB | 962 de 970 |
| Carpeta del disco de la 2.15.38 (datos_mod25: Ferrari, BK498..508 sueltas, canciones a 44,1 kHz) | si | 817 s | 22 400 KB | 958 de 970 |
| La misma | no | 268 s | 22 400 KB | 965 de 970 |

Las tres imagenes arrancan en Flycast (las dos primeras probadas con `tools/prueba/nav.sh`): titulo con PORT BY
ARKRETRO, ELEGIR COCHE con los cuatro coches de RetroCars y carrera de COAST 2 COAST con el Firebird, sin la pantalla de
copia modificada ni "Out of memory".

Lo que difiere, y por que:
- `COCHE11.DAT` / `COCHE11L.DAT` (solo desde el disco de la 2.15.38): son del usuario (MOD_PROPIOS), y el Ecto-1 de la
  entrega es el de la rama ecto6. `SPFE.DAT` y `RUTASP.DAT` llevan su foto (tools/retrocars_graf.py): con los
  COCHEnn.DAT de la entrega salen iguales byte a byte.
- `NOM5A..E.DAT`, `RC12.DAT`, `RC27.DAT` (con la ISO): `tools/vq.py` corta el k-means por tiempo (`tiempo=4.0` s):
  con la maquina cargada (4 pasos a la vez) o mas lenta da otro libro VQ. Dos ejecuciones seguidas de conv_sp.py
  dan NOM5x distintos. No es de Windows ni de este programa; sin arreglar aqui (cambiaria las salidas de todas las
  conversiones y las marcas de la entrega): seria un tope por trabajo en vez de por reloj.
- `SOMBRA.DAT`: el paso 8 de la entrega (sombra) se repite sobre datos que ya pasaron por el 11 (edificios), que cambia
  su PVS. Repetido otra vez sale igual (determinista con 1 o 4 procesos). Los demas pasos de la entrega, repetidos
  sobre la entrega, no cambian nada.

### Fallos encontrados y arreglados

1. **La entrega se aplicaba dos veces** (todas las ejecuciones con un disco ya convertido): la pasada inicial de
   `libros.py --datos` reducia los libros VQ de las fachadas de PALM nitidas, `aligera.ya_hecho` dejaba de verlas y
   `aligera.py` volvia a quitar un 15 % de la decoracion: 70 ficheros distintos de la entrega (SEGS.PAK -44 KB),
   y otra vez en cada pasada. Ahora esa pasada no toca etapas ni uniones si el disco ya lleva la entrega.
2. **Disco de antes de la 2.15.39 con la ISO: sin GD-ROM** ("datos incompletos"): las uniones BK498..508 sueltas se
   metian en UNIONES.PAK despues de tools/regenera.py, cuya comprobacion pide descriptores. Ahora tambien antes.
3. **Disco de la 2.15.31 a la 2.15.39: ELEGIR COCHE con los Ferrari ya fuera del disco** (MENU / COCHES.DAT de 15
   coches en MOD_PROPIOS y los COCHE Ferrari en MOD_SIN). Ahora `tools/retrocars.py` rehace los siete ficheros de la
   tabla (iguales a los de la entrega con los mismos COCHEnn.DAT). `retrocars.graficos` buscaba las fotos solo en la
   salida (FileNotFoundError con la salida aparte). Disco sin COCHE10/11/12: error claro al empezar.
4. **Preflight**: no comprobaba edificios.py (paso 11), retrocars*.py ni lo que importan (23 scripts); ahora si, y una
   prueba compara su lista con el cierre de imports. Tambien en la clasica (rama `winfix_cl`, 14 scripts).
5. **Rutas largas**: carpeta de salida o TEMP con rutas que pasarian de 260 caracteres: MAL en el preflight (los .exe de
   mingw no las abren). Tambien en la clasica.
6. Consola: salida con `errors='replace'` y subprocesos de Python en UTF-8 (con la salida redirigida, una ruta fuera
   de la pagina ANSI daba UnicodeEncodeError); `PermissionError` (un fichero abierto por Flycast, el explorador o el
   antivirus) con un mensaje en vez del traceback; la comprobacion de "misma carpeta" sin distinguir mayusculas;
   musica_frec sin traceback si falla.

Pruebas nuevas: `tools/pruebas/test_preflight_windows.py` (las dos ramas: cierre de imports del preflight,
dependencias del paquete, nada de shell=True, /dev/null, 'python3', 'ffmpeg' o 'cc' a pelo, multiprocessing con su
guarda, rutas largas) y `tools/pruebas/test_windows_taxi.py` (tabla de coches, disco sin los coches de RetroCars,
libros antes de la entrega, uniones sueltas antes de regenera.py, consola).

### Revisado sin encontrar problema

`os.replace` siempre dentro de la carpeta de trabajo (los temporales del sistema solo se leen o se copian); los mmap
de los PAK se cierran antes de reescribirlos (aligera, cielos_bk, remip, vallas, edificios); subprocesos con
`sys.executable`, `nativo.ffmpeg()` y `nativo.programa()` (con `.exe` en Windows); multiprocessing (sombra_ruta,
conv_video) con su guarda; `jobs` = min(CPUs, RAM / 1,5 GB, 16); dependencias: solo la biblioteca estandar, numpy,
scipy, Pillow e imageio-ffmpeg; `windows/construye.sh` copia todos los tools/*.py, tools/ps2, las fuentes y los cuatro
.c, compila musica.exe con el modo `adp` (es el mismo musica.c) y el 1ST_READ.BIN con `make` (que sella el credito).

### Lo que sigue sin verificar (hace falta un Windows de verdad)

- El Python embebido con su `._pth`, la carga de las dll (pvs, visible, reflejo) y los .exe de mingw (musica.exe en
  modo `adp`, pvrtex.exe) con rutas en la pagina ANSI; los dialogos de PowerShell; la Segoe UI Emoji real (aqui
  falta: el paso de la PAUSA de CONFIGURACION falla y se queda la del disco, que ya la lleva).
- El ffmpeg de imageio-ffmpeg (7.x) frente al del sistema (6.1) en el remuestreo de las canciones: aqui salen iguales
  que en la entrega; en Windows podrian no ser iguales byte a byte.
- La PVS con pvs.dll (sin -march, sin FMA) frente a la de Linux (-march=native): aqui no se recalcula (las etapas y
  uniones salen de tu disco), pero un disco que necesite rehacer etapas daria otros bytes.
- Bloqueos de ficheros de Windows en vivo (antivirus, indexador) y el rendimiento con menos memoria.
