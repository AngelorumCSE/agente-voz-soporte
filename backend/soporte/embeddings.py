"""Embeddings con Amazon Titan Text Embeddings V2, en Bedrock.

Un embedding es una lista de números que resume el significado de un texto. Dos textos que dicen
lo mismo con palabras distintas, como «seiscientos megas» y «Fibra 600 Mb», dan listas parecidas,
y eso es lo que aprovecha la búsqueda.
"""

from __future__ import annotations

import json
from typing import Any, Protocol

import boto3

MODELO = "amazon.titan-embed-text-v2:0"

# Titan V2 devuelve 256, 512 o 1024 números por texto. Con 512 el índice ocupa la mitad que con
# 1024 y la búsqueda apenas pierde precisión.
DIMENSIONES = 512


class CalculadorEmbeddings(Protocol):
    """Lo que la búsqueda necesita de un calculador de embeddings.

    El de verdad es EmbeddingsBedrock. En las pruebas se usa uno falso (tests/falsos.py), que no
    sale a internet ni gasta créditos.
    """

    modelo: str
    dimensiones: int

    def calcular(self, texto: str) -> list[float]: ...


class EmbeddingsBedrock:
    def __init__(self, modelo: str = MODELO, dimensiones: int = DIMENSIONES, cliente: Any = None) -> None:
        self.modelo = modelo
        self.dimensiones = dimensiones
        # boto3 toma la región de AWS_REGION, que Lambda, CloudShell y GitHub Actions ya traen puesta.
        self._bedrock = cliente or boto3.client("bedrock-runtime")

    def calcular(self, texto: str) -> list[float]:
        # normalize=True devuelve vectores de longitud 1, que es lo que recomienda AWS para buscar.
        peticion = {"inputText": texto, "dimensions": self.dimensiones, "normalize": True}
        respuesta = self._bedrock.invoke_model(modelId=self.modelo, body=json.dumps(peticion))
        return json.loads(respuesta["body"].read())["embedding"]
