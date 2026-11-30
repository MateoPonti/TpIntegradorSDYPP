# TP Integrador · Blockchain distribuida con minero CUDA

Sistemas Distribuidos y Programación Paralela · UNLu · Mercedes 2C 2026.
Grupo: Mateo Ponti, María Agustina Ortiz, Federico Kasparian, Justino Bernal.
Entrega: **viernes 04/12/2026** (se movió del 27/11).

Devolución del 29/11: [correcciones y tareas pendientes del equipo](docs/correcciones-29-11.md).
**Video (22 min, los cuatro integrantes):** [descargar `SDMER-video-entrega-final.mp4`](https://github.com/MateoPonti/TpIntegradorSDYPP/releases/download/entrega-final/SDMER-video-entrega-final.mp4)
(versión corregida del 29/11, en la [release `entrega-final`](https://github.com/MateoPonti/TpIntegradorSDYPP/releases/tag/entrega-final)).

Una blockchain con Proof of Work (MD5) en la que varios mineros trabajan juntos sobre el mismo
bloque, cada uno en un rango de nonces distinto. Los usuarios mandan transferencias, el
coordinator las agrupa en bloques y los mineros (CPU y GPU con CUDA) buscan el nonce.

## Arquitectura

![Arquitectura del sistema](docs/img/arquitectura.png)

### Qué corre dónde

| Dónde | Qué corre | Carpetas |
|---|---|---|
| **GKE (Google Cloud)**, node pool `apps` | coordinator ×2–5, pool ×2, gateway ×2–6 y notifier ×2, detrás de Traefik con HTTPS en un dominio propio detrás de Cloudflare (**`https://sdmer.dpdns.org`** y **`https://gateway.sdmer.dpdns.org`**) | código: `pilar2/services/{coordinator,pool,gateway,notifier}` · manifiestos: `pilar3/k8s/apps` y `pilar3/k8s/https` |
| **GKE**, node pool `infra` | RabbitMQ ×3 (colas quorum con Raft) y Redis (AOF, 1 principal + 2 réplicas + 3 Sentinel), sin IP pública | `pilar3/k8s/infra` |
| **GKE**, el cluster en sí | red, cluster, 2 node pools, Artifact Registry, Workload Identity | `pilar3/infra/terraform` (OpenTofu) · pipelines 1, 2 y 3 (ver la nota de abajo) |
| **k3s local** | mineros CPU, de 0 a N réplicas, escalados por KEDA | imagen: `pilar2/services/miners/cpu` · despliegue: `pilar3/k3s-local` · pipeline 4 |
| **PC del grupo** (GTX 1050 Ti) o Colab | minero GPU: `agent.py` + el binario CUDA | `pilar2/services/miners/gpu` · binario: `pilar1/gpu` |

> **El cluster en vivo se armó a mano** (`tofu apply` y `kubectl apply` desde la terminal), no con los
> pipelines: es el cluster que venía del TP3, con datos y con un `monitoring` compartido, y los créditos no
> daban para levantar un segundo cluster para probar los pipelines contra algo descartable. Los pipelines
> están y hacen lo mismo; el 27/11 se alinearon con lo que corre (el repositorio y el nombre de las imágenes,
> el estado de OpenTofu en GCS y los values de lo que se instaló con Helm). Está explicado en
> [`pilar3/README.md`](pilar3/README.md#el-cluster-en-vivo-se-armó-a-mano-b3-27112026).

**Ningún minero corre en Google Cloud**: la prueba gratuita prohíbe minar y no tiene GPUs. Los
mineros están afuera y solo hablan con el gateway por HTTPS y WebSocket (reciben las tareas, mandan resultados y
avisan que están vivos), con un token. Cualquiera se puede sumar desde `/unirse`: crea su cuenta con claves
Ed25519 y recibe un token propio para su worker. RabbitMQ y Redis no se exponen.

El explorador (`/`) recibe avisos por websocket del notifier: se actualiza solo cuando se sella un bloque.

Los dos mineros comparten el mismo agente (`pilar2/services/miners/agent.py`). Cambia solo el
motor que lanza: `pilar1/cpu/miner_cpu.py` o el binario CUDA `miner_gpu`.

## Pilares

| Carpeta | Pilar | Qué hay |
|---|---|---|
| [`pilar1/`](pilar1/) | 1 · Minero CUDA | Kit de la cátedra, el kernel `gpu/miner_gpu.cu` y un minero CPU multiproceso con el mismo contrato |
| [`pilar2/`](pilar2/) | 2 · Sistema distribuido | coordinator, pool, gateway, notifier, mineros y `docker compose` para correr todo local |
| [`pilar3/`](pilar3/) | 3 · GKE y escalado | OpenTofu, manifiestos de GKE y del k3s local (KEDA), pruebas de carga |
| [`docs/`](docs/) | — | Informe final, decisiones de diseño, componentes y diagramas |
| `.github/workflows/` | — | CI (gitleaks + tests), Pilar 1 (nvcc) y los pipelines 1 a 4 |

Cada pilar tiene su README con cómo ejecutarlo, su diagrama y sus decisiones de diseño.

## Documentación

- [`docs/informe.docx`](docs/informe.docx) (fuente en [`docs/informe.md`](docs/informe.md)): el informe final.
- [`docs/decisiones.docx`](docs/decisiones.docx): las decisiones de diseño y por qué.
- [`docs/componentes.docx`](docs/componentes.docx): qué hace cada pieza.
- [`docs/contrato-1.md`](docs/contrato-1.md): el contrato del grupo SDMER (puntos 1 a 5) y su estado.
- [`docs/diagrama-completo.excalidraw`](docs/diagrama-completo.excalidraw): diagramas detallados
  (flujo de un bloque, observabilidad, datos, del bloque a los threads CUDA). Se abre en
  [excalidraw.com](https://excalidraw.com).

## Arranque rápido

```bash
# Pilar 1 (en la PC con CUDA 12.x)
cd pilar1 && make test && make check-oracle && make ARCH=sm_61 && make check

# Pilar 2 (local, con Docker)
cd pilar2 && cp .env.example .env && docker compose up -d --build
curl http://127.0.0.1:18080/status
```

Reglas para cualquier IA que use el grupo: [`AGENTS.md`](AGENTS.md).

## Uso de IA

### Mateo — Claude Code (Opus 5.5), del 06/11 al 29/11/2026

Usé Claude Code (CLI, modelo Claude Opus 5.5) durante todo el TP, con `AGENTS.md` como reglas fijas: cada
regla dice si sale del enunciado, del kit o del grupo, y la IA no podía decidir las dudas abiertas por su
cuenta, solo proponer opciones.

Para qué partes:

- **Pilar 1:** los 3 TODO del kernel (`pilar1/gpu/miner_gpu.cu`: MD5 de varios bloques, grid-stride en
  `uint64_t` y corte temprano con `atomicCAS`), las mediciones CPU contra GPU y las de la RTX 4060 de InferHive
  (PR #12).
- **Pilar 2:** cuentas con clave Ed25519 y billetera `/cuenta`, notifier por websocket (punto 3), cuenta
  compartida, `/unirse` y alta pública de workers, halving y comisión, y el hashrate real del pool.
- **Pilar 3:** RabbitMQ con 3 nodos y Redis con Sentinel en el cluster del TP3, HTTPS con Traefik y
  cert-manager, las pruebas de carga del 20/11 (CPU y GPU), sacar DuckDNS (PR #9) y, el 27/11, aplicar el
  dominio de Cloudflare de la Task 9 en el cluster (secret del token, issuer DNS-01, Traefik solo para
  Cloudflare y gateway a `ClusterIP`).
- **Documentación:** `docs/decisiones.docx`, `docs/componentes.docx`, `docs/contrato-1.md`, los diagramas
  (`docs/diagrama-completo.excalidraw`) y, en la Task 19, el diagrama Mermaid del Pilar 3 y la fila i del
  contrato.
- **Devolución del 29/11:** cargar el CD (provider OIDC del repo, environments y Secrets) y correrlo contra un
  namespace de prueba, desplegar en producción, activar los logs de acceso de Traefik, medir 9a, 9b y 9c, la
  cuota del génesis en `escalado.sh` (PR #24) y editar el video (carteles, demo CUDA real grabada en la PC).

Cómo validé lo generado:

- **Pilar 1:** `make test`, `make check-oracle` y `make check` (17/17) antes de dar el kernel por terminado,
  y las mediciones con la mediana de 5 corridas y las mismas bases y rangos en CPU y GPU.
- **Servicios:** `pytest -q pilar2/tests pilar3/tests` y el CI (tests + gitleaks) en cada PR.
- **Cluster:** después de cada cambio, verificar en vivo: `/status`, que se selle un bloque y, en el dominio,
  el 301 de http, el 403 de `/logs` y `/metrics` y el timeout de sslip.io y de las IPs viejas.
- Le pedí a la IA que dijera cada comando de `kubectl`, `helm`, `tofu` o `gcloud` antes de correrlo, y los
  que borraban o publicaban algo los aprobé uno por uno.

Lo que corregí o decidí yo: las decisiones de diseño las tomamos en grupo y están en `docs/decisiones.docx`
con su fecha; la IA proponía opciones. Además, sobre lo que generó:

- **Diagramas:** el primero tenía cajas de "La idea" y "Cómo leerlo", colores de más y el CI/CD mezclado con el
  sistema. Le hice sacar todo eso, dejar sólo los componentes con nombres cortos y colores comunes.
- **Páginas web:** saqué las aclaraciones que agregaba en el front ("como en Bitcoin" y parecidas); esas
  comparaciones van en los documentos, no en la página.
- **Cloudflare:** la IA había empezado un Worker en `workers.dev`. Lo descarté porque no es un dominio propio,
  que es lo que pidió el profe, y lo hizo Agus con un dominio gratis.
- **Auditoría del 21/11:** la IA arregló sólo los puntos que consideraba prioritarios; le pedí que arreglara
  todos.
- **Comandos:** después de que corriera `nvidia-smi` sin avisar, le exigí que dijera cada comando antes de
  correrlo, y los de la nube (borrar, publicar, `tofu`, `helm`, cambios de node pools) los aprobé uno por uno.
- **29/11:** el namespace de prueba del CD no entraba en el nodo `infra`; acepté un nodo temporal sólo después
  de comprobar que se pagaba con los créditos gratis, y se borró al terminar. No regrabé el video: elegí
  editarlo. También corregí el alcance de lo que quedaba para Agus (que lo haga todo ella, con su guía).
- **Conclusiones:** la IA primero escribió que los 28 pedidos del 27/11 "se perdieron antes de Traefik". Le
  pedí que explicara por qué fallaban siempre casi la misma cantidad; al repetir la medición y contar en la
  cadena se vio que no se había perdido ninguna tx, y se corrigió en el informe.

### Federico — Claude Code (Opus 5.5), 26/11/2026

Usó Claude Code para armar el plan de la entrega a partir del PDF del profe
(`docs/superpowers/plans/2026-11-26-ajustes-entrega-final.md`, PR #1) y en sus Tasks: 8 (tests de los Lua y del
reaper con Redis real, PR #2), 1 (génesis, PR #3), 2 (id de cadena, PR #4/#8), 10 (canarios indistinguibles,
préstamos con dueño y límite de altas, PR #5), 11 (hashrate medido con shares y Vardiff, PR #6) y 14 (el gateway
empuja el trabajo y `authorize` firmado, PR #7).

Cómo validó: tests primero en cada Task (que fallaran sin el cambio y pasaran con él), `pytest -q pilar2/tests
pilar3/tests` en verde en cada PR (128 al cerrar la Task 14), tests del Lua contra un Redis real en el CI, la
firma de `claves.js` corrida en Node y verificada con `firmas.verify`, y la integración contra el compose
(`TPI_E2E_URL`, con la verificación de A1 del profe).

### María Agustina — Claude Code, 26 y 27/11/2026

Usó Claude Code en sus Tasks: 3 (KEDA a 0 a los ~60 s, PR #10), 7 (SIGTERM del minero y colectas, PR #11), 12
(PPLNS y `reward:carry`, PR #13), 15 (endurecimiento de Kubernetes, PR #14), 16 (pipelines, PR #15) y 9
(dominio en Cloudflare, PR #17), además de las decisiones del 27/11 en `docs/decisiones.docx` (PR #19).

Cómo validó: tests nuevos que revisan el repo (`test_manifiestos.py`, `test_pipelines.py`, `test_dominio.py`)
comprobando que fallan sin el cambio, la suite completa en verde (200 tests al cerrar la Task 9) y, en el cluster,
que todos los pods vuelvan a `Running` y se selle un bloque después de aplicar el endurecimiento. La
configuración de Cloudflare (registros, SSL y Browser Integrity Check) la hizo a mano en el panel.

### Justino — Codex (26/11/2026)

Se utilizó Codex para revisar el plan de entrega y asistir en las Tasks 4, 5, 6, 13, 17 y 18: validación
de montos y bulks, ganadores después de un rearmado, aceptación/rechazo atómicos de compartidas,
notifier JSON-RPC 2.0 y frontend por eventos, métricas y preparación de la comparación de 4/8 mineros.
La asistencia incluyó implementación, pruebas de regresión, documentación y revisión de compatibilidad
con los cambios de Federico. Los commits usan la identidad Git de Justino; la IA se declara aquí.

Validación ejecutada durante la asistencia:

- `pytest -q pilar2/tests pilar3/tests` con Redis real aislado en la base 15. Los tests de sistema que requieren
  un despliegue no se ejecutaron en esta sesión.
- Casos de Infinity/NaN y exponentes extremos, bulk con fallo intermedio, ganador tardío y dos réplicas
  intentando sellar el mismo bloque, y 50 carreras entre aceptar y rechazar una compartida.
- Errores, suscripciones y eventos JSON-RPC. Ambas páginas en Chromium con API/WS simulados:
  60 s de reloj controlado sin polling, evento, desconexión, fallback y 60 s sin polling al reconectar.
- Muestras de Prometheus y dashboard validado localmente. Ejecutor de carga probado con API/Kubernetes
  simulados, incluyendo restauración ante falla. Esos datos sintéticos son tests, no resultados de entrega.

La rama `justino-merge-final` integra las Tasks 4, 5, 6, 13, 17 y 18 y esta declaración, conservando
los commits originales de Justino. El 27/11 se integró `main` (`4f15176`) con asistencia de Codex:
se resolvieron los conflictos manteniendo el dominio nuevo, JSON-RPC, PPLNS/carry y las métricas.
La combinación pasó 258 tests con Redis real aislado (10 omitidos) y la prueba de las dos páginas en
Chromium. Esta validación local no sustituye las pruebas del despliegue.

Las métricas se comprobaron en producción el 29/11 (series con datos en Prometheus) y la carga se repitió
ese día sobre el sistema desplegado. No se modificaron `bench.py`, `matrix.sh` ni `plot.py`.

El 29/11 Codex asistió en las correcciones de génesis (comisión cero y cuota por IP), firmas de préstamos,
prefijo con tiempo real, CD en namespace de validación y herramientas para 10 corridas y diagnóstico HTTP.
Se validaron con Redis aislado y APIs/cluster simulados; el despliegue, el CD y las mediciones en hardware
los hizo Mateo el mismo día (evidencia en `docs/correcciones-29-11.md`).
