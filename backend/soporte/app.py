"""La API del agente de voz. Es una función de AWS Lambda con una dirección pública.

    GET  /salud         para saber si está en marcha
    POST /buscar        los tres fragmentos de la documentación que más se parecen a la pregunta
    POST /incidencias   guarda una incidencia y devuelve su número

La llama el agente de ElevenLabs cuando usa una de sus herramientas. Como la dirección es pública,
cada petición tiene que traer una clave en la cabecera X-Clave-Agente. Sin ella no se hace nada.
"""

import base64
import hmac
import json
import logging
import os

from botocore.exceptions import BotoCoreError, ClientError

from soporte.busqueda import buscar
from soporte.incidencias import guardar_incidencia
from soporte.validacion import DatoNoValido, validar_incidencia, validar_pregunta

registro = logging.getLogger()
registro.setLevel(logging.INFO)


def lambda_handler(evento: dict, contexto) -> dict:
    """Lambda llama a esta función con cada petición y contesta lo que devuelva."""
    peticion = f"{evento['requestContext']['http']['method']} {evento['rawPath']}"
    estado, cuerpo = atender(peticion, evento)
    # Se apunta qué se ha pedido y cómo ha ido. Los datos no, porque llevan el contacto del cliente
    registro.info("%s -> %s", peticion, estado)
    return {
        "statusCode": estado,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": json.dumps(cuerpo, ensure_ascii=False),
    }


def atender(peticion: str, evento: dict) -> tuple[int, dict]:
    """Decide qué hacer con una petición como «POST /buscar». Devuelve el código HTTP y los datos
    de la respuesta."""
    if peticion == "GET /salud":
        return 200, {"estado": "ok"}
    if peticion not in ("POST /buscar", "POST /incidencias"):
        return 404, {"error": "No existe esa dirección"}
    if not clave_correcta(evento):
        return 401, {"error": "Falta la cabecera X-Clave-Agente o no es válida"}

    try:
        datos = leer_datos(evento)
        if peticion == "POST /buscar":
            return 200, {"fragmentos": buscar(validar_pregunta(datos))}
        numero = guardar_incidencia(**validar_incidencia(datos))
        return 201, {"numero": numero, "mensaje": "Incidencia registrada"}
    except DatoNoValido as error:
        return 400, {"error": str(error)}
    except (BotoCoreError, ClientError):
        # Ha fallado Bedrock o DynamoDB. El motivo queda en el registro, no sale hacia fuera
        registro.exception("Ha fallado un servicio de AWS")
        return 502, {"error": "El servicio no responde. Prueba otra vez"}


def clave_correcta(evento: dict) -> bool:
    recibida = evento["headers"].get("x-clave-agente", "")  # Lambda pasa los nombres a minúsculas
    esperada = os.environ["CABECERA_SECRETA"]
    # compare_digest tarda lo mismo acierte o falle. Con ==, midiendo lo que tarda la respuesta se
    # podría ir adivinando la clave letra a letra
    return hmac.compare_digest(recibida.encode(), esperada.encode())


def leer_datos(evento: dict) -> dict:
    """El JSON que manda el agente, convertido en un diccionario."""
    cuerpo = evento.get("body") or ""
    try:
        if evento.get("isBase64Encoded"):  # así llega cuando la petición no avisa de que es JSON
            cuerpo = base64.b64decode(cuerpo)
        datos = json.loads(cuerpo)
    except ValueError:
        datos = None
    if not isinstance(datos, dict):
        raise DatoNoValido("Los datos tienen que ir en un objeto JSON")
    return datos
