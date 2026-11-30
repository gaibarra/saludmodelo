# Salud Modelo 0.50.0 — Recuperación de contraseña

**¿Olvidaste tu contraseña?** abre el formulario de recuperación de **Mi cuenta**. La solicitud devuelve un mensaje uniforme y pone el correo en una cola cifrada. El proceso de envío busca una cuenta activa del portal y remite el enlace al correo registrado. El enlace vence a los 30 minutos. Al guardar la nueva contraseña se invalidan los enlaces emitidos y las sesiones anteriores de esa cuenta. Se encola un aviso de cambio. Quien perdió acceso a su correo puede consultar el canal oficial de soporte.

## Paquete preparado

`deploy/demo/runtime/releases/0.50.0-20261130T151622Z` contiene las imágenes, la migración aditiva 0063 y la reversión a 0.49.4. El paquete mantiene el indicador `PATIENT_PASSWORD_RESET_ENABLED=0`. La reversión conserva el esquema y usa el modo consulta de la agenda.

El ensayo con PostgreSQL por socket privado aplicó la migración 0063 sobre la versión 0062 y conservó 594 filas sintéticas. Se verificaron el arranque del frontend empaquetado, los encabezados de privacidad de la ruta de recuperación, la configuración del proceso de correo y el inventario de los 26 contenedores en ejecución.

Pasaron 60 pruebas de backend, incluida la regresión de acceso al portal y recuperación MFA, y dos recorridos de navegador en escritorio y móvil. Se usó correo sintético. Se verificaron el vencimiento, el uso único, el cierre de sesiones, la separación frente a una cuenta de personal con el mismo correo, los límites y el fallo de SMTP.

## Publicación

La versión 0.50.0 quedó activa el 30/11/2026 con autorización del usuario. Se aplicó la migración 0063 y se verificaron los respaldos privados, el portal y la agenda por HTTPS, las comprobaciones de Django y el ciclo del worker. La recuperación quedó desactivada y el proceso de correo queda pendiente de habilitación. El navegador comprobó que el portal muestra el aviso correspondiente. Los 23 contenedores protegidos conservaron su identidad e inventario. La evidencia quedó en `activated.json` y `publication-smoke.json`.

## Habilitación institucional del correo

1. Confirmar el remitente institucional dedicado, el acceso a SMTP autenticado con TLS y la URL HTTPS oficial de soporte. Validar la entrega desde un entorno de ensayo a un buzón autorizado antes de habilitar la función.
2. Configurar por vía privada `PATIENT_PASSWORD_RESET_KEY` con una clave Fernet exclusiva, `PATIENT_PASSWORD_RESET_ORIGIN=https://plansaludmodelo.online` y `PATIENT_PASSWORD_RESET_SUPPORT_URL`. Compartir la clave de recuperación entre el backend y el proceso de correo. El proxy HTTPS actual reemplaza `X-Forwarded-For` con la IP del cliente y el gateway conserva ese valor. Usar `PATIENT_PASSWORD_RESET_PROXY_HOPS=1` con esa topología.
3. Guardar la conexión PostgreSQL por socket, la configuración del portal y las credenciales SMTP del proceso de correo en `runtime/portal-recovery-mailer.env` con permisos `0600`. El proceso requiere `PATIENT_PORTAL_ENABLED=1`, su propia clave de Django y las variables `PATIENT_PASSWORD_SMTP_HOST`, `PATIENT_PASSWORD_SMTP_PORT`, `PATIENT_PASSWORD_SMTP_USER`, `PATIENT_PASSWORD_SMTP_PASSWORD`, `PATIENT_PASSWORD_SMTP_FROM` y `PATIENT_PASSWORD_SMTP_MODE`. El modo predeterminado usa STARTTLS en el puerto 587. Las credenciales quedan en el proceso de correo.
4. Usar la imagen de backend aprobada con [la plantilla del proceso de correo](compose.portal-recovery.yaml). Esta plantilla usa el proyecto `salud-modelo-demo-recovery`, la red de salida propia y el socket PostgreSQL de Salud Modelo. Preparar una activación posterior con `PATIENT_PASSWORD_RESET_ENABLED=1` en el backend y el proceso de correo. El paquete preparado se conserva como referencia de la versión desactivada.
5. Verificar el flujo con una cuenta de ensayo autorizada, las respuestas neutras, el registro de auditoría y los conteos de envíos fallidos. Para suspender la función, desactivar su indicador en el backend y detener el proceso de correo de Salud Modelo.
