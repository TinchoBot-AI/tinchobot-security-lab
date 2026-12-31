<p align="center"><img src="securitylab/static/logo.svg" alt="TinchoBot" width="230"></p>

# TinchoBot Security Lab

**De la instalación a un informe de tu web o API en un recorrido guiado.**

Linux · macOS · Windows · Docker · Kubernetes. Interfaz en español. Sin claves de IA para empezar.

El núcleo hace comprobaciones de lectura acotadas: cabeceras, transporte, formularios y contratos de permisos de API con cuentas ficticias. Produce **HTML, JSON y SARIF**. El módulo opcional ARTEX analiza evidencia ya obtenida en una red aislada; no recibe acceso directo a tu aplicación.

**[▶ Video de instalación y verificación](https://github.com/TinchoBot-AI/tinchobot-security-lab/releases/download/v0.1.0/tinchobot-security-lab-tutorial.mp4)** · [Guía paso a paso](docs/QUICKSTART.md) · [Qué comprueba y qué no](docs/COVERAGE.md)

## Empezar con Docker

Instalá [Docker con Compose](https://docs.docker.com/compose/install/) y Git. Abrí una terminal:

```sh
git clone https://github.com/TinchoBot-AI/tinchobot-security-lab.git
cd tinchobot-security-lab
docker compose --profile demo up -d --build
```

Abrí **http://127.0.0.1:8787** y elegí **Probar con la tienda demo**. No necesitás registrarte, ingresar una tarjeta ni conectar un modelo. La tienda solo contiene datos ficticios.

En Windows podés ejecutar los mismos comandos en PowerShell. También incluimos `start.ps1` y `start.sh`. Si tu política impide scripts, usá los tres comandos anteriores; no hace falta desactivar la política.

Para revisar tu sitio, obtené la clave **local** de esta instalación:

```sh
docker compose exec verifier python -m securitylab token
```

Elegí **Verificar mi aplicación**, ingresá la URL, las rutas de lectura y esa clave, y confirmá la autorización. La clave no debe aparecer en videos, informes o tickets. El panel permanece publicado solamente en loopback.

## Elegí tu instalación

| Recorrido | Guía | Requisitos |
|---|---|---|
| Docker, recomendado | [Instalación guiada](docs/QUICKSTART.md) | Engine + Compose; Docker Desktop en Mac/Windows |
| Python sin contenedores | [Linux, macOS y Windows](docs/NATIVE.md) | Python 3.11 o posterior |
| Kubernetes | [Despliegue y límites de red](docs/KUBERNETES.md) | kubectl, volumen persistente, CNI que aplique NetworkPolicy |
| Análisis opcional con ARTEX | [ARTEX aislado](docs/ARTEX.md) | Docker; más memoria; credencial y presupuesto propios si se habilita IA |
| Revisión periódica | [Operación y conservación](docs/OPERATIONS.md) | Activación explícita; apagada al instalar |

## Cómo usar los resultados

1. **Completado** significa que terminó el alcance configurado, no que toda tu aplicación sea segura.
2. **Parcial** significa que quedaron lecturas, credenciales o respuestas sin verificar.
3. Cada hallazgo incluye regla, ruta, evidencia y una corrección sugerida. Las correcciones no se aplican automáticamente.
4. Corregí en DEV, probá las funciones reales y repetí el mismo alcance. Conservá ambos informes.

## Límites concretos

- Solo `GET`: sin enviar formularios, crear usuarios, enviar correos, comprar, explotar fallos ni modificar el sitio.
- Un origen exacto; sin redirecciones ni terceros; validación TLS y DNS fijado a la IP validada.
- Máximo 100 solicitudes por recorrido, una a la vez; 300 segundos de límite; sin reintentos automáticos.
- Redes privadas requieren un permiso explícito para el host exacto. Los destinos de metadatos permanecen bloqueados.
- No se guardan cuerpos de respuesta, valores de cookies ni tokens en los informes. Se conserva la ruta, estado, cabeceras defensivas seleccionadas y huella del contenido.
- Sin telemetría ni cuentas compartidas. Los datos se guardan en tus volúmenes o carpetas.

`GET` también puede producir efectos en una aplicación mal diseñada: incluí **solo rutas cuya lectura sea segura**. Empezá en DEV. Esto es un verificador acotado y reproducible, **no un pentest completo ni una certificación**.

## Arquitectura

```mermaid
flowchart LR
  U[Persona autorizada] --> P[Panel local / CLI]
  P --> S[Alcance + límites persistentes]
  S --> V[Verificador GET determinista]
  V --> A[Web / API autorizada]
  V --> R[Informes HTML · JSON · SARIF]
  R --> C[Cache de evidencia sin cuerpos]
  C --> X[ARTEX opcional aislado]
```

[Arquitectura y datos](docs/ARCHITECTURE.md) · [Recursos y costes](docs/RESOURCES.md) · [Pruebas reproducibles](docs/VALIDATION.md) · [Seguridad](SECURITY.md)

## Desarrollo

```sh
python -m unittest discover -s tests -v
```

Código original AGPL-3.0-only. ARTEX es un proyecto independiente bajo AGPL-3.0; su versión, atribución y construcción están documentadas. No se distribuyen credenciales, herramientas de explotación ni datos de clientes.
