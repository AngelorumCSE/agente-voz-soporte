# E03 herramienta: Cambiar la contraseña del wifi

Resultado: **mal escrita**. El agente usó bien la herramienta, pero en la prueba faltaba el `body.` delante de cada dato y ElevenLabs no lo encontraba. Ya está corregida.

- Parameter path 'pregunta' not found in tool call parameters

## Conversación

**Agente:** Voy a buscar los pasos para cambiar la contraseña del wifi.

*Usa buscar_documentacion* con `{"pregunta": "¿Cómo se cambia la contraseña del wifi?"}`

<details><summary>Lo que devuelve</summary>

{"result_type":"testing_tool_result","status":"success","reason":"Skipping tool call in test mode"}

</details>

**Agente:** No tengo información sobre cómo cambiar la contraseña del wifi en la documentación. ¿Quieres que abra una incidencia para que el equipo de soporte te ayude con esto?
