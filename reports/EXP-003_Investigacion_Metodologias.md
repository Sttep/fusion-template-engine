# EXP-003 — Investigación de metodologías externas de motion design
**GATE CREATIVO EXP-002: FAIL** (registrado). Este documento es investigación
de solo lectura — no se instaló nada, no se ejecutó código de terceros, no se
modificaron los prototipos, no se reconstruyeron los 30 segundos.

---

# Fase A — Investigación de implementaciones externas

Metodología: 7 agentes de investigación en paralelo (uno o dos por
repositorio), cada uno instruido a diferenciar explícitamente **1) VERIFICADO
(código/datos reales vistos)**, **2) AFIRMACIÓN DEL AUTOR (prosa sin prueba)**
y **3) NO VERIFICADO**. Ningún repositorio fue clonado ni ejecutado — solo
lectura vía GitHub/raw.githubusercontent.com.

## A.1 — `legionsound/open-fusion-mcp` (MIT, 19★, 4 forks, v0.2)

**El hallazgo más accionable de toda la Fase A.** Es la contraparte directa de
nuestro propio servidor: también envuelve la API de scripting de Fusion desde
Python, pero con una capa declarativa real encima.

- **Autoría declarativa confirmada**: `scene.build`/`scene.update`/`scene.schema`
  compilan un spec JSON (capas, estilos de texto, easings con nombre,
  entradas/salidas, stagger, cámara) a un grafo nativo de Fusion. Cifras
  medidas citadas: *"Benchmark S2 — 196 tools, 6–9.5s... vs. reconstrucción
  manual: After Effects ~1h55m/~200 llamadas, Fusion a mano ~5.6h/~830
  llamadas, **Fusion con scene-builder 1h19m/~156 llamadas**."* Marcado como
  "untested" en su propia tabla de smoke-tests pese a tener cifras medidas en
  otra parte de la documentación — inconsistencia real, no oculta por ellos.
- **Easing**: BezierSpline nativo de Fusion + vocabulario de easing con
  nombre (`linear`, `ease`, `out_expo`, `out_back`, curvas cubic-bezier
  crudas, objetos de velocidad/influencia estilo AE) + un nodo `Anim Curves`
  (`LUTLookup`) con nombres Penner.
- **QA visual real**: `render.compare` calcula **MAE/PSNR/SSIM + panel de
  diferencia** contra una referencia — es decir, exactamente la comparación
  cuantitativa que nosotros hicimos a mano con OpenCV en EXP-002 Fase D,
  aquí como herramienta de primera clase del propio MCP.
- **Máscara poligonal — limitación idéntica a la nuestra, confirmada de forma
  independiente**: *"`mask.set_path` — Polyline vía pegado de `.setting` (**el
  bridge no puede escribir valores Polyline**)."* Esto es exactamente lo que
  encontramos nosotros mismos con `PolylineMask.Polyline` en el Prototipo 02
  (escritura "exitosa" pero lectura `null`) — confirmación cruzada de que es
  una limitación real de la API de scripting de Fusion/el puente LuaJIT, no
  un error nuestro de uso.
- **Compatibilidad**: probado solo en **macOS con Resolve Studio 21.1**;
  Windows y Linux "untested" (el helper que cierra diálogos de render usa
  AppleScript). Sin mención de Resolve 20.x.
- **Licencia**: MIT — reutilizable.

## A.2 — `velvaiss/auto-subs-davinci-resolve` (fork de `tmoroney/auto-subs`, MIT)

No es un script Python sobre la API — es una app Tauri (Rust+React) con un
**servidor HTTP Lua embebido** (`autosubs_core.lua`, puerto 56002) dentro del
propio LuaJIT de Resolve.

- **Técnica de animación reutilizable**: keyframes autorados en un rango
  normalizado **0–100 independiente de la duración real**, remapeado a frames
  reales por un `StretchStart`/`StretchEnd`. Easing con un solo handle
  izquierdo en `BezierSpline:SetKeyFrames`. Reveal palabra-por-palabra con
  una **segunda spline de interpolación "step"** (`Flags = {StepIn = true}`)
  para toggles instantáneos, separada de la spline continua de
  posición/opacidad.
- **Advertencia documentada, directamente relevante a nuestro problema de
  "elementos visibles fuera de intervalo"**: los modificadores XYPath
  añadidos por una animación "persisten" entre reaplicaciones y "deben
  eliminarse o interfieren" — exactamente la clase de fallo que tuvimos con
  `RISE`/`Alpha1` quedando visible permanentemente.
- **Compatibilidad**: el repo propio no tiene issues; el upstream activo sí —
  **regresión abierta en Resolve 21.2** (`loadfile`/`dofile` sandboxed,
  confirmada en macOS/Windows/Linux) y un reporte específico contra **Resolve
  Free 21.2.0.6 en Windows**. No hay evidencia a favor ni en contra de 20.2.2.10.

## A.3 — Auditoría dirigida de `samuelgursky/davinci-resolve-mcp` (nuestro propio proyecto)

No se investigó el repo completo (ya lo conocemos localmente) — se hizo una
búsqueda dirigida en sus Issues y en `api_truth.py` para contrastar con el
bug que encontramos en EXP-002. **Resultado: coincidencia casi exacta,
desarrollado en la sección Fase B.**

## A.4 — `heygen-com/hyperframes` (Apache-2.0, 94.6k★, HeyGen)

**No es una herramienta de Resolve/Fusion.** Renderiza HTML→MP4 vía Chrome
headless (Puppeteer) + FFmpeg; la animación la hacen GSAP/CSS/Lottie/Three.js
conectados mediante un adaptador de "seek de frame". Se incluye como
referencia arquitectónica, no como candidato técnico directo.

- **QA visual — la más madura de todo lo investigado**: `hyperframes check`
  (gate de navegador: errores, layout, contraste WCAG), `hyperframes keyframes
  --shot motion.png` (visualiza trayectorias de movimiento), `hyperframes
  snapshot --against ref.mp4` (diff frame a frame contra referencia), un
  formato `*.motion.json` declarativo de aserciones de movimiento
  (`appearsBy`, `staysInFrame`, `keepsMoving`) con códigos de error con
  nombre (`motion_off_frame`, `motion_frozen`), y **renders de regresión
  nocturnos con semilla fija en CI contra baselines en Git-LFS**.
- **Idea trasladable**: separar "intención de movimiento" (JSON declarativo)
  de "verificación de movimiento" (chequeo automático contra esa intención)
  — un patrón que podríamos aplicar a Fusion sin necesitar su stack.
- Licencia Apache-2.0 — sin restricción para estudiar la arquitectura.

## A.5 — `remotion-dev/skills` (sin LICENSE propio; Remotion core bajo licencia comercial por tamaño de empresa)

Colección de `SKILL.md` que enseñan a un agente a escribir Remotion (React
declarativo por frame, no node-graph).

- **Easing**: `interpolate()` con `Easing.bezier(x1,y1,x2,y2)` o
  `Easing.spring({damping})`.
- **QA visual**: preview en vivo (`npx remotion studio`) o renders de stills
  específicos (`--frames=0,30,90`) para comparación — mismo patrón que
  nuestras hojas de contacto.
- **Puente a Resolve — confirmado, limitado y unidireccional**: exportación a
  **OpenTimelineIO** para Premiere/Resolve, "prerenderizando elementos no
  soportados." No hay interoperabilidad con el grafo de nodos de Fusion.
- **Licencia — bloqueo real a verificar antes de cualquier uso**: Remotion es
  gratis solo para individuos o empresas con **≤3 empleados**; por encima de
  eso requiere licencia de pago (Automators $0.01/render·min $100/mes,
  Creators $25/mes/asiento, Enterprise desde $500/mes), **sin importar los
  ingresos**, solo el tamaño de la organización. Esto condiciona la Fase D.

## A.6 — `mos-ski/motion-video-skill` vs. `haidrrrry/claude-remotion-skill` (ambos Remotion, MIT)

Dos "skills" de agente para Remotion, de madurez muy distinta:

| | `mos-ski/motion-video-skill` | `haidrrrry/claude-remotion-skill` |
|---|---|---|
| Madurez | 1★, 0 forks, 0 issues, 2 commits en 1 día — experimental, sin evidencia de uso | 1.5k★, 205 forks, issues/PRs reales de terceros, 9 commits en ~2 meses, video/GIF de demo incluido |
| Easing | **Resorte armónico amortiguado propio** (`spring(t,k,d)`), sin curvas bezier, con presets (`snappy`, `ui`, `heavy`) | `spring()` nativo de Remotion + curvas bezier con nombre (`easeOutExpo`, `easeInOutQuint`) en un único `theme.ts` |
| Composición/tipografía | Reglas de "gramática de movimiento" (un rostro display + uno UI, un color de acento, lista de "defaults prohibidos") | Regla de color 60/30/10 con paletas hex concretas, tamaños de texto en px por formato, plantilla de tiempos por segundo para un Reel de 30s |
| Crítica/refinamiento iterativo | El más riguroso de todo lo investigado: **mínimo 3 rondas puntuadas 1–10 por eje, log de "3 peores problemas" con timestamp, umbral de envío 8+ en todo** | Checklist de 12 ítems + bucle obligatorio render→extraer frames→inspeccionar→corregir |

**Idea directamente trasladable a nuestra Fase C**: el sistema de puntaje
1–10 por eje + "3 peores problemas" de `mos-ski` es un formato de crítica
visual mucho más disciplinado que lo que hicimos en EXP-002 (que fue
cualitativo/narrativo).

## A.7 — `BEMBOOMER/resolve-mcp-bridge` (MIT, 0 issues)

Puente MCP → API oficial de scripting (no una app separada), con 16
herramientas orientadas a edición/subtítulos/transcripción local. **No tiene
ningún código de keyframing ni de máscaras** — su único contacto con Fusion
es crear un `Text+` e inyectarle valores estáticos (`SetInput` sin tiempo).
Confirma por omisión que animar Fusion vía scripting es un problema que
**nadie más en este conjunto de repos ha resuelto de forma robusta excepto
`legionsound`**, y éste con limitaciones de mask ya señaladas.

- Rutas de Windows codificadas (`_PLATFORM_DEFAULTS["win32"]`) pero **no
  probadas por el autor** (solo macOS). Única mención de versión: "validado
  contra Resolve 21 Studio" (sin precisión de build).
- Licencia MIT.

---

# Fase B — Auditoría de nuestro propio procedimiento (EXP-002)

## B.1 — "Keyframes que no se reflejan en el render": causa raíz identificada, no es un misterio

Este es el hallazgo central de toda la Fase B. Nuestro propio repositorio
(`samuelgursky/davinci-resolve-mcp`, el que usamos) **ya documentó y corrigió
esta clase exacta de bug**, en nuestro propio `CHANGELOG.md`:

- **v2.98.5 → v2.98.8** estableció el mecanismo: una escritura de valor hecha
  dentro de `Comp.Lock()/Unlock()` se guarda y se lee correctamente
  (`GetInput`/`GetKeyFrames` la reportan bien) **pero nunca llega al render**
  — y solo se dispara si **(a)** el grafo del comp fue construido con
  `add_tool`/`connect` del propio MCP (como hicimos nosotros) **y (b)** es la
  **primera** escritura de valor a ese comp desde que se construyó, sin nada
  más en la misma llamada.
- `set_input`/`safe_set_inputs` quedaron confirmados como **genuinamente
  suprimidos** bajo esa condición (verificado con render real, PSNR infinito
  = sin cambio). `bulk_set_inputs`/`bulk_set_expressions` escapan porque
  envuelven la escritura en `StartUndo`/`EndUndo`.
- **Issue #196** (ajeno al repo, reportado por un tercero,
  `@JosephConroy93`), corregido en **v2.213.1**: `fusion_comp add_keyframe`
  tenía su propio Lock independiente (un bug distinto, en una función
  distinta, descubierto después) — mismo síntoma exacto que el nuestro:
  *"Size animado 1.0→1.15 en 120 frames; `GetKeyFrames()` correcto en todo
  momento, Fusion reproduce bien en el visor, pero el render es
  indistinguible del estático (SSIM 0.999987)."* Corregido moviendo la
  escritura fuera del lock, envuelta en `StartUndo`/`EndUndo`.

**Nuestra versión instalada es v5.7.9 — muy posterior a v2.213.1 en el mismo
historial.** La corrección de `add_keyframe` debería estar presente. Y sin
embargo **reprodujimos el síntoma exacto** en el Prototipo 02
(`Transform.Size` y `TextPlus.Alpha1` leídos correctamente vía `get_input`,
congelados en el render entre los frames 8 y 24).

**Diferencia estructural identificada entre el caso ya corregido (#196) y el
nuestro**: nuestro comp **no vive en un clip de timeline normal — vive
embebido vía la técnica de "timeline anidada"** que usamos para fijar la
duración exacta a 90 frames (`EXP_002_PROTOTYPE_02_src` colocado como clip
dentro de `EXP_002_PROTOTYPE_02` vía `media_pool.append_to_timeline`). No
encontramos ninguna mención en el `CHANGELOG` ni en `api_truth.py` de que el
mecanismo de Lock/priming se haya probado alguna vez sobre un comp accedido
de esta forma. **Hipótesis de trabajo, no confirmada**: el "priming" (una
escritura sin lock en cualquier parte del comp, que debería "liberar"
permanentemente el estado) puede no propagarse correctamente a través de la
capa de indirección de la timeline anidada, dejando el `add_keyframe`
posterior atrapado pese a los cuatro intentos de corrección que documentamos
en EXP-002 Fase D.

**Dos limitaciones adicionales, confirmadas esta sesión por primera vez y no
documentadas en ningún lugar del proyecto** (`grep` directo sobre
`api_truth.py` y `CHANGELOG.md`: cero resultados para ambas):
1. `Merge`/`Background`.`MultiplyByMask` por defecto en `0` — una máscara
   conectada a `EffectMask` no tiene ningún efecto hasta que se activa
   explícitamente. Esto causó el bug de "verde cubriendo todo el cuadro
   desde el frame 0" en la primera versión del Prototipo 02.
2. `PolylineMask.Polyline` acepta la escritura (`success: true`) pero la
   lectura de vuelta es siempre `null` — **confirmado de forma independiente
   por `legionsound/open-fusion-mcp`** (A.1), que documenta la misma
   limitación con sus propias palabras ("the bridge cannot write Polyline
   values"). Dos implementaciones distintas de MCP para Resolve, el mismo
   límite — esto apunta a una limitación real del bridge de scripting
   LuaJIT/Python de Resolve, no a un defecto de un servidor en particular.

## B.2 — Resto de síntomas, auditados

| Síntoma | Causa identificada |
|---|---|
| **Tipografía genérica** | No usamos ningún sistema de dirección artística (paleta/tipo/escala) — improvisamos valores sueltos por módulo. `haidrrrry/claude-remotion-skill` resuelve esto con un `theme.ts` único; nosotros no teníamos equivalente. |
| **Elementos visibles fuera de su intervalo** (`RISE`, acentos) | Asumimos que `TextPlus.Alpha1` (alfa del *elemento de sombreado*, usado para color) también controlaba la visibilidad/opacidad general del tool — nunca lo verificamos antes de construir sobre ese supuesto. El patrón correcto, confirmado por A.2 (`auto-subs`), es usar el `Blend` general del tool o una máscara/stretcher dedicados para visibilidad, reservando el alfa de color para el color. |
| **Máscaras rectangulares en vez de poligonales** | Limitación real y confirmada (B.1, punto 2) — no una elección de diseño evitable con más esfuerzo. |
| **Falta de texturas y acabados** | Decisión de alcance de esta sesión (el `FastNoise` de grano diseñado en la Fase B de EXP-002 se dejó fuera por presupuesto de tiempo) — brecha de proceso, no bloqueo técnico. |
| **Diferencias entre valores leídos y salida real** | Mismo mecanismo que B.1 — es la razón de ser de la regla ya existente en nuestro propio proyecto ("nunca confiar en `GetInput`, probar con render"), que seguimos para el QC final pero no aplicamos con suficiente rigor *durante* la calibración intermedia. |
| **Exceso de operaciones MCP individuales** | Medido: el Prototipo 02 (~26 nodos) usó más de 90 llamadas individuales (`add_tool`/`connect`/`safe_set_inputs`/`add_keyframe`). `legionsound` logra una composición comparable en **1 llamada declarativa** (`scene.build`, ~156 operaciones internas pero 1 turno de agente). Brecha de arquitectura clara, no de esfuerzo. |

## B.3 — Autoría offline con `davinci-resolve-advanced`

**No disponible en esta sesión.** Se verificó explícitamente: el listado de
herramientas MCP conectadas en esta sesión contiene únicamente
`mcp__davinci-resolve__*` (el servidor "en vivo"); no hay ningún tool
`mcp__davinci-resolve-advanced__*` ni `fusion.generate*`/`fusion.to_api_calls`
accesible. La documentación local (`docs/SKILL.md`) describe ese servidor
como un paquete Node.js **separado y opcional** que compone archivos
`.comp`/`.drp` sin Resolve en ejecución — no se puede verificar su operación
real ni su compatibilidad con Studio 20.2.2.10 hasta que esté conectado.
**Esto es en sí mismo un hallazgo de la Fase B**: no auditamos esa vía en
EXP-002 simplemente porque no estaba disponible, no porque la descartáramos
por mérito técnico.

---

# Fase C — Propuesta de metodología (skills reutilizables)

Diseño de 9 skills, priorizando **adaptar lo ya encontrado** (B.2/A.1-A.7)
sobre reinventar. Ninguna se crea en esta sesión — es una propuesta de
arquitectura, pendiente de tu aprobación.

| # | Skill propuesta | Qué resuelve | Inspirada en |
|---|---|---|---|
| 1 | `resolve-fusion-art-direction` | Un `theme` único (paleta, tipografía, escala, lista de "defaults prohibidos") consultado por todos los demás módulos — elimina la tipografía/color genéricos | `haidrrrry` (`theme.ts`, regla 60/30/10), `mos-ski` (lista de clichés prohibidos) |
| 2 | `resolve-fusion-typography` | Tamaños/pesos/espaciados concretos por formato (igual que hicimos ad-hoc con `TextPlus.Size=0.16`, pero sistematizado y con reglas de legibilidad por tamaño de pantalla) | `haidrrrry/design-rules.md` |
| 3 | `resolve-fusion-easing` | Tabla local de curvas con nombre (bezier + aproximación de resorte) para `BezierSpline`, ya que Fusion no trae easings con nombre — evita improvisar valores de handle por módulo | `legionsound` (vocabulario de easing), `haidrrrry`/Remotion (`Easing.bezier`), `mos-ski` (resorte cerrado) |
| 4 | `resolve-fusion-scene-builder` | Compilador declarativo: un spec JSON de capas/keyframes/máscaras → una secuencia de llamadas `safe_add_tool`/`safe_connect_tools`/`safe_set_inputs`/`add_keyframe`, ejecutada como **procedimiento único** en vez de decenas de llamadas sueltas de agente. Reduce directamente el "exceso de operaciones MCP" (B.2). **Debe incluir, desde el diseño, las reglas de evasión del bug de Lock de B.1** (usar `bulk_set_inputs`/`StartUndo` donde aplique, nunca la primera escritura cruda sobre un comp recién construido) | `legionsound/scene.build` |
| 5 | `resolve-reference-analysis` | Formaliza lo que ya construimos ad-hoc en EXP-002 Fase A (extracción completa de frames, clustering de "estados visuales" por histograma/MSE, medición de posición/escala por máscara de color, correlación con beats/onsets de Librosa) como procedimiento repetible | Nuestro propio Motion Blueprint (EXP-002), con el formato de aserciones de `hyperframes` (`*.motion.json`) como inspiración para expresar los objetivos medidos de forma verificable |
| 6 | `resolve-fusion-reconstruction` | Convenciones de construcción de grafo: nodos persistentes y continuos entre segmentos (nunca sustituir una rama por otra a mitad de animación), técnica de timeline anidada para duración exacta, checklist explícito de "antes de la primera escritura de valor" para evitar B.1 | Hallazgos propios de EXP-002 + B.1 |
| 7 | `resolve-visual-critique` | Rúbrica de crítica puntuada (1–10 por eje: composición, tipografía, color, movimiento, timing, texturas), log de "3 peores problemas" con timestamp, umbral mínimo de envío — reemplaza la evaluación cualitativa narrativa que usamos en EXP-002 Fase D | `mos-ski/craft.md` (el más riguroso del conjunto investigado) |
| 8 | `resolve-fusion-iterative-refinement` | Protocolo de iteración con presupuesto explícito (máximo N rondas), comparación cuantitativa obligatoria contra el render anterior (no solo contra la referencia), y registro de cada cambio — formaliza lo que hicimos de forma improvisada en los 6 renders de calibración de EXP-002 | Patrón "render → extraer frames → inspeccionar → corregir" de `haidrrrry`, disciplina de rondas de `mos-ski` |
| 9 | `resolve-automated-editing` | Conecta el pipeline ya construido (Librosa BPM/onsets, `edit_engine`) con el scene-builder (#4) para que el *timing* de entradas/keyframes se derive automáticamente de la grilla de beats, no de números elegidos a mano | Nuestro propio pipeline de audio (EXP-002 Fase 2) |

---

# Fase D — Diseño de benchmark (propuesta, no ejecutado)

**Misma animación de prueba propuesta**: el segmento 1 del Prototipo 02
("GAME" sobredimensionado entrando y encogiéndose, f0→f12) — es
intencionalmente el segmento donde encontramos el bug de B.1, así que sirve
como caso de prueba que **ya sabemos que falla** por la vía actual.

| Vía | Disponibilidad hoy | Cómo se implementaría | Expectativa de fiabilidad (razonada, no probada) |
|---|---|---|---|
| **1. MCP actual** (`add_tool`/`connect`/`add_keyframe`) | ✅ Disponible, ya usada en EXP-002 | Baseline — ya ejecutada, resultado conocido (bug de B.1) | Baja para animación, alta para construcción estática |
| **2. Autoría offline `davinci-resolve-advanced`** | ❌ No conectada esta sesión (B.3) | `fusion.generate_from_template`/`to_api_calls`, aplicado sin Resolve corriendo, luego importado | Desconocida — es la vía que más se beneficiaría de que el escritor de keyframes nunca pase por el bridge "en vivo" donde vive el bug de Lock |
| **3. Lua nativo** (vía `script_plugin.install`, ejecutado por el usuario dentro de Resolve) | ✅ Autoría disponible; **ejecución es manual** (no hay `execute`/`run_inline`, removido en v3.0.0) | Un script `.lua` que construya el grafo y anime `Size` directamente con la API de Fusion, corrido desde Workspace→Scripts | Potencialmente **alta** — el bug de Lock documentado en B.1 es específico de cómo el *bridge* de este MCP envuelve las llamadas; un script Lua corriendo dentro del propio proceso de Fusion no pasa por ese bridge en absoluto |
| **4. Expresiones dependientes del fotograma** | ✅ Disponible (campo de expresión Lua nativo de cada input de Fusion, no usado nunca en EXP-002) | En vez de `BezierSpline`/`add_keyframe`, escribir una expresión tipo `Size = algo(time)` directamente en el input — evita por completo la ruta de código de `add_keyframe` | **La candidata más prometedora para probar primero**: si el bug está en cómo el MCP crea/ancla el modificador BezierSpline, una expresión de texto evaluada por Fusion en cada frame podría no activar la misma condición de "primera escritura bajo lock" |
| **5. HyperFrames** | Externo, sin relación con Resolve | N/A — **se recomienda excluir del benchmark real**; es una referencia de arquitectura (A.4), no una vía ejecutable para producir un comp de Fusion | No aplica |
| **6. Remotion** | Externo; **gate de licencia** (A.5): gratis solo ≤3 empleados en la organización | Produciría un render separado (no un comp de Fusion) con exportación OTIO opcional hacia Resolve — comparación de *arquitectura*, no de integración | Alta calidad/fiabilidad propia (motor maduro), pero **fuera del objetivo real** (no entrega un comp Fusion editable nativamente) salvo que el entregable final acepte ser un video renderizado aparte |

**Criterios de evaluación por vía** (a aplicar cuando se ejecute el
benchmark, no ahora): calidad visual (inspección + `render.compare`-style
MAE/SSIM si se construye el equivalente propio), fiabilidad (¿el render
coincide con lo leído, sí/no, medido como en EXP-002 Fase D), editabilidad
(¿los parámetros quedan expuestos para cambiar texto/color/tiempos después?),
número de operaciones (llamadas de agente o líneas de script), tiempo de
intervención humana (pasos manuales requeridos — crítico para la vía 3, que
exige que un humano ejecute el script dentro de Resolve), y reutilización
(¿el resultado se exporta como `.setting` reutilizable?).

**Orden de prueba recomendado** (no autorizado a ejecutar — pendiente de tu
GO): primero la vía 4 (expresiones por fotograma, más barata de probar y la
más probable de esquivar el bug), luego la vía 3 (Lua nativo, para aislar si
el bug vive en el bridge o en Fusion mismo), y solo después, si ambas fallan,
considerar la vía 2 (requiere conectar el servidor `davinci-resolve-advanced`,
fuera del alcance de esta sesión de solo lectura).

---

# Restricciones — estado

- ✅ Investigación de solo lectura (7 agentes `web-fetch`, ningún código
  clonado ni ejecutado).
- ✅ No se instaló ningún MCP ni skill nuevo.
- ✅ No se ejecutó código de los repositorios externos.
- ✅ No se actualizó DaVinci ni se modificaron entornos existentes.
- ✅ Prototipos 01 y 02 intactos — no se tocaron.
- ✅ No se reconstruyeron los 30 segundos.

**STOP vigente** — este documento es una propuesta técnica. Ninguna skill de
la Fase C ni ninguna vía del benchmark de la Fase D se implementa sin tu GO
explícito.
