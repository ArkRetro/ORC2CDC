# Integración del DeLorean de Regreso al Futuro en Retrocars

El resultado buscado es un coche seleccionable y conducible, reconocible desde la cámara de persecución y desde el asiento del conductor. La referencia de compatibilidad es el GDI aportado por el usuario. Ya arranca en Flycast y contiene el taxi y el Firebird. El registro identifica la compilación KITT como 2026-12-08h. Antes de sustituir su ejecutable, hay que comprobar que el código fuente reproduce las funciones de esa compilación.

## 1. Identificar y medir el coche

Reunir el STL montado y las referencias de exterior e interior. Registrar qué versión cinematográfica muestran y asociar cada detalle visible a una vista. El equipo trasero, las ruedas y los dispositivos del habitáculo cambian entre versiones. Si una pieza importante queda oculta en todas las fotos y falta en el STL, marcarla como pendiente y pedir esa vista antes de modelarla.

Conservar la malla original. En una copia, inventariar componentes, medir batalla, vías, diámetros de rueda y posición de los ejes. Contrastar las medidas con una dimensión documentada del vehículo y aplicar una escala uniforme. Un STL carece de unidades y puede traer piezas de impresión fusionadas. Aceptar la orientación y la escala al superponer frontal, perfil y trasera sobre referencias con perspectiva comparable. Guardar esas vistas para comparar las sucesivas reducciones.

## 2. Elegir la ficha y preparar un donante

Leer la correspondencia de fichas de MENU.DAT y COCHES.DAT. El conversor actual sustituye una ficha y hereda su física, motor y tacómetro. Acordar qué vehículo puede sustituirse, conservando el taxi de la ficha 7 y el Firebird de la 12. Añadir una ficha adicional requiere ampliar el menú, el salón y las tablas que usan el número de vehículos.

Guardar los DAT de esa ficha, su variante ligera, PARAM.DAT y las entradas de menú en una carpeta donante. Tomar capturas del coche de referencia en selección, persecución y cámara interior. Registrar memoria y rendimiento en un tramo reproducible. Trabajar en una copia de los datos extraídos.

## 3. Construir el exterior y el habitáculo

- Separar carrocería, ruedas, cristales, luces y equipo de la máquina del tiempo. Preservar el contorno del morro, los pasos de rueda, el perfil de las puertas y la silueta trasera al reducir geometría. Mantener en malla los elementos que sobresalen en la vista de persecución. Pasar fijaciones y cables finos a textura cuando su relieve deje de distinguirse a 640 × 480.
- Alinear cada rueda con su centro medido y el punto de contacto. Reutilizar la animación de dirección, giro y suspensión del port. Contrastar el dibujo de las llantas y las dimensiones delanteras y traseras con las fotos. Revisar a máximo giro y con la suspensión comprimida.
- Construir la vista de conducción desde el punto de ojo de CAM1. Ajustar volante, cuadro, circuitos temporales, consola y posición de los ocupantes usando las referencias. Comprobar qué detalles quedan legibles a resolución nativa. Guardar una captura desde el asiento además del render de la malla.
- Dar al acero un cepillado orientado por panel y ajustar el reflejo con el mapa de entorno que usa el motor. Separar goma, acero y rejillas por su respuesta a la luz. Usar opacos para la carrocería, recorte para huecos cuando convenga y translucidez para los cristales. Revisar su orden desde dentro y desde fuera, con luz diurna, en túnel y al frenar.

## 4. Convertir y ajustar al hardware

Adaptar las rutinas comunes de tools/conv_stl_coche.py para obtener un perfil propio. El conversor está especializado en el Firebird y genera detalles de KITT. Revisar el interior, el escáner, las luces, los materiales y las banderas de salto y acelerón antes de usar su salida. Exportar las variantes normal y ligera en ORD7 con extensión DAT, bloque CEX2, pivotes ANI1 y sombras coherentes con el contorno del DeLorean.

Como referencia medida, el Firebird ocupa 468.672 bytes en el modelo normal y 404.256 en el ligero. Estas cifras miden archivos. Para evaluar el coste real en PowerVR, registrar bytes de texturas residentes, vértices enviados, tiras, memoria libre de vídeo y uso de los búferes del acelerador de teselas. Medir en la misma escena con ambos coches, también durante el solapamiento de etapa y bifurcación. Probar VQ en superficies grandes y mantener legibles los instrumentos y rótulos pequeños. Reducir primero el detalle invisible en la cámara que causa la sobrecarga.

Ejecutar tools/validate_delorean.py sobre los dos DAT exportados. Revisa rangos de malla, texturas, valores finitos y cuatro pivotes de rueda distintos. Después, inspeccionar normales, escala, contactos, sombras y cambio de detalle en el motor.

## 5. Integrar selección, conducción y disco

Actualizar nombre, imagen de selección, salón y opciones de color de la ficha acordada. Probar la compra y la selección tras recargar la VMU. Comprobar tacómetro, marchas, sonido, colisiones y cámara. Para calibrar el manejo, registrar aceleración, frenada y respuesta en curva del donante bajo entradas repetibles. Ajustar el DeLorean a partir de datos documentados de su versión y volver a medir con el mismo ensayo. Identificar explícitamente los ajustes de jugabilidad que se decida conservar.

Hacer primero un GDI de control reempaquetado con el ejecutable del disco y probar su arranque. Para una integración solo de datos, usar ese mismo ejecutable con una copia de los recursos y los DAT sustituidos. tools/gdi.py acepta la carpeta de salida, --bin, --ip y --datos. Extraer IP.BIN de los primeros 16 sectores de 2048 bytes de track03.iso y pasar 1ST_READ.BIN por separado de la carpeta de datos. Si hacen falta cambios de motor, compilar el ELF con KallistiOS y generar el disco con tools/mkgdi.py. Guardar el GDI candidato en un directorio distinto junto con la ficha, versiones de entrada y lista de archivos cambiados.

## 6. Aceptación

| Prueba | Evidencia para aceptar |
|---|---|
| Fidelidad | Capturas de selección, frontal, perfil, trasera y puesto de conducción emparejadas con las referencias. Revisar proporciones, equipo trasero, llantas e instrumentos con el usuario. |
| Animación y luces | Vídeo de giro, frenada y paso por túnel. Las ruedas apoyan sin atravesar aletas, los pilotos responden al freno y la sombra sigue al coche. |
| Carrera y memoria | Repetir salida, derrape, choque, bifurcación, meta y reintento. Comparar registros de RAM, VRAM, vértices y tiempos con el donante en las mismas condiciones. Comprobar que la carga mantiene los recursos de sonido del GDI base. |
| Compatibilidad | Arrancar el GDI final en Flycast y conducir el DeLorean. Verificar selección y carrera del taxi y el Firebird. Repetir el tramo de mayor carga en Dreamcast real con GDEMU cuando esté disponible y registrar por separado el resultado. |

## Punto de partida en el entorno

El disco base está en /workspace/retrocars/disc y sus recursos extraídos en /workspace/retrocars/contenido. Las herramientas de compilación y Flycast están en /workspace/orc2cdc-sdk. El STL montado está extraído en /workspace/retrocars/delorean/DeLorean_montado_R2.stl. El ZIP pasó la comprobación de integridad. La malla binaria tiene 3.337.142 triángulos y dimensiones X × Y × Z de 1,922 × 1,382 × 4,479 unidades. El eje largo es Z. Confirmar escala y sentido del morro antes de usar el conversor del Firebird, que espera longitud en Y y altura en Z. El paquete contiene únicamente el STL. Las referencias fotográficas recibidas se identifican en DELOREAN_REFERENCIAS.md. La comparación final con las cámaras del juego sigue pendiente.
