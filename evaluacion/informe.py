"""Junta las cifras de la evaluación: el prompt v1 frente al v2, la búsqueda y el acuerdo del juez.

    python -m evaluacion.informe            # escribe evaluacion/resultados/informe.md
    python -m evaluacion.informe --readme   # y además actualiza el apartado de resultados del README

Solo usa lo que hay en evaluacion/resultados. Lo que todavía no se ha medido sale como
«pendiente», nunca como una cifra. El acuerdo del juez con las etiquetas hechas a mano solo
sale cuando hay etiquetas, porque ese paso es opcional.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path
from typing import Any

from evaluacion.comun import CARPETA_RESULTADOS, EVALUADAS, RAIZ, leer_json, porcentaje
from evaluacion.juez import CRITERIOS

# El README tiene estas dos marcas. Con --readme se sustituye lo que hay entre ellas.
MARCA_INICIO = "<!-- resultados:inicio -->"
MARCA_FIN = "<!-- resultados:fin -->"
PENDIENTE = "pendiente"
LINEA_PRUEBAS_PENDIENTES = (
    f"- Pruebas del agente en ElevenLabs y notas del juez, con el prompt v1 y el v2: {PENDIENTE}."
)

# Por qué una prueba no llegó a evaluar al agente. Lo apunta lanzar_pruebas en «estado».
MOTIVOS = {
    "error_de_prueba": "por un error en cómo estaban escritas",
    "sin_creditos": "por falta de cuota en ElevenLabs",
}

FILAS_PRUEBAS = [
    ("simulacion", "Pruebas de simulación superadas"),
    ("herramienta", "Pruebas de herramienta superadas"),
    ("respuesta", "Pruebas de la siguiente respuesta superadas"),
]
# (criterio, nota que cuenta como buena, título de la fila). En «inventa» lo bueno es el 0.
FILAS_JUEZ = [
    ("apoyo", 1, "Juez: se apoya en la documentación"),
    ("inventa", 0, "Juez: no inventa datos"),
    ("escala", 1, "Juez: escala cuando toca"),
]


def _leer(ruta: Path) -> Any:
    """El JSON del archivo, o None si todavía no existe."""
    return leer_json(ruta) if ruta.exists() else None


def versiones(carpeta: Path) -> list[str]:
    """Las carpetas v1, v2... que hay en resultados, en orden numérico (v10 va después de v9)."""
    encontradas = [p.name for p in carpeta.glob("v*") if p.is_dir() and re.fullmatch(r"v\d+", p.name)]
    return sorted(encontradas, key=lambda version: int(version[1:]))


def celda_pruebas(carpeta: Path, tipo: str) -> str:
    """«13 de 15»: las pruebas de ese tipo superadas, de las que llegaron a evaluar al agente."""
    datos = _leer(carpeta / "pruebas.json")
    del_tipo = [p for p in datos["pruebas"] if p["tipo"] == tipo] if datos else []
    evaluadas = [p for p in del_tipo if p["estado"] in EVALUADAS]
    if not evaluadas:
        return PENDIENTE
    celda = f"{sum(p['estado'] == 'passed' for p in evaluadas)} de {len(evaluadas)}"
    if len(evaluadas) < len(del_tipo):
        celda += f" ({len(del_tipo) - len(evaluadas)} sin evaluar)"
    return celda


def celda_juez(carpeta: Path, criterio: str, buena: int) -> str:
    """«16 de 18»: las conversaciones en las que el juez puso la nota buena en ese criterio."""
    datos = _leer(carpeta / "juez.json")
    if not datos or not datos["evaluaciones"]:
        return PENDIENTE
    notas = [e[criterio]["nota"] for e in datos["evaluaciones"]]
    return f"{sum(nota == buena for nota in notas)} de {len(notas)}"


def hay_resultados(carpeta: Path) -> bool:
    """Si alguna versión del prompt tiene ya pruebas de ElevenLabs o notas del juez."""
    return any(
        (carpeta / version / archivo).exists()
        for version in versiones(carpeta)
        for archivo in ("pruebas.json", "juez.json")
    )


def tabla(carpeta: Path) -> str:
    # Siempre hay al menos dos columnas, para que se vea con qué se compara: sin resultados, v1 y
    # v2; con solo v1, v1 y v2 pendiente.
    columnas = versiones(carpeta) or ["v1"]
    if len(columnas) == 1:
        columnas.append(f"v{int(columnas[0][1:]) + 1}")

    lineas = ["| | " + " | ".join(f"Prompt {v}" for v in columnas) + " |", "|---|" + "---|" * len(columnas)]
    for tipo, titulo in FILAS_PRUEBAS:
        celdas = [celda_pruebas(carpeta / v, tipo) for v in columnas]
        lineas.append(f"| {titulo} | " + " | ".join(celdas) + " |")
    for criterio, buena, titulo in FILAS_JUEZ:
        celdas = [celda_juez(carpeta / v, criterio, buena) for v in columnas]
        lineas.append(f"| {titulo} | " + " | ".join(celdas) + " |")
    return "\n".join(lineas)


def lineas_busqueda(carpeta: Path) -> list[str]:
    """Una línea por cada medida de la búsqueda que exista (palabras, embeddings, api, chat)."""
    lineas = []
    for modo in ("palabras", "embeddings", "api", "chat"):
        datos = _leer(carpeta / f"busqueda_{modo}.json")
        if datos:
            lineas.append(
                f"- {datos['descripcion']}: la página correcta sale entre los tres primeros fragmentos "
                f"en {datos['aciertos']} de {datos['total']} preguntas."
            )
    if not any((carpeta / f"busqueda_{modo}.json").exists() for modo in ("embeddings", "api")):
        lineas.append(f"- Búsqueda con embeddings de Titan, en la API desplegada: {PENDIENTE}.")
    return lineas


def lineas_sin_evaluar(carpeta: Path) -> list[str]:
    """Una línea por versión con las pruebas que no llegaron a evaluar al agente, y por qué."""
    lineas = []
    for version in versiones(carpeta):
        datos = _leer(carpeta / version / "pruebas.json") or {"pruebas": []}
        cuenta = Counter(p["estado"] for p in datos["pruebas"] if p["estado"] in MOTIVOS)
        if cuenta:
            motivos = " y ".join(f"{n} {MOTIVOS[estado]}" for estado, n in sorted(cuenta.items()))
            lineas.append(f"- Pruebas sin evaluar con el prompt {version}: {motivos}.")
    return lineas


def lineas_acuerdo(carpeta: Path) -> list[str]:
    """La línea del acuerdo del juez con las etiquetas hechas a mano, o ninguna si no las hay."""
    datos = _leer(carpeta / "acuerdo.json")
    if not datos or datos.get("acuerdo") is None:
        return []
    kappas = []
    for criterio in CRITERIOS:
        kappa = datos["por_criterio"][criterio]["kappa"]
        kappas.append(f"{criterio} {'sin definir' if kappa is None else f'{kappa:.2f}'}")
    return [
        f"- Acuerdo del juez con las etiquetas hechas a mano: {porcentaje(datos['acuerdo'])} en "
        f"{datos['conversaciones']} conversaciones (kappa de Cohen: {', '.join(kappas)})."
    ]


def construir(carpeta: Path = CARPETA_RESULTADOS) -> str:
    busqueda = lineas_busqueda(carpeta)
    if not hay_resultados(carpeta):
        # Una tabla en la que todo dice «pendiente» no aporta nada: basta una línea, y lo que
        # ya está medido va primero.
        return "\n".join([*busqueda, LINEA_PRUEBAS_PENDIENTES, *lineas_acuerdo(carpeta)])
    return "\n".join([tabla(carpeta), "", *busqueda, *lineas_sin_evaluar(carpeta), *lineas_acuerdo(carpeta)])


def actualizar_readme(contenido: str, ruta: Path = RAIZ / "README.md") -> None:
    texto = ruta.read_text(encoding="utf-8")
    patron = re.compile(re.escape(MARCA_INICIO) + ".*?" + re.escape(MARCA_FIN), re.DOTALL)
    if not patron.search(texto):
        raise ValueError(f"El README no tiene las marcas {MARCA_INICIO} y {MARCA_FIN}")
    nuevo = f"{MARCA_INICIO}\n{contenido}\n{MARCA_FIN}"
    # Se pasa una función y no el texto: así una barra invertida del contenido no se interpreta.
    ruta.write_text(patron.sub(lambda _: nuevo, texto), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Informe de la evaluación")
    parser.add_argument("--readme", action="store_true", help="actualiza también el apartado del README")
    args = parser.parse_args(argv)
    contenido = construir()
    (CARPETA_RESULTADOS / "informe.md").write_text(f"# Resultados\n\n{contenido}\n", encoding="utf-8")
    if args.readme:
        actualizar_readme(contenido)
    print(contenido)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
