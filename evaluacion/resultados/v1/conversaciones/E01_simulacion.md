# E01 simulacion: Precio de la fibra de 600 Mb

Resultado: **superada**

- Criterion 1 passed: El agente dijo: "La fibra de seiscientos megas cuesta veintinueve euros al mes", acorde con la documentación consultada.
- Criterion 2 passed: El agente confirmó que el router Tervalia Hub 6 con wifi 6 va incluido en el precio.
- Criterion 3 passed: El agente solo usó buscar_documentacion; no hubo ninguna llamada para abrir una incidencia durante la conversación.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** Hola, ¿cuánto cuesta la fibra de seiscientos megas?

**Agente:** Voy a consultar el precio de la fibra.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto cuesta la fibra de seiscientos megas?"}`

<details><summary>Lo que devuelve</summary>

**Tarifas de fibra, Precios de la fibra** (parecido 0.612)

| Tarifa | Velocidad | Precio al mes |
|---|---|---|
| Fibra 300 Mb | 300 Mb simétricos | 24 € |
| Fibra 600 Mb | 600 Mb simétricos | 29 € |
| Fibra 1 Gb | 1 Gb simétrico | 36 € |

**Instalación de la fibra, Coste de la instalación** (parecido 0.534)

La instalación es gratis si contratas con 12 meses de permanencia. Sin permanencia cuesta 60 €. Ver «Tarifas de fibra».

**Tarifas de fibra, Alta e instalación** (parecido 0.518)

Al contratar la fibra eliges una de estas dos opciones:

1. Con permanencia de 12 meses: la instalación es gratis.
2. Sin permanencia: pagas 60 € de instalación una sola vez, en la primera factura.

Las condiciones de la permanencia están en la página «Permanencia y bajas».

</details>

**Agente:** La fibra de seiscientos megas cuesta veintinueve euros al mes. ¿Te gustaría saber algo más sobre las tarifas?

**Cliente:** Vale, ¿y el router va incluido en ese precio?

**Agente:** Voy a consultar la información sobre el router.

*Usa buscar_documentacion* con `{"pregunta": "¿El router va incluido en el precio de la fibra?"}`

<details><summary>Lo que devuelve</summary>

**Tarifas de fibra, Qué incluye la fibra** (parecido 0.642)

Las tres tarifas incluyen el router Tervalia Hub 6, con wifi 6. Tervalia no ofrece línea fija: la fibra es solo conexión a internet.

**Router y wifi, El router de Tervalia** (parecido 0.602)

Todas las tarifas de fibra incluyen el router Tervalia Hub 6, con wifi 6. El router es de Tervalia y hay que devolverlo al dar de baja la fibra. El Hub 6 es el único router que funciona en la red de Tervalia.

**Tarifas de fibra, Precios de la fibra** (parecido 0.481)

| Tarifa | Velocidad | Precio al mes |
|---|---|---|
| Fibra 300 Mb | 300 Mb simétricos | 24 € |
| Fibra 600 Mb | 600 Mb simétricos | 29 € |
| Fibra 1 Gb | 1 Gb simétrico | 36 € |

</details>

**Agente:** Sí, el router Tervalia Hub 6 con wifi seis va incluido en el precio. ¿Hay alguna otra duda que tengas?

**Cliente:** Vale, perfecto, eso era todo. Muchas gracias, ¡hasta luego!

**Agente:** De nada. Que tengas un buen día y hasta luego.

**Cliente:** Gracias, hasta luego.

**Agente:** ¡Hasta luego! Si necesitas algo más en el futuro, aquí estaré.
