"""Rutas y utilidades que comparten los guiones de agente/ y evaluacion/."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_AGENTE = RAIZ / "agente"
CARPETA_EVALUACION = RAIZ / "evaluacion"
CARPETA_RESULTADOS = CARPETA_EVALUACION / "resultados"  # una subcarpeta por versión del prompt
# Los estados de una prueba que llegó a evaluar al agente. Los demás dicen por qué no llegó.
EVALUADAS = ("passed", "failed")

# Los guiones reutilizan el código de la API (el troceado, la búsqueda, la lectura del .env), que
# está en backend/. Se añade esa carpeta a la ruta de Python para poder importarlo.
if str(RAIZ / "backend") not in sys.path:
    sys.path.insert(0, str(RAIZ / "backend"))

from soporte.entorno import cargar_env  # noqa: E402

__all__ = ["cargar_env"]  # se reexporta: los guiones lo importan desde aquí


class FaltaAlgo(SystemExit):
    """Para el guion con un mensaje que dice qué falta, sin la traza de Python."""

    def __init__(self, mensaje: str) -> None:
        super().__init__(f"\n{mensaje}\n")


def leer_json(ruta: Path) -> Any:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def escribir_json(ruta: Path, datos: Any, sangria: int = 2) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=sangria) + "\n", encoding="utf-8")


def variable(nombre: str) -> str:
    """El valor de una variable de entorno (o del .env ya cargado). Si falta, para el guion."""
    valor = os.environ.get(nombre, "").strip()
    if not valor:
        raise FaltaAlgo(f"Falta {nombre}. Ponla en el archivo .env (mira .env.example).")
    return valor


def porcentaje(valor: float) -> str:
    """Con un espacio antes del signo, como se escribe en español: «90 %»."""
    return f"{round(valor * 100)} %"


def cargar_escenarios() -> list[dict[str, Any]]:
    texto = (CARPETA_EVALUACION / "escenarios.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(texto)["escenarios"]


def texto_prompt(version: str) -> str:
    """El texto de agente/prompts/<versión>.md."""
    ruta = CARPETA_AGENTE / "prompts" / f"{version}.md"
    if not ruta.exists():
        raise FaltaAlgo(f"No existe {ruta.relative_to(RAIZ)}")
    return ruta.read_text(encoding="utf-8").strip()


# agents.json, tools.json y tests.json son los registros de la CLI de ElevenLabs: cada entrada dice
# dónde está la configuración y, una vez subida, su id en ElevenLabs.


def ruta_config_agente() -> Path:
    return CARPETA_AGENTE / leer_json(CARPETA_AGENTE / "agents.json")["agents"][0]["config"]


def id_agente() -> str:
    entrada = leer_json(CARPETA_AGENTE / "agents.json")["agents"][0]
    if not entrada.get("id"):
        raise FaltaAlgo(
            "El agente aún no está en ElevenLabs. Súbelo con: python -m agente.preparar --publicar"
        )
    return entrada["id"]


def herramientas() -> list[tuple[Path, str | None]]:
    """Las herramientas de tools.json: la ruta de su configuración y su id (None si no se ha subido)."""
    registro = leer_json(CARPETA_AGENTE / "tools.json")["tools"]
    return [(CARPETA_AGENTE / entrada["config"], entrada.get("id")) for entrada in registro]


def ids_herramientas() -> dict[str, str]:
    """El id de cada herramienta ya subida a ElevenLabs, por su nombre."""
    return {leer_json(ruta)["name"]: id_ for ruta, id_ in herramientas() if id_}


def transcripcion(mensajes: list[dict[str, Any]]) -> str:
    """Pasa los mensajes de una conversación de ElevenLabs a un texto que se lee de corrido.

    Incluye las llamadas a las herramientas y lo que devolvieron, enteros: el juez necesita ver
    los fragmentos de la documentación para saber si el agente se inventa algo.
    """
    lineas = []
    for mensaje in mensajes:
        quien = "Cliente" if mensaje.get("role") == "user" else "Agente"
        for llamada in mensaje.get("tool_calls") or []:
            lineas.append(f"[{quien} llama a {llamada.get('tool_name')} con {llamada.get('params_as_json')}]")
        for resultado in mensaje.get("tool_results") or []:
            error = " (error)" if resultado.get("is_error") else ""
            lineas.append(
                f"[Respuesta de {resultado.get('tool_name')}{error}: {resultado.get('result_value')}]"
            )
        if mensaje.get("message"):
            lineas.append(f"{quien}: {mensaje['message']}")
    return "\n".join(lineas)
