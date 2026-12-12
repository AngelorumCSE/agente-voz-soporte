"""Normalización de texto en español para la búsqueda por palabras.

La usan BM25 (busqueda.py) y los embeddings falsos de las pruebas. No es un analizador completo
del español: hace lo justo para que «Facturas» y «factura» cuenten como la misma palabra.
"""

from __future__ import annotations

import re
import unicodedata

# Una «palabra» es cualquier tira seguida de letras sin tilde o de cifras.
_PALABRA = re.compile(r"[a-z0-9]+")

# Palabras tan frecuentes que no ayudan a distinguir un texto de otro. Van sin tildes porque se
# comparan cuando ya se las hemos quitado al texto.
_VACIAS = """
a al algo algun alguna algunas alguno algunos ante antes aqui asi como con contra cual
cuando de del desde donde dos e el ella ellas ellos en entre era es esa ese eso esta este
esto estos estas fue ha han hay hola la las le les lo los me mi mis mucho muy mas ni no nos
o os para pero poco por porque pues que quien se sea si sin sobre su sus tambien te ti tu
tus un una uno unos unas y ya yo vosotros vuestra vuestro vuestras vuestros
"""
PALABRAS_VACIAS = frozenset(_VACIAS.split())


def sin_tildes(texto: str) -> str:
    """Pasa el texto a minúsculas y le quita las tildes y las diéresis. La ñ se queda en n."""
    # NFD separa cada letra de su tilde («á» pasa a ser «a» seguida de «´»). Después se tiran
    # las tildes, que Unicode clasifica como «Mn».
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    return "".join(letra for letra in descompuesto if unicodedata.category(letra) != "Mn")


def raiz(palabra: str) -> str:
    """Quita los plurales más comunes: «condiciones» > «condicion», «meses» > «mes»."""
    if len(palabra) > 6 and palabra.endswith("ciones"):
        return palabra[:-6] + "cion"
    # Plural en -es detrás de consonante: «moviles» > «movil», «redes» > «red».
    if len(palabra) > 4 and palabra.endswith("es") and palabra[-3] in "dlnrsz":
        return palabra[:-2]
    # El resto de plurales: «datos» > «dato», «facturas» > «factura».
    if len(palabra) > 3 and palabra.endswith("s"):
        return palabra[:-1]
    return palabra


def palabras(texto: str) -> list[str]:
    """Las palabras del texto que aportan significado, sin tildes y sin plural."""
    return [raiz(p) for p in _PALABRA.findall(sin_tildes(texto)) if p not in PALABRAS_VACIAS]


def slug(texto: str) -> str:
    """Convierte un título en identificador: «Fuera de la UE» > «fuera-de-la-ue»."""
    return "-".join(_PALABRA.findall(sin_tildes(texto)))
