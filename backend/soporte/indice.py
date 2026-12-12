"""El índice de la documentación: un JSON con los fragmentos y sus embeddings.

Lo genera backend/construir_indice.py antes de desplegar y viaja dentro del paquete de la Lambda,
que lo lee una vez cada vez que arranca en frío.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .busqueda import Buscador, BuscadorPalabras, BuscadorSemantico
from .embeddings import CalculadorEmbeddings, EmbeddingsBedrock
from .troceado import Fragmento


@dataclass
class Indice:
    fragmentos: list[Fragmento]
    vectores: list[list[float]] | None = None  # uno por fragmento; None si no se calcularon
    modelo: str | None = None  # el modelo y las dimensiones con los que se calcularon
    dimensiones: int | None = None


def guardar_indice(ruta: Path, indice: Indice) -> None:
    vectores = indice.vectores or [None] * len(indice.fragmentos)
    datos = {
        "creado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "modelo": indice.modelo,
        "dimensiones": indice.dimensiones,
        "fragmentos": [
            # Con seis decimales basta y el archivo ocupa la mitad.
            {**asdict(fragmento), "vector": [round(x, 6) for x in vector] if vector else None}
            for fragmento, vector in zip(indice.fragmentos, vectores)
        ],
    }
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")


def cargar_indice(ruta: Path) -> Indice:
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"No existe {ruta}. Genéralo con: python backend/construir_indice.py")
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    registros = datos["fragmentos"]
    fragmentos = [Fragmento(r["id"], r["archivo"], r["pagina"], r["seccion"], r["texto"]) for r in registros]
    # Si el índice se construyó con --sin-embeddings, no tiene modelo ni vectores.
    vectores = [r["vector"] for r in registros] if datos["modelo"] else None
    return Indice(fragmentos, vectores, datos["modelo"], datos["dimensiones"])


def crear_buscador(indice: Indice, modo: str, embeddings: CalculadorEmbeddings | None = None) -> Buscador:
    """El buscador que pide MODO_BUSQUEDA: «embeddings», el normal, o «palabras»."""
    if modo == "palabras":
        return BuscadorPalabras(indice.fragmentos)
    if modo != "embeddings":
        raise ValueError(f"MODO_BUSQUEDA tiene que ser «embeddings» o «palabras», no {modo!r}")
    if indice.vectores is None:
        raise ValueError(
            "El índice no tiene embeddings: constrúyelo sin --sin-embeddings o usa MODO_BUSQUEDA=palabras"
        )
    # Las preguntas se convierten con el mismo modelo y las mismas dimensiones que los fragmentos.
    # Con otro modelo, los números no se podrían comparar.
    embeddings = embeddings or EmbeddingsBedrock(indice.modelo, indice.dimensiones)
    return BuscadorSemantico(indice.fragmentos, indice.vectores, embeddings)
