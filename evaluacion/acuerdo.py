"""Cuánto coincide el juez con las etiquetas hechas a mano.

    python -m evaluacion.acuerdo --prompt v1 --prompt v2

Compara, criterio a criterio, la nota del juez (resultados/<versión>/juez.json) con la etiqueta
de evaluacion/etiquetas/etiquetas.csv, en las conversaciones que tienen las dos. Da el porcentaje
de coincidencias y la kappa de Cohen, que descuenta las coincidencias que saldrían por azar.
Si el acuerdo es bajo, hay que corregir la rúbrica antes de fiarse del juez.
"""

from __future__ import annotations

import argparse
from fractions import Fraction
from typing import Any

from evaluacion.comun import CARPETA_RESULTADOS, FaltaAlgo, escribir_json, leer_json, porcentaje
from evaluacion.etiquetar import leer_etiquetas
from evaluacion.juez import CRITERIOS


def kappa_de_cohen(pares: list[tuple[int, int]]) -> float | None:
    """Kappa de Cohen para dos evaluadores que ponen notas 0 o 1. None si no se puede calcular.

    Vale 1 si coinciden siempre, 0 si coinciden lo mismo que si pusieran las notas al azar y
    menos de 0 si coinciden todavía menos.
    """
    if not pares:
        return None
    # Se calcula con fracciones exactas: con decimales, una kappa de 0 puede salir como -0.00.
    total = len(pares)
    # Lo que coinciden de verdad.
    observado = Fraction(sum(a == b for a, b in pares), total)
    # Lo que coincidirían por azar, con la proporción de unos que pone cada uno.
    unos_a = Fraction(sum(a for a, _ in pares), total)
    unos_b = Fraction(sum(b for _, b in pares), total)
    esperado = unos_a * unos_b + (1 - unos_a) * (1 - unos_b)
    if esperado == 1:
        return None  # los dos ponen siempre la misma nota y la fórmula dividiría entre cero
    return float((observado - esperado) / (1 - esperado))


def emparejar(versiones: list[str], etiquetas: list[dict[str, str]]) -> dict[str, list[tuple[int, int]]]:
    """Para cada criterio, los pares (nota del juez, etiqueta a mano) de una misma conversación."""
    pares: dict[str, list[tuple[int, int]]] = {criterio: [] for criterio in CRITERIOS}
    for version in versiones:
        ruta = CARPETA_RESULTADOS / version / "juez.json"
        if not ruta.exists():
            continue
        del_juez = {e["escenario"]: e for e in leer_json(ruta)["evaluaciones"]}
        for fila in etiquetas:
            if fila["prompt"] == version and fila["escenario"] in del_juez:
                for criterio in CRITERIOS:
                    pares[criterio].append(
                        (del_juez[fila["escenario"]][criterio]["nota"], int(fila[criterio]))
                    )
    return pares


def calcular(pares: dict[str, list[tuple[int, int]]]) -> dict[str, Any]:
    por_criterio = {}
    for criterio, lista in pares.items():
        coincidencias = sum(a == b for a, b in lista)
        por_criterio[criterio] = {
            "conversaciones": len(lista),
            "coincidencias": coincidencias,
            "acuerdo": coincidencias / len(lista) if lista else None,
            "kappa": kappa_de_cohen(lista),
        }
    todos = [par for lista in pares.values() for par in lista]
    return {
        "conversaciones": len(pares[CRITERIOS[0]]),  # todos los criterios tienen las mismas
        "acuerdo": sum(a == b for a, b in todos) / len(todos) if todos else None,
        "por_criterio": por_criterio,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Acuerdo entre el juez y las etiquetas a mano")
    parser.add_argument(
        "--prompt", action="append", required=True, help="versión del prompt (se puede repetir)"
    )
    args = parser.parse_args(argv)
    resultado = calcular(emparejar(args.prompt, leer_etiquetas()))
    if not resultado["conversaciones"]:
        raise FaltaAlgo("No hay conversaciones con nota del juez y etiqueta a mano a la vez")
    escribir_json(CARPETA_RESULTADOS / "acuerdo.json", {"prompts": args.prompt, **resultado})
    print(
        f"Acuerdo total: {porcentaje(resultado['acuerdo'])} en {resultado['conversaciones']} conversaciones"
    )
    for criterio, datos in resultado["por_criterio"].items():
        kappa = "sin definir" if datos["kappa"] is None else f"{datos['kappa']:.2f}"
        print(f"  {criterio}: {datos['coincidencias']} de {datos['conversaciones']}, kappa {kappa}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
