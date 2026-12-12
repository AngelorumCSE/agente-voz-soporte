"""Configuración de la API, leída de variables de entorno.

En Lambda las pone la plantilla infra/template.yaml; en local salen del archivo .env.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

# El índice va junto al código: backend/indice/indice.json (en Lambda, /var/task/indice/indice.json).
RUTA_INDICE = Path(__file__).resolve().parent.parent / "indice" / "indice.json"


@dataclass(frozen=True)
class Configuracion:
    clave: str  # lo que tiene que traer la cabecera X-Clave-Agente; vacía, la API lo rechaza todo
    tabla: str | None = None  # tabla de DynamoDB; sin tabla, las incidencias se guardan en memoria
    modo_busqueda: str = "embeddings"  # o «palabras»
    ruta_indice: Path = RUTA_INDICE
    dias_conservacion: int = 90  # días que DynamoDB guarda cada incidencia
    umbral: float = 0.0  # parecido mínimo para devolver un fragmento (con embeddings, de 0 a 1)

    @classmethod
    def desde_entorno(cls, entorno: Mapping[str, str] | None = None) -> Configuracion:
        e = os.environ if entorno is None else entorno
        return cls(
            clave=e.get("CABECERA_SECRETA", ""),
            tabla=e.get("TABLA_INCIDENCIAS") or None,
            modo_busqueda=e.get("MODO_BUSQUEDA", "embeddings"),
            ruta_indice=Path(e.get("RUTA_INDICE") or RUTA_INDICE),
            dias_conservacion=int(e.get("DIAS_CONSERVACION", 90)),
            umbral=float(e.get("UMBRAL_PARECIDO", 0)),
        )
