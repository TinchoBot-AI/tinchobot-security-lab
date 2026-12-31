# Tu primera verificación

## 1. Instalá y practicá

Con Docker Engine y Compose disponibles, ejecutá los tres comandos del README. Se crean únicamente los servicios `verifier` y `demo`, dos redes y dos volúmenes con el prefijo `tinchobot-security-lab`. No se monta el socket de Docker ni tu carpeta personal.

Abrí http://127.0.0.1:8787. Pulsá **Probar con la tienda demo**. Verás problemas intencionales de cabeceras y un formulario ficticio. También se comprueban dos contratos API con identidades distintas. Ningún formulario se envía.

## 2. Definí un alcance propio

En el panel elegí **Verificar mi aplicación**. Cargá el nombre, URL inicial y rutas, una por línea. No agregues URLs con contraseñas, tokens, parámetros o fragmentos. Obtené tu clave con:

```sh
docker compose exec verifier python -m securitylab token
```

Pegala en el campo local y confirmá que podés autorizar el destino. La clave solo queda en la memoria de esa pestaña; los informes privados requieren esa clave. Cerrá la pestaña cuando termines.

## 3. Descargá y revisá

El resultado muestra cobertura, solicitudes, hallazgos y evidencia. Descargá HTML para compartir de forma privada, JSON para procesar o SARIF para herramientas compatibles. Aunque no contienen cuerpos ni tokens, pueden mostrar dominios y rutas: revisalos antes de compartirlos.

## 4. APIs y aplicaciones internas

Copiá `examples/api-readonly.json`, reemplazá el destino y los IDs por datos ficticios de tu DEV, y cambiá `authorized` a `true`. Las identidades referencian variables `TSL_IDENTITY_*`, nunca claves dentro del JSON.

```sh
# Terminal local, sin Docker: variables limitadas a esta sesión.
export TSL_IDENTITY_OWNER='token-de-prueba'
export TSL_IDENTITY_OTHER='otro-token-de-prueba'
python -m securitylab scan --config my-api.json
```

En PowerShell: `$env:TSL_IDENTITY_OWNER='token-de-prueba'`. Revocá esos tokens después. En contenedores, pasalos como entorno a un servicio dedicado o mediante tu gestor de secretos; no los incluyas en imágenes ni commits.

Para un destino privado, `allow_private_hosts` debe contener **solo el nombre exacto de `target`**, por ejemplo `app-dev`. No admite comodines ni rangos. Dentro de Docker `127.0.0.1` es el propio contenedor; usá una red de DEV y un nombre de servicio explícito. No conectes el verificador a redes con bases de producción.

## Parar y solucionar problemas

```sh
docker compose --profile demo down
```

Conserva informes y configuración. **No agregues `-v`** salvo que quieras eliminar deliberadamente esos dos volúmenes propios.

Si Docker informa que no quedan redes o hay solapamiento, copiá `.env.example` a `.env` y elegí subredes libres para **esta instalación**. No borres redes de otros proyectos ni cambies la configuración global de Docker. Si el puerto 8787 está ocupado, cambiá únicamente su lado izquierdo en Compose y accedé a ese nuevo puerto.

Si el destino redirige, el verificador no lo sigue: configurá directamente la URL final autorizada. Un fallo TLS se informa sin desactivar la validación. Un timeout consume su reserva y no se reintenta.
