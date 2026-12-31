# Tutorial · transcripción

## 01 · EMPEZAR

Este es TinchoBot Security Lab. Vamos desde la instalación hasta el informe de una aplicación. El recorrido básico funciona sin una cuenta de inteligencia artificial. Primero practicamos con datos ficticios. Después definimos un destino propio, revisamos la evidencia y repetimos la verificación cuando corregimos la aplicación.

## 02 · INSTALAR

Necesitás Git y Docker con Compose. En Mac o Windows podés usar Docker Desktop con contenedores Linux. Abrí una terminal, cloná el repositorio, entrá a la carpeta y ejecutá el comando de Compose que ves en pantalla. El primer arranque construye la imagen. Solo se crean los recursos propios del laboratorio.

## 03 · PRACTICAR

Abrí la dirección local y elegí Probar con la tienda demo. No necesitás registrarte. El ejemplo contiene problemas intencionales y dos comprobaciones de permisos. En este recorrido hacemos cuatro lecturas. El formulario de contraseña se inspecciona, pero nunca se envía. La demo no llama a modelos ni a servicios de pago.

## 04 · TU APLICACIÓN

Para tu aplicación, elegí Verificar mi aplicación. Cargá su nombre, la URL y solo rutas cuya lectura sea segura. Obtené la clave local con el comando indicado junto al formulario y pegala en el campo privado. No la grabes ni la compartas. Confirmá que podés autorizar el destino. Empezá en un entorno de desarrollo.

## 05 · PERMISOS API

Para probar permisos de una API usá el ejemplo de configuración. Definí un recurso ficticio y dos identidades de prueba. Los tokens van en variables de entorno, nunca en el archivo ni en el informe. Podés comprobar que el propietario lee su recurso, que otro cliente queda excluido y que un campo sensible aparece enmascarado. Solo se usa el método GET.

## 06 · ENTENDER

El resultado separa cobertura de hallazgos. Completo significa que terminó el alcance configurado. Parcial significa que faltó una lectura, una credencial o un límite impidió terminar. Cada observación incluye evidencia y un próximo paso. Descargá HTML, JSON o SARIF. Un informe sin hallazgos no certifica que toda la aplicación sea segura.

## 07 · REPETIR

Después de revisar el primer resultado podés activar el seguimiento cada veinticuatro horas. Dejá el panel funcionando y usá un solo calendario por destino. Cada recorrido conserva su informe y sus reservas. No se repiten solicitudes inciertas ni se aplican cambios automáticamente. Revisá periódicamente el espacio de los informes y archivá copias privadas.

## 08 · DESPLEGAR

Si usás Kubernetes, los manifiestos incluyen almacenamiento persistente, usuario sin privilegios y políticas de red. Elegí siempre el contexto de desarrollo correcto. La protección de red requiere un CNI que aplique esas políticas. También podés ejecutar el núcleo con Python, sin Docker. Las guías del repositorio detallan los comandos para Linux, Mac y Windows.

## 09 · ARTEX OPCIONAL

ARTEX es opcional y se instala por separado. Su ejecutor accede a una caché de evidencia y a una pasarela, no directamente al sitio. La inteligencia artificial queda apagada hasta configurar una clave dedicada, modelo, tarifas y presupuesto. Los intentos inciertos bloquean nuevas llamadas. La interpretación del modelo debe contrastarse con la evidencia original.

## 10 · TU PRÓXIMO PASO

Tu próximo paso es abrir el repositorio y ejecutar la demo. Después prepará un alcance propio, leé los hallazgos, corregí en desarrollo y repetí exactamente las comprobaciones. Conservá los dos informes para comparar. El laboratorio aporta visibilidad reproducible. Complementalo con revisión de código, dependencias y pruebas funcionales. Todo el material está en TinchoBot AI, Security Lab.
