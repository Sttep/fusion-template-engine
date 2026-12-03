-- EXP-004 T06 — animación nativa de "GAME" vía Lua puro dentro de Fusion.
-- NO EJECUTAR AUTOMÁTICAMENTE. Este script se presenta para revisión; debe
-- correrse manualmente (Workspace > Console, pegar y ejecutar; o Workspace >
-- Scripts > Edit, guardar y lanzar desde el menú) dentro de un comp Fusion
-- vacío y desechable, nunca sobre Prototype 01/02.
--
-- Reproduce exactamente el mismo grafo y curva que T01-T05 (Size: 2.0 en f0,
-- 1.2 en f4, 0.7 en f8, 0.5 en f12, lineal), para comparar si construir el
-- grafo y los keyframes puramente desde la consola de Fusion (sin pasar por
-- el bridge MCP en absoluto) cambia algo en el render.
--
-- Deliberadamente NO se usa comp:Lock()/comp:Unlock() alrededor de las
-- escrituras de valor, siguiendo la restricción de seguridad ya establecida
-- en esta sesión (no escribir valores dentro de Composition.Lock()).

local comp = fusion:GetCurrentComp()

comp:StartUndo("EXP-004 T06 build")

local bg = comp:AddTool("Background", -1, -1)
bg:SetAttrs({TOOLS_Name = "BG_T06"})
bg.TopLeftRed = 0; bg.TopLeftGreen = 0; bg.TopLeftBlue = 0; bg.TopLeftAlpha = 1
bg.TopRightRed = 0; bg.TopRightGreen = 0; bg.TopRightBlue = 0; bg.TopRightAlpha = 1
bg.BottomLeftRed = 0; bg.BottomLeftGreen = 0; bg.BottomLeftBlue = 0; bg.BottomLeftAlpha = 1
bg.BottomRightRed = 0; bg.BottomRightGreen = 0; bg.BottomRightBlue = 0; bg.BottomRightAlpha = 1

local txt = comp:AddTool("TextPlus", -1, -1)
txt:SetAttrs({TOOLS_Name = "GameText_T06"})
txt.StyledText = "GAME"
txt.Center = Point(0.5, 0.5)
txt.Size = 0.16
txt.Red1 = 1; txt.Green1 = 1; txt.Blue1 = 1; txt.Alpha1 = 1
txt.Enabled1 = true
txt.ElementShape1 = 1  -- modo contorno, igual que T01-T05
txt.Thickness1 = 0.01

local xf = comp:AddTool("Transform", -1, -1)
xf:SetAttrs({TOOLS_Name = "Xf_T06"})
xf:ConnectInput("Input", txt)

-- Keyframes nativos: asignar una tabla indexada por tiempo directamente al
-- input crea un BezierSpline igual que add_keyframe del MCP, pero sin pasar
-- por el bridge Python en ningún momento.
xf.Size = {
  [0] = 2.0,
  [4] = 1.2,
  [8] = 0.7,
  [12] = 0.5,
}

local mrg = comp:AddTool("Merge", -1, -1)
mrg:SetAttrs({TOOLS_Name = "Mrg_T06"})
mrg:ConnectInput("Background", bg)
mrg:ConnectInput("Foreground", xf)

local mediaOut = comp.MediaOut1
if mediaOut == nil then
  mediaOut = comp:AddTool("MediaOut", -1, -1)
end
mediaOut:ConnectInput("Input", mrg)

comp:EndUndo(true)

print("T06 build complete: BG_T06 -> Xf_T06(GameText_T06) -> Mrg_T06 -> MediaOut1")
