# Salud Modelo 0.49.2 — Horarios de atención y bloqueos

Las vistas **Día** y **Semana** abren en el horario de atención de los recursos visibles. La vista compacta oculta los tramos entre turnos sin atención y conserva visibles las citas registradas. **Ver día completo** muestra las 24 horas y los bloqueos fuera de esos turnos.

Dirección puede registrar un curso, reunión o cierre desde **Bloquear horario** o al elegir un tramo fuera de atención en el día completo. Puede incluir varios recursos de una sede. El cierre impide reservar esos recursos. Si hay una cita o propuesta vigente, el sistema pide resolverla antes de guardar. Desde el detalle se puede retirar el bloqueo. El motivo solo se muestra a quien administra todos los servicios del recurso.

## Verificación del paquete

Paquete preparado en `deploy/demo/runtime/releases/0.49.2-20261129T193856Z` el 29/11/2026. Incluye frontend, backend y worker. Usa la migración 0062, ya aplicada en producción. La reversión preparada usa las imágenes 0.49.1 y conserva los bloqueos almacenados.

Pasaron 46 pruebas de agenda, cuatro recorridos de navegador, la validación de OpenAPI, TypeScript y la compilación de producción. En una restauración por socket privado se conservaron 584 filas sintéticas. Se verificaron el arranque del frontend empaquetado, ambos archivos de Compose y el inventario de 26 contenedores activos.

## Publicación

La versión 0.49.2 quedó activa el 29/11/2026 con autorización del usuario. Se actualizaron frontend, backend y worker de Salud Modelo. La migración 0062 ya estaba aplicada. Se comprobó en un navegador que el calendario carga por HTTPS el código de los horarios y bloqueos de esta versión. La API de bloqueos rechazó el acceso sin sesión y el portal mantuvo la recepción de solicitudes. Pasaron las comprobaciones de Django y el ciclo del worker. Se verificaron los respaldos privados y el inventario de los 23 contenedores protegidos. Los resultados quedaron en `publication-smoke.json` dentro del paquete. Queda pendiente la evaluación institucional.
