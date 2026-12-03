# fusion-template-engine

Motor experimental para recrear plantillas de motion graphics como composiciones nativas de
Fusion (DaVinci Resolve): se mide la animación de un vídeo de referencia fotograma a fotograma,
se guarda como un *spec* JSON y un compilador lo convierte en un `.comp` con nodos nativos
(Text+, Transform, Merge, máscaras) y keyframes reales, editable y reutilizable con otros
textos, paleta o fuente.

## Estructura

| Carpeta | Contenido |
|---|---|
| `engine/` | Compiladores (`compile_comp.py` v1, `compile_layers.py` genérico por capas), medición y auditoría, captura de frames desde Resolve, specs y parámetros de variantes |
| `templates/fusion/` | Comps generados (`EXP_002_PROTOTYPE_03`, `EXP_002_TEMPLATE_02` y variantes) y biblioteca de componentes `.setting` |
| `scripts/` | Utilidades de análisis (visión, audio, OCR) y requisitos de los entornos |
| `reports/` | Informes de cada experimento (EXP-002 a EXP-005) y auditorías motor vs referencia |
| `tests/` | Renders de las pruebas de validación del motor de animación |

## Uso

```bash
# spec -> .comp (WSL / Linux, Python con fontTools, Pillow, numpy)
python engine/compile_layers.py engine/specs/letsdominate_f158-f203.json salida.comp [engine/params/t2_variant01.json]
```

El `.comp` se importa en un clip de Fusion de Resolve. `engine/capture_frames.py` captura los
frames renderizados a través del servidor MCP de DaVinci Resolve para auditarlos.

## Qué no está incluido

El vídeo de referencia que se estudia es material de terceros sin licencia de redistribución,
así que este repositorio no incluye el vídeo, sus fotogramas, su audio, las comparativas que
muestran fotogramas suyos ni los sprites de acentos extraídos de él
(`templates/fusion/components/accents/`). Los comps que usan esos sprites necesitan
regenerarlos a partir de una referencia propia. Los specs sí están incluidos: son mediciones
(posiciones, tamaños, opacidades y tiempos), no imágenes.
