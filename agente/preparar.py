"""Prepara la configuración del agente y la sube a ElevenLabs con su CLI.

    python -m agente.preparar --prompt v1              # copia el prompt en la configuración
    python -m agente.preparar --prompt v1 --conectar   # y además pone la URL de la API y el secreto
    python -m agente.preparar --prompt v1 --publicar   # todo lo anterior y sube herramientas y agente

--conectar y --publicar necesitan URL_API, CABECERA_SECRETA y ELEVENLABS_API_KEY, en el entorno o
en el archivo .env. La cabecera secreta se guarda como secreto de ElevenLabs: en la configuración
de las herramientas, que sí va al repositorio, solo queda su identificador y nunca el valor.
"""

from __future__ import annotations

import argparse
import subprocess
from typing import Any
from urllib.parse import urlsplit

from evaluacion.comun import (
    CARPETA_AGENTE,
    RAIZ,
    FaltaAlgo,
    cargar_env,
    escribir_json,
    herramientas,
    ids_herramientas,
    leer_json,
    ruta_config_agente,
    texto_prompt,
    variable,
)
from evaluacion.elevenlabs import ClienteElevenLabs

NOMBRE_SECRETO = "tervalia_cabecera_api"  # con este nombre aparece en el panel de ElevenLabs
CABECERA = "X-Clave-Agente"
SANGRIA_CLI = 4  # la misma que usa la CLI de ElevenLabs, para que sus cambios no ensucien los diff


def poner_prompt(config_agente: dict[str, Any], version: str) -> None:
    """Copia el texto de agente/prompts/<versión>.md y marca la versión en las etiquetas del agente."""
    config_agente["conversation_config"]["agent"]["prompt"]["prompt"] = texto_prompt(version)
    otras = [etiqueta for etiqueta in config_agente.get("tags", []) if not etiqueta.startswith("prompt-")]
    config_agente["tags"] = [*otras, f"prompt-{version}"]


def poner_conexion(config_herramienta: dict[str, Any], url_api: str, id_secreto: str) -> None:
    """Apunta la herramienta a la API desplegada y le pone la cabecera como secreto."""
    esquema = config_herramienta["api_schema"]
    ruta = urlsplit(esquema["url"]).path  # /buscar o /incidencias, se conserva
    esquema["url"] = url_api.rstrip("/") + ruta
    esquema["request_headers"] = {CABECERA: {"secret_id": id_secreto}}


def poner_herramientas(config_agente: dict[str, Any], ids: dict[str, str]) -> list[str]:
    """Pone en el agente los id de las herramientas ya subidas. Devuelve las que aún no tienen id."""
    nombres = [leer_json(ruta)["name"] for ruta, _ in herramientas()]
    config_agente["conversation_config"]["agent"]["prompt"]["tool_ids"] = [
        ids[n] for n in nombres if n in ids
    ]
    return [n for n in nombres if n not in ids]


def asegurar_secreto(cliente: ClienteElevenLabs, valor: str) -> str:
    """El id del secreto de la cabecera. Si aún no existe en ElevenLabs, lo crea."""
    for secreto in cliente.secretos():
        if secreto.get("name") == NOMBRE_SECRETO:
            return secreto["secret_id"]
    return cliente.crear_secreto(NOMBRE_SECRETO, valor)


def ejecutar_cli(*argumentos: str) -> None:
    """Lanza la CLI de ElevenLabs dentro de agente/, que es donde están agents.json y tools.json."""
    orden = ["elevenlabs", *argumentos]
    print("$", " ".join(orden))
    try:
        subprocess.run(orden, cwd=CARPETA_AGENTE, check=True)
    except FileNotFoundError:
        raise FaltaAlgo(
            "No encuentro la CLI de ElevenLabs. Instálala con: npm install -g @elevenlabs/cli"
        ) from None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepara y sube la configuración del agente")
    parser.add_argument("--prompt", default="v1", help="versión del prompt (un archivo de agente/prompts)")
    parser.add_argument("--conectar", action="store_true", help="pone la URL de la API y el secreto")
    parser.add_argument("--publicar", action="store_true", help="conecta y sube herramientas y agente")
    args = parser.parse_args(argv)
    cargar_env(RAIZ / ".env")

    # 1. El prompt de la versión pedida.
    ruta_agente = ruta_config_agente()
    config_agente = leer_json(ruta_agente)
    poner_prompt(config_agente, args.prompt)
    print(f"Prompt {args.prompt} copiado en {ruta_agente.relative_to(RAIZ)}")

    # 2. La conexión de las herramientas con la API: la URL y el secreto de la cabecera.
    if args.conectar or args.publicar:
        url_api = variable("URL_API")
        clave = variable("CABECERA_SECRETA")
        if len(clave) < 32:  # el mismo mínimo que pide la plantilla de AWS
            raise FaltaAlgo("CABECERA_SECRETA tiene que tener al menos 32 caracteres")
        id_secreto = asegurar_secreto(ClienteElevenLabs(variable("ELEVENLABS_API_KEY")), clave)
        for ruta, _ in herramientas():
            config = leer_json(ruta)
            poner_conexion(config, url_api, id_secreto)
            escribir_json(ruta, config, SANGRIA_CLI)
        print(f"Herramientas conectadas a {url_api.rstrip('/')} con el secreto {NOMBRE_SECRETO}")

    # 3. Subir las herramientas. La CLI escribe en tools.json el id que les da ElevenLabs.
    if args.publicar:
        ejecutar_cli("tools", "push")

    # 4. El agente necesita esos id para poder usar las herramientas.
    faltan = poner_herramientas(config_agente, ids_herramientas())
    escribir_json(ruta_agente, config_agente, SANGRIA_CLI)

    # 5. Subir el agente.
    if args.publicar:
        if faltan:
            raise FaltaAlgo(f"Estas herramientas no tienen id después de subirlas: {', '.join(faltan)}")
        ejecutar_cli("agents", "push")
        print(f"Listo. El agente está en ElevenLabs con el prompt {args.prompt}")
    elif faltan:
        print("Las herramientas aún no están en ElevenLabs. Cuando quieras subirlo todo:")
        print(f"    python -m agente.preparar --prompt {args.prompt} --publicar")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
