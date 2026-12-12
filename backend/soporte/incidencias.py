"""Registro de incidencias: en DynamoDB cuando la API está desplegada y en memoria en local."""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Protocol

import boto3
from botocore.exceptions import ClientError

# La herramienta abrir_incidencia del agente ofrece estas mismas categorías (tests/test_agente.py
# lo comprueba). averia: algo no funciona. factura: cobros y facturas. contrato: altas, bajas y
# cambios de tarifa, titular o domicilio. consulta: una pregunta que la documentación no responde.
# reclamacion: una queja sobre el servicio. otro: lo que no encaja en las demás.
CATEGORIAS = ("averia", "factura", "contrato", "consulta", "reclamacion", "otro")

INTENTOS = 5  # números distintos que se prueban antes de rendirse


@dataclass(frozen=True)
class Incidencia:
    resumen: str
    categoria: str
    contacto: str


class RepositorioIncidencias(Protocol):
    def guardar(self, incidencia: Incidencia) -> str: ...


def generar_numero() -> str:
    """Seis cifras al azar, fáciles de dictar por teléfono: «INC-482913»."""
    return f"INC-{secrets.randbelow(900_000) + 100_000}"


class IncidenciasDynamo:
    def __init__(
        self,
        nombre_tabla: str,
        dias_conservacion: int = 90,
        tabla: Any = None,
        generar: Callable[[], str] = generar_numero,
        reloj: Callable[[], float] = time.time,
    ) -> None:
        # En las pruebas se pasa una tabla falsa; en Lambda se usa la de verdad.
        self._tabla = tabla or boto3.resource("dynamodb").Table(nombre_tabla)
        self._dias = dias_conservacion
        self._generar = generar
        self._reloj = reloj

    def guardar(self, incidencia: Incidencia) -> str:
        ahora = int(self._reloj())
        for _ in range(INTENTOS):
            numero = self._generar()
            try:
                self._tabla.put_item(
                    Item={
                        "numero": numero,
                        "resumen": incidencia.resumen,
                        "categoria": incidencia.categoria,
                        "contacto": incidencia.contacto,
                        "estado": "abierta",
                        "creada": datetime.fromtimestamp(ahora, timezone.utc).isoformat(),
                        # DynamoDB borra la incidencia sola cuando pasa esta fecha (es su TTL). En
                        # una demo no tiene sentido guardar un contacto para siempre.
                        "caduca": ahora + self._dias * 24 * 3600,
                    },
                    # Si el número ya existe, DynamoDB no lo sobrescribe: falla y se prueba con otro.
                    ConditionExpression="attribute_not_exists(numero)",
                )
                return numero
            except ClientError as error:
                if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
                    raise
        raise RuntimeError(f"No se ha encontrado un número de incidencia libre en {INTENTOS} intentos")


class IncidenciasEnMemoria:
    """Para trabajar en local y para las pruebas. Lo guardado se pierde al cerrar el programa."""

    def __init__(self, generar: Callable[[], str] = generar_numero) -> None:
        self.guardadas: dict[str, Incidencia] = {}
        self._generar = generar

    def guardar(self, incidencia: Incidencia) -> str:
        numero = self._generar()
        while numero in self.guardadas:  # ya estaba cogido: se saca otro
            numero = self._generar()
        self.guardadas[numero] = incidencia
        return numero
