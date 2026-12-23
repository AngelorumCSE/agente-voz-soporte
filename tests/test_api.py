"""La API: quién puede llamarla, qué contesta y qué pasa cuando los datos no valen."""

import base64

import pytest
from botocore.exceptions import ClientError

from soporte import app

INCIDENCIA = {
    "resumen": "El router tiene la luz LOS en rojo desde esta mañana",
    "categoria": "averia",
    "contacto": "cliente@example.com",
}


def test_salud_no_pide_clave(llamar):
    assert llamar("GET", "/salud", clave=None) == (200, {"estado": "ok"})


@pytest.mark.parametrize("peticion", [("POST", "/otra"), ("GET", "/buscar"), ("POST", "/salud")])
def test_lo_que_no_existe_da_404(llamar, peticion):
    assert llamar(*peticion)[0] == 404


@pytest.mark.parametrize("clave", [None, "", "otra-clave"])
def test_sin_la_clave_correcta_no_se_guarda_nada(llamar, tabla, clave):
    assert llamar("POST", "/incidencias", INCIDENCIA, clave=clave)[0] == 401
    assert tabla.scan()["Items"] == []


def test_buscar_devuelve_tres_fragmentos_con_el_mas_parecido_delante(llamar):
    estado, datos = llamar("POST", "/buscar", {"pregunta": "¿Cómo cambio la clave del wifi?"})
    assert estado == 200
    assert len(datos["fragmentos"]) == 3
    assert datos["fragmentos"][0] == {
        "pagina": "Router",
        "seccion": "Contraseña",
        "texto": "La clave del wifi se cambia aquí.",
        "parecido": 1.0,
    }


def test_abrir_una_incidencia_la_guarda_y_devuelve_su_numero(llamar, tabla):
    estado, datos = llamar("POST", "/incidencias", INCIDENCIA)
    assert estado == 201
    guardada = tabla.get_item(Key={"numero": datos["numero"]})["Item"]
    assert {campo: guardada[campo] for campo in INCIDENCIA} == INCIDENCIA


@pytest.mark.parametrize(
    ("contacto", "guardado"),
    [
        ("Cliente@Example.com", "cliente@example.com"),
        ("600 12 34 56", "600123456"),
        ("+34 600.12.34.56", "+34600123456"),
    ],
)
def test_el_contacto_se_guarda_sin_espacios_ni_puntos(llamar, tabla, contacto, guardado):
    _, datos = llamar("POST", "/incidencias", {**INCIDENCIA, "contacto": contacto})
    assert tabla.get_item(Key={"numero": datos["numero"]})["Item"]["contacto"] == guardado


@pytest.mark.parametrize(
    ("cambio", "aviso"),
    [
        ({"categoria": "television"}, "categoría"),
        ({"resumen": "corto"}, "resumen"),
        ({"resumen": "x" * 1001}, "resumen"),
        ({"resumen": 42}, "resumen"),
        ({"contacto": "llamadme mañana"}, "contacto"),
        ({"contacto": "correo@mal"}, "contacto"),
    ],
)
def test_si_un_dato_no_vale_dice_cual(llamar, tabla, cambio, aviso):
    estado, datos = llamar("POST", "/incidencias", {**INCIDENCIA, **cambio})
    assert estado == 400
    assert aviso in datos["error"]
    assert tabla.scan()["Items"] == []


@pytest.mark.parametrize("datos", [{}, {"pregunta": "a"}, {"pregunta": "x" * 301}])
def test_la_pregunta_tambien_se_revisa(llamar, datos):
    assert llamar("POST", "/buscar", datos)[0] == 400


@pytest.mark.parametrize("cuerpo", ["", "esto no es json", "[1, 2]"])
def test_los_datos_tienen_que_venir_en_json(llamar, cuerpo):
    assert llamar("POST", "/buscar", cuerpo)[0] == 400


def test_tambien_lee_los_datos_en_base64(llamar):
    cuerpo = base64.b64encode(b'{"pregunta": "fibra"}').decode()
    assert llamar("POST", "/buscar", cuerpo, isBase64Encoded=True)[0] == 200


def test_si_falla_aws_lo_dice_sin_dar_detalles(llamar, monkeypatch):
    def fallar(pregunta):
        raise ClientError({"Error": {"Code": "ThrottlingException"}}, "InvokeModel")

    monkeypatch.setattr(app, "buscar", fallar)
    estado, datos = llamar("POST", "/buscar", {"pregunta": "¿Cuánto cuesta la fibra?"})
    assert estado == 502
    assert "Throttling" not in datos["error"]


def test_el_contacto_del_cliente_no_se_apunta_en_el_registro(llamar, caplog):
    llamar("POST", "/incidencias", INCIDENCIA)
    assert "POST /incidencias -> 201" in caplog.text
    assert "example.com" not in caplog.text
