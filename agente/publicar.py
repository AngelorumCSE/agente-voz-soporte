"""Publica el agente en ElevenLabs con una versión de sus instrucciones.

    python -m agente.publicar v1

La configuración está en esta carpeta, en los archivos que usa la CLI de ElevenLabs:

- agent_configs/   el agente: la voz, el modelo y los límites
- tool_configs/    las dos herramientas: a qué dirección llaman y qué datos mandan
- test_configs/    las pruebas
- prompts/         las instrucciones, una versión por archivo
"""

import subprocess
import sys

from evaluacion.comun import (
    AGENTE,
    escribir_json,
    ids_herramientas,
    leer_json,
    leer_prompt,
    variable,
)


def subir(que: str) -> None:
    """Sube las herramientas («tools») o el agente («agents») con la CLI de ElevenLabs."""
    subprocess.run(["elevenlabs", que, "push"], cwd=AGENTE, check=True)


def main() -> None:
    version = sys.argv[1]
    variable("ELEVENLABS_API_KEY")  # la CLI la lee del entorno, y así queda cargada del .env

    # Primero las herramientas, porque el agente necesita los identificadores que les da ElevenLabs
    subir("tools")
    ruta = AGENTE / "agent_configs" / "asistente_tervalia.json"
    configuracion = leer_json(ruta)
    prompt = configuracion["conversation_config"]["agent"]["prompt"]
    prompt["prompt"] = leer_prompt(version)
    prompt["tool_ids"] = list(ids_herramientas().values())
    configuracion["tags"] = ["tervalia", f"prompt-{version}"]
    escribir_json(ruta, configuracion)
    subir("agents")


if __name__ == "__main__":
    main()
