#!/bin/sh
set -eu
cd "$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
command -v docker >/dev/null 2>&1 || { echo 'Instalá Docker con Compose desde docs.docker.com y volvé a ejecutar.'; exit 1; }
docker compose version >/dev/null
docker compose --profile demo up -d --build
echo 'Abrí http://127.0.0.1:8787 y elegí «Probar con la tienda demo».'
echo 'Para tu propio sitio: docker compose exec verifier python -m securitylab token'
echo 'Esa clave es privada. No la publiques ni la grabes en el video.'
