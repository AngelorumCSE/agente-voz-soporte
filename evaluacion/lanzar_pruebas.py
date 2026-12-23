"""Lanza las pruebas en ElevenLabs con una versión del prompt y guarda lo que pasa en cada una.

    python -m evaluacion.lanzar_pruebas v2                                 # todas
    python -m evaluacion.lanzar_pruebas v2 E02_simulacion E08_simulacion   # solo estas

El prompt de esa versión sustituye al del agente mientras duran las pruebas. Así se prueba la v2
sin tocar el agente publicado, que sigue con la suya.

En evaluacion/resultados/<versión>/ deja pruebas.json, con el resultado de cada prueba, y la carpeta
conversaciones/, con lo que se dijo. Los resultados de las pruebas que no se lanzan esta vez se
quedan como estaban.

Cada simulación gasta unos 600 créditos, y ElevenLabs da 10.000 gratis al mes. Por eso se lanzan a
mano y no en cada cambio del código.
"""

import argparse
import json
import time
from pathlib import Path

from evaluacion.comun import (
    AGENTE,
    RESULTADOS,
    escribir_json,
    leer_json,
    leer_prompt,
    pedir_a_elevenlabs,
)


def lanzar(pruebas: list[str], version: str) -> list[dict]:
    """Lanza las pruebas, espera a que acaben y devuelve lo que cuenta ElevenLabs de cada una."""
    agente = leer_json(AGENTE / "agents.json")["agents"][0]
    # Se manda el bloque «prompt» entero y no solo el texto. Dentro van también el modelo y las
    # herramientas, y sin ellas el agente no podría buscar
    prompt = leer_json(AGENTE / agente["config"])["conversation_config"]["agent"]["prompt"]
    prompt["prompt"] = leer_prompt(version)

    ejecucion = pedir_a_elevenlabs(
        "POST",
        f"/agents/{agente['id']}/run-tests",
        {
            "tests": [{"test_id": prueba} for prueba in pruebas],
            "agent_config_override": {"conversation_config": {"agent": {"prompt": prompt}}},
        },
    )
    while any(prueba["status"] == "pending" for prueba in ejecucion["test_runs"]):
        time.sleep(10)
        ejecucion = pedir_a_elevenlabs("GET", f"/test-invocations/{ejecucion['id']}")
    return ejecucion["test_runs"]


def leer_resultado(prueba: dict) -> tuple[str, list[str]]:
    """Si se ha superado o no, y las explicaciones que da ElevenLabs."""
    motivo = prueba["condition_result"]["rationale"]
    if motivo["summary"] == "Insufficient credits":
        return "sin cuota", []  # no llegó a hacerse, así que no cuenta como fallo
    resultado = "superada" if prueba["status"] == "passed" else "fallada"
    return resultado, motivo["messages"] or [motivo["summary"]]


def escribir_conversacion(mensajes: list[dict]) -> str:
    """La conversación en Markdown, para leerla en GitHub como un chat."""
    partes = []
    for mensaje in mensajes:
        if mensaje["message"]:
            quien = "Cliente" if mensaje["role"] == "user" else "Agente"
            partes.append(f"**{quien}:** {mensaje['message']}")
        for llamada in mensaje["tool_calls"]:
            datos = json.loads(llamada["params_as_json"])
            datos.pop(
                "system__message_to_speak", None
            )  # la frase de «un momento», que ya ha salido
            datos = json.dumps(datos, ensure_ascii=False)
            partes.append(f"*Usa {llamada['tool_name']}* con `{datos}`")
        for resultado in mensaje["tool_results"]:
            texto = escribir_respuesta_de_la_api(resultado["result_value"])
            # Va plegado, porque una búsqueda devuelve tres trozos largos de la documentación
            partes.append(f"<details><summary>Lo que devuelve</summary>\n\n{texto}\n\n</details>")
    return "\n\n".join(partes)


def escribir_respuesta_de_la_api(texto: str) -> str:
    """Si son fragmentos de la documentación, los pone uno debajo de otro."""
    datos = json.loads(texto) if texto.startswith("{") else {}
    if "fragmentos" not in datos:
        return texto
    return "\n\n".join(
        f"**{f['pagina']}, {f['seccion']}** (parecido {f['parecido']})\n\n{f['texto']}"
        for f in datos["fragmentos"]
    )


def guardar(version: str, nombre: str, prueba: dict) -> None:
    """Apunta el resultado en pruebas.json y escribe la conversación en su archivo."""
    carpeta = RESULTADOS / version
    (carpeta / "conversaciones").mkdir(parents=True, exist_ok=True)
    resultado, motivos = leer_resultado(prueba)

    ruta = carpeta / "pruebas.json"
    apuntadas = leer_json(ruta) if ruta.exists() else {}
    apuntadas[nombre] = resultado
    escribir_json(ruta, dict(sorted(apuntadas.items())))

    explicacion = "\n".join(f"- {motivo}" for motivo in motivos)
    conversacion = escribir_conversacion(prueba["agent_responses"])
    (carpeta / "conversaciones" / f"{nombre}.md").write_text(
        f"# {prueba['test_name']}\n\nResultado: **{resultado}**\n\n{explicacion}\n\n"
        f"## Conversación\n\n{conversacion}\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Lanza las pruebas del agente en ElevenLabs")
    parser.add_argument("version", help="la versión del prompt: v1 o v2")
    parser.add_argument("pruebas", nargs="*", help="por ejemplo E02_simulacion. Sin nada, todas")
    argumentos = parser.parse_args()

    # tests.json guarda el identificador que ElevenLabs le dio a cada prueba al subirla
    registro = leer_json(AGENTE / "tests.json")["tests"]
    nombres = {prueba["id"]: Path(prueba["config"]).stem for prueba in registro}
    pedidas = argumentos.pruebas or nombres.values()
    elegidas = [id_ for id_, nombre in nombres.items() if nombre in pedidas]

    for prueba in lanzar(elegidas, argumentos.version):
        nombre = nombres[prueba["test_id"]]
        guardar(argumentos.version, nombre, prueba)
        print(f"{nombre}: {leer_resultado(prueba)[0]}")


if __name__ == "__main__":
    main()
