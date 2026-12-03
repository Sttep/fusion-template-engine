---
name: resolve-fusion-art-direction
description: Define y aplica una dirección artística coherente (paleta, tipografía, escala, lista de "defaults prohibidos") antes de construir cualquier composición Fusion — consulta la biblioteca de componentes de EXP-005 para no improvisar valores.
---

# resolve-fusion-art-direction

**Por qué existe:** EXP-002 produjo dos prototipos técnicamente
funcionales pero con GATE creativo FAIL — tipografía genérica, verde
oversaturado, una barra estática no justificada, decisiones de color/forma
tomadas ad-hoc módulo por módulo. Esta skill existe para que esas
decisiones se tomen **una vez, de forma explícita, antes de construir**, y
se apliquen de forma consistente.

**Inspirada en** (EXP-003, Fase A.6 — ambos MIT, adaptado no copiado):
`haidrrrry/claude-remotion-skill` (`theme.ts` único, regla de color
60/30/10) y `mos-ski/motion-video-skill` (lista explícita de "defaults
prohibidos").

---

## 1. Definir el `theme` antes de tocar Fusion

Completa esta plantilla — en texto, no en código — antes de construir
nada. Cada campo debe tener un valor concreto, nunca "a decidir después".

```
theme = {
  paleta: {
    dominante:   { hex: "#......", rgb_fusion: [r,g,b] },  # ~60% del frame
    secundario:  { hex: "#......", rgb_fusion: [r,g,b] },  # ~30%
    acento:      { hex: "#......", rgb_fusion: [r,g,b] },  # ~10%
  },
  tipografia: {
    familia_display: "...",      # para texto grande/protagonista
    familia_soporte:  "...",     # si hace falta un segundo registro
    peso_display: "...",
    tracking_notas: "...",       # ej. "negativo en mayúsculas grandes"
  },
  escala: {
    entrada_sobredimensionada: 2.0,   # ratio inicial sobre el tamaño de reposo
    reposo: 1.0,
    easing_entrada: "ease-out agresivo",  # ver resolve-fusion-easing si existe
  },
  defaults_prohibidos: [
    "RGB saturado puro (1,0,0 / 0,1,0 / 0,0,1) sin pasar por la paleta",
    "Tipografía por defecto de Fusion sin decisión explícita de familia/peso",
    "Elementos gráficos estáticos sin animación de entrada/salida",
    "Composición centrada tipo plantilla sin justificación de layout",
  ],
}
```

`rgb_fusion` siempre en 0–1 (no 0–255) — es el formato real que aceptan los
inputs `Red1`/`Green1`/`Blue1`/`TopLeftRed`/etc. de `TextPlus`/`Background`
(confirmado en EXP-004/005, ver registro de errores: estos son **Inputs**,
se escriben con `set_input`, nunca con `set_attrs`).

## 1b. Normalización tipográfica — nunca comparar fuentes al mismo tamaño

**Error ya cometido y corregido (EXP-005):** comparar Bebas Neue,
Montserrat ExtraBold y Franklin Gothic Heavy usando el mismo valor de
`Size` de Fusion no es una comparación válida — cada familia tiene
métricas (ancho/alto por punto) distintas, así que "mismo Size" solo mide
cuál fuente es más ancha por accidente, no cuál es la decisión correcta.

**Regla:** toda comparación tipográfica fija **una sola variable visual
real** (ancho en px/% de encuadre, o alto de mayúsculas en px/% de
encuadre) y dejar la otra como lectura — nunca el tamaño en puntos/Size.
Procedimiento (confirmado con medición real, no estimado):

1. Medir, para cada fuente candidata, el ancho y alto reales del texto a
   un tamaño de referencia arbitrario (ej. 400px) — con el archivo de
   fuente real (`.ttf`/`.otf` del sistema), nunca a ojo. Esto da un factor
   "px de ancho/alto por px de tamaño" propio de cada fuente+cadena de
   texto.
2. Para **normalizar por ancho**: elegir un ancho objetivo (px o % de
   encuadre) y resolver `tamaño = ancho_objetivo / (ancho_medido_ref /
   tamaño_ref)` para cada fuente. La lectura resultante es el **alto** —
   a igual ancho, qué tan compacta o alta queda cada una.
3. Para **normalizar por altura**: mismo cálculo pero fijando el alto de
   mayúsculas. La lectura resultante es el **ancho** — a igual altura,
   cuál logra de verdad el encuadre/sangrado buscado.
4. **Verificar siempre volviendo a medir el resultado real** (no confiar
   en el cálculo teórico) — el redondeo de tamaño de fuente y el hinting
   pueden desviar el resultado unas décimas de %.
5. Herramienta recomendada para este cálculo: una página HTML/CSS/SVG con
   las fuentes reales embebidas como `@font-face` (datos base64 del mismo
   archivo que usa Fusion) y medición en vivo vía
   `getBoundingClientRect()` — más rápido de iterar que un round-trip
   completo por Fusion, y sirve como verificación independiente antes de
   aplicar los valores finales en Fusion.

**Caso real (EXP-005):** a ancho normalizado (~106% de encuadre), Bebas
Neue resultó en 80% de alto de encuadre (demasiado alta/condensada para
el objetivo), mientras Montserrat ExtraBold dio 43.7% — casi exacto al
objetivo de altura de ENTRADA (43%) **sin haberlo buscado directamente**.
A altura normalizada (43%), Bebas Neue solo alcanzó 56.8% de ancho (muy
lejos de sangrar fuera de cuadro), mientras Montserrat alcanzó 104.3%.
**Montserrat ExtraBold es la única candidata que satisface ambos
objetivos simultáneamente** — esto se demuestra con números, no se elige
por intuición ni por parecido superficial.

## 1c. Calibración por objetivo visual, no por valor arbitrario del motor

**Regla:** todo objetivo de diseño se expresa primero como **medida real**
(% del encuadre, px a una resolución de referencia) — nunca como "el
doble", "un poco más grande" o un valor de `Size` elegido a ojo y
corregido por ensayo-error dentro de Fusion.

Procedimiento:
1. Definir el objetivo en % de encuadre (ancho, alto, separación, grosor
   de trazo en px a 1920×1080, etc.) — igual que la Fase D de EXP-005
   (`ENTRADA: alto 43%, ancho >100%`, `ASENTADA: bloque 27%×24%,
   separación 2–3%`, etc.).
2. Medir el factor propio de la fuente/elemento elegido (ver 1b) y
   resolver el tamaño que cumple el objetivo — en HTML/CSS/SVG primero,
   más barato de iterar que Fusion.
3. Solo después de validar visualmente el objetivo fuera de Fusion, pasar
   el valor ya calibrado a Fusion (`Transform.Size`, `TextPlus.Size`, etc.)
   y **volver a medir sobre el render real** antes de declarar el
   styleframe calibrado — un valor que "se ve bien" en la herramienta de
   exploración no está confirmado hasta que se mide en el motor final.

## 2. Medir antes de decidir, cuando hay una referencia

Si existe una referencia visual a imitar en comportamiento (no en assets):
mide posición/tamaño/color real de la referencia (metodología ya usada en
`EXP-002_MotionBlueprint.md`: máscaras de color + bounding box, nunca
"a ojo"). La paleta/escala del `theme` puede inspirarse en esas
mediciones, pero el resultado final es **material propio** — nunca copiar
el asset, solo el comportamiento medido.

## 3. Construir usando la biblioteca de componentes, no desde cero

Antes de escribir un nodo nuevo, revisa
`reports/EXP-005_Biblioteca_Componentes.md`. Cada componente ya tiene
inputs/tipos reales confirmados y un `.setting` exportado de un comp que
realmente se renderizó y midió:

| Necesito... | Componente | Archivo |
|---|---|---|
| Texto protagonista sólido | 1 | `07_motion_blur_y_textplus_solido.setting` |
| Texto en contorno | 2 | `03_textplus_contorno_y_escala.setting` |
| Entrada con escala | 3 | `03_textplus_contorno_y_escala.setting` |
| Fundido/crossfade | 4 | `04_opacidad_merge_blend.setting` |
| Aparición/desaparición exacta por frame | 5 | `05_visibilidad_por_frame.setting` |
| Grano/textura | 6 | `06_fastnoise.setting` |
| Estela de movimiento | 7 | `07_motion_blur_y_textplus_solido.setting` |

Todo valor de color/tamaño que se escriba al instanciar un componente debe
venir del `theme` definido en el paso 1 — no de un número elegido en el
momento.

## 4. Antes de declarar la dirección artística "lista"

- ¿Cada color del `theme` tiene su equivalente en 0–1 ya calculado (no solo
  el hex)?
- ¿La lista de `defaults_prohibidos` se revisó contra el resultado
  construido (no solo contra la intención)?
- ¿Hay al menos una justificación por decisión de layout/color que no sea
  "se veía bien"? (ver `resolve-visual-critique` para el formato de
  justificación/puntaje esperado antes de avanzar a animación).

No se considera una dirección artística "aplicada" solo porque el `theme`
existe como documento — debe verificarse contra el render real, igual que
cualquier otro componente de esta biblioteca.
