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

### Vuelo del DeLorean

El GDI jugable de vuelo se genera con la compilación normal de demo/demo.elf y los dos ORD7 de la ficha 10. En OutRun, derrapar por encima de 60 km/h y con al menos 8,4 grados de deriva carga la barra. Una vez llena, salir del derrape, enderezar el coche y pulsar X en una recta autorizada a partir de 100 km/h. El port elige B cuando la configuración ya asigna X y deja B libre. La reserva de zona incluye el segundo de crucero, el descenso y el margen para librar tráfico.

Los canales KIT1 120 a 125 encienden los seis testigos de energía. El 126 indica permiso de despegue y el 127 ilumina el testigo de vuelo, las tres ramas del condensador y los bujes en función de la altura. Los pilotos del teclado utilizan los canales lentos 112 a 114. La posición de las ruedas en carretera deriva de la suspensión, la dirección y su velocidad angular. En vuelo se añade una rotación local en Z por rueda y buje, con signo opuesto por lado y recorrido de 90 grados. El plegado empieza a 10 cm de altura y termina a 1,40 m, y se invierte al descender.

La prueba exterior de Flycast usa PRUEBA_AUTO, PRUEBA_FICHA=10, PRUEBA_SIN_TIEMPO, PRUEBA_BOOST=71 y PRUEBA_BOOST_LADO=7. El guion precarga la barra y coloca un autobús de 3,20 m. En un segundo ensayo, PRUEBA_BOOST=34, la carga procede del derrape real de la simulación. El registro pasó del 0,8 % al 15 % entre los metros 320 y 394 de PALM. La prueba interior usa PRUEBA_BOOST=67 y PRUEBA_VISTA=1 con PRUEBA_VISTA_FIJA. Ninguna de esas opciones se usa en la compilación de entrega.

El banco de pruebas de boost incluye la duración del crucero, el mantenimiento de velocidad y una caída interrumpida por choque. Desde tools/pruebas se ejecuta con python -m unittest test_boost.
