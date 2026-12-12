"""Piezas falsas para las pruebas: ocupan el sitio de Bedrock, de DynamoDB y del buscador.

Así las pruebas no salen a internet, no necesitan cuentas y no gastan nada.
"""

from __future__ import annotations

import io
import json
import zlib

from botocore.exceptions import ClientError

from soporte.busqueda import Resultado
from soporte.texto import palabras


class EmbeddingsFalsos:
    """Embeddings deterministas: cada palabra suma 1 en una posición fija del vector.

    No entienden de sinónimos, pero dos textos con palabras en común se parecen, que es lo que
    necesitan las pruebas de la búsqueda.
    """

    modelo = "falso"

    def __init__(self, dimensiones: int = 64) -> None:
        self.dimensiones = dimensiones
        self.textos: list[str] = []  # lo que se le ha pedido convertir, para comprobarlo después

    def calcular(self, texto: str) -> list[float]:
        self.textos.append(texto)
        vector = [0.0] * self.dimensiones
        for palabra in palabras(texto):
            vector[zlib.crc32(palabra.encode()) % self.dimensiones] += 1.0
        return vector


class BuscadorFalso:
    """Devuelve siempre los mismos resultados (o lanza un error) y apunta lo que le preguntan."""

    def __init__(self, resultados: list[Resultado] | None = None, error: Exception | None = None) -> None:
        self.resultados = resultados or []
        self.error = error
        self.preguntas: list[str] = []

    def buscar(self, pregunta: str, cuantos: int = 3) -> list[Resultado]:
        self.preguntas.append(pregunta)
        if self.error:
            raise self.error
        return self.resultados[:cuantos]


class TablaFalsa:
    """Una tabla de DynamoDB de mentira. Puede fallar con los códigos de error que se le pidan."""

    def __init__(self, errores: list[str] | None = None) -> None:
        self.errores = list(errores or [])
        self.llamadas: list[dict] = []

    def put_item(self, **argumentos: object) -> dict:
        self.llamadas.append(argumentos)
        if self.errores:
            codigo = self.errores.pop(0)
            raise ClientError({"Error": {"Code": codigo, "Message": codigo}}, "PutItem")
        return {}


class BedrockFalso:
    """Contesta a invoke_model como lo haría Titan, con el vector que se le dé."""

    def __init__(self, vector: list[float]) -> None:
        self.vector = vector
        self.llamadas: list[dict] = []

    def invoke_model(self, **argumentos: object) -> dict:
        self.llamadas.append(argumentos)
        return {"body": io.BytesIO(json.dumps({"embedding": self.vector}).encode())}
