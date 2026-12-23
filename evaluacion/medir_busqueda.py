"""Mide si la búsqueda encuentra la respuesta, con las 60 preguntas de preguntas_busqueda.yaml.

    python -m evaluacion.medir_busqueda palabras   # contando palabras en común. No pide claves
    python -m evaluacion.medir_busqueda titan      # la del agente de voz, con la API publicada
    python -m evaluacion.medir_busqueda bge-m3     # la del chat, con la clave de Cloudflare

Acierta si el apartado que contesta la pregunta sale entre los tres primeros, que son los que lee el
agente. El resultado se guarda en resultados/busqueda.json.
"""

import re
import sys
import unicodedata

import requests
import yaml
from rank_bm25 import BM25Okapi

from evaluacion.comun import EVALUACION, RAIZ, RESULTADOS, escribir_json, leer_json, variable
from soporte.troceado import trocear_carpeta

# Las tres funciones que siguen preparan una búsqueda y devuelven la función que la hace. Recibe una
# pregunta y devuelve los títulos de los tres primeros apartados, como «Roaming › Barcos y aviones»


def con_palabras():
    """BM25, la búsqueda por palabras de los buscadores clásicos. Sirve de comparación: si los
    embeddings no la mejoran, sobran."""

    def separar(texto: str) -> list[str]:
        """Las palabras, en minúsculas y sin tildes: «¿Cuánto es?» -> ["cuanto", "es"]."""
        sin_tildes = unicodedata.normalize("NFD", texto.lower()).encode("ascii", "ignore").decode()
        return re.findall(r"\w+", sin_tildes)

    fragmentos = trocear_carpeta(RAIZ / "docs_empresa")
    titulos = [f"{fragmento.pagina} › {fragmento.seccion}" for fragmento in fragmentos]
    bm25 = BM25Okapi([separar(fragmento.texto_para_buscar()) for fragmento in fragmentos])
    return lambda pregunta: bm25.get_top_n(separar(pregunta), titulos, n=3)


def con_titan():
    def buscar(pregunta: str) -> list[str]:
        respuesta = requests.post(
            variable("URL_API") + "buscar",
            json={"pregunta": pregunta},
            headers={"X-Clave-Agente": variable("CABECERA_SECRETA")},
            timeout=30,
        )
        respuesta.raise_for_status()
        return [f"{f['pagina']} › {f['seccion']}" for f in respuesta.json()["fragmentos"]]

    return buscar


def con_bge_m3():
    variable("CLOUDFLARE_CLAVE")  # carga el archivo .env, que es de donde lee el chat sus claves
    sys.path.insert(0, str(RAIZ / "chat"))
    from asistente import cargar_documentacion

    documentacion = cargar_documentacion()
    return lambda pregunta: [
        apartado.metadata["titulo"] for apartado in documentacion.similarity_search(pregunta, k=3)
    ]


def medir(buscar, preguntas: list[dict]) -> dict:
    entre_las_tres, la_primera, fallos = 0, 0, []
    for caso in preguntas:
        encontrados = buscar(caso["pregunta"])
        la_primera += encontrados[0] in caso["respuesta"]
        if any(titulo in caso["respuesta"] for titulo in encontrados):
            entre_las_tres += 1
        else:
            fallos.append({"pregunta": caso["pregunta"], "encontrados": encontrados})
    return {
        "preguntas": len(preguntas),
        "entre_las_tres_primeras": entre_las_tres,
        "la_primera": la_primera,
        "fallos": fallos,
    }


def main() -> None:
    nombre = sys.argv[1]
    preparar = {"palabras": con_palabras, "titan": con_titan, "bge-m3": con_bge_m3}[nombre]
    preguntas = yaml.safe_load((EVALUACION / "preguntas_busqueda.yaml").read_text(encoding="utf-8"))
    resultado = medir(preparar(), preguntas)

    ruta = RESULTADOS / "busqueda.json"
    guardados = leer_json(ruta) if ruta.exists() else {}
    escribir_json(ruta, {**guardados, nombre: resultado})
    print(f"{nombre}: {resultado['entre_las_tres_primeras']} de {resultado['preguntas']}")


if __name__ == "__main__":
    main()
