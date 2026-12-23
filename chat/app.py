"""La web del chat: recibe la conversación, se la pasa al asistente y devuelve su respuesta.

    GET  /        la página (carpeta pagina/)
    GET  /salud   para saber si está en marcha
    POST /chat    la conversación hasta ahora; responde con el siguiente mensaje

El servidor no guarda nada. El navegador manda la conversación entera cada vez, y al cerrar la
página se pierde.
"""

import re
from functools import cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException
from langchain_core.messages import ToolMessage
from langgraph.errors import GraphRecursionError
from openai import OpenAIError, RateLimitError
from pydantic import BaseModel, Field

from asistente import cargar_documentacion, crear_asistente, crear_modelo


class Mensaje(BaseModel):
    role: Literal["user", "assistant"]  # quién lo escribe: el cliente o el asistente
    content: Annotated[str, Field(min_length=1, max_length=2000)]


class Conversacion(BaseModel):
    # Con un máximo de mensajes, nadie puede gastar toda la cuota del día en una petición
    mensajes: Annotated[list[Mensaje], Field(min_length=1, max_length=30)]


class Respuesta(BaseModel):
    texto: str
    fuentes: list[str]  # los apartados de la documentación que ha leído para contestar
    incidencia: str | None  # el número, si ha abierto una


@cache
def preparar_asistente():
    """Se crea en la primera petición y se reutiliza en las demás."""
    return crear_asistente(crear_modelo(), cargar_documentacion())


def limpiar(texto: str) -> str:
    """Quita lo que no es para el cliente: los asteriscos de las negritas, porque la página enseña
    texto normal, y unas marcas como «<|channel>thought» que a veces se le escapan al modelo."""
    return re.sub(r"<\|?channel\|?>(thought)?|\*\*", "", texto).strip()


app = FastAPI(title="Chat de soporte de Tervalia", version="1.0.0")


@app.get("/salud")
def salud() -> dict:
    return {"estado": "ok"}


@app.post("/chat")
def chat(conversacion: Conversacion, asistente: Annotated[object, Depends(preparar_asistente)]) -> Respuesta:
    """Contesta al último mensaje del cliente."""
    enviados = [mensaje.model_dump() for mensaje in conversacion.mensajes]
    try:
        # recursion_limit corta al agente si se queda dando vueltas entre herramientas
        resultado = asistente.invoke({"messages": enviados}, {"recursion_limit": 12})
    except RateLimitError as error:
        raise HTTPException(429, "Se ha acabado la cuota gratuita de hoy. Vuelve mañana.") from error
    except (OpenAIError, GraphRecursionError) as error:
        raise HTTPException(503, "El asistente no responde ahora mismo. Prueba otra vez.") from error

    # LangChain devuelve la conversación entera. Lo nuevo es lo que va detrás de lo que se envió
    nuevos = resultado["messages"][len(enviados) :]
    fuentes: list[str] = []
    incidencia = None
    for mensaje in nuevos:
        if isinstance(mensaje, ToolMessage) and mensaje.name == "buscar_documentacion":
            fuentes += [titulo for titulo in mensaje.artifact or [] if titulo not in fuentes]
        if isinstance(mensaje, ToolMessage) and mensaje.name == "abrir_incidencia":
            incidencia = mensaje.artifact or incidencia
    texto = limpiar(nuevos[-1].text)
    if not texto:  # el modelo ha terminado sin decir nada
        raise HTTPException(503, "El asistente no responde ahora mismo. Prueba otra vez.")
    return Respuesta(texto=texto, fuentes=fuentes, incidencia=incidencia)


app.frontend("/", directory=Path(__file__).parent / "pagina")
