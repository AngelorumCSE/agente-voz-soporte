"""Lo que comparten las pruebas. Ninguna sale a internet ni gasta cuota: DynamoDB lo imita la
librería moto, y los modelos se cambian por funciones que devuelven algo parecido."""

import json

import boto3
import pytest
from moto import mock_aws

from soporte import busqueda, incidencias
from soporte.app import lambda_handler

CLAVE = "clave-de-prueba-con-mas-de-32-caracteres"
PALABRAS = ["fibra", "roaming", "wifi", "factura"]


def embedding_falso(texto: str) -> list[float]:
    """Un número por palabra: 1 si está en el texto y 0 si no. Basta para que dos textos que hablan
    del wifi se parezcan."""
    return [float(palabra in texto.lower()) for palabra in PALABRAS]


@pytest.fixture
def indice(monkeypatch):
    """Una documentación de cuatro fragmentos, uno por cada palabra de arriba."""
    fragmentos = [
        {"pagina": "Tarifas", "seccion": "Precios", "texto": "La fibra cuesta 29 € al mes."},
        {"pagina": "Roaming", "seccion": "Zona 1", "texto": "El roaming en Suiza cuesta 10 €."},
        {"pagina": "Router", "seccion": "Contraseña", "texto": "La clave del wifi se cambia aquí."},
        {"pagina": "Factura", "seccion": "Cobro", "texto": "La factura se cobra el día 5."},
    ]
    for fragmento in fragmentos:
        fragmento["vector"] = embedding_falso(fragmento["texto"])
    monkeypatch.setattr(busqueda, "abrir_indice", lambda: fragmentos)
    monkeypatch.setattr(busqueda, "calcular_embedding", embedding_falso)


@pytest.fixture
def tabla(monkeypatch):
    """Una tabla de DynamoDB vacía, como la de infra/template.yaml."""
    monkeypatch.setenv("TABLA_INCIDENCIAS", "incidencias")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-north-1")
    with mock_aws():
        incidencias.abrir_tabla.cache_clear()
        yield boto3.resource("dynamodb").create_table(
            TableName="incidencias",
            KeySchema=[{"AttributeName": "numero", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "numero", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        incidencias.abrir_tabla.cache_clear()


@pytest.fixture
def llamar(monkeypatch, indice, tabla):
    """Llama a la API como lo haría Lambda. Devuelve el código y los datos de la respuesta."""
    monkeypatch.setenv("CABECERA_SECRETA", CLAVE)

    def llamar_a_la_api(metodo: str, ruta: str, cuerpo=None, clave: str | None = CLAVE, **otros):
        evento = {
            "rawPath": ruta,
            "requestContext": {"http": {"method": metodo}},
            "headers": {"x-clave-agente": clave} if clave is not None else {},
            "body": cuerpo if isinstance(cuerpo, str) else json.dumps(cuerpo),
            **otros,
        }
        respuesta = lambda_handler(evento, None)
        return respuesta["statusCode"], json.loads(respuesta["body"])

    return llamar_a_la_api
