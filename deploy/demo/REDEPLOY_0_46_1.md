# Salud Modelo 0.46.1 — publicada

Autorización expresa del usuario para backend/frontend, respaldo y breve interrupción propia. Publicada el 09/11/2026 mediante `redeploy-school-profile.py`; paquete `runtime/releases/0.46.1-20261109T210134Z`.

Imágenes construidas con contexto limitado; frontend .next-demo comprobado. Respaldo de preparación, previo a activación, con backend pausado y archivos privados conservados. Restauración por socket Unix privado: 9,799 registros originales de 51 tablas conservados. Sin nuevas migraciones, bootstrap, carga de demostración ni cambios de catálogo.

HTTPS autenticado: formulario académico de Salud, sede existente/espacio externo, aislamiento de Odontología y móvil aprobados. Página pública de Nutrición identifica ambas sedes. No se guardaron cuentas, programas, sedes o solicitudes de prueba. Django y migraciones aprobados. Evidencia: `activated.json`, `verified-20261109T210214Z.json`, `health-programs-https.json`, `rehearsal.json`.

Worker y 21 contenedores protegidos sin cambios. Sin modificación de puertos, certificados o configuración compartida del VPS.

Reversión: `redeploy-school-profile.py rollback` sobre el paquete conserva la base y registros recibidos. No restaurar automáticamente un respaldo anterior; 0.46.0 ya reconoce ámbitos académicos. Revisar el inventario antes de cualquier nueva operación.
