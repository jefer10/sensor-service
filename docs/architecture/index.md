# Arquitectura propuesta

GitHub Actions (runner alojado) compila, prueba y analiza el código; publica una imagen GHCR y actualiza la rama `gitops`. ArgoCD local consulta esa rama y sincroniza el chart. Los Pods stateless consultan PostgreSQL con PVC. El acceso remoto mediante ngrok será habilitado únicamente después de proteger la API de demostración.

## Archify

Pendiente generar diagramas HTML reales con un agente compatible, revisarlos y guardarlos en esta carpeta. No se presentan diagramas ficticios como generados por Archify.

Vistas previstas: solución, componentes, despliegue y secuencia CI/CD.
