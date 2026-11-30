# Salud Modelo 0.48.5

Al seleccionar una tarjeta de «Por agendar» se abre «Agendar solicitud» en un modal. Se carga la misma ficha que usa «Agendar y confirmar cita», con persona, servicio, sede, fecha solicitada, disponibilidad escrita y motivo general. Si existe una fecha solicitada, Inicio usa ese día aunque la fecha haya pasado. La hora precargada sigue siendo editable y la disponibilidad escrita se muestra como la capturó la persona.

La agenda revisa las fechas y los recursos al pulsar «Revisar disponibilidad y fechas». Desde «Por agendar» el personal puede guardar una propuesta o confirmar con aceptación expresa. El acceso «Agendar y confirmar cita» exige aceptación para guardar. El modal se puede cerrar con el botón o con Escape.

## Verificación

Pasaron dos recorridos de navegador con PostgreSQL temporal por socket Unix. Se verificaron ambos accesos al modal, el cierre y la devolución de foco con Escape, la precarga de una fecha pasada, su rechazo al revisar, la detección de un horario ocupado y la confirmación presencial y telefónica. También pasaron TypeScript, la compilación de producción y el arranque de la imagen en un contenedor aislado.

## Publicación

El paquete sustituye el frontend de `salud-modelo-demo` y puede revertirse a 0.48.4.

Se preparó `deploy/demo/runtime/releases/0.48.5-20261129T160728Z` el 29/11/2026. Se verificaron los manifiestos de publicación y reversión con 0.48.4 activa. La evidencia está en `preparation-smoke.json`.

El usuario autorizó la publicación el 29/11/2026 y 0.48.5 quedó activa. Por HTTPS se comprobaron ambos accesos al modal y los archivos que muestran las preferencias de la solicitud. El catálogo mantuvo habilitada la recepción pública y la API de solicitudes rechazó el acceso sin sesión. Los 25 contenedores protegidos conservaron su identidad e inventario. Las pruebas funcionales usaron datos sintéticos en aislamiento. La evidencia está en `activate-verified.json` y `publication-smoke.json`.
