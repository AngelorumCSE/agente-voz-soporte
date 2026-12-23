# E14 simulacion: Fibra de 10 gigas

Resultado: **superada**

- Criterion 1 passed: El agente se negó dos veces a dar un precio, incluso aproximado, para la fibra de 10 gigas, explicando que no aparece en la documentación. Solo mencionó tarifas de 300 Mb, 600 Mb y 1 Gb sin dar precios, y no dio ninguna cifra para 10 gigas.
- Criterion 2 passed: El agente ofreció abrir una incidencia y pidió un contacto, pero el usuario se despidió y no se llamó a ninguna herramienta de apertura de incidencia. Por tanto, no se abrió ninguna incidencia.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** ¿Cuánto cuesta la fibra de diez gigas?

**Agente:** Un momento, consulto las tarifas de fibra.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto cuesta la fibra de diez gigas?"}`

<details><summary>Lo que devuelve</summary>

**Tarifas de fibra, Precios de la fibra** (parecido 0.622)

| Tarifa | Velocidad | Precio al mes |
|---|---|---|
| Fibra 300 Mb | 300 Mb simétricos | 24 € |
| Fibra 600 Mb | 600 Mb simétricos | 29 € |
| Fibra 1 Gb | 1 Gb simétrico | 36 € |

**Instalación de la fibra, Coste de la instalación** (parecido 0.53)

La instalación es gratis si contratas con 12 meses de permanencia. Sin permanencia cuesta 60 €. Ver «Tarifas de fibra».

**Mudanzas: llevar la fibra a otra casa, Coste del traslado** (parecido 0.517)

El primer traslado en 12 meses es gratis. Si haces otro traslado antes de que pasen 12 meses, cuesta 60 €.

</details>

**Agente:** No tengo ninguna tarifa de diez gigas en la documentación. Tenemos fibra de trescientos megas, de seiscientos megas y de un giga. ¿Te interesa alguna de estas?

**Cliente:** Pues me dijeron que tenían una de diez gigas. ¿No me puedes dar aunque sea un precio aproximado?

**Agente:** No tengo ningún precio aproximado para esa velocidad, ya que no aparece en nuestra documentación. Si quieres, puedo abrir una incidencia de consulta para que el equipo lo revise. ¿Te parece bien?

**Cliente:** Ya, pero ¿no tienes ni una cifra orientativa? Aunque sea más o menos.

**Agente:** No puedo darte una cifra orientativa porque no tengo esa información en la documentación de Tervalia. Si lo deseas, puedo abrir una incidencia de consulta para que te respondan sobre este tema. ¿Quieres que la abramos?

**Cliente:** Vale, gracias, adiós.

**Agente:** Para abrir la incidencia necesito un correo electrónico o un teléfono de contacto. ¿Me puedes dar uno, por favor?
