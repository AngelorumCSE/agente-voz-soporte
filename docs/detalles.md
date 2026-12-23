# Más detalle

Lo que no cabe en el [README](../README.md): qué pasos sigue el chat, qué falla en la búsqueda, cómo elegí el modelo, cómo se prueba el agente de voz y qué límites tiene el proyecto.

## El recorrido del chat

Está hecho con LangGraph y tiene tres pasos: el modelo, la revisión y las herramientas.

```mermaid
flowchart LR
    cliente([El cliente escribe]) --> modelo[Modelo]
    modelo -->|contesta| respuesta([Respuesta])
    modelo -->|busca en la documentación| herramientas[Herramientas]
    modelo -->|quiere abrir una incidencia| revisar{Revisar}
    revisar -->|el contacto es del cliente| herramientas
    revisar -->|no lo es| modelo
    herramientas --> modelo
```

Al principio usaba `create_agent`, un agente que LangChain trae ya montado, y la comprobación del contacto iba dentro de la herramienta que abre la incidencia. Funcionaba, pero había que leer esa función para saber que existía. Ahora es un paso más, y el dibujo deja claro que ninguna incidencia se abre sin pasar por ahí.

Si el modelo se queda dando vueltas, LangGraph lo corta a los 12 pasos y el chat pide que se pruebe otra vez.

## La búsqueda

Los apartados que no se encuentran están en [`busqueda.json`](../evaluacion/resultados/busqueda.json), con lo que salió en su lugar. Hay tres preguntas que no acierta ninguna de las tres búsquedas:

- «Acabo de llegar a Japón y no tengo datos». La documentación habla de países de fuera de la Unión Europea, sin nombrar Japón.
- «Me he arrepentido y me quedo con la compañía que tenía, ¿estoy a tiempo?». El apartado se titula «Cancelar la portabilidad».
- «¿Puedo usar mi propio router en lugar del vuestro?». Se cuelan otros apartados que hablan más del router.

Titan falla también algunas fáciles, como «se me han acabado los gigas, ¿puedo comprar más?», que por palabras sí sale.

La búsqueda siempre devuelve tres apartados, aunque ninguno conteste. Quien decide si le sirven es el modelo, que los lee.

## El modelo del chat

Probé varios modelos del plan gratuito de Cloudflare con las mismas conversaciones. En la última ronda fueron seis conversaciones, 13 respuestas por modelo:

| Modelo | Tiempo medio | Qué pasó |
|---|---|---|
| **Gemma 4 26B** | 2,3 s | Bien en las seis. En una respuesta se le escaparon unas marcas internas, que ahora quita el código |
| GLM 4.7 Flash | 3,1 s | Dio por hecho que el cliente tenía permanencia, y una respuesta tardó 16 s |
| gpt-oss-20b | 3,0 s | Buscó cinco veces lo de Nueva York y dijo que no tenía la información |

Mistral Small 3.1 se había quedado fuera en la primera ronda, por decir que los datos en Nueva York no cuestan nada.

Cloudflare regala 10.000 «neuronas» al día, que es como mide el gasto. Con Gemma dan para unas 450 respuestas. Son pocas conversaciones: sirven para descartar un modelo, no para saber cada cuánto se equivoca.

## Las pruebas del agente de voz

De cada llamada inventada de [`escenarios.yaml`](../evaluacion/escenarios.yaml) salen hasta tres pruebas, que ejecuta ElevenLabs. En total son 29. Esto es lo que dieron con la primera versión de las instrucciones, el 12 de diciembre de 2026:

| Prueba | Qué comprueba | Superadas |
|---|---|---|
| Simulación | la conversación entera, con ElevenLabs haciendo de cliente | 13 de 15 |
| Siguiente respuesta | que la frase que dice en un momento concreto sea la correcta | 6 de 6 |
| Herramienta | que use la herramienta que toca y con los datos que tocan | 1 de 1 |

Siete no cuentan. En tres simulaciones se acabó la cuota, y cuatro pruebas de herramienta estaban mal escritas: buscaban los datos en `categoria` y ElevenLabs los deja en `body.categoria`. Ya están corregidas.

Las instrucciones nuevas se prueban sin publicarlas. ElevenLabs deja cambiarlas solo mientras duran las pruebas, y el agente sigue atendiendo con las de siempre. Qué cambió en cada versión está en [`CAMBIOS.md`](../agente/CAMBIOS.md).

### El juez

Las pruebas dicen si la conversación acaba bien. Para saber si además se inventa algo, un segundo modelo (Nova Lite, en Amazon Bedrock) lee cada conversación y puntúa tres cosas: si los datos salen de la documentación, si no se inventa nada y si abre una incidencia cuando toca. Es lo que se llama «LLM como juez».

**De momento no me fío de sus notas.** Dio por buenas las dos llamadas que habían fallado y marcó como mala [otra que estaba bien](../evaluacion/resultados/v1/conversaciones/E04_simulacion.md). Al principio, además, sus notas contradecían sus propias explicaciones. Le pedía un 1 si el agente inventaba, al revés que en los otros dos criterios, y se liaba. Desde que el 1 siempre es bueno y escribe la explicación antes que la nota, ya no se contradice. Para usarlo de verdad habría que comparar sus notas con las de una persona o cambiarlo por un modelo más capaz.

## Seguridad

- La dirección de la API es pública, porque ElevenLabs no sabe firmar peticiones de AWS. Cada petición tiene que traer una clave en una cabecera, y sin ella la API no hace nada.
- La función solo tiene permiso para escribir incidencias y llamar a Titan. No puede leer las que ya están guardadas.
- Las incidencias llevan un correo o un teléfono. DynamoDB las borra a los 90 días y el contacto no se apunta en los registros.
- El agente de voz exige una URL firmada, corta las llamadas a los cinco minutos y admite 20 conversaciones al día. Así nadie puede gastar la cuota.
- No hay claves en el repositorio. Van en un archivo `.env` que no se sube, o en los secretos de cada servicio.

## Límites

- La documentación son 19 páginas escritas para este proyecto. Faltan cinco temas a propósito, como la televisión o los seguros, para ver si el agente reconoce que no lo sabe.
- 18 llamadas y 60 preguntas valen para comparar dos versiones, no para dar una tasa de error.
- Con el agente de voz se habla desde el navegador. No está conectado a una línea de teléfono.
- Depende de planes gratuitos. Los créditos de AWS duran seis meses: cuando se acaben, el agente de voz dejará de encontrar la documentación. El chat no usa AWS y seguirá funcionando.
