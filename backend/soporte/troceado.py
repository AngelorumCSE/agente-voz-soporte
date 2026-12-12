"""Trocea las páginas de la documentación por apartados.

Cada página de docs_empresa/ es un Markdown con un título «# » y apartados «## ». Cada apartado
pasa a ser un fragmento, así la búsqueda devuelve trozos que tratan de una sola cosa: los precios
de la fibra por un lado y la permanencia por otro, aunque estén en la misma página.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .texto import slug

# Nombre del fragmento que forma el texto que hay entre el título y el primer apartado.
INTRODUCCION = "General"


@dataclass(frozen=True)
class Fragmento:
    id: str  # «roaming#barcos-y-aviones»: el archivo y el título del apartado
    archivo: str  # «roaming.md»
    pagina: str  # el título de la página: «Roaming»
    seccion: str  # el título del apartado: «Barcos y aviones»
    texto: str  # el contenido del apartado, sin su título

    def texto_para_buscar(self) -> str:
        """Lo que se compara con la pregunta del cliente.

        Lleva delante el título de la página y el del apartado porque muchos apartados no
        repiten el tema en su texto: «Cómo comprar un Bono Viaje» no dice «roaming» en ningún sitio.
        """
        return f"{self.pagina}. {self.seccion}.\n{self.texto}"


def trocear_pagina(markdown: str, archivo: str) -> list[Fragmento]:
    """Convierte una página en una lista de fragmentos, uno por apartado."""
    pagina = None
    apartados: list[tuple[str, list[str]]] = [(INTRODUCCION, [])]  # (título, líneas del texto)

    # 1. Repartir las líneas: el título de la página, los títulos de apartado y el texto de cada uno.
    for linea in markdown.splitlines():
        if pagina is None and linea.startswith("# "):
            pagina = linea[2:].strip()
        elif linea.startswith("## "):
            apartados.append((linea[3:].strip(), []))
        elif linea.startswith(">"):
            # Los avisos, como el de que la empresa es ficticia, no se indexan: están en todas las
            # páginas y saldrían en todas las búsquedas.
            continue
        else:
            apartados[-1][1].append(linea.rstrip())

    if not pagina:
        raise ValueError(f"{archivo}: falta el título de la página (una línea que empiece por «# »)")

    # 2. Cada apartado con texto se convierte en un fragmento. Se deja como mucho una línea en
    # blanco seguida, para que el texto quede limpio.
    fragmentos = []
    for seccion, lineas in apartados:
        texto = re.sub(r"\n{3,}", "\n\n", "\n".join(lineas)).strip()
        if texto:
            identificador = f"{Path(archivo).stem}#{slug(seccion)}"
            fragmentos.append(Fragmento(identificador, archivo, pagina, seccion, texto))

    # 3. Dos apartados con el mismo título tendrían el mismo identificador.
    identificadores = [f.id for f in fragmentos]
    if len(set(identificadores)) != len(identificadores):
        raise ValueError(f"{archivo}: hay dos apartados con el mismo título")
    return fragmentos


def trocear_carpeta(carpeta: Path) -> list[Fragmento]:
    """Trocea todas las páginas .md de la carpeta, en orden alfabético."""
    rutas = sorted(Path(carpeta).glob("*.md"))
    if not rutas:
        raise FileNotFoundError(f"No hay páginas .md en {carpeta}")
    fragmentos: list[Fragmento] = []
    for ruta in rutas:
        fragmentos += trocear_pagina(ruta.read_text(encoding="utf-8"), ruta.name)
    return fragmentos
