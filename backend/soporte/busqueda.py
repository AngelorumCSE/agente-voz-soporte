"""Las dos formas de buscar en la documentación.

BuscadorSemantico compara embeddings y es el que usa la API desplegada. BuscadorPalabras cuenta
las palabras que el fragmento comparte con la pregunta (BM25) y no necesita la nube: sirve para
trabajar en local y como plan B si la región elegida no tiene Titan.

Con 19 páginas salen algo más de 100 fragmentos, así que basta con recorrerlos todos en memoria.
Con miles de documentos haría falta una base de datos vectorial (README, apartado «Decisiones»).
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from .embeddings import CalculadorEmbeddings
from .texto import palabras
from .troceado import Fragmento


@dataclass(frozen=True)
class Resultado:
    fragmento: Fragmento
    puntuacion: float  # cuanto más alta, más se parece el fragmento a la pregunta


class Buscador(Protocol):
    def buscar(self, pregunta: str, cuantos: int = 3) -> list[Resultado]: ...


class BuscadorSemantico:
    def __init__(
        self,
        fragmentos: Sequence[Fragmento],
        vectores: Sequence[Sequence[float]],
        embeddings: CalculadorEmbeddings,
    ) -> None:
        self._fragmentos = list(fragmentos)
        self._vectores = list(vectores)  # uno por fragmento, en el mismo orden
        self._embeddings = embeddings

    def buscar(self, pregunta: str, cuantos: int = 3) -> list[Resultado]:
        # 1. Convertir la pregunta en un embedding, con el mismo modelo que los fragmentos.
        consulta = self._embeddings.calcular(pregunta)
        # 2. Medir cuánto se parece a cada fragmento.
        resultados = [Resultado(f, coseno(consulta, v)) for f, v in zip(self._fragmentos, self._vectores)]
        # 3. Quedarse con los más parecidos. Si hay empate, sorted deja primero el que iba antes.
        return sorted(resultados, key=lambda r: r.puntuacion, reverse=True)[:cuantos]


class BuscadorPalabras:
    """BM25: puntúa cada fragmento por las palabras que comparte con la pregunta.

    Una palabra cuenta más cuanto más rara es en la documentación («PUK» dice mucho más que
    «línea») y cuanto más veces sale en el fragmento, aunque con un tope para que repetirla no
    lo gane todo. Los fragmentos más largos que la media se penalizan un poco.
    """

    K1 = 1.5  # cuánto se premia que una palabra se repita antes de llegar al tope
    B = 0.75  # cuánto se penaliza la longitud del fragmento: 0 nada, 1 del todo

    def __init__(self, fragmentos: Sequence[Fragmento]) -> None:
        self._fragmentos = list(fragmentos)
        # Cuántas veces sale cada palabra en cada fragmento, y cuántas palabras tiene cada uno.
        self._conteos = [Counter(palabras(f.texto_para_buscar())) for f in self._fragmentos]
        self._longitudes = [sum(conteo.values()) for conteo in self._conteos]
        self._longitud_media = sum(self._longitudes) / max(len(self._longitudes), 1)
        # El IDF mide cuánto informa cada palabra: alto si sale en pocos fragmentos.
        total = len(self._conteos)
        en_cuantos = Counter(palabra for conteo in self._conteos for palabra in conteo)
        self._idf = {p: math.log(1 + (total - n + 0.5) / (n + 0.5)) for p, n in en_cuantos.items()}

    def buscar(self, pregunta: str, cuantos: int = 3) -> list[Resultado]:
        terminos = set(palabras(pregunta))
        resultados = []
        for fragmento, conteo, longitud in zip(self._fragmentos, self._conteos, self._longitudes):
            puntuacion = 0.0
            # Solo cuentan las palabras de la pregunta que también están en el fragmento.
            for termino in terminos & conteo.keys():
                veces = conteo[termino]
                ajuste = self.K1 * (1 - self.B + self.B * longitud / self._longitud_media)
                puntuacion += self._idf[termino] * veces * (self.K1 + 1) / (veces + ajuste)
            # Un fragmento sin ninguna palabra en común no se devuelve.
            if puntuacion > 0:
                resultados.append(Resultado(fragmento, puntuacion))
        return sorted(resultados, key=lambda r: r.puntuacion, reverse=True)[:cuantos]


def coseno(a: Sequence[float], b: Sequence[float]) -> float:
    """Similitud del coseno: 1 si los dos vectores apuntan igual y cerca de 0 si no tienen que ver."""
    producto = sum(x * y for x, y in zip(a, b))
    normas = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return producto / normas if normas else 0.0
