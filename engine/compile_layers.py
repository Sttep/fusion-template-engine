"""
Motor de recreacion de plantillas - compilador generico por capas (spec schema 2.0)
spec -> .comp de Fusion, reutilizando las primitivas de compile_comp.py (Text+, Transform,
XYPath, BezierSpline, Merge, sprites). No contiene nada especifico de una plantilla.

Tipos de capa:
  text    texto por caracter: zoom vectorial (Size animado), posicion y opacidad por frame,
          opacidad por caracter (entrada letra a letra). 'group' agrupa capas en una linea.
  echo    copias de un grupo desplazadas en Y con opacidad por frame.
  accent  sprite recoloreable (mascara de luminancia) con tamano y opacidad por frame.

Uso (WSL):  python compile_layers.py <spec.json> <salida.comp> [params.json]
params.json (variante): {"texts": {"<id capa>": "NUEVO"}, "palette": {...}, "font": {path,name,style}}
"""
import json, sys
import compile_comp as cc

REF_BOX_H = 10.2      # altura de caja (%) con la que se midio cc.INK_DY: la correccion escala con el cuerpo

def kf_dense(keyframes, field, default):
    s = {k["frame"]: k[field] for k in keyframes if field in k}
    return cc.dense(s) if s else {f: default for f in range(0, cc.LAST + 1)}

def build(spec, params):
    cc.LAST = spec["composition"]["frame_end"]
    LAST = cc.LAST
    pal = dict(spec["palette"]); pal.update(params.get("palette", {}))
    col = lambda c: cc.hexrgb(pal.get(c, c))
    cal = spec.get("calibration", {})
    y_cal = cal.get("text_height", 0.95)          # Fusion dibuja las mayusculas ~5 % mas altas que la caja de fonttools
    texts = params.get("texts", {})
    groups, order, extra_layers, echoes = {}, [], [], []

    for L in spec["layers"]:
        if L["type"] == "text":
            ref, text = L["text"], texts.get(L["id"], L["text"])
            box = L["box"]
            size0 = cc.size_for_height(ref, box["height_pct"]) * y_cal * L.get("height_cal", 1.0)
            aspect = box["width_pct"] / cc.nat_width_pct(ref, size0) * L.get("width_cal", 1.0)
            # con otro texto se conserva el cuerpo de la referencia (misma altura de mayuscula en toda la
            # linea); reajustar a la caja de tinta del nuevo texto lo encoge si trae descendentes (Q, J)
            x, y = kf_dense(L["keyframes"], "x_pct", 50.0), kf_dense(L["keyframes"], "y_pct", 50.0)
            s, op = kf_dense(L["keyframes"], "scale", 1.0), kf_dense(L["keyframes"], "opacity", 1.0)
            offs = cc.char_center_offsets_pct(text, size0, aspect)
            dcx = cc.ink_center_offset_pct(text, size0, aspect)
            ink_dy = cc.INK_DY * box["height_pct"] / REF_BOX_H
            animated = max(s.values()) - min(s.values()) > 1e-4
            ref_chars = {c["index"]: c for c in L.get("chars", [])}
            n_ref = len([c for c in ref if c != " "]); letters = [i for i, c in enumerate(text) if c != " "]
            print(f"{L['id']}: '{text}' Size={size0:.5f} aspect={aspect:.4f} ancho {cc.nat_width_pct(text, size0) * aspect:.2f}% (ref {box['width_pct']:.2f}%)")
            for j, i in enumerate(letters):
                # con otro texto, cada letra hereda la curva de la letra de referencia proporcional
                ri = j if text == ref else int(round(j * (n_ref - 1) / max(1, len(letters) - 1)))
                ri = [k for k, c in enumerate(ref) if c != " "][min(ri, n_ref - 1)]
                cop = kf_dense(ref_chars[ri]["keyframes"], "opacity", 1.0) if ri in ref_chars else {f: 1.0 for f in range(0, LAST + 1)}
                name = f"{L['id']}_{j}"
                cx = {f: cc.X(x[f] + (offs[i] - dcx) * s[f]) for f in range(0, LAST + 1)}
                cy = {f: cc.Y(y[f]) + ink_dy * s[f] for f in range(0, LAST + 1)}
                ss = cc.spline(f"S_{name}", {f: size0 * s[f] for f in range(0, LAST + 1)}) if animated else None
                t = cc.textplus(f"T_{name}", text[i], size0, col(L["color"]), size_spline=ss)
                xf = cc.transform(f"Xf_{name}", t, center_path=cc.xypath(f"P_{name}", cx, cy), aspect=aspect)
                vis = cc.spline(f"V_{name}", {f: op[f] * cop[f] for f in range(0, LAST + 1)})
                g = L.get("group", L["id"])
                if g not in groups:
                    groups[g] = []; order.append(g)
                groups[g].append((xf, vis))
        elif L["type"] == "echo":
            echoes.append(L)
        elif L["type"] == "accent":
            natw = L["sprite_width_pct"]
            sz = {f: v / natw for f, v in kf_dense(L["keyframes"], "size_pct", natw).items()}
            op = kf_dense(L["keyframes"], "opacity", 1.0)
            pos = (cc.X(L["position"]["x_pct"]), cc.Y(L["position"]["y_pct"]))
            ld = cc.loader_still(f"SPR_{L['id']}", cc.ASSETS_WIN + "\\" + L["sprite"].replace("/", "\\"))
            xf = cc.transform(f"Xf_{L['id']}", ld, center=pos, size_keys=sz, angle=-L.get("rotation_deg_clockwise", 0))
            bgc = cc.background(f"ACC_{L['id']}", col(L["color"]), mask=xf, mask_source="Output")
            extra_layers.append((bgc, cc.spline(f"V_{L['id']}", op)))
        else:
            raise ValueError(f"tipo de capa no soportado: {L['type']}")

    def chain(prefix, layers):
        cur = cc.background(f"{prefix}_Clear", (0, 0, 0), alpha=0.0)
        for i, (src, vis) in enumerate(layers):
            cur = cc.merge(f"{prefix}_M{i + 1}", cur, src, blend_spline=vis)
        return cur

    out = cc.background("BG", col("background"))
    streams = {g: chain(f"G_{g}", groups[g]) for g in order}
    n = 0
    for E in echoes:                                   # copias por debajo de la linea principal
        for c in E["copies"]:
            n += 1
            xf = cc.transform(f"Xf_echo{n}", streams[E["group"]], center=(0.5, 0.5 - c["dy_pct"] / 100))
            out = cc.merge(f"Mrg_echo{n}", out, xf, blend_spline=cc.spline(f"V_echo{n}", kf_dense(c["keyframes"], "opacity", 0.0)))
    for g in order:
        out = cc.merge(f"Mrg_{g}", out, streams[g])
    for i, (src, vis) in enumerate(extra_layers):
        out = cc.merge(f"Mrg_acc{i + 1}", out, src, blend_spline=vis)
    tex = spec.get("texture")
    if tex:
        tl = cc.loader("Texture", cc.ASSETS_WIN + "\\" + tex["sequence"].replace("/", "\\"))
        out = cc.merge("Mrg_Texture", out, tl, blend=tex.get("blend", 0.55), apply_mode="Overlay")
    cc.media_out(out)

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    assert spec.get("schema_version", "").startswith("2."), "compile_layers.py requiere spec schema 2.x"
    params = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else {}
    if "font" in params:
        f = params["font"]; cc.set_font(f["path"], f["name"], f["style"])
    build(spec, params)
    cc.write_comp(sys.argv[2])
