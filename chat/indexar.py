"""Prepara la documentación para el chat y la guarda en chat/indice.json.

    python chat/indexar.py      # hace falta la clave de Cloudflare en .env

Parte las páginas de docs_empresa/ con el mismo código que el agente de voz, pide un embedding para
cada apartado y lo guarda todo junto. Solo hay que repetirlo cuando cambia la documentación.
"""

import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

from asistente import INDICE, crear_embeddings

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))  # para poder usar el código del agente de voz

from soporte.troceado import trocear_carpeta  # noqa: E402


def leer_documentacion() -> list[Document]:
    """Cada apartado de la documentación, como un documento de LangChain."""
    documentos = []
    for fragmento in trocear_carpeta(RAIZ / "docs_empresa"):
        titulo = f"{fragmento.pagina} › {fragmento.seccion}"
        documentos.append(
            Document(
                id=titulo,
                page_content=fragmento.texto_para_buscar(),
                metadata={"titulo": titulo, "archivo": fragmento.archivo},
            )
        )
    return documentos


def main() -> None:
    load_dotenv(RAIZ / ".env")
    documentos = leer_documentacion()
    almacen = InMemoryVectorStore.from_documents(documentos, crear_embeddings())
    for apartado in almacen.store.values():
        # Con seis decimales basta, y el archivo ocupa menos de la mitad
        apartado["vector"] = [round(numero, 6) for numero in apartado["vector"]]
    almacen.dump(str(INDICE))
    print(f"{len(documentos)} apartados guardados en {INDICE}")


if __name__ == "__main__":
    main()
