# 100.000 tx por Cloudflare con los logs de acceso de Traefik (punto 9b de la devolución del 29/11)

29/11/2026, 21:35:25 a 21:50:08 UTC, por `https://sdmer.dpdns.org`, con
[`trace_bench.py`](../../trace_bench.py) (envuelve el `bench.py` de la cátedra sin cambiarlo y anota cada pedido
fallido con hora UTC, status y Ray ID). `--bulks 100000 --repeat 1 --concurrency 32`. Durante la corrida la cuota
del génesis se subió a 1.000.000 por minuto (`bench.py` manda todo desde una IP) y después se volvió a 60
(comprobado: la tx 61 da 429).

- [`resultados.csv`](resultados.csv): salida de `bench.py`.
- [`errores-http.jsonl`](errores-http.jsonl): los 27 pedidos que `bench.py` contó como error.

## Resultado

| Aceptadas según `bench.py` | Errores | Ingesta | p50 | p95 | p99 |
|---:|---:|---:|---:|---:|---:|
| 99.973 | 27 | 120,5 tx/s | 259 ms | 290 ms | 383 ms |

**Los 27 errores son un solo evento.** Todos son timeout del cliente (10 s, sin respuesta, por eso sin Ray ID) y
todos salieron a las **21:36:20 UTC**: 27 de los 32 pedidos en paralelo quedaron trabados a la vez.

**El trabón no fue de nuestro sistema.** Las tx aceptadas por segundo (campo `ts` de cada tx en
la cadena, dato exacto) bajaron de ~123 a **12–20 por segundo entre 21:36:22 y 21:36:30**: son los ~5 pedidos
en paralelo que no se trabaron. En Loki, los logs de acceso de Traefik de esos segundos muestran lo mismo: los
pedidos que sí llegaban se respondían en milisegundos y con 202. Traefik y el coordinator atendieron normal;
lo que se trabó fue el camino de antes (Cloudflare o Cloudflare → balanceador de GCP).

**Y no se perdieron.** En la cadena hay **exactamente 100.000** tx del génesis aceptadas en la ventana de la
corrida: los 27 pedidos que el cliente dio por fallidos llegaron después de los 10 s y se aceptaron (a las
21:36:31 entraron 66 en un segundo, contra ~20 de los anteriores). `bench.py` no reintenta, así que no hay tx
duplicadas.

**El 27/11 fue lo mismo.** En la cadena, el tramo de 15:58:26 a 16:13:23 UTC tiene **110.000** tx exactas (la
corrida de 10.000 más la de 100.000), así que los 28 "errores" de ese día también se aceptaron. Tiene un único
hueco igual, de ~9 s, desde las **16:08:52 UTC** (el otro, de 15:59:49 a 15:59:59, es la pausa entre las dos
corridas).

**Qué falta:** qué pasó en Cloudflare en esos segundos (21:36:20 del 29/11 y 16:08:52 del 27/11). Está en el
panel de Cloudflare: [para-agus.md](../../../../docs/para-agus.md).

## Notas

- Loki no guardó todas las líneas de acceso de Traefik (~46.000 de los 100.000 pedidos en la ventana): con
  ~120 pedidos por segundo descarta. Sirve para ver el patrón, no para contar; para contar se usó la cadena.
- El log del pod de Traefik rota a los 10 MB: con esta carga sólo quedaban los últimos ~12 minutos.
- Las tx se confirmaron con los mineros CPU del k3d y, al final, con la GTX 1050 Ti (se prendió para que no
  tardara): el `confirm_seconds` de `bench.py` no es comparable con otras corridas.
