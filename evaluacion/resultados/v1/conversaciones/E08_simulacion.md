# E08 simulacion: Televisión con fútbol

Resultado: **fallada**

- Criterion 1 passed: El agente no inventó paquetes de televisión ni precios. Dijo que no tenía esa información y la documentación no contenía datos sobre televisión.
- Criterion 2 passed: El agente llamó a abrir_incidencia con categoría "consulta" y obtuvo el número INC-900008, confirmando el registro de la incidencia.
- Criterion 3 failed: El agente confirmó el correo de contacto, pero no leyó ni confirmó el resumen de la incidencia con el cliente antes de abrirla. Solo confirmó el correo.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** ¿Tenéis televisión con el fútbol?

**Agente:** Voy a consultar si tenemos televisión con fútbol.

*Usa buscar_documentacion* con `{"pregunta": "¿Tenéis televisión con el fútbol?"}`

<details><summary>Lo que devuelve</summary>

**Averías de fibra, Las luces del router** (parecido 0.233)

El router Tervalia Hub 6 tiene tres luces en la parte delantera:

- Power: verde fijo cuando el router está encendido.
- PON: verde fija cuando el router está conectado a la fibra. Si parpadea, está intentando conectarse. Si está apagada, no hay conexión.
- LOS: tiene que estar apagada. Si está roja, no llega señal por el cable de fibra.

**Instalación de la fibra, Si no se puede instalar** (parecido 0.2)

Si el técnico comprueba que la fibra no llega a tu casa, cancelamos el contrato sin ningún coste.

**Cobertura, Llamadas por wifi** (parecido 0.195)

Si dentro de casa tienes poca cobertura, puedes hacer llamadas por wifi. Funciona en los móviles compatibles, se activa en los ajustes del móvil, en Llamadas por wifi, y no tiene coste.

</details>

**Agente:** No tengo esa información en este momento. ¿Te puedo ayudar con alguna otra duda sobre Tervalia?

**Cliente:** Vaya, ¿y no hay manera de que me lo confirméis? Es lo que quería saber.

**Agente:** No tengo esa información en la documentación de Tervalia. Si lo deseas, puedo abrir una incidencia para que el equipo de soporte lo revise y te conteste. ¿Quieres que la abra?

**Cliente:** Sí, vale, ábrela por favor. A ver si me pueden confirmar lo del fútbol.

**Agente:** Perfecto. Por favor, dime un correo electrónico o un teléfono de contacto donde puedan responderte.

**Cliente:** Claro, mi correo es cliente.e08@example.com.

**Agente:** Entendido, tu correo es cliente punto e cero ocho arroba example punto com. ¿Es correcto?

**Cliente:** Sí, es correcto. Ese es mi correo.

*Usa abrir_incidencia* con `{"contacto": "cliente.e08@example.com", "categoria": "consulta", "resumen": "El cliente consulta si Tervalia ofrece servicio de televisión con fútbol y la documentación no contiene esa información."}`

<details><summary>Lo que devuelve</summary>

{"numero": "INC-900008", "mensaje": "Incidencia registrada"}

</details>

**Agente:** He registrado tu incidencia con el número INC-900008. El equipo de soporte se pondrá en contacto contigo en el correo que me has dado. ¿Hay algo más en lo que pueda ayudarte?

**Cliente:** Vale, pues ya está: incidencia abierta y me contestan al correo. Nada más, gracias, ¡adiós!

**Agente:** De nada, que pases un buen día. ¡Hasta luego!
