# MADRID DREAM (etapa propia de RetroCars)

Etapa de 5,40 km hecha entera por codigo (de dia; la de noche esta pendiente). No sustituye a ninguna.

- `tools/madrid.py datos/ [salida/]`: escribe SEG66.DAT, COL66.DAT, BK900.DAT (la meta) y anade el arbol 400 a CURSO.DAT
  y el trafico a TAPD.DAT. `PVS=0` se salta la visibilidad precalculada (unos 270 s) para las pruebas.
- `tools/madrid_traza.py`: trazado (planta, rasante y anchos). `tools/madrid_mon.py`: monumentos. `tools/madrid_tex.py`:
  texturas propias, dibujadas por codigo.
- Asfalto, bordillos, vallas, flechas, senales, publico, arboles, tunel y cielo salen de las etapas del disco de quien la
  genera: aqui no va ninguna textura. Las fotos de Madrid se usaron solo de referencia y no estan en el repositorio.

## Motor
- `demo/coli.c`: la palabra 10 de COL1 (0 en las del original) corre la rejilla de colision en z: la etapa pasa de los
  3072 m. Con 0 no cambia nada.
- `demo/main.c`: "FACIL" solo sale si la etapa tiene bifurcacion; el arbol 400 no entra en las tablas de records.
- `comun/menu.c`: provisional, X en el tablero de cursos de OUTRUN.

## Medidas de referencia (Wikipedia en espanol)
Puerta de Alcala 43,97 x 21,95 m; Telefonica 89,3 m; Edificio Espana 117 m; Torre de Madrid 128 m sin antena; Almudena,
torres de 60 m y cupula de 73; Puerta de Europa 114 m y 15 grados; Cristal 249, Moeve 248, PwC 236, Emperador 224 y
Caleido 181 m. Las Cuatro Torres y Caleido van en arco en la meta (en Madrid estan en fila) para que se vean al acabar.

## Comprobado
Solo en Flycast: recorrido entero con el piloto automatico (1'02"), trafico, meta y seleccion por el menu; `test_madrid.py`.
**Sin comprobar**: la consola de verdad y los cuadros por segundo. La etapa no cabe todavia en el disco de RetroCars
(faltan unos 2 MB) ni esta en el programa de Windows.
