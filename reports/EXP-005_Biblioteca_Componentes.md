# EXP-005 — Biblioteca de componentes Fusion (Fase A)

Consolidación de los métodos validados en EXP-004. Ningún componente se
reconstruyó desde cero: cada `.setting` es una exportación real de un comp
que ya se renderizó y midió con éxito en EXP-004. Los timelines de origen
(`T01…T06`, `C1…C6`, proyecto "Ensayo") se preservan intactos como
evidencia viva.

Archivos: `templates/fusion/components/`.

---

## 1. TextPlus sólido

**Archivo:** `07_motion_blur_y_textplus_solido.setting` (tool `GameText_C6`
dentro del comp; el mismo archivo cubre también los componentes 3 y 7 —
ver nota al final).

**Grafo:** `GameText_C6` (TextPlus) → `Xf_C6` (Transform) → `Mrg_C6`
(Merge, con `BG_C6`) → `MediaOut1`.

**Inputs reales usados (tipo real, confirmado por `get_inputs`):**

| Input | ID | Tipo | Valor usado |
|---|---|---|---|
| Texto estilizado | `StyledText` | Text | `"GAME"` |
| Tamaño | `Size` | Number | `0.16` |
| Rojo/Verde/Azul 1 | `Red1`/`Green1`/`Blue1` | Number | `1` |
| Alfa 1 | `Alpha1` | Number | `1` |
| Apariencia 1 | `ElementShape1` | Number | **sin fijar = relleno sólido** (default) |

**Cómo se confirmó que es sólido, no contorno:** `ElementShape1` y
`Thickness1` no aparecen en absoluto en el `.setting` exportado de este
comp (nunca se escribieron) — comparado directamente contra el componente
2, donde sí aparecen (`ElementShape1 = 1`). Confirmado también
visualmente: la captura de C6 muestra letras totalmente rellenas.

**Ejemplo de uso (MCP):**
```
fusion_comp add_tool tool_type=TextPlus name=GameText
fusion_comp set_input tool_name=GameText input_name=StyledText value="GAME"
fusion_comp set_input tool_name=GameText input_name=Size value=0.16
fusion_comp set_input tool_name=GameText input_name=Red1 value=1   # y Green1/Blue1/Alpha1
```

**Evidencia visual:** captura de frame de C6 (f2, ver sección 7 — mismo
comp).

**Limitaciones conocidas:** ninguna detectada para este modo. `Alpha1` es
la opacidad del **relleno**, no del elemento completo — no sirve como
control maestro de visibilidad (ver Registro de Errores).

---

## 2. TextPlus de contorno

**Archivo:** `03_textplus_contorno_y_escala.setting` (tool `GameText`).

**Grafo:** igual estructura que el componente 1.

**Inputs reales (diferencia frente al sólido):**

| Input | ID | Tipo | Valor usado |
|---|---|---|---|
| Apariencia 1 | `ElementShape1` | Number | `1` (contorno) |
| Espesor 1 | `Thickness1` | Number | `0.01` |

**Ejemplo de uso:** igual que el componente 1, añadiendo:
```
fusion_comp set_input tool_name=GameText input_name=ElementShape1 value=1
fusion_comp set_input tool_name=GameText input_name=Thickness1 value=0.01
```

**Evidencia visual:** `tests/EXP004_T01.mp4` (contorno blanco nítido,
confirmado en las 150 frames).

**Limitaciones conocidas:** el grosor del trazo (`Thickness1`) no se probó
animado en esta sesión — queda pendiente si se necesita un contorno→sólido
animado (EXP-002 usó dos capas con crossfade de `Alpha1` como alternativa,
no una transición real de grosor).

---

## 3. Animación de escala

**Archivo:** `03_textplus_contorno_y_escala.setting` (tool `Xf`, input
`Size`).

**Inputs reales:** `Transform.Size` — `Number`, conectado a una
`BezierSpline` (`XfTamaño`) cuando está animado.

**Grafo:** `GameText` → `Xf.Input` → `Mrg.Foreground`.

**Ejemplo de uso (método recomendado — ver EXP-004 Fase E):**
```
fusion_comp add_keyframe tool_name=Xf input_name=Size time=0  value=2.0
fusion_comp add_keyframe tool_name=Xf input_name=Size time=4  value=1.2
fusion_comp add_keyframe tool_name=Xf input_name=Size time=8  value=0.7
fusion_comp add_keyframe tool_name=Xf input_name=Size time=12 value=0.5
```

**Evidencia visual:** medición cuantitativa en
`tests/frames_exp004/measurements.json` — ancho del texto en píxeles
coincide con el valor esperado dentro de 1px en cada frame medido (0, 4,
8, 12).

**Métodos alternativos confirmados equivalentes (mismo resultado a nivel
de píxel):** expresión Lua de una sola línea (ver Registro de Errores,
ítem 2), timeline anidada, importación de `.setting`. Se recomienda el
método de keyframes nativos por ser el más simple.

**Limitaciones conocidas:** ninguna detectada en grafos de 3–5 nodos. El
bug histórico de "se lee bien pero no se renderiza" (EXP-002 Prototype 02)
**no se reprodujo** aquí — ver EXP-004 Fase D para el alcance exacto de esa
refutación.

---

## 4. Animación de opacidad mediante `Merge.Blend`

**Archivo:** `04_opacidad_merge_blend.setting`.

**Grafo:** `BG_Black` (Background) + `BG_White` (Background) →
`Mrg_C1.Background`/`Mrg_C1.Foreground` → `MediaOut1`.

**Input real:** `Blend` — `Number`, rango 0–1, en el input #2 de la lista
de `get_inputs` de `Merge` (nombre en UI: "Mezclar").

**Ejemplo de uso:**
```
fusion_comp add_keyframe tool_name=Mrg input_name=Blend time=0  value=0
fusion_comp add_keyframe tool_name=Mrg input_name=Blend time=20 value=1
```

**Evidencia visual:** capturas directas en f0 (negro), f10 (gris
uniforme, confirma 50%), f20 (blanco puro) — ver EXP-004 Fase C.

**Limitaciones conocidas:** ninguna en el mecanismo de `Blend` en sí. **La
causa más probable de que esto "no funcione" es un error de uso de la API
en los nodos de color que alimentan el Merge, no el propio `Blend`** — ver
Registro de Errores, ítem 1 (`set_attrs` vs `set_input`).

---

## 5. Control de visibilidad por fotograma

**Archivo:** `05_visibilidad_por_frame.setting`.

**Grafo:** idéntico al componente 4 — el control de visibilidad exacta se
logra con la misma propiedad `Merge.Blend`, pero con keyframes consecutivos
en frames adyacentes para simular un corte limpio (Fusion no expone un
flag de keyframe tipo "Hold/Step" accesible de forma sencilla vía el
bridge; la aproximación de "un frame de transición" es la solución
práctica confirmada).

**Ejemplo de uso (aparece exactamente en f5, desaparece exactamente en
f10):**
```
add_keyframe Blend time=0  value=0
add_keyframe Blend time=4  value=0
add_keyframe Blend time=5  value=1
add_keyframe Blend time=9  value=1
add_keyframe Blend time=10 value=0
add_keyframe Blend time=14 value=0
```

**Evidencia visual:** f2 negro, f7 blanco, f12 negro — confirmado por
captura directa, ventana exacta respetada.

**Limitaciones conocidas:** esto es una aproximación por rampa de 1 frame,
no un verdadero valor discreto (`Hold`). Suficiente para la cadencia de 30
fps de este proyecto; si se necesitara un corte instantáneo sub-frame,
no está confirmado que sea alcanzable vía el bridge.

---

## 6. FastNoise

**Archivo:** `06_fastnoise.setting`.

**Grafo:** `BG_Grey_C5` (Background, gris 0.5) + `Noise_C5` (FastNoise) →
`Mrg_C5` (`ApplyMode=Overlay`, `Blend=0.25`) → `MediaOut1`.

**Inputs reales relevantes:** `Detail`, `Contrast`, `Brightness`,
`XScale`/`YScale`, `Angle`, `Seethe`/`SeetheRate` (animación del ruido en
el tiempo), `Type` — todos `Number`, ninguno se tocó en esta prueba (se
usaron los valores por defecto de Fusion).

**Ejemplo de uso:**
```
fusion_comp add_tool tool_type=FastNoise name=Noise
fusion_comp connect target_tool=Mrg input_name=Foreground source_tool=Noise
fusion_comp set_input tool_name=Mrg input_name=ApplyMode value=Overlay
fusion_comp set_input tool_name=Mrg input_name=Blend value=0.25
```

**Evidencia visual:** captura directa — grano/nube claramente visible
sobre el fondo gris, no una superficie plana.

**Limitaciones conocidas:** no se probó animar `Seethe`/`SeetheRate` (grano
en movimiento) ni el uso de `NoiseBrightnessMap`/`NoiseDetailMap` — quedan
como siguiente paso si el diseño final lo requiere.

---

## 7. Motion blur

**Archivo:** `07_motion_blur_y_textplus_solido.setting` (tool `Xf_C6`).

**Inputs reales:** `MotionBlur` (Number, 0/1), `ShutterAngle` (Number,
usado en 360), `Quality`, `CenterBias`, `SampleSpread` — todos del propio
`Transform`.

**Ejemplo de uso:**
```
fusion_comp set_input tool_name=Xf input_name=MotionBlur value=1
fusion_comp set_input tool_name=Xf input_name=ShutterAngle value=360
```

**Evidencia visual:** captura en f2 (durante el shrink rápido de f0→f4) —
estela de desenfoque direccional claramente visible en cada letra.

**Limitaciones conocidas:** el motion blur depende de que el input
(`Size`) esté realmente animado en el frame capturado — es coherente con
el resto de la curva, no es un efecto independiente.

---

## Nota sobre reutilización de archivos

Los componentes 1, 3 y 7 comparten el mismo `.setting`
(`07_motion_blur_y_textplus_solido.setting`) porque **ya coexistían en el
mismo comp de EXP-004 (C6)** — no se duplicó trabajo para separarlos. Del
mismo modo, 2 y 3 comparten `03_textplus_contorno_y_escala.setting`.
Cada sección de este documento indica qué tool/input específico del
archivo corresponde a qué componente.

## Componente pendiente: máscara poligonal

No incluido en esta biblioteca todavía — ver Fase B
(`EXP-005_FaseB_Mascara_Poligonal.md`). El intento de EXP-004 de
reconstruir la sintaxis de `Polyline` a mano **falló de forma confirmada**
(cobertura cero); no se repite ese enfoque aquí sin antes obtener una
exportación real de una máscara dibujada a mano, tal como pide la Fase B
de este encargo.
