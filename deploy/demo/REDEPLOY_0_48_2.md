# Salud Modelo 0.48.2

En «Mis pendientes → Revisar solicitud», el personal con permiso de agenda puede elegir «Agendar y confirmar cita». Se abre el formulario con la persona y el servicio de la solicitud. Cuando hay una sede preferida con recursos activos, queda seleccionada inicialmente. El personal revisa la disponibilidad del horario y, después de acordarlo con la persona, registra su aceptación expresa por teléfono o presencial para confirmar la cita.

La cita queda ligada a la solicitud original. El personal puede abrir el comprobante desde el detalle de la cita. «Proponer cita» sigue disponible para solicitar una aceptación posterior.

## Verificación

Pasaron 39 pruebas de agenda y permisos y dos recorridos de navegador con PostgreSQL aislado por socket privado. El navegador confirmó citas por ambos canales desde solicitudes sintéticas, verificó el rechazo de un horario ocupado y comprobó el regreso a la solicitud ya agendada. La compilación de producción incluyó la comprobación de TypeScript y arrancó en un contenedor desechable sin red.

## Publicación

El paquete actualiza la imagen frontend del proyecto `salud-modelo-demo`. Reutiliza las operaciones de reserva y confirmación ya publicadas y se revierte con la imagen 0.48.1.

Se preparó `deploy/demo/runtime/releases/0.48.2-20261129T042903Z` el 28/11/2026, con marca UTC en el nombre. Se verificaron las configuraciones de publicación y reversión con 0.48.1 activa y el inventario de los 26 contenedores en ejecución.

El usuario autorizó la publicación el 29/11/2026 y 0.48.2 quedó activa. Por HTTPS se verificaron «Mis pendientes», la ruta directa de la solicitud y el formulario de confirmación asistida. La API de solicitudes rechazó el acceso sin sesión y el catálogo mantuvo habilitada la recepción pública. Los 25 contenedores protegidos conservaron su identidad e inventario. Las pruebas que guardaron citas usaron datos sintéticos en el entorno aislado. La evidencia está en `activate-verified.json` y `publication-smoke.json` del paquete.
