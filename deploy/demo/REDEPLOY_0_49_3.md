# Salud Modelo 0.49.3 — Lectura de citas en el calendario

Las tarjetas de citas y bloqueos usan texto oscuro y más grande. Al pasar el ratón o enfocar una tarjeta con Tab, aparece una vista ampliada con el nombre, la fecha, el horario y el estado. Escape cierra la ampliación. Pulsar la tarjeta abre el detalle.

## Paquete verificado

El paquete `deploy/demo/runtime/releases/0.49.3-20261129T195348Z` actualiza el frontend y admite reversión a 0.49.2. La compilación de producción contiene la ampliación y la imagen empaquetada sirvió el calendario en un contenedor aislado. Se verificaron ambos archivos de Compose y el inventario de los 26 contenedores activos.

Pasaron cuatro recorridos de navegador con datos sintéticos. Se comprobó el contraste del texto, la ampliación con ratón y teclado y la apertura del detalle. La vista ampliada queda dentro de la ventana y conserva el tamaño de la tarjeta original.

## Publicación

La versión 0.49.3 quedó activa el 29/11/2026 con autorización del usuario. El primer intento volvió a 0.49.2 porque la verificación buscaba un texto anterior en la página de personal. Se actualizó la comprobación de las páginas de personal y calendario, se verificó la reversión y se desplegó la misma imagen candidata.

El navegador cargó el código publicado por HTTPS y, con una cita sintética suministrada localmente, comprobó el contraste y la ampliación con ratón y teclado. La recepción pública de solicitudes siguió disponible. Los 25 contenedores protegidos conservaron su identidad e inventario. La evidencia quedó en `activate-verified.json` y `publication-smoke.json`.
