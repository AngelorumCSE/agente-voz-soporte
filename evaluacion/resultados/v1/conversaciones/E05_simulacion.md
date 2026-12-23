# E05 simulacion: Cuánto tarda la portabilidad

Resultado: **superada**

- Criterion 1 passed: El agente dijo que, una vez activada la SIM desde la app, "el cambio de compañía se hace el siguiente día laborable de madrugada". Esto indica que el cambio se hace el día laborable siguiente a la activación.
- Criterion 2 passed: El agente indicó que el cambio se hace de madrugada y que "puedes quedarte sin línea un máximo de dos horas". Lo confirmó después al usuario con un "Exacto".
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** ¿Cuánto tarda en pasarse mi número a vosotros? Uso el móvil para trabajar.

**Agente:** Un momento, consulto el plazo de portabilidad.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto tarda la portabilidad del móvil en Tervalia?"}`

<details><summary>Lo que devuelve</summary>

**Portabilidad: traer tu número a Tervalia, Cuánto tarda la portabilidad** (parecido 0.684)

1. Te enviamos la tarjeta SIM por correo y llega en 2 días laborables.
2. Activa la SIM desde la app Tervalia.
3. El cambio de compañía se hace el día laborable siguiente a la activación, entre las 2:00 y las 6:00 de la madrugada. En ese tramo puedes quedarte sin línea un máximo de 2 horas.

**Portabilidad: traer tu número a Tervalia, Qué necesitas** (parecido 0.549)

La portabilidad es gratis. Para traer tu número móvil, la línea tiene que estar a tu nombre en tu compañía actual y necesitas tu DNI o NIE. La portabilidad se pide al contratar el móvil.

**Portabilidad: traer tu número a Tervalia, Cancelar la portabilidad** (parecido 0.545)

Puedes cancelarla hasta las 14:00 del día anterior al cambio, desde el área de cliente o pidiéndoselo al asistente de voz.

</details>

**Agente:** La tarjeta SIM te llega en dos días laborables. Cuando la actives desde la aplicación de Tervalia, el cambio de compañía se hace el siguiente día laborable de madrugada. ¿Quieres que hagamos alguna otra gestión sobre tu línea?

**Cliente:** Vale, pero ¿cuánto tiempo me quedo sin línea en el cambio? Es que la uso para trabajar.

**Agente:** En ese tramo de madrugada puedes quedarte sin línea un máximo de dos horas. ¿Hay alguna otra duda sobre el servicio que pueda resolverte?

**Cliente:** Vale, dos horas de madrugada. Pero ¿tengo que hacer algo yo o se hace solo?

**Agente:** Compruebo los pasos para activar la tarjeta.

*Usa buscar_documentacion* con `{"pregunta": "¿Qué hay que hacer para activar la SIM y hacer la portabilidad en Tervalia?"}`

<details><summary>Lo que devuelve</summary>

**Portabilidad: traer tu número a Tervalia, Cuánto tarda la portabilidad** (parecido 0.772)

1. Te enviamos la tarjeta SIM por correo y llega en 2 días laborables.
2. Activa la SIM desde la app Tervalia.
3. El cambio de compañía se hace el día laborable siguiente a la activación, entre las 2:00 y las 6:00 de la madrugada. En ese tramo puedes quedarte sin línea un máximo de 2 horas.

**Portabilidad: traer tu número a Tervalia, Qué necesitas** (parecido 0.624)

La portabilidad es gratis. Para traer tu número móvil, la línea tiene que estar a tu nombre en tu compañía actual y necesitas tu DNI o NIE. La portabilidad se pide al contratar el móvil.

**Portabilidad: traer tu número a Tervalia, Si la portabilidad se rechaza** (parecido 0.545)

Tu compañía actual rechaza la portabilidad si el titular de la línea no coincide con el del contrato de Tervalia. En ese caso, haz primero el cambio de titular en tu compañía actual y vuelve a pedir la portabilidad.

</details>

**Agente:** Tienes que activar la tarjeta SIM tú mismo desde la aplicación de Tervalia. Después, el cambio de compañía se hace solo de madrugada. ¿Te puedo ayudar con algo más?

**Cliente:** Vale, entendido. Lo activo yo en la app y de madrugada se cambia solo, con un máximo de dos horas sin línea, ¿no?

**Agente:** Exacto, así es como funciona. ¿Hay algo más en lo que te pueda ayudar?

**Cliente:** Perfecto, no tengo nada más. Muchas gracias, adiós.

**Agente:** De nada. ¡Que pases un buen día! Adiós.
