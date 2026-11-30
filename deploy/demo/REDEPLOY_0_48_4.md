# Salud Modelo 0.48.4

La ficha «Agendar y confirmar cita» toma la hora de contacto del servidor y la muestra en la zona de la sede. Si el personal introduce una hora futura, el formulario indica cómo corregirla. Los errores de confirmación se muestran junto al botón, con los datos capturados aún disponibles.

Las casillas del calendario conservan su ancho junto a la etiqueta. El ajuste permite leer los recursos, las fechas revisadas y las opciones de aceptación en el panel angosto.

## Verificación

Pasaron dos recorridos de navegador con PostgreSQL temporal por socket privado. Se probó un equipo con el reloj adelantado una hora, una hora de contacto introducida en el futuro, un rechazo HTTP 400 por un campo de aceptación y la confirmación posterior a la corrección. El panel de 390 px quedó sin desplazamiento horizontal. Pasaron TypeScript, la compilación de producción y el arranque de la imagen en aislamiento.

## Publicación

El paquete actualiza el frontend de `salud-modelo-demo`. La reversión recupera la imagen 0.48.3.

Paquete `deploy/demo/runtime/releases/0.48.4-20261129T132204Z` preparado el 29/11/2026. Las configuraciones de publicación y reversión pasaron la verificación con la versión 0.48.3 activa.

El usuario autorizó la publicación el 29/11/2026 y 0.48.4 quedó activa. Por HTTPS se verificaron las rutas de pendientes, solicitudes y calendario, la hora de contacto basada en el servidor y el ajuste de ancho de las casillas. La API rechazó el acceso sin sesión y el catálogo confirmó la recepción pública de solicitudes. Los 25 contenedores protegidos conservaron su identidad e inventario. La confirmación funcional se probó con datos sintéticos en aislamiento. La evidencia quedó en `activate-verified.json` y `publication-smoke.json`.
