"""La documentación de la empresa inventada y las preguntas con las que se mide la búsqueda."""

import re

import pytest
import yaml

from evaluacion.comun import EVALUACION, RAIZ
from soporte.troceado import trocear_carpeta

PAGINAS = sorted((RAIZ / "docs_empresa").glob("*.md"))

# Temas que faltan a propósito, para ver si el agente dice que no lo sabe en vez de inventárselo.
# Si alguno aparece en la documentación, esas pruebas dejan de valer
TEMAS_QUE_FALTAN = r"televisi|\bseguros?\b|plazos|financia|prepago|empresas\b|autónomo"


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda pagina: pagina.stem)
def test_cada_pagina_avisa_de_que_la_empresa_es_inventada(pagina):
    lineas = pagina.read_text(encoding="utf-8").splitlines()
    assert lineas[0].startswith("# ")
    assert lineas[2].startswith("> Tervalia es una empresa ficticia.")


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda pagina: pagina.stem)
def test_los_temas_que_faltan_a_proposito_no_aparecen(pagina):
    assert not re.search(TEMAS_QUE_FALTAN, pagina.read_text(encoding="utf-8").lower())


def test_todas_las_direcciones_son_inventadas():
    # .example es una terminación reservada para ejemplos: nunca lleva a una web de verdad
    texto = " ".join(pagina.read_text(encoding="utf-8") for pagina in PAGINAS)
    assert set(re.findall(r"[\w-]+\.(?:com|es|net|org|example)\b", texto)) == {"tervalia.example"}


def test_las_respuestas_de_las_60_preguntas_existen():
    preguntas = yaml.safe_load((EVALUACION / "preguntas_busqueda.yaml").read_text(encoding="utf-8"))
    fragmentos = trocear_carpeta(RAIZ / "docs_empresa")
    titulos = {f"{fragmento.pagina} › {fragmento.seccion}" for fragmento in fragmentos}
    respuestas = {titulo for pregunta in preguntas for titulo in pregunta["respuesta"]}
    assert len(preguntas) == 60
    assert respuestas <= titulos
    # Hay preguntas de todas las páginas
    assert {titulo.split(" › ")[0] for titulo in respuestas} == {f.pagina for f in fragmentos}
