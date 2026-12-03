---
name: resolve-visual-critique
description: Rúbrica de crítica visual en dos GATEs separados — técnico (¿se ejecutó lo programado?) y creativo (¿el resultado es bueno?) — con puntaje 1-10 por eje, log de los 3 peores problemas y umbral mínimo de envío. Cumplir el GATE técnico nunca aprueba automáticamente el GATE creativo.
---

# resolve-visual-critique

**Por qué existe:** la evaluación de EXP-002 (Fase D) fue narrativa y
mezclaba sin separar "¿se ejecutó lo que se programó?" con "¿es bueno el
resultado?". EXP-005 confirmó por qué esa mezcla es peligrosa: los tres
styleframes de Fase D pasaban el GATE técnico (curvas correctas, color
exacto, grafo conectado) y aun así la primera versión de la escala de
"GAME" (`Size=2.0`, ~53% del ancho de cuadro) fue rechazada en revisión
humana por no "ocupar prácticamente todo el ancho... y estar parcialmente
recortado" — un juicio estético que ninguna medición de "¿coincide con el
valor programado?" podía haber capturado, porque el valor programado era
precisamente el que estaba mal. **Cumplir parámetros programados no
garantiza calidad estética.** Esta skill obliga a evaluar ambos GATEs por
separado y nunca inferir uno del otro.

**Inspirada en** (EXP-003, Fase A.6 — MIT, adaptado no copiado):
`mos-ski/motion-video-skill` (`craft.md`: puntaje 1–10 por eje, log de "3
peores problemas" con timestamp, umbral de envío 8+ en todo).

---

## Regla de oro (ya establecida en esta sesión, no se repite el error)

**No se puntúa nunca a partir de la existencia de nodos/keyframes.** Todo
puntaje de esta rúbrica se asigna después de: 1) renderizar, 2) extraer
frames reales, 3) medir cuantitativamente lo que se pueda medir
(posición/tamaño en px, color RGB muestreado, presencia/ausencia por
frame). Ver `reports/EXP-005_Registro_Errores_API.md`, meta-regla final.

**Regla nueva, igual de obligatoria:** el GATE técnico y el GATE creativo
se evalúan **por separado, con evidencia propia cada uno**. Pasar el
técnico nunca se cita como evidencia de que el creativo también pasa — son
preguntas distintas respondidas por métodos distintos (medición vs. juicio
estético disciplinado).

---

## GATE técnico — ¿se ejecutó lo que se programó?

Pregunta exclusivamente verificable por medición. No requiere juicio
estético. Responde: dado el `theme` y los valores que se decidieron
escribir, ¿el render realmente los refleja?

| Eje técnico | Qué se mide | Método |
|---|---|---|
| Fidelidad de valor | el color/tamaño/posición renderizado coincide con el valor escrito | muestreo de píxel / medición de bounding box vs. valor del input (ej. EXP-004: ancho medido vs. `Transform.Size` esperado, dentro de 1px) |
| Fidelidad de curva | la interpolación programada se refleja frame a frame, sin congelamientos ni saltos | medición frame a frame como en `EXP-004_Validacion_Motor_Animacion.md` |
| Timing | los eventos ocurren en el frame exacto previsto | comparación frame-objetivo vs. frame-medido (componente 5 de la biblioteca) |
| Integridad del grafo | los componentes necesarios están realmente conectados y con los flags correctos (`MultiplyByMask`, `Blend`, `MotionBlur`, etc.) | lectura `get_inputs`/`get_input` + confirmación visual, no solo presencia del nodo |

**Veredicto técnico:** `GATE técnico: PASS` solo si los 4 ejes miden
dentro de un margen aceptado y documentado (ver EXP-002: una desviación de
color del 5–8%/canal atribuible a compresión H.264 se aceptó, mientras una
congelación de curva no). `FAIL` en cualquier eje sin causa aceptada
documentada.

**Lo que el GATE técnico NUNCA certifica:** que la composición, la
tipografía, la escala o el color elegidos sean los correctos para el
diseño — solo que lo elegido se ejecutó fielmente. Un render puede pasar
el GATE técnico al 100% y ser una mala decisión creativa (ejemplo real:
EXP-005, `Size=2.0` para la entrada de "GAME" se ejecutó perfectamente y
aun así era la escala equivocada).

## GATE creativo — ¿es bueno el resultado?

Pregunta de juicio estético disciplinado, **no inferible de ninguna
medición de fidelidad**. Requiere revisión humana o, en su ausencia, una
puntuación explícita y justificada por eje — nunca un "PASS" por omisión.

| Eje creativo | Qué se evalúa | Cómo se evita la subjetividad vacía |
|---|---|---|
| Composición | ¿la disposición de los elementos es intencional y legible, o es una plantilla genérica? | comparar contra la lista de `defaults_prohibidos` del `theme` (`resolve-fusion-art-direction`) |
| Tipografía | ¿la familia/peso elegidos tienen carácter propio, o es el default de Fusion ("Open Sans") sin decidir? | confirmar que la fuente fue una decisión explícita del `theme`, no el valor por defecto leído de un `TextPlus` recién creado |
| Color | ¿la paleta tiene intención (60/30/10) o son valores saturados sin criterio? | contraste contra la regla 60/30/10 del `theme` |
| Escala/encuadre | ¿el tamaño y recorte de los elementos transmite la energía pretendida, o es un valor arbitrario (p. ej. "el doble") sin relación con el encuadre? | medir qué fracción del cuadro ocupa el elemento y compararla explícitamente contra la intención descrita en el `theme`, no solo contra "el valor que se escribió" |
| Textura/acabado | ¿el grano/blur aporta algo al tono, o es un efecto añadido sin propósito? | justificar por escrito por qué ese acabado sirve a la dirección artística, no solo que está "activado" |

**Puntaje 1–10 por eje**, con la misma disciplina que antes:
- **< 5**: el eje no cumple ni la intención básica del `theme`.
- **5–7**: funciona pero no distintivo, o con un default sin decidir.
- **8–10**: decisión deliberada, coherente con el `theme`, y defendible por
  escrito (no solo "se ve bien").

**Veredicto creativo:** `GATE creativo: PASS` solo con los 5 ejes en 8+,
o con la desviación explícitamente documentada y aceptada. **Este
veredicto lo da preferentemente una revisión humana explícita** (como las
correcciones de EXP-002 y EXP-005) — la puntuación propia de la skill es
un sustituto disciplinado solo cuando no hay revisión humana disponible
todavía, nunca un reemplazo permanente de ella.

## Log de los 3 peores problemas

Por cada ronda de crítica, registrar (con timestamp o número de frame/
iteración), **indicando a cuál GATE pertenece cada uno**:

```
1. [GATE] [eje] — [síntoma concreto, con valores medidos] — [hipótesis de causa]
2. [GATE] [eje] — ...
3. [GATE] [eje] — ...
```

Ejemplos reales, ya reformulados en este formato:
```
1. [Técnico][Movimiento] — ancho de "GAME" congelado en 420px entre f8 y
   f24 (objetivo: interpolación continua hasta 565px en f12) — hipótesis:
   comportamiento de evaluación de Transform.Size en comp embebido vía
   timeline anidada en ese build concreto (EXP-002; no reproducido en
   EXP-004 con grafos mínimos).
2. [Técnico][Color] — verde renderizado #8ad85e vs. objetivo medido
   #92EB63 (desviación 5–8%/canal) — hipótesis: compresión H.264/color
   management, no error de parámetro.
3. [Creativo][Escala/encuadre] — "GAME" con Size=2.0 ocupaba solo ~53%
   del ancho de cuadro (1016px/1920px) — el GATE técnico lo daba por
   correcto (coincidía exactamente con el valor programado) pero la
   revisión humana en EXP-005 lo rechazó: la intención real era "ocupar
   prácticamente todo el ancho y estar parcialmente recortado", no "el
   doble del tamaño base". Corregido a Size=0.92 tras medir visualmente
   que a ese valor el texto sangra por ambos bordes.
```

## Umbral mínimo de envío

**No se declara un diseño/animación "validado" sin PASS en AMBOS gates.**
Un `GATE técnico: PASS` + `GATE creativo: FAIL` (o sin evaluar) se reporta
como **no validado**, nunca como "validado a falta de pulir detalles" —
el ejemplo de la escala de "GAME" en EXP-005 es exactamente este caso.

## Formato de salida esperado

1. Tabla del GATE técnico (4 ejes) + veredicto `PASS`/`FAIL`.
2. Tabla del GATE creativo (5 ejes) + veredicto `PASS`/`FAIL`, marcando
   explícitamente si el veredicto viene de revisión humana o de
   autoevaluación disciplinada a falta de ella.
3. Log de 3 peores problemas, cada uno etiquetado con su GATE.
4. Veredicto combinado: `VALIDADO` solo si ambos GATEs son `PASS`;
   `NO VALIDADO` en cualquier otro caso, listando qué GATE(s) faltan.
5. Nunca cerrar la crítica sin haber renderizado y medido — un comp sin
   render verificado no es evaluable por esta skill, en ningún GATE.
