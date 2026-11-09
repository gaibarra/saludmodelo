# Portal de usuarios de servicios 0.43.0

Estado: publicado el 27/10/2026 con autorización expresa del usuario. Activación, respaldos, HTTPS y aislamiento verificados; 21 contenedores protegidos conservados.

Paquete vigente: `runtime/releases/0.43.0-20261027T211641Z`.
Producción al preparar: 0.42.1. El paquete preliminar de las 21:10 UTC está sustituido y bloqueado.

Alcance: backend y frontend de Salud Modelo. Worker, base, gateway y otras aplicaciones conservados. Sin migraciones nuevas ni bootstrap. Al publicar se requiere respaldo actualizado y breve interrupción propia. Los datos recibidos se conservan al revertir imágenes; nunca restaurar automáticamente un respaldo anterior.

Validación: 73 pruebas backend y cinco recorridos de navegador contra Django/PostgreSQL reales aislados; compilación frontend y esquema API aprobados. Restauración aislada por socket privado preservó 3,376 filas en 46 tablas con registros; última migración 0051. Preflight final aprobado sin cambios en contenedores ni esquema activos. Logs en `validation/` del paquete privado.

Revisión funcional y límites: [PORTAL_USUARIO_0_43_0.md](../../docs/PORTAL_USUARIO_0_43_0.md).

## Comprobación sin publicación

```sh
python3 deploy/demo/redeploy-school-profile.py check deploy/demo/runtime/releases/0.43.0-20261027T211641Z
```

## Sólo después de autorización específica

```sh
python3 deploy/demo/redeploy-school-profile.py activate deploy/demo/runtime/releases/0.43.0-20261027T211641Z
```

Verificar por HTTPS cuenta, catálogo, navegación, privacidad y salud de servicios sin inventar cuentas de producción. Comprobar preservación de contenedores ajenos y worker. La recepción por servicio requiere nombramientos y recursos reales registrados por Dirección; no se designan automáticamente.

## Reversión conservando datos

```sh
python3 deploy/demo/redeploy-school-profile.py rollback deploy/demo/runtime/releases/0.43.0-20261027T211641Z
```

El código anterior conserva eventos y teléfonos, pero no ofrece las nuevas acciones ni el bloqueo de cruces del usuario. Evaluar este efecto operativo al decidir la reversión. Los respaldos y manifiestos privados no deben incorporarse al repositorio ni distribuirse con documentación pública.
