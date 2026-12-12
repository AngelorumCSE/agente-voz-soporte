"""Funciones y datos que comparten varias pruebas."""

from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs_empresa"
CLAVE = "clave-de-prueba-con-al-menos-32-caracteres"


def evento(metodo: str, ruta: str, cuerpo: object = None, clave: str | None = CLAVE, **extra: object) -> dict:
    """Un evento como los que manda la URL de una función Lambda (formato 2.0)."""
    cabeceras = {"content-type": "application/json"}
    if clave is not None:
        cabeceras["x-clave-agente"] = clave
    texto = cuerpo if isinstance(cuerpo, str) or cuerpo is None else json.dumps(cuerpo)
    return {
        "rawPath": ruta,
        "requestContext": {"http": {"method": metodo, "path": ruta}},
        "headers": cabeceras,
        "body": texto,
        "isBase64Encoded": False,
        **extra,
    }


def cuerpo_de(respuesta: dict) -> dict:
    return json.loads(respuesta["body"])
