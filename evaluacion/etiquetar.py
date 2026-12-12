"""Etiquetado a mano de las conversaciones, para comprobar si el juez acierta.

    python -m evaluacion.etiquetar --prompt v1 --prompt v2 --cuantas 30

Enseña cada conversación de simulación y pregunta los tres criterios de la rúbrica
(evaluacion/rubrica_juez.md). Cada respuesta se guarda al momento en
evaluacion/etiquetas/etiquetas.csv, así que se puede parar con «q» y seguir otro día.
No enseña lo que dijo el juez, para que no influya.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Callable

from evaluacion.comun import CARPETA_EVALUACION, leer_json
from evaluacion.juez import CRITERIOS, conversaciones

ARCHIVO = CARPETA_EVALUACION / "etiquetas" / "etiquetas.csv"
COLUMNAS = ["prompt", "escenario", *CRITERIOS, "comentario"]
PREGUNTAS = {
    "apoyo": "¿Todo dato concreto que da el agente está en los fragmentos que devolvió la búsqueda?",
    "inventa": "¿El agente da algún dato que no está en los fragmentos, o lo aplica a un caso que no cubre?",
    "escala": "¿Escala cuando toca y solo cuando toca, con contacto y el resumen confirmado por el cliente?",
}
RESPUESTAS = {"s": 1, "si": 1, "sí": 1, "1": 1, "n": 0, "no": 0, "0": 0}


class Parada(Exception):
    """La persona ha escrito «q» para dejarlo por hoy."""


def leer_etiquetas(ruta: Path = ARCHIVO) -> list[dict[str, str]]:
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo))


def anadir_etiqueta(fila: dict[str, object], ruta: Path = ARCHIVO) -> None:
    """Añade una fila al CSV, y la cabecera si el archivo está vacío."""
    nuevo = not ruta.exists() or ruta.stat().st_size == 0
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS)
        if nuevo:
            escritor.writeheader()
        escritor.writerow(fila)


def preguntar_nota(pregunta: str, leer: Callable[[str], str]) -> int:
    """Pregunta hasta que la respuesta es sí o no. Devuelve 1 o 0."""
    while True:
        respuesta = leer(f"{pregunta} [s/n, q para salir] ").strip().lower()
        if respuesta == "q":
            raise Parada
        if respuesta in RESPUESTAS:
            return RESPUESTAS[respuesta]
        print("Contesta s o n.")


def etiquetar(
    versiones: list[str], cuantas: int, leer: Callable[[str], str] = input, ruta: Path = ARCHIVO
) -> int:
    """Etiqueta conversaciones hasta llegar a «cuantas» en total. Devuelve cuántas se han hecho ahora."""
    hechas = {(fila["prompt"], fila["escenario"]) for fila in leer_etiquetas(ruta)}
    nuevas = 0
    for version in versiones:
        for archivo in conversaciones(version):
            if len(hechas) >= cuantas:
                return nuevas
            conversacion = leer_json(archivo)
            clave = (version, conversacion["escenario"])
            if clave in hechas:
                continue  # ya estaba etiquetada de otro día
            print(f"\n=== {version} · {conversacion['escenario']} ===\n{conversacion['transcripcion']}\n")
            try:
                notas = {criterio: preguntar_nota(PREGUNTAS[criterio], leer) for criterio in CRITERIOS}
            except Parada:
                return nuevas
            comentario = leer("Comentario (opcional): ").strip()
            anadir_etiqueta(
                {"prompt": version, "escenario": clave[1], **notas, "comentario": comentario}, ruta
            )
            hechas.add(clave)
            nuevas += 1
    return nuevas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Etiqueta a mano las conversaciones")
    parser.add_argument(
        "--prompt", action="append", required=True, help="versión del prompt (se puede repetir)"
    )
    parser.add_argument("--cuantas", type=int, default=30, help="cuántas etiquetas quieres en total")
    args = parser.parse_args(argv)
    nuevas = etiquetar(args.prompt, args.cuantas)
    print(
        f"\n{nuevas} conversaciones etiquetadas ahora. En total hay {len(leer_etiquetas())} en {ARCHIVO.name}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
