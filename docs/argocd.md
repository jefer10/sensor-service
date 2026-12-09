# ArgoCD y GitOps en Kubernetes local

Guía de la Etapa 3 ([ADR-006](adr/ADR-006.md)). ArgoCD v3.6.4 corre en el namespace `argocd` del Kubernetes de Docker Desktop. Observa la rama `gitops` de este repositorio y es el **único gestor** del release `sensor-service` en `dev` desde el 2026-12-08. Los comandos son para Windows PowerShell desde la raíz del repositorio y usan siempre el contexto `docker-desktop`.

## Versión e instalación

| Aspecto | Valor |
| --- | --- |
| Versión | v3.6.4 (2026-12-02), último parche de la línea 3.6 |
| Compatibilidad oficial | [Versiones probadas](https://argo-cd.readthedocs.io/en/stable/operator-manual/tested-kubernetes-versions/): 3.6 con Kubernetes v1.37, v1.36, v1.35 y v1.34. El clúster es v1.36.1 |
| Manifiesto | `https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.4/manifests/install.yaml` (fijado por tag, nunca `stable`) |
| SHA-256 del manifiesto | `e26d1a14dac27b38af2929a6936954da00f00d4b9721acae37d2fd1c59b2f88d` (37.260 líneas, 60 objetos) |
| Imágenes ejecutadas | `quay.io/argoproj/argocd@sha256:49f36ec5292e8009ef43e6404bdc123d59c0d52f992f9a6c9ec85e011a735121`, `ghcr.io/dexidp/dex@sha256:933fcd3f523338c847b88ef84a7145fb2fcb7b9917f08418612afeaaa2001777`, `redis@sha256:ef216d85ec44f4fdf7c0e6df2d1757a4734ed32fbb278cabd3181b5a27353b79` |
| Seguridad | Incluye las correcciones de los avisos de 2026: críticos de octubre (ejecución en repo-server, evasión de AppProject con hooks) y altos de noviembre (caída del API server sin autenticación, XSS, sobrescritura de repositorios). Sin avisos publicados después del 2026-12-01 al instalar |
| Consumo medido | Unos 162 MiB en reposo para los 7 Pods. El manifiesto oficial no define requests ni limits |

```powershell
$f = "$env:TEMP\argocd-install-v3.6.4.yaml"
curl.exe -fsSL --proto "=https" --tlsv1.2 -o $f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.4/manifests/install.yaml
if ((Get-FileHash $f).Hash.ToLower() -ne 'e26d1a14dac27b38af2929a6936954da00f00d4b9721acae37d2fd1c59b2f88d') { throw 'checksum distinto' }
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f $f
kubectl wait -n argocd --for=condition=Available deploy --all --timeout=300s
```

`--server-side` es el método que recomienda ArgoCD 3.x: las CRD superan el límite de la anotación de `kubectl apply` en modo cliente. Todos los Services quedan como `ClusterIP`.

## Acceso administrativo local

ArgoCD no se expone con Ingress, LoadBalancer ni ngrok. El acceso es por `port-forward` solo en loopback:

```powershell
kubectl port-forward --address 127.0.0.1 -n argocd svc/argocd-server 8085:443
```

Abrir <https://127.0.0.1:8085>. El certificado es autofirmado: el navegador lo advierte y se acepta solo para esta dirección local.

**Contraseña inicial sin mostrarla.** Este comando la copia al portapapeles sin imprimirla en la terminal ni en los logs:

```powershell
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String((kubectl get secret argocd-initial-admin-secret -n argocd -o jsonpath='{.data.password}'))) | Set-Clipboard
```

1. Iniciar sesión como `admin`, pegando la contraseña.
2. Ir a **User Info → Update Password** y definir una contraseña nueva y robusta. Guardarla en un gestor de contraseñas.
3. Cerrar sesión, volver a entrar con la contraseña nueva y vaciar el portapapeles (`Set-Clipboard -Value ' '`).
4. Comprobar el cambio sin ver el valor: `kubectl get secret argocd-secret -n argocd -o jsonpath='{.data.admin\.passwordMtime}'` debe ser una fecha posterior a la instalación.
5. Solo después eliminar el Secret inicial, como recomienda ArgoCD: `kubectl delete secret argocd-initial-admin-secret -n argocd`.

## AppProject `sensor-service`

[`argocd/project-sensor-service.yaml`](https://github.com/jefer10/sensor-service/blob/main/argocd/project-sensor-service.yaml) limita las Applications del proyecto:

| Restricción | Valor |
| --- | --- |
| Repositorios | Solo `https://github.com/jefer10/sensor-service.git`, que es público, así que no se guardan credenciales de Git |
| Destino | Solo `https://kubernetes.default.svc`, namespace `dev` |
| Recursos de clúster | Ninguno (`clusterResourceWhitelist: []`) |
| Recursos de namespace | `Deployment`, `StatefulSet`, `Service` y `ConfigMap`. Secrets, PVC, RBAC y Jobs quedan fuera |
| Roles y tokens | Ninguno. La administración es del usuario `admin` local |

El proyecto `default` sigue existiendo sin restricciones, porque lo crea la instalación. La Application no lo usa.

## Application `sensor-service-dev`

[`argocd/application-dev.yaml`](https://github.com/jefer10/sensor-service/blob/main/argocd/application-dev.yaml) se aplica con `kubectl apply` y no se gestiona a sí misma:

- **Fuente.** `gitops`, `helm/sensor-service`, `releaseName: sensor-service` y `values-dev.yaml`. Renderiza los mismos nombres y selectores que la instalación con Helm CLI.
- **Sincronización.** `automated` con `selfHeal: true` y **`prune: false`**. Las opciones de sincronización son `PruneLast=true` y `FailOnSharedResource=true`.
- **Borrado de la Application.** No tiene el finalizer `resources-finalizer.argocd.argoproj.io`: borrar la Application no borra los recursos de `dev`.
- **Seguimiento.** Usa la anotación `argocd.argoproj.io/tracking-id`, el método por defecto de la 3.x. No usa etiquetas, así que no interfiere con los selectores `app:`.

## Adopción del release instalado con Helm (evidencias del 2026-12-08)

**1. Backup verificado.** `pg_dump --format=custom` guardado fuera del repositorio, en `%USERPROFILE%\backups\sensor-service\`: 2.658 bytes, SHA-256 `81211b48…`. Su restauración en un PostgreSQL efímero sin red devolvió 3 filas idénticas a las de `dev`.

**2. Instantánea previa.** Se registraron los UID, que no cambiaron después de la adopción:

| Recurso | UID |
| --- | --- |
| Deployment | `dabd91bf…` (generación 2) |
| StatefulSet | `7909adba…` |
| PVC | `df50a29b…` |
| PV | `c1f3ddd8…` |
| Secret `sensor-db` | `273f5991…` (solo clave `password`) |
| Pods | `9afc69ed…` y `489e251e…`, 0 reinicios |
| Imagen | digest `f09021d0…` |

**3. Diff antes de sincronizar.** El chart de `origin/gitops` (`1c3a8cb`) se renderizó con LF y se comparó con `kubectl diff`: **sin diferencias**. Un primer render desde una copia con CRLF cambiaba `checksum/config` y habría provocado un rollout; ArgoCD renderiza en Linux con LF. `.gitattributes` fija ahora `eol=lf` en `helm/` y `argocd/`.

**4. Sincronización manual.** La Application se aplicó sin `automated`. Los 6 recursos figuraban `OutOfSync`, porque aún no tenían la anotación de seguimiento. La sincronización se lanzó con `prune: false`:

```powershell
'{"operation":{"initiatedBy":{"username":"manual-adoption"},"sync":{"revision":"1c3a8cb256fd72c212ea0fdaa63afc79d3942e10","prune":false,"syncOptions":["PruneLast=true","FailOnSharedResource=true"]}}}' | Out-File -Encoding ascii sync.json
kubectl patch application sensor-service-dev -n argocd --type merge --patch-file sync.json
```

**Resultado.** `Succeeded`, `Synced` y `Healthy` en 5 s.

- Cada recurso recibió `tracking-id` y `last-applied-configuration`. El aviso de que faltaba esta última es el esperado al adoptar.
- **Ningún Pod se recreó.** Los UID y los reinicios son iguales.
- El Deployment pasó a la generación 3 por la normalización de `kubectl apply`, sin un ReplicaSet nuevo. El StatefulSet siguió en la generación 1.
- `/api/version` devuelve `59eed72…`, Swagger y OpenAPI responden 200, las 3 mediciones son idénticas y el PVC sigue `Bound`.

**5. Automatización y selfHeal.** Se habilitó `automated` con `selfHeal: true`. Para comprobarlo se escaló el Deployment a mano: `kubectl scale deploy/sensor-service -n dev --replicas=2`.

| Hora (UTC) | Evento |
| --- | --- |
| 01:18:41 | `Synced -> OutOfSync` e `Initiated automated sync` |
| 01:18:42 | El ReplicaSet vuelve de 2 a 1 y la operación termina |
| 01:18:43 | `Healthy` |

El escalado manual alcanzó a crear el Pod `v6tt9`, que se terminó antes de estar Ready. El Pod original siguió funcionando sin reinicios.

## Protecciones del almacenamiento y sus límites

| Protección | Dónde | Qué evita | Límite |
| --- | --- | --- | --- |
| `prune: false` | Application | Que ArgoCD borre recursos que desaparecen de Git | Hay que podar a mano y dejar sin control los recursos huérfanos |
| Sin finalizer | Application | Que borrar la Application borre `dev` | Los recursos quedan sin gestor hasta recrear la Application |
| `Prune=false,Delete=false` | Anotación del StatefulSet en el chart | Que se pode o borre la base aunque se active el prune o el borrado en cascada | Llega a `dev` cuando se promueva a `gitops` (Etapa 4). No protege ante un `kubectl delete` manual |
| `PruneLast=true` | Application | Que el prune ocurra antes de que el resto esté sano | Solo ordena, no impide |
| `persistentVolumeClaimRetentionPolicy: Retain` | StatefulSet | Que el PVC se borre al eliminar o escalar el StatefulSet | No protege ante un borrado directo del PVC o del namespace |
| PVC y Secret fuera del chart y del AppProject | Chart y AppProject | Que ArgoCD los modifique o borre | Sus cambios no se rigen por GitOps |
| Sin `Replace=true` ni `Force=true` | Application y chart | Que se recreen recursos persistentes | Un cambio de campo inmutable fallará y exigirá intervención manual |

La StorageClass `hostpath` sigue con `reclaimPolicy: Delete`: si se borra el PVC o el namespace, se pierden los datos. Un backup es la única recuperación real.

## Reglas operativas desde la adopción

- No ejecutar `helm upgrade` ni `helm uninstall` sobre `dev`. Los cambios llegan por la rama `gitops`.
- Los Secrets de release de Helm (`sh.helm.release.v1.sensor-service.v1` y `.v2`) se conservan como evidencia histórica. ArgoCD no los usa, y borrarlos no elimina recursos.
- Antes de activar `prune: true`, revisar los recursos que podría eliminar. Hoy son los 6 del chart, y el StatefulSet ya lleva `Prune=false`.
- La rama `gitops` está protegida contra force push y eliminación, con historial lineal, también para administradores. No exige PR para que la automatización de la Etapa 4 pueda escribir en ella. Ningún workflow se dispara con un push a `gitops`.

## Comandos de verificación

```powershell
kubectl get application sensor-service-dev -n argocd -o jsonpath='{.status.sync.status} {.status.health.status} {.status.sync.revision}'
kubectl get application sensor-service-dev -n argocd -o jsonpath='{.status.operationState.phase} {.status.operationState.message}'
kubectl get deploy,sts,pvc -n dev
kubectl get pods -n dev -o custom-columns=POD:.metadata.name,IMAGEID:.status.containerStatuses[0].imageID
```
