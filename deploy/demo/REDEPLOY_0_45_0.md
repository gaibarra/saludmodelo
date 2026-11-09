# Mis pendientes para colaboradores · 0.45.0

Publicado el 03/11/2026 con autorización específica del usuario: backend/frontend exclusivamente. Worker, infraestructura y datos conservados; sin migraciones ni bootstrap.

Construcción: SALUD_DEMO_BUILD=1 BACKEND_URL=http://backend:8000 npm run build en frontend; build-release-image.py con tags 0.45.0; prepare-staff-workspace.py valida artefacto e inventario, respalda y ensaya restauración privada, fija imágenes y reversión.

Después de autorización específica, ejecutar redeploy-school-profile.py check y activate con la ruta del paquete. Revalidar aislamiento y huellas; no omitir controles si cambió el inventario. Se generan respaldos actualizados y copia privada antes de sustituir únicamente backend/frontend.

Verificación HTTPS: verify-staff-workspace.cjs recibe ruta del paquete, VERIFY_STAFF_USERNAME de cuenta existente autorizada y contraseña por stdin, nunca en argumentos ni registros. Consulta resumen, menú, móvil y solicitud concreta si existe; no envía propuestas, mensajes, confirmaciones ni registra alumnos. No restablecer contraseñas si cambió la credencial.

La reversión con redeploy-school-profile.py rollback conserva la base y registros recibidos; retorna ambas imágenes a 0.44.3. Nunca restaurar automáticamente una base anterior.

Paquete preparado: `runtime/releases/0.45.0-20261103T131545Z`. Respaldo ensayado: 9,793 registros originales en 51 tablas pobladas; esquema 0051 sin cambios. Preflight de imágenes, configuración e inventario aprobado. Activado tras autorización específica. Verificación HTTPS autenticada aprobada: Mis pendientes, menú de agenda limitado a tres módulos, apertura de solicitud concreta y móvil. Django check y migrate --check aprobados. Inventario confirma 21 contenedores protegidos intactos. Respaldos previos y con backend detenido conservados; no se modificaron registros operativos durante el recorrido de navegador.
