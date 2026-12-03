# EXP-002 — Motion Blueprint: primeros 90 fotogramas (3.00s) de la referencia
**Fuente:** `references/60838340.mp4`, frames 0–89, extraídos íntegramente a
`references/frames/first90/` (90 archivos). Métricas por fotograma en
`reports/EXP-002_MotionBlueprint_raw.json` (script
`scripts/motion_blueprint_extract.py`, venv `.venv-vision`, sin OCR masivo —
ver nota de optimización al final).

**Hallazgo central:** PySceneDetect reporta esto como **una sola escena**
(0.00–3.70s). La realidad medida es **al menos 4 segmentos visuales
claramente distintos** dentro de esos 90 frames, con 2 transiciones internas
rápidas que un detector de cortes por contenido no está diseñado para
capturar (son revelados/morphs progresivos, no cortes duros). Esto confirma
la advertencia del encargo: *"no confundir una detección de escenas con un
análisis completo de motion graphics"*.

---

## Segmento 1 — Entrada sobredimensionada de "GAME" (f0–f17, 0.00–0.57s)

| Frame | t (s) | white_area_frac | Evento |
|---|---|---|---|
| 0 | 0.00 | **0.0276** (máximo de toda la ventana) | "GAME" en **contorno**, escala enorme, **sangra fuera de encuadre** por ambos lados — confirma el hallazgo de la revisión independiente |
| 2 | 0.07 | 0.0215 | Encogiendo, aún grande |
| 4 | 0.13 | 0.0112 | Encogiendo más, aparece una **línea diagonal de motion-blur/scan** cruzando el texto |
| 8 | 0.27 | 0.0046 | Pequeño, tenue; primeras marcas verdes "x" dispersas aparecen |
| 12 | 0.40 | 0.0030 (mínimo local) | Tamaño/opacidad mínimos — punto de inflexión antes de la transición de contorno a sólido |

**Curva de escala/opacidad:** decaimiento marcadamente **no lineal** (ease-out
agresivo), de 0.0276 → 0.0030 en 12 frames (0.4s) — no es un simple
"shrink" uniforme, combina reducción de tamaño con caída de opacidad y un
artefacto de distorsión direccional (scan line).

## Segmento 2 — Contorno→sólido + reveal de "TIME" en verde (f18–f52, 0.60–1.73s)

| Frame | t (s) | white_area | green_area | Evento |
|---|---|---|---|---|
| 18 | 0.60 | 0.0082 | 0.0012 | "GAME" empieza a rellenarse (contorno→sólido), no es instantáneo |
| 24 | 0.80 | 0.0104 | 0.0 | Relleno progresando |
| 30 | 1.00 | 0.0162 | **0.0044** | "TIME" empieza a aparecer, **en VERDE** (no blanco — corrige una decisión incorrecta del prototipo 01) |
| 36 | 1.20 | 0.0202 | 0.0162 | Ambas palabras creciendo en área |
| 42 | 1.40 | 0.0188 | 0.0191 | Composición "GAME" (blanco sólido) / "TIME" (verde) **asentada** — coincide con el onset/beat 1.44s medido (desfase 1 frame) |
| 52 | 1.73 | 0.0125 | 0.0139 | Hold breve antes del siguiente evento |

**Hallazgo clave:** "GAME" nunca vuelve a mostrarse en puro contorno después
de este segmento — hay una **animación real de contorno a sólido**, no un
simple corte. "TIME" es **verde**, no blanco (error a corregir).

## Segmento 3 — Zigzag wipe + reveal de "NO EXCUSES" (f53–f70, 1.77–2.33s)

| Frame | t (s) | green_area | MSE vs anterior | Evento |
|---|---|---|---|---|
| 53 | 1.77 | 0.096 | **2941.9** (pico máximo de toda la ventana) | **Inicio del wipe** — alineado casi exacto con el onset real medido en 1.792s (Librosa) |
| 58 | 1.93 | 0.317 | 75.1 | Avance del wipe, letra "N" revelada parcialmente |
| 61 | 2.03 | 0.601 | 393.6 | "NO" visible, resto cubierto |
| 64 | 2.13 | 0.903 | 647.7 | "NO EX..." progresando |
| 67 | 2.23 | **0.972** | 826.7 | Reveal prácticamente completo — "NO EXCUSES" legible, cerca del onset/beat 2.208s |
| 70 | 2.33 | 0.965 | 307.6 | Composición asentada |

**El borde del wipe es un zigzag/chevron real** (ángulos agudos repetidos),
confirmado por recorte de primer plano
(`references/frames/wipe_edge_closeup_f58.jpg`) — **NO es circular**. Esto
corrige una conclusión errónea de la Fase 2 anterior: el "Circular Wipe" que
identifiqué en la escena 10 (18.00–18.87s) **es una transición adicional y
distinta**; el **Zigzag Wipe original SÍ existe** en la referencia, aquí
mismo, en el segundo ≈1.8–2.1s. Ambos módulos (zigzag y circular) tienen
evidencia real; ninguno debe eliminarse.

**Curva de revelado:** green_area sube de 0.096 a 0.97 en 14 frames (~0.47s)
— progresión casi lineal en el tramo medio (f58→f67), con aceleración al
inicio. El texto "NO EXCUSES" se revela en sincronía con el barrido,
apareciendo de izquierda a derecha.

**Textura:** grano/ruido procedural sutil visible sobre toda la imagen,
más perceptible sobre el verde — confirma "texturas procedurales" del
hallazgo independiente.

## Segmento 4 — Hold en verde + salida + arranque de la siguiente transición (f70–f89, 2.33–2.97s)

| Frame | t (s) | Evento |
|---|---|---|
| 70–82 | 2.33–2.73 | "NO EXCUSES" sostenido, green_area estable 0.96–0.98 |
| 83–85 | 2.77–2.83 | "NO EXCUSES" **comienza a encogerse/desvanecerse** (no es un hold estático hasta el final) — alineado con el onset 2.816s |
| 86–88 | 2.87–2.93 | Texto principal ya no visible; **marcas "x" blancas crecen progresivamente de tamaño** (elemento secundario con su propia animación, independiente del texto principal) |
| 89 | 2.97 | Aparecen las primeras letras blancas **"...LL"** entrando por el borde derecho — arranque de la transición siguiente, justo en el límite de nuestra ventana de 90 frames, alineado casi exacto con el onset/beat 2.944s |

---

## Correspondencia eventos visuales ↔ audio (Librosa, medido)

| Evento visual | Frame medido | Tiempo | Onset/beat real más cercano | Desfase |
|---|---|---|---|---|
| "GAME"/"TIME" se asienta | 42 | 1.40s | onset+beat 1.44s | 1 frame |
| Inicio del zigzag wipe | 53 | 1.77s | onset 1.792s | <1 frame |
| Reveal "NO EXCUSES" completo | 67 | 2.23s | onset+beat 2.208s | <1 frame |
| "NO EXCUSES" inicia salida | 84 | 2.80s | onset 2.816s | <1 frame |
| Arranque transición siguiente | 89 | 2.97s | onset+beat 2.944s | <1 frame |

**Prácticamente todos los eventos de cambio de composición caen dentro de
1 frame de un onset o beat real** — la referencia está cuantizada al ritmo de
forma mucho más estricta de lo que el prototipo 01 reproduce (que solo
pulsaba ±5% de escala en 4 beats, sin ningún cambio de composición).

---

## Nota de optimización (cumplida)

No se corrió PaddleOCR sobre los 90 fotogramas. La segmentación de texto se
hizo por **máscaras de color** (blanco/verde, sin red neuronal) y la lectura
de las palabras se hizo por **inspección visual humana** sobre hojas de
contacto deduplicadas (25 fotogramas representativos + 2 recortes puntuales),
no sobre los 90 completos. La detección automática de "estados visuales"
(`visual_states_detected`, 11 estados vía corte por correlación de histograma
y MSE) sirvió para decidir qué fotogramas merecían inspección, en vez de
mirar los 90 uno por uno.

## Evidencia

- `references/frames/first90/` — 90 fotogramas completos.
- `references/frames/first90_contact_sheet.jpg` — 25 fotogramas representativos etiquetados.
- `references/frames/last7_contact_sheet.jpg` — detalle de la salida (f83–f89).
- `references/frames/wipe_edge_closeup_f58.jpg` — prueba del borde zigzag real.
- `reports/EXP-002_Comparativa_Ref_vs_Prototipo01.jpg` — comparación directa referencia vs. prototipo 01 en los mismos 6 timecodes.
- `reports/EXP-002_MotionBlueprint_raw.json` — datos crudos por fotograma.
