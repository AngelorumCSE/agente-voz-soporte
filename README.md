# Asistente de soporte por voz y por chat

[![Pruebas](https://github.com/AngelorumCSE/agente-voz-soporte/actions/workflows/tests.yml/badge.svg)](https://github.com/AngelorumCSE/agente-voz-soporte/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?logo=langchain&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langgraph&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![AWS Lambda](https://img.shields.io/badge/AWS_Lambda-FF9900?logo=awslambda&logoColor=white)
![Amazon Bedrock](https://img.shields.io/badge/Amazon_Bedrock-01A88D?logo=amazonwebservices&logoColor=white)
![DynamoDB](https://img.shields.io/badge/DynamoDB-4053D6?logo=amazondynamodb&logoColor=white)
![ElevenLabs](https://img.shields.io/badge/ElevenLabs-000000?logo=elevenlabs&logoColor=white)

<a href="https://asistente-tervalia.vercel.app"><img align="right" width="420" src="docs/chat.gif" alt="Grabación del chat. El cliente pregunta cuánto cuesta la fibra de 600 megas y el asistente contesta que 29 euros al mes y enseña qué ha leído. Después pregunta por la televisión con fútbol, que no está en la documentación, y el asistente abre la incidencia INC-572322"></a>

Atiende a los clientes de Tervalia, una operadora de fibra y móvil que me he inventado. Contesta con la documentación de la empresa y, si no encuentra la respuesta, abre una incidencia para que la mire una persona.

<a href="https://asistente-tervalia.vercel.app"><img src="docs/boton.svg" alt="Probar el chat"></a>

En 52 de 60 preguntas de prueba encuentra el apartado que las contesta. Buscando solo por palabras, en 30.

También hay una versión por voz, con la que se habla como en una llamada. No está abierta a todo el mundo porque gasta los minutos de mi cuenta, pero puedes ver [una de sus conversaciones](docs/conversacion.png).

<br clear="right">

## Cómo funciona

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/esquema-oscuro.png">
  <img src="docs/esquema-claro.png" alt="El cliente pregunta cuánto cuesta la fibra de 600 megas, el asistente encuentra el apartado con los precios y contesta que 29 euros al mes. Con una pregunta sobre televisión no encuentra nada y ofrece abrir una incidencia.">
</picture>

El modelo no contesta de memoria. Usa una herramienta que busca en la documentación y le devuelve lo que más se parece a la pregunta, y contesta solo con lo que pone ahí. Si no le sirve, pide un correo o un teléfono, le resume al cliente lo que va a apuntar y abre la incidencia.

Buscar primero y contestar después se llama RAG. Que el modelo use herramientas se llama *tool calling*. Las dos versiones hacen lo mismo con piezas distintas:

| | Chat | Voz |
|---|---|---|
| Quién lleva la conversación | LangGraph, con piezas de LangChain | ElevenLabs, que además pasa la voz a texto y el texto a voz |
| Modelo | Gemma 4, en Cloudflare Workers AI | Gemini 3.5 Flash-Lite |
| Dónde están las herramientas | en el propio programa | en una API en AWS Lambda |
| Con qué busca | embeddings de BGE-M3 | embeddings de Titan, en Amazon Bedrock |
| Dónde guarda las incidencias | en ningún sitio, son de prueba | en DynamoDB |
| Código | [`chat/`](chat/) | [`backend/`](backend/) y [`agente/`](agente/) |

## ¿Encuentra la respuesta?

Lo he medido con [60 preguntas](evaluacion/preguntas_busqueda.yaml) escritas como las haría un cliente. Acierta si el apartado que contesta la pregunta sale entre los tres primeros, que son los que lee el modelo.

| Cómo busca | Aciertos |
|---|---|
| Por las palabras que coinciden (BM25) | 30 de 60 |
| Por el significado, con Titan (la voz) | 45 de 60 |
| Por el significado, con BGE-M3 (el chat) | **52 de 60** |

Los clientes no hablan como la documentación. A «¿qué hago con el aparato de internet cuando me vaya?» le responde el apartado «Devolver el router», y buscando por palabras no aparece.

## ¿Contesta bien?

ElevenLabs hace de cliente en [18 llamadas inventadas](evaluacion/escenarios.yaml): una avería, una pregunta que la documentación no contesta, alguien que intenta que el agente se salte sus instrucciones. Con la primera versión de las instrucciones superó 13 de 15. Las otras tres no llegaron a hacerse porque se acabó la cuota gratis.

Los dos fallos están guardados enteros:

- A un cliente que se iba a Estados Unidos [le dio los precios de otra zona](evaluacion/resultados/v1/conversaciones/E02_simulacion.md).
- [Abrió una incidencia](evaluacion/resultados/v1/conversaciones/E08_simulacion.md) sin leerle antes el resumen al cliente.

De ahí salió la [segunda versión de las instrucciones](agente/prompts/v2.md). Se probará en enero, cuando ElevenLabs renueve la cuota.

## Decisiones

**El código no se fía del modelo.** Uno de los modelos que probé abrió una incidencia con un correo inventado. Ahora hay un paso entre medias que comprueba que el contacto lo haya escrito el cliente. Si no, la conversación vuelve al modelo para que lo pida ([el recorrido, dibujado](docs/detalles.md#el-recorrido-del-chat)).

**Se busca por apartados, pero el chat lee la página entera.** Las 19 páginas están partidas en 103 apartados, y cada uno trata de una sola cosa. El precio del roaming está en uno y cómo activarlo, en otro. Hasta que no le pasé la página completa, el chat no sabía decir cuánto cuesta internet en Nueva York.

**No hay base de datos vectorial.** Comparar la pregunta con 103 apartados tarda milisegundos, así que el índice es un archivo JSON que se publica con el código. Con miles sí haría falta.

**No cuesta dinero.** Todo cabe en planes gratuitos. Cuando se acaba la cuota del día, el chat lo dice y vuelve a contestar al día siguiente.

## Probarlo en tu ordenador

```bash
git clone https://github.com/AngelorumCSE/agente-voz-soporte.git
cd agente-voz-soporte
python -m venv .venv && source .venv/bin/activate      # con Python 3.12 o posterior
pip install -r requirements.txt

pytest                                         # las pruebas, sin cuentas ni claves
python -m evaluacion.medir_busqueda palabras   # mide la búsqueda por palabras
```

El chat necesita una cuenta gratis de Cloudflare. Copia `.env.example` como `.env`, rellena las dos variables de Cloudflare y arráncalo:

```bash
uvicorn app:app --app-dir chat --env-file .env         # en http://localhost:8000
```

## Dónde está cada cosa

| Carpeta | Qué hay |
|---|---|
| [`chat/`](chat/) | El chat. Para entender el proyecto leyendo un solo archivo, [`asistente.py`](chat/asistente.py) |
| [`backend/`](backend/) | La API del agente de voz: buscar en la documentación y guardar incidencias |
| [`agente/`](agente/) | La configuración del agente de ElevenLabs y las versiones de sus instrucciones |
| [`docs_empresa/`](docs_empresa/) | La documentación de la empresa inventada |
| [`evaluacion/`](evaluacion/) | Las preguntas, las llamadas inventadas y los resultados |
| [`infra/`](infra/) | Lo que hay en AWS, escrito en una plantilla |
| [`tests/`](tests/) | Las pruebas automáticas, que se pasan en cada cambio |

En [docs/detalles.md](docs/detalles.md) está cómo se eligió el modelo, qué falla y qué límites tiene. Los pasos para montarlo desde cero, en [docs/despliegue.md](docs/despliegue.md).

## In English

A support assistant for a made-up Spanish telecom company. It answers from the company docs and files a ticket when the answer is not there. There are two versions: a [text chat](https://asistente-tervalia.vercel.app) (LangChain, LangGraph, FastAPI, Gemma 4 on Cloudflare) and a voice agent (ElevenLabs, with an API on AWS Lambda, Bedrock embeddings and DynamoDB). On 60 test questions, embedding search finds the right section 52 times and keyword search 30.

---

Tervalia, su documentación y los contactos de las pruebas son inventados. La voz está generada con [ElevenLabs](https://elevenlabs.io). Licencia [MIT](LICENSE).
