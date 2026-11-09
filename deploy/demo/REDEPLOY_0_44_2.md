# Directorio cerrado y filtro de programa · 0.44.2

Publicación de backend/frontend autorizada expresamente el 03/11/2026 con respaldo e interrupción propia. Sin migraciones ni cargas iniciales; conserva worker, base y demás aplicaciones.

Construcción con `build-release-image.py` y artefacto `.next-demo` previamente compilado con `SALUD_DEMO_BUILD=1 BACKEND_URL=http://backend:8000`. Preparador `prepare-directory-filter.py` comprueba fecha y contenido del artefacto y genera imágenes fijadas, inventario, respaldo y ensayo de recuperación.

Activación mediante `redeploy-school-profile.py activate <paquete>` después del preflight. Verificar en ambas escuelas con `verify-directory-filter.cjs <paquete>`: inicialmente cerrado, programa real, filtro en API/listado, limpiar filtros, móvil, recarga cerrada y cierre de sesión; sin crear registros.

Reversión: `redeploy-school-profile.py rollback <paquete>` conserva la base y las cuentas/solicitudes recibidas. No restaurar automáticamente un respaldo anterior.

Publicada y verificada: `runtime/releases/0.44.2-20261103T120656Z`. Evidencia HTTPS en `directory-https-verification.json`; respaldos y ensayo en paquete. Django correcto, cero migraciones pendientes y 21 contenedores protegidos intactos.
