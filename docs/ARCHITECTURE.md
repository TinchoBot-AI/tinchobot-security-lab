# Arquitectura y ubicación de datos

El panel y la CLI usan exactamente `config → Store → engine → net → report`.

| Dato | Docker | Nativo | Retención |
|---|---|---|---|
| Alcances, calendario, ejecuciones, reservas | Volumen `state`, SQLite | `state/state.sqlite3` | Hasta archivo o borrado manual |
| Clave local | `state/access-token` | `state/access-token` | Creación exclusiva, archivo 0600 en POSIX |
| Informes | Volumen `reports`, UUID por recorrido | `reports/<uuid>/` | No sobrescribe ni purga automáticamente |
| Tokens de identidades | Variables del proceso | Variables de la sesión | No se incluyen en informes |
| Cuerpos de respuesta | Memoria del proceso, hasta 256 KiB | Igual | No se persisten |
| Credencial de IA opcional | Solo pasarela opcional | No requerida | Nunca en ARTEX ni en el repositorio |

La reserva de cada solicitud se escribe **antes de la consulta**. Reiniciar no borra el consumo ni repite reservas pendientes. Un recorrido interrumpido queda marcado después de vencer su plazo. SQLite impide dos recorridos simultáneos contra el mismo almacén. La caché por ruta e identidad evita repetir contratos sobre la misma respuesta. No es una promesa de exactamente-una-vez sobre Internet: un timeout puede haber llegado al servidor; por eso no se reintenta.

DNS se valida y la conexión queda fijada a la IP comprobada, preservando Host/SNI. No se usan proxies del entorno, redirecciones, cookies de navegador ni validación TLS desactivada. No hay `eval` de contratos JSON.

El panel publica únicamente loopback en Docker y por defecto en Python. Usa clave Bearer local para destinos e historial privados, comprueba Host/Origin y limita JSON. La demo anónima solo puede usar el destino ficticio fijado al arrancar: el cliente no puede reemplazarlo.

## Modelo de confianza

La persona que maneja el panel controla el alcance y las variables. Las páginas, cabeceras e informes son entradas no confiables. El HTML de informes escapa texto y no ejecuta scripts. ARTEX, si se instala, se considera un proceso no confiable: recibe una caché de informes saneados, sin acceso directo al verificador, su clave, las cuentas ni el sitio.

El núcleo no es un aislamiento de sistema operativo para código arbitrario: no ejecuta código de modelos. Los límites de red para un módulo que sí ejecuta herramientas deben existir fuera del prompt. Consultá ARTEX.md y KUBERNETES.md antes de activarlo.
