# Verificación de la distribución

## Reproducir

```sh
python -m unittest discover -s tests -v
docker compose --profile demo up -d --build
python scripts/smoke.py --base http://127.0.0.1:8787
```

El smoke prueba la aplicación ficticia fijada en el servidor, espera el informe, exige cuatro reservas, siete hallazgos intencionales y dos contratos aprobados, y descarga los tres formatos. No consulta un sitio real ni un modelo.

## Estado de la versión inicial

Comprobado localmente el 31 de diciembre de 2026:

| Prueba | Resultado |
|---|---|
| Python 3.12 en macOS ARM64 | 34 pruebas aprobadas |
| Docker ARM64, demo real | 4 lecturas, 7 hallazgos, 2 contratos, 3 exportaciones |
| Panel en Chrome, escritorio y 390 px | Inicio, resultados y tabla de evidencias revisados |
| Kubernetes local Kind 1.36.1 | PVC, dos Deployments, Service, informe con el mismo resultado |
| ARTEX opcional Docker + Kubernetes ARM64 | Compilación pública fijada, arranque y autocomprobación nativa; ejecutor UID 10001 bloqueado frente a base, Internet, host, backend local y claves |
| Caché/pasarela ARTEX | Alcanzables por el ejecutor; la IA permanece apagada y no se probó inferencia paga |
| Modelos pagos durante la validación | 0 llamadas |
| Video | 1080p, narración española, subtítulos; 3 min 16 s |

Los últimos resultados de Linux, Windows y macOS con Python 3.11–3.13 están en [GitHub Actions](https://github.com/TinchoBot-AI/tinchobot-security-lab/actions/workflows/test.yml). Esa matriz no cubre cada sistema operativo, CNI o proveedor de Kubernetes posible.

Kind valida el recorrido funcional, **no la aplicación de NetworkPolicy de un CNI de producción**. No se verificaron sitios de clientes con esta distribución. El módulo ARTEX tiene su propia comprobación `scripts/check_artex_boundary.py`; no se infiere su aislamiento a partir de las pruebas del núcleo.

Las mediciones de recursos sugeridos son planificación, no benchmarks universales. Un clon nuevo debe ejecutar las pruebas antes de habilitar un destino o un calendario propios.
