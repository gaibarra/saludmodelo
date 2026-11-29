# Publicación 0.46.2 — sólo backend

Publicada el 20/11/2026 con autorización expresa del usuario. Paquete: `runtime/releases/0.46.2-20261120T143250Z`. Runner `redeploy-backend.py`: sólo detiene/reemplaza backend y protege frontend junto con worker y otras aplicaciones. Sin cambios de puertos, certificados o configuración compartida.

Preparación: imagen backend probada, respaldo y ensayo de restauración por socket Unix privado; 9,807 registros/51 tablas conservados. No migraciones nuevas. Activación conserva respaldos previo/pausado y archivos privados, imagen anterior y configuración de reversión.

Verificación: Django y migrate --check aprobados; HTTPS con Gladys verifica acceso, formulario, selección de Luis sin enviar, servicio único Fisioterapia y ausencia de autoridad institucional. Sin modificar contraseña ni registros operativos. 22 contenedores protegidos intactos.

Reversión con `redeploy-backend.py rollback` sobre el paquete: conserva datos y nombramientos; no restaurar base anterior. La imagen anterior vuelve a dejar vacío el selector de personas del delegado. Evidencia en activated.json, verified-*.json, delegate-https.json y rehearsal.json.
