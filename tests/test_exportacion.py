"""Pruebas de T-43: src/exportacion.py (RF-32 a RF-35, D-19; spec 5.8; ADR-0001).

Escritas antes de implementar (TDD): con el esqueleto de T-43 todas fallan con
``NotImplementedError``. Son funciones puras, así que se prueban sin red, sin
disco y sin Streamlit. El contenido exacto del archivo (CA-01) se prueba aquí,
porque ``AppTest`` no expone los bytes de ``st.download_button``.

Caso pendiente para el CI en rojo de T-48: texto con solo espacios (CA-02),
``test_texto_con_solo_espacios_no_se_exporta``. No se marca con ``skip`` ni
``xfail``: debe fallar de verdad hasta T-48.
"""

import builtins
import copy

import pytest

from src.exportacion import codificar_respuesta, ultima_respuesta

BOM_UTF8 = b"\xef\xbb\xbf"

TEXTO_CON_TILDES = (
    "La compra es el jueves y la lista se recibe todo el miércoles. Gracias, señora Peña."
)
TEXTO_DEMO = "[RESPUESTA SIMULADA] El cargo es del 15% entre ₡15.000 y ₡40.000."
MENSAJE_RF21 = "No tengo esa información. Escríbanos por WhatsApp al 8888-0000 y con gusto le ayudamos."
MENSAJE_RF21_PRODUCTOS = (
    "No tenemos marcas ni precios de productos de PriceSmart. Puede revisarlos en la página "
    "oficial de PriceSmart o escribirme por WhatsApp al 8888-0000 y con gusto le ayudo con la búsqueda."
)


def consulta(resultado, error=None):
    """Lo que ``app.py`` guarda en ``st.session_state.ultima``."""
    return {"pregunta": "¿Cómo pago?", "resultado": resultado, "error": error}


# ---------- ultima_respuesta() (spec 5.8.1) ----------

def test_sin_consulta_no_hay_respuesta():
    """CA-02: al abrir la app, ``ultima`` es ``None``."""
    assert ultima_respuesta(None) is None


def test_error_del_servicio_no_hay_respuesta():
    """CA-02 y RF-34: si la última consulta falló, no se ofrece ninguna respuesta."""
    ultima = consulta(None, error="No hay conexión. Revise su internet e intente de nuevo.")
    assert ultima_respuesta(ultima) is None


def test_resultado_sin_la_clave_respuesta_no_hay_respuesta():
    assert ultima_respuesta(consulta({"fuentes": []})) is None


@pytest.mark.parametrize("valor", [None, 123, b"bytes", ["lista"]])
def test_respuesta_que_no_es_texto_no_se_devuelve(valor):
    assert ultima_respuesta(consulta({"respuesta": valor})) is None


def test_con_el_audio_fallido_el_texto_se_devuelve_igual():
    """CA-03 y RF-19: falló ElevenLabs, no el texto."""
    ultima = consulta({
        "respuesta": "Puede hacer el SINPE Móvil al 8888-0000.",
        "audio": None,
        "aviso_audio": "El audio no está disponible en este momento.",
    })
    assert ultima_respuesta(ultima) == "Puede hacer el SINPE Móvil al 8888-0000."


@pytest.mark.parametrize("mensaje", [MENSAJE_RF21, MENSAJE_RF21_PRODUCTOS])
def test_los_mensajes_fijos_de_rf21_tambien_se_devuelven(mensaje):
    """RF-32: son la respuesta que vio el cliente y traen el WhatsApp."""
    ultima = consulta({"respuesta": mensaje, "fuentes": [], "audio": None,
                       "informacion_suficiente": False})
    assert ultima_respuesta(ultima) == mensaje


def test_el_texto_se_devuelve_sin_cambios():
    """Con el prefijo del modo demo, ₡ y espacios en los extremos: tal cual."""
    texto = f"  {TEXTO_DEMO}\n"
    assert ultima_respuesta(consulta({"respuesta": texto})) == texto


def test_ultima_respuesta_no_modifica_lo_que_recibe():
    """5.8.3 y CA-04: no cambia ``st.session_state.ultima``."""
    ultima = consulta({"respuesta": TEXTO_CON_TILDES, "audio": b"ID3-audio-falso",
                       "fuentes": ["FAQ-09"]})
    antes = copy.deepcopy(ultima)
    ultima_respuesta(ultima)
    assert ultima == antes


# ---------- codificar_respuesta() (spec 5.8.2) ----------

def test_texto_con_tildes_y_enie_se_codifica_exacto_en_utf8():
    """CA-01: al decodificar los bytes, el texto es idéntico."""
    datos = codificar_respuesta(TEXTO_CON_TILDES)
    assert isinstance(datos, bytes)
    assert datos == TEXTO_CON_TILDES.encode("utf-8")
    assert datos.decode("utf-8") == TEXTO_CON_TILDES


def test_el_archivo_no_lleva_bom():
    """ADR-0001: UTF-8 sin BOM, para no cambiar los bytes del contenido."""
    assert not codificar_respuesta(TEXTO_CON_TILDES).startswith(BOM_UTF8)


def test_el_prefijo_del_modo_demo_y_los_colones_se_exportan_sin_cambios():
    datos = codificar_respuesta(TEXTO_DEMO)
    assert datos.decode("utf-8") == TEXTO_DEMO
    assert "₡".encode("utf-8") in datos


def test_el_texto_no_se_recorta_ni_se_prepara_para_la_voz():
    """5.8.2: no se quitan espacios y no se aplica RF-26 (montos en palabras)."""
    texto = "  El total es ₡36.500.\nSINPE al 8888-0000.  "
    assert codificar_respuesta(texto) == texto.encode("utf-8")


@pytest.mark.parametrize("texto", [None, ""])
def test_sin_texto_no_se_exporta(texto):
    """CA-02: no se crea un archivo vacío."""
    assert codificar_respuesta(texto) is None


def test_texto_con_solo_espacios_no_se_exporta():
    """CA-02. Caso pendiente para el CI en rojo de T-48 (``texto.strip() == ""``)."""
    assert codificar_respuesta("   \n") is None


# ---------- las dos funciones (spec 5.8.3, CA-04) ----------

def test_ninguna_de_las_dos_abre_archivos(monkeypatch):
    """CA-04 y RF-35: el archivo se arma en memoria, sin tocar el disco."""
    def prohibido(*args, **kwargs):
        raise AssertionError("La exportación intentó abrir un archivo.")

    monkeypatch.setattr(builtins, "open", prohibido)
    texto = ultima_respuesta(consulta({"respuesta": TEXTO_CON_TILDES}))
    assert codificar_respuesta(texto) == TEXTO_CON_TILDES.encode("utf-8")
