# EXP-002 — Fase 3 (prototipo) y Fase 4 (QC visual) — resultado

**Proyecto:** `Ensayo` · **Timeline nueva:** `EXP_002_PROTOTYPE_01` (contenedor,
90 frames = 3.00 s exactos @ 1920×1080 @ 30 fps) · **Timeline auxiliar:**
`EXP_002_PROTOTYPE_01_src_card01` (aloja el comp Fusion real, técnica de
"nested timeline", ver sección 2). Ninguna timeline previa fue tocada — el
proyecto no tenía ninguna (`timeline_count: 0` antes de empezar).

---

## 1. Qué se construyó

Tarjeta de apertura inspirada en la escena 00 de la referencia (0.00–3.70s,
"GAME TIME"), combinando los módulos **Kinetic Typography** + **Outline
Typography** del diseño de Fase 2, con material 100% propio (ningún asset del
video de referencia fue usado):

- Fondo negro sólido.
- **"GAME"** — `TextPlus` en modo contorno (`ElementShape1=1`, grosor
  `Thickness1=0.01`, blanco).
- **"TIME"** — `TextPlus` sólido blanco, debajo.
- Barra de acento vertical verde (propia, no replica el logo de la fuente) —
  `Background` + `RectangleMask` como máscara.
- Animación: ambos textos entran con un "pop" (escala 0 → 1.08 → 1.0) en los
  primeros 8 frames, y pulsan ±5% en 4 beats reales de la pista de audio de
  referencia (frames 11, 32, 55, 78 — tomados de
  `EXP-002_librosa_full_onsets_beats.json`, 156.25 BPM medidos).

## 2. Cómo se resolvió la duración exacta de 90 frames (limitación documentada)

`timeline(action="insert_fusion_title")` crea el clip con duración fija de
150 frames (5 s) y **no expone ninguna propiedad de duración editable** en
este build — se probó `timeline_item.set_property("Duration", 90)` (falló) y
`title_property_scan` (no listó ninguna clave de duración). Es una limitación
real de la API pública de Resolve en 20.2.2.10, no un error de uso.

**Alternativa aplicada** (documentada y verificada en `resolve_control
api_truth` para `InsertFusionGeneratorIntoTimeline`): construir el título en
una timeline auxiliar aparte (`EXP_002_PROTOTYPE_01_src_card01`), y luego
colocar el clip de esa timeline (que sí es un Media Pool item normal) en
`EXP_002_PROTOTYPE_01` vía `media_pool.append_to_timeline` con
`start_frame=0, end_frame=90` — duración exacta, verificada por lectura
(`readback_verified: true` en la respuesta, y `probe_timeline_structure`
confirmó `duration: 90, source_end_seconds: 3`). El grafo Fusion real vive en
la timeline auxiliar; el contenedor solo referencia ese asset.

Otras dos limitaciones menores encontradas y resueltas en el camino:
- El tool "Rectangle" no existe con ese ID en Fusion — el generador
  equivalente es `Background` + `RectangleMask` como máscara de efecto (se
  usó este patrón para la barra verde).
- El control de contorno de `TextPlus` no se llama "Border"/"Outline" sino
  que vive en el sistema de "shading elements" (`ElementShape1`,
  `Thickness1`, `Red1/Green1/Blue1/Alpha1`) — se verificó por render que
  `ElementShape1=1` efectivamente produce contorno (ver sección 3), no se
  asumió.

## 3. Verificación visual (Fase 4)

Capturas de `timeline_frame.capture` en frame 0, 3, 45 y 89 de
`EXP_002_PROTOTYPE_01` confirmaron: barra verde visible desde el frame 0,
"GAME" en contorno real (no relleno) y "TIME" sólido desde el frame 3, escala
ligeramente mayor en el frame 3 (overshoot) que en frames posteriores —
visible a simple vista, no solo en los datos.

## 4. Render real y verificación cuantitativa (no solo existencia de nodos/keyframes)

Se renderizó la timeline completa (no solo capturas sueltas) a
`renders/EXP_002_PROTOTYPE_01.mp4` (H.264, verificado con
`render.verify_output`: 90 frames, 812 956 bytes, sin warnings de colapso).

Sobre ese **archivo renderizado real** (no sobre los nodos) se corrió
`scripts/qc_prototype_compare.py` (OpenCV, venv `.venv-vision`), midiendo el
ancho en píxeles del bloque de texto y la presencia de la barra verde en 11
fotogramas muestreados. Resultado
(`reports/EXP-002_Fase4_QC_Quantitativo.json`):

| Verificación | Resultado |
|---|---|
| El overshoot del frame 3 es mayor que el asentamiento del frame 8 | ✅ 1094px vs 1074px |
| El pulso del frame 11 es mayor que el asentamiento del frame 13 | ✅ 1087px vs 1074px |
| El pulso del frame 32 es ≥ que el valor intermedio del frame 45 | ✅ 1087px vs 1081px |
| La barra verde es visible en los 11 fotogramas | ✅ (tras corregir un error propio, ver abajo) |

**Error propio encontrado y corregido durante la propia verificación:** el
primer intento de medir la barra verde buscaba en la columna de píxeles
0–40, y dio `green_accent_pixel_count: 0` en TODOS los fotogramas — parecía
que la barra no se renderizaba. Al revisar las capturas visuales (sección 3)
la barra sí estaba ahí, solo que en x≈139–168px (porque `Center.X=0.08` en
coordenadas normalizadas de Fusion equivale a `0.08×1920≈154px`, no a 0px).
Se corrigió el rango de columnas del script y se reconfirmó. Esto es
exactamente el tipo de hallazgo que la restricción "no declarar éxito solo
por la existencia de nodos/keyframes" pide capturar: la primera corrida
hubiera reportado un falso negativo si no se hubiera cruzado con la
inspección visual.

Evidencia: `renders/EXP_002_PROTOTYPE_01_qc_contact_sheet.jpg` (hoja de
contacto de los 11 fotogramas con etiqueta de frame).

## 5. Exportación como composición reutilizable

`timeline_item_fusion.export_comp` exportó el comp completo a
`templates/fusion/EXP_002_Card01_GameTime_KineticOutline.setting` (8547
bytes, confirmado en disco). Reutilizable vía `fusion_comp
group_settings_load` o importación manual en Fusion.

## 6. Cumplimiento de restricciones de la Fase 3

- ✅ Ninguna timeline existente fue modificada (no había ninguna).
- ✅ Material gráfico 100% propio (texto, color, formas geométricas) — no se
  usó ningún fotograma ni asset de `60838340.mp4`.
- ✅ Texto, color y parámetros quedan editables (es un grafo Fusion real,
  con `StyledText`, colores y tamaños expuestos — no una imagen quemada).
- ✅ Se usaron únicamente operaciones Fusion seguras (`safe_add_tool`,
  `safe_connect_tools`, `safe_set_inputs`, `add_keyframe`).
- ✅ Ninguna escritura de valor se envolvió en `Composition.Lock()` (no se
  llamó a `Lock()` directamente en ningún momento).
- ✅ El grafo quedó enraizado `… → Merge_Accent → MediaOut1` sin ramas
  sueltas (no aplica la regla de `MediaIn` porque es un generador puro, sin
  clip de media).
- ✅ Cada limitación encontrada (duración, nombre de tool, control de
  contorno) fue documentada con su alternativa aplicada, no simplemente
  evitada en silencio.

---

**STOP vigente:** no se ha reconstruido ni se reconstruirá el video completo
de 30 segundos sin tu aprobación explícita. Este prototipo cubre únicamente
los primeros 3 segundos, como se autorizó.
