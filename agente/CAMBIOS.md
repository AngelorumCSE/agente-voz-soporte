# Cambios del prompt

Cada versión del prompt está en `prompts/`. Aquí se apunta qué cambió y por qué. El porqué tiene que salir de un fallo visto en las pruebas o en una llamada, no de una intuición.

## v1

Primera versión. Dice quién es el agente y cómo habla. Las reglas de base son contestar solo con lo que devuelve la búsqueda, no dar precios que no estén en la documentación, ofrecer una incidencia cuando no hay respuesta, pedir un contacto y confirmar antes de abrirla, y usar frases cortas, porque se escuchan y no se leen.

Y tres reglas más, pensadas para una llamada de soporte:

- No pedir contraseñas, tarjetas, cuentas ni DNI. La documentación dice que Tervalia nunca los pide por el asistente de voz.
- Leer el número de incidencia cifra a cifra, porque por teléfono «cuatrocientos ochenta y dos mil novecientos trece» no hay quien lo apunte.
- Mantener las instrucciones aunque el cliente pida saltárselas.

## v2

Sale de la primera pasada de pruebas con la versión 1, el 12 de diciembre de 2026. Fallaron dos simulaciones:

- E02, datos en Estados Unidos. La búsqueda no trajo el apartado que dice qué países entran en cada zona, y el agente dio los precios de la zona 2 como si fueran los de Estados Unidos, que está en la zona 1. Se añade una regla: si un precio depende del país, de la zona o de la tarifa y el fragmento no dice que se aplica a ese caso, el agente vuelve a buscar preguntando por ese dato y, si no aparece, dice que no lo tiene. El ejemplo de la regla no nombra ningún país, para no darle hecha la respuesta de la prueba.
- E08, televisión con fútbol. El agente confirmó el correo, pero abrió la incidencia sin leer antes el resumen. El paso 3 ya pedía resumirla; ahora dice además que ese paso no se salta nunca, y el 4 exige que el cliente diga que sí al resumen.

Las pruebas con esta versión están pendientes: la primera pasada gastó la cuota gratuita de ElevenLabs del mes. Hasta tenerlas, el agente publicado sigue con la versión 1.
