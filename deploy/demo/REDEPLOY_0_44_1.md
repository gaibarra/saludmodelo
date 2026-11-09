# Ficha de nombramientos · 0.44.1

Paquete inicial publicado y sustituido por corrección de frontend: `runtime/releases/0.44.1-20261103T000447Z` (marca UTC; 2 de noviembre en México).

Backend y frontend únicamente; worker conservado, sin migraciones ni datos operativos nuevos. Específico: [NOMBRAMIENTOS_0_44_1.md](../../docs/NOMBRAMIENTOS_0_44_1.md).

30 pruebas backend, navegador de suplencia/revocación y build aprobados. Respaldo ensayado por socket privado: 9,671 filas conservadas en 47 tablas pobladas, esquema 0051. Inventario de infraestructura y aplicaciones protegidas verificado por preflight. Imágenes fijadas y reversión preparadas en manifest.json.

Después de autorización específica, volver a comprobar preflight. Si cambia el inventario, revisar y preparar nuevamente; no omitir controles.

```sh
python3 deploy/demo/redeploy-school-profile.py check deploy/demo/runtime/releases/0.44.1-20261103T000447Z
python3 deploy/demo/redeploy-school-profile.py activate deploy/demo/runtime/releases/0.44.1-20261103T000447Z
```

La activación realiza respaldos actualizados y breve interrupción propia. Verificar por HTTPS la ficha del nombramiento 5 y sus datos sin enviar formularios. No configurar recursos reales automáticamente. En caso necesario:

```sh
python3 deploy/demo/redeploy-school-profile.py rollback deploy/demo/runtime/releases/0.44.1-20261103T000447Z
```

Reversión de imágenes, conservando base, cuentas y solicitudes recibidas. No restaurar automáticamente el respaldo previo.

## Publicación completada · 2 de noviembre de 2026

Autorización expresa recibida. Backend publicado con respaldos previo, con backend detenido y archivos privados en el paquete inicial. Sin migraciones pendientes. La verificación HTTPS detectó que la primera imagen frontend incluía una compilación antigua de `.next-demo`; se corrigió compilando explícitamente con `SALUD_DEMO_BUILD=1 BACKEND_URL=http://backend:8000` y sustituyendo sólo el frontend.

Paquete final activo: `runtime/releases/0.44.1-20261103T002635Z`. Conserva inventario, imágenes, respaldo adicional restaurado (9,675 filas/47 tablas) y evidencia de corrección. La preparación incorpora comprobación de fecha y contenido de `.next-demo` para impedir repetir el error. La corrección preservó 22 contenedores protegidos, incluido backend; la activación inicial preservó los 21 protegidos, incluido worker.

HTTPS autenticado de Dirección confirma ficha completa del nombramiento 5, fecha de aprobación, vigencia, vista móvil y cierre de sesión. Fisioterapia permanece bloqueada por falta de recursos; no se crearon recursos ni cuentas/solicitudes. Evidencia privada: `grant-https-verification.json` y `nombramiento-5.png` en paquete final.

Para revertir completamente hasta 0.44.0 sin restaurar bases, usar el runner primero con el paquete final y luego con el inicial, verificando preflight en cada reversión. El paquete final revierte al backend 0.44.1 y frontend anterior; el inicial devuelve ambos a 0.44.0. No volver a ejecutar la activación del paquete inicial.
