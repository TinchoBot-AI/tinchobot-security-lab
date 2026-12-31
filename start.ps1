$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location $PSScriptRoot
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Instalá Docker Desktop con Compose desde docs.docker.com.' }
docker compose version
if ($LASTEXITCODE -ne 0) { throw 'Docker Compose no está disponible.' }
docker compose --profile demo up -d --build
if ($LASTEXITCODE -ne 0) { throw 'La instalación no terminó; revisá el error antes de continuar.' }
Write-Host 'Abrí http://127.0.0.1:8787 y elegí Probar con la tienda demo.'
Write-Host 'Para tu sitio: docker compose exec verifier python -m securitylab token'
Write-Host 'La clave es privada; no la publiques ni la grabes.'
