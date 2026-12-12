# Agente de voz de soporte

[![Pruebas](https://github.com/AngelorumCSE/agente-voz-soporte/actions/workflows/tests.yml/badge.svg)](https://github.com/AngelorumCSE/agente-voz-soporte/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![AWS Lambda](https://img.shields.io/badge/AWS_Lambda-FF9900?logo=awslambda&logoColor=white)
![Amazon Bedrock](https://img.shields.io/badge/Amazon_Bedrock-01A88D?logo=amazonwebservices&logoColor=white)
![DynamoDB](https://img.shields.io/badge/DynamoDB-4053D6?logo=amazondynamodb&logoColor=white)
![ElevenLabs](https://img.shields.io/badge/ElevenLabs-000000?logo=elevenlabs&logoColor=white)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

Un asistente que atiende por voz a los clientes de Tervalia, una operadora de fibra y móvil inventada: contesta con la documentación de la empresa y, cuando la documentación no tiene la respuesta, abre una incidencia. El repositorio incluye las pruebas automáticas y una evaluación de las respuestas con un juez LLM, para medir si el agente se inventa cosas.

> **Tervalia no existe.** La empresa, su documentación y los datos de contacto de las pruebas son inventados. El nombre se buscó el 12 de diciembre de 2026 y no apareció ninguna empresa real que se llame así. La voz del agente está generada con [ElevenLabs](https://elevenlabs.io), en su plan gratuito y para uso no comercial.

> *English summary.* A voice support agent for a fictional Spanish telecom. The agent runs on ElevenLabs (speech-to-text, LLM and text-to-speech) and calls two webhook tools on an AWS Lambda function URL: one searches the company docs with Amazon Titan Text Embeddings V2 on Bedrock, the other files a ticket in DynamoDB. Every request must carry a secret header, checked before any work is done. The repo keeps the agent and tool configuration as code (ElevenLabs CLI) with versioned prompts, runs PyTest on every push, deploys with AWS SAM through GitHub Actions and OIDC (no AWS keys stored), and has an evaluation ready to run: ElevenLabs simulation, tool-call and next-reply tests plus an LLM judge on Bedrock, to be checked against hand labels (results still pending). Everything runs on free plans.

## Esquema

```mermaid
flowchart LR
  C["Cliente<br/>(desde el navegador)"] -- voz --> A
  subgraph A ["Agente en ElevenLabs"]
    direction TB
    V["voz a texto"] --> M["LLM con el prompt"] --> T["texto a voz"]
  end
  A -- "webhook con la cabecera X-Clave-Agente" --> L["API en AWS Lambda<br/>/buscar e /incidencias"]
  L -- "embedding de la pregunta" --> B["Amazon Bedrock<br/>Titan Text Embeddings V2"]
  L -- "guarda la incidencia" --> D[("DynamoDB")]
  G["GitHub Actions"] -. "despliegue con OIDC" .-> L
  G -. "pruebas del agente" .-> A
  G -. "juez Nova Lite" .-> B
```

La persona habla con el agente, y el agente decide cuándo llamar a la API: para buscar en la documentación o para guardar la incidencia.

| Pieza | Cómo está hecha | Dónde |
|---|---|---|
| Documentación de la empresa | 19 páginas en Markdown, una por tema | `docs_empresa/` |
| Búsqueda | Troceado por apartados, embeddings de Titan y similitud del coseno; BM25 como alternativa sin nube | `backend/soporte/troceado.py` y `busqueda.py` |
| API | Lambda con URL pública, cabecera secreta y validación de entradas | `backend/soporte/app.py` |
| Incidencias | DynamoDB bajo demanda, con caducidad automática a los 90 días | `backend/soporte/incidencias.py` |
| Infraestructura | Plantilla de AWS SAM y un rol para GitHub con OIDC | `infra/` |
| Agente | Configuración, herramientas y prompts versionados para la CLI de ElevenLabs | `agente/` |
| Evaluación | 18 escenarios que dan 29 pruebas de ElevenLabs, juez en Bedrock y una hoja para las etiquetas hechas a mano | `evaluacion/` |
| Pruebas y CI | PyTest con un mínimo del 90 % de cobertura, ruff y cfn-lint en cada cambio | `tests/` y `.github/workflows/` |

## Una conversación

![Conversación de prueba en el historial de ElevenLabs: el cliente pregunta cuánto cuesta la fibra de seiscientos megas, el agente avisa de que va a consultarlo, llama a buscar_documentacion y contesta que cuesta veintinueve euros al mes](demo/conversacion.png)

Una conversación de prueba, escrita y no hablada, tal como queda en el historial de ElevenLabs: el agente avisa de que va a consultarlo, llama a `buscar_documentacion` y contesta con el precio que trae la documentación.

Falta la grabación de una llamada por voz de 60 a 90 segundos en la que el agente, además, abra una incidencia. Irá en [`demo/`](demo/). Con 15 minutos de voz al mes en el plan gratuito, es más seguro enseñar una grabación que depender de una demo en directo.

## Resultados

<!-- resultados:inicio -->
| | Prompt v1 | Prompt v2 |
|---|---|---|
| Pruebas de simulación superadas | 13 de 15 (3 sin evaluar) | pendiente |
| Pruebas de herramienta superadas | 1 de 1 (4 sin evaluar) | pendiente |
| Pruebas de la siguiente respuesta superadas | 6 de 6 | pendiente |
| Juez: se apoya en la documentación | 15 de 15 | pendiente |
| Juez: no inventa datos | 15 de 15 | pendiente |
| Juez: escala cuando toca | 14 de 15 | pendiente |

- Búsqueda por palabras (BM25), en local: la página correcta sale entre los tres primeros fragmentos en 14 de 20 preguntas.
- Búsqueda con embeddings de Titan, en la API desplegada: la página correcta sale entre los tres primeros fragmentos en 17 de 20 preguntas.
- Pruebas sin evaluar con el prompt v1: 4 por un error en cómo estaban escritas y 3 por falta de cuota en ElevenLabs.
- Acuerdo del juez con las etiquetas hechas a mano: pendiente.
<!-- resultados:fin -->

Esta sección la escribe `python -m evaluacion.informe --readme` a partir de lo que hay en [`evaluacion/resultados/`](evaluacion/resultados/). Lo que aún no se ha medido aparece como pendiente.

Con el prompt v1 fallaron dos simulaciones. En la E02 (datos en Estados Unidos), la búsqueda no trajo el apartado que dice qué países van en cada zona y el agente dio los precios de la zona 2 como si fueran los de Estados Unidos. En la E08 (televisión con fútbol) abrió la incidencia sin leer antes el resumen al cliente. Las dos cosas las corrige el [prompt v2](agente/prompts/v2.md), y el porqué de cada cambio está en [CAMBIOS.md](agente/CAMBIOS.md).

El juez todavía no es fiable, y por eso sus notas de la tabla no valen como medida. Nova Lite no ve ninguno de esos dos fallos y marca otro en la E04 que no lo es. Además, con la rúbrica en su primera forma ponía notas que contradecían su propia justificación, porque «inventa» iba al revés que los otros dos criterios. Ahora se le pregunta «no_inventa», con 1 como nota buena en los tres, y escribe la justificación antes que la nota. Aun así, hasta que esté medido su acuerdo con las etiquetas hechas a mano, lo que cuenta son las pruebas de ElevenLabs. Si el acuerdo sale bajo, lo siguiente es probar un modelo más capaz como juez. Las cuatro pruebas de herramienta sin evaluar no fallaron por el agente, que mandaba bien los datos: ElevenLabs busca los parámetros de un webhook en `body.<nombre>` y las pruebas los buscaban sin ese prefijo. Ya están corregidas para la próxima pasada.

Las seis preguntas que falla la búsqueda por palabras no usan las palabras de la documentación: dicen «seiscientos megas» donde la documentación pone «600 Mb», «Nueva York» donde pone «Estados Unidos» y «quitar la fibra antes de un año» donde pone «permanencia». Los embeddings aciertan cinco de esas seis, pero fallan dos que BM25 sí encontraba: «se me han acabado los gigas» (bonos de datos) y «¿llega vuestra fibra a mi calle?» (cobertura). La de Nueva York no la acierta ninguna de las dos. En las cinco preguntas sin respuesta, el fragmento más parecido se queda entre 0,19 y 0,34, pero la búsqueda devuelve fragmentos igualmente: decidir cuándo escalar le toca al agente, que lee los fragmentos y ve que no contestan.

## Cómo ejecutarlo

En local no hace falta ninguna cuenta. Con Python 3.11 o posterior:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                                    # sin nube y sin gastar nada
cp .env.example .env                      # y rellena CABECERA_SECRETA
python backend/servidor_local.py          # la API en http://localhost:8000, buscando por palabras
```

Con la API en marcha, en otra terminal:

```bash
set -a && source .env && set +a           # carga CABECERA_SECRETA en la terminal
curl -s localhost:8000/salud
curl -s localhost:8000/buscar -H "X-Clave-Agente: $CABECERA_SECRETA" \
  -d '{"pregunta": "¿Cuánto cuesta la fibra de 600 megas?"}'
```

El despliegue en AWS, la configuración del agente en ElevenLabs y la evaluación están paso a paso en [DESPLIEGUE.md](DESPLIEGUE.md).

## Decisiones

**Trocear por apartados.** Cada página se parte por sus títulos `##`, de modo que cada fragmento trata de una sola cosa (los precios, la permanencia, cómo devolver el router). Al fragmento se le antepone el título de la página y del apartado antes de calcular el embedding, porque muchos apartados no repiten el tema en su texto: «Cómo comprar un Bono Viaje» no dice «roaming». Salen 103 fragmentos de 19 páginas.

**Sin base de datos vectorial.** Con 103 fragmentos de 512 dimensiones, el índice es un JSON que viaja con el código de la Lambda y se recorre entero en milisegundos. Con miles de documentos haría falta una base vectorial: Amazon S3 Vectors o pgvector en Aurora si se quiere controlar el coste, o una Knowledge Base de Bedrock si se prefiere que AWS gestione el troceado y la indexación.

**Cabecera secreta en lugar de IAM.** ElevenLabs no puede firmar peticiones con las credenciales de AWS, así que la URL de la Lambda es pública y la protege una cabecera que solo conoce el agente, guardada como secreto de ElevenLabs. La función la comprueba antes de leer el cuerpo y con una comparación de tiempo constante. Si la clave no está configurada, lo rechaza todo.

**Las incidencias caducan.** Cada incidencia lleva un contacto, y en una demo no tiene sentido guardarlo para siempre: DynamoDB borra cada elemento a los 90 días con su TTL. La función solo tiene permiso para escribir en la tabla, no para leerla, y los registros de CloudWatch guardan la ruta y el resultado de cada petición, nunca el cuerpo.

**El prompt se prueba sin publicarlo.** Las pruebas de ElevenLabs se lanzan con la versión del prompt sustituida solo para esa ejecución, así que el agente publicado no cambia mientras se compara la versión 1 con la 2. En las simulaciones, `abrir_incidencia` devuelve una respuesta simulada para no llenar la tabla. `buscar_documentacion` llama a la API de verdad.

**Un juez propio además de las pruebas de ElevenLabs.** Las pruebas de ElevenLabs dicen si la conversación acaba bien; el juez, Nova Lite en Bedrock, mira otra cosa: si cada dato que da el agente está en los fragmentos que devolvió la búsqueda. Puntúa tres criterios con 0 o 1 y justifica cada nota con una frase. Antes de fiarse de él, se compara con etiquetas hechas a mano y se calcula la kappa de Cohen, que descuenta los aciertos por azar.

**Permisos mínimos para GitHub.** El rol que asume GitHub Actions solo puede subir el código a una cubeta, crear conjuntos de cambios en la pila de este proyecto y llamar a dos modelos de Bedrock. Los recursos los crea un rol de servicio de CloudFormation que solo toca lo que empieza por el nombre de la pila, y al rol de la función solo se le puede asociar la política básica de Lambda. GitHub no guarda ninguna clave de AWS: se identifica con OIDC y recibe credenciales de una hora.

**Proteger la cuota.** El agente exige URL firmada (su identificador está en este repositorio público y, sin eso, cualquiera podría gastar los minutos), corta las llamadas a los 5 minutos y admite como mucho 20 conversaciones al día.

## Límites

- La empresa es ficticia y la documentación tiene 19 páginas escritas a propósito para el proyecto, con cinco temas que se dejan fuera (televisión, seguros, financiación de móviles, tarifas para empresas y prepago) para comprobar que el agente escala en vez de inventar.
- No hay telefonía: las llamadas se hacen desde el navegador. Tampoco está conectado a una centralita como Genesys Cloud.
- La evaluación tiene 18 escenarios y las etiquetas a mano son de una sola persona. Es una muestra pequeña: sirve para comparar dos versiones del prompt, no para dar una tasa de error fiable.
- El juez también es un LLM y se equivoca. Por eso se mide su acuerdo con las etiquetas.
- La cabecera secreta va en una variable de entorno de la Lambda. En producción iría en Secrets Manager y se rotaría cada cierto tiempo.
- Todo depende de planes gratuitos: 15 minutos de voz al mes en ElevenLabs y unos créditos de AWS que duran seis meses. Cuando se acaben, la API se apaga; la grabación y los resultados se quedan en el repositorio.
- Una pasada completa de las 29 pruebas gastó unos 11.400 créditos de ElevenLabs: unos 600 cada simulación y unos 40 cada prueba de herramienta o de respuesta. Es más de lo que da el plan gratuito en un mes (10.000), así que tres simulaciones se quedaron sin ejecutar. Con el plan gratuito, las simulaciones hay que repartirlas entre meses.

## Coste

Nada. GitHub es gratis para repositorios públicos, también GitHub Actions. ElevenLabs se usa con su plan gratuito, sin método de pago: si se acaba la cuota, el agente deja de contestar hasta el mes siguiente, pero no cobra. AWS se usa con el plan gratuito, que no cobra mientras no se pase al plan de pago: Lambda, DynamoDB, Bedrock, CloudWatch y S3 gastan céntimos de los créditos que da AWS al registrarse.

## Licencia

[MIT](LICENSE).
