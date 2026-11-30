# Informe final · TP Integrador SDyPP 2026 · Grupo SDMER

Mateo Ponti · Federico Kasparian · María Agustina Ortiz · Justino Bernal. Entrega: viernes 04/12/2026.

> Versión final, con las correcciones de la devolución del 29/11 desplegadas y medidas en producción. El
> detalle de cada punto y su evidencia está en [`docs/correcciones-29-11.md`](correcciones-29-11.md).

El sistema es un pool de minería colaborativo: todos los mineros trabajan sobre el mismo bloque, cada uno en un
rango distinto de nonces, con Proof of Work `md5(base + str(nonce))`. Corre en `https://sdmer.dpdns.org`.

---

## 1. Qué funciona (con evidencia)

### 1.1 Minero CUDA y minero CPU · Autor: Mateo

- Los 3 TODO del kernel (`pilar1/gpu/miner_gpu.cu`): MD5 de varios bloques de 64 bytes, grid-stride en
  `uint64_t` y corte temprano con `atomicCAS` sobre una bandera que se lee cada K iteraciones.
- `make test`, `make check-oracle` y `make check` (17/17) en verde: pasan los casos trampa del kit
  (`big-nonces`, `long-base-d3`, `utf8-base`, `none-in-range`, `single-nonce-hit`, `d4-offset`).
- Mismo contrato en CPU y GPU, así que el agente de minado es uno solo y cambia el motor.

### 1.2 Transacciones, cuentas y bloque · Autor: Federico y Justino

- Cuentas con clave Ed25519; toda tx de una cuenta registrada va firmada con `seq` (anti-replay) y con
  `CHAIN_ID = 2026` (Task 2). Las 97 cuentas del génesis solo transfieren entre ellas (Task 1, A1): `user-3` →
  cuenta propia da 400, verificado en producción el 27/11.
- Corrección del 29/11, probada localmente: génesis con comisión cero y cuota de 60 tx/IP/minuto configurable,
  compartida entre réplicas, endpoint individual y bulk. Cuentas firmadas conservan comisión.
- Montos no finitos (`Infinity`, `NaN`) dan 400 y un error en una tx del bulk no corta las demás (Task 4, C3):
  verificado en producción el 27/11.
- Reserva de saldo atómica en Lua (disponible = saldo − pendiente), ventanas de reloj de 10 s, bloques de hasta
  1.000 tx, un bloque a la vez y sellado atómico con `tip == prev`.
- Un ganador que llega con el `block_id` de antes de un rearmado sella igual, y dos réplicas con el mismo
  ganador producen un solo sellado (Task 5, C1).
- Cuentas compartidas m de n y colectas "todo o nada"; aceptar y rechazar una compartida en un solo Lua
  (Task 6, C2).

### 1.3 Mineros: verificación, shares y premio · Autor: Federico (1.3) y Agus (premio)

- El gateway empuja las tareas por WebSocket (`mining.notify`) después de un `mining.authorize` firmado sobre
  un desafío; los resultados van firmados (Task 14).
- Canarios que no se distinguen de una tarea real, préstamos con dueño (409 si no) y límite de altas (Task 10).
- Desde el 29/11 solicitud, renovación y devolución de préstamos también llevan firma, timestamp y nonce de
  un uso. Tests de suplantación y replay pasan. Desplegado el 29/11 junto con los agentes CPU (k3d) y GPU: un
  pedido a nombre de otro minero sin firma da 401, y los mineros firmados siguen minando por WebSocket y por HTTP.
- Hashrate medido con shares verificadas y Vardiff por worker (Task 11).
- Premio PPLNS con N = 2 y `reward:carry` cuando un bloque no tiene shares (Task 12): el 27/11 el bloque 610
  no tenía a quién pagarle y el premio pasó al siguiente sin perderse. Sigue en la cadena publicada: el 610 se
  selló sin tx de premio y el 611 pagó 100,20 de una vez (`reward-610`), los dos premios juntos.
  Los bloques sellados antes de ese cambio (hasta el 609) siguen la regla de entonces, en la que ese premio se
  perdía (155,00 en total): `verify_chain.py` los verifica con esa regla y la cadena publicada da 0 bloques
  inválidos en 1.111 (30/11).

### 1.4 Notifier y front · Autor: Justino

- Notifier JSON-RPC 2.0 (`sdmer_subscribe` a `newBlocks`, `tx` y `account`, errores estándar) y front sin
  polling con el WebSocket abierto (Task 13). Probado en producción el 27/11 por `wss://sdmer.dpdns.org/ws`.

### 1.5 Infraestructura · Autor: Agus (dominio, endurecimiento, KEDA, pipelines) y Mateo (cluster, datos)

- GKE con dos node pools (`apps` e `infra`), RabbitMQ ×3 con colas quorum (Raft) y Redis 1 principal + 2
  réplicas + 3 Sentinel con AOF y PVC. Todos los servicios con 2 réplicas o más; coordinator y gateway con HPA.
- Dominio propio detrás de Cloudflare (A2): http contesta 301, `/logs` y `/metrics` dan 403 desde afuera, y la
  IP del LoadBalancer, la del gateway y sslip.io no responden (solo entran los rangos de Cloudflare).
  Certificado de Let's Encrypt por DNS-01. Verificado el 27/11 y vuelto a comprobar el 29/11 en la revisión
  cruzada (http → 301, `/logs` y `/metrics` → 403, la IP del LoadBalancer no contesta).
- Pods sin root, raíz de solo lectura, sin capabilities, con límite de CPU y ServiceAccount propia (B2).
- KEDA baja a 0 mineros CPU a los 60 s sin trabajo: **mediana de 65 s** en 3 corridas del 27/11 (71, 60 y
  65 s), contra ~180 s antes (A3-h). Ver `pilar3/README.md`.
- Mineros apagados con SIGTERM devuelven sus préstamos sin contar como falla, y una colecta trabada no frena a
  las demás (Task 7, C5 y C6).
- CI con tests (Redis real para los Lua) y gitleaks en cada push; OIDC/WIF para GCP, sin claves estáticas.

---

## 2. Qué no funciona o quedó a medias (con el motivo)

- **El CD de GKE no desplegaba solo (resuelto el 29/11).** Faltaban `GCP_WIF_PROVIDER`, `GCP_DEPLOYER_SA` y
  los Secrets, así que los jobs se salteaban. El 29/11 se cargaron con un provider OIDC propio del repo y dos
  environments; `production` pide aprobación, así que un push no despliega en `tpi` sin que alguien lo apruebe.
  Los Pipelines 2 y 3 corrieron en `success` contra el namespace de prueba `tpi-validacion`, que se borró después.
  Ahí se probaron también la cuota y la comisión del génesis, los mineros firmados y las caídas (8/8). Para que
  entrara la copia hubo que sumar un nodo temporal a `infra`, que ya está al 70 %. Evidencia en
  [correcciones del 29/11](correcciones-29-11.md). · Autor: Agus (pipelines) y Mateo (configuración y corrida)
- **NetworkPolicies sin enforcement en el cluster**, según devolución. `ClusterIP` no impide acceso desde
  otros pods; contraseñas no reemplazan aislamiento. GKE necesita Dataplane V2 o Network Policy habilitado.
  Activarlo exige revisar configuración y planificar mantenimiento del cluster compartido. No se ejecutó
  una migración; prueba en k3s no demuestra protección en GKE.
  [Referencia GKE](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/network-policy). · Autor: Agus
- **Sin TLS interno** en AMQP, Redis y Sentinel. VPC reduce exposición a Internet pero no cifra tráfico ni
  credenciales: un compromiso con acceso a red interna puede exponerlos. Solución requiere certificados con
  SAN de servicios/pods, CA confiable en clientes, replicación y Sentinel configurados, pruebas de failover
  y rotación antes de cerrar puertos en claro. No se modificó cluster; HTTPS externo no cubre estos enlaces.
  Se entrega esta limitación explícita como alternativa prevista en punto 7 de devolución. · Autor: Agus
- **Prefijo automático con GPU:** corregido el 29/11 usando duración reciente armado→sellado y descontando
  costo observado fuera del PoW. Tests bajan de 8 a 7 ceros ante 14 s totales; modo fijo intacto. Medido el
  29/11 con la GTX 1050 Ti en producción (10 min, 1 tx/s): el pool queda en 8 ceros y el bloque tarda 4,5 s de
  mediana y 6,5 s de media de punta a punta (16⁸ ÷ ~640 MH/s ≈ 6,7 s), con ~10 tx pendientes de mediana y sin
  rearmados; el costo fuera del PoW dio ~0 s. Hay bloques largos (p90 15 s) porque el PoW es exponencial
  ([resultados](../pilar3/loadtest/resultados/2026-11-29-gpu-auto/)). · Autor: Mateo
- **Dos colas (GPU y CPU):** se dejó una sola; la decisión de separarlas quedó para después de medir. · Autor: Mateo
- **Por Cloudflare la ingesta baja a la mitad** (de ~240 a ~124 tx/s con `bench.py`, ver 6.2), y en el bulk de
  100.000 `bench.py` contó 28 errores (0,03 %). Repetido el 29/11 con los logs de acceso de Traefik: 27 errores,
  todos timeouts del cliente que salieron en el mismo segundo, por **un solo trabón de ~9 s antes de Traefik**
  (Traefik y el coordinator siguieron atendiendo normal a los pedidos que llegaban). **No se perdió ninguna tx:**
  en la cadena hay exactamente 100.000 de esa corrida (y 110.000 en las del 27/11), porque esos pedidos llegaron
  después de los 10 s del cliente y se aceptaron. El 27/11 tiene el mismo hueco a las 16:08:52 UTC.
  **Qué vio Cloudflare: nada.** En Security Events de la zona, en las dos ventanas (29/11 21:30–21:45 y 27/11
  16:00–16:20 UTC) no hay un solo evento, y no es falta de retención: pidiendo el 27/11 entero sí aparecen
  eventos de ese día. En el tráfico de la zona, 3 respuestas 5xx en 137,2 k pedidos (0,00 %), así que los 27
  timeouts tampoco volvieron como 520/522/524. **Ninguna regla de Cloudflare cortó esos pedidos**: queda como
  latencia del camino cliente → edge → balanceador de GCP. Lo único que Cloudflare bloqueó del grupo fue el
  Browser Integrity Check contra los agentes mineros, 47 min antes de la corrida del 27/11, que es el error
  1010 por el que el BIC quedó apagado ([resultados](../pilar3/loadtest/resultados/2026-11-29-cloudflare-100k/),
  detalle en [correcciones del 29/11](correcciones-29-11.md)).
  · Autor: Mateo (medición) y Agus (eventos de Cloudflare)

---

## 3. Decisiones y alternativas descartadas

| Decisión | Alternativa descartada | Por qué | Autor |
|---|---|---|---|
| Génesis sólo transfiere dentro del génesis, sin comisión y con cuota por IP | Borrar génesis o exigir firma; quemar comisión | Conserva formato de `bench.py`, corta salida por comisiones y limita spam. Carga masiva requiere cuota controlada en entorno aislado | Federico; política del 29/11 confirmada por el grupo |
| PPLNS con N = 2 | PROP (lo que había hasta el 26/11) y PPS | Con PROP convenía entrar recién cuando el bloque estaba por salir (*pool hopping*); PPS deja todo el riesgo en el pool | Agus |
| Vardiff con hashrate medido por shares | Confiar en lo que declara el minero | Un minero puede mentir; las shares las verifica el coordinator con MD5 | Federico |
| Cloudflare con dominio gratis | Comprar un dominio; seguir con sslip.io | sslip.io es la IP con otro nombre; el dominio gratis alcanza para TLS y proxy | Agus |
| Un bloque a la vez | Minar varios bloques en paralelo | Cada bloque necesita el hash del anterior | Todos |
| Redis + Lua | Base relacional con transacciones | Los Lua tocan varias claves de forma atómica y rápida; por eso Sentinel y no Redis Cluster | Mateo |
| El límite de entregas en el reaper del gateway | `x-delivery-limit` de las colas quorum | El gateway hace ack enseguida y lleva el préstamo en Redis: RabbitMQ nunca ve una re-entrega | Mateo |

El detalle de cada una, con fecha, está en `docs/decisiones.docx`.

---

## 4. Limitaciones

- **MD5 como PoW:** sirve para el TP, pero no es resistente a colisiones y tiene ASIC/GPU muy optimizados.
- **Un solo líder** arma y sella (`coord:leader`): si se cae, otra réplica toma el lock, pero mientras tanto no
  se sella. El Lua `tip == prev` evita dos sellados de la misma altura.
- **Ventanas de reloj:** las calcula solo el líder con su reloj, así que un desfase entre réplicas mueve la
  ventana a lo sumo lo que dura un cambio de líder (sección "Relojes" del Pilar 3).
- **TLS interno** ausente (ver 2).
- **Mineros solo locales:** la prueba gratuita de GCP prohíbe minar, así que todos los mineros están fuera de
  GCP (k3s local, la PC con la 1050 Ti y la RTX 4060 de InferHive).
- **Perder el `.key` es perder la cuenta:** no hay recuperación ni cambio de clave.
- **La lista de rangos de Cloudflare está congelada al 27/11:** si Cloudflare agrega uno, hay que actualizarla.

---

## 5. Dónde se aplicaría en un contexto real

- **Pools de minería reales:** el reparto de rangos, las shares con Vardiff, PPLNS y la verificación de workers
  son lo mismo que hace Stratum. Habría que cambiar el PoW (SHA-256 doble) y aceptar miles de workers por
  conexión persistente.
- **Ledger interno de pagos:** el modelo de cuentas con reserva atómica, firmas y `seq` sirve para un ledger de
  una organización. Sobraría el PoW: con participantes conocidos alcanza un consenso por votación.
- **Cómputo voluntario (tipo BOINC):** prestar trabajo con lease, verificar con canarios y premiar por trabajo
  válido es justo el problema de repartir cómputo entre máquinas en las que no se confía.

---

## 6. Resultados

### 6.1 Pilar 1: CPU contra GPU · Autor: Mateo

Hashrate MD5 del motor, mediana de 5 corridas con calentamiento (`pilar1/rendimiento/`):

| Motor | MH/s | Contra la mejor CPU |
|---|---:|---:|
| CPU, 1 proceso | 1,61 | |
| CPU, 12 procesos (i5-12400F) | 8,07 | ×1 |
| GTX 1050 Ti (sm_61) | 1.104 | ×137 |
| RTX 4060 de InferHive (sm_89) | 4.970 | ×616 |

Hit #6 (prefijos de 4 a 8) y Hit #7 (100 M de nonces con y sin solución) están en `pilar1/README.md`. Sin
solución hay que recorrer el rango entero y ahí se ve el hashrate puro: la RTX 4060 tarda 20 ms donde la CPU
tarda casi 12 s.

### 6.2 Carga · Autor: Mateo (por Cloudflare) y Justino (4 contra 8)

Por `https://sdmer.dpdns.org`, con `bench.py` (una tx por pedido, 32 en paralelo):

| Fecha | Bulk | Aceptadas según `bench.py` | Errores | En la cadena | Ingesta | p50 |
|---|---:|---:|---:|---:|---:|---:|
| 27/11 | 10.000 | 10.000 | 0 | 10.000 | 121 tx/s | 259 ms |
| 27/11 | 100.000 | 99.972 | 28 | 100.000 | 124 tx/s | 252 ms |
| 29/11 | 100.000 | 99.973 | 27 | 100.000 | 121 tx/s | 259 ms |

Los errores no son fallas sueltas: en cada corrida de 100.000 hubo **un solo trabón de ~9 s** (16:08:52 UTC
el 27/11, 21:36:20 UTC el 29/11) que dejó colgados casi todos los pedidos en vuelo (27 o 28 de 32); el cliente
corta a los 10 s y los cuenta como error. El 29/11, con los logs de acceso de Traefik prendidos, se vio que
esos pedidos no llegaban a Traefik mientras los demás se atendían en milisegundos, y la cadena muestra que
llegaron después y se aceptaron: **no se perdió ninguna tx**. El panel de Cloudflare (revisado el 29/11) no
tiene ningún evento de seguridad en esos minutos ni 5xx del borde, así que lo que los trabó fue el camino
hasta el balanceador, no una regla (ver sección 2). La ingesta medida es la mitad que por
la IP directa el 20/11 (~240 tx/s, p50 ~110 ms): con 32 pedidos en paralelo, la ingesta es más o menos
32 ÷ latencia, y el proxy agrega ~140 ms. `throughput_tx_per_s` de `bench.py` mide **ingesta** (los 202), no
confirmación.

**4 contra 8 mineros CPU (Task 18, A6),** el 27/11: 1.000 tx con prefijo fijo 7, 3 corridas por punto
(`pilar3/loadtest/resultados/2026-11-27-escalado/`):

| Mineros CPU | Confirmado (tx/s) por corrida | Mediana | Ingesta |
|---:|---|---:|---:|
| 4 | 6,8 · 6,6 · 4,7 | 6,6 | 119 |
| 8 | 6,7 · 20,0 · 28,3 | 20,0 | 119 |

La mediana da 3×, pero no es un speedup real: los 8 pods comparten los 6 núcleos de una PC (~12 MH/s contra
~6,4), así que lo esperable es menos de 2×. Con prefijo 7 el tiempo hasta encontrar el nonce es exponencial y con
3 corridas la suerte pesa más que el hashrate; el mínimo de 8 pods (6,7) cae dentro del rango de 4. Lo que sí se
puede afirmar es que 8 confirman más rápido en mediana y que la ingesta (119 tx/s) no depende de los mineros, la
limita Cloudflare. Para cuantificar el speedup harían falta muchas más corridas.

**Repetido el 29/11 con 10 corridas por punto** (mismas condiciones, código de `a52ed11`;
`pilar3/loadtest/resultados/2026-11-29-escalado/`). Las 20 corridas confirmaron sus 1.000 tx:

| Mineros CPU | Confirmado (tx/s) por corrida | Mediana | Ingesta | Hashrate del pool |
|---:|---|---:|---:|---:|
| 4 | 3,3 · 5,6 · 3,9 · 19,6 · 3,7 · 5,2 · 4,9 · 8,3 · 9,6 · 3,6 | 5,0 | 117 | 3,12 MH/s |
| 8 | 28,2 · 36,4 · 13,3 · 27,8 · 7,2 · 14,9 · 10,5 · 36,7 · 5,6 · 12,5 | 14,1 | 118 | 6,33 MH/s |

Esta vez se midió también el hashrate real del pool (mediana de sus logs durante cada punto): duplicar los
mineros lo duplicó (2,03×). El 2,8× de las confirmadas no puede superar ese número, así que es suerte del PoW: con
prefijo 7 cada corrida depende de 1 o 2 bloques con tiempo exponencial (~86 s esperados con 4 pods, ~42 s con 8),
y aun con 10 corridas los rangos se solapan. La conclusión es la misma que el 27/11, ahora con el dato que la
sostiene: el minado escala ~2× con el doble de pods, la ingesta (~117 tx/s) la limita Cloudflare, y el
throughput confirmado de pocas corridas no sirve para medir el speedup. La PC no estaba libre (render del video
y un juego en paralelo): por eso el hashrate es la mitad que el 27/11, y está medido, no estimado. · Autor: Mateo

---

## 7. Uso de IA

Está en el `README.md` raíz, sección "Uso de IA", una por integrante.

---

## Revisión cruzada

Revisó: María Agustina Ortiz, 29/11/2026. Secciones: todas (1.1 a 1.5, 2, 3, 4, 5, 6 y 7), más mis propias
partes (1.5, el premio de 1.3 y los puntos del CD, NetworkPolicies y TLS interno de la sección 2).

Qué comprobé, además de leer:

- **Los números contra los resultados que se citan.** Los hashrates de 6.1 (1,61 · 8,07 · 1.104 · 4.970 MH/s y
  los ×137 y ×616) salen de `pilar1/rendimiento/`; las tres corridas de carga de 6.2, de `pilar3/README.md` y
  de `resultados/2026-11-29-cloudflare-100k/resultados.csv` (99.973 aceptadas, 27 errores, 120,5 tx/s, p50
  259 ms); las tablas de 4 contra 8 mineros, de los `resumen.csv` del 27 y del 29; los 65 s de KEDA, de la
  tabla del Pilar 3 (71, 60 y 65 s).
- **Que los links abran.** Los cuatro internos existen y la referencia de GKE responde 200.
- **Contra el sistema publicado**, con lecturas: `/status` da `ok` en los seis servicios, `chain_id` 2026, http
  contesta 301, `/logs` y `/metrics` dan 403 y la IP del LoadBalancer no responde. El premio acumulado de 1.3
  está en la cadena (bloque 610 sin premio, 611 paga 100,20) y la comisión cero del génesis también (bloques
  832 a 834: `fees_cents` 0 y premio = subsidio).

Cambios: agregué qué mostró Cloudflare en las dos ventanas del trabón (sección 2 y 6.2), que era lo que
faltaba del punto 9b; dejé anotada en 1.5 la comprobación del 29/11; y sumé en 1.3 el dato de la cadena que
respalda el `reward:carry`. No encontré contradicciones entre secciones ni números que no estuvieran en los
resultados citados.
