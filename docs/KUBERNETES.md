# Kubernetes

El núcleo no necesita permisos de Kubernetes ni acceso a su API. Se ejecuta como usuario 10001, sin token de ServiceAccount, sin privilegios, con raíz de solo lectura y un PVC. La demo no tiene salida pública ni Ingress.

## Instalar

Elegí y verificá un contexto **de pruebas** antes de aplicar. En todos los comandos reemplazá `TU-CONTEXTO-DEV`; no omitas `--context`.

```sh
kubectl --context TU-CONTEXTO-DEV apply -k deploy/kubernetes/demo
kubectl --context TU-CONTEXTO-DEV -n tinchobot-security-lab rollout status deployment/verifier
kubectl --context TU-CONTEXTO-DEV -n tinchobot-security-lab port-forward --address 127.0.0.1 service/verifier 8787:8787
```

Abrí http://127.0.0.1:8787 y probá la tienda. Para destinos propios sin fixture aplicá `deploy/kubernetes/base`. La imagen pública se publica con el tag de versión. Alternativa local: `docker build -t ghcr.io/tinchobot-ai/tinchobot-security-lab:0.1.0 .` y cargala en tu clúster de pruebas según su herramienta.

Podés instalar **compilando desde el código**, sin acceso a ningún registro de imágenes. Por ejemplo, en un clúster Kind propio ya creado:

```sh
docker build -t ghcr.io/tinchobot-ai/tinchobot-security-lab:0.1.0 .
kind load docker-image ghcr.io/tinchobot-ai/tinchobot-security-lab:0.1.0 --name TU-CLUSTER-KIND
kubectl --context kind-TU-CLUSTER-KIND apply -k deploy/kubernetes/demo
```

Para ARTEX, después de generar su configuración, construí sus dos imágenes con `docker compose -f compose.artex.yaml --env-file .artex.env build` y cargá también `ghcr.io/tinchobot-ai/tinchobot-security-lab-artex:0.1.0` y `ghcr.io/tinchobot-ai/tinchobot-security-lab-guard:0.1.0` con `kind load docker-image`. En un proveedor gestionado, publicá esas mismas construcciones en tu registro autorizado y ajustá los nombres `image` de los manifiestos. No agregues credenciales de otro proyecto.

Para obtener la clave privada sin guardarla en logs:

```sh
kubectl --context TU-CONTEXTO-DEV -n tinchobot-security-lab exec deployment/verifier -- python -m securitylab token
```

## Red

La política permite DNS del clúster y HTTP/HTTPS hacia IPs públicas; excluye los rangos privados y de metadatos. La overlay demo agrega únicamente su Pod en 8080. No se incluyen permisos para bases, telefonía, paneles de infraestructura ni otros namespaces.

**NetworkPolicy solo funciona si tu CNI la aplica.** Kind con su red por defecto no demuestra ese aislamiento: nuestra prueba funcional local con Kind verifica arranque, almacenamiento e informes. Antes de usar Kubernetes con código de agentes, comprobá por separado que tu CNI rechaza la salida a redes/Pods fuera del alcance. La [lista oficial de seguridad de aplicaciones](https://kubernetes.io/docs/concepts/security/application-security-checklist/) explica los controles del clúster.

El cliente HTTP del núcleo mantiene además su validación por host/IP; eso no reemplaza la política de red para un intérprete de comandos.

## Estado y limpieza

El PVC pide 2 GiB con la StorageClass por defecto; si no existe, asigná una apropiada. La estrategia Recreate evita dos paneles escribiendo simultáneamente. No escales réplicas para esta versión.

Para retirar solo este laboratorio, pausá el seguimiento y exportá su PVC primero. Borrar el namespace también borra sus recursos y puede borrar datos según la política del volumen. Ningún script ejecuta esa eliminación por vos.

## ARTEX en Kubernetes

Hay una instalación opcional en `deploy/kubernetes/artex`, en **otro namespace**. Usá un clúster DEV dedicado con soporte de iptables dentro de la red del Pod. No cambia la política restringida del namespace del núcleo.

La inicialización de la frontera necesita NET_ADMIN **solo dentro de ese Pod**. Por eso su namespace opcional permite esa capacidad mediante una excepción de Pod Security; el contenedor ARTEX no es privilegiado, no recibe NET_ADMIN, no usa hostNetwork ni hostPath. No rebajes una política de un namespace existente para instalarlo. Si tu plataforma no admite esa inicialización, mantené ARTEX en Docker/VM y el núcleo en Kubernetes.

1. Generá `.artex.env` con `python optional/artex/init.py`. Para una primera prueba dejá IA apagada.
2. Elegí un informe JSON saneado del núcleo, revisalo y guardalo localmente como `report.json`. Nunca copies `state`, tokens ni cuerpos.
3. Creá el namespace y los dos recursos privados con un contexto explícito:

```sh
kubectl --context TU-CONTEXTO-DEV apply -f deploy/kubernetes/artex/namespace.yaml
kubectl --context TU-CONTEXTO-DEV -n tinchobot-artex-lab create secret generic artex-config --from-env-file=.artex.env
kubectl --context TU-CONTEXTO-DEV -n tinchobot-artex-lab create configmap artex-evidence --from-file=report.json=report.json
kubectl --context TU-CONTEXTO-DEV apply -k deploy/kubernetes/artex
kubectl --context TU-CONTEXTO-DEV -n tinchobot-artex-lab rollout status deployment/artex
kubectl --context TU-CONTEXTO-DEV -n tinchobot-artex-lab port-forward --address 127.0.0.1 service/artex 8788:8787
```

La evidencia es una **instantánea explícita**: esta instalación no toma informes nuevos automáticamente ni monta el PVC del núcleo. El nombre UUID de la caché identifica esa instantánea; el informe conserva su ID original. Antes de reemplazarla, archivá su copia privada y verificá la nueva.

La base, el libro de consumo y los datos de ARTEX tienen PVC propios. El initContainer prepara permisos de sus volúmenes y una política por UID que bloquea al ejecutor ante base, Internet y backend local. NetworkPolicy agrega separación entre Pods si el CNI la implementa. La pasarela mantiene la clave y el límite de IA separados; inicialmente no tiene modelo activado.

Ejecutá la comprobación real del ejecutor:

```sh
# Linux/macOS, o terminal con redirección de entrada compatible.
kubectl --context TU-CONTEXTO-DEV -n tinchobot-artex-lab exec -i deployment/artex -- python - < scripts/check_artex_boundary.py
```

En PowerShell: `Get-Content -Raw scripts/check_artex_boundary.py | kubectl --context TU-CONTEXTO-DEV -n tinchobot-artex-lab exec -i deployment/artex -- python -`.

La versión inicial pasó esa comprobación en Kind: caché/pasarela alcanzables y salida a base, Internet, host, backend local y claves bloqueadas. Esto prueba la frontera del Pod en ese entorno; no certifica el CNI ni el resto de un clúster ajeno.
