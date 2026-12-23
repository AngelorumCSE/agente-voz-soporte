"""Revisa los datos que manda el agente antes de usarlos.

El agente es un modelo de lenguaje y puede equivocarse. Si un dato no vale, la API le dice qué falla
y él puede volver a pedírselo al cliente.
"""

import re

# Las categorías y los límites también están escritos en agente/tool_configs/, que es donde los lee
# el agente. tests/test_agente.py comprueba que coinciden
CATEGORIAS = ("averia", "factura", "contrato", "consulta", "reclamacion", "otro")
LIMITES = {"pregunta": (3, 300), "resumen": (10, 1000), "contacto": (5, 120)}  # en caracteres


class DatoNoValido(ValueError):
    """El mensaje del error es lo que se le contesta al agente."""


def validar_pregunta(datos: dict) -> str:
    return leer_texto(datos, "pregunta")


def validar_incidencia(datos: dict) -> dict:
    if datos.get("categoria") not in CATEGORIAS:
        raise DatoNoValido(f"La categoría tiene que ser una de estas: {', '.join(CATEGORIAS)}")
    return {
        "resumen": leer_texto(datos, "resumen"),
        "categoria": datos["categoria"],
        "contacto": limpiar_contacto(leer_texto(datos, "contacto")),
    }


def leer_texto(datos: dict, campo: str) -> str:
    texto = datos.get(campo)
    minimo, maximo = LIMITES[campo]
    if not isinstance(texto, str) or not minimo <= len(texto.strip()) <= maximo:
        raise DatoNoValido(f"«{campo}» tiene que ser un texto de {minimo} a {maximo} caracteres")
    return texto.strip()


def limpiar_contacto(texto: str) -> str:
    """Acepta un correo o un teléfono, y le quita los espacios: «600 12 34 56» -> «600123456»."""
    correo = texto.replace(" ", "").lower()
    if re.fullmatch(r"[^@]+@[^@]+\.[a-z]{2,}", correo):
        return correo
    telefono = re.sub(r"[\s.()-]", "", texto)
    if re.fullmatch(r"\+?\d{9,15}", telefono):
        return telefono
    raise DatoNoValido("El contacto tiene que ser un correo electrónico o un teléfono")
