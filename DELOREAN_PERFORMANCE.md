# Coste medido

| Modelo | Bytes DAT | Triángulos con área | Tiras | Vértices almacenados | Bytes de texturas |
|---|---:|---:|---:|---:|---:|
| DeLorean | 482496 | 7846 | 2184 | 12367 | 88064 |
| DeLorean ligero | 346016 | 4718 | 1440 | 7751 | 88064 |
| Ferrari 512 BB | 578976 | 8331 | 1726 | 13005 | 156928 |
| Crazy Taxi | 185696 | 2572 | 499 | 3690 | 79872 |
| Firebird | 468672 | 7103 | 1083 | 10019 | 135552 |

El contador recorre las tiras de cada DAT y descarta triángulos de área cero. La suma de vértices almacenados incluye los repetidos para mantener las tiras. Los bytes de textura representan datos empaquetados. La paridad de tiempo por cuadro y el mínimo de memoria durante una ruta completa quedan pendientes.

En Flycast, con el ejecutable de diagnóstico y la última malla, el registro indica 524 K de RAM libre en arranque y menú, y 822 K al iniciar la carrera de PALM. En ambos puntos el mayor bloque continuo indicado en la cima es de 273 K. Tras cargar cada modelo, el motor informa de 1738 K de VRAM libre. Son medidas puntuales de esta compilación. Queda por medir el mínimo con las voces del ejecutable original y durante la transición entre etapas.
