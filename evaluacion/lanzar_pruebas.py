"""Lanza las pruebas de ElevenLabs con una versión del prompt y guarda los resultados.

    python -m evaluacion.lanzar_pruebas --prompt v1
    python -m evaluacion.lanzar_pruebas --prompt v2 --tipo simulacion --escenario E07
    python -m evaluacion.lanzar_pruebas --prompt v1 --rehacer   # rehace los archivos, sin gastar cuota

El prompt de la versión pedida sustituye al del agente solo durante esta ejecución, así se pueden
comparar versiones sin tocar el agente publicado. Escribe en evaluacion/resultados/<versión>/:

- pruebas.json: el resumen, una línea por prueba
- conversaciones/: cada conversación entera, que luego leen el juez y quien etiqueta a mano
- invocacion.json: la respuesta de ElevenLabs sin tocar, por si hace falta revisar algo

Cada ejecución gasta cuota de ElevenLabs, así que se lanza a mano y no en cada cambio.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from typing import Any, Callable

from evaluacion.comun import (
    CARPETA_AGENTE,
    CARPETA_RESULTADOS,
    EVALUADAS,
    RAIZ,
    FaltaAlgo,
    cargar_env,
    escribir_json,
    id_agente,
    leer_json,
    ruta_config_agente,
    texto_prompt,
    transcripcion,
    variable,
)
from evaluacion.elevenlabs import ClienteElevenLabs

TIPOS = {"simulation": "simulacion", "tool": "herramienta", "llm": "respuesta"}  # de ElevenLabs a aquí
ESPERA = 10  # segundos entre una consulta y la siguiente
LIMITE = 30 * 60  # si en media hora no han terminado, algo va mal
# Lo que contesta ElevenLabs cuando una prueba no llega a ejecutarse porque se acabó la cuota.
SIN_CREDITOS = "Insufficient credits"
# Y lo que dice cuando no encuentra un parámetro en la llamada que hizo el agente.
PARAMETRO_NO_ENCONTRADO = re.compile(r"Parameter path '([^']+)' not found")


def pruebas_registradas() -> list[dict[str, Any]]:
    """Las pruebas de tests.json que ya están en ElevenLabs (las que tienen id)."""
    pruebas = []
    for entrada in leer_json(CARPETA_AGENTE / "tests.json")["tests"]:
        if entrada.get("id"):
            nombre = leer_json(CARPETA_AGENTE / entrada["config"])["name"]  # «E07 simulacion: ...»
            pruebas.append(
                {
                    "id": entrada["id"],
                    "nombre": nombre,
                    "escenario": nombre.split()[0],
                    "tipo": TIPOS[entrada["type"]],
                }
            )
    return pruebas


def prompt_de_la_version(version: str) -> dict[str, Any]:
    """El bloque «prompt» de la configuración del agente, con el texto de la versión pedida.

    Se manda el bloque entero, con el modelo, la temperatura y las herramientas: si solo se
    mandara el texto y ElevenLabs sustituyera el bloque completo, el agente se quedaría sin
    herramientas durante la prueba.
    """
    prompt = leer_json(ruta_config_agente())["conversation_config"]["agent"]["prompt"]
    prompt["prompt"] = texto_prompt(version)
    return prompt


def esperar(
    cliente: ClienteElevenLabs,
    invocacion: dict[str, Any],
    dormir: Callable[[float], None] = time.sleep,
    reloj: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """Consulta la ejecución cada ESPERA segundos hasta que ninguna prueba queda pendiente."""
    inicio = reloj()
    while any(prueba.get("status") == "pending" for prueba in invocacion.get("test_runs", [])):
        if reloj() - inicio > LIMITE:
            raise FaltaAlgo(f"Las pruebas no han terminado en {LIMITE // 60} minutos")
        dormir(ESPERA)
        invocacion = cliente.invocacion(invocacion["id"])
    return invocacion


def parametros_enviados(ejecucion: dict[str, Any]) -> set[str]:
    """Los nombres de los parámetros que mandó el agente en sus llamadas a herramientas."""
    nombres: set[str] = set()
    for mensaje in ejecucion.get("agent_responses") or []:
        for llamada in mensaje.get("tool_calls") or []:
            try:
                nombres.update(json.loads(llamada.get("params_as_json") or "{}"))
            except ValueError:
                continue  # si ElevenLabs manda algo que no es JSON, esa llamada no cuenta
    return nombres


def estado_de(ejecucion: dict[str, Any]) -> str:
    """passed o failed, o por qué la prueba no llegó a evaluar al agente.

    - sin_creditos: ElevenLabs no la ejecutó porque se había acabado la cuota.
    - error_de_prueba: ElevenLabs no encontró un parámetro que el agente sí mandó. Lo que falla
      es cómo está escrita la prueba, no el agente.
    """
    razon = (ejecucion.get("condition_result") or {}).get("rationale") or {}
    if razon.get("summary") == SIN_CREDITOS:
        return "sin_creditos"
    rutas = [PARAMETRO_NO_ENCONTRADO.search(mensaje) for mensaje in razon.get("messages") or []]
    if rutas and all(rutas):
        enviados = parametros_enviados(ejecucion)
        # «body.categoria» es el parámetro «categoria» del cuerpo de la petición
        if all(ruta.group(1).split(".")[-1] in enviados for ruta in rutas if ruta):
            return "error_de_prueba"
    return ejecucion.get("status")


def guardar(
    version: str, invocacion: dict[str, Any], pruebas: list[dict[str, Any]], fecha: str | None = None
) -> list[dict[str, Any]]:
    """Escribe los resultados en evaluacion/resultados/<versión>/ y devuelve el resumen."""
    carpeta = CARPETA_RESULTADOS / version
    por_id = {p["id"]: p for p in pruebas}
    resumen = []
    for ejecucion in invocacion.get("test_runs", []):
        prueba = por_id.get(ejecucion.get("test_id"))
        if not prueba:
            continue  # una prueba que ya no está en tests.json
        # El motivo es la explicación que da ElevenLabs de por qué pasa o falla.
        motivo = ((ejecucion.get("condition_result") or {}).get("rationale") or {}).get("summary", "")
        resumen.append(
            {
                "escenario": prueba["escenario"],
                "tipo": prueba["tipo"],
                "nombre": prueba["nombre"],
                "estado": estado_de(ejecucion),  # passed, failed, sin_creditos o error_de_prueba
                "motivo": motivo,
                "creditos": ejecucion.get("credits_used"),
            }
        )
        mensajes = ejecucion.get("agent_responses") or []
        escribir_json(
            carpeta / "conversaciones" / f"{prueba['escenario']}_{prueba['tipo']}.json",
            {
                "escenario": prueba["escenario"],
                "tipo": prueba["tipo"],
                "estado": estado_de(ejecucion),
                "transcripcion": transcripcion(mensajes),
                "mensajes": mensajes,
            },
        )
    resumen.sort(key=lambda fila: (fila["escenario"], fila["tipo"]))
    escribir_json(
        carpeta / "pruebas.json",
        {
            "prompt": version,
            "fecha": fecha or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "invocacion": invocacion.get("id"),
            "pruebas": resumen,
        },
    )
    escribir_json(carpeta / "invocacion.json", invocacion)
    return resumen


def imprimir(resumen: list[dict[str, Any]]) -> None:
    for fila in resumen:
        estado = "superada" if fila["estado"] == "passed" else fila["estado"]
        print(f"  {fila['escenario']} {fila['tipo']:<12} {estado}")
    # Las que no llegaron a evaluar al agente no cuentan ni como superadas ni como falladas.
    for tipo in sorted({fila["tipo"] for fila in resumen}):
        del_tipo = [fila for fila in resumen if fila["tipo"] == tipo]
        evaluadas = [fila for fila in del_tipo if fila["estado"] in EVALUADAS]
        superadas = sum(fila["estado"] == "passed" for fila in evaluadas)
        linea = f"{tipo}: {superadas} de {len(evaluadas)} superadas"
        if len(evaluadas) < len(del_tipo):
            linea += f" ({len(del_tipo) - len(evaluadas)} sin evaluar)"
        print(linea)
    creditos = sum(fila["creditos"] or 0 for fila in resumen)
    if creditos:
        print(f"Créditos gastados: {creditos}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lanza las pruebas de ElevenLabs")
    parser.add_argument("--prompt", required=True, help="versión del prompt, por ejemplo v1")
    parser.add_argument("--tipo", choices=sorted(TIPOS.values()), help="solo un tipo de prueba")
    parser.add_argument("--escenario", action="append", help="solo estos escenarios (se puede repetir)")
    parser.add_argument(
        "--rehacer",
        action="store_true",
        help="vuelve a escribir los resultados desde invocacion.json, sin lanzar nada ni gastar cuota",
    )
    args = parser.parse_args(argv)

    if args.rehacer:
        carpeta = CARPETA_RESULTADOS / args.prompt
        fecha = leer_json(carpeta / "pruebas.json").get("fecha")
        invocacion = leer_json(carpeta / "invocacion.json")
        imprimir(guardar(args.prompt, invocacion, pruebas_registradas(), fecha))
        return 0

    cargar_env(RAIZ / ".env")
    cliente = ClienteElevenLabs(variable("ELEVENLABS_API_KEY"))

    # 1. Elegir las pruebas: todas las subidas, o solo las del tipo y los escenarios pedidos.
    pruebas = [
        p
        for p in pruebas_registradas()
        if (not args.tipo or p["tipo"] == args.tipo)
        and (not args.escenario or p["escenario"] in args.escenario)
    ]
    if not pruebas:
        raise FaltaAlgo("No hay pruebas que lanzar. ¿Las has subido con elevenlabs tests push?")

    # 2. Lanzarlas con el prompt de la versión pedida y esperar a que terminen.
    print(f"Lanzando {len(pruebas)} pruebas con el prompt {args.prompt}...")
    invocacion = cliente.lanzar_pruebas(
        id_agente(), [p["id"] for p in pruebas], prompt_de_la_version(args.prompt)
    )
    invocacion = esperar(cliente, invocacion)

    # 3. Guardar y enseñar los resultados.
    imprimir(guardar(args.prompt, invocacion, pruebas))
    print(f"Resultados en evaluacion/resultados/{args.prompt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
