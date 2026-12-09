# Despliegue en Kubernetes local con Helm

Guía del ambiente `dev` en el Kubernetes de Docker Desktop: clúster kubeadm de un nodo ([ADR-004](adr/ADR-004.md)), chart `helm/sensor-service` ([ADR-005](adr/ADR-005.md)) y PostgreSQL en StatefulSet con PVC ([ADR-009](adr/ADR-009.md)). Los comandos son para Windows PowerShell desde la raíz del repositorio.

## Recursos del release `sensor-service` en `dev`

| Recurso | Nombre | Notas |
| --- | --- | --- |
| Deployment | `sensor-service` | 1 réplica, `RollingUpdate` con `maxSurge: 1` y `maxUnavailable: 0` |
| Service | `sensor-service` | `ClusterIP`, puerto 8080. Actuator (8081) no se publica: solo lo usan las probes |
| ConfigMap | `sensor-service-config` | `DB_URL` y `DB_USER` |
| Secret | `sensor-db` | Clave `password`. Se crea fuera de Git y Helm no lo gestiona |
| StatefulSet | `sensor-service-db` | PostgreSQL 16.16 por digest, 1 réplica, retención de PVC `Retain` |
| Service | `sensor-service-db` | Headless, solo interno al clúster |
| ConfigMap | `sensor-service-db-init` | `schema.sql`, se ejecuta solo con el volumen vacío |
| PVC | `data-sensor-service-db-0` | 1 GiB, StorageClass `hostpath` |

`values.yaml` define la imagen aprobada por digest. `values-dev.yaml` fija una réplica, `ClusterIP` y `hostpath`. `values-prod.yaml` es una **configuración propuesta** con dos réplicas: no está desplegada y no representa un ambiente productivo de alta disponibilidad, porque el clúster tiene un nodo y PostgreSQL una réplica sin backup automático.

## Requisitos previos

```powershell
kubectl config current-context        # debe ser docker-desktop
kubectl get nodes                     # docker-desktop Ready
kubectl get storageclass              # hostpath (default)
docker compose stop                   # opcional: libera RAM; conserva contenedores y volúmenes
```

Helm 4.3.3 está instalado con WinGet, pero no figura en el PATH. Para la sesión actual:

```powershell
$env:Path += ";$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Helm.Helm_Microsoft.Winget.Source_8wekyb3d8bbwe\windows-amd64"
```

Para que quede de forma permanente, agregar esa carpeta a la variable `Path` del usuario en *Configuración → Sistema → Información → Configuración avanzada del sistema → Variables de entorno* y abrir una terminal nueva.

## Secret de PostgreSQL

La contraseña se genera en memoria y llega a `kubectl` por la entrada estándar. No aparece en argumentos, historial, archivos ni salida. El bloque no sobrescribe un Secret existente, porque PostgreSQL fija la contraseña al inicializar el volumen.

```powershell
kubectl create namespace dev
if (-not (kubectl get secret sensor-db -n dev --ignore-not-found -o name)) {
  $b = New-Object byte[] 32
  [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
  $pw = [Convert]::ToBase64String($b).TrimEnd('=').Replace('+','-').Replace('/','_')
  $enc = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($pw))
  "apiVersion: v1`nkind: Secret`nmetadata:`n  name: sensor-db`n  namespace: dev`ntype: Opaque`ndata:`n  password: $enc`n" | kubectl apply -f -
  Remove-Variable b, pw, enc
}
```

## Validación e instalación

La instalación con Helm CLI corresponde a la Etapa 2. **Desde la adopción por ArgoCD no se vuelve a ejecutar `helm upgrade` sobre `dev`.** Los comandos de validación (`lint`, `template` y `--dry-run`) siguen vigentes.

```powershell
$c = 'helm/sensor-service'
helm lint $c; helm lint $c -f "$c/values-dev.yaml"; helm lint $c -f "$c/values-prod.yaml"
helm template sensor-service $c -n dev -f "$c/values-dev.yaml" | kubectl apply --dry-run=server -n dev -f -
helm upgrade --install sensor-service $c --kube-context docker-desktop -n dev -f "$c/values-dev.yaml" --wait --timeout 6m
kubectl get deploy,rs,sts,svc,cm,pvc -n dev
kubectl get pods -n dev -o custom-columns=POD:.metadata.name,IMAGEID:.status.containerStatuses[0].imageID
```

## Acceso local y pruebas

El acceso se limita a la interfaz loopback. El puerto 8090 evita el conflicto con Compose (8080).

```powershell
kubectl port-forward --address 127.0.0.1 -n dev svc/sensor-service 8090:8080
# En otra terminal:
Invoke-RestMethod http://127.0.0.1:8090/api/version
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8090/api/v1/sensors/sensor-01/measurements -ContentType 'application/json' -Body '{"temperature":40.1,"humidity":60}'
```

Swagger: `http://127.0.0.1:8090/swagger-ui/index.html`. `port-forward` se conecta a un solo Pod: no sirve para demostrar el balanceo y hay que reiniciarlo cuando el Pod cambia.

## Limitación de `kubectl exec` en Docker Desktop

En este clúster, `kubectl exec` falla con `server gave HTTP response to HTTPS client`. `kubectl logs` y `port-forward` sí funcionan.

- **Causa.** El kubelet v1.36 usa `cri-dockerd` (`containerRuntimeEndpoint: unix:///var/run/cri-dockerd.sock`). Su servidor de streaming entrega una URL sin esquema (`//[::]:38499/cri/exec/...`), que el kubelet interpreta como HTTPS. Es el defecto [cri-dockerd #569](https://github.com/Mirantis/cri-dockerd/issues/569), corregido en el [PR #576](https://github.com/Mirantis/cri-dockerd/pull/576) (integrado el 2026-09-21). Docker Desktop 4.82.0 todavía lo presenta.
- **Solución.** Actualizar Docker Desktop a una versión que incluya un `cri-dockerd` corregido, después de revisar sus notas de versión y con autorización. No se desactiva TLS ni la verificación de certificados. Cambiar al modo *kind* (containerd) recrearía el clúster y sus datos, así que se descarta.
- **Alternativa segura mientras tanto.** Para comandos puntuales dentro de un contenedor se usa `docker exec` sobre el contenedor que crea Kubernetes, localizado por sus etiquetas:

```powershell
$db = docker ps --filter "label=io.kubernetes.pod.name=sensor-service-db-0" --filter "label=io.kubernetes.container.name=postgres" --format "{{.ID}}"
docker exec $db psql -U sensors -d sensors -c "select count(*) from measurements"
```

## Disponibilidad medida

La sonda [`src/test/k8s/availability-probe.yaml`](https://github.com/jefer10/sensor-service/blob/main/src/test/k8s/availability-probe.yaml) consulta el Service ClusterIP de la API desde un namespace temporal y registra, cada 250 ms, el código HTTP, la latencia y el commit.

**Reinicio de PostgreSQL** al promover el chart `5654462`, el 2026-12-09:

| Medida | Resultado |
| --- | --- |
| Solicitudes | 1.112, de las que 1.097 respondieron 200 (98,65 %) |
| Fallos | 15 `connection refused` y 0 timeouts |
| Indisponibilidad | 9,48 s seguidos (02:23:49.99 → 02:23:59.47 UTC) |
| Latencia | p50 de 8 ms y p99 de 127 ms |

**Causa.** La readiness de la API incluye la base de datos. Con una sola réplica de la API y una de PostgreSQL, el Service queda sin endpoints mientras la base arranca. No es alta disponibilidad: el clúster tiene un nodo.

**Rolling update de la API** con la promoción automática de `65e0f5e` y el rollback a `59eed72`, el 2026-12-09:

| Cambio | Solicitudes | Éxito | Fallos | Sin respuesta |
| --- | --- | --- | --- | --- |
| Promoción `59eed72` → `65e0f5e` | 1.753 | 100 % | 0 | 0 s |
| Rollback `65e0f5e` → `59eed72` | Ventana completa: 3.080 solicitudes, 99,805 % de éxito | | 1 rechazo y 1 timeout | 2,57 s |
| Reanudación `59eed72` → `65e0f5e` | | | 3 rechazos y 1 timeout | 3,16 s |

La latencia de la ventana completa fue de 6,8 ms en p50 y 119 ms en p99. La estrategia `maxSurge: 1` y `maxUnavailable: 0` mantiene un Pod listo durante todo el cambio. Aun así, el Pod saliente puede dejar de aceptar conexiones antes de que el Service retire su endpoint, y esto depende del instante. PostgreSQL no se reinició en ninguno de los tres cambios. Estas cifras son la línea base antes de la mejora.

**Con terminación ordenada** (PR #16, el 2026-12-09). El chart añade:

- `preStop` con la acción nativa `sleep` de 5 s.
- `terminationGracePeriodSeconds` de 40 s.
- Cierre ordenado de Spring Boot con un plazo de 20 s.

Los tres tiempos se configuran en `shutdown.preStopSleepSeconds`, `shutdown.terminationGracePeriodSeconds` y `shutdown.springTimeoutSeconds`. La plantilla falla si la suma del `sleep` y del cierre de Spring no es menor que el plazo de terminación.

| Actualización | Pod saliente | Solicitudes | Éxito | Errores HTTP | Timeouts | Conexión | p50 / p95 / p99 (ms) | Sin respuesta | Rollout |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| U1 transición `65e0f5e` → `a6916f8` | sin `preStop` | 1.770 | 99,831 % | 0 | 3 | 0 | 7,8 / 80,1 / 111,9 | 6,82 s (ajena al cambio de Pod) | 90 s |
| U2 promoción `a6916f8` → `08969b5` | con `preStop` | 1.681 | 100 % | 0 | 0 | 0 | 8,8 / 86,8 / 118,5 | 0 s | 105 s |
| U3 rollback `08969b5` → `a6916f8` | con `preStop` | 414 | 100 % | 0 | 0 | 0 | 9,8 / 84,5 / 111,0 | 0 s | 77 s |
| U4 reanudación `a6916f8` → `08969b5` | con `preStop` | 529 | 100 % | 0 | 0 | 0 | 9,6 / 88,5 / 119,9 | 0 s | 81 s |

U1 se reporta aparte porque el Pod saliente todavía no tenía `preStop`. Su ventana de 6,82 s fue anterior a la sincronización: coincidió con una falta de recursos en el nodo, con readiness en timeout y un pico de CPU. En U2, U3 y U4 el EndpointSlice marcó el Pod saliente como `terminating` en el mismo segundo de la orden de terminación. Spring empezó a cerrar entre 4,4 y 9,7 s después. La API usó entre 176 y 205 MiB por Pod y PostgreSQL entre 46 y 53 MiB.

Los tiempos son valores iniciales validados en este clúster de un nodo. Se revisarán si cambian la carga, los recursos o el número de réplicas.

## Persistencia, disponibilidad y alta disponibilidad

| Concepto | Qué significa aquí | Evidencia | Límite |
| --- | --- | --- | --- |
| **Persistencia** | Los datos sobreviven a la recreación de Pods | PVC y StatefulSet con los mismos UID y las mediciones conservadas tras todos los rollouts y el reinicio de PostgreSQL | Un volumen `hostpath` en un solo nodo no es un backup. Se pierde con el disco o con Docker Desktop |
| **Disponibilidad durante actualizaciones** | La API sigue respondiendo mientras se reemplaza su Pod | 0 fallos en tres actualizaciones con `preStop` (`maxSurge: 1`, `maxUnavailable: 0`) | No cubre el reinicio de PostgreSQL (9,48 s sin respuesta) ni las pausas de la JVM por falta de recursos |
| **Alta disponibilidad** | Tolerancia a la caída de un nodo, de la base o de una zona | **No existe** en este entorno | Hay un nodo, una réplica de PostgreSQL y una de la API en `dev`. No se declara ni se garantiza |

## Backup y restauración de PostgreSQL

Un PVC no es un backup: la StorageClass `hostpath` usa `reclaimPolicy: Delete`, así que borrar el PVC borra los datos, y el volumen vive dentro de la VM de Docker Desktop.

**Backup** (formato custom de `pg_dump`). El archivo contiene datos de la aplicación: guardarlo fuera del repositorio.

```powershell
$db = docker ps --filter "label=io.kubernetes.pod.name=sensor-service-db-0" --filter "label=io.kubernetes.container.name=postgres" --format "{{.ID}}"
docker exec $db pg_dump -U sensors -d sensors --format=custom --no-owner -f /tmp/backup.dump
docker cp "${db}:/tmp/backup.dump" "$HOME\backups\sensors-dev-$(Get-Date -Format yyyyMMddHHmm).dump"
docker exec $db rm /tmp/backup.dump
```

**Restauración.** Primero conviene probarla en un PostgreSQL efímero, sin red, con el mismo digest:

```powershell
$img = 'postgres@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a'
docker run -d --rm --network none -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_USER=sensors -e POSTGRES_DB=sensors --name restore-check $img
docker cp .\respaldo.dump restore-check:/tmp/b.dump
docker exec -u root restore-check chown postgres /tmp/b.dump
docker exec restore-check pg_restore -U sensors -d sensors --no-owner --exit-on-error /tmp/b.dump
docker exec restore-check psql -U sensors -d sensors -c "select count(*) from measurements"
docker stop restore-check
```

Para restaurar sobre `dev`, con autorización y tras un backup previo, copiar el archivo al contenedor de `sensor-service-db-0` y ejecutar `pg_restore --clean --if-exists --no-owner -d sensors`. Restaurar reemplaza los datos actuales.

## Traspaso de Helm CLI a ArgoCD (Etapa 3)

**Completado el 2026-12-08.** ArgoCD adoptó el release sin recrear recursos y es el único gestor de `dev`. El procedimiento real y sus evidencias están en la [guía de ArgoCD](argocd.md): backup verificado, instantánea de UID, diff vacío, sincronización manual con `prune: false` y luego `automated` con `selfHeal`.

Desde entonces no se ejecutan `helm upgrade` ni `helm uninstall` sobre `dev`. Los cambios llegan por la rama `gitops`, que desde la Etapa 4 actualiza el job `Promote to GitOps` ([guía de ArgoCD](argocd.md#promoción-automática-a-gitops-etapa-4)).
