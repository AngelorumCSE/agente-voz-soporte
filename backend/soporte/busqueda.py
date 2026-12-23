"""Busca en la documentación los fragmentos que mejor responden a una pregunta.

Compara el significado y no las palabras. Titan, un modelo de Amazon, convierte cada texto en un
embedding: una lista de 512 números que resume lo que dice. «Seiscientos megas» y «Fibra 600 Mb»
dan listas parecidas aunque no compartan ni una palabra.

Los embeddings de la documentación se calculan una sola vez, antes de desplegar, y se guardan en un
archivo que se llama índice (construir_indice.py). El de la pregunta se calcula en cada búsqueda.
"""

import json
import math
from functools import cache
from pathlib import Path

import boto3

MODELO = "amazon.titan-embed-text-v2:0"
INDICE = Path(__file__).resolve().parents[1] / "indice" / "indice.json"


# Con @cache, el índice se lee y la conexión se abre solo la primera vez. Lambda mantiene en marcha
# el programa un rato, así que las peticiones siguientes ya los encuentran hechos
@cache
def abrir_indice() -> list[dict]:
    """La lista de fragmentos, cada uno con su embedding en «vector»."""
    return json.loads(INDICE.read_text(encoding="utf-8"))


@cache
def abrir_bedrock():
    """Bedrock es el servicio de AWS que da acceso a los modelos, entre ellos Titan."""
    return boto3.client("bedrock-runtime")


def calcular_embedding(texto: str) -> list[float]:
    # Con «normalize», todos los embeddings miden lo mismo y para compararlos basta con multiplicar
    peticion = {"inputText": texto, "dimensions": 512, "normalize": True}
    respuesta = abrir_bedrock().invoke_model(modelId=MODELO, body=json.dumps(peticion))
    return json.loads(respuesta["body"].read())["embedding"]


def buscar(pregunta: str, cuantos: int = 3) -> list[dict]:
    """Los fragmentos más parecidos a la pregunta, primero el que más."""
    vector = calcular_embedding(pregunta)
    resultados = []
    # Se compara con todos, uno a uno. Son unos 100 y tarda milisegundos. Con miles haría falta una
    # base de datos vectorial
    for fragmento in abrir_indice():
        # La similitud del coseno: multiplicar los dos embeddings número a número y sumar. Se acerca
        # a 1 cuando los textos dicen lo mismo y a 0 cuando no tienen nada que ver
        parecido = math.sumprod(vector, fragmento["vector"])
        resultados.append(
            {
                "pagina": fragmento["pagina"],
                "seccion": fragmento["seccion"],
                "texto": fragmento["texto"],
                "parecido": round(parecido, 3),
            }
        )
    return sorted(resultados, key=lambda resultado: resultado["parecido"], reverse=True)[:cuantos]
