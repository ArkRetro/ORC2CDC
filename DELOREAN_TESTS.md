# Pruebas reproducibles

Desde la raíz, con NumPy, Pillow, SciPy y fast-simplification instalados, definir STL como la ruta al ensamblaje R2, BASE como el directorio de datos extraídos y OUT como un directorio de trabajo separado.

```sh
OPENBLAS_NUM_THREADS=1 python tools/conv_delorean.py "$STL" "$BASE/COCHE10.DAT" "$OUT"
python tools/validate_delorean.py "$OUT/COCHE10.DAT" "$OUT/COCHE10L.DAT"
python tools/audita_coche_ord7.py "$OUT/COCHE10.DAT" "$BASE/COCHE10.DAT"
python tools/visor_coche_ord7.py "$OUT/COCHE10.DAT" "$OUT/vistas.png"
python tools/menu_coche.py "$BASE/MENU.DAT" "$OUT" --ficha 10 --nombre DELOREAN --color-fijo
```

Para reproducir el parche, copiar los recursos base a un directorio nuevo DATOS sin el ejecutable, sustituir allí los dos DAT del coche y MENU.DAT, y extraer IP.BIN de los primeros 16 sectores de 2048 bytes de track03.iso. Lanzar las siguientes órdenes.

```sh
python tools/gdi.py "$OUT/gdi" --bin "$BASE/1ST_READ.BIN" --ip "$OUT/IP.BIN" --datos "$DATOS"
python tools/zip_gdi.py "$OUT/gdi/disc.gdi" "$OUT/entrega"
```

Para observar la salida automática en PALM se usó un ejecutable de diagnóstico compilado con PRUEBA_AUTO, PRUEBA_FICHA=10, PRUEBA_SIN_TIEMPO y DIAG_VTX. El registro identifica el modelo 11 y confirma la carga del DAT ligero durante la carrera. El GDI destinado a revisión privada lleva el ejecutable del usuario.

Pendientes de ensayo en la versión de distribución: selección manual, Salón, vuelta completa, cámaras, colisiones, bifurcación, meta, reintento y comparación en consola. La medida del arranque en PALM cubre solo el comienzo de la etapa.

En la revisión con referencias 3D se volvió a ejecutar el validador para los dos DAT. El modelo normal se exportó con tools/delorean_glb.py y se abrió en Blender 4.3.2 para comprobar que contiene la carrocería y cuatro objetos de rueda con pivotes independientes. El GLB ofrece una previsualización estática de los materiales horneados. El reflejo dinámico se evalúa en Flycast. El ZIP de entrega se comprobó por CRC y se verificó la concatenación de los siete volúmenes frente al ZIP completo.
