# Auditoría de renderizado

Los paneles grandes del STL comparten componentes con elementos pequeños. La primera reducción por celdas y colapso de aristas deformaba la zaga. La segunda aplica la reducción directamente sobre cada uno de los 23 componentes. El perfil del capó y el contorno de la zaga quedan más continuos en las vistas ortográficas. Para la aceptación falta reconstruir las superficies por panel y mantener los tabiques de las dos salidas al reducirlas para carrera.

Se proyectaron seis vistas del STL por componente texturizado. La cuantización utiliza RGB565, compresión VQ y un libro de 256 entradas. La primera captura de carrera mostró colores azul y verde en superficies grises. La cabecera ORD7 indicaba una sola entrada y el motor de Dreamcast desplazaba la dirección de la textura. Se corrigió el campo de tamaño y se igualó su interpretación en el visor. La repetición de la carrera recuperó los tonos neutros. La matrícula usa otra textura propia y permanece legible.

El reflejo del acero se limita a caras seleccionadas y reutiliza el mapa de entorno del disco del usuario. Hay transiciones de tono duras. El parabrisas, los pilotos segmentados y los accesorios traseros requieren separación de superficies y materiales. La captura en pista prevalece sobre la previsualización ortográfica para evaluar estos defectos.
