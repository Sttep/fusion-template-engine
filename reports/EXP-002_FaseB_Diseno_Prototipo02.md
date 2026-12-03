# EXP-002 — Fase B: diseño de EXP_002_PROTOTYPE_02
**Base:** hallazgos cuantificados del `EXP-002_MotionBlueprint.md` (4
segmentos reales dentro de los primeros 90 frames, no 1). Todo el texto,
color y forma sigue siendo material propio — se reproduce el
**comportamiento** medido, nunca se copia el asset de la referencia.
STOP vigente: nada de esto se construye hasta tu GO explícito para la Fase C.

---

## Estructura temporal (90 frames, 1 solo comp Fusion, 4 segmentos encadenados)

| Segmento | Frames | Duración | Comportamiento a reproducir |
|---|---|---|---|
| 1 — Entrada | 0–12 | 0.40s | Tipografía oversized + cambio de escala agresivo + streak direccional |
| 2 — Morph | 13–52 | 1.30s | Contorno→sólido + reveal de 2ª palabra en verde |
| 3 — Wipe | 53–70 | 0.57s | Barrido de bordes en zigzag + reveal de tarjeta verde con texto |
| 4 — Salida | 71–89 | 0.63s | Hold, salida del texto, crecimiento de acentos "x", arranque del siguiente evento |

Los 4 segmentos viven en **un único comp Fusion** (no 4 clips de timeline
separados) para poder solapar entradas/salidas igual que mide el blueprint —
el Merge final de cada capa se desvanece justo cuando la capa siguiente toma
el control, nunca hay un "corte" de timeline entre segmentos.

---

## Segmento 1 — Tipografía oversized + escala agresiva + streak

**Grafo:** `Background1` (negro) → `Merge_Oversized` ← `Transform_Oversized`
← `TextOutline_Word1` ("GAME" o palabra editable, contorno, igual mecanismo
ya probado en Prototipo 01).

**Cambios respecto a Prototipo 01:**
- `Transform_Oversized.Size`: keyframes 2.2 (f0, sangra fuera de encuadre) →
  0.9 (f4) → 0.35 (f8) → 0.30 (f12), curva ease-out pronunciada — NO el
  "pop" suave de 0→1.08→1.0 del prototipo 1.
- `Merge_Oversized.Blend` (opacidad): keyframes 1.0 (f0) → 0.9 (f4) → 0.55
  (f12), fade simultáneo a la reducción de escala.
- **Streak/scan direccional:** 2 copias fantasma de `TextOutline_Word1`
  (`Transform` adicional con offset horizontal pequeño + `Merge.Blend`≈0.15
  cada una), compuestas detrás de la principal — aproximación nativa sin
  necesitar un tool de motion-blur direccional dedicado. Alternativa si el
  resultado no convence en render: `Blur` nativo con `MotionBlur=1` activado
  en el propio `Transform_Oversized` (ya es un input expuesto, visto en el
  grafo de Prototipo 01 — `MotionBlur`/`ShutterAngle`/`SampleSpread`). Se
  prueba primero el nativo por ser más simple.

**Herramientas MCP:** las mismas que Prototipo 01 (`safe_add_tool`,
`safe_connect_tools`, `safe_set_inputs`, `add_keyframe`) — sin novedad de API.

---

## Segmento 2 — Contorno→sólido + reveal en verde

**Grafo:** dos `TextPlus` del mismo texto superpuestas —
`Text_Word1_Outline` (contorno, igual que Prototipo 01) y
`Text_Word1_Solid` (relleno, mismo texto/posición) — ambas entran a un
`Merge_CrossFade`, cuyo `Blend` en realidad se mapea al `Opacity`/`Alpha1`
de cada capa:
- `Text_Word1_Outline.Alpha1`: keyframes 1.0 (f13) → 0.0 (f30).
- `Text_Word1_Solid.Alpha1`: keyframes 0.0 (f13) → 1.0 (f30).

Esto crea el crossfade contorno→sólido sin necesitar un control de "grosor
de trazo" animado (que no es un input simple y fiable en `TextPlus`, según lo
observado en Prototipo 01). Es una aproximación visual limpia con tools 100%
nativos.

**Reveal de "TIME"/palabra 2 en verde:** igual mecanismo que Prototipo 01
(`TextSolid_Word2`, color verde `Green1=1, Red1=0.1, Blue1=0.2` en vez de
blanco — **corrección directa del hallazgo** "TIME aparece en verde"), con
`Alpha1` o `Transform.Size` animando de 0→1 entre f18 y f42 (antes el
prototipo 1 no tenía ningún reveal, aparecía ya completo).

---

## Segmento 3 — Zigzag wipe + tarjeta verde con texto

**Grafo:**
```
Background_Green (verde) + Text_Card2 (texto propio, negro) → Merge_Card2
Polygon_Zigzag (máscara, trazado en zigzag) → Transform_ZigzagWipe (anima
   Center.X de -0.3 a 1.3, barriendo la máscara de izquierda a derecha)
Merge_Card2.EffectMask <- Polygon_Zigzag (vía Transform_ZigzagWipe)
Merge_Wipe: Background1 (capa del Segmento 2, aún visible) + Merge_Card2
   (enmascarado) -> MediaOut
```

**Forma del zigzag:** `Polygon` de Fusion permite definir una lista de
puntos propia — se autora un patrón de zigzag/chevron (ángulos agudos
repetidos, confirmado en el recorte `wipe_edge_closeup_f58.jpg`) como lista
de puntos fija, y se anima solo la posición (`Transform.Center`), no la
forma — más simple y más fiel a lo medido (el blueprint muestra que el
*patrón* del zigzag no cambia, solo se traslada).

**⚠️ Limitación a verificar en Fase C (no asumida):** no está confirmado en
esta sesión si `fusion_comp.safe_set_inputs` puede escribir una lista de
puntos de `Polygon`/máscara poligonal (tipo de input distinto a
`Number`/`Point`/`Text` vistos hasta ahora). **Alternativa de respaldo ya
preparada:** generar el patrón de zigzag como una textura de máscara propia
(imagen blanco/negro con el patrón, creada con Pillow/OpenCV en
`.venv-vision`, igual que ya hacemos con las hojas de contacto) e importarla
como `Loader`/imagen fija usada como `EffectMask` vía un canal alfa — sigue
siendo "material gráfico propio" (generado por script, no de la referencia),
100% editable en cuanto a posición/animación aunque la forma del patrón en sí
no se edite nodo por nodo. Se prueba primero la ruta nativa (`Polygon`); si
falla, se documenta y se usa esta alternativa.

**Textura procedural:** `FastNoise1` (nativo) con `Detail`/`Seed` moderados,
compuesto sobre todo el comp final vía un `Merge` con `ApplyMode=Overlay` y
`Blend≈0.08` — grano sutil, igual que se observa en la referencia.

**Herramientas MCP:** `safe_add_tool` (Polygon o Loader, FastNoise,
Transform, Merge adicionales), `safe_connect_tools` (mask routing: conectar
la salida de máscara al `EffectMask` del Merge correspondiente — mismo patrón
ya usado con `RectangleMask`→`Background` en Prototipo 01).

---

## Segmento 4 — Hold, salida y acentos secundarios

- **Hold:** f71–82, sin cambios (igual que el comportamiento medido).
- **Salida de "NO EXCUSES"/palabra propia:** `Transform_Card2Text.Size`
  keyframes 1.0 (f82) → 0.6 (f86), `Alpha1` 1.0→0.0 en la misma ventana.
- **Acentos "x" secundarios:** 3–4 instancias de un tool `Polygon` o dos
  `Rectangle` rotados ±45° formando una X, cada una con su propio
  `Transform` — entran en distintos frames (dispersión ya medida en el
  blueprint) y **crecen de escala** entre f83 y f89 (0.5→1.2), nunca
  estáticas como la barra vertical del Prototipo 01.
- **Arranque de la transición siguiente:** una tercera palabra propia
  (editable) empieza a entrar por el borde derecho en los últimos 2 frames
  (f88–89) con `Alpha1` 0→0.3 — solo el arranque, para no construir contenido
  fuera del rango de 3 segundos autorizado.

**Corrección explícita sobre la "barra verde fija":** se elimina como
elemento estático. Si se conserva algún acento de marca, debe **animarse**
(aparecer/crecer/desvanecer), nunca quedar fijo los 3 segundos — eso fue
señalado correctamente como una decisión propia que no reproducía el
comportamiento real medido.

---

## Resumen de recursos Fusion nativos usados (todos ya confirmados disponibles salvo el marcado)

`Background`, `TextPlus` (×4–5), `Transform` (×6–8), `Merge` (×6–8),
`RectangleMask` (acentos "x", reutilizando el patrón de Prototipo 01),
`FastNoise` (textura), `Polygon` (zigzag — **a confirmar en Fase C**,
alternativa de imagen propia ya preparada).

## Dependencias y limitaciones heredadas de Studio 20.2.2.10 (sin cambios)

Siguen aplicando las ya documentadas en Prototipo 01: sin
`TimelineItem.AddTransition`/`SetFades` nativos (todo el timing vive en
keyframes dentro del comp), sin lectura de `Composition.Lock` segura para
escrituras de valor (se sigue sin usar `Lock()` en ningún punto), técnica de
timeline anidada para fijar la duración exacta de 90 frames.

## Criterios de aceptación visual para Fase D (anticipados, no ejecutados aún)

- Comparar los mismos 6 timecodes (f0, f18, f42, f61, f78, f89) referencia
  vs. prototipo 02, igual que se hizo para el prototipo 01.
- El ancho del texto debe medirse con una máscara que **excluya** los
  acentos gráficos (corrección pendiente, explícita, del bug de QC detectado
  en el prototipo 01).
- Verificar por separado: composición, tipografía, color, movimiento,
  timing, transiciones, texturas — no un solo veredicto global.
- Ningún criterio se da por cumplido solo porque el nodo/keyframe existe;
  siempre contra el render real (mismo método que ya se usó y que encontró
  el propio bug de segmentación).
