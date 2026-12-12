"""Pruebas del guion del índice, del servidor local y de la lectura del .env."""

from __future__ import annotations

import json
import os
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

import construir_indice
import servidor_local
from soporte.configuracion import Configuracion
from soporte.entorno import cargar_env
from soporte.indice import cargar_indice
from tests.ayudas import CLAVE, DOCS
from tests.falsos import EmbeddingsFalsos


def test_construir_indice_sin_embeddings(tmp_path, capsys):
    salida = tmp_path / "indice.json"

    assert construir_indice.main(["--sin-embeddings", "--salida", str(salida)]) == 0

    indice = cargar_indice(salida)
    assert indice.vectores is None
    assert len({f.archivo for f in indice.fragmentos}) == len(list(DOCS.glob("*.md")))
    assert "fragmentos de 19 páginas" in capsys.readouterr().out


def test_construir_indice_con_embeddings(tmp_path, monkeypatch):
    falsos = EmbeddingsFalsos(dimensiones=16)
    monkeypatch.setattr(construir_indice, "EmbeddingsBedrock", lambda: falsos)

    construir_indice.main(["--salida", str(tmp_path / "indice.json")])

    indice = cargar_indice(tmp_path / "indice.json")
    assert (indice.modelo, indice.dimensiones) == ("falso", 16)
    assert len(indice.vectores) == len(indice.fragmentos) == len(falsos.textos)
    # Se manda a Bedrock el texto con la página y el apartado delante.
    assert falsos.textos[0] == indice.fragmentos[0].texto_para_buscar()


def test_cargar_env_no_pisa_lo_que_ya_esta_definido(tmp_path, monkeypatch):
    archivo = tmp_path / ".env"
    lineas = ["# comentario", "export PRUEBA_A='uno'", "PRUEBA_B=dos", "PRUEBA_VACIA=", "linea sin igual"]
    archivo.write_text("\n".join(lineas), encoding="utf-8")
    monkeypatch.setenv("PRUEBA_B", "ya estaba")
    monkeypatch.delenv("PRUEBA_A", raising=False)

    leidas = cargar_env(archivo)

    assert leidas == {"PRUEBA_A": "uno", "PRUEBA_B": "dos", "PRUEBA_VACIA": ""}
    assert os.environ["PRUEBA_A"] == "uno"
    assert os.environ["PRUEBA_B"] == "ya estaba"
    assert "PRUEBA_VACIA" not in os.environ
    assert cargar_env(tmp_path / "no-existe") == {}


@pytest.fixture
def servidor():
    """El servidor local de verdad, en un puerto libre y en otro hilo."""
    servidor_local.Manejador.aplicacion = servidor_local.crear_aplicacion_local(
        Configuracion(clave=CLAVE, modo_busqueda="palabras")
    )
    http = ThreadingHTTPServer(("127.0.0.1", 0), servidor_local.Manejador)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{http.server_address[1]}"
    http.shutdown()
    http.server_close()


def peticion(url: str, cuerpo: dict | None = None, clave: str | None = CLAVE) -> tuple[int, dict]:
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    cabeceras = {"Content-Type": "application/json"}
    if clave:
        cabeceras["X-Clave-Agente"] = clave  # con mayúsculas, como lo escribiría una persona
    solicitud = urllib.request.Request(url, data=datos, headers=cabeceras, method="POST" if datos else "GET")
    try:
        with urllib.request.urlopen(solicitud, timeout=5) as respuesta:
            return respuesta.status, json.loads(respuesta.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_el_servidor_local_responde_como_la_lambda(servidor, capsys):
    assert peticion(f"{servidor}/salud") == (200, {"estado": "ok"})

    estado, cuerpo = peticion(f"{servidor}/buscar", {"pregunta": "¿Dónde encuentro el PUK?"})
    assert estado == 200
    assert cuerpo["fragmentos"][0]["pagina"] == "Tarjeta SIM y eSIM"

    incidencia = {"resumen": "Pregunta por la tele", "categoria": "consulta", "contacto": "a@example.com"}
    estado, cuerpo = peticion(f"{servidor}/incidencias", incidencia)
    assert estado == 201
    assert cuerpo["numero"] in capsys.readouterr().out

    assert peticion(f"{servidor}/buscar", {"pregunta": "hola"}, clave=None)[0] == 401


def test_el_servidor_local_no_arranca_sin_clave(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(servidor_local, "RAIZ", tmp_path)  # una carpeta sin .env
    monkeypatch.delenv("CABECERA_SECRETA", raising=False)

    assert servidor_local.main(["--puerto", "0"]) == 1
    assert "Falta CABECERA_SECRETA" in capsys.readouterr().out
