"""Cómo se trocea la documentación, cómo se piden los embeddings y cómo se guarda una incidencia."""

import io
import json
import time

import construir_indice
from soporte import busqueda, incidencias
from soporte.troceado import trocear_pagina
from tests.conftest import embedding_falso

PAGINA = """# Roaming

> Tervalia es una empresa ficticia.

Texto de presentación.

## En la Unión Europea

Usas tu tarifa igual que en España.

## Fuera de la Unión Europea

Hay que activarlo en la app.
"""


def test_cada_apartado_es_un_fragmento():
    fragmentos = trocear_pagina(PAGINA, "roaming.md")
    assert [(f.pagina, f.seccion, f.texto) for f in fragmentos] == [
        ("Roaming", "General", "Texto de presentación."),
        ("Roaming", "En la Unión Europea", "Usas tu tarifa igual que en España."),
        ("Roaming", "Fuera de la Unión Europea", "Hay que activarlo en la app."),
    ]


def test_al_texto_que_se_busca_se_le_ponen_los_titulos_delante():
    ultimo = trocear_pagina(PAGINA, "roaming.md")[-1]
    assert ultimo.texto_para_buscar() == (
        "Roaming. Fuera de la Unión Europea.\nHay que activarlo en la app."
    )


def test_a_titan_se_le_pide_un_embedding_de_512_numeros(monkeypatch):
    class BedrockFalso:
        def invoke_model(self, modelId, body):
            assert modelId == "amazon.titan-embed-text-v2:0"
            assert json.loads(body) == {"inputText": "hola", "dimensions": 512, "normalize": True}
            return {"body": io.BytesIO(b'{"embedding": [0.6, 0.8]}')}

    monkeypatch.setattr(busqueda, "abrir_bedrock", BedrockFalso)
    assert busqueda.calcular_embedding("hola") == [0.6, 0.8]


def test_el_indice_que_se_construye_sirve_para_buscar(monkeypatch, tmp_path):
    ruta = tmp_path / "indice" / "indice.json"
    monkeypatch.setattr(construir_indice, "INDICE", ruta)
    monkeypatch.setattr(construir_indice, "calcular_embedding", embedding_falso)
    monkeypatch.setattr(busqueda, "calcular_embedding", embedding_falso)
    monkeypatch.setattr(busqueda, "INDICE", ruta)
    busqueda.abrir_indice.cache_clear()

    construir_indice.main()
    assert len(busqueda.abrir_indice()) == 103
    assert "roaming" in busqueda.buscar("¿Cuánto cuesta el roaming?")[0]["texto"].lower()
    busqueda.abrir_indice.cache_clear()


def test_si_el_numero_de_incidencia_esta_cogido_se_prueba_con_otro(tabla, monkeypatch):
    numeros = iter([11111, 11111, 22222])
    monkeypatch.setattr(incidencias.secrets, "randbelow", lambda maximo: next(numeros))
    primera = incidencias.guardar_incidencia("No va la fibra", "averia", "ana@example.com")
    segunda = incidencias.guardar_incidencia("No va el móvil", "averia", "luis@example.com")
    assert (primera, segunda) == ("INC-111111", "INC-122222")
    assert tabla.get_item(Key={"numero": primera})["Item"]["contacto"] == "ana@example.com"


def test_la_incidencia_caduca_a_los_90_dias(tabla):
    numero = incidencias.guardar_incidencia("No va la fibra", "averia", "ana@example.com")
    caduca = tabla.get_item(Key={"numero": numero})["Item"]["caduca"]
    assert round((int(caduca) - time.time()) / (24 * 3600)) == 90
