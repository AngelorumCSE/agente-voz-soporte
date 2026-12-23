"""Prepara la documentación para la búsqueda. Se ejecuta una vez, antes de desplegar la API.

    python backend/construir_indice.py      # necesita credenciales de AWS

Parte las páginas de docs_empresa/ en fragmentos, pide a Titan el embedding de cada uno y lo guarda
todo en backend/indice/indice.json, que sube a Lambda junto al código. Tarda menos de un minuto.
"""

import json
from dataclasses import asdict
from pathlib import Path

from soporte.busqueda import INDICE, calcular_embedding
from soporte.troceado import trocear_carpeta

DOCUMENTACION = Path(__file__).resolve().parents[1] / "docs_empresa"


def main() -> None:
    indice = []
    for fragmento in trocear_carpeta(DOCUMENTACION):
        vector = calcular_embedding(fragmento.texto_para_buscar())
        # Con seis decimales basta, y el archivo ocupa la mitad
        indice.append({**asdict(fragmento), "vector": [round(numero, 6) for numero in vector]})

    INDICE.parent.mkdir(exist_ok=True)
    INDICE.write_text(json.dumps(indice, ensure_ascii=False), encoding="utf-8")
    print(f"{len(indice)} fragmentos guardados en {INDICE}")


if __name__ == "__main__":
    main()
