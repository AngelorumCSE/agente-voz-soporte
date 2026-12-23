"""Parte la documentación en trozos pequeños, que aquí se llaman fragmentos.

Cada página de docs_empresa/ tiene un título («# Roaming») y varios apartados («## Barcos y
aviones»). Cada apartado es un fragmento. Así la búsqueda devuelve justo lo que hace falta para
contestar, por ejemplo los precios de la fibra, y no la página entera.
"""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Fragmento:
    archivo: str  # «roaming.md»
    pagina: str  # el título de la página: «Roaming»
    seccion: str  # el título del apartado: «Barcos y aviones»
    texto: str

    def texto_para_buscar(self) -> str:
        """El texto con los dos títulos delante. Hacen falta porque muchos apartados no dicen de
        qué hablan: «Cómo comprar un Bono Viaje» no nombra el roaming en ningún sitio."""
        return f"{self.pagina}. {self.seccion}.\n{self.texto}"


def trocear_pagina(markdown: str, archivo: str) -> list[Fragmento]:
    # Todas las páginas avisan de que la empresa es inventada, en una línea que empieza por «>».
    # Se quita porque saldría en todas las búsquedas
    markdown = re.sub(r"^>.*\n", "", markdown, flags=re.MULTILINE)

    principio, *apartados = re.split(r"^## ", markdown, flags=re.MULTILINE)
    titulo, _, introduccion = principio.partition("\n")
    trozos = [("General", introduccion)]  # lo que haya antes del primer apartado
    for apartado in apartados:
        seccion, _, texto = apartado.partition("\n")
        trozos.append((seccion, texto))

    return [
        Fragmento(archivo, titulo.removeprefix("# "), seccion, texto.strip())
        for seccion, texto in trozos
        if texto.strip()
    ]


def trocear_carpeta(carpeta: Path) -> list[Fragmento]:
    """Los fragmentos de todas las páginas, en orden alfabético."""
    fragmentos = []
    for ruta in sorted(carpeta.glob("*.md")):
        fragmentos += trocear_pagina(ruta.read_text(encoding="utf-8"), ruta.name)
    return fragmentos
