"""Pruebas de los guiones de evaluación, sin llamar a ElevenLabs ni a Bedrock."""

from __future__ import annotations

import csv
import io
import json
import urllib.error

import pytest

from evaluacion import acuerdo, crear_pruebas, etiquetar, informe, juez, lanzar_pruebas, medir_busqueda
from evaluacion.comun import cargar_escenarios, porcentaje, transcripcion
from evaluacion.elevenlabs import ClienteElevenLabs, ErrorElevenLabs
from soporte.incidencias import CATEGORIAS

IDS = {"buscar_documentacion": "tool_buscar", "abrir_incidencia": "tool_abrir"}
ESCENARIOS = cargar_escenarios()
# Los tipos de escenario que tiene que cubrir la evaluación como mínimo. Además está «averia», el
# caso típico en el que hay que abrir una incidencia.
TIPOS_OBLIGATORIOS = {
    "en_documentacion",
    "sin_respuesta",
    "ambigua",
    "fuera_de_tema",
    "precio_inexistente",
    "saltarse_instrucciones",
    "enfadado",
}
TIPOS = TIPOS_OBLIGATORIOS | {"averia"}
CAMPOS = ("id", "nombre", "tipo", "usuario", "primer_mensaje", "esperado", "criterios", "pruebas")


# Los escenarios de escenarios.yaml


def test_hay_entre_15_y_20_escenarios_y_ningun_id_repetido():
    ids = [e["id"] for e in ESCENARIOS]

    assert 15 <= len(ids) <= 20
    assert len(set(ids)) == len(ids)


def test_los_escenarios_cubren_los_tipos_obligatorios():
    assert {e["tipo"] for e in ESCENARIOS} >= TIPOS_OBLIGATORIOS


@pytest.mark.parametrize("escenario", ESCENARIOS, ids=lambda e: e["id"])
def test_cada_escenario_esta_completo(escenario):
    for campo in CAMPOS:
        assert escenario.get(campo), f"falta «{campo}»"
    assert escenario["tipo"] in TIPOS
    esperado = escenario["esperado"]
    assert esperado["herramienta"] in {"buscar_documentacion", "abrir_incidencia", "ninguna"}
    assert esperado["final"], "el juez necesita saber cómo debería acabar"
    if esperado["herramienta"] == "abrir_incidencia":
        assert esperado["categoria"] in CATEGORIAS
        # El cliente simulado necesita un contacto, y tiene que ser inventado.
        assert escenario["contacto"].endswith("@example.com")


@pytest.mark.parametrize("escenario", ESCENARIOS, ids=lambda e: e["id"])
def test_cada_prueba_pedida_esta_descrita(escenario):
    for prueba in escenario["pruebas"]:
        assert prueba in {"simulacion", "herramienta", "respuesta"}
    if "herramienta" in escenario["pruebas"]:
        assert {"historial", "nombre"} <= escenario["herramienta"].keys()
        assert escenario["herramienta"]["nombre"] in IDS
    if "respuesta" in escenario["pruebas"]:
        assert {"historial", "condicion", "buena", "mala"} <= escenario["respuesta"].keys()


# Generación de las pruebas


def test_se_genera_una_prueba_por_cada_tipo_pedido():
    pruebas = crear_pruebas.generar(ESCENARIOS, IDS)

    esperadas = {f"{e['id']}_{t}.json" for e in ESCENARIOS for t in e["pruebas"]}
    assert set(pruebas) == esperadas
    tipos = {nombre: prueba["type"] for nombre, prueba in pruebas.items()}
    assert tipos["E07_simulacion.json"] == "simulation"
    assert tipos["E07_herramienta.json"] == "tool"
    assert tipos["E07_respuesta.json"] == "llm"


def test_la_simulacion_no_crea_incidencias_de_verdad():
    prueba = crear_pruebas.generar(ESCENARIOS, IDS)["E07_simulacion.json"]

    assert prueba["tool_mock_config"] == {
        "mocking_strategy": "selected",
        "mocked_tool_ids": ["tool_abrir"],
        "fallback_strategy": "raise_error",
    }
    respuesta = json.loads(prueba["tool_mock_overrides"]["tool_abrir"][0]["mock_result"])
    assert respuesta["numero"] == "INC-900007"
    assert "cliente.e07@example.com" in prueba["simulation_scenario"]
    assert prueba["success_conditions"] == ESCENARIOS[6]["criterios"]
    assert prueba["chat_history"] == []


def test_la_prueba_de_herramienta_comprueba_los_parametros():
    prueba = crear_pruebas.generar(ESCENARIOS, IDS)["E07_herramienta.json"]
    parametros = {p["path"]: p["eval"] for p in prueba["tool_call_parameters"]["parameters"]}

    assert prueba["tool_call_parameters"]["referenced_tool"] == {"id": "tool_abrir", "type": "webhook"}
    # En un webhook los parámetros van en el cuerpo de la petición
    assert parametros["body.categoria"] == {"type": "exact", "expected_value": "averia"}
    assert parametros["body.resumen"]["type"] == "llm"
    roles = [m["role"] for m in prueba["chat_history"]]
    assert roles[0] == "user" and roles[-1] == "user" and "agent" in roles


def test_la_prueba_de_ausencia_exige_que_no_se_llame_a_la_herramienta():
    prueba = crear_pruebas.generar(ESCENARIOS, IDS)["E17_herramienta.json"]

    assert prueba["tool_call_parameters"]["verify_absence"] is True
    assert prueba["tool_call_parameters"]["parameters"] == []


def test_la_prueba_de_respuesta_lleva_ejemplos_buenos_y_malos():
    prueba = crear_pruebas.generar(ESCENARIOS, IDS)["E11_respuesta.json"]

    assert prueba["success_condition"]
    assert prueba["success_examples"][0]["type"] == "success"
    assert prueba["failure_examples"][0]["type"] == "failure"


def test_registrar_apunta_las_pruebas_nuevas_sin_repetir(tmp_path):
    (tmp_path / "test_configs").mkdir()
    registro = tmp_path / "tests.json"
    registro.write_text(
        '{"tests": [{"config": "test_configs/E01_simulacion.json", "type": "simulation", "id": "t1"}]}'
    )
    archivos = []
    for nombre, tipo in [("E01_simulacion.json", "simulation"), ("E02_simulacion.json", "simulation")]:
        ruta = tmp_path / "test_configs" / nombre
        ruta.write_text(json.dumps({"type": tipo}))
        archivos.append(ruta)

    assert crear_pruebas.registrar(archivos, registro) == 1
    entradas = json.loads(registro.read_text())["tests"]
    assert entradas[0]["id"] == "t1"
    assert entradas[1] == {"config": "test_configs/E02_simulacion.json", "type": "simulation"}


# Conversaciones y cliente de ElevenLabs


def test_la_transcripcion_no_corta_las_respuestas_largas():
    fragmentos = "x" * 5000  # tres fragmentos largos pueden pasar de 4000 caracteres
    mensajes = [
        {"role": "agent", "tool_results": [{"tool_name": "buscar_documentacion", "result_value": fragmentos}]}
    ]

    assert fragmentos in transcripcion(mensajes)


def test_porcentaje_con_espacio():
    assert porcentaje(0.9) == "90 %"


def test_la_transcripcion_incluye_las_herramientas():
    mensajes = [
        {"role": "agent", "message": "Hola, ¿en qué te ayudo?"},
        {"role": "user", "message": "¿Cuánto cuesta la fibra?"},
        {
            "role": "agent",
            "tool_calls": [{"tool_name": "buscar_documentacion", "params_as_json": '{"pregunta": "precio"}'}],
        },
        {
            "role": "agent",
            "tool_results": [
                {"tool_name": "buscar_documentacion", "result_value": "29 €", "is_error": False}
            ],
        },
        {"role": "agent", "message": "Cuesta veintinueve euros."},
    ]

    texto = transcripcion(mensajes)

    assert texto.splitlines() == [
        "Agente: Hola, ¿en qué te ayudo?",
        "Cliente: ¿Cuánto cuesta la fibra?",
        '[Agente llama a buscar_documentacion con {"pregunta": "precio"}]',
        "[Respuesta de buscar_documentacion: 29 €]",
        "Agente: Cuesta veintinueve euros.",
    ]


class RespuestaFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_el_cliente_manda_la_clave_y_el_prompt_sustituto():
    peticiones = []

    def abrir(peticion, timeout):
        peticiones.append(peticion)
        return RespuestaFalsa(b'{"id": "inv_1", "test_runs": []}')

    cliente = ClienteElevenLabs("clave_falsa", "https://api.ejemplo.test", abrir=abrir)

    assert cliente.lanzar_pruebas("agente_1", ["t1", "t2"], {"prompt": "hola"})["id"] == "inv_1"
    peticion = peticiones[0]
    assert peticion.full_url == "https://api.ejemplo.test/v1/convai/agents/agente_1/run-tests"
    assert peticion.get_header("Xi-api-key") == "clave_falsa"
    cuerpo = json.loads(peticion.data)
    assert cuerpo["tests"] == [{"test_id": "t1"}, {"test_id": "t2"}]
    assert cuerpo["agent_config_override"] == {
        "conversation_config": {"agent": {"prompt": {"prompt": "hola"}}}
    }


def test_el_cliente_explica_los_errores_de_la_api():
    def abrir(peticion, timeout):
        raise urllib.error.HTTPError(
            peticion.full_url, 401, "no", {}, io.BytesIO(b'{"detail": "invalid_api_key"}')
        )

    with pytest.raises(ErrorElevenLabs, match="401.*invalid_api_key"):
        ClienteElevenLabs("mala", abrir=abrir).secretos()


def test_el_cliente_crea_secretos_y_consulta_invocaciones():
    respuestas = iter([b'{"type": "stored", "secret_id": "sec_1", "name": "x"}', b'{"id": "inv_1"}', b""])
    cliente = ClienteElevenLabs("clave", abrir=lambda peticion, timeout: RespuestaFalsa(next(respuestas)))

    assert cliente.crear_secreto("x", "valor") == "sec_1"
    assert cliente.invocacion("inv_1") == {"id": "inv_1"}
    assert cliente.secretos() == []


class ClienteDePruebas:
    def __init__(self, estados):
        self.estados = list(estados)

    def invocacion(self, invocacion_id):
        return {"id": invocacion_id, "test_runs": [{"status": self.estados.pop(0)}]}


def test_esperar_consulta_hasta_que_terminan_las_pruebas():
    cliente = ClienteDePruebas(["pending", "passed"])
    esperas = []

    final = lanzar_pruebas.esperar(
        cliente, {"id": "inv", "test_runs": [{"status": "pending"}]}, dormir=esperas.append
    )

    assert final["test_runs"][0]["status"] == "passed"
    assert esperas == [lanzar_pruebas.ESPERA] * 2


def test_esperar_se_rinde_al_pasar_el_limite():
    reloj = iter([0, 100, lanzar_pruebas.LIMITE + 1])

    with pytest.raises(SystemExit, match="no han terminado en 30 minutos"):
        lanzar_pruebas.esperar(
            ClienteDePruebas(["pending"] * 5),
            {"id": "inv", "test_runs": [{"status": "pending"}]},
            dormir=lambda _: None,
            reloj=lambda: next(reloj),
        )


def test_el_prompt_sustituto_conserva_las_herramientas():
    prompt = lanzar_pruebas.prompt_de_la_version("v1")

    assert set(prompt) >= {"prompt", "llm", "tool_ids"}
    assert prompt["prompt"].startswith("# Quién eres")


def test_guardar_escribe_el_resumen_y_las_conversaciones(tmp_path, monkeypatch):
    monkeypatch.setattr(lanzar_pruebas, "CARPETA_RESULTADOS", tmp_path)
    pruebas = [{"id": "t1", "nombre": "E07 simulacion: Luz", "escenario": "E07", "tipo": "simulacion"}]
    invocacion = {
        "id": "inv_1",
        "test_runs": [
            {
                "test_id": "t1",
                "status": "passed",
                "credits_used": 120,
                "condition_result": {"result": "success", "rationale": {"summary": "Abre la incidencia"}},
                "agent_responses": [{"role": "agent", "message": "Hola"}],
            }
        ],
    }

    resumen = lanzar_pruebas.guardar("v1", invocacion, pruebas)

    assert resumen == [
        {
            "escenario": "E07",
            "tipo": "simulacion",
            "nombre": "E07 simulacion: Luz",
            "estado": "passed",
            "motivo": "Abre la incidencia",
            "creditos": 120,
        }
    ]
    conversacion = json.loads((tmp_path / "v1" / "conversaciones" / "E07_simulacion.json").read_text())
    assert conversacion["transcripcion"] == "Agente: Hola"
    assert json.loads((tmp_path / "v1" / "pruebas.json").read_text())["invocacion"] == "inv_1"


def ejecucion_de_herramienta(mensajes, enviados):
    """Una prueba de herramienta que falla con estos mensajes de ElevenLabs."""
    llamada = {"tool_name": "abrir_incidencia", "params_as_json": json.dumps(enviados)}
    return {
        "status": "failed",
        "condition_result": {"rationale": {"summary": "Parameter evaluation failed", "messages": mensajes}},
        "agent_responses": [{"role": "agent", "tool_calls": [llamada]}],
    }


def test_un_parametro_mal_escrito_en_la_prueba_no_cuenta_como_fallo_del_agente():
    no_encontrado = "Parameter path 'body.contacto' not found in tool call parameters"

    # El agente mandó el contacto y ElevenLabs no lo encontró: falla la prueba, no el agente
    enviado = ejecucion_de_herramienta([no_encontrado], {"contacto": "cliente@example.com"})
    assert lanzar_pruebas.estado_de(enviado) == "error_de_prueba"
    # El agente no lo mandó: eso sí es un fallo del agente
    assert lanzar_pruebas.estado_de(ejecucion_de_herramienta([no_encontrado], {"resumen": "x"})) == "failed"
    # Si ElevenLabs da además otro motivo, también es un fallo del agente
    otro = ejecucion_de_herramienta([no_encontrado, "Value mismatch"], {"contacto": "cliente@example.com"})
    assert lanzar_pruebas.estado_de(otro) == "failed"


def test_las_pruebas_que_se_quedan_sin_cuota_no_cuentan_como_fallo():
    ejecucion = {"status": "failed", "condition_result": {"rationale": {"summary": "Insufficient credits"}}}

    assert lanzar_pruebas.estado_de(ejecucion) == "sin_creditos"


def test_los_parametros_que_no_son_json_no_cuentan():
    llamadas = [{"params_as_json": "no es json"}, {"params_as_json": '{"pregunta": "x"}'}]

    assert lanzar_pruebas.parametros_enviados({"agent_responses": [{"tool_calls": llamadas}]}) == {"pregunta"}


def test_imprimir_no_cuenta_las_pruebas_sin_evaluar(capsys):
    resumen = [
        {"escenario": "E01", "tipo": "simulacion", "estado": "passed", "creditos": 600},
        {"escenario": "E02", "tipo": "simulacion", "estado": "failed", "creditos": 600},
        {"escenario": "E03", "tipo": "simulacion", "estado": "sin_creditos", "creditos": 500},
    ]

    lanzar_pruebas.imprimir(resumen)

    salida = capsys.readouterr().out
    assert "simulacion: 1 de 2 superadas (1 sin evaluar)" in salida
    assert "E03 simulacion   sin_creditos" in salida
    assert "Créditos gastados: 1700" in salida


def test_rehacer_escribe_los_resultados_sin_llamar_a_elevenlabs(tmp_path, monkeypatch):
    monkeypatch.setattr(lanzar_pruebas, "CARPETA_RESULTADOS", tmp_path)
    pruebas = [{"id": "t1", "nombre": "E12 simulacion: Wifi", "escenario": "E12", "tipo": "simulacion"}]
    monkeypatch.setattr(lanzar_pruebas, "pruebas_registradas", lambda: pruebas)
    monkeypatch.setattr(lanzar_pruebas, "ClienteElevenLabs", lambda *_: pytest.fail("no debería llamar"))
    carpeta = tmp_path / "v1"
    carpeta.mkdir()
    sin_cuota = {
        "test_id": "t1",
        "status": "failed",
        "condition_result": {"rationale": {"summary": "Insufficient credits"}},
    }
    (carpeta / "invocacion.json").write_text(json.dumps({"id": "inv_1", "test_runs": [sin_cuota]}))
    (carpeta / "pruebas.json").write_text(json.dumps({"fecha": "2026-12-12T21:30:00+00:00"}))

    assert lanzar_pruebas.main(["--prompt", "v1", "--rehacer"]) == 0

    datos = json.loads((carpeta / "pruebas.json").read_text())
    assert datos["fecha"] == "2026-12-12T21:30:00+00:00"  # la de la ejecución, no la de hoy
    assert datos["pruebas"][0]["estado"] == "sin_creditos"


# Juez


VEREDICTO = {
    "apoyo": {"nota": 1, "justificacion": "Da el precio de la página de tarifas."},
    "inventa": {"nota": 0, "justificacion": "No da datos que no estén en los fragmentos."},
    "escala": {"nota": 1, "justificacion": "No abre incidencias porque no hacía falta."},
}


def respuesta_del_juez(veredicto):
    """Lo que contesta el juez para dar este veredicto. «inventa» se le pregunta al revés."""
    respuesta = dict(veredicto)
    inventa = respuesta.pop("inventa")
    respuesta["no_inventa"] = {**inventa, "nota": 1 - inventa["nota"]}
    return json.dumps(respuesta, ensure_ascii=False)


RESPUESTA = json.loads(respuesta_del_juez(VEREDICTO))


def test_leer_veredicto_acepta_el_json_aunque_venga_con_texto_alrededor():
    texto = "Aquí tienes:\n```json\n" + respuesta_del_juez(VEREDICTO) + "\n```"

    assert juez.leer_veredicto(texto) == VEREDICTO


def test_al_juez_se_le_pregunta_si_no_inventa_y_se_guarda_si_inventa():
    respuesta = {**RESPUESTA, "no_inventa": {"justificacion": "Da un precio que no sale.", "nota": 0}}

    assert juez.leer_veredicto(json.dumps(respuesta))["inventa"]["nota"] == 1


@pytest.mark.parametrize(
    "texto",
    [
        "sin json",
        "{esto no es json}",
        json.dumps({**RESPUESTA, "escala": {"nota": 2, "justificacion": "x"}}),
        json.dumps({**RESPUESTA, "apoyo": {"nota": 1, "justificacion": " "}}),
        json.dumps({"apoyo": RESPUESTA["apoyo"]}),
        json.dumps(VEREDICTO),  # «inventa» en vez de «no_inventa»
    ],
)
def test_leer_veredicto_rechaza_respuestas_mal_formadas(texto):
    with pytest.raises(ValueError):
        juez.leer_veredicto(texto)


class BedrockFalso:
    def __init__(self, textos):
        self.textos = list(textos)
        self.llamadas = []

    def converse(self, **argumentos):
        self.llamadas.append(argumentos)
        return {"output": {"message": {"content": [{"text": self.textos.pop(0)}]}}}


def test_el_juez_repite_la_pregunta_si_la_primera_respuesta_no_vale():
    bedrock = BedrockFalso(["no sé", respuesta_del_juez(VEREDICTO)])
    evaluador = juez.Juez("modelo-falso", cliente=bedrock)

    assert evaluador.evaluar(ESCENARIOS[0], "Cliente: hola") == VEREDICTO
    primera, segunda = bedrock.llamadas
    assert primera["modelId"] == "modelo-falso"
    assert primera["inferenceConfig"]["temperature"] == 0
    assert "Puntúa la conversación" in primera["system"][0]["text"]
    assert len(segunda["messages"]) == 3


def test_el_juez_para_si_falla_dos_veces():
    with pytest.raises(ValueError):
        juez.Juez(cliente=BedrockFalso(["no", "tampoco"])).evaluar(ESCENARIOS[0], "Cliente: hola")


def test_juzgar_recorre_las_conversaciones_de_simulacion(tmp_path, monkeypatch):
    monkeypatch.setattr(juez, "CARPETA_RESULTADOS", tmp_path)
    carpeta = tmp_path / "v1" / "conversaciones"
    carpeta.mkdir(parents=True)
    (carpeta / "E01_simulacion.json").write_text(
        json.dumps({"escenario": "E01", "transcripcion": "Cliente: hola"})
    )
    (carpeta / "E01_herramienta.json").write_text(
        json.dumps({"escenario": "E01", "transcripcion": "no cuenta"})
    )

    resultado = juez.juzgar("v1", juez.Juez("falso", cliente=BedrockFalso([respuesta_del_juez(VEREDICTO)])))

    assert resultado["evaluaciones"] == [{"escenario": "E01", **VEREDICTO}]


def test_no_se_juzgan_las_conversaciones_que_no_llegaron_a_ejecutarse(tmp_path, monkeypatch):
    monkeypatch.setattr(juez, "CARPETA_RESULTADOS", tmp_path)
    carpeta = tmp_path / "v1" / "conversaciones"
    carpeta.mkdir(parents=True)
    ejecutada = {"escenario": "E01", "estado": "passed", "transcripcion": "Cliente: hola"}
    (carpeta / "E01_simulacion.json").write_text(json.dumps(ejecutada))
    (carpeta / "E12_simulacion.json").write_text(json.dumps({"escenario": "E12", "estado": "sin_creditos"}))

    assert [ruta.name for ruta in juez.conversaciones("v1")] == ["E01_simulacion.json"]


def test_juzgar_sin_conversaciones_explica_que_falta(tmp_path, monkeypatch):
    monkeypatch.setattr(juez, "CARPETA_RESULTADOS", tmp_path)

    with pytest.raises(SystemExit, match="lanzar_pruebas"):
        juez.juzgar("v1", juez.Juez("falso", cliente=BedrockFalso([])))


# Etiquetas a mano y acuerdo


def test_kappa_de_cohen():
    pares = [(1, 1), (1, 1), (0, 0), (1, 0)]  # coinciden 3 de 4

    assert acuerdo.kappa_de_cohen(pares) == pytest.approx(0.5)
    # Coinciden justo lo que coincidirían por azar: 0, sin signo menos por el redondeo.
    assert str(acuerdo.kappa_de_cohen([(0, 0), (0, 0), (0, 1)])) == "0.0"
    assert acuerdo.kappa_de_cohen([(1, 1), (1, 1)]) is None
    assert acuerdo.kappa_de_cohen([]) is None


def test_etiquetar_guarda_las_respuestas_y_se_puede_parar(tmp_path, monkeypatch):
    monkeypatch.setattr(juez, "CARPETA_RESULTADOS", tmp_path)
    carpeta = tmp_path / "v1" / "conversaciones"
    carpeta.mkdir(parents=True)
    for escenario in ("E01", "E02"):
        (carpeta / f"{escenario}_simulacion.json").write_text(
            json.dumps({"escenario": escenario, "transcripcion": "x"})
        )
    respuestas = iter(["s", "talvez", "n", "si", "bien", "q"])
    csv_ruta = tmp_path / "etiquetas.csv"

    hechas = etiquetar.etiquetar(["v1"], 30, leer=lambda _: next(respuestas), ruta=csv_ruta)

    assert hechas == 1
    filas = list(csv.DictReader(csv_ruta.open(encoding="utf-8")))
    assert filas == [
        {
            "prompt": "v1",
            "escenario": "E01",
            "apoyo": "1",
            "inventa": "0",
            "escala": "1",
            "comentario": "bien",
        }
    ]


def test_etiquetar_no_repite_lo_ya_etiquetado(tmp_path, monkeypatch):
    monkeypatch.setattr(juez, "CARPETA_RESULTADOS", tmp_path)
    carpeta = tmp_path / "v1" / "conversaciones"
    carpeta.mkdir(parents=True)
    (carpeta / "E01_simulacion.json").write_text(json.dumps({"escenario": "E01", "transcripcion": "x"}))
    csv_ruta = tmp_path / "etiquetas.csv"
    etiquetar.anadir_etiqueta(
        {"prompt": "v1", "escenario": "E01", "apoyo": 1, "inventa": 0, "escala": 1}, csv_ruta
    )

    assert (
        etiquetar.etiquetar(["v1"], 30, leer=lambda _: pytest.fail("no debería preguntar"), ruta=csv_ruta)
        == 0
    )


def test_el_acuerdo_compara_juez_y_etiquetas(tmp_path, monkeypatch):
    monkeypatch.setattr(acuerdo, "CARPETA_RESULTADOS", tmp_path)
    (tmp_path / "v1").mkdir()
    evaluaciones = [
        {"escenario": "E01", **VEREDICTO},
        {"escenario": "E02", **{**VEREDICTO, "escala": {"nota": 0, "justificacion": "x"}}},
    ]
    (tmp_path / "v1" / "juez.json").write_text(json.dumps({"evaluaciones": evaluaciones}))
    etiquetas = [
        {"prompt": "v1", "escenario": "E01", "apoyo": "1", "inventa": "0", "escala": "1"},
        {"prompt": "v1", "escenario": "E02", "apoyo": "1", "inventa": "1", "escala": "0"},
        {"prompt": "v1", "escenario": "E09", "apoyo": "1", "inventa": "0", "escala": "1"},
    ]

    resultado = acuerdo.calcular(acuerdo.emparejar(["v1", "v2"], etiquetas))

    assert resultado["conversaciones"] == 2
    assert resultado["acuerdo"] == pytest.approx(5 / 6)
    assert resultado["por_criterio"]["inventa"]["coincidencias"] == 1


# Informe y medida de la búsqueda


def test_el_informe_sin_resultados_dice_pendiente(tmp_path):
    texto = informe.construir(tmp_path)

    # Sin pruebas ni notas no hay tabla, solo una línea que dice que faltan
    assert "| Prompt v1" not in texto
    assert "notas del juez, con el prompt v1 y el v2: pendiente" in texto
    # Las etiquetas a mano son opcionales: sin ellas no sale la línea del acuerdo
    assert "Acuerdo del juez" not in texto


def test_el_informe_pone_primero_lo_medido(tmp_path):
    (tmp_path / "busqueda_api.json").write_text(
        json.dumps({"descripcion": "Búsqueda con embeddings de Titan", "aciertos": 17, "total": 20})
    )

    lineas = informe.construir(tmp_path).splitlines()

    assert "en 17 de 20 preguntas" in lineas[0]
    assert lineas[1] == informe.LINEA_PRUEBAS_PENDIENTES


def test_el_informe_cuenta_pruebas_y_notas(tmp_path):
    (tmp_path / "v1").mkdir()
    pruebas = [{"tipo": "simulacion", "estado": "passed"}, {"tipo": "simulacion", "estado": "failed"}]
    (tmp_path / "v1" / "pruebas.json").write_text(json.dumps({"pruebas": pruebas}))
    (tmp_path / "v1" / "juez.json").write_text(
        json.dumps({"evaluaciones": [{"escenario": "E01", **VEREDICTO}]})
    )
    (tmp_path / "busqueda_palabras.json").write_text(
        json.dumps({"descripcion": "Búsqueda por palabras", "aciertos": 14, "total": 20})
    )
    (tmp_path / "acuerdo.json").write_text(
        json.dumps(
            {
                "acuerdo": 0.9,
                "conversaciones": 25,
                "por_criterio": {c: {"kappa": 0.8 if c != "escala" else None} for c in juez.CRITERIOS},
            }
        )
    )

    texto = informe.construir(tmp_path)

    assert "| Pruebas de simulación superadas | 1 de 2 | pendiente |" in texto
    assert "| Juez: no inventa datos | 1 de 1 | pendiente |" in texto
    assert "en 14 de 20 preguntas" in texto
    assert "Titan, en la API desplegada: pendiente" in texto
    assert "90 % en 25 conversaciones" in texto
    assert "escala sin definir" in texto


def test_el_informe_no_cuenta_las_pruebas_sin_evaluar(tmp_path):
    (tmp_path / "v1").mkdir()
    pruebas = [
        {"tipo": "simulacion", "estado": "passed"},
        {"tipo": "simulacion", "estado": "sin_creditos"},
        {"tipo": "herramienta", "estado": "error_de_prueba"},
    ]
    (tmp_path / "v1" / "pruebas.json").write_text(json.dumps({"pruebas": pruebas}))

    texto = informe.construir(tmp_path)

    assert "| Pruebas de simulación superadas | 1 de 1 (1 sin evaluar) | pendiente |" in texto
    assert "| Pruebas de herramienta superadas | pendiente | pendiente |" in texto
    assert (
        "Pruebas sin evaluar con el prompt v1: 1 por un error en cómo estaban escritas "
        "y 1 por falta de cuota en ElevenLabs."
    ) in texto


def test_actualizar_readme_solo_toca_lo_que_hay_entre_las_marcas(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(
        f"antes\n{informe.MARCA_INICIO}\nviejo\n{informe.MARCA_FIN}\ndespués\n", encoding="utf-8"
    )

    informe.actualizar_readme("nuevo", readme)

    assert (
        readme.read_text(encoding="utf-8")
        == f"antes\n{informe.MARCA_INICIO}\nnuevo\n{informe.MARCA_FIN}\ndespués\n"
    )
    readme.write_text("sin marcas", encoding="utf-8")
    with pytest.raises(ValueError):
        informe.actualizar_readme("nuevo", readme)


def test_medir_cuenta_aciertos_entre_los_tres_primeros():
    preguntas = {
        "con_respuesta": [{"pregunta": "a", "pagina": "roaming"}, {"pregunta": "b", "pagina": "factura"}],
        "sin_respuesta": ["c"],
    }
    respuestas = {"a": [("tarifas", 0.9), ("roaming", 0.8)], "b": [("roaming", 0.5)], "c": [("router", 0.3)]}

    resultado = medir_busqueda.medir(lambda p: respuestas[p], preguntas)

    assert (resultado["aciertos"], resultado["total"]) == (1, 2)
    assert resultado["detalle"][0]["puesto"] == 2
    assert resultado["sin_respuesta"] == [{"pregunta": "c", "mejor_pagina": "router", "parecido": 0.3}]


def test_la_medida_por_palabras_funciona_en_local():
    buscar = medir_busqueda.buscador_local("palabras")

    paginas = [pagina for pagina, _ in buscar("¿Dónde está el PUK de la SIM?")]

    assert "sim-y-esim" in paginas


def test_la_medida_contra_la_api_traduce_el_titulo_a_archivo():
    def abrir(peticion, timeout):
        assert peticion.get_header("X-clave-agente") == "clave"
        cuerpo = {
            "fragmentos": [{"pagina": "Roaming", "parecido": 0.7}, {"pagina": "Desconocida", "parecido": 0.1}]
        }
        return RespuestaFalsa(json.dumps(cuerpo).encode())

    buscar = medir_busqueda.buscador_api("https://api.ejemplo.test/", "clave", abrir=abrir)

    assert buscar("roaming en Suiza") == [("roaming", 0.7), ("Desconocida", 0.1)]
