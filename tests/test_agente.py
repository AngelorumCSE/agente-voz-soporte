"""La configuración del agente de ElevenLabs tiene que cuadrar con la API y con los prompts."""

import pytest

from evaluacion import crear_pruebas
from evaluacion.comun import AGENTE, ids_herramientas, leer_escenarios, leer_json, leer_prompt
from soporte.validacion import CATEGORIAS, LIMITES

CONFIGURACION = leer_json(AGENTE / "agent_configs" / "asistente_tervalia.json")
BUSCAR = leer_json(AGENTE / "tool_configs" / "buscar_documentacion.json")["api_schema"]
ABRIR = leer_json(AGENTE / "tool_configs" / "abrir_incidencia.json")["api_schema"]


def test_cada_herramienta_llama_a_su_direccion():
    assert BUSCAR["url"].endswith("/buscar")
    assert ABRIR["url"].endswith("/incidencias")


@pytest.mark.parametrize("herramienta", [BUSCAR, ABRIR], ids=["buscar", "abrir"])
def test_la_clave_no_esta_escrita_en_la_configuracion(herramienta):
    # Solo va el identificador del secreto. El valor lo guarda ElevenLabs
    assert set(herramienta["request_headers"]["X-Clave-Agente"]) == {"secret_id"}


def test_las_herramientas_piden_los_datos_que_revisa_la_api():
    buscar = BUSCAR["request_body_schema"]["properties"]
    abrir = ABRIR["request_body_schema"]["properties"]
    assert set(buscar) == {"pregunta"}
    assert set(abrir) == {"resumen", "categoria", "contacto"}
    assert tuple(abrir["categoria"]["enum"]) == CATEGORIAS
    assert (
        "entre {} y {} caracteres".format(*LIMITES["pregunta"]) in buscar["pregunta"]["description"]
    )
    assert "Entre {} y {} caracteres".format(*LIMITES["resumen"]) in abrir["resumen"]["description"]


def test_el_agente_no_puede_gastar_toda_la_cuota():
    ajustes = CONFIGURACION["platform_settings"]
    assert ajustes["auth"]["enable_auth"] is True  # no se le puede llamar solo con su identificador
    assert ajustes["call_limits"]["daily_limit"] <= 20
    assert CONFIGURACION["conversation_config"]["conversation"]["max_duration_seconds"] <= 300


def test_el_prompt_del_agente_es_el_de_la_version_que_dice():
    version = CONFIGURACION["tags"][1].removeprefix("prompt-")
    prompt = CONFIGURACION["conversation_config"]["agent"]["prompt"]
    assert prompt["prompt"] == leer_prompt(version)
    assert prompt["tool_ids"] == list(ids_herramientas().values())


@pytest.mark.parametrize("escenario", leer_escenarios(), ids=lambda escenario: escenario["id"])
def test_las_pruebas_guardadas_son_las_de_los_escenarios(escenario):
    # Si cambia un escenario hay que repetir «python -m evaluacion.crear_pruebas»
    ids = ids_herramientas()
    guardada = AGENTE / "test_configs" / f"{escenario['id']}_simulacion.json"
    assert leer_json(guardada) == crear_pruebas.simulacion(escenario, ids)
    if "herramienta" in escenario:
        guardada = AGENTE / "test_configs" / f"{escenario['id']}_herramienta.json"
        assert leer_json(guardada) == crear_pruebas.herramienta(escenario, ids)
    if "respuesta" in escenario:
        guardada = AGENTE / "test_configs" / f"{escenario['id']}_respuesta.json"
        assert leer_json(guardada) == crear_pruebas.respuesta(escenario)
