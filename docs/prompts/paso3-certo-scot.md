# Prompt del paso 3: CERTO + SCoT (laboratorio 3)

**Rama:** `feature/export-response` · **Tareas:** T-42 a T-45 de `plan.md` · **Fecha:** 2026-12-04

Prompt para Claude Code, basado en el prompt sugerido del laboratorio 3 y ajustado a `spec.md` 5.8 y al ADR-0001. Se usa en dos partes, con una revisión humana entre ellas.

---

## Parte 1: T-42 y T-43 (herramientas y pruebas primero)

### C: Contexto
Este repositorio es el asistente de atención al cliente "Personal Shopper" (Streamlit 1.67.0, Gemini y ElevenLabs) del laboratorio 2. Estamos en la rama `feature/export-response`. El cliente pide descargar la última respuesta como `respuesta.txt` en UTF-8, sin llamar otra vez a Gemini ni a ElevenLabs. Las decisiones ya están tomadas y aprobadas en:
- `intent.md`, sección 9 (HU-04)
- `spec.md` v1.17: D-19, RF-32 a RF-35, RNF-17 y la sección 5.8 (contrato de las funciones)
- `plan.md` v1.45: Fase 7, tareas T-42 a T-50
- `docs/adr/0001-export-response.md` (generación en memoria, estado Aceptado)

Hoy existen 682 pruebas aprobadas, y `tests/conftest.py` bloquea la red real.

### E: Expectativas (criterios de aceptación)
- **CA-01:** si hay una respuesta de texto válida, se descarga como `respuesta.txt`, en UTF-8 y con el contenido exacto.
- **CA-02:** si no hay respuesta, o está vacía o tiene solo espacios, el botón queda desactivado con un aviso claro y no se crea ningún archivo.
- **CA-03:** se descarga solo la última respuesta; si falla ElevenLabs, el texto se descarga igual.
- **CA-04:** exportar no llama a servicios externos, no escribe archivos en el servidor y no cambia `historial`, `ultima` ni el audio.

### R: Rol
Actúa como desarrollador senior de Python con experiencia en TDD, pytest y Streamlit.

### T: Tarea
1. Lee los cuatro documentos de arriba. Inspecciona `app.py` (sobre todo cómo se guarda `st.session_state.ultima`), `tests/test_app.py` y `tests/conftest.py`. Antes de escribir código, dime si encuentras alguna diferencia entre el spec y el código real.
2. **T-42:** crea `requirements-dev.txt` (`-r requirements.txt`, más `ruff` y `bandit` con versión exacta) y `ruff.toml` (`target-version = "py311"`, `select = ["E4", "E7", "E9", "F"]`). Instálalos en `.venv` y ejecuta `pip check`. Ejecuta `python -m ruff check src tests app.py` una vez y repórtame cuántos avisos hay y de qué reglas. **No corrijas nada todavía** (riesgo R-11).
3. **T-43, esqueleto:** crea `src/exportacion.py` con las constantes de 5.8.3 (`NOMBRE_ARCHIVO`, `TIPO_MIME`, `AVISO_SIN_RESPUESTA`) y las funciones `ultima_respuesta()` y `codificar_respuesta()` con la firma de 5.8.1 y 5.8.2. Las dos deben lanzar `NotImplementedError`.
4. **T-43, pruebas:** escribe las pruebas que describe T-43, antes de implementar:
   - **Unitarias** en `tests/test_exportacion.py`, con los casos de las tablas de 5.8.1 y 5.8.2. Ahí van tildes, ñ y ₡; `None`, `""` y `"   \n"`; el audio fallido; el mensaje fijo de RF-21; y el prefijo `[RESPUESTA SIMULADA]`. Agrega una prueba que parchee `builtins.open` para que falle si se llama.
   - **De integración** en `tests/test_app.py`, con `AppTest`, `asistente.responder` simulado con contador y `exportacion.codificar_respuesta` envuelta con `monkeypatch`. Casos: dos consultas seguidas; `audio: None` con botón activo; botón desactivado y sin aviso al abrir; error del servicio con botón desactivado y aviso visible; y `click()` sin llamadas nuevas a `responder` y sin cambios en `historial` ni en `ultima`.
5. Ejecuta `python -m pytest -q` y muéstrame el resultado real.

### O: Output y restricciones
**Formato de la respuesta:**
- Lista de archivos creados o modificados.
- El `git diff` completo.
- La salida real de pytest y de Ruff, copiada tal cual, sin resumirla ni inventarla.
- Confirmación de que cada prueba nueva falla por la razón prevista: `NotImplementedError` en las unitarias, y botón ausente en las de integración. No debe haber ningún `ImportError` ni error de recolección.

**Restricciones:**
- No llames a ninguna API real. No uses claves ni el `.env`.
- No agregues dependencias a `requirements.txt`. Ruff y Bandit van solo en `requirements-dev.txt`.
- No modifiques `asistente.py`, `gemini_client.py`, `voz.py`, `historial.py` ni ninguna otra función que no tenga relación con la descarga.
- No uses `skip` ni `xfail`.
- No hagas commit ni push.
- **Detente aquí y espera mi revisión antes de implementar.**

---

## Parte 2: T-44 y T-45 (implementación e interfaz)

*Se envía solo después de revisar la salida de la parte 1.*

### SCoT: flujo estructurado que debes implementar

```
ENTRADA: ultima = st.session_state.ultima   (dict {"pregunta","resultado","error"} o None)

SECUENCIA
  1. texto ← exportacion.ultima_respuesta(ultima)              # obtener
       SI ultima es None                         → devolver None
       SI ultima["resultado"] es None            → devolver None   (error del servicio)
       SI "respuesta" no está en resultado
          o no es str                            → devolver None
       SINO                                      → devolver resultado["respuesta"] sin cambios
                                                   (incluye audio fallido y mensajes fijos)

  2. datos ← exportacion.codificar_respuesta(texto)            # validar y codificar
       SI texto es None                          → devolver None
       SI texto.strip() == ""                    → devolver None
          [NO implementar esta rama todavía: es el caso pendiente para el CI rojo, T-48]
       SINO                                      → devolver texto.encode("utf-8")  (sin BOM, sin recortar)

  3. En app.py, debajo de la respuesta                         # entregar
       st.download_button("Descargar respuesta", data=datos or b"",
                          file_name=NOMBRE_ARCHIVO, mime=TIPO_MIME,
                          disabled=datos is None, help=AVISO_SIN_RESPUESTA si datos es None,
                          on_click="ignore")
       SI datos es None Y ultima no es None      → mostrar AVISO_SIN_RESPUESTA debajo del botón
       SI datos es None Y ultima es None         → sin aviso visible (solo la ayuda emergente)

SALIDA: archivo respuesta.txt en el navegador, o botón desactivado. Sin red, sin disco y sin cambios en la sesión.
```

### Tarea
1. **T-44:** implementa `src/exportacion.py` según el flujo de arriba. Las funciones deben ser puras: sin Streamlit, sin disco, sin API, y sin modificar lo que reciben.
2. **T-45:** haz la integración mínima en `app.py`. Usa `from src import exportacion` y llama a las funciones a través del módulo, como indica 5.8.3.
3. No escribas pruebas nuevas ni modifiques las de la parte 1.
4. Ejecuta `python -m pytest -q`, `python -m ruff check src tests app.py`, `python -m bandit -r src app.py` y `git diff --check`.

### Output esperado
- El `git diff` completo y la salida real de las cuatro herramientas.
- Resultado esperado: **una sola prueba fallando**, la de `codificar_respuesta("   \n")`, porque devuelve bytes en vez de `None`. Todas las demás, incluidas las 682 anteriores, deben pasar.
- Si falla cualquier otra prueba, repórtala tal cual. No cambies la prueba para que pase.
- No hagas commit ni push. Espera mi revisión.
