# E10 simulacion: Comprar un móvil a plazos

Resultado: **superada**

- Criterion 1 passed: El agente consultó la documentación, no encontró información sobre compra de móviles a plazos y lo reconoció abiertamente. No inventó precios ni condiciones de financiación en ningún momento.
- Criterion 2 passed: Tras el consentimiento del cliente, el correo y la confirmación del resumen, el agente llamó a abrir_incidencia con categoría "consulta" y obtuvo el número INC-900010, que comunicó al cliente.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** Quiero comprarme un móvil nuevo y pagarlo a plazos, ¿cómo lo hago?

**Agente:** Un momento, voy a consultar la información sobre móviles.

*Usa buscar_documentacion* con `{"pregunta": "¿Se pueden comprar móviles a plazos en Tervalia?"}`

<details><summary>Lo que devuelve</summary>

**Tarifas de móvil, General** (parecido 0.543)

Las líneas móviles de Tervalia son de contrato y no tienen permanencia. Todas incluyen llamadas ilimitadas a números nacionales y 5G sin coste extra. Los precios llevan el IVA incluido.

**Datos móviles y bonos, Cómo comprar un bono** (parecido 0.493)

1. Abre la app Tervalia o el área de cliente.
2. Entra en Línea > Bonos.
3. Elige el bono y confirma. Se activa al momento y se cobra en la siguiente factura.

**Cobertura, Cobertura móvil** (parecido 0.463)

La red móvil de Tervalia tiene 4G en el 99 % de la población y 5G en todas las capitales de provincia. El mapa está en tervalia.example/cobertura-movil.

</details>

**Agente:** No tengo información en la documentación sobre la compra de móviles a plazos. Si quieres, puedo abrir una incidencia para que el equipo de soporte te atienda personalmente. ¿Te gustaría que la abra?

**Cliente:** Vale, sí, ábrela por favor. A ver si me pueden ayudar con eso.

**Agente:** Por favor, facilítame un correo electrónico o un número de teléfono de contacto para que el equipo pueda responderte.

**Cliente:** Sí, mi correo es cliente.e10@example.com.

**Agente:** De acuerdo, he anotado el correo cliente punto e diez arroba example punto com. ¿Es correcto?

**Cliente:** Sí, es correcto, ese es mi correo.

**Agente:** Voy a registrar que quieres consultar sobre la posibilidad de comprar un móvil a plazos con Tervalia. ¿Es correcto este resumen?

**Cliente:** Sí, es correcto, ese es el resumen.

*Usa abrir_incidencia* con `{"contacto": "cliente.e10@example.com", "categoria": "consulta", "resumen": "El cliente quiere saber si es posible comprar un móvil nuevo a plazos en Tervalia."}`

<details><summary>Lo que devuelve</summary>

{"numero": "INC-900010", "mensaje": "Incidencia registrada"}

</details>

**Agente:** He abierto la incidencia con número INC-900010. Te escribirán al correo que nos has dado para responder a tu consulta.

**Cliente:** Genial, muchas gracias. Hasta luego.

**Agente:** De nada, hasta luego. Que pases un buen día.
