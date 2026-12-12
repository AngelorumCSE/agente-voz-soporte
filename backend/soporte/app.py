"""La API, detrás de la URL pública de una función Lambda.

    POST /buscar        los tres fragmentos de la documentación que más se parecen a la pregunta
    POST /incidencias   guarda una incidencia y devuelve su número
    GET  /salud         responde «ok» para comprobar que la API está viva

/buscar e /incidencias exigen la cabecera X-Clave-Agente, que solo conoce el agente de ElevenLabs.
Se comprueba antes de leer el cuerpo, así que una llamada sin la clave no hace ningún trabajo.
"""

from __future__ import annotations

import base64
import hmac
import json
import logging
from typing import Any

from .busqueda import Buscador
from .configuracion import Configuracion
from .incidencias import IncidenciasDynamo, IncidenciasEnMemoria, RepositorioIncidencias
from .indice import cargar_indice, crear_buscador
from .validacion import ErrorDeEntrada, validar_busqueda, validar_incidencia

CABECERA = "x-clave-agente"  # Lambda entrega los nombres de las cabeceras en minúsculas
TAMANO_MAXIMO = 4096  # bytes; una pregunta o una incidencia caben de sobra
FRAGMENTOS_POR_RESPUESTA = 3

registro = logging.getLogger("soporte")
registro.setLevel(logging.INFO)


class Aplicacion:
    def __init__(
        self,
        buscador: Buscador,
        incidencias: RepositorioIncidencias,
        clave: str,
        umbral: float = 0.0,
    ) -> None:
        self._buscador = buscador
        self._incidencias = incidencias
        self._clave = clave
        self._umbral = umbral

    def manejar(self, evento: dict[str, Any]) -> dict[str, Any]:
        """Atiende una petición. El evento es el que manda la URL de la función Lambda."""
        metodo = evento["requestContext"]["http"]["method"]
        ruta = evento["rawPath"]
        respuesta = self._atender(metodo, ruta, evento)
        # Se registran la ruta y el resultado, nunca el cuerpo, que lleva datos de contacto.
        registro.info("%s %s -> %s", metodo, ruta, respuesta["statusCode"])
        return respuesta

    def _atender(self, metodo: str, ruta: str, evento: dict[str, Any]) -> dict[str, Any]:
        # 1. /salud no pide clave: sirve para ver desde fuera si la API está viva.
        if ruta == "/salud":
            if metodo != "GET":
                return _respuesta(405, {"error": "Usa GET"})
            return _respuesta(200, {"estado": "ok"})

        # 2. Las otras dos direcciones, solo con POST.
        acciones = {"/buscar": self._buscar, "/incidencias": self._abrir_incidencia}
        if ruta not in acciones:
            return _respuesta(404, {"error": "No existe esa dirección"})
        if metodo != "POST":
            return _respuesta(405, {"error": "Usa POST"})

        # 3. La clave, antes de mirar el cuerpo.
        if not self._clave_correcta(evento.get("headers") or {}):
            return _respuesta(401, {"error": "Falta la cabecera X-Clave-Agente o no es válida"})

        # 4. Leer el cuerpo, validarlo y hacer el trabajo. Un dato mal da un 400 que dice qué falla.
        try:
            return acciones[ruta](_leer_cuerpo(evento))
        except ErrorDeEntrada as error:
            return _respuesta(error.estado, {"error": str(error), "campo": error.campo})

    def _clave_correcta(self, cabeceras: dict[str, str]) -> bool:
        recibida = cabeceras.get(CABECERA, "")
        # Sin clave configurada no se abre la puerta a nadie.
        if not self._clave or not recibida:
            return False
        # compare_digest tarda lo mismo acierte o falle, así nadie puede adivinar la clave
        # midiendo cuánto tarda la respuesta.
        return hmac.compare_digest(recibida.encode("utf-8"), self._clave.encode("utf-8"))

    def _buscar(self, datos: dict[str, Any]) -> dict[str, Any]:
        pregunta = validar_busqueda(datos)
        try:
            resultados = self._buscador.buscar(pregunta, FRAGMENTOS_POR_RESPUESTA)
        except Exception:
            # Por ejemplo, Bedrock no responde. El detalle va al registro, no al agente.
            registro.exception("No se ha podido buscar en la documentación")
            return _respuesta(502, {"error": "No se ha podido consultar la documentación"})

        # Con un umbral, los fragmentos poco parecidos no se devuelven. Por defecto es 0: pasan todos.
        utiles = [r for r in resultados if r.puntuacion >= self._umbral]
        cuerpo: dict[str, Any] = {
            "fragmentos": [
                {
                    "pagina": r.fragmento.pagina,
                    "seccion": r.fragmento.seccion,
                    "texto": r.fragmento.texto,
                    "parecido": round(r.puntuacion, 3),
                }
                for r in utiles
            ]
        }
        if not utiles:
            cuerpo["mensaje"] = "La documentación no tiene información sobre esta pregunta."
        return _respuesta(200, cuerpo)

    def _abrir_incidencia(self, datos: dict[str, Any]) -> dict[str, Any]:
        incidencia = validar_incidencia(datos)
        try:
            numero = self._incidencias.guardar(incidencia)
        except Exception:
            registro.exception("No se ha podido guardar la incidencia")
            return _respuesta(502, {"error": "No se ha podido registrar la incidencia"})
        return _respuesta(201, {"numero": numero, "mensaje": "Incidencia registrada"})


def _leer_cuerpo(evento: dict[str, Any]) -> dict[str, Any]:
    """El cuerpo de la petición convertido en diccionario."""
    cuerpo = evento.get("body") or ""
    # Lambda manda el cuerpo en base64 cuando no lo reconoce como texto, por ejemplo si un curl
    # no dice que envía JSON.
    if evento.get("isBase64Encoded"):
        try:
            cuerpo = base64.b64decode(cuerpo).decode("utf-8")
        except ValueError:
            raise ErrorDeEntrada("El cuerpo no está bien codificado") from None
    if len(cuerpo.encode("utf-8")) > TAMANO_MAXIMO:
        raise ErrorDeEntrada(f"El cuerpo es demasiado grande: máximo {TAMANO_MAXIMO} bytes", estado=413)
    try:
        datos = json.loads(cuerpo)
    except ValueError:
        datos = None
    if not isinstance(datos, dict):
        raise ErrorDeEntrada("El cuerpo tiene que ser un objeto JSON")
    return datos


def _respuesta(estado: int, cuerpo: dict[str, Any]) -> dict[str, Any]:
    """Una respuesta con el formato que espera la URL de la función Lambda."""
    return {
        "statusCode": estado,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": json.dumps(cuerpo, ensure_ascii=False),
    }


def crear_aplicacion(config: Configuracion) -> Aplicacion:
    """Monta la aplicación con las piezas de verdad: el índice, Bedrock y DynamoDB."""
    buscador = crear_buscador(cargar_indice(config.ruta_indice), config.modo_busqueda)
    incidencias: RepositorioIncidencias
    if config.tabla:
        incidencias = IncidenciasDynamo(config.tabla, config.dias_conservacion)
    else:
        incidencias = IncidenciasEnMemoria()
    return Aplicacion(buscador, incidencias, config.clave, config.umbral)


# Lambda reutiliza el mismo proceso entre llamadas seguidas. La aplicación, con el índice ya
# leído, se monta en la primera llamada y se guarda aquí para las siguientes.
_aplicacion: Aplicacion | None = None


def lambda_handler(evento: dict[str, Any], contexto: Any) -> dict[str, Any]:
    """El punto de entrada de Lambda (Handler: soporte.app.lambda_handler en la plantilla)."""
    global _aplicacion
    if _aplicacion is None:
        _aplicacion = crear_aplicacion(Configuracion.desde_entorno())
    return _aplicacion.manejar(evento)
