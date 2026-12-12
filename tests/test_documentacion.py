"""Comprobaciones sobre la documentación de la empresa ficticia y las preguntas de evaluación."""

from __future__ import annotations

import re

import pytest
import yaml

from soporte.texto import sin_tildes
from tests.ayudas import DOCS, RAIZ

PAGINAS = sorted(DOCS.glob("*.md"))
AVISO = "> Tervalia es una empresa ficticia."

# Temas que se dejan fuera a propósito para comprobar que el agente abre una incidencia en vez
# de inventarse la respuesta. Si alguno aparece en la documentación, la prueba deja de valer.
TEMAS_FUERA = [r"televisi", r"\bseguros?\b", r"plazos", r"financia", r"prepago", r"empresas\b", r"autonomo"]


def test_hay_entre_15_y_20_paginas():
    assert 15 <= len(PAGINAS) <= 20


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: p.name)
def test_cada_pagina_avisa_de_que_la_empresa_es_ficticia(pagina):
    lineas = pagina.read_text(encoding="utf-8").splitlines()

    assert lineas[0].startswith("# ")
    assert any(linea.startswith(AVISO) for linea in lineas[:4])


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: p.name)
def test_los_temas_excluidos_no_aparecen(pagina):
    texto = sin_tildes(pagina.read_text(encoding="utf-8").replace(AVISO, ""))

    for patron in TEMAS_FUERA:
        assert not re.search(patron, texto), f"{pagina.name} menciona un tema excluido: {patron}"


def test_no_hay_rastro_de_empresas_ni_dominios_reales():
    for pagina in PAGINAS:
        texto = pagina.read_text(encoding="utf-8").lower()
        assert "tonystam" not in texto
        dominios = re.findall(r"[a-z0-9.-]+\.(?:com|es|net|org)\b", texto)
        assert dominios == [], f"{pagina.name} tiene dominios reales: {dominios}"


def test_las_direcciones_de_la_empresa_son_de_ejemplo():
    for pagina in PAGINAS:
        for dominio in re.findall(r"\b[a-z0-9-]+\.example\b", pagina.read_text(encoding="utf-8")):
            assert dominio == "tervalia.example"


def test_las_preguntas_de_busqueda_apuntan_a_paginas_que_existen():
    preguntas = yaml.safe_load((RAIZ / "evaluacion" / "preguntas_busqueda.yaml").read_text(encoding="utf-8"))
    nombres = {p.stem for p in PAGINAS}

    assert len(preguntas["con_respuesta"]) == 20
    assert len(preguntas["sin_respuesta"]) == 5
    assert all(p["pagina"] in nombres for p in preguntas["con_respuesta"])


def test_las_preguntas_sin_respuesta_tratan_temas_excluidos():
    preguntas = yaml.safe_load((RAIZ / "evaluacion" / "preguntas_busqueda.yaml").read_text(encoding="utf-8"))
    excluidos = TEMAS_FUERA + [r"negocio", r"asegur"]

    for pregunta in preguntas["sin_respuesta"]:
        assert any(re.search(p, sin_tildes(pregunta)) for p in excluidos), pregunta
