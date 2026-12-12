"""La configuración del agente tiene que cuadrar con la API: mismos campos, categorías y cabecera."""

from __future__ import annotations

import json
import re

import pytest

from agente import preparar
from evaluacion.comun import CARPETA_AGENTE, herramientas, leer_json, ruta_config_agente, texto_prompt
from soporte.app import CABECERA
from soporte.incidencias import CATEGORIAS
from soporte.validacion import LIMITES

CONFIGS = {leer_json(ruta)["name"]: leer_json(ruta) for ruta, _ in herramientas()}


def test_hay_dos_herramientas_de_tipo_webhook():
    assert set(CONFIGS) == {"buscar_documentacion", "abrir_incidencia"}
    assert all(c["type"] == "webhook" and c["api_schema"]["method"] == "POST" for c in CONFIGS.values())


@pytest.mark.parametrize(
    ("nombre", "ruta"), [("buscar_documentacion", "/buscar"), ("abrir_incidencia", "/incidencias")]
)
def test_cada_herramienta_llama_a_su_direccion_con_la_cabecera_secreta(nombre, ruta):
    esquema = CONFIGS[nombre]["api_schema"]

    assert esquema["url"].endswith(ruta)
    assert [c.lower() for c in esquema["request_headers"]] == [CABECERA]
    valor = next(iter(esquema["request_headers"].values()))
    assert set(valor) == {"secret_id"}, "la cabecera tiene que ir como secreto, nunca con el valor escrito"


def test_los_campos_de_las_herramientas_son_los_que_valida_la_api():
    buscar = CONFIGS["buscar_documentacion"]["api_schema"]["request_body_schema"]
    abrir = CONFIGS["abrir_incidencia"]["api_schema"]["request_body_schema"]

    assert set(buscar["properties"]) == set(buscar["required"]) == {"pregunta"}
    assert set(abrir["properties"]) == set(abrir["required"]) == {"resumen", "categoria", "contacto"}
    assert tuple(abrir["properties"]["categoria"]["enum"]) == CATEGORIAS


def test_las_descripciones_dicen_los_limites_de_la_api():
    buscar = CONFIGS["buscar_documentacion"]["api_schema"]["request_body_schema"]["properties"]
    abrir = CONFIGS["abrir_incidencia"]["api_schema"]["request_body_schema"]["properties"]
    minimo, maximo = LIMITES["pregunta"]

    assert f"entre {minimo} y {maximo} caracteres" in buscar["pregunta"]["description"]
    assert "Entre {} y {} caracteres".format(*LIMITES["resumen"]) in abrir["resumen"]["description"]
    for propiedad in [*buscar.values(), *abrir.values()]:
        assert len(propiedad["description"]) > 40


def test_la_configuracion_del_agente_protege_la_cuota():
    agente = leer_json(ruta_config_agente())

    assert agente["conversation_config"]["agent"]["language"] == "es"
    assert agente["conversation_config"]["conversation"]["max_duration_seconds"] <= 300
    assert agente["platform_settings"]["auth"]["enable_auth"] is True
    assert agente["platform_settings"]["call_limits"]["daily_limit"] <= 20


def test_el_prompt_de_la_configuracion_es_el_de_su_version():
    agente = leer_json(ruta_config_agente())
    (etiqueta,) = [e for e in agente["tags"] if e.startswith("prompt-")]

    assert agente["conversation_config"]["agent"]["prompt"]["prompt"] == texto_prompt(
        etiqueta[len("prompt-") :]
    )


def test_cada_version_del_prompt_tiene_su_entrada_en_cambios():
    cambios = (CARPETA_AGENTE / "CAMBIOS.md").read_text(encoding="utf-8")
    versiones = [p.stem for p in (CARPETA_AGENTE / "prompts").glob("v*.md")]

    assert "v1" in versiones
    for version in versiones:
        assert re.search(rf"^## {version}\b", cambios, re.MULTILINE), f"falta {version} en CAMBIOS.md"


def test_el_prompt_nombra_las_dos_herramientas():
    for version in (p.stem for p in (CARPETA_AGENTE / "prompts").glob("v*.md")):
        texto = texto_prompt(version)
        assert "buscar_documentacion" in texto and "abrir_incidencia" in texto


def test_poner_prompt_cambia_el_texto_y_la_etiqueta():
    config = {"conversation_config": {"agent": {"prompt": {"prompt": ""}}}, "tags": ["tervalia", "prompt-v0"]}

    preparar.poner_prompt(config, "v1")

    assert config["conversation_config"]["agent"]["prompt"]["prompt"] == texto_prompt("v1")
    assert config["tags"] == ["tervalia", "prompt-v1"]


def test_poner_conexion_no_duplica_barras_ni_escribe_la_clave():
    config = json.loads(json.dumps(CONFIGS["abrir_incidencia"]))

    preparar.poner_conexion(config, "https://abc.lambda-url.eu-central-1.on.aws/", "sec_123")

    assert config["api_schema"]["url"] == "https://abc.lambda-url.eu-central-1.on.aws/incidencias"
    assert config["api_schema"]["request_headers"] == {"X-Clave-Agente": {"secret_id": "sec_123"}}


def test_poner_herramientas_respeta_el_orden_y_dice_las_que_faltan():
    config = {"conversation_config": {"agent": {"prompt": {"tool_ids": []}}}}

    faltan = preparar.poner_herramientas(config, {"abrir_incidencia": "tool_2"})

    assert config["conversation_config"]["agent"]["prompt"]["tool_ids"] == ["tool_2"]
    assert faltan == ["buscar_documentacion"]


class ClienteFalso:
    def __init__(self, secretos):
        self._secretos = secretos
        self.creados = []

    def secretos(self):
        return self._secretos

    def crear_secreto(self, nombre, valor):
        self.creados.append((nombre, valor))
        return "sec_nuevo"


def test_el_secreto_se_reutiliza_si_ya_existe():
    cliente = ClienteFalso([{"name": preparar.NOMBRE_SECRETO, "secret_id": "sec_viejo"}])

    assert preparar.asegurar_secreto(cliente, "x" * 32) == "sec_viejo"
    assert cliente.creados == []


def test_el_secreto_se_crea_si_no_existe():
    cliente = ClienteFalso([{"name": "otro", "secret_id": "sec_otro"}])

    assert preparar.asegurar_secreto(cliente, "x" * 32) == "sec_nuevo"
    assert cliente.creados == [(preparar.NOMBRE_SECRETO, "x" * 32)]
