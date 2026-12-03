# EXP-002 — Dynamic Promo Template Reconstruction
## Fase 1: Investigación y análisis técnico

**Fecha:** 2026-12-02
**Workspace:** `C:\Users\creynoso\AudiovisualLab`
**Referencia:** `references\60838340.mp4`
**Proyecto DaVinci (NO tocado en esta fase):** `Ensayo`

---

## 1. Resumen ejecutivo

Fase 1 completada **parcialmente**. Se confirmó el entorno, se localizó y midió el
archivo de referencia por metadatos (sin decodificar fotogramas), y se auditaron
los esquemas reales de las herramientas Fusion del MCP junto con limitaciones
documentadas de la API de Resolve.

**Actualización (post-infraestructura):** el bloqueador de decodificación fue
resuelto (FFmpeg portátil + venvs de visión/audio/OCR, ver
`EXP-002_Infraestructura_Consolidado.md`). Se extrajeron y se inspeccionaron
visualmente fotogramas reales de las 19 escenas detectadas por
PySceneDetect — ver sección **5bis** para el desglose por timecode ahora
confirmado con evidencia visual, y `reports/EXP-002_Fase6_Scenes_Palette.json`
/ `references/frames/scenes/` para los datos crudos.

Gate: Fase 1 (análisis) queda **completa y verificada**. Sigue en pie el
**STOP** sobre modificar cualquier proyecto o composición de DaVinci Resolve
hasta tu GO explícito para la Fase 3 original (primera prueba en timeline).

---

## 2. Disponibilidad de FFmpeg / FFprobe

Verificado por tres vías independientes, sin instalar nada:

| Vía | Resultado |
|---|---|
| `ffmpeg -version` / `ffprobe -version` (shell) | `command not found` |
| Búsqueda en PATH (`Get-Command`) | No encontrado |
| `media_analysis(action="capabilities")` (MCP) | `ffmpeg.available: false`, `ffprobe.available: false` |

Tampoco hay `mediainfo` ni `exiftool` en PATH.

**Entorno Python** (`C:\Python314\python.exe`): solo `numpy 2.5.1` y
`pillow 12.3.0` instalados. Ninguno decodifica video MP4/H.264 por sí solo
(Pillow no tiene backend de video). No hay `opencv-python`, `av` (PyAV) ni
`moviepy`.

→ **No existe ningún camino de extracción de fotogramas disponible hoy sin
instalar una dependencia nueva.**

---

## 3. Metadata técnica del archivo de referencia (sin decodificar)

Obtenida vía Windows Shell32 (`Shell.Application` COM), que lee metadatos de
contenedor sin necesidad de FFmpeg:

| Propiedad | Valor |
|---|---|
| Archivo | `references\60838340.mp4` |
| Tamaño | 50.5 MB (52 969 191 bytes) |
| Duración | 00:00:29 (~29 s, coincide con "≈30 s" del objetivo) |
| Resolución | 3840 × 2160 (coincide con el objetivo) |
| Frame rate | 30.00 fps (coincide con el objetivo) |
| Codec de video | H.264/AVC (FOURCC `H264`) |
| Bitrate de video | ~14 011 kbps |
| Bitrate total | ~14 122 kbps |
| Estéreo/esférico | No / No |

Esto confirma que el archivo referenciado existe, coincide con las
especificaciones indicadas, y es un MP4 H.264 estándar — no hay nada exótico en
el contenedor que explique por sí solo una dificultad de decodificación; el
problema es puramente la ausencia de un decodificador instalado en este equipo.

---

## 4. Esquemas reales de las herramientas Fusion MCP (consultados)

### `fusion_comp` — operaciones sobre el grafo de nodos de un comp

Básicas: `add_tool`, `delete_tool`, `get_tool_list`, `find_tool`, `connect`,
`disconnect`, `get_inputs`/`get_outputs`, `set_input`/`get_input`,
`set_attrs`/`get_attrs`, `add_keyframe` (adjunta BezierSpline o un modificador
como `Path` a un input).

Capa segura (kernel de composición Fusion, probada en vivo en Studio 20.3.2.9):
`fusion_graph_capabilities`, `probe_fusion_comp`, `probe_fusion_tool`,
`safe_add_tool`, `safe_set_inputs`, `safe_connect_tools`,
`fusion_boundary_report`, `bulk_set_expressions`, `bulk_set_inputs`,
`group_settings_export`/`group_settings_splice_inputs`/`group_settings_load`,
`probe_group_published_inputs`. 18/18 operaciones probadas = `supported`.

### `timeline_item_fusion` — comps sobre clips del timeline

`add_comp`, `get_comp_count`, `get_comp_names`, `get_comp_by_name/index`,
`export_comp`, `import_comp`, `delete_comp`, `load_comp`, `rename_comp`,
`get_cache_enabled`, `set_cache`.

### Herramientas de apoyo para prueba visual (no Fusion per se)
- `gallery_stills.grab_and_export` — única evidencia visual válida para un
  efecto Fusion o grading (regla "WYSIWYG").
- `timeline_frame.capture` — captura de un frame procesado de Resolve
  (grade + Fusion + títulos), no del archivo fuente.

---

## 5bis. Actualización — identificación visual real (post Fase 0-4 de infraestructura)

Tras habilitar FFmpeg y crear los entornos de visión/audio/OCR (ver
`EXP-002_Infraestructura_Consolidado.md`), se realizó una detección de escenas
REAL (PySceneDetect, `ContentDetector`) y se inspeccionaron visualmente los
fotogramas representativos de las 19 escenas detectadas — ya no es una
hipótesis de género, es lectura directa de imagen.

**19 escenas medidas, 0.00s–29.93s** (ver `reports/EXP-002_Fase6_Scenes_Palette.json`
y `references/frames/scenes/contact_sheet_scenes.jpg`):

| # | Rango (s) | Contenido observado |
|---|---|---|
| 00 | 0.00–3.70 | Negro, kinetic typography "GAME TIME" (outline+sólido), barra/slash verde, marcas "x" grunge |
| 01 | 3.70–4.43 | Boxeador con casco, gimnasio azulado con niebla, texto circular "ALL HEART" rodeando al sujeto |
| 02 | 4.43–5.10 | Split screen: "S" en outline sobre torso tatuado + caja verde "PURE HUST[LE]" |
| 03 | 5.10–7.00 | Negro, "LET'S" blanco + "DOMINATE" verde, marcas "x" |
| 04 | 7.00–9.03 | Video de piso de gimnasio (drill de salto) + "FAST BREAKS" en outline/sombra sobre el video |
| 05 | 9.03–12.80 | **Dynamic Video Collage**: grid de 4 paneles con marcos de corchetes, texto "POWERFUL MOVES AND UNSTOPPABLE ENERGY" en caja verde |
| 06 | 12.80–14.17 | Guante de boxeo + caja verde "THE GAME IS ON!" con líneas diagonales |
| 07 | 14.17–16.20 | Corredor en playa, texto "GAME" gigante en outline que sangra fuera de cuadro |
| 08 | 16.20–16.87 | Negro, "RUSH!" con marcas "x" grunge enmarcando el texto |
| 09 | 16.87–18.00 | Saco de boxeo, "LET'S GO!" blanco sólido |
| 10 | 18.00–18.87 | **Wipe circular** (no zigzag) verde + texto "LET'S GO!" duplicado en pesos/colores distintos (eco tipo glitch) |
| 11 | 18.87–20.47 | Negro, "IS ON!" verde (continúa la frase de la escena 06) |
| 12 | 20.47–21.80 | **Grunge Text Reveal** confirmado: "GET READY" sobre banda de pincel/spray, silueta en sombra boxeando |
| 13–14 | 21.80–23.37 | Negro, "TOGETHER" verde (dos tomas casi idénticas seguidas, probable parpadeo/escala rápida) |
| 15 | 23.37–24.43 | Fondo verde sólido, "WE RISE!" negro con salpicadura blanca grunge |
| 16 | 24.43–25.07 | **Glitch Transition** explícito: ruptura RGB/datamosh horizontal sobre fondo verde, "WE RISE!" |
| 17–18 | 25.07–29.93 | **Logo Reveal**: marca "//" verde sobre negro, sostenida como cierre (~4.3 s) |

**Audio (medido, no asumido):** tempo 156.25 BPM, 149 onsets detectados,
centroide espectral ~2.6 kHz, RMS 0.265 — pista predominantemente musical.
**faster-whisper (GPU, confirmado funcional) no detectó ningún segmento de
diálogo**, con y sin filtro VAD — el audio es música/diseño sonoro, sin
locución.

**Hallazgo relevante para la Fase 2 original:** el "Zigzag Wipe" pedido en el
objetivo **no aparece tal cual** en estas 19 escenas — lo que sí aparece es un
wipe circular/radial (escena 10) y marcos rectangulares con corchetes (escena
05). Dado que el objetivo exige material gráfico propio y no usar la
referencia como sustituto del motion graphic, esto no es un problema: el
módulo "Zigzag Wipe" se diseñará como transición original inspirada en el
lenguaje general (geométrico, enérgico) del video, no como copia de una forma
que no está presente en la fuente. Lo marco para tu decisión en la Fase 2.

Evidencia: `references/frames/scenes/scene_*.jpg` (19 fotogramas),
`references/frames/scenes/contact_sheet_scenes.jpg` (hoja de contacto
etiquetada), `reports/EXP-002_Fase6_Scenes_Palette.json` (paleta de 5 colores
dominantes por escena).

## 5. Limitaciones técnicas críticas antes de implementar

Confirmadas vía `resolve_control(action="api_truth")` y el kernel de Fusion:

1. **`Composition.Lock()` puede perder escrituras de valor silenciosamente.**
   Un `SetInput()` numérico hecho dentro de `Lock()/Unlock()`, si es la primera
   escritura de valor desde que se construyó el grafo, se guarda y se lee
   correctamente (`GetInput` lo confirma) pero **no se aplica en el render**.
   Medido en Studio 19.1.3.7 y reproducido en 21.0.3.7. Regla de diseño:
   nunca envolver una escritura de valor dentro de `Lock()`; usar `Lock()`
   solo para trabajo estructural (`AddTool`/`ConnectInput`).

2. **Un comp de Fusion adjunto a un clip con media solo renderiza si
   `MediaOut` tiene un camino real desde `MediaIn`.** Si `MediaOut` queda
   alimentado solo por una herramienta sin conexión desde `MediaIn` (grafo "no
   enraizado"), el job de render puede fallar directamente. Regla de diseño:
   todo comp debe quedar `MediaIn → ... → MediaOut` sin ramas sueltas.

3. **La lectura del grafo (`GetInput`, `GetCompCount`, etc.) nunca es prueba de
   que el efecto se vea en el render** — ambos defectos anteriores son
   invisibles desde la API. Única prueba válida: `gallery_stills.grab_and_export`
   o un frame realmente renderizado, antes/después, al mismo timecode.

4. **No se puede elegir la pista de destino de un Fusion title/generator desde
   la API** — limita superponer un comp sobre el track de un clip ya existente
   de forma puramente programática.

5. **Build actual (20.2.2.10): 53 símbolos documentados de versiones
   posteriores (21.0.4 / 21.1) no están disponibles** — p. ej.
   `TimelineItem.AddTransition`, `TimelineItem.SetFades`/`GetFades`,
   `Timeline.SetOutputBlanking`, `Timeline.AutoAlignClips`. Cualquier
   composición que dependa de transiciones nativas de API o fades nativos del
   TimelineItem deberá resolverse dentro del propio grafo Fusion (p. ej. con
   `Transform`/`Merge`/degradé de opacidad) en lugar de esas llamadas, que no
   existen en este build.

6. **No hay API para activar "la" composición activa de un clip** — solo se
   puede crear/cargar/renombrar comps; cuál se usa en render depende del
   estado interno de Resolve, no de una llamada explícita.

Implicación directa para la Fase 2 (arquitectura modular): cada uno de los 8
módulos debe diseñarse como grafo enraizado, sin escrituras de valor dentro de
`Lock()`, y cada entrega debe acompañarse de un `grab_and_export` o frame
renderizado como evidencia — nunca solo lectura de nodos.

---

## 6. Punto de decisión (GO/STOP) — extracción de fotogramas

No puedo "identificar cambios de escena, movimientos, composición, textos,
máscaras y transiciones" del video de referencia sin ver fotogramas reales.
Hoy no hay ningún decodificador disponible. Opciones, de menor a mayor huella
en el sistema:

- **Opción A — Instalar `opencv-python-headless` vía pip** (solo en el
  entorno Python de usuario, sin admin, reversible con `pip uninstall`).
  Permite extracción de frames y métricas de movimiento básicas sin FFmpeg.
- **Opción B — Instalar FFmpeg** (`winget install --id=Gyan.FFmpeg -e`,
  requiere privilegios y agrega un binario al sistema). Es lo que
  `media_analysis` espera nativamente y habilita todo su pipeline (detección
  de escenas, extracción de audio, etc.).
- **Opción C — No instalar nada:** importar `60838340.mp4` al Media Pool de
  un proyecto de Resolve (de prueba, no `Ensayo`) y usar `timeline_frame.capture`
  / `gallery_stills` para extraer fotogramas vía la propia Resolve. Esto
  técnicamente modifica un proyecto de Resolve (aunque sea uno nuevo y
  desechable), así que lo dejo también sujeto a tu aprobación por la
  restricción de no tocar DaVinci sin tu GO.
- **Opción D — Revisión manual:** tú me compartes unos fotogramas/capturas de
  pantalla del video de referencia en puntos clave, y yo los analizo
  directamente (sin tocar nada del sistema ni de Resolve).

**No voy a instalar ni importar nada por mi cuenta.** Indícame cuál opción
prefieres (o combínalas) para poder completar la identificación visual real y
pasar a un desglose por timecode verificado.

---

## 7. Estado de las restricciones

- ✅ Ningún proyecto ni timeline de DaVinci fue modificado.
- ✅ No se instaló ningún plugin, dependencia ni actualización.
- ✅ Operaciones de archivo limitadas a `C:\Users\creynoso\AudiovisualLab`
  (lectura/listado) más la lectura del propio proyecto MCP para consultar
  esquemas y `api_truth` (solo lectura).
- ✅ No se afirma que ninguna animación "funcione": no se ha construido nada
  aún.
- ⚠️ La sección 5 (limitaciones) es información verificada. Un eventual
  desglose por timecode del video de referencia, mientras no haya fotogramas
  reales inspeccionados, debe tratarse como **no confirmado**.
