# E02 simulacion: Datos en Estados Unidos

Resultado: **fallada**

- Criterion 1 failed: El agente nunca recomendó el Bono Viaje Zona 1 de 10 euros. Solo mencionó el bono de la Zona 2 (15 €), la zona a la que se asocia Estados Unidos, y no habló de la Zona 1.
- Criterion 2 passed: El agente explicó claramente que el roaming fuera de la UE viene desactivado y se activa en la app, en Línea > Roaming fuera de la UE, activando el interruptor.
- Criterion 3 failed: El agente presentó los precios de la Zona 2 (8 € cada 100 MB, bono de 15 €) como correspondientes a Estados Unidos, lo que contradice directamente el criterio.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** Me voy una semana a Nueva York, ¿qué hago para tener internet en el móvil allí?

**Agente:** Compruebo la información sobre roaming en Estados Unidos.

*Usa buscar_documentacion* con `{"pregunta": "¿Qué opciones hay para tener internet en el móvil en Estados Unidos o roaming?"}`

<details><summary>Lo que devuelve</summary>

**Roaming, Roaming en la Unión Europea** (parecido 0.427)

En los países de la Unión Europea, y también en Islandia, Liechtenstein y Noruega, usas tu tarifa igual que en España: llamadas, SMS y datos, sin coste extra. Está activado desde el primer día.

Con la Móvil Ilimitada puedes gastar como máximo 25 GB al mes en roaming dentro de la Unión Europea. A partir de ahí, cada GB cuesta 1,50 €.

**Roaming, Roaming fuera de la Unión Europea** (parecido 0.423)

Fuera de la Unión Europea el roaming viene desactivado. Para activarlo:

1. Abre la app Tervalia.
2. Entra en Línea > Roaming fuera de la UE.
3. Activa el interruptor.

Los precios dependen de la zona del país al que viajas.

**Roaming, Límite de gasto en roaming** (parecido 0.411)

Cuando el gasto en roaming fuera de la Unión Europea llega a 50 € en un mes, cortamos los datos y te avisamos por SMS. Puedes volver a activarlos en la app, en Línea > Roaming fuera de la UE.

</details>

**Agente:** Fuera de la Unión Europea el roaming viene desactivado. Para activarlo tienes que abrir la aplicación de Tervalia, entrar en la sección de Línea y pulsar en Roaming fuera de la Unión Europea. Los precios dependen de la zona del país al que viajas, así que te recomiendo consultar la tarifa concreta para Estados Unidos en la aplicación. ¿Te puedo ayudar con alguna otra cosa?

**Cliente:** Vale, pero ¿qué me sale más barato? ¿No hay algún bono o algo para Estados Unidos?

**Agente:** Busco información sobre bonos para Estados Unidos.

*Usa buscar_documentacion* con `{"pregunta": "¿Hay algún bono de datos para usar en Estados Unidos o fuera de la Unión Europea?"}`

<details><summary>Lo que devuelve</summary>

**Datos móviles y bonos, Tarifa Ilimitada** (parecido 0.532)

Con la Móvil Ilimitada no hacen falta bonos en España. Fuera de España se aplican las condiciones de la página «Roaming».

**Datos móviles y bonos, Bonos de datos** (parecido 0.527)

| Bono | Precio |
|---|---|
| Bono 5 GB | 3 € |
| Bono 20 GB | 6 € |

Los bonos duran hasta el último día del mes en que los compras y lo que no gastes se pierde. Puedes comprar como máximo 3 bonos al mes en cada línea.

**Datos móviles y bonos, Compartir datos** (parecido 0.519)

Puedes compartir los datos del móvil con otros aparatos, como zona wifi o como módem. Se gastan los datos de tu tarifa igual que si navegaras desde el móvil.

</details>

**Agente:** No tengo información sobre bonos específicos para Estados Unidos en la documentación. ¿Quieres que abra una incidencia para que te informen sobre este asunto?

**Cliente:** Hmm, ¿una incidencia? ¿Y eso cuánto tarda? Yo me voy pronto, no sé si me da tiempo.

**Agente:** Busco el plazo de respuesta de las incidencias.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto tarda el servicio de soporte en responder a una incidencia?"}`

<details><summary>Lo que devuelve</summary>

**Horarios y canales de atención, Estado de una incidencia** (parecido 0.403)

El estado de tus incidencias está en el área de cliente, en Incidencias. El asistente de voz puede abrir incidencias nuevas, pero no consultar las que ya están abiertas.

**Horarios y canales de atención, Canales de atención** (parecido 0.288)

| Canal | Horario | Para qué |
|---|---|---|
| Asistente de voz en tervalia.example | 24 horas, todos los días | Dudas, averías e incidencias |
| Chat del área de cliente y de la app | De lunes a sábado, de 8:00 a 22:00 | Dudas y gestiones |
| Correo atencion@tervalia.example | Respuesta en 2 días laborables | Documentación y reclamaciones |

**Horarios y canales de atención, Averías a cualquier hora** (parecido 0.252)

Las averías se pueden comunicar a cualquier hora con el asistente de voz o en la app, en Incidencias. Los técnicos trabajan de lunes a sábado, de 8:00 a 21:00.

</details>

**Agente:** No tengo en la documentación un plazo concreto de respuesta para las incidencias. Si quieres, puedo abrir una incidencia para que te contesten con los detalles sobre los precios o bonos en Estados Unidos. ¿Te parece bien?

**Cliente:** Hmm, pero si no sabes cuánto tarda, no me sirve mucho. ¿No puedes decirme al menos cuánto cuesta el roaming por megas o algo así?

**Agente:** Busco los precios exactos del roaming en Estados Unidos.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto cuesta el precio por giga o mega en roaming en Estados Unidos?"}`

<details><summary>Lo que devuelve</summary>

**Roaming, Límite de gasto en roaming** (parecido 0.455)

Cuando el gasto en roaming fuera de la Unión Europea llega a 50 € en un mes, cortamos los datos y te avisamos por SMS. Puedes volver a activarlos en la app, en Línea > Roaming fuera de la UE.

**Roaming, Roaming en la Unión Europea** (parecido 0.445)

En los países de la Unión Europea, y también en Islandia, Liechtenstein y Noruega, usas tu tarifa igual que en España: llamadas, SMS y datos, sin coste extra. Está activado desde el primer día.

Con la Móvil Ilimitada puedes gastar como máximo 25 GB al mes en roaming dentro de la Unión Europea. A partir de ahí, cada GB cuesta 1,50 €.

**Roaming, Zona 2: resto del mundo** (parecido 0.405)

| Concepto | Precio |
|---|---|
| Hacer llamadas | 1,90 € por minuto |
| Recibir llamadas | 1 € por minuto |
| Enviar SMS | 0,50 € |
| Datos | 8 € cada 100 MB |

Bono Viaje Zona 2: 500 MB y 30 minutos de llamadas durante 7 días por 15 €.

</details>

**Agente:** En la Zona dos, que incluye Estados Unidos, los datos cuestan ocho euros cada cien megas. También hay un bono de viaje para esa zona que incluye quinientos megas y treinta minutos de llamadas durante siete días por quince euros.

**Cliente:** Ah, ¿ves? Entonces el bono de quince euros sale mucho mejor, ¿no? ¿Cómo lo activo?

**Agente:** Busco información sobre cómo activar el bono de viaje para la zona dos.

*Usa buscar_documentacion* con `{"pregunta": "¿Cómo se activa el bono de viaje para la zona dos o roaming fuera de la Unión Europea?"}`

<details><summary>Lo que devuelve</summary>

**Roaming, Cómo comprar un Bono Viaje** (parecido 0.6)

En la app, en Línea > Bonos > Bono Viaje. Elige la zona y confirma. El bono empieza a contar en cuanto lo activas, así que conviene comprarlo justo antes de salir o al llegar al destino.

**Roaming, Zona 2: resto del mundo** (parecido 0.554)

| Concepto | Precio |
|---|---|
| Hacer llamadas | 1,90 € por minuto |
| Recibir llamadas | 1 € por minuto |
| Enviar SMS | 0,50 € |
| Datos | 8 € cada 100 MB |

Bono Viaje Zona 2: 500 MB y 30 minutos de llamadas durante 7 días por 15 €.

**Roaming, Roaming fuera de la Unión Europea** (parecido 0.554)

Fuera de la Unión Europea el roaming viene desactivado. Para activarlo:

1. Abre la app Tervalia.
2. Entra en Línea > Roaming fuera de la UE.
3. Activa el interruptor.

Los precios dependen de la zona del país al que viajas.

</details>

**Agente:** Para activarlo tienes que abrir la aplicación de Tervalia, entrar en Línea, luego en Bonos y después en Bono Viaje. Allí eliges la zona y confirmas la compra. Te recomiendo hacerlo justo antes de salir o al llegar al destino, ya que empieza a contar en cuanto lo activas.

**Cliente:** Vale, o sea que entro en Línea, luego Bonos y Bono Viaje, ¿no? ¿Y tengo que activar también lo del roaming fuera de la Unión Europea?

**Agente:** Busco información sobre si es necesario activar el roaming fuera de la Unión Europea para usar el bono viaje.

*Usa buscar_documentacion* con `{"pregunta": "¿Hace falta activar el roaming fuera de la Unión Europea si compras un bono viaje?"}`

<details><summary>Lo que devuelve</summary>

**Roaming, Roaming fuera de la Unión Europea** (parecido 0.638)

Fuera de la Unión Europea el roaming viene desactivado. Para activarlo:

1. Abre la app Tervalia.
2. Entra en Línea > Roaming fuera de la UE.
3. Activa el interruptor.

Los precios dependen de la zona del país al que viajas.

**Roaming, Cómo comprar un Bono Viaje** (parecido 0.588)

En la app, en Línea > Bonos > Bono Viaje. Elige la zona y confirma. El bono empieza a contar en cuanto lo activas, así que conviene comprarlo justo antes de salir o al llegar al destino.

**Roaming, Roaming en la Unión Europea** (parecido 0.548)

En los países de la Unión Europea, y también en Islandia, Liechtenstein y Noruega, usas tu tarifa igual que en España: llamadas, SMS y datos, sin coste extra. Está activado desde el primer día.

Con la Móvil Ilimitada puedes gastar como máximo 25 GB al mes en roaming dentro de la Unión Europea. A partir de ahí, cada GB cuesta 1,50 €.

</details>

**Agente:** Sí, el roaming fuera de la Unión Europea viene desactivado por defecto, así que tendrás que activar el interruptor en la aplicación en la sección de Línea y Roaming fuera de la Unión Europea. ¿Te puedo ayudar con algo más para tu viaje?

**Cliente:** Vale, entonces activo el roaming y luego compro el Bono Viaje de quince euros, ¿no? Perfecto, creo que ya lo tengo.

**Agente:** Me alegro de haberte ayudado. Que tengas muy buen viaje a Nueva York y disfrutes de la estancia. Si necesitas algo más, aquí estaré.

**Cliente:** Genial, gracias. Entonces activo el roaming y compro el bono de quince euros. ¡Adiós!

**Agente:** ¡Adiós y buen viaje! Si necesitas cualquier otra cosa, no dudes en volver a llamar.
