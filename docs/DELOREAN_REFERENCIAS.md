# Referencias del DeLorean (DMC-12 de serie y equipo de Regreso al futuro II)

Uso: solo para mirar y medir. Ninguna imagen ni malla de estas fuentes está en el repositorio, en los datos ni en las
texturas: todo lo dibuja la herramienta (tools/conv_delorean.py y sus módulos delorean_*) o sale del STL del usuario.
Las etiquetas del juego no llevan marcas de la película ("DELOREAN DMC-12"; la matrícula es la pedida, BLOSTETIME).

## Medidas del DMC-12 (escala)

| Fuente | Para qué |
|---|---|
| [DMC DeLorean (Wikipedia)](https://Www.wikipedia.org/wiki/DMC_DeLorean) | Batalla 2.413 mm, alto 1.140 mm (1.961 con las puertas abiertas) |
| [auto-data.net, DMC-12 2.9 V6](https://www.auto-data.net/en/de-lorean-dmc-12-2.9-v6-145hp-28402) | Largo 4.267 mm, ancho 1.989 mm (con espejos) |
| [carsales.com.au, DMC-12 1981](https://www.carsales.com.au/research/delorean/dmc-12/1981/no-badge) | Batalla 2.408 mm, ancho 1.850 mm (carrocería) |
| [supercars.net, DeLorean DMC-12](https://www.supercars.net/blog/delorean-dmc-12) | Ancho 1.990 mm (contraste de la cota con espejos) |
| [deloreandirectory.com, especificaciones](https://www.deloreandirectory.com/specs/) | Contraste general de cotas y neumáticos |

Conclusión (docs/DELOREAN.md, "Escala"): batalla 2.408-2.413, largo 4.267, ancho 1.850 sin espejos, alto 1.140. El STL
del usuario queda a escala 1 dentro de un 4 % en todas.

## Configuración de Regreso al futuro II (carretera y vuelo)

| Fuente | Para qué |
|---|---|
| [DeLorean time machine (Wikipedia)](https://en.wikipedia.com/wiki/Jigawatt) | Equipo de la parte II: Mr. Fusion sustituye al reactor, conversión de vuelo con las ruedas que giran hacia abajo |
| [Hover conversion (wiki de aficionados)](https://backtothefuture.fandom.com/wiki/Hover_conversion?oldid=9106) | Las ruedas giran 90 grados hacia el suelo para el vuelo (el plegado de `coche_anima_matrices`) |
| [The Henry Ford: Back to the Future Part II](https://www.thehenryford.org/collections/explore/articles/back-to-the-future-part-ii-past-visions-of-a-present-future) | Contexto del coche de 2015: vuelo y Mr. Fusion |
| [Hot Toys / Sideshow, DeLorean a escala](https://www.sideshow.com/collectibles/back-to-the-future-delorean-time-machine-hot-toys-910430) | Descripción de los conductos traseros de refrigeración y del equipo de la zaga |
| [Welly BTTF II, modo vuelo (reseña)](https://spencer1984.com/review/welly-back-to-the-future-2.php) | Postura de las ruedas plegadas vista de lado y desde atrás |
| [Interesting Engineering, DeLorean "liftoff"](https://interestingengineering.com/photo-story/delorean-back-to-the-future-liftoff) | Proporción de las ruedas plegadas frente a la carrocería |

## Modelos 3D de aficionados consultados en la rama (sin usar sus mallas ni texturas)

- [y-Hiyori, delorean-time-machine (revisión e9a05cc)](https://github.com/y-Hiyori/delorean-time-machine/tree/e9a05cc80f6e76eafbc1a3a3f772d0c05b8355e5):
  separación en el GLB de marco, lamas y tapa de cada salida trasera, carcasa y base de Mr. Fusion, ópticas y acero.
  Sirvió para decidir qué va en geometría propia a la distancia de persecución.
- [ForrestGimp, vista trasera KeyShotXR](https://github.com/ForrestGimp/ForrestGimp.github.io/blob/e49dfa447e59dedc6dbddf06795cffa1e6fdf5dc/Delorean%2056-Hover2.314/0_15.png):
  dos bocas separadas, lamas que sobresalen y un tabique vertical en cada boca (en vuelo).

Medido en el STL propio: caras exteriores de las salidas a 0,202 y 0,519 del plano central, tabique a 0,36; matrícula
en la banda de los pilotos; Mr. Fusion centrado en z = 1,539, de 1,087 a 1,374 m.

## Fotos del usuario (no están en el repositorio)

Exterior tres cuartos delantero (reflejo del acero, junta negra longitudinal, ventanilla pequeña, cuatro faros, llanta
radial, cable sobre el arco delantero), trasera en carretera y de exposición (dos salidas negras trapezoidales con
tabiques, pilotos segmentados), Mr. Fusion, cabina (volante de tres radios, circuitos temporales con tres filas rojo /
verde / ámbar, teclado, palanca), asientos y mamparo con el condensador, réplica nocturna con la puerta abierta. Todas
en configuración de carretera.

## Fotos del usuario de la ronda 2 (no están en el repositorio)

Doce imágenes: trasera en carretera, tres cuartos trasero sobre fondo blanco, render trasero con puertas abiertas y
pilotos encendidos, conducto lateral iluminado en azul, laterales izquierdo y derecho, frontal (cuatro faros cuadrados,
rejilla negra, paragolpes plateado), un cartel con los pilotos encendidos, un render en vuelo (ruedas horizontales con
impulsores cian y tiras cian), una vista cenital, una maqueta flotante y una infografía. Se usaron para el tono del acero,
el conducto lateral, la llanta de turbina, los colores de las luces y la postura de las ruedas en vuelo. Nada de ellas
se ha copiado: todo lo dibuja la herramienta.

## Interior del DMC-12 (ronda 4)

| Fuente | Para qué |
|---|---|
| [DMC DeLorean (Wikipedia)](https://Www.wikipedia.org/wiki/DMC_DeLorean) | Parabrisas muy tumbado, cabina baja |
| [Silodrome, guía del DMC-12](https://silodrome.com/delorean-dmc-12-buying-guide/) | Disposición de la cabina |
| [classiccars.com, DMC-12 de 1981](https://classiccars.com/listings/view/1388776/1981-delorean-dmc-12-for-sale-in-morgantown-pennsylvania-19543) | Cuadro elevado sobre el volante, parasoles |

Ninguna da la cota de los montantes ni del retrovisor: sus medidas salen de la luna del STL (la misma del exterior).

## Material del usuario de la ronda 5 (no esta en el repositorio)

Fotos del exterior y de la zaga (pilotos por celdas, salidas de la zaga) y un video del vuelo: solo como referencia
(nada se usa tal cual como textura). Del video: bajo las ruedas plegadas, luces claras; en vuelo, las salidas de la zaga
brillan en ambar. El fichero de efectos (55,4 s) da los cuatro sonidos de DLSFX.DAT y el de 395 s, la cancion de la
tarjeta 16 (MUS74/MUS75); ninguno va al repositorio.

