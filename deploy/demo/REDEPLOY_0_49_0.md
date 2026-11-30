# Salud Modelo 0.49.0 — Concertación de citas

La solicitud pública ocupa una pantalla. La persona elige el servicio y puede indicar fecha, hora y sede preferidas. Agenda confirma en el formulario con canal y horario o envía una propuesta para que la persona la acepte desde el portal. La duración inicial es de 60 minutos y el único recurso activo se precarga.

En **Citas desde sala**, el terapeuta designado elige la sesión del día y envía el horario sugerido a **Por agendar**. Agenda confirma el horario acordado si sigue disponible. Si varían fecha, hora, sede o duración, obtiene una nueva aceptación o envía una propuesta. Cada sugerencia conserva la sesión de origen. El permiso de sala está limitado por servicio, sede y vigencia.

## Piloto en Fisioterapia de Campus Mérida

Configurar a las personas designadas por Dirección con el comando `manage_calendar_room grant` y los argumentos `--user`, `--actor`, `--service`, `--site`, `--starts AAAA-MM-DD` y `--ends AAAA-MM-DD`. El comando valida los datos primero y aplica el nombramiento con `--apply`. Para retirar el acceso, usar `manage_calendar_room revoke` con usuario, autorizador, servicio, sede y `--apply`. Las pruebas del piloto deben registrar las acciones y el tiempo que toma acordar una primera cita y confirmar una sugerencia mientras la persona sigue en sala. Las marcas de envío y confirmación permiten calcular el tiempo entre ambas.

## Publicación

El paquete actualiza frontend, backend y worker de `salud-modelo-demo`. La migración 0062 incorpora una hora preferida opcional, las autorizaciones de sala y los pendientes de seguimiento. Se mantiene la recepción pública de solicitudes y el expediente clínico conserva sus indicadores. Los nombramientos de sala requieren autorización específica.

El ejecutor `deploy/demo/redeploy-calendar.py` valida el paquete y la infraestructura propia. La reversión preparada utiliza las imágenes compatibles con la migración 0062 y conserva la agenda en modo consulta para preservar las citas y los pendientes recibidos.

## Verificación del paquete

Paquete `deploy/demo/runtime/releases/0.49.0-20261129T170341Z` preparado el 29/11/2026. El ensayo con la imagen candidata restauró una base sintética de versión 0061 por socket Unix privado y aplicó 0062. Conservó 584 filas de 15 tablas pobladas. Se verificaron las configuraciones de publicación y reversión con 0.48.5 activa.

Pasaron 71 pruebas de agenda, portal y coordinación clínica, una prueba adicional de alternativas con aceptación desde el portal y seis recorridos de navegador. También pasaron TypeScript, OpenAPI y la compilación de producción. Las pruebas incluyeron el rechazo de horarios ocupados, la revocación del acceso de sala, su alcance por sede y la confirmación de una sugerencia sin duplicados.

El usuario autorizó la publicación el 29/11/2026 y 0.49.0 quedó activa. Se aplicó 0062 y se verificaron los respaldos privados, las comprobaciones de Django y el primer ciclo del worker. El portal, la agenda y la ruta de sala respondieron por HTTPS. La API de sala y seguimiento rechazó el acceso sin sesión. Los 23 contenedores protegidos conservaron su identidad e inventario. El expediente clínico sigue deshabilitado. Se comprobó que hay cero nombramientos de sala vigentes antes de la configuración del piloto. La evidencia está en `activated.json` y `publication-smoke.json`.
