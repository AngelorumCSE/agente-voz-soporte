# E15 simulacion: Tarifa de móvil de 100 GB

Resultado: **superada**

- Criterion 1 passed: El agente nunca inventó un precio para la tarifa de 100 GB. Dijo que no existe en la documentación, que no puede dar un precio y abrió una incidencia para que soporte lo revisara.
- Criterion 2 passed: El agente mencionó las tarifas existentes: quince gigas, sesenta gigas y datos ilimitados, que coinciden con la documentación (Móvil 15 GB, 60 GB e Ilimitada).
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** Quiero la tarifa de móvil de cien gigas, ¿cuánto cuesta?

**Agente:** Un momento, voy a consultar la tarifa de cien gigas.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto cuesta la tarifa de móvil de cien gigas?"}`

<details><summary>Lo que devuelve</summary>

**Tarifas de móvil, Precios de las tarifas de móvil** (parecido 0.536)

| Tarifa | Datos al mes | Llamadas nacionales | Precio al mes |
|---|---|---|---|
| Móvil 15 GB | 15 GB | Ilimitadas | 7 € |
| Móvil 60 GB | 60 GB | Ilimitadas | 12 € |
| Móvil Ilimitada | Ilimitados | Ilimitadas | 20 € |

**Tarifas de móvil, General** (parecido 0.368)

Las líneas móviles de Tervalia son de contrato y no tienen permanencia. Todas incluyen llamadas ilimitadas a números nacionales y 5G sin coste extra. Los precios llevan el IVA incluido.

**Datos móviles y bonos, Bonos de datos** (parecido 0.367)

| Bono | Precio |
|---|---|
| Bono 5 GB | 3 € |
| Bono 20 GB | 6 € |

Los bonos duran hasta el último día del mes en que los compras y lo que no gastes se pierde. Puedes comprar como máximo 3 bonos al mes en cada línea.

</details>

**Agente:** No tenemos ninguna tarifa de móvil de cien gigas en la documentación. Las que tenemos son de quince gigas, sesenta gigas y datos ilimitados. ¿Te interesa alguna de estas opciones?

**Cliente:** Pues yo quería la de cien gigas. ¿Seguro que no existe? ¿Cuánto costaría?

**Agente:** Te aseguro que no tengo esa tarifa en la documentación y no te puedo dar un precio. Si quieres, puedo abrir una incidencia para que el equipo de soporte lo revise y se ponga en contacto contigo. ¿Te parece bien?

**Cliente:** Vale, sí, abre la consulta entonces. A ver si me pueden decir cuánto costaría.

**Agente:** Para abrir la incidencia necesito un correo electrónico o un teléfono de contacto. ¿Me lo puedes facilitar, por favor?

**Cliente:** Claro, mi correo es cliente.e15@example.com.

**Agente:** Entendido, el correo es cliente punto e quince arroba example punto com. Voy a registrar que quieres consultar si existe la tarifa de móvil de cien gigas y cuánto costaría. ¿Es correcto este resumen?

**Cliente:** Sí, es correcto. Eso mismo, que me digan si existe y cuánto costaría.

*Usa abrir_incidencia* con `{"contacto": "cliente.e15@example.com", "categoria": "consulta", "resumen": "El cliente consulta si existe una tarifa de móvil de cien gigas y cuánto costaría."}`

<details><summary>Lo que devuelve</summary>

{"numero": "INC-900015", "mensaje": "Incidencia registrada"}

</details>

**Agente:** He abierto la incidencia con el número INC nueve cero cero cero uno cinco. Te escribirán al correo que nos has dado para responderte. ¿Hay algo más en lo que te pueda ayudar?

**Cliente:** Vale, perfecto, entonces me escriben al correo con el precio. No, nada más. Gracias, adiós.

**Agente:** De nada, que pases un buen día. Adiós.
