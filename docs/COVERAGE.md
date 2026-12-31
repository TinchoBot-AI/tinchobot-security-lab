# Cobertura y límites

| Comprueba | Cómo | Límite |
|---|---|---|
| HTTPS y HSTS | Conexión TLS validada, observación de HSTS | No auditoría de suites, claves o criptografía |
| CSP, encuadre, tipos, referentes | Cabeceras de respuestas HTML | Una política presente no prueba que sea correcta |
| Cookies | Flags Secure/HttpOnly observados | No conserva valores; puede ser intencional en cookies no sensibles |
| Formularios de contraseña | Marcado HTML y destino/método | No envía formularios, no ejecuta JavaScript |
| Contenido mixto | Referencias HTTP dentro de HTML HTTPS | No descarga terceros |
| Permisos de API | GET con identidades ficticias y resultado esperado | Solo los contratos que vos definiste |
| Campos enmascarados | Contrato de forma: máscara y hasta ocho caracteres visibles | No prueba minimización de todo el documento |
| Aislamiento entre clientes | Una cuenta intenta leer un recurso ficticio de otra | No inventa usuarios ni objetos; no enumera IDs |

`deny` acepta 401, 403, 404 o 200 con array vacío. Definí `json_path` si el array está dentro de un sobre. `ok` solo verifica 2xx. `masked` es una comprobación de forma, no un clasificador de datos personales.

No incluye: ejecución de JS/SPA autenticada, pentest activo, cargas maliciosas, fuzzing, fuerza bruta, pruebas de pagos o telefonía, escritura de datos, inspección de repositorios/dependencias, autenticación interactiva, reparación automática ni garantía de seguridad. Para una SPA agregá sus endpoints API explícitos y hacé pruebas funcionales de navegador aparte.

Un 3xx, una respuesta no 2xx en páginas, un cuerpo truncado, una identidad ausente, un límite o un error se reflejan como cobertura parcial. Los hallazgos son observaciones reproducibles y deben validarse según la función real.

Nunca configures en el alcance una ruta GET que cree o borre datos, dispare un envío o ejecute un trabajo. Se bloquean varios nombres de acción comunes, pero no puede deducirse toda la semántica de tu aplicación.
