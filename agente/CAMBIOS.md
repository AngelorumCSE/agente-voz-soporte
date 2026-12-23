# Qué cambia en cada versión de las instrucciones

Las versiones están en [`prompts/`](prompts/). Cada cambio tiene que salir de un fallo visto en las pruebas o en una llamada.

## v1

La primera. Dice quién es el agente, cómo habla y qué puede hacer. La regla principal es contestar solo con lo que devuelve la búsqueda y ofrecer una incidencia cuando no hay respuesta. Como se escucha y no se lee, usa frases cortas y dice el número de incidencia cifra a cifra.

## v2

Corrige los dos fallos de las pruebas del 12 de diciembre de 2026:

- **[E02](../evaluacion/resultados/v1/conversaciones/E02_simulacion.md), datos en Estados Unidos.** La búsqueda no trajo el apartado que dice qué países hay en cada zona, y el agente dio los precios de la zona 2. Estados Unidos está en la 1. Ahora tiene que comprobar que el dato es del caso por el que le preguntan y, si no lo pone, volver a buscar.
- **[E08](../evaluacion/resultados/v1/conversaciones/E08_simulacion.md), televisión con fútbol.** Confirmó el correo, pero abrió la incidencia sin leer antes el resumen. Ese paso ya estaba en las instrucciones. Ahora dicen que no se salta nunca y que hay que esperar a que el cliente diga que sí.

Falta probarla, porque la primera pasada gastó la cuota gratuita del mes. Hasta entonces, el agente publicado sigue con la v1.
