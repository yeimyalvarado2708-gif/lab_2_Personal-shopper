"""Descarga de la última respuesta (RF-32 a RF-35, D-19; spec 5.8; ADR-0001).

Flujo del laboratorio 3: **obtener** la última respuesta → **validar** →
**codificar** en UTF-8 → **entregar** la descarga (esto último lo hace
``app.py`` con ``st.download_button``).

- ``ultima_respuesta()`` obtiene el texto de ``st.session_state.ultima``.
- ``codificar_respuesta()`` lo valida y lo convierte en bytes UTF-8.

Funciones puras: no usan Streamlit, no leen ni escriben archivos, no llaman a
ninguna API y no modifican lo que reciben (CA-04). Si no hay nada para
descargar devuelven ``None`` en lugar de lanzar ``ErrorValidacion``: no tener
respuesta es un estado normal de la app, no un error del cliente (5.8.3).

T-43: esqueleto para las pruebas (TDD). T-44: funciones completas, salvo el
texto con solo espacios, que se completa en T-48.
"""

from __future__ import annotations

NOMBRE_ARCHIVO = "respuesta.txt"
TIPO_MIME = "text/plain"
AVISO_SIN_RESPUESTA = "Todavía no hay una respuesta para descargar."


def ultima_respuesta(ultima: dict | None) -> str | None:
    """Texto de ``ultima["resultado"]["respuesta"]`` sin cambios, o ``None`` (spec 5.8.1).

    Devuelve ``None`` si no hay consulta, si la última terminó en un error del
    servicio (``resultado`` es ``None``), si ``resultado`` no tiene la clave
    ``respuesta`` o si ``respuesta`` no es texto. No decide si el texto está
    vacío: eso lo hace ``codificar_respuesta()``.
    """
    if ultima is None:
        return None
    resultado = ultima.get("resultado")
    if not isinstance(resultado, dict):  # None: la consulta terminó en un error del servicio
        return None
    texto = resultado.get("respuesta")
    if not isinstance(texto, str):
        return None
    return texto


def codificar_respuesta(texto: str | None) -> bytes | None:
    """El texto en UTF-8 (sin BOM) y sin cambios, o ``None`` (spec 5.8.2).

    Devuelve ``None`` si ``texto`` es ``None``, está vacío o tiene solo
    espacios (RF-33).
    """
    # T-44: a propósito, todavía no se rechaza el texto con solo espacios
    # (caso pendiente para el CI en rojo; se completa en T-48).
    if not texto:
        return None
    return texto.encode("utf-8")
