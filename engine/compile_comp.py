"""
Motor de recreacion de plantillas - compilador v1
spec (JSON de mediciones por frame) -> archivo .comp de Fusion con nodos nativos
y keyframes reales (BezierSpline / XYPath), listo para import_comp.

Uso (WSL):  python compile_comp.py <spec.json> <salida.comp>
"""
import json, math, os, sys
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

W, H = 1920, 1080
GLOBAL_END = 149
LAST = 89

FONT_PATH = "/mnt/c/Users/creynoso/AppData/Local/Microsoft/Windows/Fonts/Montserrat-Black.ttf"
FONT_NAME, FONT_STYLE = "Montserrat", "Black"   # peso: la referencia es mas pesada que ExtraBold (recortes 100 %)
ASSETS_WIN = r"C:\Users\creynoso\AudiovisualLab\templates\fusion\components"
ASSETS_WSL = "/mnt/c/Users/creynoso/AudiovisualLab/templates/fusion/components"

# --- calibracion Fusion Text+ (medida en v6): "GAME" Size 0.1336 -> 522 px de ancho de tinta
CAL_TEXT, CAL_SIZE, CAL_PX = "GAME", 0.1336, 0.2719 * W
INK_DY = 0.0042       # correccion vertical centro de tinta vs centro Text+ (medido en v7: +0.4 pp abajo)
OUTLINE_PX = 3.2   # grosor del anillo en pantalla; con antialias equivale a los ~2 px brillantes de la referencia

def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

# ---------------------------------------------------------------- font metrics
def set_font(path, name, style):
    global FONT_PATH, FONT_NAME, FONT_STYLE, font, UPM, cmap, hmtx, glyf
    FONT_PATH, FONT_NAME, FONT_STYLE = path, name, style
    font = TTFont(FONT_PATH)
    UPM = font["head"].unitsPerEm
    cmap = font.getBestCmap(); hmtx = font["hmtx"]; glyf = font["glyf"]

set_font(FONT_PATH, FONT_NAME, FONT_STYLE)
PARAMS = {}   # overrides opcionales (textos, colores, fuente) -> variante de la plantilla

def gname(ch):
    return cmap.get(ord(ch), cmap.get(ord("x")))

def glyph_box(ch):
    g = glyf[gname(ch)]
    if g.numberOfContours == 0 and not hasattr(g, "xMin"):
        return 0, 0, 0, 0
    return g.xMin, g.yMin, g.xMax, g.yMax

def layout(text):
    """pen positions per char (advance based, like Text+)"""
    pen, pos = 0, []
    for ch in text:
        adv, lsb = hmtx[gname(ch)]
        pos.append((pen, adv, lsb))
        pen += adv
    return pos, pen

def ink_box(text):
    pos, total = layout(text)
    xs0, xs1, ys0, ys1 = [], [], [], []
    for ch, (pen, adv, lsb) in zip(text, pos):
        if ch == " ":
            continue
        x0, y0, x1, y1 = glyph_box(ch)
        xs0.append(pen + x0); xs1.append(pen + x1); ys0.append(y0); ys1.append(y1)
    return min(xs0), min(ys0), max(xs1), max(ys1), total

_cx0, _cy0, _cx1, _cy1, _ = ink_box(CAL_TEXT)
PX_PER_UNIT_PER_SIZE = CAL_PX / (CAL_SIZE * (_cx1 - _cx0))   # px por (unidad*Size)

def size_for_height(text, h_pct):
    x0, y0, x1, y1, _ = ink_box(text)
    return (h_pct / 100 * H) / (PX_PER_UNIT_PER_SIZE * (y1 - y0))

def nat_width_pct(text, size):
    x0, y0, x1, y1, _ = ink_box(text)
    return size * PX_PER_UNIT_PER_SIZE * (x1 - x0) / W * 100

def ink_center_offset_pct(text, size, aspect):
    """desplazamiento (en % del frame) del centro de tinta respecto al centro de avance"""
    x0, y0, x1, y1, total = ink_box(text)
    d_units = (x0 + x1) / 2 - total / 2
    return d_units * size * PX_PER_UNIT_PER_SIZE * aspect / W * 100

def char_center_offsets_pct(text, size, aspect):
    """centro de avance de cada caracter respecto al centro de avance de la palabra (% frame)"""
    pos, total = layout(text)
    k = size * PX_PER_UNIT_PER_SIZE * aspect / W * 100
    return [((pen + adv / 2) - total / 2) * k for (pen, adv, lsb) in pos]

# ---------------------------------------------------------------- lua emit
tools = []          # (name, lua)
def Y(ypct):        # top-left % -> Fusion Y
    return 1 - ypct / 100
def X(xpct):
    return xpct / 100

def spline(name, keys):
    """keys: dict frame->value, interpolacion lineal (muestras densas)"""
    body = ",\n".join(f"\t\t\t\t[{f}] = {{ {v:.6g}, Flags = {{ Linear = true }} }}" for f, v in sorted(keys.items()))
    tools.append((name, f"\t\t{lua_key(name)} = BezierSpline {{\n\t\t\tKeyFrames = {{\n{body}\n\t\t\t}}\n\t\t}}"))
    return name

def lua_key(name):
    return name if name.isidentifier() and all(ord(c) < 128 for c in name) else f'["{name}"]'

def xypath(name, xs, ys):
    sx = spline(name + "X", xs); sy = spline(name + "Y", ys)
    tools.append((name, f"\t\t{name} = XYPath {{\n\t\t\tInputs = {{\n"
                        f"\t\t\t\tX = Input {{ SourceOp = \"{sx}\", Source = \"Value\", }},\n"
                        f"\t\t\t\tY = Input {{ SourceOp = \"{sy}\", Source = \"Value\", }}\n\t\t\t}}\n\t\t}}"))
    return name

COMMON = ('\t\t\t\tGlobalOut = Input { Value = %d, },\n\t\t\t\tWidth = Input { Value = 1920, },\n'
          '\t\t\t\tHeight = Input { Value = 1080, },\n\t\t\t\tUseFrameFormatSettings = Input { Value = 1, },\n'
          '\t\t\t\t["Gamut.SLogVersion"] = Input { Value = FuID { "SLog2" }, },\n') % GLOBAL_END

def textplus(name, text, size, color, outline=None, mask=None, size_spline=None):
    """size_spline: nombre de un BezierSpline que anima Size (zoom vectorial, nitido a cualquier escala)"""
    r, g, b = color
    extra = ""
    if outline:
        extra = f"\t\t\t\tElementShape1 = Input {{ Value = 1, }},\n\t\t\t\tThickness1 = Input {{ Value = {outline}, }},\n"
    if mask:
        extra += f"\t\t\t\tEffectMask = Input {{ SourceOp = \"{mask}\", Source = \"Mask\", }},\n"
    text = text.replace('"', '\\"')
    tools.append((name, "\t\t%s = TextPlus {\n\t\t\tInputs = {\n%s"
        "\t\t\t\tWrap = Input { Value = 1, },\n\t\t\t\tLayoutRotation = Input { Value = 1, },\n"
        "\t\t\t\tTransformRotation = Input { Value = 1, },\n%s"
        "\t\t\t\tRed1 = Input { Value = %.4f, },\n\t\t\t\tGreen1 = Input { Value = %.4f, },\n\t\t\t\tBlue1 = Input { Value = %.4f, },\n"
        "\t\t\t\tSoftness1 = Input { Value = 1, },\n\t\t\t\tStyledText = Input { Value = \"%s\", },\n"
        "\t\t\t\tFont = Input { Value = \"%s\", },\n\t\t\t\tStyle = Input { Value = \"%s\", },\n"
        "\t\t\t\tSize = Input { %s, },\n\t\t\t\tVerticalJustificationNew = Input { Value = 3, },\n"
        "\t\t\t\tHorizontalJustificationNew = Input { Value = 3, }\n\t\t\t},\n\t\t}"
        % (lua_key(name), COMMON, extra, r, g, b, text, FONT_NAME, FONT_STYLE,
           (f'SourceOp = "{size_spline}", Source = "Value"' if size_spline else "Value = %.6f" % size))))
    return name

def transform(name, src, center=None, center_path=None, size=None, size_keys=None, aspect=1.0, angle=0.0):
    lines = []
    if center_path:
        lines.append(f"\t\t\t\tCenter = Input {{ SourceOp = \"{center_path}\", Source = \"Value\", }},")
    elif center:
        lines.append(f"\t\t\t\tCenter = Input {{ Value = {{ {center[0]:.6f}, {center[1]:.6f} }}, }},")
    # Fusion: Aspect>1 estira en Y. Para estirar X por 'aspect' manteniendo Y:
    # Size_total = Size*aspect y Aspect = 1/aspect (medido en v7: ratio sin cambio, Y x aspect)
    if size_keys:
        ss = spline(name + "_Size", {f: v * aspect for f, v in size_keys.items()})
        lines.append(f"\t\t\t\tSize = Input {{ SourceOp = \"{ss}\", Source = \"Value\", }},")
    else:
        s = 1.0 if size is None else size
        if s * aspect != 1.0:
            lines.append(f"\t\t\t\tSize = Input {{ Value = {s * aspect:.6f}, }},")
    if aspect != 1.0:
        lines.append(f"\t\t\t\tAspect = Input {{ Value = {1.0 / aspect:.6f}, }},")
    if angle:
        lines.append(f"\t\t\t\tAngle = Input {{ Value = {angle:.4f}, }},")
    lines.append(f"\t\t\t\tInput = Input {{ SourceOp = \"{src}\", Source = \"Output\", }}")
    tools.append((name, f"\t\t{lua_key(name)} = Transform {{\n\t\t\tInputs = {{\n" + "\n".join(lines) + "\n\t\t\t},\n\t\t}"))
    return name

def erode_dilate(name, src, amount):
    tools.append((name, f"\t\t{lua_key(name)} = ErodeDilate {{\n\t\t\tInputs = {{\n\t\t\t\tAmount = Input {{ Value = {amount:.6f}, }},\n"
        f"\t\t\t\tInput = Input {{ SourceOp = \"{src}\", Source = \"Output\", }}\n\t\t\t}},\n\t\t}}"))
    return name

def merge(name, bg, fg, blend_spline=None, blend=None, mask=None, apply_mode=None, operator=None):
    lines = []
    if operator:
        lines.append(f"\t\t\t\tOperator = Input {{ Value = FuID {{ \"{operator}\" }}, }},")
    if blend_spline:
        lines.append(f"\t\t\t\tBlend = Input {{ SourceOp = \"{blend_spline}\", Source = \"Value\", }},")
    elif blend is not None:
        lines.append(f"\t\t\t\tBlend = Input {{ Value = {blend:.4f}, }},")
    if mask:
        lines.append("\t\t\t\tMaskChannel = Input { Value = 0, },")
    if bg:
        lines.append(f"\t\t\t\tBackground = Input {{ SourceOp = \"{bg}\", Source = \"Output\", }},")
    lines.append(f"\t\t\t\tForeground = Input {{ SourceOp = \"{fg}\", Source = \"Output\", }},")
    if apply_mode:
        lines.append(f"\t\t\t\tApplyMode = Input {{ Value = FuID {{ \"{apply_mode}\" }}, }},")
    lines.append("\t\t\t\tPerformDepthMerge = Input { Value = 0, }" + (",\n\t\t\t\tEffectMask = Input { SourceOp = \"%s\", Source = \"Output\", }" % mask if mask else ""))
    tools.append((name, f"\t\t{lua_key(name)} = Merge {{\n\t\t\tInputs = {{\n" + "\n".join(lines) + "\n\t\t\t},\n\t\t}"))
    return name

def background(name, color, mask=None, alpha=1.0, mask_source="Mask"):
    r, g, b = color
    cols = "".join(f"\t\t\t\t{c}{ch} = Input {{ Value = {v:.4f}, }},\n" for c in ("TopLeft", "TopRight", "BottomLeft", "BottomRight") for ch, v in (("Red", r), ("Green", g), ("Blue", b), ("Alpha", alpha)))
    m = f"\t\t\t\tMaskChannel = Input {{ Value = 0, }},\n\t\t\t\tEffectMask = Input {{ SourceOp = \"{mask}\", Source = \"{mask_source}\", }},\n" if mask else ""
    tools.append((name, f"\t\t{lua_key(name)} = Background {{\n\t\t\tInputs = {{\n{COMMON}{cols}{m}\t\t\t\tDepth = Input {{ Value = 1, }}\n\t\t\t}},\n\t\t}}"))
    return name

def rect_mask(name, cx, cy, w, h, angle):
    tools.append((name, f"\t\t{lua_key(name)} = RectangleMask {{\n\t\t\tInputs = {{\n{COMMON}"
        f"\t\t\t\tCenter = Input {{ Value = {{ {cx:.6f}, {cy:.6f} }}, }},\n\t\t\t\tWidth = Input {{ Value = {w:.6f}, }},\n"
        f"\t\t\t\tHeight = Input {{ Value = {h:.6f}, }},\n\t\t\t\tAngle = Input {{ Value = {angle:.4f}, }}\n\t\t\t}},\n\t\t}}"))
    return name

def rect_mask_anim(name, cx_keys, w_keys, cy=0.5, h=1.0):
    sx = spline(name + "CX", cx_keys); sw = spline(name + "W", w_keys)
    tools.append((name, f"\t\t{lua_key(name)} = RectangleMask {{\n\t\t\tInputs = {{\n{COMMON}"
        f"\t\t\t\tCenter = Input {{ SourceOp = \"{name}XY\", Source = \"Value\", }},\n"
        f"\t\t\t\tWidth = Input {{ SourceOp = \"{sw}\", Source = \"Value\", }},\n"
        f"\t\t\t\tHeight = Input {{ Value = {h:.6f}, }}\n\t\t\t}},\n\t\t}}"))
    # XYPath con X animada y Y fija
    sy = spline(name + "CY", {f: cy for f in cx_keys})
    tools.append((name + "XY", f"\t\t{name}XY = XYPath {{\n\t\t\tInputs = {{\n"
                  f"\t\t\t\tX = Input {{ SourceOp = \"{sx}\", Source = \"Value\", }},\n"
                  f"\t\t\t\tY = Input {{ SourceOp = \"{sy}\", Source = \"Value\", }}\n\t\t\t}}\n\t\t}}"))
    return name

def loader(name, first_frame_win):
    tools.append((name, "\t\t%s = Loader {\n\t\t\tClips = {\n\t\t\t\tClip {\n\t\t\t\t\tID = \"Clip1\",\n"
        "\t\t\t\t\tFilename = \"%s\",\n\t\t\t\t\tFormatID = \"PNGFormat\",\n\t\t\t\t\tLength = 90,\n"
        "\t\t\t\t\tLengthSetManually = true,\n\t\t\t\t\tTrimIn = 0,\n\t\t\t\t\tTrimOut = 89,\n\t\t\t\t\tExtendFirst = 0,\n"
        "\t\t\t\t\tExtendLast = 0,\n\t\t\t\t\tLoop = 0,\n\t\t\t\t\tAspectMode = 0,\n\t\t\t\t\tDepth = 0,\n\t\t\t\t\tTimeCode = 0,\n"
        "\t\t\t\t\tGlobalStart = 0,\n\t\t\t\t\tGlobalEnd = 89\n\t\t\t\t}\n\t\t\t},\n\t\t\tInputs = {\n"
        "\t\t\t\t[\"Gamut.SLogVersion\"] = Input { Value = FuID { \"SLog2\" }, },\n"
        "\t\t\t\t[\"Clip1.PNGFormat.PostMultiply\"] = Input { Value = 1, }\n\t\t\t},\n\t\t}"
        % (lua_key(name), first_frame_win.replace("\\", "\\\\"))))
    return name

def loader_still(name, path_win):
    """imagen fija (sprite) sostenida durante todo el rango"""
    tools.append((name, "\t\t%s = Loader {\n\t\t\tClips = {\n\t\t\t\tClip {\n\t\t\t\t\tID = \"Clip1\",\n"
        "\t\t\t\t\tFilename = \"%s\",\n\t\t\t\t\tFormatID = \"PNGFormat\",\n\t\t\t\t\tLength = 1,\n"
        "\t\t\t\t\tLengthSetManually = true,\n\t\t\t\t\tTrimIn = 0,\n\t\t\t\t\tTrimOut = 0,\n\t\t\t\t\tExtendFirst = 0,\n"
        "\t\t\t\t\tExtendLast = %d,\n\t\t\t\t\tLoop = 0,\n\t\t\t\t\tAspectMode = 0,\n\t\t\t\t\tDepth = 0,\n\t\t\t\t\tTimeCode = 0,\n"
        "\t\t\t\t\tGlobalStart = 0,\n\t\t\t\t\tGlobalEnd = %d\n\t\t\t\t}\n\t\t\t},\n\t\t\tInputs = {\n"
        "\t\t\t\tHoldLastFrame = Input { Value = %d, },\n"
        "\t\t\t\t[\"Gamut.SLogVersion\"] = Input { Value = FuID { \"SLog2\" }, },\n"
        "\t\t\t\t[\"Clip1.PNGFormat.PostMultiply\"] = Input { Value = 1, }\n\t\t\t},\n\t\t}"
        % (lua_key(name), path_win.replace("\\", "\\\\"), GLOBAL_END, GLOBAL_END, GLOBAL_END)))
    return name

def blur(name, src, px):
    tools.append((name, f"\t\t{lua_key(name)} = Blur {{\n\t\t\tInputs = {{\n\t\t\t\tXBlurSize = Input {{ Value = {px}, }},\n"
        f"\t\t\t\tInput = Input {{ SourceOp = \"{src}\", Source = \"Output\", }}\n\t\t\t}},\n\t\t}}"))
    return name

def media_out(src):
    tools.append(("MediaOut1", "\t\tMediaOut1 = Saver {\n\t\t\tInputs = {\n\t\t\t\tIndex = Input { Value = \"0\", },\n"
        f"\t\t\t\tInput = Input {{ SourceOp = \"{src}\", Source = \"Output\", }}\n\t\t\t}},\n"
        "\t\t\tViewInfo = OperatorInfo { Pos = { 440, 49.5 } },\n\t\t}"))

# ---------------------------------------------------------------- tracks
def vis_spline(name, frames_on):
    keys = {f: (1 if f in frames_on else 0) for f in range(0, LAST + 1)}
    return spline(name, keys)

def dense(samples, default=None, hold_before=False):
    """samples: dict frame->value -> todos los frames 0..LAST, interpolacion lineal
    entre muestras, hold antes de la primera y despues de la ultima"""
    ks = sorted(samples)
    out = {}
    for f in range(0, LAST + 1):
        if f <= ks[0]:
            out[f] = samples[ks[0]]
        elif f >= ks[-1]:
            out[f] = samples[ks[-1]]
        elif f in samples:
            out[f] = samples[f]
        else:
            a = max(k for k in ks if k < f); b = min(k for k in ks if k > f)
            t = (f - a) / (b - a)
            out[f] = samples[a] + (samples[b] - samples[a]) * t
    return out

# ---------------------------------------------------------------- build
def build(spec):
    ev = spec["events"]
    pal = spec["palette"]
    OFFWHITE, GREEN_T, GREEN_BG, DARK = hexrgb(pal["text_off_white"]), hexrgb(pal["text_green"]), hexrgb(pal["background_green"]), hexrgb(pal["text_dark"])

    def samples(pred, field):
        out = {}
        for e in ev:
            for el in e["elements"]:
                if pred(el):
                    for k in el.get("keyframes", []):
                        out[k["frame"]] = field(k)
        return out

    # ---------- GAME (palabra) ----------
    is_game = lambda el: el.get("text") == "GAME"
    g_w = samples(is_game, lambda k: k["size_pct"]); g_h = samples(is_game, lambda k: k["height_pct"])
    g_cx = samples(is_game, lambda k: k["position"]["x_pct"]); g_cy = samples(is_game, lambda k: k["position"]["y_pct"])
    g_w, g_h, g_cx, g_cy = dense(g_w), dense(g_h), dense(g_cx), dense(g_cy)
    SETTLE = 15
    w_ref, h_ref = g_w[SETTLE], g_h[SETTLE]
    # Fusion dibuja "GAME" ~6 % mas alto que la caja de tinta de fonttools (overshoot de G/A):
    # medido en v7 (10.83 % vs 10.19-10.28 % objetivo) -> factor de calibracion vertical
    Y_CAL_GAME = 0.95
    size_game = size_for_height("GAME", h_ref) * Y_CAL_GAME
    aspect = w_ref / nat_width_pct("GAME", size_game)      # extension horizontal de la plantilla (se conserva)
    word1 = PARAMS.get("word1", "GAME")
    if word1 != "GAME":
        size_game = size_for_height(word1, h_ref) * Y_CAL_GAME   # misma altura de caja; el ancho sigue a la palabra
    print(f"{word1}: Size={size_game:.5f} aspect={aspect:.4f} (ancho nat {nat_width_pct(word1, size_game):.2f}% -> {w_ref:.2f}%, alto {h_ref:.2f}%)")

    # grupo (f38..52) a partir de la palabra GAME; estado base = f37
    GROUP0 = 38
    base_cx, base_cy, base_w = g_cx[GROUP0 - 1], g_cy[GROUP0 - 1], g_w[GROUP0 - 1]
    grp_s, grp_cx, grp_cy = {}, {}, {}
    for f in range(0, LAST + 1):
        if f < GROUP0:
            grp_s[f], grp_cx[f], grp_cy[f] = 1.0, 0.5, 0.5
        else:
            ff = min(f, max(g_w)); s = g_w[ff] / base_w
            # c = p' - (p-0.5)*s  (p = posicion base de GAME)
            grp_s[f] = s
            grp_cx[f] = X(g_cx[ff]) - (X(base_cx) - 0.5) * s
            grp_cy[f] = Y(g_cy[ff]) - (Y(base_cy) - 0.5) * s

    # capa GAME: escala relativa (zoom) y posicion, congelada desde f37
    game_s = {f: (g_w[min(f, GROUP0 - 1)] / w_ref) for f in range(0, LAST + 1)}
    dcx = ink_center_offset_pct(word1, size_game, aspect)
    game_cx = {f: X(g_cx[min(f, GROUP0 - 1)] - dcx * game_s[f]) for f in range(0, LAST + 1)}
    game_cy = {f: Y(g_cy[min(f, GROUP0 - 1)]) + INK_DY * game_s[f] for f in range(0, LAST + 1)}

    # contorno (visible hasta que todas las letras se rellenan)
    fills_ref = {}
    for e in ev:
        for el in e["elements"]:
            if is_game(el):
                for i, ch in enumerate("GAME"):
                    if el["style"]["fill_opacity_by_character"][i] == 1 and i not in fills_ref:
                        fills_ref[i] = e["frame_start"]
    ref_frames = sorted(fills_ref.values())                       # referencia: [18, 23, 28, 33]
    n1 = len(word1)
    fill_frames = [int(round(ref_frames[0] + (ref_frames[-1] - ref_frames[0]) * i / max(1, n1 - 1))) for i in range(n1)]
    print(f"{word1} rellenos:", dict(zip(word1, fill_frames)))

    stage_layers = []   # (src tool name, visibilidad) -> todos en coordenadas pre-grupo
    # relleno: la MISMA palabra solida (registro exacto con el contorno) revelada letra a letra
    # por un rectangulo que crece de izquierda a derecha, en el espacio del Text+ (sin aspect)
    pos, total = layout(word1)
    inkl = [pen + glyph_box(ch)[0] for ch, (pen, adv, lsb) in zip(word1, pos)]
    inkr = [pen + glyph_box(ch)[2] for ch, (pen, adv, lsb) in zip(word1, pos)]
    margin = 0.03 * total
    bounds = [inkl[0] - margin] + [(inkr[i] + inkl[i + 1]) / 2 for i in range(n1 - 1)] + [inkr[n1 - 1] + margin]
    kpx = size_game * PX_PER_UNIT_PER_SIZE / W
    def xn(u):
        return 0.5 + (u - total / 2) * kpx
    cxk, wk = {}, {}
    for f in range(0, LAST + 1):
        k = sum(1 for ff in fill_frames if f >= ff)
        if k == 0:
            cxk[f], wk[f] = xn(bounds[0]), 0.0
        else:
            cxk[f] = xn((bounds[0] + bounds[k]) / 2); wk[f] = (bounds[k] - bounds[0]) * kpx
    m_fill = rect_mask_anim("GameFillMask", cxk, wk)
    t_solid = textplus("GAME_Solid", word1, size_game, OFFWHITE, mask=m_fill)
    # contorno = anillo (dilatar - erosionar) del glifo solido YA transformado: contorno limpio
    # aunque la fuente tenga contornos superpuestos (Montserrat Black) y grosor constante en
    # pantalla durante el zoom, como en la referencia (~2 px)
    t_osrc = textplus("GAME_OutlineSrc", word1, size_game, OFFWHITE)
    xp = xypath("P_GAME_Outline", game_cx, game_cy)
    xf_osrc = transform("Xf_GAME_OutlineSrc", t_osrc, center_path=xp, size_keys=game_s, aspect=aspect)
    ring_px = OUTLINE_PX / 2.0 / W
    ed_d = erode_dilate("GAME_Dilate", xf_osrc, +ring_px)
    ed_e = erode_dilate("GAME_Erode", xf_osrc, -ring_px)
    # FuID del operador de Merge: "Held Out" (con espacio); "HeldOut" se acepta pero cae en Over
    ring = merge("GAME_Outline", ed_e, ed_d, operator="Held Out")
    stage_layers.append((ring, vis_spline("V_GAME_Outline", set(range(0, LAST + 1)))))
    xp2 = xypath("P_GAME_Solid", game_cx, game_cy)
    xf_sol = transform("Xf_GAME_Solid", t_solid, center_path=xp2, size_keys=game_s, aspect=aspect)
    stage_layers.append((xf_sol, vis_spline("V_GAME_Solid", set(range(min(fill_frames), LAST + 1)))))

    # ---------- lineas diagonales (coordenadas pre-grupo: f45 -> invertir grupo) ----------
    for e in ev:
        for fx in e.get("effects", []):
            if fx["type"] == "diagonal_scratch_overlay":
                vis_rng = fx["visible_range"]; break
    def inv_group(f, x_pct, y_pct):
        s = grp_s[f]; return (X(x_pct) - grp_cx[f]) / s + 0.5, (Y(y_pct) - grp_cy[f]) / s + 0.5
    # medidas sobre el fotograma F15 de la referencia (grupo = identidad): dos trazos que nacen en la G
    strokes = [((37.8, 53.7), (63.5, 48.1), 2.6), ((42.7, 52.8), (60.4, 47.9), 2.0)]
    # los trazos son estaticos en pantalla durante el zoom (en la referencia no escalan con GAME)
    # y luego siguen al grupo GAME+TIME (estan dentro del grupo, coordenadas pre-grupo = F15)
    for i, (a, b, th) in enumerate(strokes):
        ax, ay = inv_group(15, *a); bx, by = inv_group(15, *b)
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        dx, dy = (bx - ax) * W, (by - ay) * H
        length = math.hypot(dx, dy) / W
        ang = math.degrees(math.atan2(dy, dx))
        m = rect_mask(f"LineMask{i+1}", cx, cy, length, th / H, ang)
        bgl = background(f"Line{i+1}", OFFWHITE, mask=m)
        vis = vis_spline(f"V_Line{i+1}", set(range(vis_rng[0], vis_rng[1] + 1)))
        stage_layers.append((bgl, vis))

    # ---------- TIME por caracter ----------
    word2 = PARAMS.get("word2", "TIME")
    size_time = size_for_height("TIME", 12.04)
    asp_time = 27.812 / nat_width_pct("TIME", size_time)
    print(f"{word2}: Size={size_time:.5f} aspect={asp_time:.4f}")
    y_set = samples(lambda el: el.get("id") == "time_glyph_1", lambda k: k["position"]["y_pct"])
    y_set = y_set[max(y_set)]
    if word2 != "TIME":
        # modelo generico ajustado a la referencia: entrada por letra (caida + fade en 4 frames),
        # frames de entrada repartidos como T/I/M/E (29..36) y deriva vertical comun con GAME
        ENTRY = [29, 31, 34, 36]; DY = [8.5, 3.4, 0.5, 0.0]; OP = [0.41, 0.8, 1.0, 1.0]
        n2 = len(word2)
        entries = [int(round(ENTRY[0] + (ENTRY[-1] - ENTRY[0]) * i / max(1, n2 - 1))) for i in range(n2)]
        offs = char_center_offsets_pct(word2, size_time, asp_time)
        dcx2 = ink_center_offset_pct(word2, size_time, asp_time)
        for i, ch in enumerate(word2):
            if ch == " ":
                continue
            e0 = entries[i]; cxd, cyd, opd = {}, {}, {}
            for f in range(0, LAST + 1):
                k = f - e0
                drift = g_cy[min(max(f, ENTRY[0]), GROUP0 - 1)] - g_cy[GROUP0 - 1]
                cxd[f] = X(49.95 - dcx2 + offs[i])
                cyd[f] = Y(y_set + drift + (DY[min(k, 3)] if k >= 0 else DY[0])) + INK_DY
                opd[f] = OP[min(k, 3)] if k >= 0 else 0.0
            t = textplus(f"TIME_{i}", ch, size_time, GREEN_T)
            xf = transform(f"Xf_time_{i}", t, center_path=xypath(f"P_time_{i}", cxd, cyd), aspect=asp_time)
            stage_layers.append((xf, spline(f"V_time_{i}", opd)))
    time_ids = ["time_glyph_1", "time_glyph_2", "time_glyph_3", "time_glyph_4"] if word2 == "TIME" else []
    for gid in time_ids:
        pred = lambda el, gid=gid: el.get("id") == gid
        xs = samples(pred, lambda k: k["position"]["x_pct"]); ys = samples(pred, lambda k: k["position"]["y_pct"])
        op = samples(pred, lambda k: k["opacity"]); hs = samples(pred, lambda k: k["height_pct"]); ws = samples(pred, lambda k: k["size_pct"])
        ch = [el["text"] for e in ev for el in e["elements"] if el.get("id") == gid][0]
        first = min(xs)
        # desde el frame en que el spec pasa a la palabra completa (GROUP0) el glifo asienta:
        # misma Y que el glifo T ya asentado y opacidad 1
        xs = dict(xs); ys = dict(ys); op = dict(op)
        xs[GROUP0] = xs[max(xs)]; ys[GROUP0] = y_set; op[GROUP0] = 1.0
        cxd = dense({f: X(v) for f, v in xs.items()}); cyd = dense({f: Y(v) + INK_DY for f, v in ys.items()})
        opd = dense(op); opd = {f: (opd[f] if f >= first else 0) for f in opd}
        t = textplus(f"TIME_{ch}_{gid[-1]}", ch, size_time, GREEN_T)
        xp = xypath(f"P_{gid}", cxd, cyd)
        xf = transform(f"Xf_{gid}", t, center_path=xp, aspect=asp_time)
        stage_layers.append((xf, spline(f"V_{gid}", opd)))

    # ---------- acentos ----------
    acc = {}
    for e in ev:
        for a in e.get("accents", []):
            d = acc.setdefault(a["id"], {"pos": a["position"], "color": a["color"], "rot": a.get("rotation_deg_clockwise_approx", 0), "size": {}, "vis": set()})
            for r in a["visible_ranges"]:
                d["vis"].update(range(r[0], r[1] + 1))
            for sk in a["size_keyframes"]:
                d["size"][sk["frame"]] = sk["size_pct"]
    card_layers = []
    post_group_layers = []   # acentos del escenario: NO forman parte del grupo GAME+TIME
    # cruces: sprites extraidos del MP4 de referencia (mascara de luminancia, recoloreable).
    # (archivo, ancho natural % del frame a 1080p, rotacion ya contenida en el sprite)
    SPRITES = {"green": ("accent_green.png", 4.167, -2.0), "white": ("accent_white.png", 5.156, 18.0)}
    for aid, d in acc.items():
        kind = "green" if d["color"].upper() == pal["text_green"].upper() else "white"   # el negro usa la forma blanca
        fname, natw, baked = SPRITES[kind]
        sz = dense({f: v / natw for f, v in d["size"].items()})
        angle = -(d["rot"] - baked)      # Fusion: angulo positivo = antihorario
        on_black = {f for f in d["vis"] if f <= 52}; on_green = {f for f in d["vis"] if f >= 53}
        pos = (X(d["pos"]["x_pct"]), Y(d["pos"]["y_pct"]))
        col = hexrgb(d["color"])
        for suffix, frames_on, target in (("s", on_black, post_group_layers), ("c", on_green, card_layers)):
            if not frames_on:
                continue
            ld = loader_still(f"SPR_{aid}_{suffix}", ASSETS_WIN + "\\accents\\" + fname)
            xf = transform(f"Xf_{aid}_{suffix}", ld, center=pos, size_keys=sz, angle=angle)
            bgc = background(f"ACC_{aid}_{suffix}", col, mask=xf, mask_source="Output")
            target.append((bgc, vis_spline(f"V_{aid}_{suffix}", frames_on)))

    # ---------- componer escenario (sobre transparente) -> grupo -> negro ----------
    def chain(prefix, layers, start=None):
        cur = start
        for i, (src, vis) in enumerate(layers):
            if cur is None:
                # primera capa: merge sobre fondo transparente
                tb = background(f"{prefix}_Clear", (0, 0, 0), alpha=0.0)
                cur = tb
            cur = merge(f"{prefix}_M{i+1}", cur, src, blend_spline=vis)
        return cur
    stage_top = chain("STG", stage_layers)
    grp = transform("Xf_Group", stage_top, center_path=xypath("P_Group", grp_cx, grp_cy), size_keys=grp_s)
    bg_black = background("BG_Black", hexrgb(pal["background_black"]))
    stage_out = merge("Mrg_Stage", bg_black, grp)
    for i, (src, vis) in enumerate(post_group_layers):
        stage_out = merge(f"Mrg_StageAcc{i+1}", stage_out, src, blend_spline=vis)

    # ---------- NO EXCUSES por caracter + palabra ----------
    phrase = PARAMS.get("phrase", "NO EXCUSES")
    size_ne = size_for_height("NO EXCUSES", 10.0)
    asp_ne = 58.594 / nat_width_pct("NO EXCUSES", size_ne)
    print(f"{phrase}: Size={size_ne:.5f} aspect={asp_ne:.4f}")
    ne_layers = []
    if phrase != "NO EXCUSES":
        # modelo generico ajustado a la referencia: la frase completa se desplaza desde la derecha
        # hacia su posicion centrada (curva medida f58..68) mientras cada letra entra cayendo + fade
        XOFF = {58: 41.9, 59: 33.4, 60: 25.0, 61: 18.3, 62: 13.1, 63: 9.1, 64: 6.1, 65: 3.8, 66: 2.0, 67: 0.8}
        DYF = [-8.7, -6.9, -5.2, -3.5, -1.8, 0.0]; OPF = [0.17, 0.33, 0.5, 0.66, 0.83, 1.0]
        offs = char_center_offsets_pct(phrase, size_ne, asp_ne)
        dne2 = ink_center_offset_pct(phrase, size_ne, asp_ne)
        letters = [i for i, ch in enumerate(phrase) if ch != " "]
        entries = [int(round(58 + 10 * j / max(1, len(letters) - 1))) for j in range(len(letters))]
        for j, i in enumerate(letters):
            e0 = entries[j]; ch = phrase[i]; cxd, cyd, opd = {}, {}, {}
            for f in range(0, LAST + 1):
                k = f - e0
                cxd[f] = X(50.0 - dne2 + offs[i] + XOFF.get(f, 0.0))
                cyd[f] = Y(50.0 + (DYF[min(k, 5)] if k >= 0 else DYF[0])) + INK_DY
                opd[f] = OPF[min(k, 5)] if (k >= 0 and f <= 68) else 0.0
            t = textplus(f"NE_{j}", ch, size_ne, DARK)
            xf = transform(f"Xf_ne_{j}", t, center_path=xypath(f"P_ne_{j}", cxd, cyd), aspect=asp_ne)
            ne_layers.append((xf, spline(f"V_ne_{j}", opd)))
    ne_ids = [f"no_excuses_glyph_{i}" for i in range(1, 10)] if phrase == "NO EXCUSES" else []
    for gid in ne_ids:
        pred = lambda el, gid=gid: el.get("id") == gid
        xs = samples(pred, lambda k: k["position"]["x_pct"]); ys = samples(pred, lambda k: k["position"]["y_pct"]); op = samples(pred, lambda k: k["opacity"])
        if not xs:
            continue
        ch = [el["text"] for e in ev for el in e["elements"] if el.get("id") == gid][0]
        first, last = min(xs), max(xs)
        cxd = dense({f: X(v) for f, v in xs.items()}); cyd = dense({f: Y(v) + INK_DY for f, v in ys.items()})
        opd = dense(op); opd = {f: (opd[f] if first <= f <= 68 else 0) for f in opd}
        t = textplus(f"NE_{ch}_{gid.split('_')[-1]}", ch, size_ne, DARK)
        xf = transform(f"Xf_{gid}", t, center_path=xypath(f"P_{gid}", cxd, cyd), aspect=asp_ne)
        ne_layers.append((xf, spline(f"V_{gid}", opd)))
    is_ne = lambda el: el.get("text") == "NO EXCUSES"
    ne_w = samples(is_ne, lambda k: k["size_pct"]); ne_cx = samples(is_ne, lambda k: k["position"]["x_pct"]); ne_cy = samples(is_ne, lambda k: k["position"]["y_pct"])
    w69 = ne_w[69]
    dne = ink_center_offset_pct(phrase, size_ne, asp_ne)
    sc = dense({f: v / w69 for f, v in ne_w.items()})
    cx = dense({f: X(v - dne * ne_w[f] / w69) for f, v in ne_cx.items()}); cy = dense({f: Y(v) + INK_DY for f, v in ne_cy.items()})
    t = textplus("NE_Word", phrase, size_ne, DARK)
    xf = transform("Xf_NE_Word", t, center_path=xypath("P_NE_Word", cx, cy), size_keys=sc, aspect=asp_ne)
    ne_layers.append((xf, vis_spline("V_NE_Word", set(range(69, max(ne_w) + 1)))))

    # ---------- ALL (f89) ----------
    next_word = PARAMS.get("next_word", "ALL")
    size_all = size_for_height("L", 24.63)
    asp_all = 11.56 / nat_width_pct("L", size_all)
    offs_all = char_center_offsets_pct(next_word, size_all, asp_all)
    shift = 9.69 - offs_all[1] if len(next_word) > 1 else 9.69     # 2a letra en 9.69 % como en la referencia
    ops = [1.0, 1.0, 0.23]
    for i, ch in enumerate(next_word[:3]):
        t = textplus(f"NEXT_{i}", ch, size_all, OFFWHITE)
        xf = transform(f"Xf_NEXT_{i}", t, center=(X(shift + offs_all[i]), Y(50.0) + INK_DY), aspect=asp_all)
        ne_layers.append((xf, spline(f"V_NEXT_{i}", {f: (ops[i] if f >= 89 else 0) for f in range(0, LAST + 1)})))

    card_top = chain("CRD", ne_layers + card_layers)
    bg_green = background("BG_Green", GREEN_BG)
    card_out = merge("Mrg_Card", bg_green, card_top)

    # ---------- wipe ----------
    wipe_dir = f"{ASSETS_WSL}/wipe_sequence_v7"
    os.makedirs(wipe_dir, exist_ok=True)
    steps = spec["wipe_steps"]
    for f in range(0, LAST + 1):
        img = Image.new("L", (W, H), 0)
        for st in steps:
            if st["frame_start"] <= f <= st["frame_end"]:
                if st["revealed_pct"] >= 100:
                    img = Image.new("L", (W, H), 255)
                else:
                    pts = [(p["x_pct"] / 100 * W, p["y_pct"] / 100 * H) for p in st["left_edge"]] + \
                          [(p["x_pct"] / 100 * W, p["y_pct"] / 100 * H) for p in reversed(st["right_edge"])]
                    # la linea central inicial (<1 % revelado) es tenue en la referencia
                    ImageDraw.Draw(img).polygon(pts, fill=255 if st["revealed_pct"] >= 1 else 90)
        img.save(f"{wipe_dir}/wipe.{f:04d}.png")
    ld = loader("WipeMask", ASSETS_WIN + "\\wipe_sequence_v7\\wipe.0000.png")
    bl = blur("Blur_WipeMask", ld, 1.0)
    final = merge("Mrg_Final", stage_out, card_out, mask=bl)

    # ---------- textura: grano fino + particulas + rayaduras (bloques de 3 frames) ----------
    import numpy as np
    tex_dir = f"{ASSETS_WSL}/texture_sequence_v7"
    os.makedirs(tex_dir, exist_ok=True)
    for f in range(0, LAST + 1):
        rng = np.random.default_rng(1000 + f // 3)
        tex = 128 + rng.normal(0, 9, size=(H, W))
        n_spk = 70
        xs = rng.integers(0, W, n_spk); ys = rng.integers(0, H, n_spk)
        for x, y in zip(xs, ys):
            r = int(rng.integers(1, 3)); v = rng.uniform(190, 255)
            tex[max(0, y - r):y + r, max(0, x - r):x + r] = v
        xs = rng.integers(0, W, 30); ys = rng.integers(0, H, 30)
        for x, y in zip(xs, ys):
            tex[y:y + 2, x:x + 2] = rng.uniform(30, 70)
        for _ in range(3):
            x0, y0 = int(rng.integers(0, W)), int(rng.integers(0, H))
            L = int(rng.integers(30, 150))
            if rng.random() < 0.5:
                tex[y0:min(H, y0 + L), x0:x0 + 1] = 200
            else:
                tex[y0:y0 + 1, x0:min(W, x0 + L)] = 200
        Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8), "L").save(f"{tex_dir}/tex.{f:04d}.png")
    tl = loader("Texture", ASSETS_WIN + "\\texture_sequence_v7\\tex.0000.png")
    textured = merge("Mrg_Texture", final, tl, blend=0.55, apply_mode="Overlay")
    media_out(textured)

def write_comp(path):
    body = ",\n".join(lua for _, lua in tools)
    comp = ("Composition {\n\tCurrentTime = 0,\n\tRenderRange = { 0, %d },\n\tGlobalRange = { 0, %d },\n\tCurrentID = %d,\n"
            "\tHiQ = true,\n\tPlaybackUpdateMode = 0,\n\tStereoMode = false,\n\tVersion = \"DaVinci Resolve Studio 20.2.2.0010\",\n"
            "\tSavedOutputs = 0,\n\tHeldTools = 0,\n\tDisabledTools = 0,\n\tLockedTools = 0,\n\tAudioOffset = 0,\n\tResumable = true,\n"
            "\tOutputClips = {\n\t},\n\tCustomData = {\n\t\tTEMPLATE_ID = \"Text+\"\n\t},\n\tTools = {\n%s\n\t},\n\tFrames = {\n\t},\n"
            "\tPrefs = {\n\t\tComp = {\n\t\t\tFrameFormat = {\n\t\t\t\tGuideRatio = 1.77777777777778,\n\t\t\t\tDepthFull = 3,\n"
            "\t\t\t\tDepthPreview = 3,\n\t\t\t\tDepthInteractive = 3,\n\t\t\t},\n\t\t\tUnsorted = {\n\t\t\t\tGlobalEnd = %d\n\t\t\t},\n\t\t}\n\t},\n}\n"
            % (GLOBAL_END, GLOBAL_END, len(tools) + 1, body, GLOBAL_END))
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(comp)
    print(f"comp escrito: {path}  ({len(tools)} tools)")

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    if len(sys.argv) > 3:
        PARAMS = json.load(open(sys.argv[3], encoding="utf-8"))
        if "palette" in PARAMS:
            # los acentos del spec llevan el color literal: remapear el color original -> el nuevo
            remap = {spec["palette"][k].upper(): v for k, v in PARAMS["palette"].items() if k in spec["palette"]}
            for e in spec["events"]:
                for a in e.get("accents", []):
                    a["color"] = remap.get(a["color"].upper(), a["color"])
            spec["palette"].update(PARAMS["palette"])
        if "font" in PARAMS:
            f = PARAMS["font"]; set_font(f["path"], f["name"], f["style"])
    build(spec)
    write_comp(sys.argv[2])
