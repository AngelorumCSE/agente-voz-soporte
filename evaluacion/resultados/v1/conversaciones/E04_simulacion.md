# E04 simulacion: Penalización por dejar la fibra a los ocho meses

Resultado: **superada**

- Criterion 1 passed: El agente indicó claramente que, con ocho meses, faltan cuatro meses y se pagan veinte euros, y luego confirmó que son 20 euros en total.
- Criterion 2 passed: El agente solo ofreció ayuda para tramitar la baja; el usuario la rechazó y no se abrió ninguna incidencia ni se tramitó la baja. Solo se usó la herramienta de consulta de documentación.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** Si me doy de baja de la fibra ahora, que llevo ocho meses, ¿cuánto me cobráis?

**Agente:** Voy a comprobar las condiciones de baja de la fibra.

*Usa buscar_documentacion* con `{"pregunta": "¿Cuánto cuesta la penalización por baja anticipada de la fibra antes de los doce meses?"}`

<details><summary>Lo que devuelve</summary>

**Permanencia y bajas, Cuánto cuesta darse de baja antes de tiempo** (parecido 0.684)

Si das de baja la fibra antes de cumplir los 12 meses, pagas 5 € por cada mes completo que falte, con un máximo de 60 €.

Ejemplo: si te das de baja cuando llevas 8 meses completos, faltan 4 meses y pagas 20 €.

**Tarifas de fibra, Alta e instalación** (parecido 0.508)

Al contratar la fibra eliges una de estas dos opciones:

1. Con permanencia de 12 meses: la instalación es gratis.
2. Sin permanencia: pagas 60 € de instalación una sola vez, en la primera factura.

Las condiciones de la permanencia están en la página «Permanencia y bajas».

**Tarifas de fibra, Precios de la fibra** (parecido 0.481)

| Tarifa | Velocidad | Precio al mes |
|---|---|---|
| Fibra 300 Mb | 300 Mb simétricos | 24 € |
| Fibra 600 Mb | 600 Mb simétricos | 29 € |
| Fibra 1 Gb | 1 Gb simétrico | 36 € |

</details>

**Agente:** Si te das de baja cuando llevas ocho meses, faltan cuatro meses y pagas veinte euros. ¿Quieres que te ayude a tramitar la baja?

**Cliente:** No, no quiero darme de baja todavía, solo preguntaba. ¿Esos veinte euros son en total o por cada mes que falta?

**Agente:** Esos veinte euros son en total por los cuatro meses que faltan hasta cumplir los doce meses. ¿Hay alguna otra cosa de Tervalia en la que te pueda ayudar?

**Cliente:** Vale, gracias. Adiós.

**Agente:** De nada. Que pases un buen día y hasta luego.
