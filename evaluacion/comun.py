"""Carpetas y funciones pequeñas que comparten los programas de agente/ y evaluacion/."""

import json
import os
import sys
from pathlib import Path

import requests
import yaml
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[1]
AGENTE = RAIZ / "agente"
EVALUACION = RAIZ / "evaluacion"
RESULTADOS = EVALUACION / "resultados"

# El código de la API (el paquete «soporte») está en backend/, y Python no busca ahí por su cuenta
sys.path.insert(0, str(RAIZ / "backend"))


def leer_json(ruta: Path):
    return json.loads(ruta.read_text(encoding="utf-8"))


def escribir_json(ruta: Path, datos) -> None:
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")


def variable(nombre: str) -> str:
    """El valor de una variable del archivo .env. Si falta, el programa se para y lo dice."""
    load_dotenv(RAIZ / ".env")
    if not os.environ.get(nombre):
        raise SystemExit(f"Falta {nombre} en el archivo .env (mira .env.example)")
    return os.environ[nombre]


def leer_escenarios() -> list[dict]:
    """Las 18 llamadas inventadas de escenarios.yaml."""
    return yaml.safe_load((EVALUACION / "escenarios.yaml").read_text(encoding="utf-8"))


def leer_prompt(version: str) -> str:
    """Las instrucciones del agente en una versión, «v1» o «v2»."""
    return (AGENTE / "prompts" / f"{version}.md").read_text(encoding="utf-8").strip()


def ids_herramientas() -> dict[str, str]:
    """El identificador que le dio ElevenLabs a cada herramienta al subirla."""
    herramientas = leer_json(AGENTE / "tools.json")["tools"]
    return {Path(herramienta["config"]).stem: herramienta["id"] for herramienta in herramientas}


def pedir_a_elevenlabs(metodo: str, ruta: str, datos=None) -> dict:
    """Una petición a la API de ElevenLabs, por ejemplo («GET», «/agents»)."""
    respuesta = requests.request(
        metodo,
        "https://api.elevenlabs.io/v1/convai" + ruta,
        json=datos,
        headers={"xi-api-key": variable("ELEVENLABS_API_KEY")},
        timeout=60,
    )
    if not respuesta.ok:
        raise SystemExit(f"ElevenLabs responde {respuesta.status_code}: {respuesta.text[:500]}")
    return respuesta.json()
