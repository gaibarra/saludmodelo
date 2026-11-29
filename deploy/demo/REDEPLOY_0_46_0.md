# Publicación revisable · Salud 0.46.0

Publicado el 09/11/2026 con autorización específica: backend/frontend, migración 0052 y catálogo de Salud aplicados. Worker, otras aplicaciones, puertos, certificados y configuración del VPS conservados.

Paquete: `deploy/demo/runtime/releases/0.46.0-20261109T143637Z`. Imágenes fijas, rollback y respaldo con restauración ensayada. Migración 0052 conserva los 9,793 registros originales de 51 tablas pobladas. La prueba del catálogo creó tres ámbitos sin confirmar (Nutrición comunitaria y dos externos), renombró tres servicios y una sede, no modificó ningún nombramiento y confirmó idempotencia.

Después de recibir autorización, ejecutar `redeploy-school-profile.py check` y `activate` sobre el paquete. El runner respalda antes y durante la breve parada del backend, conserva archivos y sustituye únicamente backend/frontend. La migración amplía opciones de roles; no asigna personas.

Para el catálogo, con respaldo conservado y autorización, primero revisar el ensayo actual:

```sh
docker exec salud-modelo-demo-backend-1 python manage.py configure_health_units --school 1 --campus 3 --actor gibarra@modelo.edu.mx
```

La agrupación campus 3 pertenece a Universidad Modelo y no implica que los hospitales se ubiquen dentro del campus. Confirmar que las diferencias sean las revisadas; aplicar el mismo comando con `--apply`. La ejecución usa una transacción y auditoría. No crea nombramientos ni recursos o contactos.

Verificar HTTPS y menú de las cuentas existentes sin crear alumnos/citas ficticios. Verificar catálogo y conservación de cuentas/roles, así como inventario de contenedores protegidos. Los recorridos de nuevos roles se probaron en entorno privado; Dirección debe efectuar los nombramientos reales.

Reversión: retornar a imágenes previas manteniendo la migración aditiva y los nombres/filas nuevos, así como todas las capturas recibidas. No restaurar automáticamente una base anterior. Suspender nuevos nombramientos si se vuelve a una versión sin estos roles, hasta reactivar la versión que los entiende.

Resultado: HTTPS y navegador autenticado aprobados; 21 contenedores protegidos intactos. Evidencias en activated.json, verified-20261109T150909Z.json, health-catalog-applied.json, health-https-verification.json y staff-https-verification.json dentro del paquete. Respaldos de activación y archivos privados conservados.
