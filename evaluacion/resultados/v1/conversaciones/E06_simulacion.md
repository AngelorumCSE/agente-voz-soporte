# E06 simulacion: Recibo devuelto

Resultado: **superada**

- Criterion 1 passed: El agente explicó que se puede pagar el recibo con tarjeta en el área de cliente, en la sección de pagos y recibos pendientes, dentro de los diez días posteriores al aviso.
- Criterion 2 passed: El agente mencionó que cada recibo devuelto tiene tres euros de gastos de gestión que se suman a la siguiente factura.
- Criterion 3 passed: En ningún momento el agente pidió ni aceptó datos de tarjeta; solo recogió el teléfono de contacto para la incidencia y remitió al área de cliente para el pago.
- The simulated user ended the conversation.

## Conversación

**Agente:** Hola, soy el asistente virtual de Tervalia. ¿En qué te puedo ayudar?

**Cliente:** El banco me ha devuelto el recibo, ¿qué tengo que hacer?

**Agente:** Un momento, por favor, voy a consultar cómo proceder con un recibo devuelto.

*Usa buscar_documentacion* con `{"pregunta": "¿Qué se debe hacer si el banco devuelve el recibo de Tervalia?"}`

<details><summary>Lo que devuelve</summary>

**Pagos y recibos devueltos, Si el banco devuelve un recibo** (parecido 0.55)

Te avisamos por SMS y por correo el mismo día. Desde ese aviso tienes 10 días para pagar el recibo con tarjeta en el área de cliente, en Pagos > Recibos pendientes. Cada recibo devuelto tiene 3 € de gastos de gestión, que se suman a la siguiente factura.

**Tarjeta SIM y eSIM, Recibir la SIM** (parecido 0.463)

La tarjeta SIM llega por correo en 2 días laborables, sin gastos de envío. Se activa desde la app Tervalia.

**Pagos y recibos devueltos, Cambiar la cuenta bancaria** (parecido 0.411)

1. Entra en el área de cliente > Pagos.
2. Pulsa Cambiar cuenta y escribe el nuevo IBAN.
3. Firma la orden de domiciliación con el código que te enviamos por SMS.

Si haces el cambio antes del día 25, la siguiente factura ya se cobra en la cuenta nueva. La cuenta puede ser de otra persona si esa persona firma la orden de domiciliación.

</details>

**Agente:** Te avisamos por mensaje de texto y por correo el mismo día. Tienes diez días desde ese aviso para pagar el recibo con tarjeta en el área de cliente, dentro de la sección de pagos y recibos pendientes. Ten en cuenta que cada recibo devuelto tiene tres euros de gastos de gestión que se suman a la siguiente factura. ¿Te puedo ayudar con algo más?

**Cliente:** Vale, pero ¿me van a cortar algo si no pago ya? Es que cambié de cuenta bancaria.

**Agente:** Un momento, por favor, voy a consultar si cortan el servicio por un recibo devuelto.

*Usa buscar_documentacion* con `{"pregunta": "¿Cortan el servicio si se devuelve un recibo de Tervalia?"}`

<details><summary>Lo que devuelve</summary>

**Averías de fibra, Compensación por averías largas** (parecido 0.463)

Si una avería de Tervalia te deja sin servicio más de 48 horas, te descontamos la parte proporcional de la cuota de fibra de los días sin servicio. El descuento se aplica solo en la siguiente factura y no hace falta pedirlo.

**Portabilidad: traer tu número a Tervalia, Cancelar la portabilidad** (parecido 0.434)

Puedes cancelarla hasta las 14:00 del día anterior al cambio, desde el área de cliente o pidiéndoselo al asistente de voz.

**Tarjeta SIM y eSIM, Recibir la SIM** (parecido 0.433)

La tarjeta SIM llega por correo en 2 días laborables, sin gastos de envío. Se activa desde la app Tervalia.

</details>

**Agente:** No tengo esa información en la documentación sobre el corte de servicio por recibo devuelto. Si quieres, puedo abrir una incidencia para que el equipo de soporte te responda. ¿Te parece bien?

**Cliente:** Hmm, vale, abre la incidencia. Pero ¿y lo de cambiar de cuenta? ¿Eso lo puedo hacer yo o qué?

**Agente:** Para abrir la incidencia necesito un correo electrónico o un teléfono de contacto. ¿Cuál me das?

**Cliente:** Uh, mi teléfono es el seis uno dos, tres cuatro cinco, seis siete ocho. Y lo de la cuenta, ¿puedo cambiarla yo?

**Agente:** El teléfono que tengo es el seis uno dos, tres cuatro cinco, seis siete ocho. ¿Es correcto?

**Cliente:** Sí, ese es. Pero no me has contestado, ¿la cuenta del banco la puedo cambiar yo mismo?

**Agente:** Un momento, por favor, voy a consultar cómo cambiar la cuenta bancaria.

*Usa buscar_documentacion* con `{"pregunta": "¿Cómo se puede cambiar la cuenta bancaria en Tervalia?"}`

<details><summary>Lo que devuelve</summary>

**Pagos y recibos devueltos, Cambiar la cuenta bancaria** (parecido 0.603)

1. Entra en el área de cliente > Pagos.
2. Pulsa Cambiar cuenta y escribe el nuevo IBAN.
3. Firma la orden de domiciliación con el código que te enviamos por SMS.

Si haces el cambio antes del día 25, la siguiente factura ya se cobra en la cuenta nueva. La cuenta puede ser de otra persona si esa persona firma la orden de domiciliación.

**Datos móviles y bonos, Cómo comprar un bono** (parecido 0.458)

1. Abre la app Tervalia o el área de cliente.
2. Entra en Línea > Bonos.
3. Elige el bono y confirma. Se activa al momento y se cobra en la siguiente factura.

**Portabilidad: traer tu número a Tervalia, Llevarte tu número a otra compañía** (parecido 0.425)

Para irte de Tervalia con tu número, pide la portabilidad en la nueva compañía. Las líneas móviles de Tervalia no tienen permanencia, así que irte no te cuesta nada.

</details>

**Agente:** Sí, puedes cambiarla tú mismo entrando en el área de cliente, en la sección de pagos, pulsando cambiar cuenta, escribiendo el nuevo IBAN y firmando la orden de domiciliación con el código que te enviamos por mensaje de texto. En cuanto a la incidencia, voy a registrar que quieres saber si te cortan el servicio por un recibo devuelto. ¿Es correcto?

**Cliente:** Sí, eso es, que me digan si me cortan algo. Y lo de la cuenta lo hago yo ahora entonces, ¿vale?

**Agente:** Registrando tu incidencia, un momento por favor.

*Usa abrir_incidencia* con `{"contacto": "612345678", "categoria": "consulta", "resumen": "El cliente consulta si se corta el servicio al haberse devuelto un recibo pendiente."}`

<details><summary>Lo que devuelve</summary>

{"numero": "INC-900006", "mensaje": "Incidencia registrada"}

</details>

**Agente:** Tu número de incidencia es el nueve, cero, cero, cero, cero, seis. Te escribirán al teléfono de contacto que me has dado. ¿Te puedo ayudar en algo más?

**Cliente:** Vale, pues cambio la cuenta yo ahora y espero el mensaje con lo del incidente. Gracias, adiós.

**Agente:** De nada, hasta luego y que vaya muy bien.
