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

Swagger: <http://127.0.0.1:8090/swagger-ui/index.html>. `port-forward` se conecta a un solo Pod: no sirve para demostrar el balanceo y hay que reiniciarlo cuando el Pod cambia.

## Limitación de `kubectl exec` en Docker Desktop

En este clúster, `kubectl exec` falla con `server gave HTTP response to HTTPS client`, por el canal de streaming del runtime de Docker Desktop. `kubectl logs` y `port-forward` sí funcionan. Para comandos puntuales dentro de un contenedor se usa `docker exec` sobre el contenedor que crea Kubernetes, localizado por sus etiquetas:

```powershell
$db = docker ps --filter "label=io.kubernetes.pod.name=sensor-service-db-0" --filter "label=io.kubernetes.container.name=postgres" --format "{{.ID}}"
docker exec $db psql -U sensors -d sensors -c "select count(*) from measurements"
```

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

El release se instaló con Helm CLI. ArgoCD debe adoptarlo sin recrear recursos y, desde ese momento, ser el único mecanismo que lo gestione.

1. **Mismos parámetros.** La Application usa el namespace `dev`, `releaseName: sensor-service`, la ruta `helm/sensor-service` y `values-dev.yaml`. Así renderiza los mismos nombres y selectores. El selector del Deployment y del StatefulSet es inmutable: si cambiara, Kubernetes rechazaría la actualización.
2. **Datos protegidos.** El PVC lo crea el StatefulSet y no forma parte del render de Helm: ArgoCD no lo gestiona ni lo poda. El StatefulSet retiene su PVC (`whenDeleted: Retain`). El Secret `sensor-db` está fuera del chart y ArgoCD lo ignora. Antes de la primera sincronización se hace un backup.
3. **Primera sincronización manual.** La Application se aplica primero sin `syncPolicy.automated`, se revisa el diff en ArgoCD, que debe quedar vacío o mostrar solo etiquetas o anotaciones, y se sincroniza manualmente. Se comprueba que el ReplicaSet, el Pod de PostgreSQL y el UID del PVC no cambian.
4. **Fin del control de Helm CLI.** ArgoCD aplica los manifiestos con `helm template` y no usa los Secrets de release de Helm. Después del traspaso no se vuelve a ejecutar `helm upgrade` ni `helm uninstall` sobre `dev`. El Secret `sh.helm.release.v1.sensor-service.v1` se conserva como evidencia histórica hasta que se decida retirarlo. Borrarlo no elimina recursos.
5. **Automatización y prune.** Se habilita `automated` con `selfHeal: true`. `prune: true` se activa con la opción `PruneLast=true`, y los recursos sensibles, como el StatefulSet, llevan la anotación `argocd.argoproj.io/sync-options: Prune=false`. Esto evita que un error en Git borre la base.
