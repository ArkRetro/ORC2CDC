# Estado de integración

La rama feature/retrocars-delorean contiene el conversor R2, el horneado de texturas, el visor ortográfico, el auditor ORD7 y el empaquetador de GDI. El prototipo ocupa la ficha 10 del Ferrari 512 BB. La conducción y los instrumentos heredados de esa ficha requieren calibración.

La carpeta privada /workspace/retrocars/delorean contiene el STL original, los 23 componentes, el maestro Blender y una exportación GLB de alta resolución. Los dos últimos archivos conservan la geometría fuente. Su acabado artístico sigue pendiente. En diagnostico están los dos DAT nativos, MENU.DAT, la maqueta del selector, las vistas ortográficas, los registros de Flycast y los dos discos. El directorio entrega contiene el disco con el ejecutable original y sus volúmenes ZIP.

El próximo trabajo artístico está en la zaga y los paneles de acero. Revisar la colocación del equipo trasero contra las fotos, separar sus materiales y hacer retopología local dirigida desde la cámara de persecución. La fidelidad estática sigue abierta. El habitáculo, el Salón y el vuelo requieren más desarrollo. Para los cambios de motor falta identificar el árbol fuente exacto del ejecutable KITT 2026-12-08h aportado. La prueba en Dreamcast física sigue pendiente.

La revisión visual más reciente está en /workspace/retrocars/delorean/revision-3d. Contiene las ópticas proyectadas sobre la carrocería, el frontal con cuatro faros, la matrícula entre los pilotos, las dos salidas con lamas propias, Mr. Fusion reconstruido por secciones y el parabrisas. El GLB y el fichero Blender de esta carpeta muestran el modelo normal de juego. El maestro de alta resolución continúa en el directorio superior. El render de persecución y las vistas laterales aún muestran facetas en aletas y cubierta trasera.

La revisión estilizada para inspección se encuentra en /workspace/retrocars/delorean/revision-paneles. Incluye las dos variantes ORD7, una hoja ortográfica, el GLB del coche montado, el mismo modelo reabierto en Blender y el GDI privado de prueba. Los laterales, estribos, capota y cubierta del motor tienen superficies propias. El perfil del neumático y el dibujo radial de la llanta derivan de la pieza original. La evaluación del parecido cinematográfico permanece abierta.

La revisión de acero conserva la geometría aprobada y está en /workspace/retrocars/delorean/revision-acero. El diagnóstico de Flycast cargó el normal y el ligero y llegó a la salida en PALM con 815 K de RAM libre. Los modelos requieren 488544 y 384800 bytes del bloque fijo de 507904 bytes. El GDI destinado a revisión conserva el ejecutable original del usuario.

El habitáculo de la ficha 10 está en /workspace/retrocars/delorean/revision-cabina-detalle. El volante usa su pivote ANI1 y la columna forma parte del salpicadero. Los moldurados, los mazos de cables y la caja de la consola tienen geometría propia. Los instrumentos, el teclado y el panel superior comparten un atlas VQ de 512 × 512. Las fechas y las luces son estáticas. tools/delorean_camara.py sitúa el ojo del conductor del modelo 11 en la copia de PARAM.DAT que acompaña al disco de esta revisión.

En la revisión privada parabrisas-limpio se retiró la regleta de pilotos que se proyectaba sobre el cristal. La ficha 10 normal y ligera se generan sin esa pieza.

La revisión ocupantes ajusta asientos y volante a la pareja nativa de carrera. Los personajes se cargan desde los CHR del port y conservan su animación. Los modelos normal y ligero requieren 494400 y 407904 bytes del bloque fijo. La inspección visual y las mediciones se documentan en DELOREAN_RENDER_AUDIT.md.

La revisión privada margenes sustituye el perfil de animaciones de descapotable por el del cupé 15 y mantiene sentada a la pareja en meta. El informe de render recoge la prueba dinámica de la pareja CHR1109 contra los márgenes de las dos variantes del coche.

La revisión privada vuelo incorpora el plegado matricial de las cuatro ruedas, el crucero de un segundo y los testigos activos del salpicadero. Su GDI jugable contiene un 1ST_READ.BIN compilado desde esta rama para interpretar la bandera KIT_DELOREAN. El GDI anterior con el ejecutable aportado está en margenes. Ambos usan los datos privados del port. El ensayo del vuelo se describe en DELOREAN_TESTS.md.
