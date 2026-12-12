"""Validación de lo que llega a la API. Lo que no cumple se rechaza con un error 400."""

from __future__ import annotations

import re
from typing import Any

from .incidencias import CATEGORIAS, Incidencia

# Longitud mínima y máxima de cada campo de texto, en caracteres.
LIMITES = {"pregunta": (3, 300), "resumen": (10, 1000), "contacto": (5, 120)}

_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")  # algo@algo.algo
_TELEFONO = re.compile(r"^\+?\d{9,15}$")  # de 9 a 15 cifras, con un + delante si se quiere


class ErrorDeEntrada(ValueError):
    """Un dato que no vale. Lleva el campo que falla y el código HTTP con el que contestar."""

    def __init__(self, mensaje: str, campo: str | None = None, estado: int = 400) -> None:
        super().__init__(mensaje)
        self.campo = campo
        self.estado = estado


def validar_busqueda(datos: dict[str, Any]) -> str:
    """Devuelve la pregunta de una petición a /buscar."""
    _solo_estos_campos(datos, {"pregunta"})
    return _texto(datos, "pregunta")


def validar_incidencia(datos: dict[str, Any]) -> Incidencia:
    """Devuelve la incidencia de una petición a /incidencias."""
    _solo_estos_campos(datos, {"resumen", "categoria", "contacto"})
    resumen = _texto(datos, "resumen")
    categoria = str(datos.get("categoria", "")).strip().lower()
    if categoria not in CATEGORIAS:
        raise ErrorDeEntrada(f"Categoría no válida. Usa una de estas: {', '.join(CATEGORIAS)}", "categoria")
    contacto = normalizar_contacto(_texto(datos, "contacto"))
    return Incidencia(resumen, categoria, contacto)


def normalizar_contacto(texto: str) -> str:
    """Acepta un correo o un teléfono y lo devuelve sin espacios.

    Por voz es normal que el teléfono llegue con espacios o puntos: «600 12 34 56».
    """
    if "@" in texto:
        correo = texto.replace(" ", "").lower()
        if not _CORREO.match(correo):
            raise ErrorDeEntrada("El correo de contacto no parece válido", "contacto")
        return correo
    telefono = re.sub(r"[\s.()-]", "", texto)
    if not _TELEFONO.match(telefono):
        raise ErrorDeEntrada("El contacto tiene que ser un correo electrónico o un teléfono", "contacto")
    return telefono


def _texto(datos: dict[str, Any], campo: str) -> str:
    """El campo como texto, sin espacios repetidos y dentro de sus límites de longitud."""
    valor = datos.get(campo)
    if not isinstance(valor, str):
        raise ErrorDeEntrada(f"Falta el campo «{campo}» o no es texto", campo)
    valor = " ".join(valor.split())
    minimo, maximo = LIMITES[campo]
    if not minimo <= len(valor) <= maximo:
        raise ErrorDeEntrada(f"«{campo}» tiene que tener entre {minimo} y {maximo} caracteres", campo)
    return valor


def _solo_estos_campos(datos: dict[str, Any], permitidos: set[str]) -> None:
    """Rechaza los campos que no se esperan, para que un error de escritura no pase sin avisar."""
    sobrantes = sorted(set(datos) - permitidos)
    if sobrantes:
        raise ErrorDeEntrada(f"Campos no admitidos: {', '.join(sobrantes)}", sobrantes[0])
