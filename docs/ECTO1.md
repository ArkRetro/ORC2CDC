# Ecto-1 (Cadillac Miller-Meteor de 1959, Cazafantasmas, 1984) en la ficha 11 del Mod

DESVIACION pedida por el usuario (OutRun RetroCars): añadir el Ecto-1 sustituyendo a un Ferrari, como el Pontiac
Firebird (ficha 12) y el DeLorean (ficha 10). Solo el Mod; la Clásica no cambia. Todo va guiado por datos:
COCHE11.DAT / COCHE11L.DAT (bloque KIT1), MENU.DAT, SALON.DAT y PARAM.DAT. **Sin código nuevo** en demo/ ni en comun/
(el .text no cambia). Visto SOLO en Flycast (no emula el coste de relleno de la PVR); en consola real, nada.

El modelo de partida es un kit de impresión del usuario (191 STL binarios ya montados, 392.000 triángulos, con su PDF;
licencia según el PDF: Creative Commons, dominio público), las fotos de referencia y el logotipo del emblema son
material del usuario: **no van al repositorio** ni a los datos como textura (las fotos solo se han mirado). De ellos
solo sale lo que escriben las herramientas.

## Qué ficha se quita

La **ficha 11**, el 512 BB (modelo 3 de COCHES.DAT, sitio 10 del carrusel). El Ecto-1 hereda su clase, sus
prestaciones, su física, el sonido del motor, el tacómetro y la caja de choque. Sin mecánicas especiales: ni salto, ni
vuelo, ni acelerón (KIT1 sin las banderas 16, 32 ni 64). Como el 512 BB, con una licencia nueva hay que comprarlo en el
Salón. La ficha es un parámetro (`--ficha`, `--modelo`, `--viejo`): ver "Otra ficha". Taxi (7), DeLorean (10) y
Firebird (12) no se tocan.

## Regenerar (repetible byte a byte)

Desde la raíz, con Python aislado (`-I`). `<stl>` es la carpeta de los 191 STL, `<antes>` la carpeta de datos del Mod
2.15.31 (la de antes del Ecto-1: de ella salen el donante y el reflejo) y `<salida>` una carpeta nueva.

    python3 -I tools/conv_ecto1.py <stl> <antes>/COCHE11.DAT <salida> --ferrari <antes>/COCHE05.DAT --emblema-png <logo.png>
    python3 -I tools/menu_coche.py <antes>/MENU.DAT <salida> --ficha 11 --nombre "ECTO-1" --color-fijo
    python3 -I tools/salon_coche.py <antes>/SALON.DAT <salida> --viejo "512 BB" --nombre "ECTO-1" --menu <salida>/MENU.DAT --sin-colores
    python3 -I tools/ecto1_camara.py <antes>/PARAM.DAT <salida>/PARAM.DAT --modelo 3
    ECTO1_DAT=<salida>/COCHE11.DAT python3 -I -m unittest discover -s tools/pruebas -p "test_ecto1.py"

Los cinco ficheros de `<salida>` (COCHE11.DAT, COCHE11L.DAT, MENU.DAT, SALON.DAT, PARAM.DAT) sustituyen a los del Mod.
`--ferrari` es el COCHE05.DAT (F430) de los datos del usuario: de él solo se lee el mapa de reflejo de la pintura.
`--emblema-png` es el logotipo del usuario (su "piña fantasma"); sin él va el emblema genérico (aro rojo con barra;
`--emblema aro|ninguno`). `--matricula` (por defecto BLOSTE-1). El conversor tarda unos 2 minutos.
Diagnóstico sin emulador: `tools/visor_coche_ord7.py`, `tools/ecto1_huecos.py <dat>` y `--cabina <dat>`.

## Qué se hace con el kit (tools/ecto1_piezas.py, tools/conv_ecto1.py)

- **Ejes y escala**: el kit trae x ancho (derecha en +x), y largo (morro en +y), z alto; al juego (x, y arriba, z atrás)
  por un giro, sin espejo. Escala 0,0131 m por unidad: el ancho de las aletas delanteras (154,8) a los 2,03 m del
  Cadillac de 1959. Salen 6,29 m de largo, batalla 3,82 m, ruedas de 0,66 m, techo a 1,50 m y lo más alto del equipo a
  2,62 m. El punto medio entre ejes va en z 0,184, como el del 512 BB. **No se deforma** el kit: su carrocería es más
  baja que la del coche de las fotos (ver "Lo que no casa").
- **Por piezas**: cada STL es un sólido cerrado con las normales hacia fuera (se comprueba el volumen con signo). Tabla
  de piezas con su material y su peso en el presupuesto. Lo simétrico (carrocería, rojo de las aletas, cromados, lentes)
  se toma de la mitad izquierda del kit (la que está completa: en la derecha faltan la aleta roja, los marcos de las
  ventanillas, el faldón y las molduras), las piezas de lado a lado se cortan por el plano de simetría, y todo se
  refleja.
- **La puerta derecha, cerrada**: la puerta central derecha del kit (`middoorright`) viene 114,2 unidades por debajo de
  su hueco (misma x, misma y), y su piel exterior ocupa lo mismo que el espejo de la izquierda (x 9910,5-9933,8, z
  138-228 una vez subida). El costado derecho que se entrega es el espejo del izquierdo: sin hueco por construcción.
- **Fuera de sitio, descartadas**: nameplate*, logo, dash1, dash3, hinge, untitled, hdlx2, sadasd (otras coordenadas o
  tumbadas), las repetidas (frontdoor, topfrontv1, ecto1, leftcable2), el motor de bajo el capó (underhood*), el
  relieve del logotipo de la puerta (sign) y hoodsidetrim (una moldura fina que al reducir quedaba flotando).
- **Solo lo que se ve**: de cada pieza quedan los triángulos que ganan algún píxel desde 8 o más de las 245 cámaras
  del juego (tools/c/visible.c; cristales y ruedas tapan). Con "desde alguna" se colaba la piel de dentro de las
  piezas por las rendijas (el techo salía con la mitad de las normales hacia abajo y la pintura, arrugada).
- **Reducción por pieza** (nunca el coche entero de golpe): colapso de aristas con los bordes sujetos
  (stl_malla.simplifica) hasta su parte del presupuesto (peso x raíz de triángulos vistos x área ^ 0,3). **Normales**
  partidas por aristas de 45 grados y transferidas del kit sin reducir: media por área de las del original a menos de
  7 cm (pintura) o 3 cm (lo demás) y a menos de 45 grados. Ningún vértice se ajusta a nubes de puntos.
- **Material**: pintura CEX2 de tipo 2, ranura 0, blanco 0xF4F4F0 fijo en los dos juegos de colores, con el mapa de
  reflejo del F430 tal cual, CARRO_BRILLO 0,75 y f0 0,6 (los de los Ferrari). Luz horneada (tools/delorean_luz.py, con
  la caja del habitáculo de este coche): en la pintura la luz queda de 162 a 240 (mediana 197) y el especular blanco
  salvo en huecos (5 % por debajo de 56). Rojo de las aletas y cromo: tipo 2 sin ranura con su color fijo (0xC8101C y
  0x3A3C40, casi todo reflejo). Cristales translúcidos con reflejo (alfa 86, tinte 0x262626), en la superficie media de
  cada marco; la luna, por secciones medidas en el kit (envolvente de 1959). Texturas de detalle solo en lo que no es
  pintura: rueda, rejilla de joyas, faro, matrícula, emblema, cuadro.

## Lo que se hace aquí (tools/ecto1_extras.py, tools/ecto1_cabina.py)

- **Ruedas**: el kit trae una sola; se hace de revolución (14 lados en el normal, 10 y 8 en el ligero) y va en los
  cuatro ejes con pivotes ANI1 propios (giro, dirección, suspensión). Banda blanca ancha y tapacubos cromado dibujados
  (64 x 64 VQ). Pasos de rueda cerrados con forro negro; bajos cerrados.
- **Escalera** en el lado **derecho**, tras la puerta central, del estribo a la baca, negra (fotos). El kit la trae en
  el izquierdo y separada del costado; aquí va pegada a la chapa. **Mangueras**: dos azules por el costado izquierdo y
  una gris junto a la escalera, pegadas (el kit las trae colgando en arco).
- **Equipo del techo** del kit, reducido por pieza: baca negra, plataforma, depósito largo verde claro a la derecha,
  depósito amarillo a la izquierda, tubo rojo, antena blanca en su mástil, sirenas, cajas.
- **Luces por grupos** (como los Ferrari): cuatro faros con lente y su luz de noche (G_FARO), lentes rojas de las balas
  de las aletas y del paragolpes con posición (G_NOCHE) y freno (G_FRENO), intermitentes ámbar del paragolpes
  (encendidos de noche, grupo 8; el juego no tiene intermitentes).
- **Luces del techo animadas con KIT1, sin código nuevo**: usan los canales del "escáner" del Firebird (una lámpara que
  va y viene por `kit_col` columnas en `kit_periodo` s). Con 4 columnas y 0,72 s, el canal 0 y el 3 se encienden
  alternos: mitad izquierda y derecha de la barra azul de delante, al revés en la de detrás, y los focos azules de sus
  extremos y de las aletas delanteras. Las dos rojas giratorias van con los canales 1 y 2 (alternan entre los
  destellos azules). Lente opaca que cambia de color y halo aditivo. En pausa se paran (kit_paso, Rev 2.15.31).
- **Emblema** en las dos puertas delanteras y, más grande, en el portón: el PNG del usuario preparado al convertir
  (fuera el fondo blanco de alrededor, por relleno desde los bordes; recorte; 128 x 128 con alfa, 32 KB). Se lee al
  derecho en los dos lados. Ningún logotipo de la película va en el repositorio ni lo dibuja el código.
- **Matrícula** BLOSTE-1, naranja con letras oscuras, delante y detrás (128 x 32).
- **Interior visto desde fuera** (pieza 0): banqueta, salpicadero, volante, suelo, forro oscuro y el equipo de la zona
  de carga (las cajas y mesas del kit, como cajas). Ocupantes del 512 BB llevados a la banqueta (cola KT2).
- **Cabina de la vista interior** (pieza 13 y volante móvil en la pieza 1; solo en el modelo de carrera): salpicadero
  con su cuadro, columna y volante, montantes, cabecero, forro del techo, puertas cerradas hasta las ventanillas,
  cristales, suelo y el capó que se ve por la luna.
- **Cámaras** (PARAM.DAT, solo el modelo 3): ojo de la vista interior en -0,385 / 1,17 / -0,20 y cámaras de
  persecución 2,3 m más atrás y 0,85 más altas, mirando 0,45 más arriba (con las del 512 BB, a 5,5-6,4 m del centro,
  el coche de 6,3 m con el equipo a 2,3 m llenaba la pantalla).
- Sombras (SVL1), fantasma de la contrarreloj (GHO1) y alto del coche en la cola KT2, como en los otros dos.

## Cero huecos

`tools/ecto1_huecos.py` (las 32 vistas de tools/delorean_huecos.py): 0 en el normal y en el ligero. Cómo:
casco interior oscuro por estaciones (3 cm por dentro de la envolvente, del estribo al alféizar; es el forro que se ve
por los cristales), costillas en las juntas de las puertas, alma bajo la baca y dentro del equipo, bandejas tras los
paragolpes, escalera y mangueras pegadas con su alma, y, para las rendijas de pocos centímetros que quedan entre
piezas reducidas por separado, **parches**: el conversor busca los huecos y pone un cuadrilátero oscuro 3 cm por detrás
de la superficie que los rodea, hasta que no queda ninguno (unos 20-27 por modelo).

La prueba de este coche no cuenta los triángulos sin área de las uniones de tiras (conv_delorean.junta_tiras): la
consola no los dibuja, y su contorno tapaba huecos de verdad y encerraba trozos de fondo que no lo eran. La del
DeLorean no se ha tocado.

Cabina: `ecto1_huecos.py --cabina`: desde el ojo, 15.552 rayos (fov de 70 grados, giros de +-10): 0 salen sin
atravesar un cristal.

## Medidas

| | bytes | mallas | vértices | texturas | bloque fijo |
|---|---:|---:|---:|---:|---:|
| Ecto-1 normal (COCHE11.DAT) | 412832 | 1095 | 10379 | 73600 (8) | 380748 (75 %) |
| Ecto-1 ligero (COCHE11L.DAT) | 354976 | 995 | 7941 | 81792 (9) | 304948 (60 %) |
| 512 BB de antes, normal / ligero | 552960 / 466624 | 1610 / 1660 | 11634 / 8283 | 184576 / 179712 | |
| límites | | 1100 / 1000 | 10500 / 8000 | 102400 | 507904 |

Flycast, binario de entrega por el menú real (licencia nueva, truco ENTIRETY, Salón, selección, OUTRUN con el Ecto-1
de PALM a ALPI): RAM libre al arrancar **468K** (la de la 2.15.31: el código no cambia), "VOZ: VOCES.DAT, 35 muestras",
ningún "Out of memory"; **763K** libres al empezar la carrera y **730K como poco** (un instante, en la lectura de la
unión BK00). Ese mínimo queda por debajo de los 750K que se piden: el bloque del coche de carrera ocupa 305 KB (el
DeLorean, 278 KB; el 512 BB al que sustituye, 320 KB), casi todo por la pintura con reflejo (4404 vértices de entorno a
11 bytes entre el fichero y las tablas de luz). Binarios de prueba (PRUEBA_AUTO): 486K al arrancar, 792K en carrera,
758K como poco en PALM y 767K en LASV.

**Selección y Salón a escala**: el modelo normal (el del menú) va a 0,76 (`--escala-menu`): esas pantallas están
encuadradas para un coche de 4,5 m y el Ecto-1, de 6,3 m, se salía del cuadro y tapaba los rótulos. El de carrera va a
tamaño real.

**Blanco a la sombra**: con el sol detrás, visto de frente, la pintura sale gris medio (capó 129 de 255 en PALM; el
F430 rojo en la misma toma, 147 / 116 / 112): es la luz del juego (pintura x luz de la etapa x 0,75 más el reflejo),
no las normales (comprobadas: techo -0,79 y capó -0,69 en y, como las del F430). Con `brillo` 1,0 en KIT1 (como el
Firebird) subiría el reflejo un tercio; se deja en 0,75 / 0,6, lo pedido.

Las tiras salen cortas (unos 2 vértices por triángulo): la malla reducida, partida por aristas vivas, da grupos
lisos pequeños.

## Ronda 2 (Rev 2.15.32): capó, caza, traje, sonido, canción

Lo de arriba describe la ronda 1; esto es lo que cambia. **Ahora sí hay código** (comun/ecto.c y .h nuevos, y cambios
en demo/main.c, comun/turbo_taxi.c, comun/musica.c/.h y comun/menu.c): .text 876764 -> 883168 B (+6404).

Regenerar (además de lo de arriba; `<m17>` es la carpeta con el Ecto-1 de la ronda 1):

    python3 -I tools/conv_ecto1.py <stl> <antes>/COCHE11.DAT <salida> --ferrari <antes>/COCHE05.DAT --emblema-png <logo.png>
    python3 -I tools/ecto1_caja.py <antes>/TRAFC.DAT <salida>/TRAFC.DAT --modelo 3
    python3 -I tools/ecto1_sonido.py <rayo.mp4> <salida> --sirena <sirena.m4a>
    python3 -I tools/menu_tema.py <m17>/MENU.DAT <salida> --sitio 16 --cancion <tema.m4a> --caratula <logo.png>

- **Capó** ("parece abollado"): las piezas de pintura se reducían y calculaban sus normales por separado; en las
  juntas (capó y aletas) los vértices casi iguales llevaban normales distintas. Ahora se sueldan (posición y normal
  compartidas a menos de 12 mm y 45 grados), cada normal se promedia con sus vecinas (4 vueltas) y lo que mira arriba
  en el capó lleva la normal de una superficie lisa ajustada (cuadrática). Con el reflejo a rayas (cebra) el capó sale
  en bandas continuas; los dos nervios del capó no quedan como arista (se pierden al reducir).
- **Blanco a la sombra**: brillo del reflejo 1,0 en KIT1 (`--brillo`; antes 0,75). Visto de frente con el sol detrás
  sale blanco, no gris medio.
- **Caja de choque** propia (TRAFC.DAT, bloque CJM1, modelo 3): 2,06 x 1,50 x 5,80 m, simétrica a lo largo (el
  registro no dice qué extremo es el morro): el morro queda dentro y la zaga sobresale 0,7 m (antes 0,4 y 1,5).
  No se ha medido su efecto en adelantamientos ni muros.
- **La caza** (bandera 128 de KIT1, `--sin-caza` la quita; ley en comun/ecto.c, probada en el anfitrión):
  - con el claxon (X) elige el coche de tráfico más cercano por delante, a menos de 60 m y dentro de 25 grados (ni
    coches de carreras, ni de misión, ni golpeados o cerrándose). Sin objetivo no pasa nada;
  - la puerta delantera derecha (pieza 2 de ANI1, con su cristal, su moldura y su emblema) se abre 60 grados en
    0,25 s; asoma el lanzador (pieza 3, 3 cajas);
  - 1 s de rayo: cuatro cintas aditivas de cara a la cámara que ondulan (resplandor violeta, núcleo blanco rosado, un
    hilo rojo anaranjado y uno azul) y un destello en la punta; sin textura (color por vértice), 76 vértices;
  - el objetivo parpadea como los coches que se cierran tras un choque (+B62) y va hasta 5,5 m por delante del
    jugador; al llegar, su plaza queda libre (ni choque ni adelantamiento: no puntúa);
  - premio: el acelerón del taxi (turbo_taxi_dispara: el mismo empuje sin el gesto de freno y gas; con el Ecto-1 el
    freno no lo arma) y 10 s con las barras azules, las rojas y la sirena de arriba (canal 5 de KIT1) a pleno, durante
    los que no se puede volver a cazar. Fuera del premio las luces del techo van apagadas de día y sin destello;
  - en pausa todo quieto (el paso no corre) y los bucles de sonido callados.
- **Traje de la copiloto**: la acompañante lleva casi toda su ropa y su piel en una textura (128 x 128 en VQ); al
  cargar la pareja con el Ecto-1 se retiñe su libro de colores en la RAM antes de subirla: lo que no es de tono cálido
  (piel, pelo, labios) pasa a un mono beige con su sombreado. Sin RAM ni texturas nuevas. Es una heurística de color:
  ropa de tonos cálidos (rojo, naranja, rosa) se queda como está. Solo en carrera y meta (en la selección el juego no
  dibuja a los ocupantes). Sin mochila ni parche.
- **Sonido** (ECSFX.DAT, 57 KB, al AICA la primera carrera con el Ecto-1; nada al arrancar): 0 arranque del rayo
  (2,45-3,45 s del vídeo), 1 zumbido en bucle (12,0-13,5 s), 2 corte (22,0-23,6 s) y 3 la sirena del premio en bucle
  (6,0-9,0 s de su audio, con un paso alto de 600 Hz: es una escena con motor y ambiente debajo, sin tramo limpio).
  La sirena se corta al acabar el premio, sin fundido.
- **Canción**: tarjeta 17 de la lista 2, "GHOSTBUSTERS (REMIX)" (tema 32, MUS76.ADP y avance MUS77.ADP, marca 'TM17'
  en el cuarto campo de MUSICA2), con el logotipo del usuario de carátula (`--caratula`).
- **RAM**: los vértices del coche no cuentan (va en su bloque fijo de 507904 B): se probó a quitar 580 y la RAM libre
  no cambió; se han vuelto a poner. Lo que baja la RAM es el código nuevo: ver el informe de la entrega.

Medido en la ronda 2 (Flycast, binario de entrega por el menú real, PALM a ALPI): RAM libre al arrancar **458K**
(468K en la ronda 1: el código nuevo cruza un paso de la RAM), "VOZ: VOCES.DAT, 35 muestras", ningún "Out of memory",
"lista 2 de la musica con 17 temas", "ECSFX: bien (56896 bytes)" al empezar la carrera; **755K** al empezar la carrera
y **722K** como poco (un instante, en la lectura de la unión). Normal 10423 vértices / 1095 mallas / 73600 B de
texturas; ligero 7834 / 995 / 81792 B; huecos 0 / 0; cabina 0 rayos. La caza se ha visto con binarios de prueba
(-DPRUEBA_ECTO=2: el claxon solo cada 2 s) de día, de noche, de frente y en la vista 1; con el binario de entrega y
teclas no llegó a cazar (no hubo objetivo a tiro en esa pasada) y la tarjeta de la canción no se llegó a ver en el
selector ni a oír (solo el recuento de 17 temas y la maqueta de la herramienta).

**El disco**: track03 mide 522.712 sectores; con la constante de tools/gdi.py (FIN_GD: 504.118 sectores desde el LBA
45000) son 18.594 de más (36 MB). Ya pasaba antes de esta ronda (los datos del Mod 2.15.31 suman 518.274 sectores):
gdi.py no avisa, solo deja de poner el relleno. La canción añade 4.222 sectores (8,6 MB) y ECSFX.DAT 28.

## Ronda 3 (Rev 2.15.33): selector de música y luces

**Selector de música (lista 2 sin tarjetas y menú congelado con el Ecto-1).** Causa medida sobre MENU.DAT (python3 -I,
bloques de pvr_mem = tam + 4 redondeado a 32): COMUN + MUSICA + MUSICA2 pedían 1.866.560 B (1822,8K) frente a 1824K
libres en el menú sin el coche 3D: 1216 B de margen. Solo cabía con la VRAM sin trocear (con el Ferrari, por suerte;
al salir de ELEGIR COCHE con el Ecto-1 no). La cabecera de MUSICA2 (pan[].vram) decía 1152K para 1314K reales (162K
cortos ya en el original), y hudd_sube leía 1,3 MB del GD antes de ver que la VRAM no cabía, en cada intento.
Arreglo:
- tools/menu_tema.py: los textos de cada tarjeta 15-17 en un atlas 512x64 **VQ** (rótulo, etiqueta y tira; como el
  atlas 0x102 de los textos del original, 10 KB) y los del visor en una tira 512x16 ARGB4444 sin comprimir (16 KB; la
  VQ emborrona la fuente de 15 px). Antes un atlas de 64 KB por tarjeta. La lista 2 pasa a 1.749.920 B (1708,9K):
  **115K de margen**. La cabecera de MUSICA2 es ahora la suma real (`vram_real`).
- comun/hud.c (hudd_sube): reserva toda la VRAM antes de leer; si falla, suelta lo reservado sin leer nada.
- comun/menu.c (asegura): con liberaciones pendientes no sube las pantallas menores en los huecos; aviso
  MUSICA_VRAM_MAX = 1824K - 64K.
- tools/pruebas/test_menu_vram.py (OR2_MENU=<MENU.DAT>): cabecera real, cada lista <= 1760K en bloques, tarjetas =
  cuadros del carrusel y tramos TEMAk. Con el MENU.DAT de la 2.15.32 falla (cabecera y 1822,8K); con el nuevo pasa.

Regenerar MENU.DAT (desde el de la 2.15.32; sin --cancion: MUS72-77.ADP no cambian):

    python3 -I tools/menu_tema.py <m18>/MENU.DAT <a> --sitio 16 --quita
    python3 -I tools/menu_tema.py <a>/MENU.DAT <b> --sitio 15 --quita
    python3 -I tools/menu_tema.py <b>/MENU.DAT <c> --sitio 14 --quita
    python3 -I tools/menu_tema.py <c>/MENU.DAT <d> --sitio 14
    python3 -I tools/menu_tema.py <d>/MENU.DAT <e> --sitio 15
    python3 -I tools/menu_tema.py <e>/MENU.DAT <salida> --sitio 16 --caratula <logo.png>

**Luces** (solo tools/ecto1_extras.py, sin código): todas aditivas con la textura radial (`textura_halo`).
- Pilotos: la luz de posición y la de freno van DENTRO de cada lente con su forma (`_forma`: superelipse con la
  silueta de la lente vista desde atrás, la bala topfront1 15 x 7,1 y el piloto tailightbot1 14,9 x 16,7 del kit;
  el borde de la lente cae en el radio 0,5 de la textura). Encima, el resplandor del freno: disco radial centrado de
  1,6 veces la lente. Fuera el plano lateral de las balas (0,3 m que iluminaba la aleta).
- Barras: la lente lleva una banda más encendida en medio (ganancias KIT1 110 / 255 / 215) y ya no tiene halo (se salía
  1,5 veces el alto por arriba y por abajo).
- Focos redondos, rojas giratorias y sirena (`_tambor`): halo radial de 1,45 veces el radio, uno vertical de cara atrás y
  otro horizontal sobre la tapa (antes dos verticales en cruz de 2,4 veces el radio).
- Faros: halo 1,4 veces la lente (antes 1,9); el ámbar del paragolpes, luz con la forma de su lente.

Medidas: normal 10343 vértices / 1095 mallas / 75520 B de texturas; ligero 7892 / 995 / 83712 B; huecos 0 / 0;
cabina 0 rayos. Solo Flycast: binario de entrega por el menú real con el Ecto-1, RAM libre al arrancar 457K, "VOZ:
VOCES.DAT, 35 muestras", 0 "Out of memory", 0 "out of PVR memory", "pantalla 5 lista tras 3 cuadros", las tres
listas y las 17 tarjetas (suena el avance MUS77 de la 17); de noche (binarios de prueba PRUEBA_NODO=11, PRUEBA_FRENO,
PRUEBA_ECTO=2 y PRUEBA_FRENTE=4.4) los pilotos encendidos dentro de sus lentes, el freno, las barras en el premio y
los faros; en carrera 726K libres como poco. No visto: la canción entera elegida (MUS76) en carrera, el Ferrari y
el DeLorean en el selector con este MENU.DAT, vuelta de una carrera al selector, Salón y pausa con esta revisión, la
sirena encendida de cerca, la consola real.

### Ronda 3: chasis integrado (GUIA_RENDER 1 y 2)

Las piezas de pintura del kit se siguen reduciendo por separado, pero ya no se tratan como islas:

- **Cosido de bordes** (`conv_ecto1.cose`): los vértices de borde de cada pieza de pintura o del rojo a menos de 3 cm
  de un borde de otra pieza van a ese borde (los pares mutuos, al punto medio; los sueltos, a su proyección). Los del
  plano de simetría siguen en x = 0. Las rendijas que quedan se tapan como antes (casco, costillas, parches).
- **Normales independientes de la topología** (`conv_ecto1.normales_continuas`): referencia = TODAS las caras de pintura
  y del rojo del kit sin reducir, las dos mitades (muestras de 1 cm, KD-tree). La normal de cada vértice es la media
  por área de la referencia a menos de 3,5 cm, contando solo lo que está a menos de 40° de la normal de sus caras de
  salida (las aristas de verdad se conservan). Después, dos vueltas de reparto por la malla de salida y por los vértices
  del mismo sitio (con triángulos de 20-40 cm, la muestra de 3,5 cm recoge detalle del kit que la malla no sigue). El
  capó (`CAPO_LISO`), con la superficie lisa ajustada de la ronda 3; en la junta se promedia con la aleta.
- **Cromados**: el mismo material de siempre (tipo 2, gris 0xff6c7076, especular 0xfff0f0f0) y la misma técnica, con su
  malla del kit más la chapa de debajo: las molduras pequeñas reflejan como el panel que pisan.
- **Luz horneada**: tras `delorean_luz.hornea`, los vértices de chapa del mismo sitio llevan la misma luz y el mismo
  especular (`iguala_luz`).
- **Pliegues**: la pintura se reduce con `giro` 0,5 (antes 0,2, hasta 78°). Con 0,75 el capó salía roto.
- **Techo**: `ecto1_piezas.ASIENTA` baja tub1a 7,4 cm (sobre tub1) y tub7b y tub7c 2,0 cm: es el hueco mínimo medido
  en el kit, así apoyan sin atravesar. tub1a ya no lleva zócalo.
- **Presupuesto**: las cajas oscuras de `_caja` (almas y zócalos) van en una tira de anillo de 10 vértices.

Medidas (ligero; normal entre paréntesis): 7905 vértices / 995 mallas (10234 / 1095); huecos 0 / 0; cabina 0 rayos.
Ángulo medio entre normales de piezas de pintura distintas a menos de 4 cm, sin aristas de diseño (las que en el kit
se separan más de 20°): 6,0° → 4,9° (4,5° → 7,0°: el normal sube porque antes lo alisaba un campo de 10 cm con 8
vueltas). Sin quitar aristas de diseño, p90 entre piezas de 25,9° a 17,2° en el ligero. Pliegues del ligero (área con
la cara a más de 25° de sus vértices): aletas 12,7 % → 7,9 %, puertas 25,3 % → 13,9 %, zaga 15,4 % → 8,0 %, capó
9,9 % → 8,0 %, techo 2,9 % → 6,2 %. Solo Flycast: binario de entrega por el menú real con el Ecto-1, 457K libres al
arrancar, "VOZ: VOCES.DAT, 35 muestras", 0 "Out of memory", 721K como poco en carrera. Cebra y capturas en el informe.
No visto: de noche con esta revisión del chasis, Salón, consola real.

### Ronda 3: la caza, terminada y vista en Flycast

Orden (comun/ecto.c, sin cambios de ley respecto a d6dc6ed): X → la puerta se abre (0,25 s) → el asiento del copiloto
sale 0,70 m con la copiloto y el lanzador (0,30 s) → rayo y arrastre (1 s) → el asiento entra (0,30 s) → la puerta se
cierra (0,25 s) → solo entonces el acelerón, 10 s de luces a pleno y la sirena (fundido en el último segundo). Si el
objetivo se pierde a mitad, el asiento vuelve, la puerta se cierra y no hay premio. Pruebas del anfitrión
(tools/pruebas/test_ecto1.py, clase `Caza`): orden, acelerón al cerrar, aborto sin premio, 10 s de enfriamiento, pausa.

Cambios de esta vuelta (demo/main.c, comun/ecto.h):

- **Por qué no cazaba con el binario de entrega**: el objetivo se buscaba en línea recta desde el morro (cono de 25°,
  60 m). En las curvas de PALM el coche de delante por la carretera quedaba fuera del cono (medido en Flycast: a 70 m
  por la ruta y 61 m de lado en línea recta), y el tráfico de PALM rara vez se deja alcanzar a menos de 60 m. Ahora se
  busca en el marco de la carretera (s por la ruta, x de lado) y el alcance es de 90 m. Con X sin objetivo, la consola
  dice por qué (el más cercano por delante, a cuántos metros por la ruta y de lado, y si vale).
- El arrastre parte de donde está el objetivo al salir el rayo (antes, del sitio de cuando se pulsó X: saltaba atrás
  0,55 s de camino), y si en la puerta o el asiento el objetivo queda detrás o a más de 115 m, se pierde sin premio.
- El cazado llega a 8,5 m por delante (`ECTO_LLEGA`; con 5,5 m se metía en el capó del Ecto-1).
- El rayo: cuatro cintas de 13 puntos (resplandor violeta 14 cm, núcleo blanco violeta 4,5 cm, hilo rojo quebrado e
  hilo azul ondulado de 3 cm; de cerca, como mucho el 1,5 % de la distancia al ojo) y el destello del origen. Las
  cintas se cortan en el plano cercano (antes un vértice detrás de la cámara estiraba la cinta). 108 vértices, solo en
  la fase del rayo.
- `-DPRUEBA_VOLANTE` (solo pruebas): el piloto lleva el volante; gas, freno y X son del mando.

Medidas (solo Flycast). Binario de entrega por el menú real (licencia nueva, truco, OUTRUN, Ecto-1, automático), X
pulsado de verdad cada 0,7 s con el gas a fondo y sin volante: 4 cazas completas en 85 s (a 78, 45, 52 y 67 m), cada
una con "puerta cerrada, acelerón" (de 231 a 398 km/h en 3 s tras la segunda); 457K libres al arrancar con "VOZ:
VOCES.DAT, 35 muestras", 754K en carrera, 0 "Out of memory". Vista de frente con `PRUEBA_FRENTE`: puerta, asiento fuera
con la copiloto y el rayo. .text: +852 B frente a 86e65fd (885580 B). Capturas en el informe (cap3/caza_*).

No visto: la sirena y su fundido se oyen (Flycast corre con el audio nulo; solo el registro y el código); el traje de
la copiloto sobre el asiento fuera se distingue poco en las capturas (a 640x480 se ve la figura en el hueco de la
puerta, no el detalle del mono ni del lanzador); una pérdida del objetivo a mitad en carrera (solo en el anfitrión);
consola real.

## Otra ficha

`conv_ecto1.py --ficha N` (donante: el COCHEnn.DAT de esa ficha; nunca la 7), `menu_coche.py --ficha N`,
`salon_coche.py --viejo "<nombre>"` (hace falta su entrada en `salon_coche.TABLA` y `SIN_COLOR`: las hay para el 550
Barchetta, el 328 GTS y el 512 BB) y `ecto1_camara.py --modelo M` (el modelo de la ficha en COCHES.DAT). El asiento
de los ocupantes (`ecto1_cabina.ASIENTO`) está medido para el modelo 3: con otro modelo hay que rehacerlo con su fila
de la tabla ASNT.

## Lo que no casa con la película o con las fotos

- La carrocería del kit es más baja y esbelta que la del coche real (techo a 1,50 m con 2,03 de ancho; el Miller-Meteor
  de las fotos es más alto de cintura para arriba). No se ha deformado.
- El equipo del techo es el del kit reducido: se reconocen los depósitos, el tubo rojo, la antena y las barras, pero
  los aparatos pequeños son bloques (en aluminio claro desde la Rev 2.15.34; antes oscuros); la antena blanca no lleva
  las bandas rojas; no hay antena de varilla.
- Las rojas giratorias y los focos azules no giran: destellan alternos (los canales de KIT1 que hay).
- La escalera y las mangueras van pegadas a la chapa, no separadas como en las fotos (así no se ve el fondo entre
  ellas y el coche). La manguera gris es recta.
- Las toberas de los paragolpes, el emblema en V del capó y los adornos de los nervios quedan en el cromo reducido,
  sin detalle propio; la rejilla de lamas y el tapón del portón no están.
- El emblema es el logotipo del usuario, no el de la película.

## No verificado

Ver el informe de la entrega y docs/RETROCARS.md. En particular: consola real; escenas de meta y del final; choque con
vuelco; fantasma de la Contrarreloj en carrera; INFARTO, COAST 2 COAST y OUTRUN2SP; la compra en el Salón con una
licencia sin el truco; la caja de choque es la del 512 BB (4,4 m): el Ecto-1 sobresale unos 0,4 m por delante y 1,5 m
por detrás.

### Ronda 3b: correcciones tras la verificacion independiente (solo Flycast)

- **Caza con el binario de entrega.** Con el alcance de 90 m no hubo ninguna caza en 110 s ni en 200 s de PALM: el
  trafico nace a unos 400 m y casi nunca baja de 90. `ECTO_ALCANCE` pasa a 480 m. Sigue ganando el mas cercano dentro
  del cono, en el marco de la carretera. El rayo dura 1 s hasta 90 m (`ECTO_CERCA`) y crece hasta 2,5 s a 480 m
  (`ecto_t_rayo`). La cinta tiene un ancho minimo de un punto aprox. vista de lejos. Medido con el binario de entrega
  por el menu real: 7 cazas en 110 s, y 5 en 80 s con los coches nuevos. Cada una llega a «cazado» y a «puerta
  cerrada, aceleron». Limitacion: de lejos, en curva, el rayo atraviesa los edificios.
- **Capo (GUIA_RENDER 5).** La cara de arriba del capo se rehace como rejilla regular (`tools/ecto1_capo.py`): rayos
  verticales contra el STL sin reducir, con el contorno buscado por biseccion. Es de 7x11 en el normal y 6x9 en el
  ligero, con celdas de unos 12 cm, y las normales salen del campo de alturas. El labio y los cantos quedan como salen
  de la reduccion. La pintura usa el reflejo del Daytona difuminado (`REFLEJO_GAUSS` = 8/256); los cromos y los
  cristales siguen con el nitido. Desvio p90 entre la normal de la cara y la de sus vertices en el capo del ligero:
  49,7 -> 18,7 grados (objetivo, menos de 20). Para pagar la rejilla y las bandas, `PRESUPUESTO['P']` baja de 865/610
  a 835/570. En Flycast (`PRUEBA_FRENTE=4.4`) el capo sale blanco y mucho mas liso. Siguen viendose pliegues en el
  borde delantero, donde el labio no se ha re-mallado.
- **Barras del techo.** Cada tramo lleva una banda aditiva (`_banda`) con la textura radial tomada por su eje, en las
  caras de delante, de arriba y de detras: un nucleo brillante a lo largo de la barra, con su canal KIT. Cuesta 16
  vertices por tramo. El resplandor del freno conserva el tamano (1,3 veces la lente) y es mas vivo (`HALO_FRENO`).
- **MENU.DAT.** Solo vale la receta de seis pasos (datos_mod19.md5.txt). La de un paso de la 2.15.32 se pasa del
  limite de VRAM.
- Presupuestos: normal 10464 vertices y 1095 mallas; ligero 7965 vertices y 995 mallas; texturas de 81664 y 89856 B;
  huecos 0/0; cabina con 0 rayos. Arranque con 457K libres y VOCES.DAT con 35 muestras; minimo en carrera 721K;
  0 «Out of memory».

## Rev 2.15.33: resumen de la entrega (solo Flycast)

HEAD de la rama ecto con 03eb184 (2.15.32) de base: 56758bc (selector y luces), 1da4a9f (halos), 86e65fd (chasis),
53847c0 y 0a29bae (caza), 6b2be90 (capó, reflejo, barras) y el cierre (documentación y LEEME del taxi).

- **Selector de música.** Causa: falta de VRAM en el menú (COMUN + MUSICA + MUSICA2 = 1822,8K frente a 1824K libres),
  cabecera de MUSICA2 corta (1152K para 1314K reales) y hudd_sube leyendo del GD antes de reservar. Arreglo: textos de
  las tarjetas 15-17 en un atlas VQ y una tira ARGB4444 (lista 2 en 1708,9K, 115K de margen), cabecera real
  (`vram_real`), VRAM reservada antes de leer y `asegura` sin subir las pantallas menores con bajas pendientes.
- **Luces.** Posición y freno dentro de cada lente con su forma, resplandor del freno 1,3 veces la lente, barras del
  techo con banda aditiva por su eje, halos de focos, rojas y sirena más pequeños.
- **Chasis.** Cosido de bordes, normales de la referencia unida del kit, cromos con la chapa de debajo, luz igual en
  las juntas, techo apoyado; capó en rejilla sobre el STL sin reducir y reflejo difuminado en la pintura.
- **Caza con asiento.** X → puerta → asiento del copiloto fuera con la copiloto → rayo y arrastre → asiento dentro →
  puerta → acelerón y 10 s de sirena. Objetivo en el marco de la carretera hasta 480 m; el rayo dura 1 s hasta 90 m y
  hasta 2,5 s a 480 m; objetivo perdido a mitad: sin premio.

Medidas de esta revisión (datos de scratchpad/ecto/datos_mod19, regenerados desde HEAD con md5 idénticos):

| Modelo | Vértices | Mallas | Texturas (B, ficheros, la mayor) | Tira máx. | Huecos | Cabina vista 1 |
|---|---|---|---|---|---|---|
| COCHE11.DAT (normal) | 10464 / 10500 | 1095 / 1100 | 81664, 9, 32768 | 256 | 0 de 32 | - |
| COCHE11L.DAT (ligero) | 7965 / 8000 | 995 / 1000 | 89856, 10, 32768 | 255 | 0 de 32 | 0 rayos |

Binario de entrega compilado desde HEAD por el menú real (licencia nueva, ENTIRETY, OUTRUN con el Ecto-1, X real cada
0,7 s durante 60 s en PALM): "VOZ: VOCES.DAT, 35 muestras", 457K libres al arrancar, 462K en el menú, mínimo en
carrera 721K (un instante, tras la lectura de la unión), 0 "Out of memory", 0 "out of PVR"; 4 cazas (a 398, 49, 59 y
205 m), cada una con "cazado" y "puerta cerrada, acelerón, premio 10 s". Pruebas de anfitrión: 92, OK (9 saltadas sin
datos); con ECTO1_DAT y OR2_MENU sobre datos_mod19, también OK.

No verificado en esta revisión: consola real; la sirena y su fundido oídos (Flycast con audio nulo); la pausa a mitad
de caza y la caza en la vista 1 con el binario de entrega; una pérdida del objetivo a mitad en carrera (solo en el
anfitrión); la canción MUS76 entera en carrera; el Ferrari y el DeLorean en el selector con este MENU.DAT; el capó aún
muestra pliegues en el labio delantero; de lejos y en curva el rayo atraviesa los edificios; Firebird, DeLorean y
taxi solo comprobados por md5 de sus datos (idénticos a la 2.15.32), no en carrera.

## Rev 2.15.34: el techo sin mancha y el acelerón guiado (solo Flycast)

Dos cosas que vio el usuario al probar la 2.15.33. Rama ecto2 desde 371eab5: 43f30aa (techo), 628a2d7 (acelerón
guiado) y la documentación.

### 1. La sombra del techo

**Qué era.** No era una sombra: el equipo del techo era negro de verdad.
- Los seis zócalos de `ecto1_extras.alma_equipo`, puestos en la ronda 1 para que no se viera el fondo dentro del
  equipo, iban en (16, 16, 17) y no quedan dentro: asoman hasta 13 cm por encima de la plataforma y por los lados
  (bajo el plato, el cajón del mástil y las sirenas; hasta 0,56 x 0,52 m). Eran los bloques negros de detrás de las
  barras azules en la cámara de persecución.
- La plataforma (`tub`, 0,80 x 0,39 x 1,57 m), la cubierta de lamas de detrás (`tub1`) y los aparatos de encima iban en
  grises de 44 a 132: con la luz horneada (`_liso` y la oclusión, 0,70 como poco), de 20 a 40 en el color de vértice.
- Medido sobre COCHE11L.DAT (visor, lo liso por encima de 1,45 m, oculto incluido): el 85 % del área con luminancia
  menor de 40 antes y el 38 % después (lo que queda es la baca, el alma bajo ella, el casco y los parches, que no se
  ven).
- Descartado: la sombra del coche (volumen modificador de SVL1). Lo liso del coche del jugador la recibe (cab_col va
  con modificador; la pintura, los cromos y lo texturizado no), pero con el volumen quitado (`DIAG_SIN_VOL`, prueba
  temporal) el techo seguía negro: 5-7 niveles de diferencia en la media de la zona. Es la sombra del coche sobre lo
  que tiene debajo, como en los demás coches, y no se toca. Tampoco son normales invertidas ni las bandas de las barras.

**Arreglo** (solo herramientas y datos; `cap4/visor_techo_*`):
- `ecto1_piezas.SUELTAS`: plataforma, cubierta de lamas, plato y sus patas, cajas y aparatos en aluminio claro
  (`ALU` 178,182,186 y `ALU_CLARO` 198,201,204), color liso con su luz horneada. Negros solo la baca (los tubos del
  bastidor, negros en las fotos) y las bases. Se probó un material de entorno de color fijo (como el rojo de las
  aletas): se ve más metálico y no recibe la sombra, pero cuesta 7 bytes de RAM por vértice de entorno en carrera
  (`coche_cab_cex`: refl_ofs0 y luz_bin) y 12 por malla; medido en Flycast, el mínimo en carrera bajó de 721K a 718K.
  Descartado.
- `ecto1_extras.alma_equipo`: los zócalos en el gris del aluminio (`ALMA_EQUIPO`), con la misma tira de anillo de 10
  vértices (`_caja(..., anillo=True)`: un solo tono en los cuatro costados).
- Presupuestos iguales a la 2.15.33: ligero 7965 vértices / 995 mallas / 481 cex / 4219 vértices de entorno; normal
  10464 / 1095. Huecos 0 / 0, cabina 0 rayos (tools/pruebas con ECTO1_DAT).

### 2. El acelerón tras cazar, guiado

**Qué pasaba.** El premio de la caza es el acelerón del taxi (`turbo_taxi_dispara`): hasta 400 km/h de velocímetro en
3 s, 3 s arriba y 4 s de caída, con la física libre. A 400, con un coche de 6,3 m, cualquier giro era un derrape o un
trompo y el coche se salía de la calzada o se iba al muro.

**Arreglo** (código, todo condicionado al Ecto-1: `turbo_taxi_es() == 2`, es decir `kit.ban & KIT_ECTO`). Como el
vuelo del turbo boost del Firebird (`boost_vuela`), pero en el suelo y con la física corriendo:
- `comun/ecto.c` `ecto_guia_peso` y `ecto_guia_paso` (sin nada de la consola; pruebas del anfitrión en
  `tools/pruebas/test_ecto1.py`, clase `Guia`, con `tools/c/prueba_ecto.c guia`): mientras empuja el acelerón y en su
  caída (estados 2 y 3 de turbo_taxi) el rumbo con la carretera y la deriva se van a 0 (`ECTO_GUIA_T_ENDEREZA` 0,30 s),
  el volante solo mueve el coche de lado (`ECTO_GUIA_LATERAL` 4 m/s, zona muerta 0,20) y el desvío se queda en el
  pasillo; si queda fuera (el pasillo se estrecha, o el coche estaba en el arcén), vuelve a `ECTO_GUIA_CORRIGE` 8 m/s
  como mucho. Al acabar, el peso de la guía baja de 1 a 0 en `ECTO_GUIA_T_SUELTA` 0,75 s: el rumbo pasa poco a poco al
  de la física y el control vuelve sin tirón (el coche ya va alineado y sin guiñada).
- `demo/main.c` `ecto_guia_pasillo`, en cada paso guiado: en cada punto de la ruta desde el coche hasta 1 s por delante
  (`ECTO_GUIA_ANTE`; a 157 m/s, 40 puntos cada 4 m), la calzada que tiene al coche (`boost_calzada`, la de SALTO.DAT y
  el Firebird) menos `ECTO_GUIA_BORDE` 1,6 m (medio ancho 1,03 y la zaga); el pasillo es lo común a todos, así que se
  recalcula a lo largo de los ~1,5 km que dura el acelerón y se adelanta a los estrechamientos. **Reserva**: donde no
  hay calzada detectable (ficheros sin franjas, unión, bifurcación, el coche en el arcén o en una franja suelta más
  estrecha que el pasillo mínimo), el límite transitable (`limites`: el muro o el vacío) menos `ECTO_GUIA_BORDE_LIM`
  2,4 m, y entonces los muros siguen activos. Si ni así queda un pasillo de 1 m en el sitio del coche,
  `turbo_taxi_corta` (no se ha visto).
- En `coche_paso` (solo el jugador): el volante no gira la física (stick y volumen por 1 - peso), el coche gira con la
  carretera, sin derrape (temporizador a 0: ni humo ni marcas), sin muros sobre la calzada (dentro del pasillo no los
  hay) y el estado de la física (vx, vy, psi, guiñada) sale del rumbo guiado, como al aterrizar el Firebird. Un golpe
  (`t_choque`, el tráfico) suelta la guía en seco: sigue la física del choque de siempre, como en el taxi.
- **Velocidad**: `ECTO_ACELERON` = la punta x 1,18 (turbo_taxi_prepara): 133 -> 157 m/s, 301 -> 354 km/h de
  velocímetro (el taxi, 400: +33 %). Criterio: con la guía el coche ya no se sale, pero el tráfico (27,7 m/s, unos 63 km/h
  de velocímetro) se echa encima a 337 km/h de diferencia con 400 y a 291 con 354, y de lado solo se esquiva a 4 m/s;
  a 354 el acelerón se sigue notando (+53 km/h sobre la punta) y es el premio, no un tren sin frenos. Mismos tiempos que el taxi (3 + 3 s
  de empuje y 4 de caída): la guía dura lo mismo que las luces y la sirena del premio (10 s). Constantes en
  `comun/ecto.h`.
- Registro: "ECTO: guia s <m> x <cm> pasillo <cm> <cm> [(limites)] km/h <v> peso <%> giro <%>" cada 0,5 s y al
  soltar; "puerta cerrada, aceleron desde <v> km/h hasta <v>".
- El taxi (ficha 7), el DeLorean (10) y el Firebird (12) no cambian: con `eg.peso` a 0 todo es lo de antes (el giro de
  la carretera multiplica por 1,0, los muros y la física igual).

**.text** (sh-elf-objdump, binario de entrega): 0xc9ec4 -> 0xc9fc4 (+256 B; en Berkeley 885740 -> 886112 con
.rodata), y .init sigue en 0x8c0da000: no cruza el bloque de 8 KB (quedan 60 B; antes 316). La guía cuesta unos 1,5 KB;
se ha compensado con -Os en funciones que no corren en la carrera, sin cambiar lo que hacen: `hudd_sube` (comun/hud.c,
-576 B), `or2_carga_choques` (comun/or2_fisica.c, al leer PARAM.DAT), `diag_pinta` y `diag_registra` (comun/video.c,
solo al acabar o atascarse un vídeo), `turbo_taxi_prepara` y 19 funciones de carga y liberación de demo/main.c
(gh_meta, meta_sitio, curso_al_menu_ya, band_suelta, gh_suelta, rc_modelos_suelta, traf_tablas_aparicion, casc_busca,
somb_busca, tex_suelta, sube_modelo, curso_fuera, final24_suelta, carga_pide, robot_suelta, meta_sale,
meta_hueco_fuera, col_suelta, ar_suelta); y los registros de la caza con enteros. Ningún módulo nuevo con -Os.

### Comprobado (solo Flycast)

- **Binario de entrega** (sin banderas de prueba, HEAD de ecto2) por el menú real (licencia nueva, truco ENTIRETY,
  OUTRUN, Ecto-1, ficha 11), datos de datos_mod20, X pulsado de verdad cada 0,7 s con el gas a fondo y, tras cada
  "puerta cerrada, acelerón", el volante a fondo 7 s a un lado (izquierda y derecha alternas), sin volante el resto
  (guion `acel.sh` del informe): 170 s, PALM y las dos etapas siguientes (con curvas), 12 cazas con su acelerón (11
  enteras en el registro). Arranque con 457K libres,
  "VOZ: VOCES.DAT, 35 muestras", 0 "Out of memory"; 754K al empezar la carrera y 721K como poco (la lectura de la unión;
  los mismos de la 2.15.33).
  - En todas, x dentro del pasillo (registro "ECTO: guia": margen 0,00 con el volante a fondo, pegado al borde de su
    lado, 1,6 m dentro de la calzada) salvo cuando el pasillo se estrecha de golpe por delante (paso a `limites` en una
    unión o al cambiar de calzada): entonces queda fuera unos metros y vuelve a 8 m/s (el peor, 4,9 m en la etapa 2;
    5 veces en 11). De 74-316 km/h al disparar, a 354 en 3 s. El volante mueve x a 4 m/s y nada más; en las curvas el coche
    sigue la carretera.
  - Cómo acaba: 7 de 11 sueltan solas al final de la caída (~300 km/h; peso 100 -> 97 -> 31 -> 0 en 0,75 s, sin
    tirón) y 4 de golpe, contra el tráfico: con el volante a fondo el coche va por el carril de fuera y alcanza a un coche a
    330-355 km/h; el choque es el de siempre del juego. Con un binario de diagnóstico (el mismo con -DDIAG_CHOQUE
    -DDIAG_MURO, 9 acelerones más): 0 golpes de muro y 12 choques con el tráfico durante la guía.
  - Una primera versión, en la que el coche guiado no giraba con la carretera, iba en las curvas de un borde a otro
    del pasillo a unos 20 m/s (el giro de la carretera se sumaba al ángulo cada paso); corregido antes de la entrega.
- **Regresión** con binarios de prueba (PRUEBA_AUTO, el código de la 2.15.33 frente al de la 2.15.34, los mismos
  datos): taxi (PRUEBA_TURBO_AUTO + DIAG_TURBO) el mismo disparo y las mismas 669 líneas del turbo, cuadro a cuadro;
  DeLorean (PRUEBA_BOOST=3) los mismos despegues y aterrizajes de la Hover Conversion; Firebird (PRUEBA_BOOST=3) el
  mismo salto (despega en s 1651,8 a 241,5 km/h, aterriza en 1803,4) y el mismo vuelo. "TURBO taxi: ... objetivo 177,26
  m/s (400 de velocímetro)", como antes.
- **Techo**: cámara de persecución de día (PALM) y de noche (PRUEBA_NODO=11), de frente (PRUEBA_FRENTE=4.4) y de 3/4
  en ELEGIR COCHE (binario de entrega): el equipo claro, sin la mancha. Capturas en `scratchpad/ecto/cap4/`.
- **Pruebas del anfitrión**: `cd tools && python3 -I -m unittest discover -s pruebas`: 96, OK (9 saltadas sin datos; 5
  con ECTO1_DAT y OR2_MENU en datos_mod20).

### Datos

datos_mod20 (991 entradas: los enlaces de datos_mod19 salvo COCHE11.DAT y COCHE11L.DAT; receta en
datos_mod20.md5.txt): COCHE11.DAT edb1d3468dd9e1826a641a3692c6bd3a (423744 B), COCHE11L.DAT
812c1c6e5bafbc093d79b7c8280ce322 (363456 B), regenerados dos veces desde el HEAD con los mismos md5. MENU.DAT y lo demás
no cambian.

### No verificado

Consola real; el acelerón con un mando analógico de verdad (solo teclas: el volante va a fondo o a cero); el Salón (solo
ELEGIR COCHE); el acelerón en las bifurcaciones del final de etapa con el coche en la otra rama, y en OUTRUN2SP,
COAST 2 COAST e INFARTO; la guía en la vista interior; la sombra del coche sobre el equipo del techo con el sol bajo
(se ve algo más oscuro un lado del equipo, como en cualquier coche); el coste en tiempo de `ecto_guia_pasillo` (40
puntos por paso solo durante el acelerón; no medido en la consola).

## Rev 2.15.35: código más corto y el techo de la maqueta (solo Flycast)

Rama ecto3 desde a49b9b7: fff5308 (código), b92b86e (Ecto-1) y esta documentación.

### 1. El .text, lejos del salto de 8 KB

**Qué pasaba.** Con la guía del acelerón, .text acababa a 60 B del bloque de 8 KB en que empieza .init (0x8c0da000):
cruzarlo costaba 8K de RAM y el arranque bajaba a unos 449K.

**Arreglo** (sin cambiar lo que hace el juego):
- `dbglog` fuera de línea. El de KallistiOS es una macro que mete en cada llamada la comprobación del nivel y el
  `printf` (unas 700 llamadas en el binario). `comun/registro.h` la redefine como `reg_dbglog` (`comun/registro.c`), con el
  mismo filtro y la misma salida; `registro.h` entra en todos los .c con `-include` (`demo/Makefile`). -4768 B.
- `DIAGLOG`: 89 llamadas de diagnóstico que solo sirven mirando el registro de Flycast y que no lee ningún guion (grep
  sobre los guiones del scratchpad y `tools/prueba`) no se compilan en el binario de entrega; sí con `-DREG_DIAG` y en
  los binarios de prueba (`PRUEBA_AUTO`). Son informativas: INFARTO y campeonatos (sucesos), LICENCIA, DECOR, REFLEJO, PVS,
  NIEBLA, ENTORNO, FAROS, FOCOS, PRECARGA, TA, BAND, CAMION, HUD, VIDEO, el reparto de los rivales... Se conservan
  RAMMAPA, "VOZ: ...", "VRAM: zona del curso", TABLERO, musica, ECTO, TURBO, BOOST, CURSO, FIN, FINAL, los errores
  ("sin ...", "no se pudo ...") y todo lo que esperan las pruebas.
- `-Os` en funciones de carga que iban a -O2: `sube_trozos`, `sube_tex`, `hud_pon_modelo`, `hudd_grupos_suelta2`
  (hud.c), `boost_libre_abre`, `coli_abre` y `or2_carga_choques_sp`. Ninguna corre por cuadro en carrera; ningún módulo
  entero.

Medidas (sh-elf-objdump, binario de entrega): .text 0xc9fc4 -> 0xc74e4 (-10976 B), .rodata 0xe3d4 -> 0xcffc (-5080 B).
.init baja a 0x8c0d8000 (un bloque de 8 KB menos) y quedan 2844 B hasta el siguiente salto. Flycast, por el menú real con
el Ecto-1: 457K -> 470K libres al arrancar, 461K -> 474K en el menú, mínimo en carrera 721K -> 734K.

### 2. El techo y las aletas (referencias nuevas: maqueta de metal y renders del kit)

- **Sin masas negras** (`ecto1_piezas.SUELTAS`): baca en gris metal oscuro (`BACA`), su alma (`ALMA_BACA`) gris oscuro,
  mástil, soportes y válvula del depósito en aluminio, bases de los focos en gris; fuera el zócalo de tub6 (era la
  columna negra entre los tubos rojos). Tubos rojos (`ROJO_EQUIPO`) y depósito amarillo (`AMARILLO`) más vivos.
- **Reparto**: más para lo de color (tubos rojos, depósito amarillo, plato y su caja), menos para la plataforma y la
  baca; el grupo S de 590/360 a 670/450 triángulos.
- **Baliza de detrás** (`ecto1_extras.baliza_trasera`, en el sitio de tub1a): de revolución, blanca con franja roja y
  lámpara roja con su tapa (fotos 01 y 03, maqueta). Reducida era un bloque gris.
- **Mangueras azules** del lateral trasero izquierdo: azul de la maqueta y corrugadas con `textura_corrugado` (8 x 16
  RGB565, 256 B) repetida cada 4,2 cm a lo largo del tubo, sin vértices de más. Escalera en gris metal oscuro.
- **Aletas delanteras (pendiente de la 2.15.33, GUIA_RENDER 5)**: su cara de arriba en rejilla regular sobre el STL sin
  reducir (`ecto1_capo.rejilla_franja`, 4x11 en el normal y 3x9 en el ligero, celdas de unos 7 x 10 cm), desde detrás
  de la ceja del faro hasta antes del parabrisas; normales por las tangentes de la rejilla. Desvío p90 de la rejilla,
  17,4 grados. Con la rejilla empezando en el frente de la aleta salían esquirlas oscuras en la ceja (la primera fila
  es más estrecha y dejaba rendijas con parches): descartado. La ceja del faro y el labio del capó (2-3 cm: la cara de
  arriba del capó ya llega al frente) siguen como salen de reducir.
- **Presupuesto**: pintura de 835/570 a 745/515 (`frontwingleft` de 1,3 a 0,8), casco interior con estaciones cada
  0,48 / 0,74 m (antes 0,42 / 0,55).

Sin cambios: el blanco, BLOSTE-1, el emblema del usuario, la secuencia de la caza, la franja roja y las aletas rojas
del kit (ya estaban: molduras rojas de las puertas y `redwing`), calandra, faros dobles, ruedas.

Descartado: faros antiniebla amarillos (los lleva la maqueta, no el coche de las fotos); ruedas (ya llevan banda blanca
y tapacubos); más detalle en la plataforma y en las cajas del equipo (siguen siendo bloques de aluminio).

| Modelo | Vértices | Mallas | Texturas (B) | Huecos | Cabina |
|---|---|---|---|---|---|
| COCHE11.DAT (normal) | 10473 / 10500 | 1095 / 1100 | 81920 | 0 de 32 | - |
| COCHE11L.DAT (ligero) | 7972 / 8000 | 995 / 1000 | 90112 | 0 de 32 | 0 rayos |

### Comprobado (solo Flycast)

- Binario de entrega (HEAD de ecto3) por el menú real (licencia nueva, ENTIRETY, OUTRUN, Ecto-1, ficha 11) con
  datos_mod21, X cada 0,7 s y volante a fondo tras cada acelerón (`acel.sh`), 100 s: "VOZ: VOCES.DAT, 35 muestras",
  470K al arrancar, 476K en el menú, mínimo en carrera 735K, 0 "Out of memory", 0 errores de pvr_mem; 7 cazas, cada una
  con "puerta cerrada, acelerón".
- Regresión con binarios de prueba (código de la 2.15.34 frente al de la 2.15.35, mismos datos): taxi (PRUEBA_FICHA=7,
  PRUEBA_TURBO_AUTO, DIAG_TURBO) las mismas 661 líneas del turbo; DeLorean (PRUEBA_FICHA=10, PRUEBA_BOOST=3) los mismos 3
  despegues y aterrizajes; Firebird (PRUEBA_FICHA=12, PRUEBA_BOOST=3) los mismos 2.
- Capturas antes y después (`scratchpad/ecto/cap5/`, hoja `scratchpad/ecto/hoja5.png`): ELEGIR COCHE (el coche gira:
  3/4 delantero, lado, 3/4 trasero), persecución de día y de noche (PRUEBA_NODO=11), techo de cerca y frente
  (PRUEBA_FRENTE=4.4).
- Pruebas del anfitrión: 96, OK (9 saltadas sin datos; 5 con ECTO1_DAT y OR2_MENU en datos_mod21).

### Datos

datos_mod21 (991 entradas: datos_mod20 salvo COCHE11.DAT y COCHE11L.DAT; receta en datos_mod21.md5.txt): COCHE11.DAT
a46d9211bce74178666aef703a4fcd4e (423616 B), COCHE11L.DAT d0f9c54ed07e706b00db35862187af36 (362432 B), regenerados tres
veces con los mismos md5. MENU.DAT y lo demás no cambian.

### No verificado

Consola real (el coste del `vprintf` de `reg_dbglog` es el mismo que el del `printf` de antes, pero no se ha medido);
el corrugado de las mangueras de cerca (en las capturas solo se ve el azul); el Salón; la caza en la vista interior;
INFARTO, COAST 2 COAST y OUTRUN2SP con el binario de entrega (sus líneas de sucesos ya no salen en él: solo con
`-DREG_DIAG`); el reflejo de la rejilla de las aletas con el sol bajo.

## Rev 2.15.36: antiniebla, frente del capó, nada flotante, vista de capó y la puerta de atrás (solo Flycast)

Rama ecto4 desde d9d28af (2.15.35). Peticiones del usuario: «Pon los antiniebla amarillos y mejora el frente del capó,
en el techo debes unir la sirena con el techo, no pueden existir elementos flotantes»; «Vamos a eliminar la visión
interior en el ecto 1, que solo se vea el capó»; y, sobre la caza, que la puerta que se abre es la de atrás («corredera»)
y por ella sale el asiento con la copiloto que dispara el rayo.

### 1. La caza abre la puerta de atrás derecha

- La pieza 2 de ANI1 es ahora la puerta central del kit del lado derecho (`conv_ecto1.PUERTA`: middoorleft reflejada,
  middoorred, middoortrim y el cristal de midwindowtrim, `LAMINA_PUERTA`), entre la delantera del emblema y el paso de
  rueda trasero. La bisagra (`bisagra(carpeta)`) está en su canto de DETRÁS, por fuera, a media altura (medida en el kit).
  La puerta delantera derecha queda fija en la carrocería; el emblema derecho ya no viaja con ninguna puerta.
- Código (solo con KIT_ECTO, `demo/main.c`): `ECTO_PUERTA_GIRO` = -1,40 rad (antes +1,05 la delantera): el canto de
  delante sale hacia fuera y la puerta queda abierta hacia atrás, separada del costado, como en la maqueta.
  `ECTO_COPILOTO_DZ` = 0,87 m: la copiloto va en la zona de atrás, junto a esa puerta (el conductor sigue delante), su
  asiento con el rail y el lanzador (pieza 3) tiene el pivote 0,87 m más atrás (`conv_ecto1.COPILOTO_DZ`, el mismo valor)
  y el rayo nace de la punta del lanzador en su nuevo sitio. La secuencia (comun/ecto.c, fases 1-5), el alcance de 480 m,
  la guía del acelerón y la física no cambian. .text 0xc74e4 -> 0xc7504 (+32 B; .init sigue en 0x8c0d8000).
- El rail del asiento baja hasta el suelo de la zona de carga y el pie del lanzador hasta el cojín (antes 16 cm en el
  aire); el cañón, metido 2 cm en el lanzador. Con la puerta abierta, por el hueco se ve el casco interior oscuro.
- La copiloto es el personaje del juego (robot de rc_chr): su ropa no se puede teñir desde el coche; se queda como está.
  No se ha dibujado ningún logotipo.

### 2. Nada flotante: `tools/ecto1_flotantes.py` y la prueba

- Sobre el ORD7 generado: triángulos con área (sin las uniones de tiras), sin lo aditivo, sin ruedas ni bujes (piezas
  4-11), sin la pieza 13 y sin los parches de huecos (grupos de hasta 8 triángulos casi negros); la puerta en su sitio.
  Trozos conexos por vértices; dos trozos se unen si su distancia mínima (muestras cada 4 mm contra los triángulos del
  otro) es de 1 cm o menos (el normal, a la escala del menú: 0,76 cm). Lo que no queda en el grupo mayor flota.
  `--abierta`: la caza en su punto más abierto (puerta girada ECTO_PUERTA_GIRO, asiento fuera 0,70 m).
- Prueba `test_flotantes` (con ECTO1_DAT: normal, ligero y ligero con la caza abierta) y `test_flotantes_sintetico` (sin
  datos).
- Lo que medía en datos_mod21 (ligero, escala 1; 12 grupos): la sirena del premio 36,1 cm por encima de todo y 5,5 cm por
  encima de la baliza blanca; la baliza blanca (tub1a) 12,4 cm sobre la cubierta de lamas reducida; el depósito amarillo
  5,1 cm (al lado de la baca, no encima); los cuatro focos azules de los extremos de las barras, 2,5-3,9 cm fuera de su
  base; una caja de la zona de carga, 3,3 cm sobre el suelo; el tubo verde 1,6 cm; las dos lentes de los faros de dentro,
  1,3 cm; un triángulo de los bajos 1,1 cm. En el normal, además, los emblemas de las puertas (1,4 cm a escala de menú:
  hasta 4 cm reales de la chapa reducida). Ahora: 0, 0 y 0 (también con la caza abierta).
- Arreglos (`ecto1_extras`): la sirena va encima de la baliza, en su eje y metida 1 cm en su tapa (`sirena(..., sobre)`);
  la baliza tiene un zócalo de aluminio casi de su ancho hasta lo de debajo (`suelo_bajo`: rayo vertical contra el modelo
  en construcción; un mástil fino cerraba ventanas de fondo que la prueba de huecos tapaba con parches negros); el
  depósito, una cuna maciza hasta el techo (`soportes`); las bases de las barras siguen 11 cm por fuera, bajo los focos
  (`BASE_FOCO`); las cajas de carga, hasta el suelo; el tubo verde apoyado (`ASIENTA`); las lentes de los faros un 8 %
  mayores y 6 mm al fondo; los emblemas de las puertas, rejilla de 3 x 3 pegada a la chapa reducida (`chapa_x`) con el
  margen justo para que la chapa no los tape; y `ecto1_flotantes.pega` lleva hasta el resto los trozos de hasta 6
  triángulos que la reducción deja sueltos a menos de 4 cm.

### 3. Antiniebla ámbar

Cuatro, como en la maqueta: en los dos huecos redondos de cada extremo del paragolpes de debajo (frontgrill3, cromado:
centros medidos en el kit, x 0,624 y 0,900, y 0,34 m), una lente ámbar plana 4 mm por delante de su cara (metida en el
hueco no se veía), con su brillo de noche difuminado dentro de la lente (`_forma`, G_FARO, solo en el de carrera) y, en
el normal, su aro cromado. La bandeja negra de debajo del paragolpes de delante baja de 0,37 a 0,28 m: tapaba la mitad de
arriba de las lentes desde cualquier vista alta.

### 4. Frente del capó: la causa de las esquirlas

- Capó: la cara de arriba ya era una rejilla sobre el STL exacto, pero de la pieza reducida solo se quitaban los
  triángulos que miran arriba. Quedaban las PAREDES de los relieves del kit (los nervios del capó, x ±0,19, ±0,33 y
  ±0,37, z -2,48...-2,08: triángulos de 7-38 cm con la normal de lado) asomando por encima y por debajo de la rejilla, y el
  labio en dos triángulos grandes con la normal hacia abajo (y -0,44), separado 3 cm de la fila de delante de la rejilla
  (la rendija la tapaban parches negros). Ahora el labio va en la misma rejilla (`ecto1_capo.labio`: rectas horizontales
  contra las caras de delante del kit, 2-3 filas hasta su canto de abajo), con la fila de delante común, normales por las
  tangentes (`normales_superficie`), y de la pieza reducida se quita todo lo que cae bajo la rejilla y su labio
  (`quita_cubiertos`), mire a donde mire.
- Ceja de los faros: la rejilla de la aleta, si empezaba en el frente, cruzaba con su columna de dentro el escalón de
  7 cm de junto al capó (el canal entre capó y aleta) en una sola celda: una cuesta con la normal de lado, oscura. Ahora
  la rejilla acaba donde la cara de arriba baja más de 4,5 cm respecto a su centro (`salto`), empieza en el frente y lleva
  el frente de la ceja en la misma rejilla (2 filas); el canal se queda de la pieza reducida.

### 5. Vista 1: cámara de capó

En el Ecto-1 la vista 1 ya no es el habitáculo: el ojo (PARAM.DAT, modelo 3; `ecto1_cabina.OJO`) está en (0, 1,20,
-1,25), en el centro y por delante de la luna, mirando al frente; el capó ocupa más o menos el cuarto de abajo. La pieza
13 lleva solo el capó y las aletas (`capo_vista`: rejilla de 9 x 7 sobre las caras de arriba del kit, color liso con la
luz por la normal y el borde de delante suavizado); fuera la cabina, el volante móvil (pieza 1) y KIT_VOLANTE. Sin
código: la demo ya dibujaba en la vista 1 solo las piezas 13 y 3. Los demás coches no cambian (el taxi en la vista 1, el
mismo cuadro antes y después). El interior que se ve por los cristales desde fuera (pieza 0) sigue.

### Presupuestos

Pagado con lo que no se ve: la cabina de la vista 1 (188 vértices), ruedas del normal de 14 a 12 lados, forros del paso
de rueda del ligero de 8 a 6, casco interior cada 0,62 / 0,95 m, 6 de las 10 cajas de carga en el normal, halos de los
focos del ligero en 2 planos, pintura de 745/515 a 735/500 triángulos.

| Modelo | Vértices | Mallas | Texturas (B) | Huecos | Flotantes |
|---|---|---|---|---|---|
| COCHE11.DAT (normal) | 10216 / 10500 | 1095 / 1100 | 81920 | 0 de 32 | 0 |
| COCHE11L.DAT (ligero) | 7856 / 8000 | 995 / 1000 | 81920 | 0 de 32 | 0 (y 0 con la caza abierta) |

### Datos

datos_mod22 (991 entradas: datos_mod21 salvo COCHE11.DAT, COCHE11L.DAT y PARAM.DAT; receta en datos_mod22.md5.txt):
COCHE11.DAT b0f6069d635b686f9cfb9071273a12fc (417728 B), COCHE11L.DAT 4a056c602e5329ea5ae7f9ba41d6b60d (351008 B),
PARAM.DAT 356da481c57ecc93d44bc2c38ac47fd6, regenerados dos veces con los mismos md5.

### Comprobado (solo Flycast)

- Binario de entrega (HEAD de ecto4), menú real (licencia nueva, ENTIRETY, OUTRUN, Ecto-1, ficha 11), datos_mod22, X cada
  0,7 s y volante a fondo tras cada acelerón (`acel.sh`), 100 s: "VOZ: VOCES.DAT, 35 muestras", 470K libres al arrancar,
  476K en el menú, mínimo en carrera 736K, 0 "Out of memory"; 7 cazas enteras ("cazado" y "puerta cerrada, acelerón").
- Vista 1 con un binario de prueba (PRUEBA_VISTA=1, PRUEBA_VISTA_FIJA, PRUEBA_ECTO=5): solo el capó, sin restos del
  interior; 3 cazas enteras con el rayo a la vista. Taxi en la vista 1 (PRUEBA_FICHA=7): el mismo cuadro antes y después.
- La caza desde fuera (PRUEBA_FRENTE=5, PRUEBA_ECTO=5, cámara delante a la derecha): se abre la puerta de atrás hacia
  atrás, sale el asiento con la copiloto y el lanzador, rayo, vuelve a entrar y se cierra; la delantera, cerrada.
- Capturas antes y después en `scratchpad/ecto/cap6/` (hoja `scratchpad/ecto/hoja6.png`, con las referencias arriba):
  ELEGIR COCHE de frente y de 3/4, antiniebla, techo de lado, de cerca y de 3/4 trasero, PRUEBA_FRENTE, persecución de
  día, vista 1 de día y en la caza, la caza desde fuera (asiento fuera y rayo) y el taxi en la vista 1.
- Pruebas del anfitrión: `python3 -I -m pytest -q tools/pruebas` 88 pasan (10 saltadas sin datos); con ECTO1_DAT en
  datos_mod22, las 20 de test_ecto1 pasan (presupuestos, huecos 0, vista de capó, flotantes 0 cerrado y abierto).

### No verificado

Consola real; la caza desde la cámara de persecución de cerca por el lado derecho en el menú (no hay prueba que la
enseñe); el antiniebla encendido de noche (solo de día y en el menú); el Salón; el aspecto de la copiloto sentada en la
zona de atrás vista por las ventanillas de cerca; el reflejo del capó de la vista 1 con el sol bajo (va en color liso,
no con el mapa de entorno). Siguen sin tocar del frente: el canal entre capó y aleta y los cantos de los lados salen de
la pieza reducida.

## Rev 2.15.37: puerta corredera, copiloto delante, asiento negro y arma simplificada (solo Flycast)

Rama ecto5 desde d6583fe (2.15.36). Peticiones del usuario: «Que la copiloto vaya delante y solo pase atrás en la caza»;
«La puerta de atrás se desliza hacia atrás, no tiene bisagras, es corredera, luego si se desliza un asiento negro hacia
fuera como en la imagen que te he pasado con la copiloto sentada y la copiloto dispara el rayo con un arma […] que puedes
simplificar» (y, de la 2.15.36, que giraba la puerta en una bisagra: «Lo has hecho mal»).

### 1. La puerta corredera

- Sin giro (fuera `ECTO_PUERTA_GIRO` y `m_ry`): la pieza 2 se traslada en dos tramos de `ecto.puerta` (0..1;
  `comun/ecto.c ecto_tramo`, suave, con `ECTO_PUERTA_U1` = 0,4): hasta 0,4 sale `ECTO_PUERTA_FUERA` = 0,245 m hacia
  fuera; de 0,4 a 1 se desliza `ECTO_PUERTA_ATRAS` = 1,22 m hacia atrás por fuera del costado, hasta dejar el hueco
  libre (su canto de delante queda donde estaba el de detrás). Al cerrar, el recorrido inverso (la misma función de
  `ecto.puerta`). Los tiempos de la ley no cambian (0,25 s cada sentido).
- **Lo que sale no son 4-6 cm.** Medido en el modelo de carrera (`tools/ecto1_flotantes.atraviesa`, rejilla de 1 cm en
  todo el recorrido): justo detrás de la puerta van la escalera (6 cm sobre la chapa) y la manguera gris (10 cm), y la
  aleta de atrás, a la altura del alféizar, es unos 18 cm más ancha que la base de la ventana de la puerta (el
  «tumblehome» del Cadillac). Para que la puerta pase por encima de todo eso sin atravesarlo hacen falta 0,231 m; con
  0,245 m no lo toca en ningún punto (con 0,23, sí: la prueba lo ve). Sin la escalera ni la manguera seguirían haciendo
  falta 0,18 m. Para no tener que sacarla aún más, en el de carrera la puerta, por debajo de la ventana, no pasa hacia
  dentro de x 0,95 (`PUERTA_X_DENTRO`: las tapas de sus cantos, que con la puerta cerrada van en el marco).
- Para que no quede flotando separada: un brazo oscuro bajo el canto de delante de la puerta (1 cm dentro de su canto de
  abajo, por debajo del primer peldaño de la escalera) que va siempre metido en un carril oscuro del estribo (de delante
  del hueco hasta donde llega con la puerta abierta), como en una furgoneta. La cara de dentro de la puerta lleva un forro
  gris oscuro con degradado (más claro arriba). Con la puerta abierta, por el hueco se ve el casco interior oscuro y la
  copiloto en la plaza de atrás (capturas 3 y 4), no el fondo.
- `conv_ecto1.corredera` (forro, brazo, carril; solo en el de carrera) y `PUERTA_FUERA`/`PUERTA_ATRAS` (los mismos valores
  que la demo). El modelo normal (menú y Salón) no cambia: mismo md5 que en datos_mod22.

### 2. La copiloto delante

En carrera, en el menú y en el Salón va en la banqueta de delante (a la derecha del conductor). En la caza pasa a la plaza
de atrás en el primer tramo de la puerta (mientras sale, antes de que se deslice y antes de que salga el asiento),
agachándose a medio camino (`ECTO_COPILOTO_AGACHA` = 0,22 m, parábola) para pasar por dentro, bajo el respaldo de la
banqueta; al cerrar vuelve delante en el último tramo, con la puerta ya en su sitio. (`ecto_cop`, calculado en
`coche_anima_matrices` con la guarda de `titulo`, y usado en `robot_matrices`.)

### 3. Asiento negro y arma simplificada

- El asiento (pieza 3) es negro (46, 46, 50) con cada cara de su tono, cojín de 12 cm y respaldo de 10, y un canto gris en
  el frente del cojín y arriba del respaldo; sale 0,70 m por el hueco sobre su rail, como antes.
- El arma (pieza 1, libre desde que el Ecto-1 no tiene volante móvil; el mismo pivote que el asiento): un diseño genérico
  y propio, sin nada de la película ni logotipos — una varita gris de 42 cm con la punta ámbar, empuñadura negra en la
  mano derecha de la copiloto y un pie hasta el cojín (apoyada, nunca en el aire), una cinta negra de manguera por fuera
  del cojín hasta una caja gris oscuro pegada a la espalda del respaldo, con un piloto ámbar. Solo se ve con el asiento
  saliendo o fuera (la demo encoge la pieza 1 a un punto con `ecto.asiento` = 0; el asiento, con la puerta cerrada).
- El rayo nace de la punta: `ECTO_ARMA_X/Y/Z` (`ecto1_extras.ARMA_PUNTA` sobre el pivote de la copiloto).

### Secuencia, código y presupuestos

- La misma: X → la puerta sale y se desliza → asiento fuera → rayo → cazado → asiento dentro → puerta cerrada → acelerón
  con 10 s de sirena. Alcance de 480 m, guía del acelerón y física sin cambios.
- .text 0xc7504 -> 0xc7604 (+256 B), .init sigue en 0x8c0d8000 (quedan 0x9fc B hasta el salto). Pruebas nuevas, fuera
  del binario de entrega: `PRUEBA_LADO=m` (cámara a la derecha y algo por detrás) y `PRUEBA_PUERTA_LENTA=n` (la puerta n
  veces más despacio, solo para verla deslizarse en las capturas).

| Modelo | Vértices | Mallas | Huecos | Flotantes |
|---|---|---|---|---|
| COCHE11.DAT (normal) | 10216 / 10500 | 1095 / 1100 | 0 de 32 | 0 |
| COCHE11L.DAT (ligero) | 7956 / 8000 | 995 / 1000 | 0 de 32 | 0 cerrado y en los 7 puntos de `RECORRIDO` |

### Datos

datos_mod23 (991 entradas: `cp -a` de datos_mod22 salvo COCHE11L.DAT; receta en datos_mod23.md5.txt): COCHE11L.DAT
9387e0f023a00b21e0176cbdb66a8977 (353280 B), regenerado dos veces con el mismo md5; COCHE11.DAT regenerado da el mismo
b0f6069d635b686f9cfb9071273a12fc de datos_mod22.

### Comprobado (solo Flycast)

- Binario de entrega por el menú real (licencia nueva, ENTIRETY, OUTRUN, Ecto-1, ficha 11), datos_mod23, 100 s:
  "VOZ: VOCES.DAT, 35 muestras", 470K libres al arrancar, 476K en el menú, mínimo en carrera 736K, 0 "Out of memory";
  7 cazas enteras ("cazado" y "puerta cerrada, acelerón").
- La caza desde el lado derecho (PRUEBA_LADO=5, PRUEBA_ECTO, con y sin PRUEBA_PUERTA_LENTA=8): la puerta sale, se desliza
  hacia atrás tapando la escalera, el asiento negro sale con la copiloto y el arma, rayo desde la punta, vuelve y se
  cierra. La copiloto, delante en la salida y en carrera. Vista 1 (PRUEBA_VISTA=1): solo el capó, una caza entera.
- Capturas en `scratchpad/ecto/cap7/` y hoja `scratchpad/ecto/hoja7.png` (la referencia 10 arriba).
- Pruebas del anfitrión: `python3 -I -m pytest -q tools/pruebas` 89 pasan (11 saltadas sin datos); con ECTO1_DAT en
  datos_mod23, las 22 de test_ecto1 pasan (nuevas: `test_corredera`, `test_tramo`; `test_flotantes` en el recorrido).

### No verificado / lo que queda

Consola real; la caza vista de cerca desde la cámara de persecución por el lado derecho en el menú (no la enseña); el
paso de la copiloto de delante a atrás dura 0,1 s y atraviesa el respaldo de la banqueta agachada (por dentro, no se ha
visto raro en las capturas, pero no hay un cuadro que lo enseñe de cerca); las manos de la copiloto son las del personaje
del juego (no se mueven): la empuñadura cae junto a su mano derecha, no exactamente en ella; la puerta queda a 24,5 cm del
costado con la caza abierta (lo que piden la escalera, la manguera y la aleta, ver arriba).

## Rev 2.15.41 (huecos): sin huecos negros (solo Flycast)

Rama ecto6 desde a4bf7ad (2.15.40). Petición del usuario: «En el ecto 1 pon otro agente para rellenar huecos que se
aprecian negros como mal ensamblados». Solo datos y herramientas: el código C no cambia.

### Inventario

Herramienta nueva, `tools/ecto1_rendijas.py COCHE11.DAT [--png carpeta]`: pinta el modelo generado con z-buffer desde
9 vistas (frente, 3/4 delante izquierda y derecha, los dos lados, 3/4 detrás izquierda y derecha, trasera y techo) y
lista cada mancha oscura (los tres canales < 52) rodeada de chapa clara (≥ 70 % del borde) y no tapada por un
cristal, con su vista, su zona del coche, su área en cm² y su color. Distingue tres tipos: **rendija** (lo oscuro queda
≥ 2,5 cm por detrás de la chapa), **parche** (un parche negro de la prueba de huecos) y **mancha** (oscura a ras de la
chapa). No cuenta lo oscuro con textura (rejilla, ruedas, faros, matrícula) ni lo que se ve por los cristales (el
habitáculo). Con `--png`, cada vista con un recuadro en cada mancha.

Lo que había (datos_mod27), por causa:

| Hueco | Dónde | Causa |
|---|---|---|
| Manchas negras de hasta 9 dm² | puertas, aletas delanteras y traseras, estribo | el casco interior (gris casi negro, 30/31/34) sale de la envolvente convexa de la sección; la chapa reducida no es convexa (cintura, estribo) y el casco asomaba por ella o se veía por las juntas |
| Franjas negras de 3 a 5 cm | juntas de las puertas | las costillas oscuras de las juntas (`casco(juntas=...)`), donde la chapa reducida de las puertas no casa |
| Rendijas negras | labio del capó y ceja de los faros | la tapa delantera del casco (NEGRO), vista por la junta entre el capó y los faros |
| 23 parches (normal) y 42 (ligero) negros, 3 a 26 cm | labio del capó, paso de rueda, aletas traseras, baliza del techo, depósito amarillo | la prueba de huecos tapaba cada rendija con un cuadro NEGRO 3 cm por dentro |
| Rendijas por las que se ve el interior oscuro | montante trasero del techo, canto del techo sobre la puerta, base de la luna | agujeros de la chapa con el habitáculo detrás: la prueba de huecos no los ve porque el fondo no se ve |
| Aletas grises de pie sobre el capó (aparecían al quitar el negro) | capó | los parches se colocaban a la mediana de la profundidad de todo lo que se proyecta en la rendija, de lado a lado del coche, y algunos quedaban por delante de la chapa |

Totales del inventario (área de las manchas sumada en las 9 vistas): normal 139 manchas, 7193 cm² → 86, 2963 cm²;
ligero 152, 15649 cm² → 92, 7768 cm². Lo que queda es casi todo oscuro de verdad (abajo).

### Cómo se cerró cada uno

- **Casco de chapa** (`ecto1_extras.casco(env=...)`): el casco es pintura blanca con el reflejo de la carrocería y las
  normales hacia fuera (las tapas y los extremos también); por una junta o donde asoma, se ve chapa. En el habitáculo,
  el forro oscuro de antes va `FORRO_HONDO` = 3,5 cm más adentro (por los cristales se sigue viendo el interior
  oscuro; marcado `interior`). Sin costillas en las juntas: por ellas se ve el casco blanco.
- **Rellenos, no parches** (`conv_ecto1.rellena`): cada hueco de la prueba se tapa con un cuadro del MATERIAL de la
  chapa que lo rodea (la pintura con su reflejo y la normal hacia la vista, el rojo o el cromo de las molduras, o el
  color liso de lo demás; nunca el cristal). Van con alfa `RELLENO_ALFA` (0xFE, en la lista opaca no se usa) como
  marca: `tools/ecto1_flotantes.py` los cuenta como los parches de antes (están por dentro, detrás de la rendija).
- **Colocación** (`ecto1_huecos._borde`): el relleno, 3 cm por detrás de la chapa que se VE alrededor del hueco (la
  mediana, en el anillo de píxeles que lo rodea, de la cara más cercana al ojo), no de todo lo que se proyecta.
- **Por orden** (`ecto1_huecos.parches`): los parches de una vista entran en la geometría antes de mirar la siguiente
  (una rendija vista desde cinco vistas ya no se lleva cinco). Con `minimo`, `maximo` y `vale` para las pasadas nuevas.
- **Tres pasadas** en `conv_ecto1.export`, repetidas hasta que las tres seguidas no ponen nada: la prueba de huecos de
  siempre (fondo, 3 píxeles); la **cáscara** (sin el habitáculo, caja `HABITACULO_Y1`, ni el forro: las rendijas por
  las que se veía el interior); y la cáscara **sin cristales** (la cuña del montante trasero: por ella se veía el
  habitáculo y la ventana del otro lado). En las dos nuevas, solo rendijas de hasta `MAXIMO_CASCARA` = 160 píxeles
  (1 dm²; más es una ventana) y con el relleno fuera del habitáculo. Mínimo: 3 píxeles en el normal; en el de carrera
  `MINIMO_CASCARA` 16 y `MINIMO_SIN_CRISTAL` 60 (a la distancia de persecución no se ven menores, y el presupuesto
  no da).
- `ecto1_flotantes.pega` hasta 16 triángulos (antes 6): un trozo de 13 del equipo del techo solo tocaba la baca a
  través de un parche negro.
- Presupuesto: sin el disco de dentro de las ruedas (`rueda(disco=False)`, el lado del eje: no se ve). No cambian el
  blanco, BLOSTE-1, la piña del usuario, la caza, la puerta corredera, el asiento negro, el arma, los antiniebla ni la
  vista de capó.

### Lo que queda oscuro y es correcto

El hueco de la puerta trasera con la caza abierta (casco y forro oscuros, la copiloto) y el habitáculo por las
ventanillas; la rejilla y su fondo; los pasos de rueda (forros); el carril y el brazo de la puerta corredera; la
escalera; el gris oscuro de la baca y del equipo del techo (sus almas y zócalos). El inventario los sigue listando
como «mancha» o «rendija» en las zonas del techo, del paso de rueda y de las puertas.

### Presupuestos y pruebas

| Modelo | Vértices | Mallas | Huecos | Flotantes |
|---|---|---|---|---|
| COCHE11.DAT (normal) | 10492 / 10500 | 1095 / 1100 | 0 de 32 | 0 |
| COCHE11L.DAT (ligero) | 7986 / 8000 | 995 / 1000 | 0 de 32 | 0 cerrado y en los 7 puntos de `RECORRIDO`; la puerta no atraviesa nada |

`tools/ecto1_huecos.py --cabina` da 11927 rayos, como en datos_mod27: desde la 2.15.36 la vista 1 es la cámara de
capó (la pieza 13 es solo el capó) y esa prueba ya no aplica. Prueba nueva `test_rellenos`: hay rellenos, casi todos
claros, y el inventario no ve ningún parche negro desde fuera.

### Datos

datos_mod28 (969 entradas: enlaces duros de datos_mod27, `cp -al`, porque el disco raíz está casi lleno; los dos
COCHE11 se escriben con .tmp + `os.replace`, que rompe sus enlaces). Receta en datos_mod28.md5.txt. Regenerados dos
veces con el mismo md5: COCHE11.DAT a8fbbdd7478f1bdc3d1c4e3c1a71438d (426720 B), COCHE11L.DAT
647d1eb5ba89e80824ec13de929359dc (356256 B).

### Comprobado (solo Flycast)

Con datos_mod27 y con datos_mod28: ELEGIR COCHE con el binario de entrega (16 fotos del carrusel, 0 «Out of memory»),
persecución de día (con la salida de cerca), de noche (PRUEBA_NODO=11) y la caza de lado con la puerta abierta
(PRUEBA_LADO=5, PRUEBA_ECTO=5). Hoja `scratchpad/ecto/hoja8.png`: ELEGIR COCHE en 8 ángulos, el inventario con
recuadros en las 9 vistas y la carrera, antes y después.

### No verificado / lo que queda

Consola real. Los ángulos del menú, antes y después, son del mismo carrusel pero no del mismo instante exacto. Siguen
abiertas rendijas que solo dejan ver el interior y miden menos de 16 píxeles (≈ 10 cm²) en el ligero o menos de 3 en
el normal, o que están junto a una ventana y miden menos de 60 píxeles en el ligero. Por la junta frontal del guardabarros
se sigue viendo el forro negro del paso de rueda (unos 20 cm² de frente).

## Rev 2.15.42: la guía del acelerón, común a los tres; el DeLorean sin motor en el aire (solo Flycast)

Rama acel desde e6a9e78 (2.15.41). Petición del usuario: «el delorean cuando vuele no debe sonar el sonido del motor
solo el efecto que le has aplicado de vuelo, cuando vuelva a tocar el suelo que suene el motor de nuevo, el Pontiac
firebird, taxi y ecto 1 cuando hagan el acelerón no deben salirse de pista, se puede girar pero nunca chocar hasta que
termine el efecto». Solo código: los datos no cambian (pruebas con datos_mod30).

**Acelerones** (`demo/main.c` `coche_paso`, `ecto_guia_pasillo`, `eg_tapa`, `traf_choques`; `comun/ecto.c`):
- La guía de la 2.15.34 (`ecto_guia_peso` / `ecto_guia_paso`) se enciende con cualquier coche de `turbo_taxi_es()`: el
  taxi de Crazy Taxi (ficha 7, el mismo `turbo_taxi` con y sin RetroCars), el Firebird (KIT_TURBO, solo su acelerón en
  el suelo: el salto del turbo boost corre antes en `boost_vuela` y no cambia) y el Ecto-1. Mientras empuja y cae
  (estados 2 y 3, 10 s) el volante mueve el coche de lado a 4 m/s y el desvío tiene tope duro en el borde del pasillo
  (velocidad lateral a 0 contra él, sin rebote); al acabar, 0,75 s hasta la física normal, como antes. Disparos,
  duraciones y velocidades objetivo (400 km/h el taxi y el Firebird, 354 el Ecto-1) sin cambios.
- **Pasillo** (el caso de los 4,9 m): el de cada punto por delante se ensancha `ECTO_GUIA_PREVE` 6 m/s por segundo de
  camino que falta (lo que el coche aún puede moverse hasta allí), así que un desplazamiento o estrechamiento de la
  calzada empuja el borde poco a poco en lugar de saltar; y si por delante la franja ya no contiene la x de
  referencia, se busca la del centro del pasillo antes de caer a `limites` (más ancho, que escondía el estrechamiento
  tras una unión hasta tenerlo al lado).
- **Tráfico**, en dos capas: (1) `eg_tapa` busca el coche más cercano en el camino (a menos de `ECTO_GUIA_HUECO`
  2,8 m de lado, hasta donde se le alcanza en 1 s) y la guía suma volante (`ecto_guia_t.aparta`) hacia el lado con
  hueco dentro del pasillo; (2) sin hueco, o si el jugador gira hacia él, `traf_choques` no hace el choque mientras
  la guía actúa: el coche lo atraviesa, y sigue sin choque con ese coche (`eg_fant`) hasta que dejan de tocarse
  aunque la guía ya esté soltando (sin la separación de golpe de 3-10 m). Se eligió atravesar frente a apartar el
  tráfico porque no depende de que el otro tenga sitio (camiones, carriles llenos, uniones) ni toca la IA del tráfico.
- Medida (`-DREG_DIAG`, DIAGLOG, fuera de la entrega): "GUIA: empieza / suelta / fin ... salida max <cm> (al enganchar,
  en la suelta), muro <pasos>, trafico <choques>, atraviesa <coches>"; "ECTO: guia" pasa también a DIAGLOG (no lo lee
  ningún guion). `-DGUIA_ANTES` da el comportamiento de la 2.15.41 para comparar.

**DeLorean** (`comun/sfx.c` `sfx_vuela`, `vuelo_g`): con `bst.hover` y el coche en el aire (`bst.v.fase` != 0: vuelo
largo, apoyo o caída tras un golpe) el motor (las capas de acelerar y soltar, con las revoluciones) y el derrape bajan
a 0 en 6 cuadros (0,1 s), sin duck; al aterrizar suben en 12 cuadros (0,2 s); `pon_capa` para el canal en 0 y lo
arranca bajo (sin chasquido). Los efectos de DLSFX.DAT (estallido, ruedas, zumbido, aterrizaje) y el golpe siguen igual.

**.text**: 0xc7f44 -> 0xc7fe4 (+160 B; quedan 28 B), `.init` sigue en 0x8c0d8000. Compensado con DIAGLOG en cinco
registros informativos que no lee ningún guion ("ECTO: guia", "CHR: <fichero> (...K en RAM)", "C2CHUD: tipo",
"DECOR: ... repetidos", "COLI: huecos"). Ningún -Os nuevo.

### Comprobado (solo Flycast)

Guion `acel3.sh` (menú real, licencia nueva, ENTIRETY, OUTRUN, el coche por el carrusel): gas a fondo; el acelerón
(taxi y Firebird: suelta gas, freno 1,4 s, gas; Ecto-1: X cada 0,5 s para la caza) y, en cuanto empieza, el volante a
fondo 7 s, a la izquierda en los impares y a la derecha en los pares; PALM, LAKE y la etapa 3 (curvas, uniones,
estrechamientos y tráfico). Binarios de medida (REG_DIAG) del mismo código.

| | antes (2.15.41) | después |
|---|---|---|
| Taxi | 1 acelerón (GUIA_ANTES): 16,4 m fuera del pasillo, 111 pasos contra el muro | 12: 0 muro, 0 choques, 23 coches atravesados; fuera del pasillo ≤ 0,23 m (un paso), salvo 1 que enganchó con el coche ya 7,4 m fuera (vuelve a 8 m/s) |
| Firebird | 7 (GUIA_ANTES): 3,7-16,3 m fuera, 7-452 pasos de muro en todos, 1 choque con el tráfico (21 pasos) | 12: 1 paso de roce con el muro (sin golpe ni corte), 0 choques, 26 atravesados; ≤ 0,24 m |
| Ecto-1 | 2.15.34: hasta 4,9 m fuera, 4 de 12 chocaron con el tráfico | 17 (10 + 7 con el reintento de la franja): 0 choques, 11 atravesados; ≤ 0,40 m, salvo 2 que engancharon desde la arena (11,2 y 6,0 m fuera; 1 paso de muro al volver) |

Control de vuelta: el peso baja de 1 a 0 en 734 ms en todos (10 016 ms -> 10 750 ms; el Ecto-1, 10 000 -> 10 733).

DeLorean (PRUEBA_AUTO, PRUEBA_FICHA=10, PRUEBA_BOOST=3, vistas fijas 0 capó, 1 interior y 2 persecución; 11
despegues y 8 aterrizajes en total): "MOTOR: vuelo 1 g 83 / 66 / 49 / 33 / 16 / 0" en los 6 cuadros del despegue,
acelerar y soltar a 0 de 127 en todo el vuelo (DLSFX toca 3, 0, 1 y 2 como antes) y, tras "BOOST: aterriza", g 8, 16 ...
99, 100 en 12 cuadros. Lo mismo en las tres vistas.

Binario de entrega por el menú (Ecto-1, 7 cazas): arranque 592K, carrera OutRun 774K y 741K como poco; "VOZ: VOCES.DAT,
35 muestras"; ningún "Out of memory". `python3 -I -m pytest -q tools/pruebas`: 117 bien, 13 saltadas.

### No verificado

Consola real; el mando analógico (solo teclas); el acelerón del Firebird justo antes de un salto del turbo boost (la
guía sigue tras aterrizar si el turbo aún cae; no probado); OUTRUN2SP, COAST 2 COAST e INFARTO; el sonido escuchado
(Flycast con audio nulo: solo los volúmenes del registro); el "roce" de un paso del Firebird (no se ha identificado el
muro: sin golpe ni corte de la guía).

## Rev 2.15.43: polígonos mal estructurados, la limpieza de malla (solo Flycast)

Rama ecto7 desde 43c6c84 (2.15.42). Petición del usuario: «hay que corregir estética … del ecto 1 para que sea más fiel y
que no queden polígonos sueltos o mal estructurados». Solo datos y herramientas: el código C no cambia. El Firebird va
en otra rama.

### Inventario (datos_mod30)

Herramienta nueva, `tools/ecto1_malla.py COCHE11.DAT [COCHE11L.DAT] [--lista n] [--sin-vistas]`, sobre los triángulos
de las tiras que se dibujan (sin lo aditivo ni la pieza 13):
- **uniones**: triángulos sin área (dos esquinas en el mismo sitio, o las tres en línea a menos de `PLANO` = 20 µm): las
  uniones de tiras de `junta_tiras` y los giros de tira. No se dibujan y no cuentan;
- **degenerados**: área menor que `AREA_MIN` (2 mm²) o agujas (altura < 1,5 mm con el lado mayor ≥ 3 cm). Son los
  abanicos que deja la reducción y se ven como rayas o puntas sueltas al girar el coche;
- **aristas abiertas de la pintura** que no se apoyan en otra superficie (a más de `APOYO` = 6 mm) y que se ven desde las
  9 vistas de `ecto1_rendijas`. Las molduras, el equipo del techo y las piezas finas, que son de una cara, tienen el
  borde abierto por construcción y no cuentan.

| Defecto | Normal | Ligero | Dónde | Gravedad |
|---|---|---|---|---|
| Triángulos degenerados | 40 | 16 | la zaga (pilotos y paragolpes, z 2,55-2,67), el borde del techo sobre las puertas (y 1,05-1,09), la baliza trasera, el labio de los faros y el paso de rueda delantero, el canto bajo de las puertas | media: rayas y puntas de 1 a 2 píxeles que parpadean en el carrusel |
| Aristas abiertas de pintura a la vista | 495 | 505 | la mayoría, los bordes de los pasos de rueda y de los bajos (estribo, faldón de las aletas), donde la chapa acaba sobre el forro o el casco; unas 140 son grietas de 6 mm a 3 cm entre dos piezas reducidas por separado (aletas traseras, juntas de las puertas, paragolpes trasero) | baja: detrás está el casco blanco (0 huecos de 32 vistas) |
| Rendijas y manchas (`ecto1_rendijas`) | 86 (35 manchas, 51 rendijas) | – | casi todas son lo oscuro de verdad de la 2.15.41 (baca y equipo del techo, pasos de rueda) | baja |
| Flotantes / puerta | 0 / 0 | 0 en los 7 puntos de `RECORRIDO` / 0 | – | – |

### Cómo se cerró

- **Degenerados** (`ecto1_malla.aplana`, en `conv_ecto1.export` después de `pega` y otra vez antes de `junta_tiras`,
  para los que salen del cosido y de los rellenos): en cada triángulo degenerado, la esquina más cercana a la recta del
  lado opuesto se lleva a esa recta (sin recortar al segmento: en las agujas obtusas la esquina queda fuera), como mucho
  4 mm, y con ella todas las esquinas de la misma pieza en ese sitio (las tiras comparten vértices por posición, así que
  no se abre ninguna junta). El triángulo queda sin superficie y los vecinos se mueven menos de 4 mm. Normal: 56
  esquinas; ligero: 20. Resultado: **0 degenerados** en los dos.
- **Grietas entre piezas de chapa**: se probó un cosido después de la reducción (llevar cada vértice de una arista
  abierta sin apoyo al borde vecino de otra malla de chapa a menos de 2 cm). Bajaba las grietas de 141 a 122 pero los
  rellenos nuevos subían el normal a 10504 vértices (más que el tope de 10500), así que se dejó fuera. Las grietas siguen
  tapadas por el casco blanco, como en la 2.15.41.
- Pruebas nuevas en `tools/pruebas/test_ecto1.py`: `test_malla_sintetico` (sin datos: aguja, astilla, unión y
  triángulo en línea; las aristas abiertas de un cuadro; `aplana` mueve la esquina en las dos tiras que la comparten) y
  `test_malla` (con `ECTO1_DAT`: 0 degenerados en el normal y en el ligero, y como mucho 500 y 510 aristas abiertas de
  pintura a la vista, lo de ahora).

### Presupuestos y pruebas

| Modelo | Vértices | Mallas | Degenerados | Huecos | Flotantes |
|---|---|---|---|---|---|
| COCHE11.DAT (normal) | 10486 / 10500 | 1095 / 1100 | 0 (antes 40) | 0 de 32 | 0 |
| COCHE11L.DAT (ligero) | 7986 / 8000 | 995 / 1000 | 0 (antes 16) | 0 de 32 | 0 cerrado y en los 7 puntos de `RECORRIDO`; la puerta no atraviesa nada |

No cambian el blanco, BLOSTE-1, la piña del usuario, la caza (puerta corredera, asiento negro, arma, rayo), los
antiniebla ni la vista de capó.

### Datos

datos_mod32 (`cp -al` de datos_mod30; los dos COCHE11 se quitan con `rm` y se copian, y `retrocars.py` sustituye los
ficheros que escribe, así que datos_mod30 no cambia). Receta en datos_mod32.md5.txt. Regenerados dos veces con el mismo
md5: COCHE11.DAT 00160c2ebc54aaac48e4478fdd81a409 (426560 B), COCHE11L.DAT 6c3861d71251f7e8e6e75a5571cfd825
(356256 B).

### No hecho / lo que queda

- Lo de «más fiel» (silueta, frente, techo, franja y cromados) no se tocó: el modelo sigue siendo el kit del usuario
  convertido, y en esta revisión solo se limpió su malla. Siguen los límites de antes: la plataforma y las cajas del
  techo son bloques, el canal entre el capó y la aleta y los cantos laterales salen de la reducción, por la junta frontal
  del guardabarros se ve el forro negro, y la puerta corredera queda a 24,5 cm del costado.
- Unas 120-140 grietas de chapa (de 6 mm a 3 cm) con el casco blanco detrás; cerrarlas pide unos 20 vértices más de lo
  que da el presupuesto del normal.
- Consola real.
