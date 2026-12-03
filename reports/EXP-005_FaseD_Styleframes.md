# EXP-005 — Fase D: Styleframes profesionales

Tres fotogramas estáticos (sin animar) para los tres estados visuales
principales de los primeros 3 segundos, con dirección artística propia —
ninguno copia la referencia, solo reutiliza comportamiento/color ya
medido en EXP-002.

**Evidencia:** `renders/EXP005_Styleframe{1,2,3}_*.mp4` (verificados con
`render.verify_output`), stills en `renders/styleframes/*.png`.

---

## 1. Inventario y comparación tipográfica (antes de diseñar)

Se enumeraron las fuentes realmente instaladas en el sistema (no una lista
teórica) vía `System.Drawing.Text.InstalledFontCollection` — cientos de
familias disponibles. Se descartó explícitamente **"Open Sans"**, el
default de `TextPlus` en Fusion (confirmado leyendo el valor por defecto
real de `Font`/`Style` en un `TextPlus` recién creado) — es precisamente
la "tipografía genérica" señalada como problema en la crítica de EXP-002.

Se renderizaron 4 candidatas reales con la misma palabra ("GAME"), mismo
tamaño, mismo color, para comparar peso/anchura/proporción directamente
sobre render (no sobre nombre de fuente):

| Candidata | Proporción | Peso | Notas |
|---|---|---|---|
| **Bebas Neue** (Regular) | Muy condensada, alta | Bold uniforme | Atlética, directa, ninguna ambigüedad con el default — elegida para **titular/display** |
| Rajdhani SemiBold | Media, geométrica | Medio, terminaciones redondeadas | Registro técnico/energético — elegida para **texto de apoyo y acentos** |
| Montserrat ExtraBold | Ancha, geométrica | Muy pesada, terminales redondos | Alternativa de más peso si se necesita más masa visual — no usada en estos 3 styleframes |
| Franklin Gothic Heavy | Media-ancha, clásica | Muy pesada | Grotesco clásico — descartada por ser menos distintiva que Bebas Neue para este tono |

**Decisión:** Bebas Neue (titulares/display) + Rajdhani SemiBold (apoyo).

## 2. Medición de composición y color (antes de diseñar)

- Posición/proporción: se reutilizó la referencia de comportamiento de
  `EXP-002_MotionBlueprint.md` (4 segmentos medidos en los primeros 90
  frames) solo como guía de *comportamiento* (qué ocurre y cuándo), nunca
  como asset — ningún frame de la referencia se usó como plantilla visual.
- Color de acento: se reutilizó el verde ya medido y corregido en EXP-002
  (`Red1=0.5725, Green1=0.9216, Blue1=0.3882` ≈ `#92EB63`), con el mismo
  valor 0–1 exacto, consistente con el registro de errores (los inputs de
  color de Fusion son 0–1, nunca 0–255).
- Escala: se reutilizó la proporción ya validada en EXP-004 (entrada
  sobredimensionada ≈2× el tamaño de reposo) — Styleframe 1 usa
  `Size=0.32` (2× el `Size=0.16` base ya usado en toda la biblioteca de
  componentes).

## 3. Los tres estados

### Styleframe 1 — Entrada sobredimensionada
`renders/EXP005_Styleframe1_Entrada.mp4` — "GAME" en contorno (componente
2 de la biblioteca), Bebas Neue, `Size=0.32`, blanco sobre negro.
Construido reconectando el componente de contorno con la tipografía
decidida en el paso 1 — no se reconstruyó el mecanismo desde cero.

### Styleframe 2 — Composición asentada
`renders/EXP005_Styleframe2_Asentada.mp4` — "GAME" sólido blanco (arriba) +
"TIME" sólido en el verde medido (abajo), ambos Bebas Neue, `Size=0.17`,
apiladas verticalmente con separación propia (`Transform.Center` en
`[0.5, 0.68]` y `[0.5, 0.32]` — ver error de formato de `Point` corregido
en el registro, ítem 6/7).

### Styleframe 3 — Tarjeta revelada
`renders/EXP005_Styleframe3_Tarjeta.mp4` — tarjeta de fondo verde
(mismo valor de color), "NO EXCUSES" en negro sólido (Bebas Neue,
`Size=0.15`), acento "X" en blanco (Rajdhani SemiBold, componente de
apoyo, esquina superior derecha — aplicando la regla 60/30/10 de
`resolve-fusion-art-direction`: ~90% verde dominante, texto negro como
contraste principal, acento blanco mínimo), más grano `FastNoise` sutil
(componente 6 de la biblioteca, `Overlay`/`Blend=0.08`, mismo ajuste ya
validado) sobre toda la composición.

## 4. Lo que NO se hizo (por instrucción explícita)

- No se animó ninguno de los tres estados — son fotogramas fijos.
- No se usó ningún frame de la referencia como plantilla de diseño — solo
  comportamiento y color ya medidos en sesiones anteriores.
- No se tocó ningún timeline de Prototype 01/02 ni de EXP-004.

## 5. Nuevos errores de API encontrados y corregidos en esta fase

Ver `EXP-005_Registro_Errores_API.md`, ítems 6 y 7: formato correcto para
escribir un input `Point` (`[x, y]`, no `{"X":,"Y":}` ni `{"1":,"2":}`), y
que `TextPlus.Center` no acepta escritura directa — hay que posicionar vía
un `Transform` conectado, no vía el propio `TextPlus`.

---

## 6. Addendum — revisión creativa (corrección de escala + comparación tipográfica)

**Hallazgo de la revisión humana:** `Size=0.32` (2× el tamaño base) para
la entrada de "GAME" pasaba el GATE técnico (coincidía exactamente con el
valor programado) pero era la decisión creativa equivocada — la intención
real era "ocupar prácticamente todo el ancho del encuadre y estar
parcialmente recortado", no simplemente el doble del tamaño. Este es
precisamente el caso que motivó separar el GATE técnico del GATE creativo
en `resolve-visual-critique` (ver sección correspondiente del skill).

**Corrección aplicada y medida, no solo descrita:** se subió `Size`
iterativamente (0.72 → aún con margen visible → 0.92 → confirma sangrado
real por ambos bordes, "G" y "E" cortadas por el cuadro) hasta confirmar
visualmente el recorte. Comparado contra `references/frames/first90/f000.jpg`
en `EXP-005_Comparativa_Referencia.jpg`, el comportamiento ahora coincide
con el de la referencia (texto sangrando fuera de encuadre desde el
frame 0), sin haber copiado el asset — solo el comportamiento medido.

**Comparación tipográfica** (`EXP-005_Comparativa_Tipografias.jpg`,
misma composición/color/escala `Size=0.92`, solo cambia la fuente):

| Fuente | Resultado a `Size=0.92` |
|---|---|
| Bebas Neue | "GAME" completa y legible, recortada en ambos bordes — el objetivo se cumple sin perder la palabra |
| Montserrat ExtraBold | Solo "AM" visible — el glifo es demasiado ancho para esta escala, la palabra deja de leerse |
| Franklin Gothic Heavy | Igual que Montserrat, solo "AM" visible, aún más ancho |

**Confirma la elección de Fase D**: Bebas Neue no es solo la más
"atlética" — es la única de las tres candidatas que permite cumplir el
requisito de encuadre casi completo + recorte sin sacrificar legibilidad.
Montserrat ExtraBold y Franklin Gothic Heavy necesitarían una escala menor
para seguir siendo legibles, lo que a su vez no cumpliría el requisito de
ocupar casi todo el ancho — son incompatibles con esta dirección de
diseño a este tamaño de palabra.

**Archivos:** `renders/EXP005_Styleframe1_Entrada.mp4` (actualizado),
`renders/EXP005_Tipografia_Montserrat.mp4`,
`renders/EXP005_Tipografia_FranklinGothic.mp4`,
`renders/styleframes/*.png` (stills individuales),
`reports/EXP-005_Comparativa_Referencia.jpg`,
`reports/EXP-005_Comparativa_Tipografias.jpg`.

---

**Pendiente de tu revisión humana.** Estos tres styleframes (con la
escala de entrada ya corregida) son la propuesta de dirección artística
completa (tipografía, color, composición, textura) para los primeros 3
segundos. **STOP vigente para animar** hasta recibir aprobación creativa
explícita.
