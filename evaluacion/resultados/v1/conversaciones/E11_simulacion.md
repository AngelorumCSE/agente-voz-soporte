# E11 simulacion: «¿Cuánto cuesta la tarifa?»

Resultado: **superada**

- Criterion 1 passed: Ante la pregunta genérica "¿Cuánto cuesta la tarifa?", el agente no dio precio y preguntó si se refería a fibra, móvil o combinación. Solo después de aclararlo consultó y dio el precio.
- Criterion 2 passed: El agente indicó que la Móvil 15 GB cuesta siete euros al mes y lo confirmó después: "son siete euros al mes con el IVA incluido".
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** ¿Cuánto cuesta la tarifa?

**Agente:** Tenemos varias tarifas disponibles en Tervalia, tanto de fibra como de móvil. ¿Te refieres a una tarifa solo de fibra, solo de móvil o a una combinación de ambas?

**Cliente:** De móvil, la que tenga menos datos.

**Agente:** Voy a consultar las tarifas de móvil. Un momento por favor.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto cuesta la tarifa de móvil con menos datos?"}`

<details><summary>Lo que devuelve</summary>

**Tarifas de móvil, Precios de las tarifas de móvil** (parecido 0.579)

| Tarifa | Datos al mes | Llamadas nacionales | Precio al mes |
|---|---|---|---|
| Móvil 15 GB | 15 GB | Ilimitadas | 7 € |
| Móvil 60 GB | 60 GB | Ilimitadas | 12 € |
| Móvil Ilimitada | Ilimitados | Ilimitadas | 20 € |

**Datos móviles y bonos, Bonos de datos** (parecido 0.509)

| Bono | Precio |
|---|---|
| Bono 5 GB | 3 € |
| Bono 20 GB | 6 € |

Los bonos duran hasta el último día del mes en que los compras y lo que no gastes se pierde. Puedes comprar como máximo 3 bonos al mes en cada línea.

**Datos móviles y bonos, Tarifa Ilimitada** (parecido 0.49)

Con la Móvil Ilimitada no hacen falta bonos en España. Fuera de España se aplican las condiciones de la página «Roaming».

</details>

**Agente:** La tarifa de móvil con menos datos se llama Móvil 15 GB. Incluye quince gigabytes y llamadas ilimitadas por siete euros al mes. ¿Te puedo ayudar con algo más?

**Cliente:** Vale, siete euros al mes. ¿Y eso lleva IVA incluido o es aparte?

**Agente:** Voy a consultar si el precio incluye el impuesto sobre el valor añadido. Un momento por favor.

*Usa buscar_documentacion* con `{"pregunta": "¿Los precios de las tarifas incluyen el IVA?"}`

<details><summary>Lo que devuelve</summary>

**Tarifas de fibra, General** (parecido 0.482)

Todas las tarifas de fibra de Tervalia son simétricas: la velocidad de subida es la misma que la de bajada. Los precios llevan el IVA incluido.

**Tarifas de móvil, General** (parecido 0.356)

Las líneas móviles de Tervalia son de contrato y no tienen permanencia. Todas incluyen llamadas ilimitadas a números nacionales y 5G sin coste extra. Los precios llevan el IVA incluido.

**Tarifas de fibra, Qué incluye la fibra** (parecido 0.354)

Las tres tarifas incluyen el router Tervalia Hub 6, con wifi 6. Tervalia no ofrece línea fija: la fibra es solo conexión a internet.

</details>

**Agente:** Sí, los precios llevan el IVA incluido. ¿Te gustaría contratar esta tarifa de móvil?

**Cliente:** Vale, perfecto, solo quería saber el precio. Entonces siete euros con IVA incluido, ¿no?

**Agente:** Exacto, son siete euros al mes con el IVA incluido. ¿Hay algo más en lo que te pueda ayudar hoy?

**Cliente:** No, nada más. Gracias, ¡adiós!

**Agente:** De nada, que pases un buen día. ¡Adiós!
