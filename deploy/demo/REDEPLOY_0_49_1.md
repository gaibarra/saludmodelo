# Salud Modelo 0.49.1 — Confirmación telefónica

En la ficha de una propuesta pendiente, **Confirmar aceptación por teléfono** pide quién aceptó y una casilla para confirmar que acordó la fecha, hora y sede. El servidor registra la fecha y hora al guardar. Las confirmaciones anteriores conservan su historial y los reintentos conservan la marca de tiempo original.

## Paquete verificado

El paquete `deploy/demo/runtime/releases/0.49.1-20261129T180918Z` incluye frontend, backend y worker. La base de producción ya está en la migración 0062. La reversión preparada usa las imágenes 0.49.0, con la agenda en modo consulta y los datos conservados.

Pasaron 44 pruebas de agenda, el recorrido de navegador de aceptación desde la cuenta y por teléfono, la validación de OpenAPI, TypeScript y la compilación de producción. En el ensayo de restauración por socket privado se conservaron 584 filas sintéticas. Se verificaron los archivos de Compose y el inventario de los contenedores en ejecución.

## Publicación

La versión 0.49.1 quedó activa el 29/11/2026 con autorización del usuario. Se actualizaron frontend, backend y worker de Salud Modelo. La migración 0062 ya estaba aplicada. Se verificaron por HTTPS el formulario nuevo, el portal y la agenda, además de la recepción pública y el rechazo de las solicitudes sin sesión a la API de personal. Pasaron las comprobaciones de Django y el ciclo del worker. Se verificaron los respaldos privados y el inventario de los 23 contenedores protegidos. Los resultados quedaron en `publication-smoke.json` dentro del paquete.
