# EXP-005 — Registro de errores de API (Fusion / MCP)

Objetivo: no repetir errores propios ya identificados, y no atribuir a
Resolve fallos que en realidad fueron uso incorrecto de la API. Cada
entrada indica el síntoma, la causa real confirmada, y cómo se confirmó
(no se asume).

---

## 1. `fusion_comp set_attrs` usado para valores de color de un `Background`

**Síntoma:** un `Background` puesto "en blanco" vía
`set_attrs(tool_name, {TopLeftRed: 1, ...})` seguía produciendo negro
puro en el render, incluso con `Merge.Blend` correctamente animado a 1 y
`get_input` confirmando la curva de `Blend`. El patrón era indistinguible,
a primera vista, del bug histórico de Composition.Lock (EXP-002).

**Causa real:** `TopLeftRed`/`TopLeftGreen`/`TopLeftBlue`/`TopLeftAlpha`
(y las variantes Top-Right/Bottom-Left/Bottom-Right) son **Inputs** del
tool `Background`, no **Attrs** (atributos de herramienta tipo
`TOOLS_Name`, `TOOLB_Locked`, etc.). `set_attrs` acepta la llamada y
devuelve `success: true`, pero no escribe esos campos — los deja en su
valor por defecto, que para `Background` es negro/transparente.

**Cómo se confirmó (no se asumió):**
1. `get_input(tool_name, "TopLeftRed")` devolvía `0` después de la llamada
   "exitosa" a `set_attrs`.
2. Una captura de frame único (`timeline_frame.capture`, ruta de código
   distinta a la cola de render) daba el mismo negro — descartando que
   fuera solo un artefacto del export por lotes.
3. Al corregir con `set_input(tool_name, "TopLeftRed", 1)` (y los demás
   canales/esquinas) el frame pasó a blanco puro inmediatamente.

**Regla:** usar siempre `set_input` para cualquier valor que aparezca en
el resultado de `get_inputs` (con su `id` e `type` reales). `set_attrs`
es solo para metadatos de la herramienta (nombre, bloqueo, visibilidad en
el grafo), nunca para valores de color/posición/tamaño.

---

## 2. Expresión Lua multilínea (`if/elseif/else...end`) en un campo de expresión

**Síntoma:** `fusion_comp bulk_set_expressions` aceptaba la escritura
(`success: true`), pero el render fallaba por completo:
`JobStatus: "Error"`, 14% completado,
`"No fue posible procesar con éxito la composición Fusion en
01:00:00:00."` — un fallo real del motor de render, no un valor
incorrecto.

**Causa real:** el campo de expresión de Fusion evalúa el texto como una
única expresión Lua, no como un bloque de sentencias con `return`. Un
`if ... then ... elseif ... else ... end` es sintácticamente válido como
Lua suelto, pero no es una expresión evaluable en ese contexto.

**Corrección confirmada:** reescribir como una sola expresión usando el
truco ternario de Lua (`and`/`or`):
```lua
(time<=0 and 2.0) or (time<=4 and (2.0+(1.2-2.0)*time/4)) or ... or 0.5
```
Tras el cambio, el render completó al 100% y la curva coincidió con el
valor esperado en todos los frames medidos.

**Regla:** cualquier expresión de Fusion vía `bulk_set_expressions` debe
ser una sola expresión Lua (ternarios anidados con `and`/`or`), nunca un
bloque con `if`/`return`/sentencias múltiples.

---

## 3. `TextPlus.Alpha1` usado como control maestro de visibilidad

**Síntoma (documentado en EXP-002, reconfirmado conceptualmente en
EXP-005):** animar `Alpha1` de 1→0 no oculta la capa de texto completa —
el texto permanece visible.

**Causa real:** `Alpha1` es la opacidad del **elemento de sombreado #1**
(el color de relleno de ese elemento concreto), no un control de
visibilidad global del `TextPlus`. Un `TextPlus` puede tener varios
"Shading Elements" (`Enabled1`..`Enabled8`), cada uno con su propio
color/alpha — `Alpha1` solo afecta al primero.

**Regla:** para visibilidad completa de una capa de texto, usar
`Merge.Blend` del Merge que la compone (ver componente 4/5 de la
biblioteca), no `Alpha1` del propio `TextPlus`.

---

## 4. `Merge`/`Background`.`MultiplyByMask` en `0` por defecto

**Síntoma (EXP-002):** una máscara (`EffectMask`) conectada a un
`Background`/`Merge` no tenía ningún efecto visible — el elemento se veía
completo, sin recorte, desde el frame 0.

**Causa real:** `MultiplyByMask` controla si la máscara conectada
realmente se aplica, y su valor por defecto es `0` (desactivado).

**Regla:** siempre que se conecte un `EffectMask`, confirmar explícitamente
`MultiplyByMask = 1` en el mismo tool, y verificar por render (no solo por
conexión) que el recorte ocurre.

---

## 5. `PolylineMask.Polyline` no se puede escribir de forma fiable vía el bridge

**Síntoma:** `set_input`/`set_attrs` sobre el input `Polyline` de un
`PolylineMask` devuelven `success: true`, pero `get_input` posterior
devuelve `null` — el valor nunca se guarda realmente.

**Confirmado independientemente** por la documentación del repositorio
externo `legionsound/open-fusion-mcp` (EXP-003), y reconfirmado en
EXP-004: una reconstrucción manual de la sintaxis `.setting` (sin datos
reales de referencia) importa sin error pero produce una máscara de
cobertura cero/total, nunca la forma deseada.

**Regla:** no intentar escribir `Polyline` por la vía de inputs
individuales. Ver Fase B de este mismo encargo para el intento de resolver
esto con una máscara dibujada a mano y exportada como referencia real.

---

## 6. Formato incorrecto al escribir un input de tipo `Point`

**Síntoma:** `set_input(tool_name, "Center", {"X": 0.5, "Y": 0.68})` devuelve
`success: true`, pero `get_input` posterior sigue mostrando el valor por
defecto (`{"1":0.5,"2":0.5,"3":0}`) — la escritura no tuvo efecto, aunque
no hubo ningún error.

**Causa real:** los inputs de tipo `Point` no aceptan un objeto con claves
`X`/`Y`, ni tampoco el mismo formato `{"1":x,"2":y,"3":z}` que devuelve
`get_input` en la lectura. El formato que **sí funciona** para escribir es
un array simple: `[x, y]`.

**Regla:** para escribir cualquier input `Point` (p. ej. `Transform.Center`,
`Transform.Pivot`), usar `set_input(tool_name, input_name, [x, y])`. Para
leerlo de vuelta, esperar `{"1":x,"2":y,"3":z}` — son formatos distintos
para la misma operación de ida y vuelta, no uno simétrico.

## 7. `TextPlus.Center` (Layout Center) no acepta escritura por esta vía

**Síntoma:** intentar reposicionar un `TextPlus` escribiendo directamente
su propio input `Center` (tanto con formato `{"X":,"Y":}` como con
`{"1":,"2":,"3":}`) no tiene ningún efecto — `get_input` sigue devolviendo
`{"1":0.5,"2":0.5,"3":0}` pase lo que pase.

**Causa probable (no confirmada a fondo, pero consistente con el patrón ya
documentado de `NestControl`):** el "Layout Center" de `TextPlus` podría
ser, igual que `Softness1` o `TransformSize`, un encabezado de grupo
plegable en la UI en vez de un valor directo — la misma clase de limitación
que `fusion_comp add_keyframe`/`add_modifier` ya rechazan explícitamente
para otros inputs de `TextPlus`.

**Solución confirmada:** no intentar posicionar el texto vía su propio
`Center`. Conectar el `TextPlus` a un `Transform` y posicionar con
`Transform.Center` (formato `[x, y]`, ver ítem 6) — este sí responde
correctamente y es el mismo mecanismo ya usado y confirmado en toda la
biblioteca de componentes de EXP-005 para escala (componente 3).

## Meta-regla transversal

**No atribuir un resultado inesperado al motor de Resolve/Fusion sin antes
descartar, en este orden:**
1. ¿El valor se escribió donde correspondía (`set_input` vs `set_attrs`,
   input real según `get_inputs`)?
2. ¿El valor se lee de vuelta correctamente (`get_input`)?
3. ¿Una captura de frame único (ruta de código distinta a la cola de
   render) muestra lo mismo que el render final?
4. Solo si 1–3 son correctos y el render sigue sin reflejar el valor
   esperado, se trata como un posible bug del motor — y aun así, se
   documenta como específico del escenario probado (tool, input, tipo de
   grafo), no como una generalización ("todo lo animado se congela").
