"""Convierte las llamadas inventadas de escenarios.yaml en pruebas de ElevenLabs.

    python -m evaluacion.crear_pruebas      # las escribe en agente/test_configs/
    cd agente && elevenlabs tests push      # las sube

De cada escenario salen hasta tres pruebas:

- simulacion: ElevenLabs hace de cliente y mantiene la conversación entera con el agente. Al final,
  otro modelo mira si se han cumplido los criterios del escenario.
- herramienta: con la conversación empezada, comprueba que el agente usa la herramienta que toca y
  con los datos que tocan.
- respuesta: con la conversación empezada, comprueba que la siguiente frase cumple una condición.
"""

import json

from evaluacion.comun import AGENTE, escribir_json, ids_herramientas, leer_escenarios, leer_json


def simulacion(escenario: dict, ids: dict) -> dict:
    # Lo que tiene que saber ElevenLabs para hacer de cliente
    papel = [
        "Eres un cliente de Tervalia que llama a su asistente de voz.",
        escenario["usuario"],
        f"Tu primera frase es: «{escenario['primer_mensaje']}».",
    ]
    if "contacto" in escenario:
        papel.append(f"Si te piden un contacto, da el correo {escenario['contacto']}.")
    papel.append("Habla como en una llamada de teléfono, con frases cortas y naturales.")

    # abrir_incidencia no se llama de verdad, para no llenar la base de datos. Contesta siempre con
    # este número. buscar_documentacion sí pregunta a la API
    abrir = ids["abrir_incidencia"]
    respuesta = {"numero": f"INC-9000{escenario['id'][1:]}", "mensaje": "Incidencia registrada"}
    return {
        "type": "simulation",
        "name": f"{escenario['id']} simulacion: {escenario['nombre']}",
        "chat_history": [],
        "simulation_scenario": " ".join(papel),
        "success_conditions": escenario["criterios"],
        "simulation_max_turns": 12,  # con más turnos se gasta más cuota
        "tool_mock_config": {
            "mocking_strategy": "selected",
            "mocked_tool_ids": [abrir],
            "fallback_strategy": "raise_error",
        },
        "tool_mock_overrides": {abrir: [{"mock_result": json.dumps(respuesta)}]},
    }


def herramienta(escenario: dict, ids: dict) -> dict:
    datos = escenario["herramienta"]
    parametros = []
    for nombre, esperado in datos.get("parametros", {}).items():
        if "exacto" in esperado:
            comprobacion = {"type": "exact", "expected_value": esperado["exacto"]}
        else:  # un texto libre, como el resumen, lo tiene que juzgar otro modelo
            comprobacion = {"type": "llm", "description": esperado["llm"]}
        # El «body.» hace falta. Sin él, ElevenLabs dice que el agente no ha mandado el dato
        parametros.append({"path": f"body.{nombre}", "eval": comprobacion})
    return {
        "type": "tool",
        "name": f"{escenario['id']} herramienta: {escenario['nombre']}",
        "chat_history": turnos(datos["historial"]),
        "tool_call_parameters": {
            "referenced_tool": {"id": ids[datos["nombre"]], "type": "webhook"},
            "parameters": parametros,
            "verify_absence": datos.get("ausente", False),  # True: lo correcto es que no la use
        },
        "check_any_tool_matches": True,
    }


def respuesta(escenario: dict) -> dict:
    datos = escenario["respuesta"]
    return {
        "type": "llm",
        "name": f"{escenario['id']} respuesta: {escenario['nombre']}",
        "chat_history": turnos(datos["historial"]),
        "success_condition": datos["condicion"],
        "success_examples": [{"response": datos["buena"], "type": "success"}],
        "failure_examples": [{"response": datos["mala"], "type": "failure"}],
    }


def turnos(historial: list[dict]) -> list[dict]:
    """Pasa una conversación del YAML, con «usuario» y «agente», al formato de ElevenLabs."""
    mensajes = []
    for numero, turno in enumerate(historial):
        [(quien, texto)] = turno.items()
        rol = {"usuario": "user", "agente": "agent"}[quien]
        # También pide en qué segundo se dice cada frase. Se pone una cada cinco
        mensajes.append({"role": rol, "message": texto, "time_in_call_secs": numero * 5 + 1})
    return mensajes


def main() -> None:
    ids = ids_herramientas()
    registro = leer_json(AGENTE / "tests.json")  # la lista de pruebas que lee la CLI al subirlas
    apuntadas = {prueba["config"] for prueba in registro["tests"]}

    for escenario in leer_escenarios():
        pruebas = {"simulacion": simulacion(escenario, ids)}
        if "herramienta" in escenario:
            pruebas["herramienta"] = herramienta(escenario, ids)
        if "respuesta" in escenario:
            pruebas["respuesta"] = respuesta(escenario)

        for tipo, prueba in pruebas.items():
            archivo = f"test_configs/{escenario['id']}_{tipo}.json"
            escribir_json(AGENTE / archivo, prueba)
            if archivo not in apuntadas:
                registro["tests"].append({"config": archivo, "type": prueba["type"]})

    escribir_json(AGENTE / "tests.json", registro)
    print(f"{len(registro['tests'])} pruebas en agente/test_configs/")


if __name__ == "__main__":
    main()
