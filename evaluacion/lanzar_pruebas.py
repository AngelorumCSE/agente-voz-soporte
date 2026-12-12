"""Lanza las pruebas de ElevenLabs con una versión del prompt y guarda los resultados.

    python -m evaluacion.lanzar_pruebas --prompt v1
    python -m evaluacion.lanzar_pruebas --prompt v2 --tipo simulacion --escenario E07

El prompt de la versión pedida sustituye al del agente solo durante esta ejecución, así se pueden
comparar versiones sin tocar el agente publicado. Escribe en evaluacion/resultados/<versión>/:

- pruebas.json: el resumen, una línea por prueba
- conversaciones/: cada conversación entera, que luego leen el juez y quien etiqueta a mano
- invocacion.json: la respuesta de ElevenLabs sin tocar, por si hace falta revisar algo

Cada ejecución gasta cuota de ElevenLabs, así que se lanza a mano y no en cada cambio.
"""

from __future__ import annotations

import argparse
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Callable

from evaluacion.comun import (
    CARPETA_AGENTE,
    CARPETA_RESULTADOS,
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


def guardar(version: str, invocacion: dict[str, Any], pruebas: list[dict[str, Any]]) -> list[dict[str, Any]]:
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
                "estado": ejecucion.get("status"),  # passed o failed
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
                "estado": ejecucion.get("status"),
                "transcripcion": transcripcion(mensajes),
                "mensajes": mensajes,
            },
        )
    resumen.sort(key=lambda fila: (fila["escenario"], fila["tipo"]))
    escribir_json(
        carpeta / "pruebas.json",
        {
            "prompt": version,
            "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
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
    superadas = Counter(fila["tipo"] for fila in resumen if fila["estado"] == "passed")
    for tipo, total in sorted(Counter(fila["tipo"] for fila in resumen).items()):
        print(f"{tipo}: {superadas[tipo]} de {total} superadas")
    creditos = sum(fila["creditos"] or 0 for fila in resumen)
    if creditos:
        print(f"Créditos gastados: {creditos}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lanza las pruebas de ElevenLabs")
    parser.add_argument("--prompt", required=True, help="versión del prompt, por ejemplo v1")
    parser.add_argument("--tipo", choices=sorted(TIPOS.values()), help="solo un tipo de prueba")
    parser.add_argument("--escenario", action="append", help="solo estos escenarios (se puede repetir)")
    args = parser.parse_args(argv)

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
