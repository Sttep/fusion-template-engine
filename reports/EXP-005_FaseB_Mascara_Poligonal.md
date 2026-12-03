# EXP-005 — Fase B: máscara poligonal, instrucciones para creación manual

**Por qué a mano:** confirmado en EXP-004 que `PolylineMask.Polyline` no
se puede escribir de forma fiable vía el bridge MCP (`get_input` devuelve
`null` tras escribir), y que reconstruir la sintaxis `.setting` sin datos
reales produce una máscara de cobertura cero. Necesitamos una exportación
real, dibujada por un humano en la UI de Fusion, como referencia de
serialización verdadera — no otra reconstrucción.

**Ya preparé el escenario** para que no tengas que montar nada: timeline
`FaseB_PolygonManual` (proyecto "Ensayo"), con un `Background` blanco
(`BG_White_Manual`) ya conectado a `MediaOut1` y con `MultiplyByMask`
activado de antemano. Solo falta la máscara.

## Pasos en Fusion

1. Abre la página **Fusion** (pestaña inferior de Resolve) con el clip de
   `FaseB_PolygonManual` seleccionado en el timeline.
2. En el visor, asegúrate de estar viendo la salida de `BG_White_Manual`
   (haz doble clic sobre ese nodo si no es el que se ve).
3. En la barra de herramientas del visor (parte superior del panel de
   previsualización) busca el ícono de **Polygon** dentro del grupo de
   herramientas de máscara (junto a Rectangle, Ellipse, etc. — el ícono es
   un polígono irregular).
4. Haz clic en ese ícono. El cursor queda armado para dibujar.
5. Dibuja un patrón en **zigzag**: haz clic en puntos alternando arriba y
   abajo, de izquierda a derecha, formando una franja dentada (como el
   borde del wipe que mide el `EXP-002_MotionBlueprint.md`, sección del
   wipe en zigzag). 6–8 puntos son suficientes.
6. Para cerrar el polígono, haz clic de nuevo sobre el primer punto, o
   presiona Enter/Return.
7. Esto crea automáticamente un nodo `Polygon1` en el flow, y lo conecta
   como `EffectMask` de `BG_White_Manual` (deberías ver el recorte
   aplicado inmediatamente en el visor, porque ya dejé `MultiplyByMask`
   activado).
8. **Para animarlo** (opcional pero recomendado, ya que Fase B pide
   comprobar si se puede animar correctamente): mueve el playhead a otro
   frame (por ejemplo, frame 20) y arrastra uno o varios puntos del
   polígono, o arrastra la forma completa un poco hacia un lado. Fusion
   crea un keyframe automáticamente en la spline del polígono — lo verás
   en el panel de Keyframes/Spline en la parte inferior.
9. Avísame cuando hayas terminado (con o sin animación) — yo me encargo de
   exportar el `.comp`/`.setting` resultante (`timeline_item_fusion
   export_comp`, una operación de solo lectura, no hace falta que la
   hagas tú manualmente), leer la sintaxis real que generó Fusion para los
   puntos y la animación, y con eso:
   - Intentar reimportar ese mismo archivo en una timeline nueva y
     desechable, para confirmar que es reutilizable.
   - Probar si puedo editar los puntos/la animación de esa máscara real
     (ya con sintaxis confirmada, no adivinada) vía `fusion_comp` o
     edición directa del `.setting`.
   - Documentar el resultado en esta misma Fase B.

Si por cualquier motivo el dibujo manual tampoco permite una edición o
reutilización fiable, queda autorizada directamente la alternativa de
máscara generada por script (Pillow/OpenCV, importada como `Loader`,
con transformación/animación editable vía `Transform` — como ya estaba
previsto en el diseño original de EXP-002 Fase B).
