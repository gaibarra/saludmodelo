# Salud Modelo 0.49.4 — Colores de citas y consultas

Las tarjetas y la leyenda del calendario usan una paleta común. Las confirmadas y aceptadas aparecen en verde, las pendientes en ámbar, las asistencias en azul y las inasistencias en rojo. Los estados que requieren gestión aparecen en naranja, los vencimientos en gris azulado, las cancelaciones y retiros en gris y los bloqueos en morado.

La ampliación de la cita, las vistas de lista y la bandeja del personal muestran una etiqueta con el estado. En Mis consultas, pendiente de respuesta es ámbar, respondida es azul y resuelta es verde.

## Paquete

`deploy/demo/runtime/releases/0.49.4-20261130T114127Z` contiene la imagen de frontend y los archivos de publicación y reversión a 0.49.3. Se verificaron TypeScript, la compilación con la paleta compartida, el arranque de la imagen en un contenedor aislado y el inventario de los 26 contenedores activos.

Pasaron cinco recorridos de calendario y bandeja y un recorrido específico de Mis consultas con datos sintéticos. En el calendario se comprobó un contraste de al menos 4.5:1 y la ampliación con ratón y teclado. En Mis consultas se verificó el paso de pendiente a respondida y a resuelta, incluida la lectura en móvil.

## Publicación

La versión 0.49.4 quedó activa el 30/11/2026 con autorización del usuario. El navegador cargó por HTTPS el calendario, la bandeja del personal y Mis consultas y comprobó la paleta con datos sintéticos suministrados localmente. Se verificaron la recepción pública de solicitudes y el rechazo del acceso sin sesión a las API de citas del personal y consultas. Los 25 contenedores protegidos conservaron su identidad e inventario. La evidencia quedó en `activate-verified.json` y `publication-smoke.json`. Queda pendiente la evaluación institucional.
