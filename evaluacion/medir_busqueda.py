"""Mide en cuántas de las 20 preguntas de prueba sale la página correcta entre los tres primeros fragmentos.

    python -m evaluacion.medir_busqueda --modo palabras     # BM25 en local, sin nube
    python -m evaluacion.medir_busqueda --modo embeddings   # índice local con Titan (necesita AWS)
    python -m evaluacion.medir_busqueda --modo api          # contra la API desplegada (URL_API)
    python -m evaluacion.medir_busqueda --modo chat         # la del chat de texto (necesita Cloudflare)

Las preguntas están en evaluacion/preguntas_busqueda.yaml y el resultado se guarda en
evaluacion/resultados/busqueda_<modo>.json. Para las cinco preguntas sin respuesta se apunta el
parecido del mejor fragmento, que sirve para decidir si conviene un umbral (UMBRAL_PARECIDO).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable

import yaml

from evaluacion.comun import CARPETA_EVALUACION, CARPETA_RESULTADOS, RAIZ, cargar_env, escribir_json, variable
from soporte.busqueda import BuscadorPalabras
from soporte.indice import cargar_indice, crear_buscador
from soporte.troceado import trocear_carpeta

DOCS = RAIZ / "docs_empresa"
RUTA_INDICE = RAIZ / "backend" / "indice" / "indice.json"
DESCRIPCIONES = {
    "palabras": "Búsqueda por palabras (BM25), en local",
    "embeddings": "Búsqueda con embeddings de Titan, en local",
    "api": "Búsqueda con embeddings de Titan, en la API desplegada",
    "chat": "Búsqueda con embeddings de BGE-M3, la del chat de texto",
}

# Una función de búsqueda recibe la pregunta y devuelve (archivo de la página sin .md, parecido)
# de los tres primeros fragmentos. Así se miden igual las búsquedas locales y la API.
Buscar = Callable[[str], list[tuple[str, float]]]


def buscador_local(modo: str) -> Buscar:
    if modo == "palabras":
        buscador = BuscadorPalabras(trocear_carpeta(DOCS))
    else:
        buscador = crear_buscador(cargar_indice(RUTA_INDICE), "embeddings")

    def buscar(pregunta: str) -> list[tuple[str, float]]:
        return [(r.fragmento.archivo.removesuffix(".md"), r.puntuacion) for r in buscador.buscar(pregunta, 3)]

    return buscar


def buscador_api(url_api: str, clave: str, abrir: Callable[..., Any] = urllib.request.urlopen) -> Buscar:
    # La API devuelve el título de la página («Roaming»); el nombre del archivo se saca de la
    # documentación local.
    archivo_de = {f.pagina: f.archivo.removesuffix(".md") for f in trocear_carpeta(DOCS)}

    def buscar(pregunta: str) -> list[tuple[str, float]]:
        peticion = urllib.request.Request(
            url_api.rstrip("/") + "/buscar",
            data=json.dumps({"pregunta": pregunta}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Clave-Agente": clave},
            method="POST",
        )
        with abrir(peticion, timeout=30) as respuesta:
            fragmentos = json.loads(respuesta.read())["fragmentos"]
        return [(archivo_de.get(f["pagina"], f["pagina"]), f["parecido"]) for f in fragmentos]

    return buscar


def buscador_chat() -> Buscar:
    # Se importa aquí porque LangChain solo hace falta para medir el chat
    sys.path.insert(0, str(RAIZ / "chat"))
    from asistente import cargar_documentacion

    documentacion = cargar_documentacion()

    def buscar(pregunta: str) -> list[tuple[str, float]]:
        encontrados = documentacion.similarity_search_with_score(pregunta, k=3)
        return [
            (apartado.metadata["archivo"].removesuffix(".md"), parecido) for apartado, parecido in encontrados
        ]

    return buscar


def medir(buscar: Buscar, preguntas: dict[str, Any]) -> dict[str, Any]:
    # 1. Las preguntas con respuesta: ¿sale la página esperada entre las tres primeras, y en qué puesto?
    detalle = []
    for caso in preguntas["con_respuesta"]:
        paginas = [pagina for pagina, _ in buscar(caso["pregunta"])]
        puesto = paginas.index(caso["pagina"]) + 1 if caso["pagina"] in paginas else None
        detalle.append(
            {"pregunta": caso["pregunta"], "esperada": caso["pagina"], "obtenidas": paginas, "puesto": puesto}
        )

    # 2. Las preguntas sin respuesta: lo bien que puntúa el mejor fragmento, que no debería servir.
    sin_respuesta = []
    for pregunta in preguntas["sin_respuesta"]:
        resultados = buscar(pregunta)
        pagina, parecido = resultados[0] if resultados else (None, None)
        sin_respuesta.append({"pregunta": pregunta, "mejor_pagina": pagina, "parecido": parecido})

    return {
        "aciertos": sum(1 for d in detalle if d["puesto"]),
        "total": len(detalle),
        "detalle": detalle,
        "sin_respuesta": sin_respuesta,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mide la búsqueda con las 20 preguntas de prueba")
    parser.add_argument("--modo", choices=sorted(DESCRIPCIONES), default="palabras")
    args = parser.parse_args(argv)
    cargar_env(RAIZ / ".env")

    if args.modo == "api":
        buscar = buscador_api(variable("URL_API"), variable("CABECERA_SECRETA"))
    elif args.modo == "chat":
        buscar = buscador_chat()
    else:
        buscar = buscador_local(args.modo)
    preguntas = yaml.safe_load((CARPETA_EVALUACION / "preguntas_busqueda.yaml").read_text(encoding="utf-8"))
    resultado = {
        "modo": args.modo,
        "descripcion": DESCRIPCIONES[args.modo],
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **medir(buscar, preguntas),
    }
    escribir_json(CARPETA_RESULTADOS / f"busqueda_{args.modo}.json", resultado)

    for d in resultado["detalle"]:
        print(f"  {'sí' if d['puesto'] else 'no'}  {d['esperada']:<26} {d['pregunta']}")
    print(f"{DESCRIPCIONES[args.modo]}: {resultado['aciertos']} de {resultado['total']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
