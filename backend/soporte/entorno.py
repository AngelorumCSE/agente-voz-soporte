"""Lectura del archivo .env, sin depender de python-dotenv."""

from __future__ import annotations

import os
from pathlib import Path


def cargar_env(ruta: Path) -> dict[str, str]:
    """Lee un .env sencillo (una línea CLAVE=valor por variable) y lo pasa a os.environ.

    Las variables que ya están definidas mandan sobre el archivo. Así funcionan igual en GitHub
    Actions, donde llegan como secretos y no hay .env.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        return {}
    leidas = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip().removeprefix("export ").strip()
        # Las líneas vacías, los comentarios y lo que no tiene «=» se saltan.
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        clave, valor = clave.strip(), valor.strip().strip("\"'")
        leidas[clave] = valor
        if valor and clave not in os.environ:
            os.environ[clave] = valor
    return leidas
