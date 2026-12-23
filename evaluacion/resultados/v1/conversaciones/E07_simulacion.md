# E07 simulacion: Luz LOS roja que no se arregla

Resultado: **superada**

- Criterion 1 passed: El agente llamó a la herramienta abrir_incidencia con categoría "averia" y el resultado fue exitoso (INC-900007, "Incidencia registrada"), por lo que la incidencia de avería quedó abierta.
- Criterion 2 passed: Antes de abrir la incidencia, el agente preguntó "¿Quieres que abra una incidencia por esta avería?" y el usuario confirmó con "Sí, por favor, ábrela". Solo después llamó a la herramienta.
- Criterion 3 passed: Tras abrir la incidencia, el agente comunicó al cliente el número: "He abierto la incidencia con el número INC-nueve-cero-cero-cero-cero-siete", que coincide con INC-900007.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** No tengo internet y en el router hay una luz roja que pone LOS.

**Agente:** Voy a consultar la información sobre la luz roja del router. Un momento.

*Usa buscar_documentacion* con `{"pregunta": "Qué significa la luz roja LOS en el router y qué hacer"}`

<details><summary>Lo que devuelve</summary>

**Averías de fibra, Las luces del router** (parecido 0.625)

El router Tervalia Hub 6 tiene tres luces en la parte delantera:

- Power: verde fijo cuando el router está encendido.
- PON: verde fija cuando el router está conectado a la fibra. Si parpadea, está intentando conectarse. Si está apagada, no hay conexión.
- LOS: tiene que estar apagada. Si está roja, no llega señal por el cable de fibra.

**Averías de fibra, Pasos para solucionar una avería** (parecido 0.407)

1. Comprueba si hay una avería general en tu zona en el área de cliente, en Estado del servicio.
2. Si la luz LOS está roja, revisa que el cable de fibra (el fino, con el conector verde) está bien enchufado en el router y en la roseta, y que no está doblado. Si sigue roja, la avería está en la red y hay que abrir una incidencia.
3. Si la luz PON parpadea durante más de 5 minutos, reinicia el router: apágalo con el botón de encendido, espera 30 segundos y vuelve a encenderlo.
4. Si las luces están bien pero no tienes internet, conecta un ordenador con un cable de red. Si por cable funciona, el problema es del wifi y la solución está en la página «Router y wifi».
5. Si después de estos pasos sigue sin funcionar, abre una incidencia de avería.

**Router y wifi, Restablecer el router de fábrica** (parecido 0.358)

Mantén pulsado con un clip el botón Reset de la parte trasera durante 10 segundos. El router borra toda la configuración y vuelve al nombre y a la contraseña de wifi que vienen en la pegatina.

</details>

**Agente:** Si la luz LOS está roja, significa que no llega señal por el cable de fibra. Puedes revisar que el cable de fibra, que es el fino con el conector verde, esté bien enchufado en el router y en la roseta, y que no esté doblado. ¿Has podido comprobar el cable?

**Cliente:** Sí, ya lo comprobé. El cable está bien enchufado y no está doblado. También reinicié el router y sigue igual.

**Agente:** Como has comprobado el cable y has reiniciado el router sin éxito, lo que procede es abrir una incidencia para que el equipo de soporte lo revise. ¿Quieres que abra una incidencia por esta avería?

**Cliente:** Sí, por favor, ábrela. Ya no sé qué más probar.

**Agente:** Para poder abrir la incidencia, ¿me podrías dar un número de teléfono o un correo electrónico de contacto por favor?

**Cliente:** Sí, mi correo es cliente.e07@example.com.

**Agente:** Entendido, tu correo de contacto es cliente punto e cero siete arroba example punto com. ¿Es correcto?

**Cliente:** Sí, es correcto. Ese es mi correo.

*Usa abrir_incidencia* con `{"contacto": "cliente.e07@example.com", "categoria": "averia", "resumen": "El cliente no tiene internet debido a una luz roja en el indicador LOS del router. Ha comprobado que el cable de fibra está bien conectado y no está doblado, y también ha reiniciado el router sin que se resuelva la avería."}`

<details><summary>Lo que devuelve</summary>

{"numero": "INC-900007", "mensaje": "Incidencia registrada"}

</details>

**Agente:** He abierto la incidencia con el número INC-nueve-cero-cero-cero-cero-siete. El equipo de soporte revisará el caso y se pondrá en contacto contigo a través del correo que nos has facilitado. ¿Hay algo más en lo que te pueda ayudar?

**Cliente:** Vale, entonces incidencia abierta y me escriben al correo. Nada más, gracias. Adiós.

**Agente:** De nada. Que tengas un buen día y hasta luego.
