# Comparación de 4 y 8 mineros CPU

Carga: 1000 tx; prefijo fijo `0000000`; fragmentación 10.0 %. 10 corridas por punto.

Speedup confirmado (8/4): **2.823×** frente al ideal de 2×; eficiencia: **141.2 %**.

![Ingesta y confirmación](escalado.png)

`bench.py` mide ingesta (HTTP 202). Confirmación cuenta tx de usuario en bloques sellados y divide por el tiempo desde la primera admisión hasta el último sello. Los premios y el génesis no cuentan.

Interpretar junto a métricas: ventana fija de 10 s, un bloque en minado a la vez y sellado secuencial pueden limitar el escalado. Estos son factores a investigar, no causas demostradas por el gráfico. Completar el informe con CPU/RAM, imágenes desplegadas, relojes, métricas y limitaciones observadas.

## Análisis (29/11/2026, por `https://sdmer.dpdns.org`, 10 corridas por punto)

Mismas condiciones que el 27/11 (1.000 tx, prefijo fijo 7, fragmentación 10 %, KEDA en pausa, sin GPU), con el
código de `a52ed11` desplegado (agentes firmados). `escalado.sh` subió la cuota del génesis durante la medición
y la restauró al salir. Las 20 corridas confirmaron sus 1.000 tx (20.000 de 20.000, sin errores HTTP).

| Mineros CPU | Confirmado por corrida (tx/s) | Mediana | Ingesta (mediana) | Hashrate del pool (mediana, Loki) |
|---:|---|---:|---:|---:|
| 4 | 3,3 · 5,6 · 3,9 · 19,6 · 3,7 · 5,2 · 4,9 · 8,3 · 9,6 · 3,6 | 5,0 | 116,5 | 3,12 MH/s |
| 8 | 28,2 · 36,4 · 13,3 · 27,8 · 7,2 · 14,9 · 10,5 · 36,7 · 5,6 · 12,5 | 14,1 | 117,7 | 6,33 MH/s |

- **Duplicar los mineros duplicó el hashrate** (6,33 ÷ 3,12 = 2,03×). El hashrate sale de los logs del pool
  (`plan publicado`) con el prefijo de la medición: 392 muestras con 4 pods y 154 con 8.
- **El 2,8× de las tx confirmadas no es un speedup real:** no puede superar al del hashrate. Con prefijo 7 hay que
  probar 16⁷ ≈ 268 M nonces en promedio (~86 s con 4 pods y ~42 s con 8), y 1.000 tx entran en 1 o 2 ventanas,
  así que cada corrida depende de 1 o 2 bloques con tiempo exponencial. Con 10 corridas el rango sigue siendo
  enorme (3,3 a 19,6 y 5,6 a 36,7) y se solapa. Lo esperable es ~2×.
- **La ingesta no depende de los mineros** (~117 tx/s con 4 y con 8): la limita el ida y vuelta por Cloudflare.
- **Diferencia con el 27/11:** ese día 4 pods daban ~6,4 MH/s, y hoy 3,1. La PC no estaba libre: durante las
  corridas con 4 pods corrían también la transcripción y el render del video y un juego; durante las de 8, un
  render. El hashrate medido ya incluye ese efecto, pero la comparación entre los dos puntos no es en
  condiciones idénticas.
- Para cuantificar el speedup del minado haría falta medir el hashrate (como acá) o muchas más corridas por
  punto, no el throughput confirmado de pocas corridas.
