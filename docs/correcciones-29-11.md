# Devolución del 29 de noviembre y cierre de entrega

Fecha límite: 04/12/2026. Base revisada por el profesor: `adcac65`. Este archivo junta las correcciones
y la evidencia de cada una. Están todas hechas.

Las correcciones se integraron en `main` mediante [PR #23](https://github.com/MateoPonti/TpIntegradorSDYPP/pull/23).
El [CI de la integración](https://github.com/MateoPonti/TpIntegradorSDYPP/actions/runs/46302593872) aprobó tests y
gitleaks: 296 tests pasan y 10 requieren despliegue. Desde el 29/11 el repo tiene sólo dos
ramas, `main` y `dev`, iguales; las de las tasks ya mergeadas se borraron. El integrante con acceso ejecuta los pasos de GCP, Cloudflare y hardware siguientes.

| Punto | Estado del trabajo | Evidencia |
|---|---|---|
| 1. Comisiones del génesis | Implementado: `fee=0`, reserva sólo monto; cuentas firmadas conservan comisión | **Comprobado en producción el 29/11:** bloques 832 a 834 con tx del génesis, `fees_cents` 0 y premio = subsidio |
| 2. Spam del génesis | Implementado: 60 tx/IP/minuto configurable, Redis atómico, individual y bulk comparten cuota | **Comprobado en producción el 29/11** por Cloudflare: la 61.ª tx da 429 con `Retry-After: 60` |
| 3. Suplantación de workers | Implementado: next/renew/release firmados, timestamp y nonce de un uso | **Comprobado el 29/11:** sin firma da 401; agentes CPU (k3d) y GPU actualizados y minando en producción |
| 4. Tag entrega-final | **Movido el 29/11** (Mateo) al último commit de `main`, con la release `entrega-final` y el video | Si alguien hace otro commit antes del 04/12, volver a moverlo (comandos en [para-agus.md](para-agus.md)) |
| 5. Informe y video en README | **Hecho el 29/11:** informe en versión final (sin aviso de borrador), `decisiones.docx` al día y link del video en la primera sección del README | **Hecho el 30/11:** revisión cruzada de Agus (sección "Revisión cruzada" del informe) y el informe también en Word, [`informe.docx`](informe.docx), junto con `decisiones.docx` |
| 6. NetworkPolicies en GKE | Limitación y riesgo explicados en informe | **Hecho:** se eligió explicarlo en el informe (sección 2), que la devolución admite como alternativa |
| 7. TLS interno | Limitación y plan de migración explicados, alternativa admitida por devolución | **Hecho:** explicado en el informe (sección 2), alternativa que admite la devolución. No se afirma que esté activo |
| 8. CD | **Hecho el 29/11** (Mateo): WIF, environments y Secrets cargados; Pipelines 2 y 3 en `success` contra `tpi-validacion` (ver "Evidencia del 29/11") | — |
| 9a. Prefijo GPU | Implementado: presupuesto según tiempo real reciente; tests 14 s → 8 a 7 ceros | **Medido el 29/11** con la 1050 Ti: 8 ceros, 4,5 s de mediana, sin atraso ([resultados](../pilar3/loadtest/resultados/2026-11-29-gpu-auto/)) |
| 9b. Cloudflare | **Hecho el lado Traefik el 29/11:** access logs con `Cf-Ray`; 100.000 por Cloudflare repetidas: 27 timeouts por un solo trabón de ~9 s antes de Traefik, y las 100.000 tx en la cadena (el 27/11, igual: 110.000) | **Mirado el 29/11 (Agus):** sin eventos de seguridad en Cloudflare en ninguna de las dos ventanas, y 5xx 0,00 % en el tráfico de la zona. Cloudflare no bloqueó nada (ver "Eventos de Cloudflare" abajo) |
| 9c. 4 vs 8 CPU | Ejecutor y resumen admiten 10 corridas por punto | **Medido el 29/11:** 10 corridas por punto, 20.000/20.000 tx confirmadas; hashrate 3,12 → 6,33 MH/s (2,03×), confirmado 5,0 → 14,1 tx/s (suerte del PoW) ([resultados](../pilar3/loadtest/resultados/2026-11-29-escalado/)) |
| 10. Video | **Editado el 29/11** (Mateo): grabación real de la terminal con la GTX 1050 Ti en lugar del clip armado, sin la indicación del guion ni las notas internas del pie, cartel con quién habla, sin el silencio de la demo y placa de cierre | **Hecho:** video final en la [release `entrega-final`](https://github.com/MateoPonti/TpIntegradorSDYPP/releases/tag/entrega-final), con link en el README |

Los tests locales usan Redis aislado (base 15). Los tests que necesitan despliegue no prueban por sí solos
producción. El kit `bench.py`, `matrix.sh` y `plot.py` permanece intacto.

## Evidencia del 29/11 (Mateo)

**CD (punto 8).** Configuración en GitHub y GCP, sin claves JSON:

- Provider OIDC nuevo `github-tpi` en el pool `github`, que sólo acepta `MateoPonti/TpIntegradorSDYPP`, con
  `roles/iam.workloadIdentityUser` sobre `tp3-github-ci`. El provider del TP3 (`github-oidc`) no se tocó.
- Variables `GCP_WIF_PROVIDER` y `GCP_DEPLOYER_SA`.
- Environment `validation` con Secrets nuevos y `production` con los mismos valores que ya usa `tpi` (el
  `erlang-cookie` y la URL de RabbitMQ que arma el Pipeline 2 coinciden con los vigentes) y **aprobación
  obligatoria de Mateo**: un push a `main` no despliega en `tpi` sin que alguien lo apruebe.
- El nodo `infra` (uno solo, e2-standard-2, 70 % de CPU) no tenía lugar para otro RabbitMQ ×3 y Redis ×3: se
  agregó un nodo temporal al pool `infra`, se hizo la prueba y se borró ese nodo (el pool volvió a 1).

| Qué | Resultado |
|---|---|
| [Pipeline 2](https://github.com/MateoPonti/TpIntegradorSDYPP/actions/runs/46304014911) en `tpi-validacion` | `success` en 1 min 19 s: RabbitMQ ×3 y Redis ×3 con Sentinel, 6 PVC |
| [Pipeline 3](https://github.com/MateoPonti/TpIntegradorSDYPP/actions/runs/46304194920) en `tpi-validacion` | `success` con `a52ed11`: 4 imágenes por SHA, 4 servicios ×2, `/status` todo `ok`, `chain_id` 20261204 |
| Cuota del génesis (por port-forward) | 60 tx con 202 y la 61.ª con 429 `genesis_rate_limit` |
| Comisión del génesis | 60 tx de 0,01 reservaron 0,60 en total: comisión 0 |
| Agente CPU de la PC con WebSocket | `mining.authorize` firmado, tareas empujadas, bloques sellados |
| Agente CPU con `--no-websocket` | `next`/`renew`/`release` firmados por HTTP, bloque sellado, ningún 401 |
| `GET /tasks/next` a nombre de otro minero, con el token compartido y sin firma | 401 `pedido sin firma vigente del worker` |
| `test_sistema.py` (`TPI_NAMESPACE=tpi-validacion`) | 8/8: doble gasto ×2 y caída de coordinator, pool, gateway, RabbitMQ, Redis y Redis principal. En la corrida seguida fallaron 3 por la prueba, no por el sistema: el port-forward se corta al matar el coordinator, y el test del Redis principal entró a `redis-0` mientras se recreaba por el test anterior. Solos, pasan los 3 |
| `verify_chain.py` | 16 bloques, 0 inválidos, 0 premios sin pagar |

Después se borró el namespace `tpi-validacion` con sus discos.

**Producción.** Con el mismo commit, el [Pipeline 3 contra `tpi`](https://github.com/MateoPonti/TpIntegradorSDYPP/actions/runs/46305982791) terminó en `success` (aprobado en el environment `production`); antes se revisó con `kubectl diff` que sólo cambiaban las 4 imágenes y las 2 claves de la cuota. Los mineros CPU del k3d usan la imagen `miner-cpu:b6b7dc5…` del Pipeline 4 y la GPU el `agent.py` del mismo commit. Comprobado por `https://sdmer.dpdns.org`: la 61.ª tx del génesis en un minuto da 429 y los bloques 832 a 834 (tx del génesis, minados por la 1050 Ti) tienen `fees_cents` 0.

**Traefik (9b).** `helm upgrade` del chart 42.4.0 con `pilar3/k8s/platform/traefik-values.yaml`: lo único
distinto de lo que corría era el bloque `accessLog`. Cada pedido queda como una línea JSON con hora UTC,
host, método, status, duración, router, servicio y `request_Cf-Ray`. No guarda IP, query ni cookies. Durante el
cambio de pod Cloudflare devolvió un 522 a un pedido; los siguientes dieron 200.

**Logs del 27/11 (9b), de Loki.** Ventana 15:50–16:20 UTC, que contiene la corrida de 100.000 (16:00–16:13 UTC):

- Traefik: ninguna línea. Sin access logs, Traefik sólo escribe errores, y no hubo ninguno.
- Coordinator: tres réplicas nuevas del HPA a las 15:59:01 y ningún apagado hasta las 16:19:03. Se descarta
  que los 28 pedidos se hayan perdido por réplicas que se apagaban.
- Sellado parejo, ~10 bloques por minuto, salvo 4 y 7 a las 16:08 y 16:09.

Sin access logs, que Traefik no tenga líneas no prueba nada sobre esos pedidos. Por eso se repitió la corrida.

**100.000 por Cloudflare con los access logs (29/11, 21:35–21:50 UTC).** 99.973 aceptadas según `bench.py` y
27 errores, todos timeouts del cliente que salieron a las 21:36:20 UTC. En la cadena (campo `ts` de cada tx)
las aceptadas bajan de ~123 a 12–20 por segundo entre 21:36:22 y 21:36:30, y Traefik (en Loki) atendía en
milisegundos los pedidos que sí llegaban: el trabón fue antes de Traefik. **En la cadena hay exactamente
100.000 tx de la corrida**: los 27 llegaron después de los 10 s y se aceptaron. Mirando así el 27/11: 110.000 tx
exactas en las corridas de 10.000 y 100.000, y el mismo hueco de ~9 s a las 16:08:52 UTC. Los "28 pedidos
perdidos" tampoco se perdieron. Detalle en
[resultados del 29/11](../pilar3/loadtest/resultados/2026-11-29-cloudflare-100k/).

**Eventos de Cloudflare (9b), del panel de la zona `sdmer.dpdns.org` (29/11, Agus).** Security → Analytics →
Events, con el selector en **UTC**, en las dos ventanas del trabón:

| Ventana (UTC) | Qué muestra Cloudflare |
|---|---|
| **29/11, 21:30 a 21:45** (el trabón arrancó 21:36:20) | *No firewall events found matching your filters*: **ningún evento** ([captura](../pilar3/loadtest/resultados/2026-11-29-cloudflare-100k/cloudflare-eventos-2026-11-29-2130-2145utc.jpg)) |
| **27/11, 16:00 a 16:20** (el hueco fue 16:08:52) | Lo mismo: **ningún evento** ([captura](../pilar3/loadtest/resultados/2026-11-29-cloudflare-100k/cloudflare-eventos-2026-11-27-1600-1620utc.jpg)) |

Que el 27/11 esté vacío **no es falta de retención**: pidiendo el día entero, ese día sí tiene eventos (uno a
las 19:00:52 UTC desde Corea y los del Browser Integrity Check de abajo), y la lista viene ordenada de más
nueva a más vieja sin nada entre las 19:00:52 y las 15:13:05. O sea que en las dos ventanas **Cloudflare no
bloqueó, no desafió ni limitó nada**.

Lo único que Cloudflare sí bloqueó del tráfico del grupo fue **antes** de esa corrida, y ya estaba explicado:
el **27/11 entre las 15:12:59 y las 15:13:05 UTC**, unos 22 eventos muestreados, acción `Block`, servicio
**Browser Integrity Check**, sobre `gateway.sdmer.dpdns.org` `GET /miners/challenge?miner_id=…`, user agent
`Python-urllib/3.12`, desde la IP de la PC que mide (AS7303 Telecom Argentina; Ray ID de uno:
`a612132b2f369b1a`). Son los **agentes mineros**, no `bench.py`, y 47 minutos antes de la corrida de 100.000
(16:00–16:13 UTC). Es el error 1010 por el que el BIC quedó apagado en toda la zona, ya anotado en
[`pilar3/README.md`](../pilar3/README.md).

En **Analytics → Traffic** de la zona, las últimas 24 h (que contienen la corrida del 29/11): 137,2 k pedidos,
135,7 k con 2xx y **3 respuestas 5xx en total, tasa de error 5xx 0,00 %**; el path más pedido es
`/transactions` con 120,59 k. Los 27 timeouts **no volvieron como 520/522/524**: Cloudflare no cortó esos
pedidos, los entregó tarde. (Las 3 respuestas 5xx son del cambio de pod de Traefik, ya anotado arriba.)

**Conclusión del 9b:** el trabón de ~9 s no lo causó una regla de Cloudflare. Queda como latencia del camino
cliente → edge → balanceador de GCP, que es lo que ya decían la cadena y los access logs de Traefik. Salvedad
honesta: el panel dice *Sampled logs* y en el plan Free muestrea, así que "sin eventos" es evidencia fuerte
pero no una prueba de que no haya habido ninguna acción; lo que sí es exacto es que las 100.000 tx están en la
cadena y que el 5xx del borde fue 0,00 %.

## Lo que hizo Agus

Lo hizo Agus el 29/11: los eventos de Cloudflare (sólo ella tiene la cuenta) y la revisión cruzada del
informe. **Paso a paso en [para-agus.md](para-agus.md)**, con la ventana del 29/11
(21:36:20–21:36:31 UTC) en la que se trabaron 27 pedidos.

- [x] **Eventos de Cloudflare (9b)** del 29/11 21:36–21:37 UTC y del 27/11 16:08:30–16:09:30 UTC: **sin eventos
  en Cloudflare** en las dos ventanas, anotado acá ("Eventos de Cloudflare" arriba) y en el informe.
- [x] **Revisión cruzada de todo el informe** (punto 5), con una sección "Revisión cruzada" al final.
- [x] **Commit, push y mover el tag `entrega-final`** al último commit (30/11).

> Las secciones que siguen son las guías de trabajo del 29/11 y quedan como registro: todo lo que piden
> ya está hecho (ver la tabla del principio).

## Para el integrante con Cloudflare

No hace falta compartir contraseña ni token. Necesitamos diagnóstico y evidencias, no desactivar protecciones.

1. Abrir zona `sdmer.dpdns.org` en dashboard. Ir a **Analytics → Events / Security Events** según interfaz.
   Filtrar host `sdmer.dpdns.org`, método `POST`, path `/transactions` y la IP pública de la PC que midió.
2. Revisar corrida del **27/11, 13:00–13:13** registrada en README. Confirmar zona horaria del registro antes
   de filtrar; si era Argentina UTC−3, corresponde **16:00–16:13 UTC**. Ampliar cinco minutos a cada lado.
3. Para cada evento relevante devolver: hora y zona horaria, Ray ID, acción (block/challenge/skip), producto,
   rule ID, host/path/método y código HTTP si está disponible. Anotar filtros y cantidad de eventos.
   En Free puede no existir exportación: copiar detalles o capturar pantallas sin datos de acceso.
4. Si no aparecen eventos, anotarlo como **sin evidencia**, no como ausencia de bloqueo: Security Events
   contiene eventos de seguridad y puede muestrear. Mirar Security Analytics para tráfico general si está
   disponible. No es obligatorio contratar Log Explorer ni un plan pago.
5. Revisar eventos de Browser Integrity Check, WAF, reglas personalizadas y rate limiting. Si una regla explica
   falsos positivos, proponer excepción acotada al host/path/método y origen de prueba; conservar captura de
   regla y resultado antes/después. No apagar WAF globalmente, poner DNS only ni abrir IP del origen.
6. Entregar datos al integrante con GCP para correlacionar Ray ID. Sin logs históricos, coordinar nueva
   corrida diagnóstica; no inventar causa de los 28 errores.

Referencias oficiales: [Security Events y disponibilidad](https://developers.cloudflare.com/waf/analytics/security-events/),
[Ray ID y muestreo](https://developers.cloudflare.com/fundamentals/reference/cloudflare-ray-id/).

## Para el integrante con GCP y Traefik

Los values del chart 42.4.0 habilitan access logs JSON: hora UTC, status de origen y cliente, duración,
router/service y `Cf-Ray`. Excluyen otros headers y URL/query para no registrar tokens. Revisar `helm diff`
con values vigentes antes de actualizar Traefik; no tocar `monitoring` ni node pools como parte de este paso.
Es configuración preparada en repo; no se aplicó al cluster durante esta revisión.

Exportar logs existentes de Traefik y coordinator para intervalo anterior, incluyendo réplicas anteriores
si siguen disponibles. Usar Loki para historial si el pod ya rotó. Ejemplo de lectura, con contexto explícito:

```bash
kubectl --context gke_tp3distribuidos_us-central1-a_tp3 -n traefik logs deployment/traefik --since-time=2026-11-27T15:55:00Z --timestamps=true
```

Correlacionar Ray ID, UTC, host, método y status. Registrar si el fallo ocurrió en edge, en origen o en cliente.
Un 429 nuevo puede ser cuota del génesis; no confundirlo con WAF. No reintentar automáticamente una tx cuyo
resultado sea incierto, porque pudo haberse admitido aunque el cliente no recibiera respuesta.

Para nueva corrida, preparar entorno de pruebas con cuota suficiente y guardar horas UTC de inicio/fin.
`trace_bench.py` envuelve el original, registra sólo errores y nunca reintenta:

```bash
python3 pilar3/loadtest/trace_bench.py --trace errores-http.jsonl --base-url https://sdmer.dpdns.org --bulks 100000 --repeat 1 --concurrency 32 --out diagnostico.csv
```

Ese comando es una carga real: ejecutarlo sólo durante ventana coordinada con cuota adecuada. Se ejecutó el 29/11
(ver "Evidencia del 29/11" y [los resultados](../pilar3/loadtest/resultados/2026-11-29-cloudflare-100k/)). Publicar datos sin tokens ni IPs personales. La instrumentación sigue
[campos oficiales de Traefik](https://doc.traefik.io/traefik/observe/logs-and-access-logs/).

## Configuración y validación del CD

**Hecho el 29/11** (ver "Evidencia del 29/11" arriba): las seis variables (`GCP_PROJECT_ID`, `GCP_REGION`,
`GKE_CLUSTER`, `GKE_ZONE`, `GCP_WIF_PROVIDER` y `GCP_DEPLOYER_SA`) más `GATEWAY_URL`, los environments
`validation` y `production` (con aprobación) y sus Secrets están cargados; los Pipelines 2 y 3 corrieron contra
`tpi-validacion` y el 3 desplegó en `tpi`. Los pasos que siguen quedan como referencia para repetirlo.

1. Confirmar las cuatro variables públicas contra el cluster heredado y completar **variables de repositorio**
   `GCP_WIF_PROVIDER` y `GCP_DEPLOYER_SA` con identificadores existentes de GCP. WIF debe
   permitir este repositorio y contexto de environment `validation`. Sin claves JSON de service accounts.
2. Crear environments `validation` y `production`. En cada uno cargar `RABBITMQ_USER`, `RABBITMQ_PASSWORD`,
   `REDIS_PASSWORD`, `MINER_TOKEN`, `SCALING_TOKEN` como **secrets**, con credenciales distintas para validación.
   Configurar protección de producción. No copiar secretos al repo ni a este archivo.
3. Comprobar capacidad para Redis ×3, RabbitMQ ×3, PVC y apps adicionales. El namespace de prueba consume
   recursos reales; no modifica node pools. Revisar permisos IAM/RBAC de la SA para recursos necesarios.
4. Ejecutar manualmente **2-base-services**, rama `main`, namespace `tpi-validacion`; esperar éxito.
   Luego **3-apps**, mismo commit y namespace. Usa imágenes con SHA, DNS internos reescritos y CHAIN_ID distinto;
   no publica ingress ni crea mineros en GCP. Validación no aplica observabilidad de producción.
5. Guardar URLs de ambos runs, SHA, rollout, estado de pods/PVC, `/status` y una prueba con minero externo
   conectado al gateway de validación. Probar caída/failover en namespace de prueba, no en producción.
6. Tras conformidad, desplegar el mismo commit probado en `tpi`, coordinando actualización de agentes firmados.
   Namespace/PVC de validación se eliminan sólo tras guardar evidencia y confirmar que son descartables.

Pipeline 1/OpenTofu no es necesario para esta prueba. No ejecutarlo contra el cluster heredado sin revisar
estado/importaciones. El responsable de entrega debe resolver la referencia final después de validar; esta
revisión no mueve ni vuelve a publicar el tag `entrega-final` creado por el equipo.

### Comandos para el responsable de GCP

Desde su máquina autenticada, en la raíz del repo. Estos comandos de lectura comprueban destino y capacidad;
no habilitan NetworkPolicy ni cambian node pools:

```bash
git switch main
git pull --ff-only
git rev-parse HEAD
gcloud container clusters describe tp3 --project tp3distribuidos --zone us-central1-a --format='yaml(name,location,networkPolicy,networkConfig.datapathProvider)'
gcloud container clusters get-credentials tp3 --project tp3distribuidos --zone us-central1-a
kubectl --context gke_tp3distribuidos_us-central1-a_tp3 get nodes
kubectl --context gke_tp3distribuidos_us-central1-a_tp3 -n tpi get deployments,statefulsets,pods,pvc
```

Después de completar variables, secrets y environments de los pasos 1–3, lanzar **uno por vez**. Cada run
despliega recursos reales en `tpi-validacion`. Guardar su URL, comprobar conclusión `success` en Actions y anotar
el SHA; no lanzar Pipeline 3 si Pipeline 2 falló. Si `main` cambió entre ambos, repetir con una referencia común
al mismo commit desde la interfaz de Actions o una rama temporal acordada; no mezclar imágenes y manifiestos.

```bash
gh workflow run 2-base-services.yml --ref main -f namespace=tpi-validacion
# Esperar success del run anterior en Actions antes de ejecutar la siguiente línea.
gh workflow run 3-apps.yml --ref main -f namespace=tpi-validacion
kubectl --context gke_tp3distribuidos_us-central1-a_tp3 -n tpi-validacion get deployments,statefulsets,pods,pvc
```

Para probar desde la PC, abrir dos terminales y dejar estos túneles corriendo. Sólo escuchan en localhost:

```bash
# Terminal A: API y frontend de la cadena de validación.
kubectl --context gke_tp3distribuidos_us-central1-a_tp3 -n tpi-validacion port-forward service/coordinator 18080:80
# Terminal B: gateway para el agente ejecutado en esta misma PC, fuera de GCP.
kubectl --context gke_tp3distribuidos_us-central1-a_tp3 -n tpi-validacion port-forward service/gateway 18180:80
```

En otra terminal, comprobar `http://127.0.0.1:18080/status` y registrar una cuenta en
`http://127.0.0.1:18080/cuenta`. Usar el agente actualizado con `GATEWAY_URL=http://127.0.0.1:18180`, token de
**validación** cargado localmente, `MINER_ACCOUNT` registrada y una identidad/clave de worker de prueba.
El comando del motor y el alta de cuentas están en [Pilar 2](../pilar2/README.md). Probar también
`--no-websocket` para verificar next/renew/release HTTP firmados. No reutilizar secretos de producción.

```bash
curl --fail http://127.0.0.1:18080/status
python3 pilar2/tools/verify_chain.py --url http://127.0.0.1:18080
```

Las caídas se prueban sólo en `tpi-validacion`. `test_sistema.py` acepta `TPI_NAMESPACE=tpi-validacion`,
`TPI_K8S_CONTEXT` explícito y `TPI_E2E_URL`; los tests de doble gasto además necesitan una cuenta con saldo
ganado minando (`TPI_FONDOS_CUENTA` y `TPI_FONDOS_KEY`). Si se elimina el pod al que apunta un port-forward,
el túnel termina: restablecerlo antes de seguir comprobando. No interpretar un túnel caído como pérdida de cadena.
Conservar resultados reales, sin marcar tests salteados como aprobados.

Para producción, coordinar parada/actualización de agentes CPU y GPU, desplegar Pipeline 3 con namespace `tpi`
y el commit validado, y arrancar agentes del mismo código conservando sus claves. Pipeline 2 en `tpi` sólo
después de comprobar que sus Secrets coinciden con los vigentes; cambiar contraseñas de Redis/RabbitMQ en caliente
puede cortar servicio. Verificar `/status`, nueva tx del génesis con fee=0, 429 por IP y cadena íntegra.

Devolver al grupo: URLs/SHA de runs 2/3/4, estado de pods, `/status`, resultado de `verify_chain`, evidencia de
fee=0 y cuota, fallback HTTP firmado y failover; eventos Cloudflare, CSV de 20 corridas CPU, medición GPU y URL
del video. Los archivos compartidos no deben incluir claves, tokens ni volcados de Secrets.

### Imagen CPU ya publicada

[Pipeline 4 aprobado](https://github.com/MateoPonti/TpIntegradorSDYPP/actions/runs/46302956191): build y push
completados, `deploy=false`. Imagen pública comprobada mediante lectura anónima del manifiesto:

```text
ghcr.io/mateoponti/tpintegradorsdypp/miner-cpu:b6b7dc5206ba20b054ef304d3d7ce75c59589fdb
sha256:92226e8bcfee893929ba79328518d828052c3be5b95f0077d5ace48b681c78e4
```

Ese SHA contiene el agente actualizado; los cambios posteriores conservan su código e imagen. Para el
k3s existente, definir `K3S_CONTEXT` con el nombre real obtenido de `kubectl config get-contexts -o name`.
En la ventana coordinada con el gateway, estos comandos comprueban que los mineros están fuera de GCP y
actualizan únicamente su imagen, conservando ConfigMap y Secrets existentes:

```bash
kubectl --context "${K3S_CONTEXT:?definir contexto del k3s local}" version -o json | python3 -c 'import json,sys; assert "k3s" in json.load(sys.stdin)["serverVersion"]["gitVersion"], "no es k3s"'
kubectl --context "$K3S_CONTEXT" get nodes -o json | python3 -c 'import json,sys; n=json.load(sys.stdin)["items"]; assert n and all(not x.get("spec",{}).get("providerID","").startswith("gce:") for x in n), "no minar en GCP"'
kubectl --context "$K3S_CONTEXT" -n tpi-miners set image deployment/miner-cpu miner=ghcr.io/mateoponti/tpintegradorsdypp/miner-cpu:b6b7dc5206ba20b054ef304d3d7ce75c59589fdb
kubectl --context "$K3S_CONTEXT" -n tpi-miners rollout status deployment/miner-cpu --timeout=300s
```

Si cualquiera de las comprobaciones falla, detenerse antes de `set image`. La GPU usa `agent.py` del mismo
commit y su binario CUDA existente; en Windows, iniciar con `pilar2/services/miners/gpu/run.ps1` después de
actualizar el checkout, conservando token y archivo de clave del worker. No hay que recompilar el kernel CUDA
por estos cambios del agente.

## Seguridad interna, hardware y cierre

- **NetworkPolicies:** comprobar `networkPolicy.enabled` y `networkConfig.datapathProvider` con `gcloud
  container clusters describe`. Enforcement de GKE puede venir de Dataplane V2 o Network Policy habilitado.
  Planificar mantenimiento con responsable de cluster si se decide habilitarlo; `ClusterIP` no es aislamiento.
  Probar pod ajeno bloqueado y app permitida sólo cuando enforcement esté activo.
  [Referencia GKE](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/network-policy).
- **TLS interno:** informe declara límite actual. Implementarlo requeriría CA/certificados, Redis/Sentinel y
  replicación TLS, RabbitMQ TLS, clientes y exporters compatibles, y pruebas de failover/rotación. No sustituir
  validación de certificados por `insecureSkipVerify`. No se presenta como terminado.
- **GPU:** desplegar agente actualizado, probar modo auto con tráfico sostenido; registrar duración real,
  prefijo, muestras del pool, hashrate, backlog y throughput. Distinguir calentamiento (sin 3 muestras) de régimen
  estable; el ajuste está probado localmente pero no medido aún en GPU.
- **4/8 CPU:** ejecutar `escalado.sh` con `REPEATS=10`, GPU desconectada, misma carga/prefijo/fragmentación,
  cuotas y recursos controlados. Revisar plan sin `--run` primero. El script existente opera en `tpi` y k3s;
  desde PR #24 sube `GENESIS_TX_PER_IP_MINUTE` a `GENESIS_QUOTA` (1.000.000 por defecto) durante la medición y
  restaura el valor anterior al salir. Coordinar esa ventana; no hace falta parchear la cuota manualmente.
  El 429 invalida corrida, no se borra del resultado. Publicar 20 corridas reales, mediana y dispersión.
- **Video:** reemplazar tramo ~3:40 por CUDA ejecutándose en GPU, presentar cada voz en intro/cierre, ampliar
  demos y recortar silencio ~6:30. No mostrar tokens, claves ni paneles con secretos. Compartir enlace accesible
  a cátedra y colocarlo en primera sección del README.
- **Informe:** cada autor revisa su sección y otra ajena; registrar quién revisó y fecha. Incorporar mediciones
  nuevas y evidencia de CD, conservar limitaciones reales, exportar formato final junto con `decisiones.docx`.
  Sólo entonces quitar nota de revisión pendiente y comprobar la referencia `entrega-final` con el responsable.
