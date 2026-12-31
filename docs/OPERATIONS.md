# Operación y revisión continua

## Calendario

Está apagado al instalar. Después de guardar un alcance y revisar su primer resultado, el panel permite **Activar cada 24 h** y **Pausar seguimiento**. El proceso del panel tiene que permanecer encendido. Intervalos API permitidos: 60 a 10080 minutos. No se ejecutan modelos automáticamente.

Cada turno crea su informe con UUID nuevo y conserva reservas; no reintenta lecturas fallidas. No actives además cron/Task Scheduler sobre el mismo destino. La instalación no cambia los calendarios del equipo.

También hay un CronJob Kubernetes de ejemplo **suspendido** en `deploy/kubernetes/cronjob.example.yaml`. Revisá su alcance y elegí un solo planificador antes de habilitarlo. No lo apliques junto al calendario del panel para el mismo sitio.

## Informes y disco

Los informes se guardan por UUID y no se sobrescriben. El almacén rechaza un recorrido nuevo si su volumen tiene menos de 100 MiB libres. No elimina datos automáticamente. Los cuerpos tienen un máximo de 256 KiB y los recorridos están acotados, pero la conservación indefinida necesita mantenimiento.

Antes de archivar o borrar, pausá el calendario y detené únicamente este Compose. Conservá una copia privada de ambos volúmenes. No publiques los informes ni la clave local aunque no incluyan cuerpos. Verificá la copia y el acceso antes de retirar datos originales. No uses `docker system prune`, `volume prune` ni `down -v` para mantenimiento rutinario.

## Actualización

Leé las notas de versión, pausá el calendario, copiá tus dos volúmenes y probá primero en un estado nuevo con la demo. Revisá el diff y ejecutá las pruebas antes de actualizar la instalación real. Los ejemplos no hacen `git pull` automático ni actualizan ARTEX en segundo plano.

## Exposición y usuarios

El panel está pensado para una persona o equipo de confianza en una máquina propia. No es SaaS multiusuario ni tiene separación entre organizaciones. No lo publiques directamente en Internet. Si necesitás compartirlo, agregá acceso autenticado y TLS en tu infraestructura y revisá explícitamente Host/Origin, red, permisos y datos.

No montes sesiones de navegador, llaveros, kubeconfig, claves SSH, carpetas personales o sockets de contenedores dentro de los servicios.
