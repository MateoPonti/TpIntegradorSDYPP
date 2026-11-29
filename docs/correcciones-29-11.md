# Devolución del 29 de noviembre y cierre de entrega

Fecha límite: 04/12/2026. Base revisada por el profesor: `adcac65`. Este archivo separa correcciones
implementadas de validaciones que todavía necesitan acceso o participación del equipo.

| Punto | Estado del trabajo | Evidencia pendiente |
|---|---|---|
| 1. Comisiones del génesis | Implementado: `fee=0`, reserva sólo monto; cuentas firmadas conservan comisión | Desplegar y comprobar bloque nuevo |
| 2. Spam del génesis | Implementado: 60 tx/IP/minuto configurable, Redis atómico, individual y bulk comparten cuota | Comprobar IP real detrás de Cloudflare y 429 |
| 3. Suplantación de workers | Implementado: next/renew/release firmados, timestamp y nonce de un uso | Actualizar gateway y agentes CPU/GPU juntos y probar fallback HTTP |
| 4. Tag entrega-final | Pendiente: debe señalar versión realmente entregada | Crear y publicar después de integrar, revisar y validar |
| 5. Informe y video en README | Revisión técnica actualizada; decisiones registradas | Revisión cruzada humana, exportación final y URL compartible del video |
| 6. NetworkPolicies en GKE | Limitación y riesgo explicados en informe | Comprobar enforcement; elegir mantenimiento o conservar limitación explícita |
| 7. TLS interno | Limitación y plan de migración explicados, alternativa admitida por devolución | No se implementó TLS interno ni se afirma que esté activo |
| 8. CD | Pipelines 2/3 preparados para tpi-validacion; errores claros si faltan variables | Configurar WIF/Secrets y ejecutar ambos pipelines en GCP |
| 9a. Prefijo GPU | Implementado: presupuesto según tiempo real reciente; tests 14 s → 8 a 7 ceros | Corrida GPU sostenida y métricas |
| 9b. Cloudflare | Logs Traefik con Ray ID y wrapper de diagnóstico preparados | Acceso del integrante a Cloudflare y logs GCP |
| 9c. 4 vs 8 CPU | Ejecutor y resumen admiten 10 corridas por punto | Ejecutar en hardware, publicar CSV y análisis nuevos |
| 10. Video | Guía de cambios abajo | Grabar, editar y compartir enlace |

Los tests locales usan Redis aislado (base 15). Los tests que necesitan despliegue no prueban por sí solos
producción. El kit `bench.py`, `matrix.sh` y `plot.py` permanece intacto. No crear el tag final sobre esta
revisión mientras falten entregables.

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
rtk kubectl --context gke_tp3distribuidos_us-central1-a_tp3 -n traefik logs deployment/traefik --since-time=2026-11-27T15:55:00Z --timestamps=true
```

Correlacionar Ray ID, UTC, host, método y status. Registrar si el fallo ocurrió en edge, en origen o en cliente.
Un 429 nuevo puede ser cuota del génesis; no confundirlo con WAF. No reintentar automáticamente una tx cuyo
resultado sea incierto, porque pudo haberse admitido aunque el cliente no recibiera respuesta.

Para nueva corrida, preparar entorno de pruebas con cuota suficiente y guardar horas UTC de inicio/fin.
`trace_bench.py` envuelve el original, registra sólo errores y nunca reintenta:

```bash
rtk python3 pilar3/loadtest/trace_bench.py --trace errores-http.jsonl --base-url https://sdmer.dpdns.org --bulks 100000 --repeat 1 --concurrency 32 --out diagnostico.csv
```

Ese comando es una carga real: ejecutarlo sólo durante ventana coordinada con cuota adecuada. No se ejecutó
en esta sesión. Publicar datos sin tokens ni IPs personales. La instrumentación sigue
[campos oficiales de Traefik](https://doc.traefik.io/traefik/observe/logs-and-access-logs/).

## Configuración y validación del CD

Consulta del repo el 29/11: sólo estaba `GATEWAY_URL` en variables; lista de secretos de repositorio vacía.
Los entornos de GitHub pueden tener configuración adicional: comprobarla con quien los administra.

1. Cargar variables **de repositorio**: `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_WIF_PROVIDER`, `GCP_DEPLOYER_SA`,
   `GKE_CLUSTER`, `GKE_ZONE`. Confirmar valores reales; no adivinar identificador del provider/SA. WIF debe
   permitir este repositorio y contexto de environment `validation`. Sin claves JSON de service accounts.
2. Crear environments `validation` y `production`. En cada uno cargar `RABBITMQ_USER`, `RABBITMQ_PASSWORD`,
   `REDIS_PASSWORD`, `MINER_TOKEN`, `SCALING_TOKEN` como **secrets**, con credenciales distintas para validación.
   Configurar protección de producción. No copiar secretos al repo ni a este archivo.
3. Comprobar capacidad para Redis ×3, RabbitMQ ×3, PVC y apps adicionales. El namespace de prueba consume
   recursos reales; no modifica node pools. Revisar permisos IAM/RBAC de la SA para recursos necesarios.
4. Ejecutar manualmente **2-base-services**, rama de correcciones, namespace `tpi-validacion`; esperar éxito.
   Luego **3-apps**, mismo commit y namespace. Usa imágenes con SHA, DNS internos reescritos y CHAIN_ID distinto;
   no publica ingress ni crea mineros en GCP. Validación no aplica observabilidad de producción.
5. Guardar URLs de ambos runs, SHA, rollout, estado de pods/PVC, `/status` y una prueba con minero externo
   conectado al gateway de validación. Probar caída/failover en namespace de prueba, no en producción.
6. Tras conformidad, integrar correcciones y desplegar `tpi`, coordinando actualización de agentes firmados.
   Namespace/PVC de validación se eliminan sólo tras guardar evidencia y confirmar que son descartables.

Pipeline 1/OpenTofu no es necesario para esta prueba. No ejecutarlo contra el cluster heredado sin revisar
estado/importaciones. `entrega-final` se crea recién sobre commit integrado y validado, sin mover un tag existente.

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
  coordinar ventana para subir cuota y restaurarla después, o adaptar la ejecución a entorno aislado.
  El 429 invalida corrida, no se borra del resultado. Publicar 20 corridas reales, mediana y dispersión.
- **Video:** reemplazar tramo ~3:40 por CUDA ejecutándose en GPU, presentar cada voz en intro/cierre, ampliar
  demos y recortar silencio ~6:30. No mostrar tokens, claves ni paneles con secretos. Compartir enlace accesible
  a cátedra y colocarlo en primera sección del README.
- **Informe:** cada autor revisa su sección y otra ajena; registrar quién revisó y fecha. Incorporar mediciones
  nuevas y evidencia de CD, conservar limitaciones reales, exportar formato final junto con `decisiones.docx`.
  Sólo entonces quitar nota de revisión pendiente y crear `entrega-final` en commit definitivo.
