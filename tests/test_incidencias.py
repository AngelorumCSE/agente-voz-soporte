from __future__ import annotations

import itertools
from datetime import datetime, timezone

import pytest
from botocore.exceptions import ClientError

from soporte import incidencias as modulo_incidencias
from soporte.incidencias import (
    CATEGORIAS,
    Incidencia,
    IncidenciasDynamo,
    IncidenciasEnMemoria,
    generar_numero,
)
from tests.falsos import TablaFalsa

INCIDENCIA = Incidencia("La fibra no funciona desde ayer", "averia", "cliente.prueba@example.com")
AHORA = int(datetime(2026, 12, 12, 12, tzinfo=timezone.utc).timestamp())


def numeros(*lista: str):
    """Un generador de números que va dando los de la lista, en bucle."""
    return itertools.cycle(lista).__next__


def test_el_numero_tiene_seis_cifras():
    numero = generar_numero()

    assert numero.startswith("INC-")
    assert len(numero) == 10 and numero[4:].isdigit()


def test_dynamo_guarda_todos_los_campos_y_la_caducidad():
    tabla = TablaFalsa()
    repositorio = IncidenciasDynamo("tabla", 90, tabla, generar=numeros("INC-123456"), reloj=lambda: AHORA)

    assert repositorio.guardar(INCIDENCIA) == "INC-123456"
    llamada = tabla.llamadas[0]
    assert llamada["ConditionExpression"] == "attribute_not_exists(numero)"
    assert llamada["Item"] == {
        "numero": "INC-123456",
        "resumen": INCIDENCIA.resumen,
        "categoria": "averia",
        "contacto": "cliente.prueba@example.com",
        "estado": "abierta",
        "creada": "2026-12-12T12:00:00+00:00",
        "caduca": AHORA + 90 * 24 * 3600,
    }


def test_dynamo_prueba_otro_numero_si_el_primero_ya_existe():
    tabla = TablaFalsa(errores=["ConditionalCheckFailedException"])
    repositorio = IncidenciasDynamo("tabla", tabla=tabla, generar=numeros("INC-111111", "INC-222222"))

    assert repositorio.guardar(INCIDENCIA) == "INC-222222"
    assert len(tabla.llamadas) == 2


def test_dynamo_se_rinde_tras_cinco_numeros_ocupados():
    tabla = TablaFalsa(errores=["ConditionalCheckFailedException"] * 5)
    repositorio = IncidenciasDynamo("tabla", tabla=tabla, generar=numeros("INC-111111"))

    with pytest.raises(RuntimeError, match="número de incidencia libre"):
        repositorio.guardar(INCIDENCIA)


def test_dynamo_no_se_traga_otros_errores():
    repositorio = IncidenciasDynamo("tabla", tabla=TablaFalsa(errores=["AccessDeniedException"]))

    with pytest.raises(ClientError):
        repositorio.guardar(INCIDENCIA)


def test_dynamo_usa_la_tabla_de_verdad_si_no_se_le_pasa_otra(monkeypatch):
    pedidas = []

    class RecursoFalso:
        def Table(self, nombre):  # noqa: N802 (se llama igual que en boto3)
            pedidas.append(nombre)
            return TablaFalsa()

    monkeypatch.setattr(modulo_incidencias.boto3, "resource", lambda servicio: RecursoFalso())

    IncidenciasDynamo("agente-voz-soporte-incidencias").guardar(INCIDENCIA)

    assert pedidas == ["agente-voz-soporte-incidencias"]


def test_memoria_guarda_y_no_repite_numeros():
    repositorio = IncidenciasEnMemoria(generar=numeros("INC-111111", "INC-111111", "INC-222222"))

    primero = repositorio.guardar(INCIDENCIA)
    segundo = repositorio.guardar(INCIDENCIA)

    assert (primero, segundo) == ("INC-111111", "INC-222222")
    assert repositorio.guardadas[primero] == INCIDENCIA


def test_las_categorias_no_cambian_sin_querer():
    # Las mismas están en la herramienta del agente: test_agente.py comprueba que coinciden.
    assert CATEGORIAS == ("averia", "factura", "contrato", "consulta", "reclamacion", "otro")
