# EXP-002 — Fase 2: Arquitectura de motion graphics (Fusion)
**Base:** hallazgos visuales verificados de 19 escenas reales (`EXP-002_Fase1_Analisis_Tecnico.md`
sección 5bis) + sincronización real de Librosa (`EXP-002_librosa_full_onsets_beats.json`:
tempo 156.25 BPM, intervalo de beat 0.384 s, 60 beats y 149 onsets medidos en 0–29.93 s).

**Revisión de pertinencia de los 8 módulos originales** (ninguno se descarta;
uno se renombra/sustituye por evidencia):

| Módulo | ¿Aparece en la referencia? | Evidencia (escena/timecode) |
|---|---|---|
| Kinetic Typography | Sí, es el recurso dominante | 00, 03, 04, 08, 09, 11, 13, 14, 15 |
| Outline Typography | Sí | 00 (parcial), 02 ("S"), 07 ("GAME" gigante) |
| **Zigzag Wipe** | Sí — confirmado en el Motion Blueprint (f53–70 de los primeros 90 frames), borde en zigzag real | 00 interno (≈1.77–2.33s), ver `EXP-002_MotionBlueprint.md` |
| **Circular Wipe** | Sí, independiente del anterior | 10 (wipe circular verde, 18.00–18.87s) |
| Split Screen | Sí | 02, 06 |
| Dynamic Video Collage | Sí | 05 (grid de 4 paneles con corchetes) |
| Glitch Transition | Sí, muy explícito (ruptura RGB/datamosh) | 16 |
| Grunge Text Reveal | Sí | 12 ("GET READY"), acentos grunge en 00/08/15 |
| Logo Reveal | Sí | 17–18 (marca "//" verde, cierre) |

Ningún módulo se fuerza sin evidencia: los 8 originales tienen contraparte
real medida. **Corrección (ver Motion Blueprint):** el Zigzag Wipe sí existe
en la referencia — no se sustituye por Circular Wipe, **ambos coexisten**.
La biblioteca queda en **9 módulos**: los 8 originales + Circular Wipe como
módulo adicional confirmado de forma independiente.

---

## Convenciones comunes a todos los módulos

- **Herramientas MCP base** (todas documentadas, probadas en vivo en Studio
  20.3.2.9 según el kernel de Fusion): `timeline.insert_fusion_generator` /
  `timeline.insert_fusion_title` para crear el clip de Fusion en el timeline;
  `fusion_comp` con las variantes seguras `safe_add_tool`, `safe_set_inputs`,
  `safe_connect_tools`, `add_keyframe`, `probe_fusion_comp`,
  `fusion_boundary_report`; `gallery_stills.grab_and_export` o
  `timeline_frame.capture` como única prueba visual válida.
- **Regla de enraizado:** todo grafo debe quedar `MediaIn → … → MediaOut`
  cuando el comp esté adjunto a un clip con media. Los módulos basados en
  generador puro (Background + Text+, sin clip de video) no tienen `MediaIn`
  real — se verifican igual por render, nunca por lectura de nodos.
- **Regla de Lock:** ninguna escritura de valor (`set_input`) se envuelve en
  `Composition.Lock()`. El `Lock()` (si se usa) solo rodea trabajo estructural
  (`add_tool`/`connect`).
- **Limitaciones duras de Studio 20.2.2.10** (de `resolve_control
  check_version_support`, 53 símbolos ausentes): no existen
  `TimelineItem.AddTransition`, `TimelineItem.SetFades`/`GetFades`,
  `Timeline.SetOutputBlanking`/`AutoAlignClips`. Consecuencia de diseño: toda
  transición, fade o wipe se resuelve **dentro del grafo Fusion** (curvas de
  opacidad/posición/máscara con BezierSpline vía `add_keyframe`), nunca con
  llamadas nativas de timeline — esas llamadas no existen en este build.
- **Exportación reutilizable:** cada módulo se exporta como `.setting` vía
  `fusion_comp group_settings_export` (si se agrupa como `GroupOperator`) o
  `timeline_item_fusion.export_comp` (comp completo). Los `.setting` quedan en
  `AudiovisualLab/templates/fusion/<modulo>.setting`.
- **Criterio de aceptación visual común:** ningún módulo se da por válido
  solo por existir nodos o keyframes — se exige SIEMPRE un
  `gallery_stills.grab_and_export` o frame renderizado en al menos 3 puntos
  (inicio, medio, fin) comparado contra el fotograma de referencia real de la
  escena correspondiente (`references/frames/scenes/scene_XX_*.jpg`).

---

## 1. Kinetic Typography
**Referencia:** escena 00 (0.00–3.70s, "GAME TIME"), 03 (5.10–7.00s, "LET'S
DOMINATE"), 04, 08, 09, 11, 13–14, 15.
**Sync (Librosa):** beats dentro de 0–3.70s: 0.352, 0.704, 1.056, 1.44, 1.824,
2.208, 2.592, 2.944, 3.328 s (9 pulsos, intervalo 0.384s = 156.25 BPM). Onset
de ataque inicial en 0.096–0.256s.

**Grafo Fusion:**
```
Background1 (negro sólido, 1920x1080)
   └─> Merge1 (background = Background1, foreground = Text1)
Text1 (Text+: "GAME")      -> Transform1 (escala/posición) -> Merge1.Foreground
Text2 (Text+: "TIME")      -> Transform2                   -> Merge2 (sobre Merge1)
Merge2 -> MediaOut1
```
**Herramientas MCP:** `safe_add_tool` (Background, Text+, Transform, Merge ×2),
`safe_connect_tools`, `safe_set_inputs` (StyledText, Font, Size, Color1),
`add_keyframe` (Transform1.Size, Transform1.Center, Merge1.Blend).

**Parámetros editables:** texto (`StyledText`), fuente, tamaño, color,
posición/ancla, blend/opacidad.

**Keyframes y curvas estimadas:** escala 0→1 en los primeros 2 frames del
onset de ataque (0.096s≈f3), overshoot a 1.08 y asentamiento a 1.0 en el
siguiente beat (0.352s≈f11) — curva tipo "back ease out"; micro-pulso de
escala ±3% en cada beat subsiguiente (0.704, 1.056… s) usando BezierSpline con
`modifier` por defecto (no se requiere un modificador especial).

**Dependencias/limitaciones:** ninguna de las ausentes en 20.2.2.10 afecta
este módulo (no usa `AddTransition`/`SetFades`).

**Exportación:** `.setting` de grupo (`Kinetic_Typography.setting`) con
`StyledText`, color y velocidad como `Inputs` publicados.

**Criterio de aceptación visual:** el texto debe quedar legible y centrado en
el frame medio del clip; la escala en cada beat debe ser visible
cuadro a cuadro en 3 capturas (ataque, beat 3, beat 9) comparadas contra
`scene_00_0.00s-3.70s.jpg`.

---

## 2. Outline Typography
**Referencia:** escena 00 (parte superior "GAME" en contorno), 02 ("S" en
outline sobre torso), 07 (14.17–16.20s, "GAME" gigante en outline que sangra
fuera de cuadro).

**Grafo Fusion:**
```
Background1 (negro)
Text1 (Text+: "GAME", Hollow/outline = Softness/Border en modo contorno,
        StrokeWidth, sin relleno) -> Transform1 -> Merge1 -> MediaOut1
```
Fusion's `Text+` nativo soporta borde (Border/Outline) vía sus controles de
`Softness`/`Border Width`/`Border Color` sin necesitar una herramienta
adicional — se confirma con `probe_fusion_tool` antes de asumir el control
exacto (nombres de input varían por build; no se adivina un control no
confirmado).

**Herramientas MCP:** igual que módulo 1 + `probe_fusion_tool` para confirmar
los nombres reales de input de borde del `Text+` de este build antes de
escribir valores.

**Parámetros editables:** texto, grosor de borde, color de borde/relleno,
escala (incluyendo sangrado fuera de cuadro vía `Transform.Size` > 1).

**Keyframes:** escala de 0.9→1.3 (sangrado) en una curva lineal/ease-out de
~0.6s, sin beat-sync estricto (este efecto en la referencia es más sostenido
que pulsado).

**Dependencias/limitaciones:** el nombre exacto del input de contorno de
`Text+` **no está confirmado en este build** — es una limitación a
documentar, no a asumir; se resuelve con `probe_fusion_tool` antes de
escribir.

**Exportación:** `Outline_Typography.setting`.

**Criterio de aceptación visual:** el contorno debe verse como línea hueca
(no relleno sólido) en el render — comparar contra `scene_07_...jpg`.

---

## 3. Circular Wipe (sustituye a Zigzag Wipe)
**Referencia:** escena 10 (18.00–18.87s) — wipe/máscara circular verde con
texto "LET'S GO!" duplicado en distintos pesos (eco tipo glitch superpuesto).

**Grafo Fusion:**
```
Background1 / clip de video -> Merge1 (foreground enmascarado)
Ellipse1 (mask, Polygon o Ellipse nativo de Fusion en modo máscara)
   -> conectado como máscara de Merge1 o de un ColorCorrector/Rectangle
Transform1 (anima el tamaño del Ellipse de 0 a cubrir el cuadro, o al revés
   para salida) -> keyframes de radio
```
**Herramientas MCP:** `safe_add_tool` (Ellipse/mask nativo, Merge),
`safe_connect_tools` (conectar máscara al input `EffectMask` del Merge),
`add_keyframe` (radio del Ellipse).

**Parámetros editables:** radio inicial/final, posición del centro, dureza de
borde (softness), color del elemento revelado.

**Keyframes y curvas:** radio 0→120% del encuadre en ~0.87s (duración medida
de la escena 10), curva ease-in-out; sincronizado al beat más cercano dentro
de ese rango (18.048 y 18.432 s según la lista real de beats).

**Dependencias/limitaciones:** no hay `TimelineItem.AddTransition` nativo —
el wipe se construye 100% como máscara animada dentro del comp, no como
transición de timeline.

**Exportación:** `Circular_Wipe.setting`.

**Criterio de aceptación visual:** el borde de la máscara debe verse
circular y centrado (no elíptico por error de aspecto) en al menos 2 capturas
(25%, 75% del radio) comparado contra `scene_10_...jpg`.

---

## 4. Split Screen
**Referencia:** escena 02 (4.43–5.10s, "S" outline + caja verde "PURE
HUST[LE]"), escena 06 (12.80–14.17s, guante + caja verde "THE GAME IS ON!").

**Grafo Fusion:**
```
MediaIn1 (clip real) -> Transform1 (recorte/posición mitad izquierda) -> Merge1
Background2 (color sólido verde) -> Text1 -> Merge2 (mitad derecha)
Merge1 + Merge2 -> Merge3 -> MediaOut1
```
Para el prototipo (sin video de origen, "material gráfico propio"), el lado
"video" se sustituye por un `Background`/`FastNoise` propio, nunca por
metraje de la referencia.

**Herramientas MCP:** `safe_add_tool` (Transform, Background ×2, Merge ×3,
Text+), `safe_connect_tools`.

**Parámetros editables:** proporción del split (50/50 u otra), color de la
mitad sólida, contenido de texto.

**Keyframes:** línea de corte puede animarse (Transform.Center.X) para un
barrido de entrada de ~0.4s.

**Dependencias/limitaciones:** ninguna relevante del build 20.2.2.10; depende
de tener dos fuentes (real + gráfica) — en el prototipo, dos generadores.

**Exportación:** `Split_Screen.setting`.

**Criterio de aceptación visual:** la línea divisoria debe quedar recta y en
la proporción esperada ±2px en el render.

---

## 5. Dynamic Video Collage
**Referencia:** escena 05 (9.03–12.80s) — grid de 4 paneles con marcos de
corchete y texto en caja verde.

**Grafo Fusion:**
```
4× (Background/FastNoise o clip) -> Transform(i) (tamaño/posición de celda)
   -> Merge(i) encadenados -> MediaOut1
Rectangle1..4 (marcos/corchetes, solo trazo) -> Merge sobre el collage
Text1 (caja verde) -> Merge final
```
**Herramientas MCP:** `safe_add_tool` ×~10 (4 Transform + 4 Merge + Rectangle +
Text+), `bulk_set_inputs` para escribir las 4 posiciones/tamaños en un solo
lote.

**Parámetros editables:** posición/tamaño de cada celda, grosor y color de
los corchetes, contenido de cada panel.

**Keyframes:** entrada escalonada de cada panel (offset de ~0.1–0.15s entre
uno y otro, acorde a onsets consecutivos 9.152/9.344/9.536/9.728s medidos).

**Dependencias/limitaciones:** es el módulo con más nodos — más sensible al
bug de `Composition.Lock` si se agrupan escrituras; se construye con
`bulk_set_inputs` fuera de cualquier lock de valor.

**Exportación:** `Dynamic_Video_Collage.setting`.

**Criterio de aceptación visual:** los 4 paneles deben tener el grid
correctamente alineado (sin solapes) y los corchetes visibles en el render.

---

## 6. Glitch Transition
**Referencia:** escena 16 (24.43–25.07s) — ruptura RGB horizontal / datamosh
muy explícita sobre fondo verde con "WE RISE!".

**Grafo Fusion:**
```
MediaIn/Background1 -> ChannelBoolean o Transform (desplazamiento por canal R/G/B)
   -> Displace1 (con FastNoise1 como mapa de desplazamiento, animado)
   -> Merge1 -> MediaOut1
```
`FastNoise` + `Displace` son las herramientas nativas de Fusion para esta
familia de efecto (ruido procedural pilotando un desplazamiento), tal como
pide el objetivo original.

**Herramientas MCP:** `safe_add_tool` (FastNoise, Displace, Transform×3 para
el corrimiento RGB, Merge), `add_keyframe` (Seed/Detail del FastNoise para que
el glitch varíe en el tiempo en vez de ser estático).

**Parámetros editables:** intensidad del desplazamiento, semilla de ruido,
corrimiento por canal, duración del glitch.

**Keyframes:** ráfaga corta (~0.3–0.6s, igual que la duración medida de la
escena 16) con el `Seed` del `FastNoise` cambiando cada 1–2 frames para el
efecto de parpadeo/ruptura, no una curva suave.

**Dependencias/limitaciones:** el render de cualquier valor cambiado en
`FastNoise`/`Displace` debe verificarse con frame renderizado — el bug de
`Composition.Lock` aplica igual aquí si se agrupan escrituras.

**Exportación:** `Glitch_Transition.setting`.

**Criterio de aceptación visual:** debe notarse una discontinuidad visual
clara entre 2 capturas consecutivas a 1-2 frames de distancia (eso es lo que
"prueba" el glitch, a diferencia de una curva suave).

---

## 7. Grunge Text Reveal
**Referencia:** escena 12 (20.47–21.80s, "GET READY" sobre banda de
pincel/spray) — el módulo de mayor prioridad para validar el método de
"reveal por máscara con textura", reutilizable también en 00/08/15.

**Grafo Fusion:**
```
Text1 ("GET READY") -> Merge1
FastNoise1 (textura tipo grunge) -> Threshold1 o Brightness/Contrast (para
   convertir el ruido en una máscara de bordes irregulares)
   -> conectado como `EffectMask` de Merge1 o como `Stencil`
Transform1 anima la posición de la máscara (barrido horizontal)
```
**Herramientas MCP:** `safe_add_tool` (FastNoise, Threshold/BrightnessContrast,
Text+, Merge, Transform), `safe_connect_tools` (mask routing),
`add_keyframe` (Transform1.Center.X del barrido de máscara).

**Parámetros editables:** texto, velocidad del barrido, escala/semilla del
ruido (textura del "brush stroke"), color de la banda de fondo.

**Keyframes:** barrido de 0 a 100% del ancho en ~0.35s (coincide con el
intervalo de beat 0.384s medido), ease-out.

**Dependencias/limitaciones:** sin `TimelineItem.SetFades` nativo — el
desvanecimiento de entrada/salida del texto, si lo hay, se hace con
keyframes de opacidad dentro del comp.

**Exportación:** `Grunge_Text_Reveal.setting`.

**Criterio de aceptación visual:** el borde de la máscara debe verse
irregular (no una línea recta), confirmando que el ruido está pilotando el
reveal y no solo una cortinilla lineal.

---

## 8. Logo Reveal
**Referencia:** escenas 17–18 (25.07–29.93s) — marca "//" verde sostenida
sobre negro como cierre, ~4.86s totales.

**Grafo Fusion:**
```
Background1 (negro) -> Merge1
Polygon1/Rectangle1 ×3 (las tres barras diagonales de la marca "//") o
   Text1 con glifo propio -> Transform1 (entrada) -> Merge1 -> MediaOut1
```
Dado que "no utilizar el video de referencia como sustituto" aplica también
al logo, la marca final del prototipo **no replica el logo de la fuente** —
se diseña un glifo geométrico propio equivalente (barras/slashes con
`Polygon`/`Rectangle`, parametrizable en color y conteo de barras) para
mantener la misma función narrativa (cierre/firma) sin copiar el asset.

**Herramientas MCP:** `safe_add_tool` (Polygon ×3 o Rectangle ×3, Transform,
Merge), `add_keyframe` (entrada escalonada de cada barra).

**Parámetros editables:** color de marca, número de barras, ángulo,
grosor.

**Keyframes:** entrada escalonada de las 3 barras cada ~1 beat (0.384s),
sostenidas sin animación hasta el corte final.

**Dependencias/limitaciones:** ninguna específica de build.

**Exportación:** `Logo_Reveal.setting`.

**Criterio de aceptación visual:** las 3 barras deben quedar visibles,
alineadas y con el color correcto sostenido en el último frame del clip.

---

## Resumen de sincronización audiovisual (Librosa → diseño)

- **Grid de beat:** 156.25 BPM → 0.384 s/beat. Usar como unidad base para la
  duración de pulsos de escala y barridos de máscara en todos los módulos.
- **Onsets de ataque** (attack transients, más densos que los beats) marcan el
  instante exacto de aparición de un texto o inicio de un glitch —
  preferirlos sobre el beat grid para el frame exacto de "impacto".
- Los cortes de escena medidos por PySceneDetect caen, en los casos
  verificados (p. ej. fin de escena 00 a 3.70s vs. beat en 3.744s), dentro de
  1–2 frames del beat grid — confirma que el diseño de cada módulo debe
  cuantizar sus keyframes clave al beat/onset más cercano, no a un número de
  frame arbitrario.
- Datos completos: `reports/EXP-002_librosa_full_onsets_beats.json` (149
  onsets, 60 beats, con marca de tiempo exacta de cada uno).
