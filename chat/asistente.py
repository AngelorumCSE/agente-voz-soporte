"""El asistente del chat, hecho con LangChain y LangGraph.

Un agente es un modelo que puede llamar a funciones de Python, que son sus herramientas. Este tiene
dos: buscar en la documentación y abrir una incidencia.

LangChain pone las piezas: la conexión con el modelo, las herramientas y la búsqueda. LangGraph
lleva el recorrido. Le pasa la conversación al modelo, ejecuta la herramienta que pida, le devuelve
el resultado y repite hasta que contesta al cliente. El recorrido está al final del archivo.

El modelo corre en Cloudflare Workers AI, que da una cantidad gratis cada día. Cuando se acaba,
Cloudflare responde con un error hasta el día siguiente. No cobra.
"""

import os
import secrets
from functools import cache
from pathlib import Path
from typing import Literal

from langchain_core.messages import SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command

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
) -> tuple[str, str]:
    """Abre una incidencia para que la revise el equipo de soporte. Úsala solo si la documentación
    no resuelve el problema y el cliente ya ha dado un correo o un teléfono y ha dicho que el
    resumen es correcto."""
    # En esta demo no se guarda nada. Las del agente de voz sí se guardan, en DynamoDB
    numero = f"INC-{secrets.randbelow(900_000) + 100_000}"
    return f"Incidencia abierta con el número {numero}.", numero


# --- El recorrido ---
#
# Son tres pasos. Cada uno recibe la conversación y le añade mensajes:
#
#   modelo        contesta al cliente o pide una herramienta
#   revisar       comprueba el contacto antes de abrir una incidencia
#   herramientas  ejecuta lo que ha pedido el modelo, que vuelve a tener la palabra


def siguiente_paso(estado: MessagesState) -> Literal["revisar", "herramientas", "__end__"]:
    """Adónde se va después del modelo."""
    pedidas = [llamada["name"] for llamada in estado["messages"][-1].tool_calls]
    if "abrir_incidencia" in pedidas:
        return "revisar"
    if pedidas:
        return "herramientas"
    return END  # no pide nada, así que ha contestado al cliente


def revisar(estado: MessagesState) -> Command[Literal["modelo", "herramientas"]]:
    """Deja abrir la incidencia solo si el contacto lo ha escrito el cliente. Esto no se le deja al
    modelo, porque alguno se lo inventaba."""
    *conversacion, peticion = estado["messages"]
    del_cliente = [mensaje.text for mensaje in conversacion if mensaje.type == "human"]
    # El último mensaje no cuenta, porque es el «sí» al resumen. Si el contacto está ahí, el cliente
    # lo acaba de dar y todavía no ha visto qué se va a apuntar
    escrito = sin_espacios(" ".join(del_cliente[:-1]))
    contactos = [
        sin_espacios(llamada["args"].get("contacto", ""))
        for llamada in peticion.tool_calls
        if llamada["name"] == "abrir_incidencia"
    ]
    if all(len(contacto) >= 6 and contacto in escrito for contacto in contactos):
        return Command(goto="herramientas")

    aviso = (
        "No se ha abierto. Primero pide un correo o un teléfono al cliente. Cuando lo dé, "
        "escríbele el resumen, pregunta si es correcto y espera a que conteste."
    )
    # Cada herramienta que pide el modelo tiene que recibir una respuesta
    avisos = [
        ToolMessage(aviso, name=llamada["name"], tool_call_id=llamada["id"])
        for llamada in peticion.tool_calls
    ]
    return Command(goto="modelo", update={"messages": avisos})


def sin_espacios(texto: str) -> str:
    """«600 12 34 56» -> «600123456», para comparar teléfonos escritos de distinta forma."""
    return "".join(texto.split()).lower()


def crear_asistente(modelo):
    """Une los pasos y dice cuál va detrás de cuál."""
    instrucciones = SystemMessage((CARPETA / "prompt.md").read_text(encoding="utf-8"))
    herramientas = [buscar_documentacion, abrir_incidencia]
    modelo = modelo.bind_tools(herramientas)

    def preguntar_al_modelo(estado: MessagesState) -> dict:
        return {"messages": [modelo.invoke([instrucciones, *estado["messages"]])]}

    recorrido = StateGraph(MessagesState)
    recorrido.add_node("modelo", preguntar_al_modelo)
    recorrido.add_node("revisar", revisar)  # él mismo decide si se sigue o se vuelve al modelo
    recorrido.add_node("herramientas", ToolNode(herramientas))

    recorrido.add_edge(START, "modelo")
    recorrido.add_conditional_edges("modelo", siguiente_paso)
    recorrido.add_edge("herramientas", "modelo")
    return recorrido.compile()
