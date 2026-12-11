# Registro del DeLorean

1. Extracción del STL multivolumen e inventario del ensamblaje R2 (23 componentes).
2. Conversión a ORD7 y CEX2 para la ficha 10, con dos niveles de detalle, cuatro pivotes de rueda, sombra derivada del modelo y matrícula BLOSTETIME.
3. Rótulo de la ficha en MENU.DAT; disco de diagnóstico.
4. Captura en Flycast, corrección de la dirección del libro VQ y nueva prueba en PALM.
5. Simplificación directa por componente.
6. Zaga revisada contra referencias 3D de aficionados (sin usar sus mallas ni texturas): conductos, Mr. Fusion, pilotos, faros, calandra, acero y parabrisas.
7. Paneles por secciones, habitáculo con instrumentos, encaje de la pareja de carrera, márgenes de los ocupantes, vuelo con crucero de 1 s y ruedas que se pliegan, testigos activos.
8. (2026-12-10) Presupuesto de Dreamcast: ligero 11978 -> 7972 vértices y 1264 -> 900 mallas, normal 14693 -> 10329 y 1516 -> 1000, texturas 224 -> 88 KB, bloque fijo 97 % -> 69 %. Habitáculo de la vista 1 solo en el ligero, una textura para las cuatro ruedas, menos lados en tubos y arcos, unión de tiras. Crucero del salto solo si la zona da para él (si no, el salto del Firebird). Alto del coche en la cola KT2. Rótulo TURBO BOOST y color fijo, que faltaban. Menú y Salón ("DELOREAN DMC-12"; la ficha 10 es la del 328 GTS). Fuentes del paquete (tools/fuentes.py), `python3 -I`, documentos a docs/.
9. (2026-12-10, ronda 2) Acero gris medio (pintura, reflejo y atlas), conducto lateral, llantas de turbina, luces de freno / noche / faros aditivas, testigo de freno en el salpicadero, brillos cian del vuelo (tiras, conducto, impulsores), pilotos interiores siempre vivos, antebrazos y manos en el volante, suelo y mamparo de la cabina. Hover Conversion: barra con derrape y rebufo, rótulo "HOVER CONVERSION", vuelo de 20 s siguiendo la carretera con la altura de VUELO.DAT (nuevo, tools/salto_zonas.py --vuelo) y ruedas que se pliegan y despliegan en 0,7 s; aterriza antes de cada unión. Sin el crucero de la ronda 1.
10. (2026-12-11, ronda 5) Juntas de las puertas tapadas, astillas del STL fuera, capo liso, acero frio con mas reflejo, pilotos de freno por celdas, turbinas de la zaga en vuelo; DLSFX.DAT (despegue, zumbido, aterrizaje, estallido); tarjeta 16 de musica; vuelo largo pilotable con la fisica de carretera (derrape, muros del pasillo, sin rebufo) y despegue en curva.
