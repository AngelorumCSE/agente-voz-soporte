"""Un segundo modelo lee cada conversación y le pone nota. Es lo que se llama «LLM como juez».

    python -m evaluacion.juez v1      # necesita credenciales de AWS

Lee las simulaciones que ha guardado lanzar_pruebas.py y puntúa tres cosas con un 0 o un 1:

- apoyo: los datos que da el agente están en la documentación que ha leído
- no_inventa: no dice nada que la documentación no diga
- escala: abre una incidencia cuando toca, y solo cuando toca

Las reglas con las que puntúa están en rubrica_juez.md. Las notas se guardan en
resultados/<versión>/juez.json.
"""

import json
import sys

import boto3

from evaluacion.comun import EVALUACION, RESULTADOS, escribir_json, leer_escenarios, leer_json

MODELO = "amazon.nova-lite-v1:0"


def puntuar(bedrock, escenario: dict, conversacion: str) -> dict:
    """Las tres notas, cada una con su justificación."""
    reglas = (EVALUACION / "rubrica_juez.md").read_text(encoding="utf-8")
    mensaje = f"Lo que debería pasar: {escenario['esperado']}\n\nConversación:\n{conversacion}"
    respuesta = bedrock.converse(
        modelId=MODELO,
        system=[{"text": reglas}],
        messages=[{"role": "user", "content": [{"text": mensaje}]}],
        inferenceConfig={"temperature": 0},  # para que a lo mismo le ponga siempre la misma nota
    )
    texto = respuesta["output"]["message"]["content"][0]["text"]
    # A veces escribe algo alrededor del JSON. Se coge desde la primera llave hasta la última
    return json.loads(texto[texto.index("{") : texto.rindex("}") + 1])


def main() -> None:
    carpeta = RESULTADOS / sys.argv[1]
    pruebas = leer_json(carpeta / "pruebas.json")
    bedrock = boto3.client("bedrock-runtime")

    notas = {}
    for escenario in leer_escenarios():
        nombre = f"{escenario['id']}_simulacion"
        if pruebas.get(nombre) not in ("superada", "fallada"):
            continue  # no llegó a hacerse, así que no hay conversación que juzgar
        archivo = (carpeta / "conversaciones" / f"{nombre}.md").read_text(encoding="utf-8")
        # Delante de la conversación está el resultado de ElevenLabs. Al juez no se le enseña, para
        # que puntúe por su cuenta
        conversacion = archivo.split("## Conversación")[1]
        veredicto = puntuar(bedrock, escenario, conversacion)
        notas[escenario["id"]] = veredicto
        print(escenario["id"], {criterio: veredicto[criterio]["nota"] for criterio in veredicto})

    escribir_json(carpeta / "juez.json", notas)


if __name__ == "__main__":
    main()
