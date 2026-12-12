"""Arranca la API en tu ordenador, sin AWS.

    python backend/servidor_local.py          # http://localhost:8000

Busca por palabras (BM25) directamente en docs_empresa/ y guarda las incidencias en memoria, así
que no hace falta ninguna cuenta. Con MODO_BUSQUEDA=embeddings usa el índice y Bedrock, y
entonces sí hacen falta credenciales de AWS. La cabecera secreta se lee de CABECERA_SECRETA, en
el entorno o en el archivo .env.
"""

from __future__ import annotations

import argparse
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from soporte.app import Aplicacion
from soporte.busqueda import Buscador, BuscadorPalabras
from soporte.configuracion import Configuracion
from soporte.entorno import cargar_env
from soporte.incidencias import Incidencia, IncidenciasEnMemoria
from soporte.indice import cargar_indice, crear_buscador
from soporte.troceado import trocear_carpeta

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs_empresa"


class IncidenciasEnPantalla(IncidenciasEnMemoria):
    """Como las de memoria, pero además enseña cada incidencia en la consola."""

    def guardar(self, incidencia: Incidencia) -> str:
        numero = super().guardar(incidencia)
        print(f"\n[{numero}] {incidencia.categoria}: {incidencia.resumen}")
        print(f"  contacto: {incidencia.contacto}\n")
        return numero


def crear_aplicacion_local(config: Configuracion) -> Aplicacion:
    buscador: Buscador
    if config.modo_busqueda == "embeddings":
        buscador = crear_buscador(cargar_indice(config.ruta_indice), "embeddings")
    else:
        buscador = BuscadorPalabras(trocear_carpeta(DOCS))
    return Aplicacion(buscador, IncidenciasEnPantalla(), config.clave, config.umbral)


class Manejador(BaseHTTPRequestHandler):
    """Convierte cada petición HTTP en el evento que mandaría la URL de una función Lambda."""

    aplicacion: Aplicacion  # se asigna en main() antes de arrancar el servidor

    def _atender(self) -> None:
        longitud = int(self.headers.get("content-length") or 0)
        evento = {
            "rawPath": urlsplit(self.path).path,
            "requestContext": {"http": {"method": self.command}},
            # Igual que hace Lambda, los nombres de las cabeceras van en minúsculas.
            "headers": {nombre.lower(): valor for nombre, valor in self.headers.items()},
            "body": self.rfile.read(longitud).decode("utf-8", "replace"),
        }
        respuesta = self.aplicacion.manejar(evento)
        datos = respuesta["body"].encode("utf-8")
        self.send_response(respuesta["statusCode"])
        self.send_header("content-type", respuesta["headers"]["content-type"])
        self.send_header("content-length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    do_GET = do_POST = do_PUT = do_DELETE = _atender

    def log_message(self, formato: str, *args: object) -> None:
        pass  # la aplicación ya registra cada petición


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="La API de soporte, en local")
    parser.add_argument("--puerto", type=int, default=8000)
    args = parser.parse_args(argv)

    # En local se busca por palabras salvo que MODO_BUSQUEDA diga otra cosa.
    cargar_env(RAIZ / ".env")
    config = Configuracion.desde_entorno({"MODO_BUSQUEDA": "palabras", **os.environ})
    if not config.clave:
        print("Falta CABECERA_SECRETA. Ponla en .env (mira .env.example) y vuelve a arrancar.")
        return 1

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    Manejador.aplicacion = crear_aplicacion_local(config)
    servidor = ThreadingHTTPServer(("127.0.0.1", args.puerto), Manejador)
    print(f"API en http://localhost:{args.puerto} (búsqueda: {config.modo_busqueda}). Ctrl+C para parar.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
