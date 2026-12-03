# AudiovisualLab — Fase 0: Inventario del entorno
**Fecha:** 2026-12-02
**Alcance:** solo lectura. Nada fue instalado, modificado ni descargado.

---

## 1. Python en Windows

| Intérprete | Ruta | Paquetes relevantes |
|---|---|---|
| 3.14 (default `py`) | `C:\Users\creynoso\AppData\Local\Python\pythoncore-3.14-64\python.exe` | solo `numpy 2.5.1`, `pillow 12.3.0` |
| 3.12 | `C:\Users\creynoso\AppData\Local\Programs\Python\Python312\python.exe` | vacío (solo `pip`) |

- `conda`, `mamba`, `pyenv`: no instalados, no en PATH.
- No hay Anaconda/Miniconda en ninguna ruta estándar.
- `FFmpeg`/`FFprobe`/`mediainfo`/`exiftool`: no en PATH (confirmado también por Fase 1 anterior).
- Entorno del MCP (`C:\Users\creynoso\AppData\Local\davinci-resolve-mcp\venv`): existe — **no se tocó, no se tocará**.
- `AudiovisualLab\`: no contiene ningún `.venv`/`pyvenv.cfg` todavía.

## 2. GPU y drivers (visible desde Windows)

- NVIDIA GeForce RTX 4060, driver **610.88**, 8188 MiB VRAM total, ~6.2 GB libres en el momento de la medición.

## 3. Disco (Windows)

| Unidad | Libre | Usado |
|---|---|---|
| C: | 787.3 GB | 1073.9 GB |
| Z: (red) | 1600 GB | 7713.7 GB |
| D: | no presente/accesible |

## 4. WSL2 — Ubuntu-24.04 (Running, WSL version 2)

- Usuario Linux: `lizfer` (distinto del usuario Windows `creynoso` — mismo equipo).
- Python de sistema: **3.12.3** (`/usr/bin/python3`).
- **FFmpeg 6.1.1-3ubuntu5 y FFprobe ya instalados** y en PATH (`/usr/bin/ffmpeg`, `/usr/bin/ffprobe`).
- `nvidia-smi` funcional dentro de WSL: mismo RTX 4060, driver 610.88, passthrough de GPU confirmado operativo.
- Disco: filesystem Linux nativo (`/dev/sdd`, ext4) 1007 GB total, 819 GB libres. `/mnt/c` monta el mismo C: de Windows (mismos 788 GB libres); el workspace es accesible desde WSL en `/mnt/c/Users/creynoso/AudiovisualLab`.
- No hay `conda` en WSL.

### Entorno PyTorch ya existente — **localizado y verificado, no modificado**

`/home/lizfer/venvs/pytorch` (venv estándar, Python 3.12.3, **7.0 GB** en disco):

| Paquete | Versión |
|---|---|
| torch | 2.14.1+cu126 |
| torchvision | 0.29.1+cu126 |
| opencv-python-headless | 5.0.0.93 |
| open_clip_torch | 3.3.0 |
| numpy | 2.5.2 |
| pillow | 12.3.0 |
| transformers / diffusers / accelerate / timm / spandrel | presentes |
| CUDA 12.6 (cublas, cudnn 9.10.2, cufft, curand, cusolver, nccl, etc.) | wheels completos instalados |

**Verificación funcional (sin descargar modelos, sin modificar el venv):**

```
torch 2.14.1+cu126
cuda_available: True
cuda_version: 12.6
cudnn_version: 91002
device: NVIDIA GeForce RTX 4060
capability: (8, 9)
```

Prueba de inferencia básica: multiplicación de matrices 4096×4096 en GPU —
completada en ~160 ms, ~210 MB reservados en VRAM. **GPU funcional de extremo a
extremo**, no solo "driver presente".

Venvs hermanos encontrados (mismo `~/venvs/`, no relacionados con este proyecto):
`iopaint` (inpainting) y `~/.cache/rembg-venv` (remoción de fondos). Revisados
por si traían whisper/librosa/paddleocr/scenedetect reutilizables — **no
contienen ninguno de los cuatro**.

---

## 5. Qué se puede reutilizar vs. qué falta

| Necesidad (según plan original) | ¿Ya existe? | Dónde |
|---|---|---|
| Intérprete con torch + CUDA funcional (Fase 5) | ✅ Sí, completo y verificado | WSL `/home/lizfer/venvs/pytorch` |
| `opencv-python-headless` (Fase 2) | ✅ Sí, misma familia de versión pedida | Mismo venv |
| `numpy`, `pillow` (Fase 2) | ✅ Sí | Mismo venv |
| `open_clip_torch` (similitud visual semántica, relevante para Fase 5/6) | ✅ Sí | Mismo venv |
| FFmpeg/FFprobe (para pipelines de script, no para el MCP) | ✅ Sí, ya en PATH de WSL | WSL nativo |
| `scenedetect-headless` (Fase 2) | ❌ No existe en ningún venv | — |
| `librosa`, `faster-whisper` (Fase 3) | ❌ No existen | — |
| `PaddleOCR`, `PaddlePaddle` (Fase 4) | ❌ No existen | — |
| FFmpeg/FFprobe **en Windows**, detectable por el MCP de DaVinci | ❌ No existe — el proceso del MCP corre nativo en Windows (`sys_platform: win32`) y no ve el FFmpeg de WSL | — |
| `conda`/gestor de entornos | ❌ No instalado en ningún lado | — |

## 6. Recomendación (pendiente de tu confirmación antes de crear nada)

1. **No reinstalar torch.** Reutilizar `/home/lizfer/venvs/pytorch` tal cual,
   sin tocarlo, tal como pide la Fase 5.
2. Para evitar duplicar ~7 GB de ruedas CUDA/torch innecesariamente, **crear
   `.venv-vision` como un venv hermano en WSL** (`/home/lizfer/venvs/vision`)
   en lugar de en Windows — reutilizando que WSL ya tiene FFmpeg, GPU
   verificada y las mismas versiones de `numpy`/`pillow`/`opencv` que se iban a
   instalar de cero. Solo faltaría añadir `scenedetect-headless` (ligero, sin
   CUDA propio).
3. `.venv-audio` y `.venv-ocr`: no hay nada que reutilizar — se crean desde
   cero. Recomendación: también en WSL (mismo disco con más espacio libre,
   mismo acceso a GPU verificado, mismo FFmpeg ya resuelto), como venvs
   hermanos (`/home/lizfer/venvs/audio`, `/home/lizfer/venvs/ocr`), separados
   entre sí como exige la Fase 4 (PaddlePaddle CPU/GPU no mezclado).
4. **Fase 1 (FFmpeg portátil en Windows) sigue siendo necesaria sin cambios**:
   es para que el propio proceso del MCP de DaVinci (que corre nativo en
   Windows) lo detecte — el FFmpeg de WSL le es invisible. No se reemplaza por
   el de WSL.
5. Los scripts de las nuevas venvs leerán/escribirán en el workspace
   `AudiovisualLab` vía `/mnt/c/Users/creynoso/AudiovisualLab`, visible desde
   WSL sin copiar nada. Los `.venv-*` en sí NO se guardan dentro de
   `/mnt/c/...` (penaliza rendimiento de E/S cruzada Windows↔WSL); solo el
   workspace de datos/scripts vive ahí.

Ningún archivo fue descargado, ningún venv fue creado, ningún PATH fue
modificado. Esperando confirmación de la estrategia (sección 6) antes de
ejecutar las Fases 1–4.
