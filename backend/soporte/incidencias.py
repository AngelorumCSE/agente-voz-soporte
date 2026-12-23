"""Guarda las incidencias en DynamoDB, la base de datos de AWS."""

import os
import secrets
import time
from datetime import UTC, datetime
from functools import cache

import boto3

DIAS_GUARDADA = 90


@cache
def abrir_tabla():
    return boto3.resource("dynamodb").Table(os.environ["TABLA_INCIDENCIAS"])


def guardar_incidencia(resumen: str, categoria: str, contacto: str) -> str:
    """Guarda la incidencia y devuelve su número, por ejemplo «INC-482913»."""
    tabla = abrir_tabla()
    while True:
        # Seis cifras y no un código largo, porque el agente se lo tiene que decir al cliente
        numero = f"INC-{secrets.randbelow(900_000) + 100_000}"
        try:
            tabla.put_item(
                Item={
                    "numero": numero,
                    "resumen": resumen,
                    "categoria": categoria,
                    "contacto": contacto,
                    "estado": "abierta",
                    "creada": datetime.now(UTC).isoformat(timespec="seconds"),
                    # Cuando llega esta fecha, DynamoDB la borra sola. Lleva un correo o un teléfono
                    # y en una demo no tiene sentido guardarlo para siempre
                    "caduca": int(time.time()) + DIAS_GUARDADA * 24 * 3600,
                },
                # Sin esta condición, un número repetido borraría la incidencia que ya lo tenía
                ConditionExpression="attribute_not_exists(numero)",
            )
            return numero
        except tabla.meta.client.exceptions.ConditionalCheckFailedException:
            continue  # ese número está cogido: se prueba con otro
