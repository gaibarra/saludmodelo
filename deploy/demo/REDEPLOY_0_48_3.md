# Salud Modelo 0.48.3

En «Mis pendientes → Revisar solicitud → Agendar y confirmar cita», Inicio propone la próxima hora en punto en la zona horaria de la sede y la duración inicia en 60 minutos. Ambos campos se pueden editar. Un cambio de sede recalcula el inicio si el personal todavía no lo ha editado.

El formulario marca el único recurso activo del servicio en la sede elegida. Si hay varios, el personal selecciona los que necesita. Puede desmarcar el recurso preseleccionado. La agenda verifica la disponibilidad del horario y de los recursos antes de registrar la aceptación del paciente.

## Verificación

Dos recorridos de navegador con datos sintéticos comprobaron la precarga de minutos y duración, el cambio de día a medianoche y la selección de recursos en dos sedes con zonas horarias distintas. También comprobaron que se respetan las ediciones manuales y el rechazo de un horario ocupado. PostgreSQL de pruebas usó un socket Unix privado. Pasaron TypeScript, la compilación de producción y el arranque de la imagen en un contenedor desechable sin red.

## Publicación

El paquete sustituye el frontend de `salud-modelo-demo` y puede revertirse a 0.48.2.

Se preparó `deploy/demo/runtime/releases/0.48.3-20261129T113658Z` el 29/11/2026. Se verificaron las configuraciones de publicación y reversión, la versión activa 0.48.2 y el inventario de los 26 contenedores en ejecución. El paquete contiene la evidencia en `preparation-smoke.json`.

El usuario autorizó la publicación el 29/11/2026 y 0.48.3 quedó activa. Por HTTPS se verificaron las rutas de pendientes, solicitudes y calendario, junto con el código publicado que inicializa la próxima hora en punto, la duración y el recurso único. La API de solicitudes rechazó el acceso sin sesión y el catálogo confirmó la recepción pública. Los 25 contenedores protegidos conservaron su identidad e inventario. Las pruebas funcionales del formulario usaron datos sintéticos en el entorno aislado. La evidencia quedó en `activate-verified.json` y `publication-smoke.json`.
