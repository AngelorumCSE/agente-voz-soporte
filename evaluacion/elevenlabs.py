"""Cliente mínimo de la API de ElevenLabs, con lo que usan estos guiones y nada más.

Usa urllib, de la biblioteca estándar, para no añadir dependencias. La configuración del agente y
de las herramientas se sube con la CLI oficial (elevenlabs agents push); aquí solo están los
secretos y las pruebas, que la CLI no cubre del todo.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable

# Se puede cambiar con ELEVENLABS_BASE_URL, la misma variable que lee la CLI.
URL_BASE = "https://api.elevenlabs.io"


class ErrorElevenLabs(RuntimeError):
    pass


class ClienteElevenLabs:
    def __init__(
        self,
        clave: str,
        url_base: str | None = None,
        abrir: Callable[..., Any] = urllib.request.urlopen,  # en las pruebas, uno falso
    ) -> None:
        self._clave = clave
        self._url_base = (url_base or os.environ.get("ELEVENLABS_BASE_URL") or URL_BASE).rstrip("/")
        self._abrir = abrir

    def secretos(self) -> list[dict[str, Any]]:
        return self._pedir("GET", "/v1/convai/secrets").get("secrets", [])

    def crear_secreto(self, nombre: str, valor: str) -> str:
        """Guarda un secreto en ElevenLabs y devuelve su id. El valor no se vuelve a ver."""
        respuesta = self._pedir("POST", "/v1/convai/secrets", {"type": "new", "name": nombre, "value": valor})
        return respuesta["secret_id"]

    def lanzar_pruebas(self, agente_id: str, pruebas: list[str], prompt: dict[str, Any]) -> dict[str, Any]:
        """Lanza las pruebas sobre el agente con otro prompt, que solo vale para esta ejecución."""
        cuerpo = {
            "tests": [{"test_id": prueba} for prueba in pruebas],
            "agent_config_override": {"conversation_config": {"agent": {"prompt": prompt}}},
        }
        return self._pedir("POST", f"/v1/convai/agents/{agente_id}/run-tests", cuerpo)

    def invocacion(self, invocacion_id: str) -> dict[str, Any]:
        """El estado de una ejecución de pruebas y, cuando terminan, sus resultados."""
        return self._pedir("GET", f"/v1/convai/test-invocations/{invocacion_id}")

    def _pedir(self, metodo: str, ruta: str, cuerpo: dict[str, Any] | None = None) -> dict[str, Any]:
        peticion = urllib.request.Request(
            self._url_base + ruta,
            data=json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None,
            method=metodo,
            headers={"xi-api-key": self._clave, "Content-Type": "application/json"},
        )
        try:
            with self._abrir(peticion, timeout=60) as respuesta:
                texto = respuesta.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            # ElevenLabs explica el error en el cuerpo de la respuesta: se enseña el principio.
            detalle = error.read().decode("utf-8", "replace")[:500]
            raise ErrorElevenLabs(f"{metodo} {ruta} ha devuelto {error.code}: {detalle}") from None
        return json.loads(texto) if texto else {}
