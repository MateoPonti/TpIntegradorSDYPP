# Devolución del 29 de noviembre y cierre de entrega

Fecha límite: 04/12/2026. Base revisada por el profesor: `adcac65`. Este archivo separa correcciones
implementadas de validaciones que todavía necesitan acceso o participación del equipo.

Las correcciones se integraron en `main` mediante [PR #23](https://github.com/MateoPonti/TpIntegradorSDYPP/pull/23).
El [CI de la integración](https://github.com/MateoPonti/TpIntegradorSDYPP/actions/runs/46302593872) aprobó tests y
gitleaks: 296 tests pasan y 10 requieren despliegue. Por indicación del grupo se trabaja sólo en `main`; no se
creó una rama remota `dev`. El integrante con acceso ejecuta los pasos de GCP, Cloudflare y hardware siguientes.

| Punto | Estado del trabajo | Evidencia pendiente |
|---|---|---|
| 1. Comisiones del génesis | Implementado: `fee=0`, reserva sólo monto; cuentas firmadas conservan comisión | Desplegar y comprobar bloque nuevo |
| 2. Spam del génesis | Implementado: 60 tx/IP/minuto configurable, Redis atómico, individual y bulk comparten cuota | Comprobar IP real detrás de Cloudflare y 429 |
| 3. Suplantación de workers | Implementado: next/renew/release firmados, timestamp y nonce de un uso | Actualizar gateway y agentes CPU/GPU juntos y probar fallback HTTP |
| 4. Tag entrega-final | El equipo lo creó en `a5114e2`; se conservó sin mover | Comprobar que identifica la versión efectivamente entregada al cerrar pendientes |
| 5. Informe y video en README | Revisión técnica actualizada; decisiones registradas | Revisión cruzada humana, exportación final y URL compartible del video |
| 6. NetworkPolicies en GKE | Limitación y riesgo explicados en informe | Comprobar enforcement; elegir mantenimiento o conservar limitación explícita |
| 7. TLS interno | Limitación y plan de migración explicados, alternativa admitida por devolución | No se implementó TLS interno ni se afirma que esté activo |
| 8. CD | Pipelines 2/3 y variables públicas configurados; errores claros si falta configuración | Administrador configura WIF/Secrets/environments y ejecuta ambos pipelines en GCP |
| 9a. Prefijo GPU | Implementado: presupuesto según tiempo real reciente; tests 14 s → 8 a 7 ceros | Corrida GPU sostenida y métricas |
| 9b. Cloudflare | Logs Traefik con Ray ID y wrapper de diagnóstico preparados | Acceso del integrante a Cloudflare y logs GCP |
| 9c. 4 vs 8 CPU | Ejecutor y resumen admiten 10 corridas por punto | Ejecutar en hardware, publicar CSV y análisis nuevos |
| 10. Video | Guía de cambios abajo | Grabar, editar y compartir enlace |

Los tests locales usan Redis aislado (base 15). Los tests que necesitan despliegue no prueban por sí solos
producción. El kit `bench.py`, `matrix.sh` y `plot.py` permanece intacto. El tag existente no acredita por sí solo
que estén completas las validaciones y entregables pendientes.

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

Ese comando es una carga real: ejecutarlo sólo durante ventana coordinada con cuota adecuada. No se ejecutó
en esta sesión. Publicar datos sin tokens ni IPs personales. La instrumentación sigue
[campos oficiales de Traefik](https://doc.traefik.io/traefik/observe/logs-and-access-logs/).

## Configuración y validación del CD

Configuración comprobada y completada el 29/11: variables `GCP_PROJECT_ID=tp3distribuidos`,
`GCP_REGION=us-central1`, `GKE_CLUSTER=tp3`, `GKE_ZONE=us-central1-a` y
`GATEWAY_URL=https://gateway.sdmer.dpdns.org`. Faltan `GCP_WIF_PROVIDER` y `GCP_DEPLOYER_SA`.
Las listas de secretos y environments estaban vacías. La cuenta usada para integrar tiene permiso de escritura,
sin administración; el responsable del repositorio debe configurar environments y sus protecciones.
La máquina de esta revisión no tiene contexto Kubernetes ni acceso a la PC GPU/k3s. No se ejecutó despliegue.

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
