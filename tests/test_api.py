from __future__ import annotations

import base64
import json

import pytest

from soporte import app as modulo_app
from soporte import embeddings as modulo_embeddings
from soporte import incidencias as modulo_incidencias
from soporte.app import Aplicacion, crear_aplicacion, lambda_handler
from soporte.busqueda import BuscadorPalabras, BuscadorSemantico, Resultado
from soporte.configuracion import Configuracion
from soporte.incidencias import IncidenciasDynamo, IncidenciasEnMemoria
from soporte.indice import Indice, guardar_indice
from tests.ayudas import CLAVE, cuerpo_de, evento
from tests.falsos import BuscadorFalso

INCIDENCIA = {
    "resumen": "El router tiene la luz LOS en rojo desde esta mañana",
    "categoria": "averia",
    "contacto": "cliente.prueba@example.com",
}


@pytest.fixture
def buscador(fragmentos):
    return BuscadorFalso([Resultado(f, 0.9 - i * 0.1) for i, f in enumerate(fragmentos)])


@pytest.fixture
def incidencias():
    return IncidenciasEnMemoria()


@pytest.fixture
def aplicacion(buscador, incidencias):
    return Aplicacion(buscador, incidencias, CLAVE)


# Direcciones y métodos


def test_salud_responde_ok_sin_cabecera(aplicacion):
    respuesta = aplicacion.manejar(evento("GET", "/salud", clave=None))

    assert respuesta["statusCode"] == 200
    assert cuerpo_de(respuesta) == {"estado": "ok"}
    assert respuesta["headers"]["content-type"].startswith("application/json")


def test_salud_solo_admite_get(aplicacion):
    assert aplicacion.manejar(evento("POST", "/salud"))["statusCode"] == 405


def test_una_direccion_que_no_existe_da_404(aplicacion):
    assert aplicacion.manejar(evento("POST", "/otra"))["statusCode"] == 404


def test_buscar_con_get_da_405(aplicacion):
    assert aplicacion.manejar(evento("GET", "/buscar"))["statusCode"] == 405


# La cabecera secreta


@pytest.mark.parametrize("clave", [None, "", "otra-clave", CLAVE + "x"])
def test_sin_la_cabecera_correcta_se_rechaza_sin_buscar(aplicacion, buscador, clave):
    respuesta = aplicacion.manejar(evento("POST", "/buscar", {"pregunta": "¿cuánto cuesta?"}, clave=clave))

    assert respuesta["statusCode"] == 401
    assert buscador.preguntas == []


def test_sin_la_cabecera_correcta_no_se_lee_ni_el_cuerpo(aplicacion):
    # Un cuerpo que no es JSON daría 400 si se leyera. Como falta la clave, da 401 antes.
    respuesta = aplicacion.manejar(evento("POST", "/incidencias", "esto no es json", clave=None))

    assert respuesta["statusCode"] == 401


def test_sin_la_cabecera_correcta_no_se_guarda_ninguna_incidencia(aplicacion, incidencias):
    aplicacion.manejar(evento("POST", "/incidencias", INCIDENCIA, clave="mala"))

    assert incidencias.guardadas == {}


def test_si_no_hay_clave_configurada_se_rechaza_todo(buscador, incidencias):
    aplicacion = Aplicacion(buscador, incidencias, clave="")

    assert aplicacion.manejar(evento("POST", "/buscar", {"pregunta": "hola"}, clave=""))["statusCode"] == 401


# /buscar


def test_buscar_devuelve_tres_fragmentos_con_su_pagina(aplicacion, buscador):
    respuesta = aplicacion.manejar(evento("POST", "/buscar", {"pregunta": "  ¿Cuánto   cuesta la fibra?  "}))

    assert respuesta["statusCode"] == 200
    fragmentos = cuerpo_de(respuesta)["fragmentos"]
    assert len(fragmentos) == 3
    assert fragmentos[0] == {
        "pagina": "Tarifas de fibra",
        "seccion": "Precios",
        "texto": "La Fibra 600 Mb cuesta 29 € al mes.",
        "parecido": 0.9,
    }
    # La pregunta llega al buscador sin los espacios que sobraban.
    assert buscador.preguntas == ["¿Cuánto cuesta la fibra?"]


def test_buscar_aplica_el_umbral_de_parecido(buscador, incidencias):
    aplicacion = Aplicacion(buscador, incidencias, CLAVE, umbral=0.95)

    cuerpo = cuerpo_de(aplicacion.manejar(evento("POST", "/buscar", {"pregunta": "televisión"})))

    assert cuerpo["fragmentos"] == []
    assert "no tiene información" in cuerpo["mensaje"]


def test_si_falla_la_busqueda_responde_502_sin_dar_detalles(incidencias):
    aplicacion = Aplicacion(BuscadorFalso(error=RuntimeError("Bedrock no responde")), incidencias, CLAVE)

    respuesta = aplicacion.manejar(evento("POST", "/buscar", {"pregunta": "precio"}))

    assert respuesta["statusCode"] == 502
    assert "Bedrock" not in respuesta["body"]


@pytest.mark.parametrize(
    ("cuerpo", "campo"),
    [
        ({}, "pregunta"),
        ({"pregunta": 42}, "pregunta"),
        ({"pregunta": "a"}, "pregunta"),
        ({"pregunta": "x" * 301}, "pregunta"),
        ({"pregunta": "precio", "extra": 1}, "extra"),
    ],
)
def test_buscar_valida_la_pregunta(aplicacion, buscador, cuerpo, campo):
    respuesta = aplicacion.manejar(evento("POST", "/buscar", cuerpo))

    assert respuesta["statusCode"] == 400
    assert cuerpo_de(respuesta)["campo"] == campo
    assert buscador.preguntas == []


# El cuerpo de la petición


@pytest.mark.parametrize("cuerpo", ["", "   ", "no es json", "[1, 2]", '"texto"'])
def test_el_cuerpo_tiene_que_ser_un_objeto_json(aplicacion, cuerpo):
    respuesta = aplicacion.manejar(evento("POST", "/buscar", cuerpo))

    assert respuesta["statusCode"] == 400
    assert cuerpo_de(respuesta)["error"] == "El cuerpo tiene que ser un objeto JSON"


def test_un_cuerpo_demasiado_grande_da_413(aplicacion):
    assert aplicacion.manejar(evento("POST", "/buscar", {"pregunta": "x" * 5000}))["statusCode"] == 413


def test_acepta_el_cuerpo_en_base64(aplicacion):
    codificado = base64.b64encode(json.dumps({"pregunta": "precio de la fibra"}).encode()).decode()

    respuesta = aplicacion.manejar(evento("POST", "/buscar", codificado, isBase64Encoded=True))

    assert respuesta["statusCode"] == 200


def test_rechaza_un_base64_mal_formado(aplicacion):
    assert aplicacion.manejar(evento("POST", "/buscar", "abc", isBase64Encoded=True))["statusCode"] == 400


# /incidencias


def test_abrir_incidencia_devuelve_el_numero(aplicacion, incidencias):
    respuesta = aplicacion.manejar(evento("POST", "/incidencias", INCIDENCIA))

    assert respuesta["statusCode"] == 201
    numero = cuerpo_de(respuesta)["numero"]
    assert incidencias.guardadas[numero].categoria == "averia"


@pytest.mark.parametrize(
    ("contacto", "guardado"),
    [
        ("Cliente.Prueba@Example.com", "cliente.prueba@example.com"),
        ("600 12 34 56", "600123456"),
        ("+34 600.12.34.56", "+34600123456"),
    ],
)
def test_el_contacto_se_guarda_normalizado(aplicacion, incidencias, contacto, guardado):
    respuesta = aplicacion.manejar(evento("POST", "/incidencias", {**INCIDENCIA, "contacto": contacto}))

    assert incidencias.guardadas[cuerpo_de(respuesta)["numero"]].contacto == guardado


@pytest.mark.parametrize(
    ("cambio", "campo"),
    [
        ({"categoria": "television"}, "categoria"),
        ({"contacto": "llamadme mañana"}, "contacto"),
        ({"contacto": "correo@mal"}, "contacto"),
        ({"resumen": "corto"}, "resumen"),
        ({"resumen": "x" * 1001}, "resumen"),
        ({"prioridad": "alta"}, "prioridad"),
    ],
)
def test_abrir_incidencia_valida_los_datos(aplicacion, incidencias, cambio, campo):
    respuesta = aplicacion.manejar(evento("POST", "/incidencias", {**INCIDENCIA, **cambio}))

    assert respuesta["statusCode"] == 400
    assert cuerpo_de(respuesta)["campo"] == campo
    assert incidencias.guardadas == {}


def test_la_categoria_admite_mayusculas(aplicacion):
    respuesta = aplicacion.manejar(evento("POST", "/incidencias", {**INCIDENCIA, "categoria": "Averia"}))

    assert respuesta["statusCode"] == 201


def test_si_falla_dynamodb_responde_502(buscador):
    class RepositorioRoto:
        def guardar(self, incidencia):
            raise RuntimeError("DynamoDB no responde")

    aplicacion = Aplicacion(buscador, RepositorioRoto(), CLAVE)

    assert aplicacion.manejar(evento("POST", "/incidencias", INCIDENCIA))["statusCode"] == 502


def test_el_registro_no_guarda_los_datos_de_contacto(aplicacion, caplog):
    with caplog.at_level("INFO", logger="soporte"):
        aplicacion.manejar(evento("POST", "/incidencias", INCIDENCIA))

    assert "POST /incidencias -> 201" in caplog.text
    assert "example.com" not in caplog.text


# Montaje de la aplicación en Lambda


def test_la_configuracion_se_lee_del_entorno(tmp_path):
    config = Configuracion.desde_entorno(
        {
            "CABECERA_SECRETA": CLAVE,
            "TABLA_INCIDENCIAS": "tabla",
            "MODO_BUSQUEDA": "palabras",
            "RUTA_INDICE": str(tmp_path / "i.json"),
            "DIAS_CONSERVACION": "30",
            "UMBRAL_PARECIDO": "0.4",
        }
    )

    assert config == Configuracion(CLAVE, "tabla", "palabras", tmp_path / "i.json", 30, 0.4)


def test_crear_aplicacion_con_palabras_y_sin_tabla(tmp_path, fragmentos):
    guardar_indice(tmp_path / "indice.json", Indice(fragmentos))
    config = Configuracion(clave=CLAVE, modo_busqueda="palabras", ruta_indice=tmp_path / "indice.json")

    aplicacion = crear_aplicacion(config)

    assert isinstance(aplicacion._buscador, BuscadorPalabras)
    assert isinstance(aplicacion._incidencias, IncidenciasEnMemoria)


def test_crear_aplicacion_con_embeddings_y_tabla(tmp_path, fragmentos, monkeypatch):
    # Los clientes de boto3 se sustituyen para no depender de credenciales ni de red.
    monkeypatch.setattr(modulo_embeddings.boto3, "client", lambda servicio: "cliente")
    recurso = type("RecursoFalso", (), {"Table": str})()  # Table(nombre) devuelve el nombre, sin más
    monkeypatch.setattr(modulo_incidencias.boto3, "resource", lambda servicio: recurso)
    vectores = [[1.0, 0.0] for _ in fragmentos]
    guardar_indice(tmp_path / "indice.json", Indice(fragmentos, vectores, "amazon.titan-embed-text-v2:0", 2))
    config = Configuracion(clave=CLAVE, tabla="incidencias", ruta_indice=tmp_path / "indice.json")

    aplicacion = crear_aplicacion(config)

    assert isinstance(aplicacion._buscador, BuscadorSemantico)
    assert isinstance(aplicacion._incidencias, IncidenciasDynamo)


def test_lambda_handler_monta_la_aplicacion_una_sola_vez(tmp_path, fragmentos, monkeypatch):
    guardar_indice(tmp_path / "indice.json", Indice(fragmentos))
    monkeypatch.setattr(modulo_app, "_aplicacion", None)
    monkeypatch.setenv("CABECERA_SECRETA", CLAVE)
    monkeypatch.setenv("MODO_BUSQUEDA", "palabras")
    monkeypatch.setenv("RUTA_INDICE", str(tmp_path / "indice.json"))
    monkeypatch.delenv("TABLA_INCIDENCIAS", raising=False)

    primera = lambda_handler(evento("POST", "/buscar", {"pregunta": "precio de la fibra"}), None)
    montada = modulo_app._aplicacion
    lambda_handler(evento("GET", "/salud"), None)

    assert primera["statusCode"] == 200
    assert cuerpo_de(primera)["fragmentos"][0]["pagina"] == "Tarifas de fibra"
    assert modulo_app._aplicacion is montada
