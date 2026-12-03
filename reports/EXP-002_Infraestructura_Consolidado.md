# AudiovisualLab — Infraestructura integral de análisis audiovisual
## Fases 0–6 de infraestructura — informe consolidado

**Fecha:** 2026-12-02 · **STOP vigente:** no se modificó ningún proyecto ni
composición de DaVinci Resolve.

---

## 1. Inventario y reutilización (Fase 0)

Ver detalle completo en `EXP-002_Fase0_Inventario.md`. Resumen de decisiones:

- **No se reinstaló PyTorch.** Se reutiliza, intacto, `/home/lizfer/venvs/pytorch`
  (torch 2.14.1+cu126, CUDA 12.6, cuDNN 9.10.2, RTX 4060 verificada
  funcionalmente con una multiplicación de matrices en GPU).
- Los tres entornos nuevos se crearon como **hermanos** en
  `/home/lizfer/venvs/` dentro de WSL2 (Ubuntu-24.04), no en Windows,
  reutilizando GPU/driver ya verificados allí.
- FFmpeg portátil se instaló en Windows de todas formas (sección 2) porque el
  proceso del MCP de DaVinci corre nativo en Windows y no ve el FFmpeg de WSL.

## 2. FFmpeg portátil en Windows (Fase 1)

| Paso | Resultado |
|---|---|
| Descarga | `https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip` (build 9.1, 2026-11-20) |
| Verificación SHA-256 | Publicado y calculado coinciden byte a byte (`b9bbbb3a...d658fd`) — comparación hecha en código, no visual |
| Instalación | Portátil en `C:\Users\creynoso\Tools\ffmpeg\` (bin/doc/presets), sin instalador, sin admin |
| Respaldo de PATH | `C:\Users\creynoso\Tools\_backups\user_path_backup_20261202_094458.txt` (PATH de usuario completo previo a cualquier cambio) |
| PATH modificado | Solo **usuario** — se agregó únicamente `C:\Users\creynoso\Tools\ffmpeg\bin`, sin duplicados. **PATH de sistema NO tocado** (verificado) |
| Verificación funcional | `ffmpeg -version` / `ffprobe -version` por ruta absoluta: build 9.1-essentials con NVENC/NVDEC/CUDA, libx264/libx265 habilitados |
| Detección por el MCP de DaVinci | **Sigue reportando `false`** en `media_analysis.capabilities()` — confirmado: el proceso del MCP ya estaba en marcha antes del cambio de PATH y no lo relee. **Requiere reiniciar el cliente/servidor MCP** para que lo detecte. No se reinició nada en esta sesión. |

### Procedimiento de reversión (Fase 1)
```powershell
# 1. Quitar la entrada del PATH de usuario
$p = [Environment]::GetEnvironmentVariable('Path','User')
$clean = ($p -split ';' | Where-Object { $_ -ne 'C:\Users\creynoso\Tools\ffmpeg\bin' }) -join ';'
[Environment]::SetEnvironmentVariable('Path', $clean, 'User')
# 2. (opcional) restaurar el PATH previo tal cual
# Get-Content "C:\Users\creynoso\Tools\_backups\user_path_backup_20261202_094458.txt" -Raw | ...
#   [Environment]::SetEnvironmentVariable('Path', $_, 'User')
# 3. Borrar los archivos
Remove-Item "C:\Users\creynoso\Tools\ffmpeg" -Recurse -Force
```

## 3. Visión artificial clásica — `.venv-vision` (Fase 2)

**Ubicación:** `/home/lizfer/venvs/vision` (WSL, Python 3.12.3, venv estándar)
**requirements:** `scripts/requirements/vision.requirements.txt`

| Paquete | Versión |
|---|---|
| opencv-python-headless | 5.1.0.95 |
| scenedetect-headless | 0.7.3 |
| numpy | 2.5.5 |
| pillow | 13.0.0 |

**Incidencia encontrada y corregida:** instalar `scenedetect[opencv]` trae
`opencv-python` (no headless) como dependencia; tener ambas variantes de
OpenCV **o** ambas variantes de scenedetect en el mismo venv rompe el import
de `cv2` al desinstalar una de ellas (comparten rutas de archivo y una
desinstalación se lleva los binarios de la otra). Solución: instalar solo
`scenedetect-headless` + `opencv-python-headless`, sin la variante no-headless
de ninguna de las dos, y reinstalar con `--force-reinstall` si esto ya
ocurrió. **Misma precaución aplica, por diseño, a PaddlePaddle CPU/GPU en la
Fase 4 — no se instalaron ambas.**

**Pruebas funcionales (todas con el video de referencia real, medidas, no
asumidas)** — `scripts/vision_smoketest.py`, resultado completo en
`reports/EXP-002_Fase2_Vision_SmokeTest.json`:

| Prueba | Resultado medido |
|---|---|
| Decodificación MP4 | OK — 898 frames, 30.0 fps, 3840×2160, 29.93 s |
| Extracción de fotogramas | 8/8 muestras guardadas en `references/frames/` |
| Detección de escenas | **19 escenas reales** (PySceneDetect ContentDetector) |
| Optical flow (Farneback) | magnitud media 9.15 px, máxima 1312.7 px |
| Seguimiento de puntos (Lucas-Kanade) | 200 puntos semilla, 185 rastreados con éxito |
| Detección de contornos (Canny) | 199 contornos |
| Comparación de imágenes | MSE 9166.1, correlación de histograma 0.9954 |
| Hoja de contacto | generada en `references/frames/contact_sheet.jpg` |

Además (Fase 6 adelantada): `scripts/scene_palette_frames.py` extrajo un
fotograma representativo y una paleta de 5 colores dominantes por cada una de
las 19 escenas reales (`reports/EXP-002_Fase6_Scenes_Palette.json`,
`references/frames/scenes/`).

## 4. Análisis sonoro — `.venv-audio` (Fase 3)

**Ubicación:** `/home/lizfer/venvs/audio` (WSL)
**requirements:** `scripts/requirements/audio.requirements.txt`

| Paquete | Versión |
|---|---|
| librosa | 1.0.1 |
| faster-whisper | 1.2.1 |
| ctranslate2 | 4.9.1 |
| av (PyAV) | 13.1.0 (pinned — ver incidencia) |

**Incidencias encontradas y corregidas (documentadas, no asumidas):**

1. `faster-whisper` 1.2.1 llama a `av.open(..., metadata_errors=...)`; la
   versión de PyAV que pip resuelve por defecto (19.0.2) ya no acepta ese
   parámetro → `TypeError`. **Fix:** pin `av<14` (quedó en 13.1.0).
2. **GPU confirmado NO heredado automáticamente del venv de PyTorch** — exactamente
   la precaución que pediste verificar. `ctranslate2` necesita `libcublas.so.12`
   en tiempo de ejecución y no lo trae empaquetado; sin `LD_LIBRARY_PATH`
   apuntando a él, falla con `RuntimeError: Library libcublas.so.12 is not
   found`. **Fix, sin duplicar el stack CUDA:** `LD_LIBRARY_PATH` apunta a las
   rutas `nvidia/{cublas,cudnn,cuda_runtime,...}/lib` ya instaladas dentro del
   venv de PyTorch existente. Mecanismo reproducible: `scripts/wsl_run.ps1
   audio ...` ya inyecta esta variable automáticamente.

**Pruebas funcionales reales** (`scripts/audio_smoketest.py`, audio extraído
del propio `60838340.mp4`, resultado en
`reports/EXP-002_Fase3_Audio_SmokeTest.json`):

| Prueba | Resultado medido |
|---|---|
| Lectura de audio | 29.962 s, pista AAC 48 kHz estéreo original, remuestreada a 16 kHz mono para pruebas |
| BPM | 156.25 (60 beats detectados) |
| Onsets | 149 (primeros 10 listados en el JSON) |
| Análisis espectral | centroide 2590.6 Hz, rolloff 5240.7 Hz, RMS 0.265 |
| Transcripción (faster-whisper, modelo `tiny`, es) | **GPU confirmado activo** (`device_used: cuda:float16`, sin fallback). Idioma detectado `es`, probabilidad 1.0. **0 segmentos de habla** — resultado real: la pista es música/diseño sonoro, sin diálogo, confirmado también sin filtro VAD. |
| Generación de SRT | No aplica (no hay segmentos de habla que exportar) |

## 5. OCR — `.venv-ocr` (Fase 4)

**Ubicación:** `/home/lizfer/venvs/ocr` (WSL) · **CPU únicamente, confirmado**
(`paddle.is_compiled_with_cuda() == False`). No se instaló la variante GPU.
**requirements:** `scripts/requirements/ocr.requirements.txt`

| Paquete | Versión |
|---|---|
| paddlepaddle | 3.3.1 (CPU) |
| paddleocr | 3.7.0 |

**Incidencia encontrada y corregida:** PP-OCRv6 sobre `paddlepaddle` 3.3.1
(ejecutor PIR nuevo) falla con
`NotImplementedError: ConvertPirAttribute2RuntimeAttribute not support
[pir::ArrayAttribute<pir::DoubleAttribute>]` al usar la ruta oneDNN por
defecto en CPU. **Fix:** `enable_mkldnn=False` en el constructor de
`PaddleOCR` (ya aplicado en `scripts/ocr_smoketest.py`). Con el fix, la
inferencia corre sin error (más lenta, al no usar oneDNN — aceptable para
validación; si el rendimiento CPU es insuficiente en uso real, la alternativa
es fijar una versión anterior de `paddlepaddle`, no mezclar CPU/GPU).

**Prueba funcional real** sobre los 8 fotogramas extraídos del video de
referencia (idioma `es`, que también reconoce texto latino en inglés):

| Fotograma (s≈) | Texto detectado (confianza) |
|---|---|
| 0.00 | (ninguno) |
| 4.27 | ruido de baja confianza, sin texto legible |
| 8.53 | **"FAST BREAKS" / "FASTBREAKS"** (0.98–0.9999) — coincide exactamente con lo visto a simple vista |
| 12.80 | **"THE"** (0.9998); resto ruido |
| 17.07 | **"EVERLAST"** (0.95, marca real en el equipo de gimnasio visible en cuadro) |
| 21.33 | **"GET READY"** (0.9987) — coincide exactamente con lo visto a simple vista |
| 25.60 | (ninguno) |
| 29.90 | ruido de baja confianza |

Confirma que el OCR detecta con alta confianza el texto de título real
superpuesto (kinetic typography) y descarta razonablemente el resto.

## 6. Integración con PyTorch existente (Fase 5)

- **Intérprete identificado:** `/home/lizfer/venvs/pytorch/bin/python` (no
  modificado, no reinstalado).
- **CUDA verificado:** `torch.cuda.is_available() == True`, CUDA 12.6, cuDNN
  9.10.2, GPU `NVIDIA GeForce RTX 4060`, capability (8, 9).
- **Inferencia básica comprobada:** multiplicación de matrices 4096×4096 en
  GPU, ~160 ms, ~210 MB reservados — sin descargar ningún modelo.
- **Modelos de visión ya disponibles** en ese venv, reutilizables sin
  descargar nada nuevo: `open_clip_torch` (similitud visual semántica —
  cubre exactamente lo que `media_analysis` de DaVinci reporta como
  "no disponible" en Windows), `torchvision` (clasificación/detección
  estándar), `transformers`/`timm`/`spandrel` (backbones de clasificación y
  super-resolución).
- **Propuesta de modelos adicionales** (NO descargados — requieren tu
  aprobación explícita, por restricción):
  - *Clasificación visual / similitud semántica:* `open_clip_torch` ya
    instalado — solo falta bajar pesos de un checkpoint (p. ej.
    `ViT-B-32` / `laion2b_s34b_b79k`, ~600 MB) la primera vez que se use.
  - *Segmentación:* `segment-anything` (SAM) o `ultralytics` (YOLO-seg) —
    ninguno instalado aún.
  - *Seguimiento:* OpenCV clásico (ya cubierto en `.venv-vision`, sin GPU) es
    suficiente para el uso previsto; no se propone añadir un tracker basado en
    deep learning salvo que el contenido lo requiera.
  - *Similitud semántica de audio:* `CLAP` vía `transformers` (ya instalado en
    el venv de PyTorch) — sin pesos descargados todavía.
- **Mecanismo de invocación reproducible desde Windows:**
  `scripts/wsl_run.ps1 pytorch <script.py> <args...>` (mismo wrapper que
  vision/audio/ocr).

## 7. Mecanismo reproducible Windows → WSL

`scripts/wsl_run.ps1` (probado end-to-end para los 4 entornos):

```powershell
.\wsl_run.ps1 vision  /mnt/c/.../scripts/vision_smoketest.py --video ... --frames-dir ... --report ...
.\wsl_run.ps1 audio   /mnt/c/.../scripts/audio_smoketest.py --wav ... --report ...
.\wsl_run.ps1 ocr     /mnt/c/.../scripts/ocr_smoketest.py --frames-dir ... --report ...
.\wsl_run.ps1 pytorch -c "import torch; print(torch.cuda.is_available())"
```

Inyecta automáticamente el `LD_LIBRARY_PATH` de CUDA reutilizado para el caso
`audio`; para los demás, invoca el intérprete correspondiente directamente.
Todos los paths que se le pasen deben ser de estilo WSL (`/mnt/c/...`); el
workspace de Windows es visible sin copiar nada.

## 8. Entregables generados en esta sesión

- `scripts/vision_smoketest.py`, `scripts/audio_smoketest.py`,
  `scripts/ocr_smoketest.py`, `scripts/scene_palette_frames.py`,
  `scripts/wsl_run.ps1` — todos reproducibles, con rutas por parámetro.
- `scripts/requirements/{vision,audio,ocr,pytorch.existing}.requirements.txt`
  — versiones exactas congeladas (`pip freeze`).
- `reports/EXP-002_Fase0_Inventario.md`,
  `reports/EXP-002_Fase2_Vision_SmokeTest.json`,
  `reports/EXP-002_Fase3_Audio_SmokeTest.json`,
  `reports/EXP-002_Fase4_OCR_SmokeTest.json`,
  `reports/EXP-002_Fase6_Scenes_Palette.json`,
  `reports/EXP-002_Fase1_Analisis_Tecnico.md` (actualizado con hallazgos
  visuales reales).
- `references/frames/` — 8 muestras uniformes + hoja de contacto;
  `references/frames/scenes/` — 19 fotogramas por escena real + hoja de
  contacto etiquetada.
- `tests/ref_audio_16k_mono.wav` — audio de prueba extraído (no es una
  derivación del master, es un archivo de trabajo temporal para QA, vive en
  `tests/` como indican las restricciones de organización).
- `C:\Users\creynoso\Tools\ffmpeg\` + respaldo de PATH en
  `C:\Users\creynoso\Tools\_backups\`.

## 9. Restricciones — estado

| Restricción | Estado |
|---|---|
| No permisos de administrador | ✅ todo instalado en espacio de usuario |
| No modificar entorno del MCP | ✅ no tocado |
| No actualizar DaVinci / Python global / Node / drivers NVIDIA | ✅ ninguno tocado |
| No APIs de pago | ✅ todo local/offline |
| Descargas solo de fuentes oficiales/verificadas | ✅ gyan.dev (FFmpeg, checksum verificado), PyPI (resto) |
| Cargas de GPU secuenciales | ✅ vision/audio/ocr/pytorch se probaron una a la vez, nunca en paralelo |
| No declarar éxito sin prueba funcional | ✅ cada fase corrió contra el video/audio real, no solo `import` |
| No modificar proyectos de DaVinci | ✅ ningún proyecto tocado |
| No descargar modelos pesados sin justificar | ✅ ningún modelo nuevo descargado; solo se usó lo ya presente en el venv de pytorch |

**STOP sigue vigente:** no se ha tocado ningún proyecto ni composición de
DaVinci Resolve. La Fase 1 original (reconstrucción en Fusion) espera tu GO
explícito.
