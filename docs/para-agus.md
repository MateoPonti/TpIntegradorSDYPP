# Pendientes de Agus (devolución del 29/11)

Lo que sólo puede hacer quien tiene la cuenta de Cloudflare, más la revisión del informe. Todo lo demás de la
devolución ya está hecho (ver [correcciones del 29/11](correcciones-29-11.md)). Entrega: **viernes 04/12**.
Todo esto lo hace Agus de punta a punta, incluido anotarlo en el repo y mover el tag.

## 1. Eventos de Cloudflare de los pedidos que se trabaron (punto 9b) — lo pidió el profe

**Qué pasó.** En las cargas grandes por `https://sdmer.dpdns.org` algunos pedidos no llegan al coordinator. El
29/11 lo repetimos con los logs de acceso de Traefik ya prendidos y se vio así:

- 100.000 tx con `bench.py` (32 en paralelo). Fallaron **27**, todas por timeout del cliente (10 s), **todas a
  la vez**: pedidos que arrancaron a las **21:36:20 UTC del 29/11** (18:36:20 en Argentina).
- Entre 21:36:22 y 21:36:30 Traefik siguió atendiendo, pero bajó de ~125 a ~20 pedidos por segundo, todos
  rápidos y sin errores. Esos 27 **no llegaban a Traefik**: se trabaron antes, en Cloudflare o entre Cloudflare
  y el balanceador de GCP. Llegaron más tarde y se aceptaron (en la cadena están las 100.000): no se perdió
  nada, pero se trabaron ~9 s.
- El 27/11 fueron 28 errores en una corrida igual, por el mismo motivo: en la cadena hay un hueco igual que
  arranca a las **16:08:52 UTC**.

Lo que falta saber es **qué vio Cloudflare** en esos segundos. Eso sólo está en tu panel (el token de DNS que
está en el cluster no puede leer analíticas: se probó el 29/11).

**Qué hacer** (unos 15 minutos):

1. Entrar a Cloudflare → zona **`sdmer.dpdns.org`**.
2. **Security → Events** (si no aparece, **Security → Analytics**). Elegir rango personalizado y poner las
   horas en **UTC** (revisar la zona horaria del selector).
3. Mirar estos dos intervalos, con filtro host `sdmer.dpdns.org`, método `POST`, path `/transactions`:
   - **29/11, 21:36:00 a 21:37:00 UTC** (el de hoy, el más importante).
   - **27/11, 16:08:30 a 16:09:30 UTC** (13:08:30 en Argentina).
4. Si aparecen eventos, anotar de cada uno: hora, **Ray ID**, acción (block / challenge / skip / log),
   producto o regla y status.
5. Mirar también **Analytics → Traffic** (o *HTTP Traffic*) en esos minutos: si hay errores **5xx** del
   origen (520, 522, 524) o una caída de pedidos.
6. Si no aparece nada, anotarlo como **"sin eventos en Cloudflare"**: también es un resultado (quiere decir que
   Cloudflare no bloqueó nada y el corte fue de red).

No apagar el WAF, no pasar el DNS a "DNS only" ni abrir la IP del origen: sólo mirar.

**Dónde anotarlo** (en el mismo commit):

- [`docs/correcciones-29-11.md`](correcciones-29-11.md): en la fila **9b** de la tabla, cambiar la columna de
  evidencia pendiente por lo que encontraste, y agregar un párrafo al final de la sección "Evidencia del 29/11"
  (parte de Traefik y logs) con los eventos o con "sin eventos en Cloudflare".
- [`docs/informe.md`](informe.md): en la sección 2, el punto **"Por Cloudflare la ingesta baja a la mitad"**,
  agregar en una o dos líneas qué mostró Cloudflare.
- Capturas: si las querés guardar, en `pilar3/loadtest/resultados/2026-11-29-cloudflare-100k/` (sin datos de la
  cuenta: tapar mail, id de cuenta y tokens).

## 2. Revisar el informe (punto 5) — lo pidió el profe

En [`docs/informe.md`](informe.md):

- Leer lo que firma Agus: la sección **1.5 Infraestructura**, y en la sección **2** los puntos del CD,
  NetworkPolicies y TLS interno. Algunos se actualizaron el 29/11 con lo que se hizo (por ejemplo el CD, que
  ya corre): fijate que sigan diciendo lo que vos sabés que es así, y corregí lo que no.
- Leer **otra sección de otro integrante** (la revisión cruzada que pide el profe).
- Al final del informe, anotar quién revisó qué y la fecha (por ejemplo: "Agus revisó 1.5 y 6.2, 01/12").

## 3. Commit, push y mover el tag `entrega-final`

El profe corrige el commit que marca el tag **`entrega-final`**. Si hacés un commit en `main` y no movés el tag,
tu cambio **no entra en la entrega**. Cuando termines lo de arriba:

```bash
git switch main
git pull --ff-only
git add docs/correcciones-29-11.md docs/informe.md pilar3/loadtest/resultados/2026-11-29-cloudflare-100k
git commit -m "9b: eventos de Cloudflare; 5: revisión del informe (Agus)"
git push origin main
git tag -f -a entrega-final -m "Entrega final del TP Integrador (SDMER, grupo unopromociona)"
git push -f origin entrega-final
git ls-remote --tags origin entrega-final   # tiene que mostrar el mismo hash que `git rev-parse HEAD`
```

Sólo se fuerza el tag, nunca `main`. Avisale al grupo que lo moviste.

## Checklist

- [ ] Eventos de Cloudflare del 29/11 21:36 UTC y del 27/11 16:08 UTC (o "sin eventos"), anotados en
      `correcciones-29-11.md` y en el informe
- [ ] Informe: su sección y la de otro, con la línea de quién revisó
- [ ] Commit y push a `main`, y tag `entrega-final` movido al último commit
