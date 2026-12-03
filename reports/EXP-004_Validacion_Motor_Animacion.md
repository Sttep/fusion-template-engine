# EXP-004 — Validación del motor de animación Fusion

**Objetivo:** identificar un método de animación nativa en Fusion que sea
fiable, reproducible y editable, usando pruebas aisladas y medición real
(nunca solo lectura de nodos/keyframes). GO recibido para pruebas técnicas
aisladas y su renderizado. STOP vigente antes del prototipo 03 y las nueve
skills — ninguno de los dos se tocó en esta sesión.

---

## Fase A — Por qué `davinci-resolve-advanced` no aparece conectado

**Causa raíz confirmada (no es un bug, no es una instalación fallida):**
el servidor está completamente instalado en disco
(`resolve-advanced/`, `node_modules/` poblado, compilado) pero **nunca se
registró** en `.mcp.json`. Revisando `install.py`:

- El único camino que escribe `.mcp.json` automáticamente
  (`write_json`) solo incluye la clave `"davinci-resolve"`.
- La combinación de los dos servidores (`"davinci-resolve"` +
  `"davinci-resolve-advanced"`) solo la genera `generate_manual_config()`,
  expuesta vía el flag `--manual`, pensada para copiarse a mano.
- El propio docstring de `build_advanced_entry()` lo dice explícitamente:
  *"Opt-in: include it only if you want the file-level tools alongside the
  live server."*
- Confirmado: nuestro `.mcp.json` local solo tiene la entrada
  `"davinci-resolve"`. Ningún log menciona "advanced" (coherente con que
  nunca se intentó activar).

**No se modificó la configuración** (fuera de alcance de este encargo sin
autorización explícita). Se deja documentado para una decisión futura.

Se confirmó además, leyendo el código fuente (no asumiendo), que
`resolve-advanced`'s `fusion.mjs` y `composition-generator.js` sí
implementan autoría declarativa real: `spec.keyframes: [{tool, time,
value}]` se serializa a `BezierSpline`/`KeyFrames` nativos de Fusion, y
`to_api_calls` traduce el mismo spec a llamadas `add_keyframe` reales.

---

## Fase B — Benchmark T01–T06 (animación de escala, 0–12, GAME contorno)

Grafo idéntico en T01–T05: `BG` (negro) → `GameText` (TextPlus, contorno,
blanco) → `Xf` (Transform, `Size` animado) → `Mrg` (Merge) → `MediaOut1`.
Curva: f0=2.0, f4=1.2, f8=0.7, f12=0.5 (lineal).

| Test | Método | Timeline | Render | Verificado |
|---|---|---|---|---|
| T01 | `add_keyframe` nativo MCP | directa | ✅ 384348 bytes | ✅ |
| T02 | igual que T01 | anidada (embebida vía Media Pool) | ✅ 384348 bytes (idéntico a T01) | ✅ |
| T03 | expresión Lua (`bulk_set_expressions`) | directa | ❌ primer intento → ✅ tras corregir sintaxis | ✅ |
| T04 | igual que T03 | anidada | ❌ primer intento (mismo bug de sintaxis, no corregido aún en ese momento) → ✅ tras corregir | ✅ |
| T05 | importación de `.setting` exportado de T01 | directa | ✅ 384480 bytes | ✅ |
| T06 | Lua nativo puro (sin bridge MCP) | — | Presentado para revisión, **no ejecutado** | — |

### Hallazgo real de T03/T04 (no es el bug histórico)

El primer intento de expresión Lua usaba un bloque `if/elseif/else...end`
multilínea. Fusion evalúa el campo de expresión como una única expresión,
no como un bloque de sentencias — el render falló con
`"No fue posible procesar con éxito la composición Fusion en
01:00:00:00."` (14% completado, archivo de 41702 bytes). **Corrección:**
reescribir como una única expresión con el truco ternario de Lua
(`and`/`or`):

```lua
(time<=0 and 2.0) or (time<=4 and (2.0+(1.2-2.0)*time/4)) or
(time<=8 and (1.2+(0.7-1.2)*(time-4)/4)) or
(time<=12 and (0.7+(0.5-0.7)*(time-8)/4)) or 0.5
```

Tras corregir, T03 y T04 renderizaron al 100%. Este hallazgo queda
documentado como una limitación real del campo de expresión (sintaxis de
una sola expresión, no de sentencias), no como el bug de Composition.Lock.

### Medición cuantitativa (OpenCV, ancho en píxeles del área blanca)

Extracción de frames 0–14 de los 5 renders, medición de bounding-box del
área blanca (`.venv-vision`, umbral 140/255):

| Frame | T01 | T02 | T03 | T04 | T05 | Esperado (ratio sobre f0=1016px) |
|---|---|---|---|---|---|---|
| 0 | 1016 | 1016 | 1016 | 1016 | 1016 | 1016 (Size=2.0) |
| 4 | 610 | 610 | 610 | 610 | 610 | 609.6 (Size=1.2) |
| 8 | 356 | 356 | 356 | 356 | 356 | 355.6 (Size=0.7) |
| 12 | 254 | 254 | 254 | 254 | 254 | 254.0 (Size=0.5) |
| 13–14 | 254 (igual) | 254 | 254 | 254 | 254 | plateau esperado |

**Los 5 métodos producen una curva idéntica, suave, no congelada, y que
coincide con el valor esperado dentro de 1px de redondeo en cada frame
medido.** T01–T04 son además **idénticos a nivel de píxel** entre sí
(no solo de tamaño de archivo); T05 difiere en menos de 0.1% (ruido de
antialiasing/reencoding de la reimportación), consistente con ser el mismo
resultado visual.

### Confirmación/refutación del bug de Composition.Lock (instrucción explícita del encargo)

**Refutado para este escenario.** Ninguno de T01–T05 muestra el patrón de
"se lee correctamente pero no se aplica al renderizar" que sí se documentó
en EXP-002 Prototype 02 para `Transform.Size`/`TextPlus.Alpha1`. Esto
aplica tanto a timeline directa como anidada, y tanto a keyframes nativos
como a expresiones. La hipótesis de que "cualquier `Transform.Size`
animado en timeline anidada se congela" queda **descartada por evidencia**
— el build de 26 nodos de Prototype 02 debe tener una causa más específica
(posiblemente la combinación concreta de operaciones, no el mecanismo en
sí). Ver también el hallazgo de la Fase C sobre `Merge.Blend`, que en un
primer momento pareció reproducir el mismo patrón y resultó ser un error
de uso de API, no un bug de Resolve (detalle abajo).

---

## Fase C — Pruebas mínimas independientes de recursos adicionales

| Test | Recurso | Resultado | Evidencia |
|---|---|---|---|
| C1 | `Merge.Blend` (opacidad 0→1, f0–f20) | ✅ Funciona correctamente | f0 negro, f10 gris uniforme (50%), f20 blanco puro — curva lineal confirmada por captura directa |
| C2 | Aparición/desaparición exacta (f5–f9 "on") | ✅ Funciona correctamente | f2 negro, f7 blanco, f12 negro — ventana exacta respetada |
| C3 | Interpolación suave | ✅ Confirmado (reutiliza datos de T01–T05) | Curva lineal exacta, sin saltos, sin meseta prematura |
| C4 | Máscara poligonal vía `.setting` | ❌ **No se logró una máscara funcional** | Ver detalle abajo — limitación confirmada, no solo asumida |
| C5 | Textura `FastNoise` | ✅ Funciona correctamente | Grano/nube visible sobre fondo gris vía `Merge` `Overlay` 0.25 |
| C6 | Motion blur (`Transform.MotionBlur`+`ShutterAngle`) | ✅ Funciona correctamente | Estela de desenfoque direccional claramente visible en f2 durante el shrink rápido |

### Nota metodológica importante: el "bug" de C1 que no era un bug

El primer intento de C1 (y C2, y C4) usó `fusion_comp set_attrs` para
poner en blanco un `Background`. El render dio **negro puro en los 150
frames**, y `get_input` leía correctamente la curva 0→0.5→1 de `Blend` —
exactamente la firma del bug histórico de Composition.Lock. Una captura de
frame único (`timeline_frame.capture`, ruta de código distinta a la cola
de render) confirmó el mismo negro, descartando que fuera solo un
artefacto de la cola de export.

**Diagnóstico real:** `TopLeftRed`/`TopLeftGreen`/etc. de un `Background`
son **Inputs**, no **Attrs** — `set_attrs` los ignora silenciosamente
(`success: true`, pero sin efecto). Al corregir con `set_input` para cada
canal, `BG_White` pasó a ser realmente blanco y la animación de `Blend` se
reveló correcta de punta a punta. **Esto NO es el bug de Composition.Lock
ni ningún fallo de Resolve — fue un error propio de uso de la API**, y se
documenta aquí precisamente para no repetirlo y para ilustrar por qué
"se lee bien pero se ve negro" no debe atribuirse automáticamente a un bug
del motor sin antes descartar errores de la propia composición (tal como
pedía explícitamente el encargo).

### C4 — Máscara poligonal: limitación confirmada, no solo documentada de oídas

1. Se exportó un comp con un `PolylineMask` vacío para obtener la sintaxis
   real de Fusion (no se adivinó desde cero): el input `Polyline` referencia
   un `BezierSpline` separado cuyo `KeyFrames[0].Value` es un objeto
   `Polyline { }`, vacío por defecto.
2. Se editó a mano ese bloque para insertar 7 puntos (forma de zigzag),
   usando la sintaxis más plausible según convenciones ya vistas en este
   mismo archivo (`Linear = true, LockedY = true, X=.., Y=..`).
3. El `.setting` editado se reimportó sin error (`import_comp` →
   `success: true`).
4. **El render resultó negro puro.** Con `BG_White_C4` confirmado blanco
   (`get_input` y verificación por desconexión de la máscara → blanco
   puro), y con `MultiplyByMask` probado tanto en `0` como en `1` (sin
   cambio), la única variable que produce el negro es la propia máscara:
   los puntos reconstruidos a mano **no generan una forma de cobertura
   utilizable** — Fusion la evalúa como máscara de cobertura cero/total.

**Conclusión:** la reconstrucción manual de la sintaxis de `Polyline` con
puntos reales **no es viable sin una exportación de referencia con datos
reales** (que la API no puede producir, porque escribir `Polyline` vía
bridge ya se sabía que falla — confirmado independientemente por
`legionsound/open-fusion-mcp`). Dibujar el polígono a mano en la UI de
Fusion está fuera del alcance automatizable de esta sesión. Esto
**confirma empíricamente** (no solo repite) la limitación ya conocida, y
descarta el intento de "solucionarla" por fuerza bruta de sintaxis.
**Recomendación para Fase E:** usar la alternativa ya aprobada en el
diseño original de Prototype 02 — máscara como imagen generada por script
(Pillow/OpenCV) e importada como `Loader`, que sigue siendo material
propio, 100% editable en posición/animación aunque no nodo-por-nodo en la
forma exacta.

---

## Fase D — Síntesis de validación

| Dimensión | Resultado |
|---|---|
| Curvas reflejadas en el render real | ✅ Confirmado cuantitativamente (T01–T05), no solo por lectura de nodos |
| Frames congelados | ❌ No se detectaron en ningún test de Fase B; si aparecen, no es por nesting ni por `Transform.Size` en sí |
| Directa vs. anidada | **Sin diferencia medible** — T01≡T02 y T03≡T04 píxel por píxel |
| Bug de Composition.Lock | **Refutado en todos los escenarios probados esta sesión** (ver limitación de alcance abajo) |
| Opacidad/Blend | ✅ Funciona (una vez corregido el error de API propio) |
| Timing exacto de aparición/desaparición | ✅ Funciona, ventana de frame exacta |
| Textura procedural | ✅ Funciona nativamente (`FastNoise`) |
| Motion blur | ✅ Funciona nativamente (`Transform.MotionBlur`) |
| Máscara poligonal | ❌ No viable por scripting directo; requiere alternativa de imagen |

**Alcance de la refutación del bug de Lock:** esta sesión usó grafos
mínimos (3–5 nodos). El bug SÍ se documentó, con evidencia medida
(`get_input` correcto, render congelado), en el grafo de 26 nodos de
EXP-002 Prototype 02. No se concluye que el bug no exista — se concluye
que **no es inherente a nesting, ni a `Transform.Size`, ni a `Merge.Blend`
por sí solos**, y que su disparador real sigue sin aislarse. Replicar
Prototype 02 nodo por nodo para aislar el disparador exacto queda fuera
del alcance de esta sesión (equivaldría a reconstruir ese prototipo, no a
una prueba mínima independiente).

---

## Fase E — Recomendación de arquitectura

### Método base recomendado para el Scene Builder

**Timeline directa + `fusion_comp add_keyframe` nativo (el método de
T01).** Justificación:
- Produce resultados idénticos a nivel de píxel frente a expresiones Lua y
  frente a timeline anidada — no hay ganancia medible en usar las
  alternativas más complejas para animación simple de parámetros.
- Es el método más simple de los tres confirmados (T01/T03/T05), con menos
  pasos y menos superficie de error (T03 demostró que las expresiones
  exigen sintaxis de una sola expresión, una fuente de error ya vivida).
- La técnica de timeline anidada (T02/T04) sigue siendo necesaria
  exclusivamente cuando se requiere fijar una duración exacta que no
  coincide con la del clip/título base — no como método de animación en
  sí. El propio encargo ya pedía no forzarla cuando no hace falta.

### Separación de responsabilidades (según lo pedido explícitamente)

1. **Skills de dirección de arte** — deciden tipografía, color, composición,
   ritmo (capa de decisión, no de ejecución técnica).
2. **Librería de easing/curvas** — catálogo de curvas con semántica
   (`ease-out-agresivo`, `lineal`, etc.) que se traduce a listas de
   keyframes `{time, value}` — formato de entrada agnóstico del método de
   escritura.
3. **Componentes Fusion confirmados por prueba** (no por catálogo teórico):
   `Transform.Size` (keyframes y expresión), `Merge.Blend`, `FastNoise`,
   `Transform.MotionBlur`/`ShutterAngle`, timing exacto por frame vía
   keyframes consecutivos. **Excluido de este catálogo por ahora:**
   máscara poligonal nativa (ver C4) — usar `Loader`/imagen hasta que se
   resuelva de otro modo.
4. **Compilador declarativo** — toma la especificación de arte+curvas y la
   traduce a llamadas `fusion_comp` (`add_tool`/`connect`/`add_keyframe`),
   exactamente el patrón ya usado en T01 y en `resolve-advanced`'s
   `composition-generator.js` (confirmado en Fase A que genera
   `BezierSpline`/`KeyFrames` reales a partir de `spec.keyframes`).
5. **Motor de validación visual** — el mismo patrón ya usado en esta
   sesión: extracción de frames + medición cuantitativa en
   `.venv-vision` contra valores esperados calculados desde la propia
   especificación (no contra "se ve bien"). Es el único paso que detectó
   el error real de API en C1/C2/C4 — debe ser obligatorio antes de
   declarar cualquier test como válido.

### Adaptación de Open Fusion MCP (solo lectura, sin instalar ni ejecutar)

`resolve-advanced` (ya instalado, no `legionsound/open-fusion-mcp`) ya
resuelve gran parte de lo que un "Open Fusion MCP" externo ofrecería:
autoría declarativa de `.comp`/`.setting` con keyframes reales, sin
necesitar una sesión viva de Resolve. Su `to_api_calls` es directamente
reutilizable como referencia de mapeo spec→API para el compilador
declarativo del punto 4, sin necesidad de registrarlo como servidor ni
ejecutar su código — basta con tomar el mismo patrón de traducción
spec→`add_keyframe` ya confirmado por lectura de código en la Fase A.

---

## T06 — Lua nativo (pendiente de tu ejecución manual)

Guion presentado en `templates/fusion/EXP-004_T06_native_lua.lua`.
Reproduce el mismo grafo y curva que T01–T05, sin pasar por el bridge MCP
en ningún momento, y sin usar `Comp:Lock()`/`Unlock()` en las escrituras de
valor (restricción de seguridad ya establecida en esta sesión). **No se
ejecutó.** Si decides correrlo (Workspace → Console, o Workspace → Scripts
→ Edit) sobre un comp nuevo y desechable, su resultado permitiría cerrar
la comparación de los 6 métodos con el único que no depende del bridge en
absoluto.

---

## Preservación y restricciones (verificado)

- `EXP_002_PROTOTYPE_01` y `EXP_002_PROTOTYPE_02` — **no se tocaron** en
  ningún momento de esta sesión.
- No se instalaron dependencias, no se actualizó Resolve ni el MCP, no se
  modificó `.mcp.json` ni ninguna configuración.
- No se ejecutó ningún script externo sin revisión (T06 queda pendiente de
  tu decisión).
- No se reconstruyeron los 30 segundos completos.
- No se implementó el prototipo 03 ni las nueve skills — **STOP respetado**.

## Evidencia (archivos en disco)

- Renders: `tests/EXP004_T01.mp4` … `EXP004_T05.mp4`, `EXP004_C1.mp4`,
  `EXP004_C2.mp4`, `EXP004_C4.mp4` (todos verificados con
  `render.verify_output`).
- Medición cuantitativa: `tests/frames_exp004/measurements.json`.
- Sintaxis real de Fusion (ground truth, no adivinada):
  `templates/fusion/EXP-004_T01_export.setting`,
  `templates/fusion/EXP-004_C4_empty_export.setting`,
  `templates/fusion/EXP-004_C4_zigzag_attempt.setting` (intento fallido,
  documentado como tal).
- Script T06 (no ejecutado):
  `templates/fusion/EXP-004_T06_native_lua.lua`.

---

**STOP vigente.** No se desarrolla el prototipo 03 ni se implementan las
nueve skills sin tu GO explícito. Recomiendo decidir, antes de continuar:
(1) si ejecutas T06 manualmente para cerrar la comparación de los 6
métodos, y (2) si autorizas la ruta de imagen/`Loader` como solución de
máscara poligonal para cuando llegue el prototipo 03.
