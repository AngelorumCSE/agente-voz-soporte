from __future__ import annotations

import pytest

from soporte.troceado import trocear_carpeta, trocear_pagina

PAGINA = """# Roaming

> Tervalia es una empresa ficticia.

Texto de presentación.

## En la Unión Europea

Usas tu tarifa igual que en España.

### Islandia y Noruega

También cuentan.

## Fuera de la Unión Europea



Hay que activarlo en la app.

## Vacío

"""


def test_cada_apartado_es_un_fragmento():
    fragmentos = trocear_pagina(PAGINA, "roaming.md")

    assert [f.seccion for f in fragmentos] == ["General", "En la Unión Europea", "Fuera de la Unión Europea"]
    assert all(f.pagina == "Roaming" and f.archivo == "roaming.md" for f in fragmentos)


def test_el_aviso_de_ficcion_no_se_indexa():
    textos = " ".join(f.texto for f in trocear_pagina(PAGINA, "roaming.md"))

    assert "ficticia" not in textos


def test_los_subapartados_se_quedan_en_su_apartado():
    union_europea = trocear_pagina(PAGINA, "roaming.md")[1]

    assert "### Islandia y Noruega" in union_europea.texto
    assert "También cuentan." in union_europea.texto


def test_se_quitan_las_lineas_en_blanco_que_sobran():
    fuera = trocear_pagina(PAGINA, "roaming.md")[2]

    assert fuera.texto == "Hay que activarlo en la app."


def test_los_identificadores_salen_del_archivo_y_del_apartado():
    ids = [f.id for f in trocear_pagina(PAGINA, "roaming.md")]

    assert ids == ["roaming#general", "roaming#en-la-union-europea", "roaming#fuera-de-la-union-europea"]


def test_el_texto_para_buscar_lleva_la_pagina_y_el_apartado():
    fragmento = trocear_pagina(PAGINA, "roaming.md")[2]

    assert fragmento.texto_para_buscar().startswith("Roaming. Fuera de la Unión Europea.\n")


def test_una_pagina_sin_titulo_es_un_error():
    with pytest.raises(ValueError, match="falta el título"):
        trocear_pagina("## Apartado\nTexto", "mal.md")


def test_dos_apartados_con_el_mismo_titulo_son_un_error():
    with pytest.raises(ValueError, match="mismo título"):
        trocear_pagina("# P\n## Igual\nuno\n## Igual\ndos\n", "p.md")


def test_una_carpeta_sin_paginas_es_un_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        trocear_carpeta(tmp_path)


def test_la_documentacion_real_se_trocea_bien(fragmentos_reales):
    paginas = {f.archivo for f in fragmentos_reales}

    assert 15 <= len(paginas) <= 20
    assert len({f.id for f in fragmentos_reales}) == len(fragmentos_reales)
    # Un apartado muy largo mezclaría temas. Si alguno crece tanto, conviene partirlo en dos en la
    # propia documentación.
    assert all(len(f.texto) <= 1500 for f in fragmentos_reales)
