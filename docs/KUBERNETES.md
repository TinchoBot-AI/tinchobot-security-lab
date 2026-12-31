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

El módulo nativo ARTEX necesita una frontera para su ejecutor y una pasarela de IA separada. No lo incrustes como sidecar privilegiado en el Pod del núcleo. Esta versión distribuye su instalación aislada por Docker; el núcleo sí está preparado y probado en Kubernetes. Una promoción de ARTEX a tu clúster requiere calificar el CNI, políticas UID y custodia de secretos; no se publica un manifiesto que aparente garantizar esas condiciones sin probarlas.
