"""Construye el índice de la documentación que usa la API.

    python backend/construir_indice.py                   # con embeddings de Titan (necesita AWS)
    python backend/construir_indice.py --sin-embeddings  # solo el texto, para buscar por palabras

Trocea cada página de docs_empresa/ por apartados, pide a Bedrock un embedding para cada
fragmento y lo guarda todo en backend/indice/indice.json, que se despliega junto al código.
Con 19 páginas salen algo más de 100 fragmentos y tarda menos de un minuto.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from soporte.embeddings import EmbeddingsBedrock
from soporte.indice import Indice, guardar_indice
from soporte.troceado import trocear_carpeta

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "backend" / "indice" / "indice.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Construye backend/indice/indice.json")
    parser.add_argument("--sin-embeddings", action="store_true", help="guarda solo el texto")
    parser.add_argument("--salida", type=Path, default=SALIDA)
    args = parser.parse_args(argv)

    # 1. Trocear la documentación.
    fragmentos = trocear_carpeta(RAIZ / "docs_empresa")
    print(f"{len(fragmentos)} fragmentos de {len({f.archivo for f in fragmentos})} páginas")

    # 2. Calcular un embedding por fragmento, salvo con --sin-embeddings.
    if args.sin_embeddings:
        indice = Indice(fragmentos)
    else:
        titan = EmbeddingsBedrock()
        vectores = []
        for numero, fragmento in enumerate(fragmentos, start=1):
            vectores.append(titan.calcular(fragmento.texto_para_buscar()))
            if numero % 25 == 0:
                print(f"  {numero} de {len(fragmentos)}")
        indice = Indice(fragmentos, vectores, titan.modelo, titan.dimensiones)

    # 3. Guardarlo.
    guardar_indice(args.salida, indice)
    print(f"Índice guardado en {args.salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
