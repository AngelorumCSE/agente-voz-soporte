# Asistente de soporte por voz y por chat

[![Pruebas](https://github.com/AngelorumCSE/agente-voz-soporte/actions/workflows/tests.yml/badge.svg)](https://github.com/AngelorumCSE/agente-voz-soporte/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?logo=langchain&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![AWS Lambda](https://img.shields.io/badge/AWS_Lambda-FF9900?logo=awslambda&logoColor=white)
![Amazon Bedrock](https://img.shields.io/badge/Amazon_Bedrock-01A88D?logo=amazonwebservices&logoColor=white)
![DynamoDB](https://img.shields.io/badge/DynamoDB-4053D6?logo=amazondynamodb&logoColor=white)
![ElevenLabs](https://img.shields.io/badge/ElevenLabs-000000?logo=elevenlabs&logoColor=white)

Atiende a los clientes de Tervalia, una operadora de fibra y móvil que me he inventado. Contesta con la documentación de la empresa y, si no encuentra la respuesta, abre una incidencia para que la mire una persona.

Hay dos versiones: un chat, que puedes probar ahora mismo, y un agente de voz con el que se habla como en una llamada.

### [Probar el chat](https://asistente-tervalia.vercel.app)

<a href="https://asistente-tervalia.vercel.app"><img src="docs/chat.png" width="560" alt="El chat explica cómo tener internet en Nueva York y cuánto cuesta. Debajo enseña los tres apartados de la documentación que ha leído"></a>

## Cómo funciona

```mermaid
flowchart LR
  C["Cliente"] -- pregunta --> M["Modelo de lenguaje"]
  M -- "1. busca" --> D["Documentación<br/>de la empresa"]
  D -- "2. lo que más se parece" --> M
  M -- "3. contesta" --> C
  M -. "si la respuesta<br/>no está" .-> I["Incidencia"]
```

1. El cliente pregunta cuánto cuesta la fibra de seiscientos megas.
2. El modelo no contesta de memoria. Usa una herramienta que busca en la documentación y le devuelve lo que más se parece a la pregunta.
3. Contesta solo con lo que pone ahí. Si no le sirve, pide un correo o un teléfono, le resume al cliente lo que va a apuntar y abre una incidencia.

Buscar primero y contestar después se llama RAG. Que el modelo use herramientas se llama *tool calling*. Las dos versiones hacen lo mismo con piezas distintas:

| | Chat | Voz |
|---|---|---|
| Quién lleva la conversación | LangChain | ElevenLabs, que además pasa la voz a texto y el texto a voz |
| Modelo | Gemma 4, en Cloudflare Workers AI | Gemini 3.5 Flash-Lite |
| Dónde están las herramientas | en el propio programa | en una API en AWS Lambda |
| Con qué busca | embeddings de BGE-M3 | embeddings de Titan, en Amazon Bedrock |
| Dónde guarda las incidencias | en ningún sitio, son de prueba | en DynamoDB |
| Código | [`chat/`](chat/) | [`backend/`](backend/) y [`agente/`](agente/) |

El agente de voz no está abierto a todo el mundo porque gasta los minutos de mi cuenta. Así queda [una de sus conversaciones](docs/conversacion.png).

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

**El código no se fía del modelo.** Uno de los modelos que probé abrió una incidencia con un correo inventado. Ahora el programa comprueba que el contacto lo haya escrito el cliente, y si no, no la abre.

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

A support assistant for a made-up Spanish telecom company. It answers from the company docs and files a ticket when the answer is not there. There are two versions: a [text chat](https://asistente-tervalia.vercel.app) (LangChain, FastAPI, Gemma 4 on Cloudflare) and a voice agent (ElevenLabs, with an API on AWS Lambda, Bedrock embeddings and DynamoDB). On 60 test questions, embedding search finds the right section 52 times and keyword search 30.

---

Tervalia, su documentación y los contactos de las pruebas son inventados. La voz está generada con [ElevenLabs](https://elevenlabs.io). Licencia [MIT](LICENSE).
