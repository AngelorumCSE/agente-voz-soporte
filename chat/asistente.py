"""El asistente del chat, hecho con LangChain.

Un agente es un modelo que puede llamar a funciones de Python, que son sus herramientas. Este tiene
dos: buscar en la documentación y abrir una incidencia. LangChain le pasa la pregunta al modelo,
ejecuta la herramienta que pida, le devuelve el resultado y repite hasta que contesta al cliente.

El modelo corre en Cloudflare Workers AI, que da una cantidad gratis cada día. Cuando se acaba,
Cloudflare responde con un error hasta el día siguiente. No cobra.
"""

import os
import secrets
from functools import cache
from pathlib import Path
from typing import Literal

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

CARPETA = Path(__file__).parent
INDICE = CARPETA / "indice.json"
MODELO = "@cf/google/gemma-4-26b-a4b-it"
MODELO_EMBEDDINGS = "@cf/baai/bge-m3"  # entiende español y muchos otros idiomas

# --- La conexión con Cloudflare ---


def conexion() -> dict:
    """La dirección y la clave. Cloudflare imita la API de OpenAI, y por eso se usan las clases de
    LangChain para OpenAI."""
    cuenta = os.environ["CLOUDFLARE_CUENTA"]
    return {
        "base_url": f"https://api.cloudflare.com/client/v4/accounts/{cuenta}/ai/v1",
        "api_key": os.environ["CLOUDFLARE_CLAVE"],
    }


class ModeloDeCloudflare(ChatOpenAI):
    """ChatOpenAI con un arreglo. Cuando el modelo solo pide una herramienta, su mensaje no lleva
    texto y LangChain lo manda como None. Varios modelos de Cloudflare exigen un texto, aunque esté
    vacío."""

    def _get_request_payload(self, *args, **kwargs) -> dict:
        peticion = super()._get_request_payload(*args, **kwargs)
        for mensaje in peticion["messages"]:
            mensaje["content"] = mensaje["content"] or ""
        return peticion


def crear_modelo() -> ModeloDeCloudflare:
    return ModeloDeCloudflare(
        model=MODELO,
        temperature=0,  # a la misma pregunta, casi siempre la misma respuesta
        max_tokens=600,
        timeout=40,
        max_retries=1,
        # Sin el razonamiento previo tarda la mitad, y para esto no hace falta
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        **conexion(),
    )


def crear_embeddings() -> OpenAIEmbeddings:
    """Convierte textos en listas de números. Dos textos que dicen lo mismo dan listas parecidas."""
    # Con check_embedding_ctx_length=False se manda el texto tal cual. Si no, LangChain manda los
    # números con los que OpenAI representa cada palabra, y Cloudflare no los entiende
    return OpenAIEmbeddings(model=MODELO_EMBEDDINGS, check_embedding_ctx_length=False, **conexion())


# --- La documentación ---


@cache
def cargar_documentacion() -> InMemoryVectorStore:
    """Los apartados de la documentación con sus embeddings, que calculó indexar.py. Se lee una
    vez y se queda en memoria."""
    return InMemoryVectorStore.load(str(INDICE), crear_embeddings())


def leer_pagina(archivo: str) -> str:
    """Una página entera, juntando sus apartados."""
    return "".join(
        apartado["text"] + "\n\n"
        for apartado in cargar_documentacion().store.values()
        if apartado["metadata"]["archivo"] == archivo
    )


# --- Las herramientas ---
#
# El texto que va debajo del nombre de cada una lo lee el modelo: así sabe para qué sirve y cuándo
# usarla. Devuelven dos cosas. La primera es para el modelo y la segunda, para enseñarla en la web


@tool(response_format="content_and_artifact")
def buscar_documentacion(pregunta: str) -> tuple[str, list[str]]:
    """Busca en la documentación de Tervalia los apartados que responden a una duda del cliente.
    Úsala siempre antes de contestar sobre tarifas, facturas, averías, roaming, permanencia o
    cualquier otro servicio. La pregunta tiene que ir completa y en español, por ejemplo: «¿Cuánto
    cuestan los datos en roaming en Estados Unidos?»."""
    encontrados = cargar_documentacion().similarity_search(pregunta, k=3)
    # Se busca por apartados, que es más preciso, pero al modelo se le da la página entera. El
    # precio del roaming está en un apartado y cómo activarlo, en otro
    archivos = dict.fromkeys(apartado.metadata["archivo"] for apartado in encontrados)
    paginas = "---\n".join(leer_pagina(archivo) for archivo in archivos)
    return paginas, [apartado.metadata["titulo"] for apartado in encontrados]


@tool(response_format="content_and_artifact")
def abrir_incidencia(
    resumen: str,
    categoria: Literal["averia", "factura", "contrato", "consulta", "reclamacion", "otro"],
    contacto: str,
    runtime: ToolRuntime,  # lo pone LangChain, no el modelo. Trae la conversación
) -> tuple[str, str | None]:
    """Abre una incidencia para que la revise el equipo de soporte. Úsala solo si la documentación
    no resuelve el problema y el cliente ya ha dado un correo o un teléfono y ha dicho que el
    resumen es correcto."""
    # Esto no se le deja al modelo, porque alguno se inventaba el contacto. Lo tiene que haber
    # escrito el cliente, y no en su último mensaje, que es el «sí» al resumen
    del_cliente = [m.text for m in runtime.state["messages"] if m.type == "human"]
    if len(contacto) < 6 or sin_espacios(contacto) not in sin_espacios(" ".join(del_cliente[:-1])):
        return (
            "No se ha abierto. Primero pide un correo o un teléfono al cliente. Cuando lo dé, "
            "escríbele el resumen, pregunta si es correcto y espera a que conteste.",
            None,
        )
    # En esta demo no se guarda nada. Las del agente de voz sí se guardan, en DynamoDB
    numero = f"INC-{secrets.randbelow(900_000) + 100_000}"
    return f"Incidencia abierta con el número {numero}.", numero


def sin_espacios(texto: str) -> str:
    """«600 12 34 56» -> «600123456», para comparar teléfonos escritos de distinta forma."""
    return "".join(texto.split()).lower()


# --- El agente ---


def crear_asistente(modelo):
    """Une el modelo, las herramientas y las instrucciones de prompt.md."""
    instrucciones = (CARPETA / "prompt.md").read_text(encoding="utf-8")
    herramientas = [buscar_documentacion, abrir_incidencia]
    return create_agent(modelo, herramientas, system_prompt=instrucciones)
