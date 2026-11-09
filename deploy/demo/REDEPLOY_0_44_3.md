# Nombramientos en detalle de cuenta · 0.44.3

Publicación backend/frontend autorizada por el usuario el 03/11/2026 («publicalo»), con respaldo e interrupción propia. Paquete: `runtime/releases/0.44.3-20261103T122327Z`.

Artefacto .next-demo comprobado e imágenes fijadas; respaldo y restauración por socket privado preservan 9,793 filas en 51 tablas pobladas. Sin migraciones ni datos precargados. Worker e infraestructura conservados.

Activación con `redeploy-school-profile.py activate <paquete>`. Verificación HTTPS de ambas escuelas: `node deploy/demo/verify-account-assignments.cjs <paquete>`, sólo consultas, sin cuentas ni nombramientos nuevos. Evidencia privada en el paquete.

Reversión mediante `redeploy-school-profile.py rollback <paquete>` devuelve imágenes de 0.44.2 conservando la base, cuentas e historial recibidos. No restaurar automáticamente una base anterior.

Activación y verificación completadas. Evidencia: account-assignments-https.json y capturas de detalle en el paquete; Django correcto, cero migraciones pendientes y 21 contenedores protegidos sin cambios.
