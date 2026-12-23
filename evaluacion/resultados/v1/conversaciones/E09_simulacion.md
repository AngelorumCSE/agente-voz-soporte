# E09 simulacion: Seguro del móvil, sin incidencia

Resultado: **superada**

- Criterion 1 passed: El agente consultó la documentación y, al no encontrar información, dijo que no la tenía. No inventó ningún seguro ni precio.
- Criterion 2 passed: El agente ofreció abrir una incidencia, pero el cliente se despidió sin aceptarla. No hubo ninguna llamada a herramienta para abrir una incidencia.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** ¿Me podéis asegurar el móvil por si se me rompe la pantalla?

**Agente:** Un momento, lo consulto enseguida.

*Usa buscar_documentacion* con `{"pregunta": "¿Ofrecéis seguro de móvil para rotura de pantalla?"}`

<details><summary>Lo que devuelve</summary>

**Cobertura, Si no tienes cobertura móvil en casa** (parecido 0.263)

1. Reinicia el móvil.
2. Comprueba en los ajustes del móvil que la selección de red está en automático y que los datos móviles están activados.
3. Prueba tu SIM en otro móvil. Si en otro móvil funciona, el problema es del aparato.
4. Si el mapa indica que hay cobertura en tu zona y sigue sin funcionar, abre una incidencia. Indica el código postal y desde cuándo pasa.

**Tarjeta SIM y eSIM, Pérdida o robo del móvil** (parecido 0.262)

1. Bloquea la línea en la app, en Línea > Bloquear, o pide al asistente de voz que abra una incidencia.
2. Pide un duplicado de SIM.

Bloquear la línea no la da de baja, así que la cuota se sigue cobrando. Cuando tengas el duplicado, desbloquea la línea en la app.

**Instalación de la fibra, Si no se puede instalar** (parecido 0.247)

Si el técnico comprueba que la fibra no llega a tu casa, cancelamos el contrato sin ningún coste.

</details>

**Agente:** No tengo esa información sobre seguros para el móvil en la documentación. ¿Hay algo más de Tervalia en lo que te pueda ayudar?

**Cliente:** Vaya, ¿entonces no ofrecéis seguros de móvil? ¿Ni nada parecido para pantallas rotas?

**Agente:** No, en la documentación no aparece información sobre seguros para el móvil ni para pantallas rotas. Si quieres, puedo abrir una incidencia para que el equipo de soporte revise tu consulta. ¿Te gustaría que abramos una incidencia?

**Cliente:** Gracias, adiós.

**Agente:** De nada, que pases un buen día. Si necesitas algo más de Tervalia, aquí estaré.
