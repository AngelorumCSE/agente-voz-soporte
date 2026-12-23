"""Lo que cuenta el README tiene que ser verdad: las cifras salen de los resultados guardados y los
enlaces llevan a archivos que existen."""

import re

import pytest

from evaluacion.comun import RAIZ, RESULTADOS, leer_json

README = (RAIZ / "README.md").read_text(encoding="utf-8")
TEXTOS = [RAIZ / "README.md", RAIZ / "agente" / "CAMBIOS.md", *(RAIZ / "docs").glob("*.md")]


@pytest.mark.parametrize("busqueda", ["palabras", "titan", "bge-m3"])
def test_los_aciertos_de_cada_busqueda(busqueda):
    resultado = leer_json(RESULTADOS / "busqueda.json")[busqueda]
    assert f"{resultado['entre_las_tres_primeras']} de {resultado['preguntas']}" in README


def test_las_llamadas_superadas():
    pruebas = leer_json(RESULTADOS / "v1" / "pruebas.json")
    simulaciones = [pruebas[nombre] for nombre in pruebas if nombre.endswith("_simulacion")]
    superadas, falladas = simulaciones.count("superada"), simulaciones.count("fallada")
    assert f"superó {superadas} de {superadas + falladas}" in README


@pytest.mark.parametrize("texto", TEXTOS, ids=lambda ruta: ruta.name)
def test_los_enlaces_y_las_imagenes_existen(texto):
    # [texto](archivo), src="archivo" y srcset="archivo"
    patron = r"""(?:\]\(|src(?:set)?=")(?!http|#)([^)"#]+)"""
    for ruta in re.findall(patron, texto.read_text(encoding="utf-8")):
        assert (texto.parent / ruta).exists(), ruta
