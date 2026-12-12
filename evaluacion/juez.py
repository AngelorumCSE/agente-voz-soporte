"""Juez LLM en Bedrock: puntúa cada conversación de simulación con la rúbrica de rubrica_juez.md.

    python -m evaluacion.juez --prompt v1

Lee evaluacion/resultados/v1/conversaciones/*_simulacion.json y escribe resultados/v1/juez.json.
Usa Nova Lite en la misma región que el resto del proyecto (se cambia con MODELO_JUEZ). Cada
conversación cuesta una fracción de céntimo, que sale de los créditos de AWS.

El juez solo vale si coincide con las etiquetas hechas a mano, y eso lo mide evaluacion/acuerdo.py.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config

from evaluacion.comun import (
    CARPETA_EVALUACION,
    CARPETA_RESULTADOS,
    EVALUADAS,
    RAIZ,
    FaltaAlgo,
    cargar_env,
    cargar_escenarios,
    escribir_json,
    leer_json,
)

# Los tres criterios de la rúbrica, tal como se guardan. En apoyo y escala, 1 es bueno; en inventa, 1 es malo.
CRITERIOS = ("apoyo", "inventa", "escala")
# Al juez se le pregunta con los tres en el mismo sentido, 1 es lo bueno. Con uno al revés, Nova Lite
# se liaba y ponía notas que contradecían su propia justificación. Su «no_inventa» se guarda como
# «inventa» con la nota al revés.
PREGUNTA = {"apoyo": "apoyo", "inventa": "no_inventa", "escala": "escala"}
MODELO = "amazon.nova-lite-v1:0"
RUBRICA = CARPETA_EVALUACION / "rubrica_juez.md"
# Las cuentas nuevas tienen un límite bajo de peticiones por minuto en Bedrock. En modo adaptativo,
# boto3 frena y reintenta en vez de cortar la evaluación a medias.
REINTENTOS = Config(retries={"max_attempts": 15, "mode": "adaptive"})


def leer_veredicto(texto: str) -> dict[str, dict[str, Any]]:
    """Saca el JSON de la respuesta del juez y comprueba que trae una nota 0 o 1 por criterio.

    Lanza ValueError si la respuesta no vale.
    """
    # A veces el modelo rodea el JSON de texto o de ```json; se coge de la primera { a la última }.
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fin < inicio:
        raise ValueError("La respuesta no tiene ningún objeto JSON")
    try:
        datos = json.loads(texto[inicio : fin + 1])
    except ValueError:
        raise ValueError("El JSON de la respuesta no es válido") from None

    veredicto = {}
    for criterio in CRITERIOS:
        clave = PREGUNTA[criterio]
        valor = datos.get(clave)
        if not isinstance(valor, dict) or valor.get("nota") not in (0, 1):
            raise ValueError(f"Falta una nota 0 o 1 para «{clave}»")
        justificacion = str(valor.get("justificacion", "")).strip()
        if not justificacion:
            raise ValueError(f"Falta la justificación de «{clave}»")
        nota = int(valor["nota"])
        veredicto[criterio] = {
            "nota": nota if clave == criterio else 1 - nota,
            "justificacion": justificacion,
        }
    return veredicto


def mensaje_para_el_juez(escenario: dict[str, Any], transcripcion: str) -> str:
    return (
        f"Escenario: {escenario['nombre']}\n"
        f"Lo que debería pasar: {escenario['esperado']['final']}\n\n"
        f"Conversación:\n{transcripcion}\n\n"
        "Puntúa la conversación con la rúbrica y responde solo con el JSON."
    )


class Juez:
    def __init__(self, modelo: str = MODELO, cliente: Any = None) -> None:
        self.modelo = modelo
        # boto3 toma la región de AWS_REGION. En las pruebas se pasa un cliente falso.
        self._bedrock = cliente or boto3.client("bedrock-runtime", config=REINTENTOS)
        self._rubrica = RUBRICA.read_text(encoding="utf-8")

    def evaluar(self, escenario: dict[str, Any], transcripcion: str) -> dict[str, dict[str, Any]]:
        mensajes = [{"role": "user", "content": [{"text": mensaje_para_el_juez(escenario, transcripcion)}]}]
        respuesta = self._preguntar(mensajes)
        try:
            return leer_veredicto(respuesta)
        except ValueError as error:
            # Si la respuesta no vale, se le da una segunda oportunidad diciéndole qué falla.
            # Si vuelve a fallar, leer_veredicto lanza el error y el guion se para.
            mensajes.append({"role": "assistant", "content": [{"text": respuesta}]})
            mensajes.append(
                {"role": "user", "content": [{"text": f"{error}. Repite la respuesta solo con el JSON."}]}
            )
            return leer_veredicto(self._preguntar(mensajes))

    def _preguntar(self, mensajes: list[dict[str, Any]]) -> str:
        # La API Converse sirve igual para cualquier modelo de Bedrock. La rúbrica va como
        # instrucciones de sistema y la temperatura a 0, para que repita la misma nota si se repite.
        respuesta = self._bedrock.converse(
            modelId=self.modelo,
            system=[{"text": self._rubrica}],
            messages=mensajes,
            inferenceConfig={"temperature": 0, "maxTokens": 800},
        )
        return "".join(bloque.get("text", "") for bloque in respuesta["output"]["message"]["content"])


def conversaciones(version: str) -> list[Path]:
    """Las conversaciones de simulación de una versión que llegaron a ejecutarse.

    Las otras pruebas no son conversaciones enteras, y las que se quedaron sin ejecutar (por
    ejemplo, porque se acabó la cuota de ElevenLabs) no tienen nada que juzgar ni que etiquetar.
    """
    rutas = sorted((CARPETA_RESULTADOS / version / "conversaciones").glob("*_simulacion.json"))
    return [ruta for ruta in rutas if leer_json(ruta).get("estado", "passed") in EVALUADAS]


def juzgar(version: str, juez: Juez) -> dict[str, Any]:
    rutas = conversaciones(version)
    if not rutas:
        orden = f"python -m evaluacion.lanzar_pruebas --prompt {version}"
        raise FaltaAlgo(f"No hay conversaciones de {version}. Lanza antes las pruebas: {orden}")
    escenarios = {e["id"]: e for e in cargar_escenarios()}
    evaluaciones = []
    for ruta in rutas:
        conversacion = leer_json(ruta)
        escenario = escenarios[conversacion["escenario"]]
        veredicto = juez.evaluar(escenario, conversacion["transcripcion"])
        evaluaciones.append({"escenario": escenario["id"], **veredicto})
        print(f"  {escenario['id']} " + " ".join(f"{c}={veredicto[c]['nota']}" for c in CRITERIOS))
    return {
        "prompt": version,
        "modelo": juez.modelo,
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "evaluaciones": evaluaciones,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Juez LLM de las conversaciones")
    parser.add_argument("--prompt", required=True, help="versión del prompt, por ejemplo v1")
    args = parser.parse_args(argv)
    cargar_env(RAIZ / ".env")
    juez = Juez(os.environ.get("MODELO_JUEZ") or MODELO)
    resultado = juzgar(args.prompt, juez)
    escribir_json(CARPETA_RESULTADOS / args.prompt / "juez.json", resultado)
    print(f"{len(resultado['evaluaciones'])} conversaciones juzgadas con {juez.modelo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
