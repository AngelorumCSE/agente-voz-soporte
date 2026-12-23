# E01 herramienta: Precio de la fibra de 600 Mb

Resultado: **mal escrita**. El agente usó bien la herramienta, pero en la prueba faltaba el `body.` delante de cada dato y ElevenLabs no lo encontraba. Ya está corregida.

- Parameter path 'pregunta' not found in tool call parameters

## Conversación

**Agente:** Voy a consultar el precio de la fibra.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto cuesta la fibra de seiscientos megas en Tervalia?"}`

<details><summary>Lo que devuelve</summary>

{"result_type":"testing_tool_result","status":"success","reason":"Skipping tool call in test mode"}

</details>

**Agente:** No tengo esa información disponible en este momento. ¿Te gustaría que abra una incidencia para que el equipo de soporte te responda?
