# Arquitectura propuesta

GitHub Actions (runner alojado) compila y prueba el código una sola vez con `mvn verify`, lo analiza con JaCoCo, PIT, pytest, SonarQube y Trivy, y empaqueta en la imagen ese mismo JAR, verificado por SHA-256 ([ADR-019](../adr/ADR-019.md)). Antes de publicarla en GHCR por digest, arranca la imagen contra un PostgreSQL efímero para una prueba funcional. Después genera un parche Helm para revisión; la actualización de la rama `gitops` corresponde a la fase de despliegue. ArgoCD local consulta esa rama y sincroniza el chart. Los Pods stateless consultan PostgreSQL con PVC. El acceso remoto mediante ngrok será habilitado únicamente después de proteger la API de demostración.

## Archify

Pendiente generar diagramas HTML reales con un agente compatible, revisarlos y guardarlos en esta carpeta. No se presentan diagramas ficticios como generados por Archify.

Vistas previstas: solución, componentes, despliegue y secuencia CI/CD.
