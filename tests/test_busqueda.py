from __future__ import annotations

import json

import pytest

from soporte import embeddings as modulo_embeddings
from soporte.busqueda import BuscadorPalabras, BuscadorSemantico, coseno
from soporte.embeddings import EmbeddingsBedrock
from soporte.indice import Indice, cargar_indice, crear_buscador, guardar_indice
from soporte.texto import palabras, raiz, sin_tildes, slug
from tests.falsos import BedrockFalso, EmbeddingsFalsos

# Normalización del texto


def test_normalizar_quita_tildes_mayusculas_y_palabras_vacias():
    assert sin_tildes("Línea Móvil") == "linea movil"
    assert palabras("¿Cuánto cuestan las FACTURAS de la línea?") == ["cuanto", "cuestan", "factura", "linea"]


@pytest.mark.parametrize(
    ("palabra", "esperada"),
    [("condiciones", "condicion"), ("meses", "mes"), ("moviles", "movil"), ("datos", "dato"), ("mes", "mes")],
)
def test_raiz_quita_los_plurales_comunes(palabra, esperada):
    assert raiz(palabra) == esperada


def test_slug():
    assert slug("Fuera de la Unión Europea") == "fuera-de-la-union-europea"


# Búsqueda con embeddings


def test_coseno():
    assert coseno([1, 0], [2, 0]) == pytest.approx(1.0)
    assert coseno([1, 0], [0, 3]) == pytest.approx(0.0)
    assert coseno([0, 0], [1, 1]) == 0.0


def test_la_busqueda_semantica_pone_primero_el_fragmento_mas_parecido(fragmentos):
    embeddings = EmbeddingsFalsos()
    vectores = [embeddings.calcular(f.texto_para_buscar()) for f in fragmentos]
    buscador = BuscadorSemantico(fragmentos, vectores, embeddings)

    resultados = buscador.buscar("¿cuánto cuesta la fibra de 600?", cuantos=3)

    assert len(resultados) == 3
    assert resultados[0].fragmento.id == "a#precios"
    assert resultados[0].puntuacion > resultados[1].puntuacion


def test_embeddings_bedrock_manda_la_peticion_de_titan_v2():
    bedrock = BedrockFalso([0.1, 0.2, 0.3])
    titan = EmbeddingsBedrock("amazon.titan-embed-text-v2:0", 3, cliente=bedrock)

    assert titan.calcular("hola") == [0.1, 0.2, 0.3]
    llamada = bedrock.llamadas[0]
    assert llamada["modelId"] == "amazon.titan-embed-text-v2:0"
    assert json.loads(llamada["body"]) == {"inputText": "hola", "dimensions": 3, "normalize": True}


def test_embeddings_bedrock_crea_su_cliente_si_no_se_le_pasa(monkeypatch):
    creados = []
    monkeypatch.setattr(modulo_embeddings.boto3, "client", lambda servicio: creados.append(servicio))

    EmbeddingsBedrock()

    assert creados == ["bedrock-runtime"]


# Búsqueda por palabras (BM25)


def test_bm25_encuentra_el_fragmento_por_sus_palabras(fragmentos):
    resultados = BuscadorPalabras(fragmentos).buscar("cambiar la contraseña del wifi")

    assert resultados[0].fragmento.id == "c#router"


def test_bm25_no_devuelve_nada_si_no_hay_palabras_en_comun(fragmentos):
    assert BuscadorPalabras(fragmentos).buscar("paella valenciana") == []


def test_bm25_devuelve_como_mucho_los_que_se_piden(fragmentos_reales):
    assert len(BuscadorPalabras(fragmentos_reales).buscar("fibra router factura móvil", cuantos=3)) == 3


@pytest.mark.parametrize(
    ("pregunta", "archivo"),
    [
        ("Tengo una luz roja que pone LOS en el router", "averias-fibra.md"),
        ("¿Cuánto cuesta el Bono Viaje para Estados Unidos?", "roaming.md"),
        ("¿Dónde encuentro el PUK de la SIM?", "sim-y-esim.md"),
    ],
)
def test_bm25_sobre_la_documentacion_real(fragmentos_reales, pregunta, archivo):
    archivos = [r.fragmento.archivo for r in BuscadorPalabras(fragmentos_reales).buscar(pregunta)]

    assert archivo in archivos


# El índice


def test_el_indice_se_guarda_y_se_carga_igual(tmp_path, fragmentos):
    embeddings = EmbeddingsFalsos(dimensiones=8)
    vectores = [embeddings.calcular(f.texto_para_buscar()) for f in fragmentos]
    ruta = tmp_path / "indice" / "indice.json"

    guardar_indice(ruta, Indice(fragmentos, vectores, "falso", 8))
    indice = cargar_indice(ruta)

    assert indice.fragmentos == fragmentos
    assert indice.vectores == vectores
    assert (indice.modelo, indice.dimensiones) == ("falso", 8)


def test_un_indice_sin_embeddings_solo_sirve_para_buscar_por_palabras(tmp_path, fragmentos):
    guardar_indice(tmp_path / "indice.json", Indice(fragmentos))
    indice = cargar_indice(tmp_path / "indice.json")

    assert indice.vectores is None
    assert isinstance(crear_buscador(indice, "palabras"), BuscadorPalabras)
    with pytest.raises(ValueError, match="no tiene embeddings"):
        crear_buscador(indice, "embeddings")


def test_crear_buscador_con_embeddings_usa_el_modelo_del_indice(fragmentos, monkeypatch):
    monkeypatch.setattr(modulo_embeddings.boto3, "client", lambda servicio: "cliente")
    indice = Indice(fragmentos, [[1.0, 0.0]] * len(fragmentos), "amazon.titan-embed-text-v2:0", 2)

    buscador = crear_buscador(indice, "embeddings")

    assert isinstance(buscador, BuscadorSemantico)
    titan = buscador._embeddings
    assert (titan.modelo, titan.dimensiones) == ("amazon.titan-embed-text-v2:0", 2)


def test_crear_buscador_rechaza_un_modo_desconocido(fragmentos):
    with pytest.raises(ValueError, match="embeddings» o «palabras"):
        crear_buscador(Indice(fragmentos), "magia")


def test_cargar_un_indice_que_no_existe_dice_como_crearlo(tmp_path):
    with pytest.raises(FileNotFoundError, match="construir_indice"):
        cargar_indice(tmp_path / "no-existe.json")
