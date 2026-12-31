# Linux, macOS y Windows sin Docker

Requiere Python **3.11+**. No necesita Node, bases externas, un modelo ni paquetes Python de ejecución adicionales. No se instalan servicios globales.

Linux/macOS:

```sh
git clone https://github.com/TinchoBot-AI/tinchobot-security-lab.git
cd tinchobot-security-lab
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m securitylab serve
```

Windows PowerShell, sin cambiar ExecutionPolicy:

```powershell
git clone https://github.com/TinchoBot-AI/tinchobot-security-lab.git
cd tinchobot-security-lab
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m securitylab serve
```

Abrí http://127.0.0.1:8787. Para tu sitio obtené la clave con `python -m securitylab token` (Windows: usá la ruta al Python del entorno). No muestres esa salida en grabaciones.

## Demo nativa

En otra terminal, desde el repositorio, ejecutá `python fixtures/server.py`. En la terminal del panel configurá antes de iniciarlo:

```sh
export TSL_DEMO_URL=http://127.0.0.1:8080
export TSL_IDENTITY_DEMO_OWNER=demo-owner
export TSL_IDENTITY_DEMO_OTHER=demo-other
python -m securitylab serve
```

En Windows reemplazá cada `export NOMBRE=valor` por `$env:NOMBRE='valor'`. Usá solo las credenciales ficticias del ejemplo. La demo nativa escucha solo en loopback, puerto 8080; dentro de los contenedores se habilita su interfaz de red aislada.

## CLI y automatización

```sh
python -m securitylab init --target https://tu-sitio.example/ --authorized --output my-site.json
python -m securitylab scan --config my-site.json
python -m securitylab scan --config my-site.json --fail-on high
```

Opciones globales **antes** del comando: `python -m securitylab --state ./state --reports ./reports scan --config my-site.json`.

Salidas: `0` recorrido completo (puede tener hallazgos), `1` error/cobertura parcial, `2` hallazgo que supera `--fail-on`. Una vez terminado, revisá el HTML en `reports/<id>/report.html`.

La misma batería de pruebas está configurada en CI para Linux, macOS y Windows. El estado vigente de esas ejecuciones está en Actions; no equivale a haber probado cada versión de Docker Desktop o cada distribución.
