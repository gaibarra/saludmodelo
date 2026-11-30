# Salud Modelo 0.50.1 — Enlace para recuperar contraseña

**¿Olvidaste tu contraseña?** aparece debajo de **Ingresar** en «Mi cuenta». La página de recuperación muestra el aviso de disponibilidad cuando el envío está desactivado. Una vez habilitado el SMTP, el mismo enlace abre el formulario para solicitar el correo.

## Paquete

`deploy/demo/runtime/releases/0.50.1-20261130T153454Z` actualiza el frontend con reversión a 0.50.0. Pasaron TypeScript, la compilación de producción y el arranque de la imagen en un contenedor aislado. Se verificaron los archivos de Compose y el inventario de los 26 contenedores activos. La publicación y la habilitación del correo tienen autorizaciones separadas.

Pasaron tres pruebas de navegador con datos sintéticos. Se comprobó la navegación al aviso con el envío desactivado y la recuperación por correo con el envío habilitado en escritorio y móvil.

## Publicación

La versión 0.50.1 quedó activa el 30/11/2026 con autorización del usuario. Se comprobó por HTTPS en escritorio y móvil que el enlace aparece debajo de **Ingresar** y abre el aviso de disponibilidad. La API confirmó que la recuperación sigue desactivada y que la recepción pública de solicitudes está habilitada. Los 25 contenedores protegidos conservaron su identidad e inventario. La evidencia quedó en `activate-verified.json` y `publication-smoke.json`.
