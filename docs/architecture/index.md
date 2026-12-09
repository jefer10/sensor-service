# Arquitectura propuesta

GitHub Actions (runner alojado) compila y prueba el código una sola vez con `mvn verify`, lo analiza con JaCoCo, PIT, pytest, SonarQube y Trivy, y empaqueta en la imagen ese mismo JAR, verificado por SHA-256 ([ADR-019](../adr/ADR-019.md)). Antes de publicarla en GHCR por digest, arranca la imagen contra un PostgreSQL efímero para una prueba funcional. Después genera un parche Helm y el job `Promote to GitOps` lo confirma en la rama protegida `gitops`, sin acceso al clúster ([ADR-006](../adr/ADR-006.md)). ArgoCD local consulta esa rama y sincroniza el chart. Los Pods stateless consultan PostgreSQL con PVC. El acceso remoto mediante ngrok será habilitado únicamente después de proteger la API de demostración.

## Archify

Trece vistas interactivas generadas con Archify v3.3.5 desde el commit `1000876` y revisadas: C4 de contexto, contenedores y componentes, solución, despliegue, pipeline CI/CD, Build Once, secuencias de despliegue y de rolling update, rollback, persistencia, observabilidad y acceso remoto. Distinguen lo validado, lo implementado, lo propuesto y lo pendiente.

- [Catálogo, validación y regeneración](README.md)
- [Índice interactivo](html/index.html), que se abre en local y sin conexión
- [ADR-014](../adr/ADR-014.md)
