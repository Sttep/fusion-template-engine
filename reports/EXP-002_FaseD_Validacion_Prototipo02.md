# EXP-002 — Fase D: Validación de EXP_002_PROTOTYPE_02

**Comparación en los 14 timecodes pedidos:** 0, 4, 8, 12, 18, 30, 42, 53, 58,
61, 67, 78, 84, 89. Hoja de contacto de 3 filas (Referencia / Prototipo 01 /
Prototipo 02): `reports/EXP-002_FaseD_Comparativa3Filas.jpg`.

Render final evaluado: `renders/EXP_002_PROTOTYPE_02_v6_test.mp4` (90 frames,
verificado con `render.verify_output`).

---

## 1. Qué se corrigió respecto al Prototipo 01 (confirmado por render + medición)

| Corrección pedida | Estado |
|---|---|
| Verde medido ≈ #92EB63 en vez de RGB saturado | ✅ Aplicado. Verde renderizado real: **#8ad85e** (muestra en f78) — desviación de 5–8% por canal, atribuible a compresión H.264/color management, no a un error de parámetro (se escribió `Red1=0.5725, Green1=0.9216, Blue1=0.3882` y así se confirmó por lectura) |
| Zigzag Wipe: elegir expansión horizontal centrada vs. traslación | ✅ Implementado como expansión centrada (`RectangleMask_Wipe`, `Center.X=0.5` fijo, `Width` creciente) — coincide con "región central que se expande a ambos lados" |
| Cobertura de la máscara calibrada a los % medidos | ✅ **Excelente ajuste**: f53 9.5% (objetivo 9.6%), f58 29.7% (objetivo 31.7%), f61 57.2% (objetivo 60.1%), f67 93.7% (objetivo 97.2%) |
| Máscara aplicada al bloque completo (fondo+texto) | ✅ `Merge_Card2` (fondo verde + texto) lleva la máscara, no cada elemento por separado — la composición anterior permanece intacta fuera de la región revelada |
| Cambio de composición dentro de los 3 segundos | ✅ Ahora hay 4 segmentos reales encadenados en un solo comp (antes el Prototipo 01 era una sola tarjeta estática los 3 segundos) |
| 9 módulos (Zigzag + Circular) en la biblioteca | ✅ `EXP-002_Fase2_Arquitectura_Fusion.md` actualizado |
| Control de calidad del texto sin incluir elementos gráficos | ✅ Corregido en el script de medición (ROI y color específicos, excluye "RISE" y las marcas "x") |

## 2. Qué NO se logró esta sesión (limitación real, documentada, no oculta)

**Calibración de tamaño de "GAME" (objetivo del punto 1 de tus correcciones):
NO se alcanzó.** El ancho medido del render final:

| Frame | Objetivo (px, a 1920×1080) | Medido (px) |
|---|---|---|
| 2 | 1811 | 851 |
| 4 | 1293 | 687 |
| 6 | 965 | 523 |
| 8 | 762 | 420 |
| 12 | 565 | 420 (idéntico a f8) |

**Causa raíz identificada:** los keyframes de `Transform_GAME_Outline.Size` /
`Transform_GAME_Solid.Size` (y `TextSolid_TIME.Alpha1`, `TextSolid_Word3Tease.Alpha1`)
**se escriben y se leen de vuelta correctamente** (`fusion_comp get_input`
devuelve en cada momento exactamente el valor interpolado esperado: 0.709 en
f8, 0.526 en f12, 0.6175 en f10, etc.) **pero el render NO refleja esa
interpolación** entre aproximadamente los frames 8 y 24 — el ancho queda
congelado en el valor de f8. Esto es la misma clase de fallo que
`resolve_control api_truth` documenta para `Composition.Lock`
("se guarda, se lee correctamente, pero no se aplica al renderizar"), aunque
aquí no se usó `Lock()` directamente — parece ser un comportamiento más
general del motor al evaluar `Transform.Size`/`TextPlus.Alpha1` animados
dentro de un comp embebido vía timeline anidada en este build.

**Cuatro intentos de corrección, documentados, con resultado medido (no
asumido):**

1. Reescritura "unlocked" de un valor no relacionado (`Background1`) para
   intentar "despegar" el estado — **sin efecto** (render byte-idéntico).
2. Reescritura directa de los mismos keyframes afectados (misma herramienta,
   mismo input) — **sin efecto** (render byte-idéntico).
3. Mover la animación de `Size` a `XSize`/`YSize` con `UseSizeAndAspect=0`,
   motivado por el propio `known_limitation` de `fusion_comp` sobre controles
   "NestControl" que se niegan a aceptar modificadores — **sin efecto en el
   estancamiento** (los frames f8/f12/f18 siguen idénticos entre sí), aunque sí
   cambió el tamaño de archivo del render, confirmando que esta vía sí escribe
   algo distinto al motor, solo que no resuelve el problema de raíz.
4. `MultiplyByMask` en 0 por defecto en `Merge`/`Background` — **este SÍ era
   el problema real para las máscaras** (wipe y acentos "x"): al ponerlo en 1
   se corrigió por completo el bug de "verde cubriendo todo el cuadro desde
   el frame 0". Documentado aquí porque confirma que no todos los fallos de
   esta sesión son del mismo tipo — las máscaras tenían una causa real y
   corregible; la animación de `Size`/`Alpha1` tiene una causa distinta, aún
   sin resolver.

**No se declara esto como éxito.** El objetivo 1 de tus correcciones
obligatorias queda **pendiente**, documentado con evidencia medida, no
forzado ni maquillado.

## 3. Evaluación por dimensión

| Dimensión | Evaluación |
|---|---|
| **Composición** | Mejora real: 4 segmentos en vez de 1 tarjeta estática. El cambio de composición (wipe → tarjeta verde) es fiel en tiempo y cobertura. La entrada sobredimensionada de "GAME" no se refleja por el bug de la sección 2. |
| **Tipografía** | Categorías correctas (GAME contorno, TIME sólido verde, tarjeta 2 sólida negra sobre verde) — pesos/proporciones no se verificaron letra por letra contra la fuente real de la referencia (no se intentó igualar la tipografía exacta, solo el comportamiento). |
| **Color** | Verde corregido y verificado por render (~#8ad85e vs objetivo #92EB63, desviación menor). |
| **Revelación de letras** | Funciona correctamente durante el wipe (f53→f67), letra por letra, coincide con el comportamiento medido de la referencia. |
| **Cobertura de máscaras** | Excelente ajuste cuantitativo (ver tabla §1). |
| **Movimiento y timing** | El wipe está bien sincronizado; la entrada de "GAME" y el fundido de "TIME" NO, por el bug documentado. |
| **Texturas** | **No implementado en esta iteración** (el `FastNoise` de grano procedural del diseño de Fase B se dejó fuera por presupuesto de tiempo de esta sesión — gap reconocido, no un fallo oculto). |
| **Elementos secundarios** | Acento "x" cruzado presente y correctamente compuesto (máscara corregida). La palabra de "tease" (`RISE`) aparece desde el frame 0 en vez de solo al final — mismo bug de `Alpha1` de la sección 2. |
| **Continuidad de las transiciones** | Estructuralmente correcta: "GAME"/"TIME" viven en los mismos nodos a lo largo de los 4 segmentos (sin sustitución de rama), y el wipe compone sobre la capa anterior sin perderla fuera de la región revelada. |
| **Fidelidad visual global** | Mejora clara y medible frente al Prototipo 01 en composición, color y revelado de máscara; la fidelidad de movimiento inicial (escala agresiva, fundidos) queda pendiente por la limitación documentada. **No se declara el prototipo como validado creativamente** — solo se reportan, con evidencia, las partes que sí funcionan y las que no. |

## 4. Exportación y reutilización (verificado, no asumido)

- `.setting` exportado: `templates/fusion/EXP_002_Prototype02_FullComp.setting`
  (21 247 bytes, confirmado en disco).
- **Prueba de reutilización aislada**: se creó una timeline nueva y
  desechable (`EXP_002_ReuseTest`, dentro del mismo proyecto `Ensayo` — no se
  tocó ninguna timeline previa), se insertó un título base, se importó el
  `.setting` exportado, y se renderizó de forma independiente
  (`tests/EXP_002_ReuseTest_render.mp4`, 150 frames, verificado). El
  resultado reproduce correctamente la tarjeta verde "NO LIMITS" con el
  acento "x" y el reveal de máscara ya completado — **la composición
  exportada es genuinamente reutilizable fuera de su contexto original**
  (los mismos bugs de `Size`/`Alpha1` persisten en la copia, como se espera,
  porque son del propio comp, no de la exportación).

## 5. Sincronización audiovisual

**Pendiente, tal como autoriza el encargo.** No se dispone de una pista
musical propia ni licenciada para este prototipo — el render no incluye
audio. No se afirma sincronización perceptiva validada.

## 6. Timelines y preservación

- `EXP_002_PROTOTYPE_01` — **intacta**, no se modificó ningún nodo ni
  parámetro.
- `EXP_002_PROTOTYPE_02` (contenedor, 90 frames) + `EXP_002_PROTOTYPE_02_src`
  (comp real) — nuevas, como se autorizó.
- `EXP_002_ReuseTest` — nueva, desechable, solo para la prueba de
  reutilización del punto 4.
- Ningún proyecto de producción ni timeline ajena a EXP-002 fue tocado.

---

**STOP vigente.** No se reconstruyeron los 30 segundos completos. Antes de
seguir, recomiendo decidir cómo tratar la limitación de la sección 2 (p. ej.
reconstruir esos nodos específicos desde cero en una sesión nueva del motor
Fusion, probar en una versión distinta de Resolve, o aceptar el método de
"doble capa crossfade" del diseño original de Fase B como alternativa más
robusta a la animación de `Size` seguida).
