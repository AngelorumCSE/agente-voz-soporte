"""Prepara la documentación para el chat y la guarda en chat/indice.json.

    python chat/indexar.py      # hace falta la clave de Cloudflare en .env

Trocea las páginas de docs_empresa/ con el mismo código que el agente de voz, pide un embedding
para cada trozo y lo guarda todo junto. Solo hay que repetirlo cuando cambia la documentación.
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "backend"), str(RAIZ / "chat")]

from langchain_core.documents import Document  # noqa: E402
from langchain_core.vectorstores import InMemoryVectorStore  # noqa: E402

from asistente import INDICE, crear_embeddings  # noqa: E402
from evaluacion.comun import cargar_env  # noqa: E402
from soporte.troceado import trocear_carpeta  # noqa: E402


def leer_documentacion() -> list[Document]:
    """Cada apartado de la documentación, como un documento de LangChain."""
    return [
        Document(
            id=trozo.id,
            page_content=trozo.texto_para_buscar(),
            metadata={"titulo": f"{trozo.pagina} › {trozo.seccion}", "archivo": trozo.archivo},
        )
        for trozo in trocear_carpeta(RAIZ / "docs_empresa")
    ]


if __name__ == "__main__":
    cargar_env(RAIZ / ".env")
    documentos = leer_documentacion()
    almacen = InMemoryVectorStore.from_documents(documentos, crear_embeddings())
    for apartado in almacen.store.values():
        # Con seis decimales basta, y el archivo ocupa menos de la mitad
        apartado["vector"] = [round(numero, 6) for numero in apartado["vector"]]
    almacen.dump(str(INDICE))
    print(f"{len(documentos)} apartados guardados en {INDICE.relative_to(RAIZ)}")
