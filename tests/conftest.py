"""Datos de prueba que pytest pasa a las funciones que los piden por su nombre."""

from __future__ import annotations

import pytest

from soporte.troceado import Fragmento, trocear_carpeta
from tests.ayudas import DOCS


@pytest.fixture(scope="session")
def fragmentos_reales() -> list[Fragmento]:
    """Los fragmentos de la documentación de verdad, troceada una sola vez para todas las pruebas."""
    return trocear_carpeta(DOCS)


@pytest.fixture
def fragmentos() -> list[Fragmento]:
    """Cuatro fragmentos inventados, para las pruebas que no deben depender de la documentación real."""
    return [
        Fragmento("a#precios", "a.md", "Tarifas de fibra", "Precios", "La Fibra 600 Mb cuesta 29 € al mes."),
        Fragmento("b#roaming", "b.md", "Roaming", "Zona 1", "Bono Viaje Zona 1 para Estados Unidos: 10 €."),
        Fragmento(
            "c#router", "c.md", "Router y wifi", "Contraseña", "Cambia la contraseña del wifi en la app."
        ),
        Fragmento("d#factura", "d.md", "Factura", "Cobro", "La factura se cobra el día 5 de cada mes."),
    ]
