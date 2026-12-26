# Auditoría de renderizado

Historial de las revisiones de la rama antes del recorte al presupuesto de Dreamcast (2026-12-10). Las cifras de
bytes y vértices de abajo son de entonces; las vigentes están en docs/DELOREAN.md y docs/DELOREAN_PERFORMANCE.md. Las
carpetas privadas de revisión que se citan no forman parte del repositorio.

Los paneles grandes del STL comparten componentes con elementos pequeños. La primera reducción por celdas y colapso de aristas deformaba la zaga. La segunda aplica la reducción directamente sobre cada uno de los 23 componentes. El perfil del capó y el contorno de la zaga quedan más continuos en las vistas ortográficas. Para la aceptación falta reconstruir las superficies por panel y mantener los tabiques de las dos salidas al reducirlas para carrera.

Se proyectaron seis vistas del STL por componente texturizado. La cuantización utiliza RGB565, compresión VQ y un libro de 256 entradas. La primera captura de carrera mostró colores azul y verde en superficies grises. La cabecera ORD7 indicaba una sola entrada y el motor de Dreamcast desplazaba la dirección de la textura. Se corrigió el campo de tamaño y se igualó su interpretación en el visor. La repetición de la carrera recuperó los tonos neutros. La matrícula usa otra textura propia y permanece legible.

El reflejo del acero se limita a caras seleccionadas y reutiliza el mapa de entorno del disco del usuario. Hay transiciones de tono duras. El parabrisas, los pilotos segmentados y los accesorios traseros requieren separación de superficies y materiales. La captura en pista prevalece sobre la previsualización ortográfica para evaluar estos defectos.

## Revisión de la zaga con referencias 3D

La vista de persecución anterior mostraba una placa en el paragolpes, pilotos grises y grandes facetas atravesando las dos salidas. Se separó la tapa trasera por zonas antes de reducirla y se sustituyó el muestreo de centros de triángulo por el rasterizado de su superficie completa en el atlas. Un primer ensayo con cortes conservaba demasiados bordes y llegó a 2,5 MB. Se descartó para carrera.

Se reconstruyeron los costados y las lamas como superficies independientes a partir de las secciones del STL. Se añadió una textura de pilotos segmentados y se proyectaron sus apoyos sobre el modelo original y el reducido. El color de las lentes representa su estado diurno. La respuesta al freno necesita un ensayo y materiales conmutables. La matrícula quedó entre las ópticas. Para capó, techo y puertas se creó un mapa de reflejo satinado. La superficie del parabrisas sigue cuatro secciones medidas entre los largueros de la pieza delantera.

La carrocería y la cubierta de maquinaria conservan irregularidades de simplificación. Las pruebas de comparación se hacen con ambas versiones a 640 × 480 y con la misma cámara en PALM. La posición exacta dentro de la salida puede variar entre capturas.

El reactor de esta revisión se obtuvo intersectando la malla original con planos horizontales y muestreando su contorno en torno al eje. El modelo normal tiene 16 sectores por anillo y el ligero tiene 12. Se protegió así la silueta blanca central que se perdía al reducir toda la cubierta junta. En el frontal, una calandra y cuatro ópticas siguen cuatro alturas muestreadas sobre las mallas de alta y baja resolución. La reproducción tipográfica del emblema y la iluminación activa siguen pendientes de validación.

## Paneles estilizados

Se sustituyó la chapa lateral simplificada del STL por secciones transversales con una línea de cintura continua y pasos de rueda concéntricos a los pivotes. La separación de las puertas corta la moldura y los estribos tienen un retorno inferior propio. Las dos mitades del techo siguen el ancho del marco del parabrisas. Esta interpretación regulariza el acero visible en las fotos y conserva la batalla y los centros de rueda del modelo R2.

La cubierta trasera usa tiras independientes para el travesaño y los conductos. La tapa debajo de ellos tiene sus propios planos. Así se elimina la interpolación diagonal que unía cada tubo con el fondo. El relieve pequeño procede de la proyección superior del STL. El mazo lateral y la corredera del cristal tienen contornos independientes. La simplificación de herrajes, juntas y cableado sigue siendo visible a corta distancia.

## Acero satinado de la carrocería

Las tiras de acero de puertas, aletas y techo usan el material especular CEX2 tipo 2 disponible en el motor. Las normales siguen la curvatura longitudinal y la inclinación de cada sección. La moldura de goma, las juntas, el mazo exterior y los paragolpes conservan sus propios acabados. El capó comparte el mapa de reflejos. El mapa de reserva RGB565 tiene una franja clara de transición suave. En carrera, el motor puede usar el mapa de entorno de la etapa.

Se compararon las tiras de vértices y sus nodos con la revisión de paneles. Las coordenadas coinciden en ambos niveles de detalle. Hay 36 tiras reflectantes adicionales por modelo. El GLB lleva normales explícitas y un material de acero PBR para poder evaluar el cambio al girarlo. La iluminación del render de estudio difiere de la de Flycast.

### Habitáculo de Regreso al futuro II

Las fotografías de cabina aportadas orientan la posición relativa del aro respecto al cuadro, la visera acolchada, los tres módulos de tiempo, los instrumentos del acompañante y el recorrido del cableado. Las vistas conductor.png y acompanante.png proceden de la versión normal ORD7 exportada a GLB. El acompañante es un punto de inspección de Blender. El disco gdi-carrera ejecuta el diagnóstico con la vista interior fija. El disco gdi-retrocars usa el ejecutable original. El auditor mide 488256 bytes para el coche normal y 403296 para el ligero en el bloque de 507904 bytes.

En PALM, la primera captura de esta revisión dejó la regleta de pilotos sobre el horizonte. Se elevó y desplazó hacia el acompañante, según las vistas del marco superior. La prueba de cámara usa la copia de PARAM.DAT y el ejecutable de diagnóstico con la ficha 10.

### Encaje de la pareja de carrera

Con CHR1109.DAT y el motor de movimiento de comun/robot.c, el pelo llegaba a Y=1,152 m en el piloto y 1,138 m en la acompañante en la postura de conducción recta de la ficha 10. Ahora KT2 desplaza a ambos 105 mm abajo, 125 mm atrás y 40 mm hacia el exterior. Se ajustaron los cojines y respaldos del STL. El volante tiene una representación exterior para la vista en la que el port dibuja los personajes. En recta, la distancia vertical mínima medida entre los vértices superiores y los triángulos del techo es de 14 y 21 mm respectivamente. Hay vértices de las dos manos a 5 y 9 mm del eje del aro de radio de sección 15,5 mm.

La carpeta privada ocupantes contiene el modelo Blender con la pareja en una postura de carrera, dos vistas en corte y el GDI con el ejecutable original. La captura de Flycast en PALM usa el ejecutable de diagnóstico y una cámara exterior de inspección. El registro confirma la carga de CHR1109.DAT y 815 K de RAM libres en carrera.

### Márgenes exteriores de los ocupantes

La ficha 10 usaba gestos de descapotable. En recta prolongada el codo del piloto llegaba a cruzar la ventanilla unos 78 mm. En la celebración de meta se levantaban ambos. El perfil 15 comparte el movimiento de conducción MODC del modelo 11 y usa las reacciones de cupé. KIT_META_SENTADOS mantiene la postura de carrera al llegar a meta. Los anclajes KT2, las banquetas, la cámara y el volante se ajustaron conjuntamente.

Revisión privada margenes. La prueba reconstruye los vértices visibles de CHR1109 con comun/robot.c y los pesos originales, cuadro a cuadro. Comprueba el perfil exterior del techo, el lateral inclinado, el parabrisas, el límite trasero de cabina y los bajos. Los mínimos son distancias sobre los ejes locales, con los bajos muestreados a 2 mm. Las cifras se refieren al exterior del coche. Los revestimientos interiores pueden quedar más cerca.

En las variantes normal y ligera se probaron dirección, espera larga, dos reacciones de arcén, siete tipos de choque, impactos sucesivos, meta y tiempo agotado. El margen lateral mínimo fue de 93 mm para el piloto y 30 mm para la copiloto. El menor margen superior fue de unos 8 mm para la copiloto al agotarse el tiempo. Los ficheros medidas-COCHE10.txt y medidas-COCHE10L.txt detallan los cinco márgenes en milímetros por secuencia y personaje, en el orden indicado arriba. La captura en Flycast corresponde al ejecutable de diagnóstico. El GDI de entrega contiene el ejecutable original.
