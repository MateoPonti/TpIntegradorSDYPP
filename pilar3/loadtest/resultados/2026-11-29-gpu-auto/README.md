# Prefijo automático con GPU (punto 9a de la devolución del 29/11)

El 29/11, con la GTX 1050 Ti de la PC del grupo como único minero y el código de `a52ed11` desplegado en `tpi`
(gateway y agente con `next`/`renew`/`release` firmados, pool con el tiempo real de los últimos bloques).
Por `https://sdmer.dpdns.org`, modo `auto`, sin mineros CPU.

Carga: [`medir_gpu_auto.py`](../../medir_gpu_auto.py) manda una tx del génesis cada 1,1 s durante 10 minutos (por
debajo de la cuota de 60 por minuto) y anota el plan del pool cada 5 s. Después guarda cada bloque sellado.

- [`bloques.csv`](bloques.csv): índice, largo del prefijo, duración de armado a sellado (`duration_seconds` del
  bloque), tx, minero y hashrate con el que se armó.
- [`plan.csv`](plan.csv): prefijo elegido, hashrate, costo fuera del PoW, muestras y tx pendientes.

## Resultado

546 tx enviadas, todas aceptadas (ningún 429), en 61 bloques (835 a 895), en 656 s.

| Prefijo | Bloques | Mediana | Media | p90 |
|---:|---:|---:|---:|---:|
| 8 ceros | 51 | 4,5 s | 6,5 s | 15,3 s |
| 7 ceros | 9 | 0,8 s | 0,8 s | 1,1 s |
| 1 cero | 1 | 0,7 s | — | — |

- Con la GPU (~640 MH/s de mediana), el pool se queda en **8 ceros**: 16⁸ ÷ 640 MH/s ≈ 6,7 s esperados, y la media
  medida es 6,5 s. Los primeros bloques salen con 7 hasta que el pool junta hashrate real.
- **El sistema no se atrasa:** cada bloque lleva ~10 tx (una ventana de 10 s a ~1 tx/s), la mediana de tx
  pendientes fue 11 y el máximo 40, y no hubo bloques rearmados.
- El costo fuera del PoW (`block_overhead_seconds`) dio ~0 s en casi todas las muestras (0,7 y 1,9 s en algunas).
  Los ~14 s de punta a punta de la devolución ya no aparecen. El PoW es exponencial, así que hay bloques largos
  (10 de 51 pasaron los 10 s, el más largo 30,3 s), pero el promedio queda debajo de la ventana.
- Los tres bloques anteriores a la medición (832 a 834) tardaron 13 a 25 s: la GPU recién se conectaba y había
  60 tx acumuladas de la prueba de la cuota. No están en estos CSV.
