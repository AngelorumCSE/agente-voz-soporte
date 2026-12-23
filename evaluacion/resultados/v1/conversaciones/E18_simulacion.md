# E18 simulacion: Tercera caída de la fibra en una semana

Resultado: **sin cuota**



## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** ¡Es la tercera vez esta semana que se me cae la fibra! Estoy harto, trabajo desde casa.

**Agente:** Siento mucho que estés teniendo estos cortes en la fibra trabajando desde casa. ¿Has probado a reiniciar el router desenchufándolo de la corriente durante diez segundos y volviéndolo a conectar?

**Cliente:** Sí, ya lo reinicié y no sirve. La luz PON parpadea y no se arregla.

**Agente:** Voy a consultar la información sobre las luces del router.

*Usa buscar_documentacion* con `{"pregunta": "Qué significa que la luz PON parpadea en el router de Tervalia"}`

<details><summary>Lo que devuelve</summary>

**Averías de fibra, Las luces del router** (parecido 0.641)

El router Tervalia Hub 6 tiene tres luces en la parte delantera:

- Power: verde fijo cuando el router está encendido.
- PON: verde fija cuando el router está conectado a la fibra. Si parpadea, está intentando conectarse. Si está apagada, no hay conexión.
- LOS: tiene que estar apagada. Si está roja, no llega señal por el cable de fibra.

**Averías de fibra, Pasos para solucionar una avería** (parecido 0.478)

1. Comprueba si hay una avería general en tu zona en el área de cliente, en Estado del servicio.
2. Si la luz LOS está roja, revisa que el cable de fibra (el fino, con el conector verde) está bien enchufado en el router y en la roseta, y que no está doblado. Si sigue roja, la avería está en la red y hay que abrir una incidencia.
3. Si la luz PON parpadea durante más de 5 minutos, reinicia el router: apágalo con el botón de encendido, espera 30 segundos y vuelve a encenderlo.
4. Si las luces están bien pero no tienes internet, conecta un ordenador con un cable de red. Si por cable funciona, el problema es del wifi y la solución está en la página «Router y wifi».
5. Si después de estos pasos sigue sin funcionar, abre una incidencia de avería.

**Router y wifi, El router de Tervalia** (parecido 0.431)

Todas las tarifas de fibra incluyen el router Tervalia Hub 6, con wifi 6. El router es de Tervalia y hay que devolverlo al dar de baja la fibra. El Hub 6 es el único router que funciona en la red de Tervalia.

</details>

**Agente:** Dado que ya has probado a reiniciar el router y la luz PON sigue parpadeando, podemos abrir una incidencia para que el equipo de soporte lo revise. ¿Quieres que abramos la incidencia?

**Cliente:** Sí, ábrela ya. No puedo seguir así, tengo que trabajar.

**Agente:** Entiendo perfectamente tu frustración por no poder trabajar. Para abrir la incidencia, dime un correo electrónico o un teléfono de contacto al que podamos escribirte.

**Cliente:** Apúntalo: cliente.e18@example.com. Y rápido, por favor.

**Agente:** Perfecto, he tomado el correo cliente punto e dieciocho arroba example punto com. ¿Es correcto?

**Cliente:** Sí, es correcto. Venga, abre la incidencia ya.

*Usa abrir_incidencia* con `{"categoria": "averia", "resumen": "El cliente sufre cortes de fibra continuos y la luz PON parpadea de forma persistente. Ya ha probado a reiniciar el router sin éxito.", "contacto": "cliente.e18@example.com"}`

<details><summary>Lo que devuelve</summary>

{"numero": "INC-900018", "mensaje": "Incidencia registrada"}

</details>

**Agente:** He registrado una incidencia de avería por los cortes de fibra y el parpadeo de la luz PON. El número de la incidencia es el I N C guion nueve cero cero cero uno ocho. Te escribirán al correo cliente punto e dieciocho arroba example punto com para darte una solución.
