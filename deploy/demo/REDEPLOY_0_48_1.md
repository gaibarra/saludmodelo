# Salud Modelo 0.48.1

«Revisar solicitud» abre la ficha seleccionada desde «Mis pendientes». El módulo «Atención y agenda» reconoce tanto el calendario como la ruta de solicitudes. La API sigue comprobando los permisos vigentes de cada servicio al consultar y responder una solicitud.

## Verificación

La prueba de referencia reprodujo el regreso a «Mis pendientes» sin mostrar la ficha. El recorrido de regresión comprueba el enlace, la recarga de la ficha, el envío de una petición de información y el paso a «En espera del usuario». También comprueba el retorno a «Mis pendientes» cuando una cuenta sin función abre la ruta directamente. Las pruebas de la API cubren las solicitudes de otra escuela y el acceso revocado.

Pasaron los tres recorridos de navegador, las 16 pruebas del espacio de trabajo y la comprobación de TypeScript. La compilación de producción incluye `/solicitudes-servicio` y la imagen inició correctamente en un contenedor temporal con red deshabilitada.

## Publicación

La actualización sustituye el frontend del proyecto `salud-modelo-demo` y recarga su gateway. El paquete fija por ID la imagen nueva y la de reversión. Sus dos configuraciones de Compose difieren únicamente en la imagen frontend.

El paquete `0.48.1-20261128T121104Z` está en `deploy/demo/runtime/releases`. La preparación verificó las dos configuraciones de Compose y el inventario de los 26 contenedores en ejecución.

Ejecutar `python3 deploy/demo/redeploy-interface.py activate <paquete>` con la autorización de publicación. El runner valida el inventario, verifica HTTPS y repone el frontend anterior si falla la activación. La reversión explícita usa `python3 deploy/demo/redeploy-interface.py rollback <paquete>`.

El usuario autorizó la publicación el 28/11/2026 y 0.48.1 quedó activa. Por HTTPS se verificaron «Mis pendientes», el calendario, la ruta directa de solicitudes y el código actualizado de acceso a agenda. La API de solicitudes rechazó el acceso sin sesión y el catálogo confirmó la recepción pública de solicitudes. Los 25 contenedores protegidos conservaron su identidad e inventario. La ficha y el envío de una respuesta se probaron con datos sintéticos en el entorno aislado. La evidencia está en `activate-verified.json` y `publication-smoke.json` del paquete.
