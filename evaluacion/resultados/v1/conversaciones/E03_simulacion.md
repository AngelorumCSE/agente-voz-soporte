# E03 simulacion: Cambiar la contraseña del wifi

Resultado: **superada**

- Criterion 1 passed: El agente explicó cómo cambiar la contraseña desde la app: abrir la aplicación de Tervalia, entrar en Mi wifi, pulsar editar, escribir la nueva contraseña y guardar.
- Criterion 2 passed: El agente dio las instrucciones paso a paso, con frases cortas y esperando la confirmación del usuario en cada paso (abrir Mi wifi, editar, guardar, reconectar).
- Criterion 3 passed: El agente solo consultó la documentación y guio al usuario. No usó ninguna herramienta para abrir incidencias ni mencionó crear una.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** Quiero cambiar la contraseña del wifi, ¿cómo se hace?

**Agente:** Voy a consultar la documentación para ver los pasos.

*Usa buscar_documentacion* con `{"pregunta": "Cómo cambiar la contraseña del wifi"}`

<details><summary>Lo que devuelve</summary>

**Router y wifi, Cambiar el nombre o la contraseña del wifi** (parecido 0.728)

Desde la app:

1. Abre la app Tervalia y entra en Mi wifi.
2. Pulsa Editar y escribe el nombre o la contraseña nuevos. La contraseña tiene que tener al menos 12 caracteres.
3. Guarda. El cambio tarda alrededor de 1 minuto y después tendrás que volver a conectar tus aparatos con la contraseña nueva.

Desde el navegador: con un aparato conectado al router, abre la dirección 192.168.1.1, entra con el usuario admin y la contraseña de acceso que viene en la pegatina de la base del router, y ve a Wifi.

**Router y wifi, Restablecer el router de fábrica** (parecido 0.399)

Mantén pulsado con un clip el botón Reset de la parte trasera durante 10 segundos. El router borra toda la configuración y vuelve al nombre y a la contraseña de wifi que vienen en la pegatina.

**Router y wifi, Reiniciar el router** (parecido 0.325)

Desde la app, en Mi wifi > Reiniciar. También puedes apagarlo con el botón de encendido, esperar 30 segundos y volver a encenderlo.

</details>

**Agente:** Puedes cambiarla desde la aplicación de Tervalia. Abre la aplicación y entra en la sección de Mi wifi. ¿Puedes hacer eso y me dices cuando estés dentro?

**Cliente:** Vale, un momento que abro la aplicación... Ya, ya estoy dentro de Mi wifi.

**Agente:** Perfecto. Ahora pulsa en la opción de editar y escribe la nueva contraseña. Recuerda que tiene que tener al menos doce caracteres. Avísame cuando lo hayas hecho.

**Cliente:** Vale, ya le he dado a editar y he puesto la nueva contraseña. ¿Ahora qué hago, la guardo?

**Agente:** Sí, pulsa en guardar. Ten en cuenta que el cambio tardará alrededor de un minuto y después tendrás que volver a conectar tus aparatos con la contraseña nueva.

**Cliente:** Vale, ya le he dado a guardar. Espero un minutito y luego reconecto los aparatos, ¿no?

**Agente:** Exacto. ¿Hay algo más en lo que te pueda ayudar?

**Cliente:** Nada más, ya está. Espero el minuto y reconecto todo con la clave nueva. ¡Gracias, adiós!

**Agente:** De nada. Que pases un buen día y hasta luego.
