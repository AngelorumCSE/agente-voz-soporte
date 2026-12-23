"""Los programas que evalúan al agente, sin llamar a ElevenLabs ni a Bedrock."""

import json

import pytest

from evaluacion import juez, lanzar_pruebas, medir_busqueda


def prueba_de_elevenlabs(estado="passed", resumen="Success", mensajes=()):
    """Una prueba como las que devuelve ElevenLabs, con lo que usa el programa."""
    return {
        "test_name": "E01 simulacion: Precio de la fibra",
        "status": estado,
        "condition_result": {"rationale": {"summary": resumen, "messages": ["Dice 29 euros."]}},
        "agent_responses": list(mensajes),
    }


def mensaje(quien, texto=None, llamadas=(), resultados=()):
    return {
        "role": quien,
        "message": texto,
        "tool_calls": list(llamadas),
        "tool_results": list(resultados),
    }


@pytest.mark.parametrize(
    ("estado", "resumen", "esperado"),
    [
        ("passed", "Success", "superada"),
        ("failed", "Evaluation failed", "fallada"),
        ("failed", "Insufficient credits", "sin cuota"),
    ],
)
def test_una_prueba_sin_cuota_no_es_un_fallo(estado, resumen, esperado):
    assert lanzar_pruebas.leer_resultado(prueba_de_elevenlabs(estado, resumen))[0] == esperado


def test_la_conversacion_se_escribe_como_un_chat():
    fragmento = {"pagina": "Tarifas", "seccion": "Precios", "texto": "29 €.", "parecido": 0.9}
    datos = json.dumps({"pregunta": "¿Precio?", "system__message_to_speak": "Un momento."})
    llamada = {"tool_name": "buscar_documentacion", "params_as_json": datos}
    texto = lanzar_pruebas.escribir_conversacion(
        [
            mensaje("user", "¿Cuánto cuesta?"),
            mensaje("agent", llamadas=[llamada]),
            mensaje(
                "agent", resultados=[{"result_value": json.dumps({"fragmentos": [fragmento]})}]
            ),
            mensaje("agent", "Veintinueve euros."),
        ]
    )
    assert texto.startswith("**Cliente:** ¿Cuánto cuesta?")
    assert '*Usa buscar_documentacion* con `{"pregunta": "¿Precio?"}`' in texto
    assert "**Tarifas, Precios** (parecido 0.9)\n\n29 €." in texto
    assert texto.endswith("**Agente:** Veintinueve euros.")


def test_al_repetir_una_prueba_las_demas_se_quedan_como_estaban(monkeypatch, tmp_path):
    monkeypatch.setattr(lanzar_pruebas, "RESULTADOS", tmp_path)
    lanzar_pruebas.guardar("v2", "E02_simulacion", prueba_de_elevenlabs())
    lanzar_pruebas.guardar(
        "v2", "E01_simulacion", prueba_de_elevenlabs("failed", "Evaluation failed")
    )
    guardado = json.loads((tmp_path / "v2" / "pruebas.json").read_text(encoding="utf-8"))
    assert guardado == {"E01_simulacion": "fallada", "E02_simulacion": "superada"}
    conversacion = (tmp_path / "v2" / "conversaciones" / "E01_simulacion.md").read_text(
        encoding="utf-8"
    )
    assert "Resultado: **fallada**" in conversacion


def test_el_juez_lee_las_notas_aunque_el_modelo_escriba_algo_mas():
    class BedrockFalso:
        def converse(self, **peticion):
            texto = 'Aquí están:\n```json\n{"apoyo": {"nota": 1}}\n```'
            return {"output": {"message": {"content": [{"text": texto}]}}}

    escenario = {"esperado": "Dice el precio."}
    assert juez.puntuar(BedrockFalso(), escenario, "Agente: Hola") == {"apoyo": {"nota": 1}}


def test_medir_cuenta_los_aciertos_entre_los_tres_primeros():
    preguntas = [
        {"pregunta": "primera", "respuesta": ["A"]},
        {"pregunta": "tercera", "respuesta": ["C", "D"]},
        {"pregunta": "no sale", "respuesta": ["Z"]},
    ]
    resultado = medir_busqueda.medir(lambda pregunta: ["A", "B", "C"], preguntas)
    assert resultado == {
        "preguntas": 3,
        "entre_las_tres_primeras": 2,
        "la_primera": 1,
        "fallos": [{"pregunta": "no sale", "encontrados": ["A", "B", "C"]}],
    }


def test_la_busqueda_por_palabras_encuentra_lo_evidente():
    encontrados = medir_busqueda.con_palabras()("La luz LOS del router está roja")
    assert "Averías de fibra › Las luces del router" in encontrados
