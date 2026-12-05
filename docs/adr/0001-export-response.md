# ADR-0001: Exportación de la última respuesta

**Estado:** Propuesto *(pasa a Aceptado cuando Yeimy lo apruebe, antes de T-43)*
**Fecha:** 2026-12-04
**Autora:** Yeimy Alvarado
**Relacionado con:** `intent.md` v1.2 (sección 9) · `spec.md` v1.17 (D-19, RF-32 a RF-35, RNF-17, 5.8) · `plan.md` v1.45 (T-40 a T-50) · Laboratorio 3

---

## Contexto

El cliente pide descargar la última respuesta de Gemini como `respuesta.txt` (UTF-8), sin hacer otra llamada a Gemini ni a ElevenLabs y sin perder las funciones de texto y voz (Laboratorio 3, CA-01 a CA-04).

**Restricciones:**

- **CA-04:** la exportación no llama a servicios externos, no escribe archivos persistentes en el servidor y no cambia el historial ni el audio.
- **Laboratorio:** una sola funcionalidad, sin bases de datos, sin cambiar de framework (Streamlit, D-01), sin servicios de pago y sin exportar claves, metadatos privados ni el historial completo.
- **Proyecto:** el historial y la última respuesta viven solo en `st.session_state` (RNF-15). La app puede atender varias sesiones a la vez, porque cada navegador es una sesión.
- La lógica se debe poder probar sin servicios externos.

**Dato disponible:** después de cada consulta, `app.py` guarda `st.session_state.ultima = {"pregunta", "resultado", "error"}`. Si la consulta fue exitosa, `resultado["respuesta"]` es el texto que se ve en pantalla; si falló, `resultado` es `None`.

---

## Alternativas

### A. Generación en memoria

`exportacion.ultima_respuesta()` obtiene el texto de `st.session_state.ultima`, `exportacion.codificar_respuesta()` lo valida y lo convierte en bytes UTF-8, y `st.download_button` se los entrega al navegador. No se guarda nada en el servidor.

| A favor | En contra |
|---|---|
| Cumple CA-04 por diseño: no hay archivo en el servidor. | Los bytes se arman cada vez que se dibuja la pantalla mientras haya respuesta. El costo es mínimo: máximo 400 caracteres (RF-10). |
| Es coherente con RNF-15: lo que vive en la sesión no toca el disco. | Si el cliente recarga la página, la respuesta se pierde y no hay nada que descargar (igual que el historial). |
| No hay conflictos entre sesiones: cada una descarga su propia respuesta. | |
| Las funciones son puras: se prueban comparando textos y bytes, sin archivos temporales. | |
| No agrega dependencias: `st.download_button` ya viene en Streamlit 1.67. | |

### B. Persistencia en disco

Escribir `respuesta.txt` en una carpeta del servidor (por ejemplo, `exportaciones/`) y ofrecer ese archivo para descargar.

| A favor | En contra |
|---|---|
| El archivo sigue disponible aunque se recargue la página. | **Incumple CA-04:** escribe un archivo persistente en el servidor. |
| | Varias sesiones escribirían el mismo `respuesta.txt`, y un cliente podría descargar la respuesta de otro (riesgo de privacidad, RNF-03). Evitarlo exige nombres únicos y borrar archivos viejos. |
| | Contradice RNF-15: nada de la conversación se guarda en disco. |
| | Las pruebas necesitan carpetas temporales y limpieza. |
| | Habría que agregar la carpeta a `.gitignore` para no subir respuestas a GitHub. |

---

## Decisión

Se elige **A. Generación en memoria**.

- Se exporta **solo el texto de la última respuesta de la sesión** (`resultado["respuesta"]`), sin la pregunta, la fuente, la categoría, la hora ni el audio. *(Decisión de Yeimy, 2026-12-04.)*
- Si la última consulta **falló** (`resultado` es `None`), **no hay descarga**: el botón queda desactivado con el aviso *"Todavía no hay una respuesta para descargar."*, y no se ofrece una respuesta anterior. Al abrir la app, sin consultas, ese texto va solo en la ayuda emergente del botón, para que no parezca un error. *(Decisiones de Yeimy.)*
- Si el texto existe pero **falló el audio** de ElevenLabs, **sí hay descarga** (RF-19, CA-03). *(Decisión de Yeimy.)*
- La lógica va en `src/exportacion.py`, separada de la interfaz, en dos funciones puras: `ultima_respuesta()` (obtener) y `codificar_respuesta()` (validar y codificar), siguiendo el flujo del laboratorio. `app.py` solo coloca el botón. *(Decisión de Yeimy, 2026-12-04: dos funciones en lugar de una.)*
- Ruff y Bandit van en `requirements-dev.txt`, aparte de las dependencias de la app (RNF-17). *(Decisión de Yeimy.)*

**Justificación:** B incumple un criterio obligatorio (CA-04) y agrega un riesgo de privacidad entre sesiones. A cumple los cuatro criterios sin dependencias nuevas y respeta las decisiones anteriores del proyecto (D-01, RNF-15).

---

## Consecuencias

**Beneficios**

- CA-01 a CA-04 se prueban con pytest sin red, sin claves y sin disco.
- Descargar no gasta cuota de Gemini ni créditos de ElevenLabs.
- No cambian `asistente.py`, `gemini_client.py`, `voz.py` ni `historial.py`.

**Límites**

- La descarga existe solo mientras dura la sesión; al recargar la página se pierde (igual que el historial, RNF-15).
- Se descarga solo la última respuesta; el historial no se exporta (fuera del alcance del laboratorio).
- Solo en formato `.txt`.

**Riesgos**

- Por defecto, al hacer clic en `st.download_button`, Streamlit vuelve a ejecutar la página. Se evita con `on_click="ignore"` (decisión de Yeimy; la opción existe en Streamlit 1.67.0): la descarga ocurre solo en el navegador y no corre nada en Python. La prueba de CA-04 lo vigila. Ver R-13 en `plan.md`.
- Algunos editores antiguos de Windows podrían mostrar mal las tildes de un UTF-8 sin BOM. Se acepta: el criterio pide UTF-8 y conservar el contenido, y agregar el BOM cambiaría los bytes del archivo.
