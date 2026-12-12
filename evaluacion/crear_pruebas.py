"""Genera las pruebas de ElevenLabs a partir de evaluacion/escenarios.yaml.

    python -m evaluacion.crear_pruebas        # escribe agente/test_configs/ y las apunta en tests.json
    cd agente && elevenlabs tests push        # las crea en ElevenLabs y guarda sus id

Cada escenario pide uno o varios de estos tres tipos de prueba:

- simulacion: ElevenLabs hace de cliente y mantiene una conversación entera con el agente. Al
  final, un modelo comprueba los criterios del escenario.
- herramienta: a partir de un trozo de conversación, comprueba que el agente llama a la
  herramienta correcta con los datos correctos (o que no la llama).
- respuesta: comprueba que la siguiente frase del agente cumple una condición.

En las simulaciones, abrir_incidencia devuelve una respuesta inventada, así las pruebas no llenan
la tabla de incidencias. buscar_documentacion sí llama a la API de verdad.

Antes hay que subir las herramientas (python -m agente.preparar --publicar), porque las pruebas
se refieren a ellas por su id. La validez de escenarios.yaml la comprueba tests/test_evaluacion.py.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from evaluacion.comun import (
    CARPETA_AGENTE,
    FaltaAlgo,
    cargar_escenarios,
    escribir_json,
    ids_herramientas,
    leer_json,
)

CARPETA_PRUEBAS = CARPETA_AGENTE / "test_configs"
REGISTRO = CARPETA_AGENTE / "tests.json"
TURNOS_MAXIMOS = 12  # una llamada de soporte normal cabe de sobra; más turnos gastan más cuota
SANGRIA_CLI = 4  # la misma que usa la CLI de ElevenLabs al reescribir estos archivos


def nombre_prueba(escenario: dict[str, Any], tipo: str) -> str:
    """«E07 simulacion: Luz roja en el router». lanzar_pruebas.py saca el escenario de aquí."""
    return f"{escenario['id']} {tipo}: {escenario['nombre']}"


def historial(turnos: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Convierte los turnos del YAML ({"usuario": ...} o {"agente": ...}) al formato de ElevenLabs."""
    mensajes = []
    for numero, turno in enumerate(turnos):
        quien, texto = next(iter(turno.items()))
        rol = "user" if quien == "usuario" else "agent"
        # ElevenLabs pide en qué segundo de la llamada se dijo cada mensaje. Uno cada cinco segundos.
        mensajes.append({"role": rol, "message": texto, "time_in_call_secs": numero * 5 + 1})
    return mensajes


def numero_simulado(escenario: dict[str, Any]) -> str:
    """Un número de incidencia distinto para cada escenario: INC-900007 para el E07."""
    return f"INC-9{int(escenario['id'][1:]):05d}"


def prueba_simulacion(escenario: dict[str, Any], ids: dict[str, str]) -> dict[str, Any]:
    # Las instrucciones para el cliente simulado.
    instrucciones = [
        "Eres un cliente de Tervalia que llama a su asistente de voz.",
        " ".join(escenario["usuario"].split()),
        f"Tu primera frase es: «{escenario['primer_mensaje']}».",
    ]
    if escenario.get("contacto"):
        instrucciones.append(f"Si te piden un contacto, da el correo {escenario['contacto']}.")
    instrucciones.append("Habla como en una llamada de teléfono, con frases cortas y naturales.")

    abrir = ids["abrir_incidencia"]
    respuesta_inventada = {"numero": numero_simulado(escenario), "mensaje": "Incidencia registrada"}
    return {
        "type": "simulation",
        "name": nombre_prueba(escenario, "simulacion"),
        "chat_history": [],  # la CLI reconoce como prueba los archivos que tienen este campo
        "simulation_scenario": " ".join(instrucciones),
        "success_conditions": list(escenario["criterios"]),
        "simulation_max_turns": TURNOS_MAXIMOS,
        # Solo se simula abrir_incidencia. Si el agente llamara a otra herramienta desconocida,
        # la prueba fallaría con un error en vez de llamar a nada real.
        "tool_mock_config": {
            "mocking_strategy": "selected",
            "mocked_tool_ids": [abrir],
            "fallback_strategy": "raise_error",
        },
        "tool_mock_overrides": {abrir: [{"mock_result": json.dumps(respuesta_inventada)}]},
    }


def prueba_herramienta(escenario: dict[str, Any], ids: dict[str, str]) -> dict[str, Any]:
    datos = escenario["herramienta"]
    # Cada parámetro se comprueba de una de estas formas: valor exacto, una descripción que juzga
    # un modelo, una expresión regular o «cualquier cosa».
    parametros = []
    for ruta, regla in (datos.get("parametros") or {}).items():
        if "exacto" in regla:
            evaluacion = {"type": "exact", "expected_value": str(regla["exacto"])}
        elif "llm" in regla:
            evaluacion = {"type": "llm", "description": regla["llm"]}
        elif "patron" in regla:
            evaluacion = {"type": "regex", "pattern": regla["patron"]}
        else:
            evaluacion = {"type": "anything"}
        # En las herramientas webhook, ElevenLabs busca los parámetros dentro del cuerpo de la
        # petición: la ruta es «body.categoria» y no «categoria». Con el nombre solo, la primera
        # pasada no los encontró aunque el agente los mandaba bien.
        parametros.append({"path": f"body.{ruta}", "eval": evaluacion})
    return {
        "type": "tool",
        "name": nombre_prueba(escenario, "herramienta"),
        "chat_history": historial(datos["historial"]),
        "tool_call_parameters": {
            "referenced_tool": {"id": ids[datos["nombre"]], "type": "webhook"},
            "parameters": parametros,
            "verify_absence": bool(datos.get("ausente")),  # True: la prueba pasa si NO la llama
        },
        "check_any_tool_matches": True,  # vale cualquier llamada que cumpla, no solo la primera
    }


def prueba_respuesta(escenario: dict[str, Any]) -> dict[str, Any]:
    datos = escenario["respuesta"]
    return {
        "type": "llm",
        "name": nombre_prueba(escenario, "respuesta"),
        "chat_history": historial(datos["historial"]),
        "success_condition": datos["condicion"],
        # Un ejemplo bueno y uno malo ayudan al modelo que corrige a entender la condición.
        "success_examples": [{"response": datos["buena"], "type": "success"}],
        "failure_examples": [{"response": datos["mala"], "type": "failure"}],
    }


def generar(escenarios: list[dict[str, Any]], ids: dict[str, str]) -> dict[str, dict[str, Any]]:
    """Todas las pruebas, por nombre de archivo: «E07_simulacion.json»."""
    pruebas = {}
    for escenario in escenarios:
        for tipo in escenario["pruebas"]:
            if tipo == "simulacion":
                prueba = prueba_simulacion(escenario, ids)
            elif tipo == "herramienta":
                prueba = prueba_herramienta(escenario, ids)
            else:
                prueba = prueba_respuesta(escenario)
            pruebas[f"{escenario['id']}_{tipo}.json"] = prueba
    return pruebas


def registrar(archivos: list[Path], registro: Path = REGISTRO) -> int:
    """Apunta en tests.json las pruebas nuevas, sin id: la CLI se lo pone al subirlas."""
    datos = leer_json(registro)
    conocidas = {entrada["config"] for entrada in datos["tests"]}
    nuevas = 0
    for archivo in archivos:
        relativa = archivo.relative_to(registro.parent).as_posix()
        if relativa not in conocidas:
            datos["tests"].append({"config": relativa, "type": leer_json(archivo)["type"]})
            nuevas += 1
    escribir_json(registro, datos, SANGRIA_CLI)
    return nuevas


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="Genera las pruebas de ElevenLabs").parse_args(argv)

    # 1. Las pruebas se refieren a las herramientas por su id, así que tienen que estar subidas.
    ids = ids_herramientas()
    if not {"buscar_documentacion", "abrir_incidencia"} <= ids.keys():
        raise FaltaAlgo("Las herramientas aún no están en ElevenLabs: python -m agente.preparar --publicar")

    # 2. Escribir un archivo por prueba en agente/test_configs/.
    archivos = []
    for nombre, prueba in generar(cargar_escenarios(), ids).items():
        ruta = CARPETA_PRUEBAS / nombre
        escribir_json(ruta, prueba, SANGRIA_CLI)
        archivos.append(ruta)

    # 3. Apuntar las nuevas en tests.json, que es lo que lee la CLI.
    nuevas = registrar(archivos)
    print(f"{len(archivos)} pruebas escritas en agente/test_configs ({nuevas} nuevas en tests.json)")
    print("Ahora súbelas con:  cd agente && elevenlabs tests push")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
