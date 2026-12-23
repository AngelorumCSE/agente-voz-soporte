"""El asistente del chat, hecho con LangChain.

Un agente es un modelo que puede llamar a funciones de Python, que son sus herramientas. Este
tiene dos: buscar en la documentación y abrir una incidencia. LangChain lleva la conversación
entre el modelo y las herramientas. Le pasa la pregunta al modelo, ejecuta la herramienta que
pida, le devuelve el resultado y repite hasta que el modelo contesta al cliente.

El modelo corre en Cloudflare Workers AI, que da una cantidad gratis cada día. Cuando se acaba,
Cloudflare responde con un error hasta el día siguiente: no cobra.
"""

import os
import secrets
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


def conexion() -> dict:
    """La dirección y la clave de Cloudflare. Habla el mismo idioma que la API de OpenAI, y por
    eso se usa con las clases de LangChain para OpenAI."""
    cuenta = os.environ["CLOUDFLARE_CUENTA"]
    return {
        "base_url": f"https://api.cloudflare.com/client/v4/accounts/{cuenta}/ai/v1",
        "api_key": os.environ["CLOUDFLARE_CLAVE"],
    }


def crear_embeddings() -> OpenAIEmbeddings:
    """Convierte textos en listas de números. Dos textos que dicen lo mismo dan listas parecidas."""
    # Con check_embedding_ctx_length=False se manda el texto. Si no, LangChain manda los números
    # con los que OpenAI representa cada palabra, y Cloudflare no los entiende.
    return OpenAIEmbeddings(model=MODELO_EMBEDDINGS, check_embedding_ctx_length=False, **conexion())


class ModeloDeCloudflare(ChatOpenAI):
    """ChatOpenAI con un arreglo. Cuando el modelo solo pide una herramienta, su mensaje no lleva
    texto y LangChain lo manda como None. Varios modelos de Cloudflare exigen un texto, aunque
    esté vacío."""

    def _get_request_payload(self, *args, **kwargs) -> dict:
        peticion = super()._get_request_payload(*args, **kwargs)
        for mensaje in peticion["messages"]:
            mensaje["content"] = mensaje["content"] or ""
        return peticion


def crear_modelo(nombre: str = MODELO) -> ModeloDeCloudflare:
    return ModeloDeCloudflare(
        model=nombre,
        temperature=0,  # que conteste casi igual siempre, que es lo que se quiere en un soporte
        max_tokens=600,
        timeout=40,
        max_retries=1,
        # Sin el razonamiento previo tarda la mitad, y para esto no hace falta
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        **conexion(),
    )


def cargar_documentacion() -> InMemoryVectorStore:
    """La documentación ya troceada y con sus embeddings, que calculó indexar.py."""
    return InMemoryVectorStore.load(str(INDICE), crear_embeddings())


def sin_espacios(texto: str) -> str:
    """'600 12 34 56' -> '600123456', para comparar teléfonos escritos de distinta forma."""
    return "".join(texto.split()).lower()


def crear_asistente(modelo, documentacion: InMemoryVectorStore):
    """Une el modelo, las dos herramientas y las instrucciones de prompt.md.

    LangChain le cuenta al modelo qué hace cada herramienta con el texto que hay debajo de su
    nombre, y qué datos necesita con los tipos de sus parámetros.
    """
    # El texto completo de cada página, juntando sus apartados
    paginas: dict[str, str] = {}
    for apartado in documentacion.store.values():
        archivo = apartado["metadata"]["archivo"]
        paginas[archivo] = paginas.get(archivo, "") + apartado["text"] + "\n\n"

    @tool(response_format="content_and_artifact")
    def buscar_documentacion(pregunta: str) -> tuple[str, list[str]]:
        """Busca en la documentación de Tervalia los apartados que responden a una duda del
        cliente. Úsala siempre antes de contestar sobre tarifas, facturas, averías, roaming,
        permanencia o cualquier otro servicio. La pregunta tiene que ir completa y en español, por
        ejemplo: «¿Cuánto cuestan los datos en roaming en Estados Unidos?»."""
        encontrados = documentacion.similarity_search(pregunta, k=3)
        # Se busca por apartados, que es más preciso, pero al modelo se le da la página entera. El
        # precio del roaming está en un apartado y cómo activarlo, en otro
        archivos = dict.fromkeys(documento.metadata["archivo"] for documento in encontrados)
        texto = "---\n".join(paginas[archivo] for archivo in archivos)
        # Los títulos van aparte. No los lee el modelo: son para enseñarlos en la web
        return texto, [documento.metadata["titulo"] for documento in encontrados]

    @tool(response_format="content_and_artifact")
    def abrir_incidencia(
        resumen: str,
        categoria: Literal["averia", "factura", "contrato", "consulta", "reclamacion", "otro"],
        contacto: str,
        runtime: ToolRuntime,  # lo pone LangChain, no el modelo: trae la conversación
    ) -> tuple[str, str | None]:
        """Abre una incidencia para que la revise el equipo de soporte. Úsala solo si la
        documentación no resuelve el problema y el cliente ya ha dado un correo o un teléfono y ha
        dicho que el resumen es correcto."""
        # Esto no se le deja al modelo, porque alguno se inventaba el contacto. Tiene que haberlo
        # escrito el cliente, y no en el último mensaje, que es el «sí» al resumen
        del_cliente = [mensaje.text for mensaje in runtime.state["messages"] if mensaje.type == "human"]
        anteriores = sin_espacios(" ".join(del_cliente[:-1]))
        if len(contacto) < 6 or sin_espacios(contacto) not in anteriores:
            return (
                "No se ha abierto. Primero pide un correo o un teléfono al cliente. Cuando lo dé, "
                "escríbele el resumen, pregunta si es correcto y espera a que conteste.",
                None,
            )
        # En esta demo no se guarda nada. Las del agente de voz sí se guardan, en DynamoDB
        numero = f"INC-{secrets.randbelow(900_000) + 100_000}"
        return f"Incidencia abierta con el número {numero}.", numero

    instrucciones = (CARPETA / "prompt.md").read_text(encoding="utf-8")
    return create_agent(modelo, [buscar_documentacion, abrir_incidencia], system_prompt=instrucciones)
