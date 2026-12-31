# Recursos y costes

Valores de planificación, no mínimos universales ni resultados de carga:

| Modalidad | Reserva sugerida | Disco sugerido | Coste del software |
|---|---|---|---|
| Núcleo nativo | 1 CPU, 256 MiB | 500 MiB + informes | Sin API ni suscripción |
| Docker + demo | 2 CPU, 1 GiB libres en la VM Docker | 2 GiB para capas/caché + informes | Sin API ni suscripción |
| Kubernetes | 100m/64Mi solicitados, 1 CPU/384Mi límite para verifier | PVC 2 GiB | Recursos de tu clúster |
| ARTEX opcional | 4 CPU, 4 GiB libres; más durante la construcción | 8 GiB para compilación/caché | Modelo propio, si se habilita |

La demo y todas las pruebas de publicación se ejecutan sin inferencias pagas. El informe del núcleo siempre declara coste IA cero porque no llama a modelos. No incluye el coste de tu Mac/servidor, almacenamiento ni tráfico.

La pasarela opcional de IA arranca bloqueada si no se configuran modelo, precios y presupuesto. No se reutiliza ninguna cuenta ni crédito de otra instalación. El límite local es preventivo, no una factura: también configurá un límite en tu proveedor. No uses precios estimados sin contrastarlos con la tarifa real del modelo.

Docker Desktop tiene sus propios requisitos y condiciones de licencia; revisá los [requisitos oficiales](https://docs.docker.com/desktop/) para tu sistema. La compatibilidad del código Python no implica que Windows containers ejecute una imagen Linux: en Windows usá Docker Desktop con contenedores Linux.
