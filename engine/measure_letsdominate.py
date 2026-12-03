"""
Medicion de la 2a plantilla de referencia: LET'S DOMINATE (fuente f158..f203 del MP4, local f000..f045)
frames 1080p -> spec schema 2.0 (capas genericas) para compile_layers.py.

Uso (WSL):  python measure_letsdominate.py spec  <dir_frames_ref> <salida_spec.json>
            python measure_letsdominate.py audit <dir_frames_ref> <dir_frames_mios> <salida.md>
Los frames se llaman fNNN.png (numeracion local).
"""
import cv2, json, os, sys
import numpy as np

W, H = 1920, 1080
SRC0, LAST = 158, 45
SETTLE = 32                      # local f032 (fuente f190): linea completa y quieta, sin eco
ASSETS = "/mnt/c/Users/creynoso/AudiovisualLab/templates/fusion/components/accents"
ECHO_STEP = 7.45                 # % de alto entre copias del eco (medido: 39.25 / 31.8 / 24.35)
# acentos: id -> (clase de color, centro aprox x%, y%, primer y ultimo frame local medible: fuera de ese
# rango la zona esta contaminada por el metraje de la escena anterior o por las copias del eco)
ACCENTS = {"x_a": ("white", 69.1, 73.4, 4, 31), "x_b": ("white", 23.1, 33.2, 9, 34),
           "x_c": ("green", 89.9, 21.2, 20, LAST), "x_d": ("green", 19.4, 88.3, 29, LAST)}
# entrada (local f000..f003): el fondo aun es metraje, no se puede segmentar -> estimado visual
HAND_OPACITY = {0: [0.45, 0, 0, 0, 0], 1: [1, 0.3, 0, 0, 0], 2: [1, 0.8, 0, 0, 0], 3: [1, 1, 0.45, 0, 0]}

def load(d, f):
    return cv2.imread(f"{d}/f{f:03d}.png")

def chan(img, cls):
    b, g, r = [c.astype(np.float32) for c in cv2.split(img)]
    return (r + g + b) / 3 if cls == "white" else g

def mask(img, cls):
    b, g, r = [c.astype(np.int16) for c in cv2.split(img)]
    if cls == "white":
        return (r > 110) & (g > 110) & (b > 90) & (np.abs(r - g) < 50) & (g - b < 70)
    return (g > 110) & (g - r > 30) & (g - b > 60)

def comps(m, min_area=40):
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    out = [tuple(st[i][:4] / np.array([W, H, W, H]) * 100) for i in range(1, n) if st[i][4] >= min_area]
    return sorted(out)

def row_letters(img, cls, min_h=5.0, tol=0.25):
    """letras de la linea principal (centradas en y=50 %), de izquierda a derecha"""
    return [c for c in comps(mask(img, cls)) if c[3] >= min_h and c[2] > 0.5 and abs(c[1] + c[3] / 2 - 50) < tol * c[3]]

def settled_boxes(img, cls):
    return [c for c in comps(mask(img, cls)) if c[3] > 2.5 and c[2] > 0.5 and abs(c[1] + c[3] / 2 - 50) < 2.5]

def p90(a):
    return float(np.percentile(a, 90)) if a.size else 0.0

def region(img, cls, x, y, w, h):
    x0, x1 = int(max(0, x / 100 * W)), int(min(W, (x + w) / 100 * W)); y0, y1 = int(max(0, y / 100 * H)), int(min(H, (y + h) / 100 * H))
    return chan(img, cls)[y0:y1, x0:x1]

def measure_word(img, cls, boxes, hand=None):
    """-> dict(cx, cy, scale, left, opac[]) o None si la palabra no esta"""
    letters = row_letters(img, cls)
    if not letters:
        return None
    x0, y0, w0, h0 = letters[0]
    bx, by, bw, bh = boxes[0]
    s = h0 / bh
    wset = boxes[-1][0] + boxes[-1][2] - bx
    out = dict(left=x0, scale=s, cx=x0 + s * wset / 2, cy=y0 + h0 / 2, w=s * wset, h=h0)
    return out

def char_opacities(img, cls, boxes, m, ref_levels, bg):
    ops = []
    for (x, y, w, h), lv in zip(boxes, ref_levels):
        rx = m["left"] + (x - boxes[0][0]) * m["scale"]; ry = m["cy"] + (y - 50) * m["scale"]
        v = p90(region(img, cls, rx, ry, w * m["scale"], h * m["scale"]))
        o = (v - bg) / max(1.0, lv - bg)
        ops.append(0.0 if o < 0.08 else (1.0 if o > 0.92 else round(o, 2)))
    return ops

def measure_accent(img, cls, ax, ay, level, bg):
    roi_w, roi_h = 5.5, 7.0
    x0, y0 = int((ax - roi_w) / 100 * W), int((ay - roi_h) / 100 * H); x1, y1 = int((ax + roi_w) / 100 * W), int((ay + roi_h) / 100 * H)
    c = chan(img, cls)[y0:y1, x0:x1]
    peak = float(np.percentile(c, 99.5))
    op = (peak - bg) / max(1.0, level - bg)
    if op < 0.12:
        return dict(opacity=0.0, w=None)
    m = (c > bg + 0.4 * (peak - bg)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return dict(opacity=0.0, w=None)
    i = 1 + int(np.argmax(st[1:, 4]))
    x, y, w, h, a = st[i]
    if a < 12:
        return dict(opacity=0.0, w=None)
    return dict(opacity=min(1.0, round(op, 2)), w=w / W * 100, h=h / H * 100,
                cx=(x0 + x + w / 2) / W * 100, cy=(y0 + y + h / 2) / H * 100, box=(x0 + x, y0 + y, w, h))

def analyse(d, frames):
    """mediciones por frame (mismas para la referencia y para el render propio)"""
    st = load(d, SETTLE)
    wb, gb = settled_boxes(st, "white"), settled_boxes(st, "green")
    assert len(wb) == 5 and len(gb) == 8, (len(wb), len(gb))
    bg_w, bg_g = float(np.median(chan(st, "white"))), float(np.median(chan(st, "green")))
    lv_w = [p90(region(st, "white", *b)) for b in wb]; lv_g = [p90(region(st, "green", *b)) for b in gb]
    out = {"boxes": {"lets": wb, "dominate": gb}, "frames": {}, "levels": (lv_w, lv_g, bg_w, bg_g)}
    for f in frames:
        img = load(d, f)
        if img is None:
            continue
        r = {}
        if f >= 4:
            m = measure_word(img, "white", wb)
            if m:
                m["opac"] = char_opacities(img, "white", wb, m, lv_w, bg_w); r["lets"] = m
        m = measure_word(img, "green", gb)
        if m and f >= 13:
            m["opac"] = char_opacities(img, "green", gb, m, lv_g, bg_g); r["dominate"] = m
        # eco: nivel de la D (verde) desplazada k pasos, relativo a la linea principal; la L blanca no se
        # usa porque su copia -2 cae sobre el acento x_b
        echo = {}
        if "lets" in r and "dominate" in r and abs(r["lets"]["scale"] - 1) < 0.02:
            for k in (-3, -2, -1, 1, 2, 3):
                vals = []
                for cls, b, lv, bg in (("green", gb[0], lv_g[0], bg_g),):
                    v = p90(region(img, cls, r[("lets" if cls == "white" else "dominate")]["left"], b[1] + k * ECHO_STEP, b[2], b[3]))
                    vals.append((v - bg) / max(1.0, lv - bg))
                o = float(np.mean(vals))
                echo[k] = 0.0 if o < 0.08 else (1.0 if o > 0.92 else round(o, 2))
        r["echo"] = echo
        for aid, (cls, ax, ay, first, last) in ACCENTS.items():
            if first <= f <= last:
                r[aid] = measure_accent(img, cls, ax, ay, lv_w[0] if cls == "white" else lv_g[0], bg_w if cls == "white" else bg_g)
        out["frames"][f] = r
    return out

def hexcol(img, m):
    b, g, r = [int(np.median(c[m])) for c in cv2.split(img)]
    return f"#{r:02X}{g:02X}{b:02X}"

def make_spec(ref_dir, out_path):
    A = analyse(ref_dir, range(0, LAST + 1))
    F = A["frames"]; wb, gb = A["boxes"]["lets"], A["boxes"]["dominate"]
    st = load(ref_dir, SETTLE)
    box = lambda bs: dict(width_pct=round(bs[-1][0] + bs[-1][2] - bs[0][0], 3),
                          height_pct=round(max(b[1] + b[3] for b in bs) - min(b[1] for b in bs if b[3] > 5), 3))
    palette = {"background": hexcol(st, ~(mask(st, "white") | mask(st, "green"))),
               "text_off_white": hexcol(st, mask(st, "white") & (np.arange(H)[:, None] > 0.44 * H) & (np.arange(H)[:, None] < 0.56 * H)),
               "text_green": hexcol(st, mask(st, "green") & (np.arange(H)[:, None] > 0.44 * H) & (np.arange(H)[:, None] < 0.56 * H))}

    # ---- LET'S: zoom centrado; f000..f003 extrapolados (decaimiento exponencial de la altura)
    hs = {f: F[f]["lets"]["scale"] for f in F if "lets" in F[f]}
    ratio = float(np.mean([(hs[5] - 1) / (hs[4] - 1), (hs[6] - 1) / (hs[5] - 1)]))
    lets_kf = []
    for f in range(0, LAST + 1):
        if f < 4:
            s = 1 + (hs[4] - 1) / ratio ** (4 - f)
            lets_kf.append(dict(frame=f, x_pct=50.0, y_pct=50.0, scale=round(s, 4), extrapolated=True))
        else:
            m = F[f]["lets"]
            lets_kf.append(dict(frame=f, x_pct=round(m["cx"], 3), y_pct=round(m["cy"], 3), scale=round(m["scale"], 4)))
    lets_chars = [dict(index=i, keyframes=[dict(frame=f, opacity=(HAND_OPACITY[f][i] if f < 4 else F[f]["lets"]["opac"][i]))
                                           for f in range(0, LAST + 1)]) for i in range(5)]
    first_d = min(f for f in F if "dominate" in F[f])
    dom_kf = [dict(frame=f, x_pct=round(F[f]["dominate"]["cx"], 3), y_pct=round(F[f]["dominate"]["cy"], 3),
                   scale=round(F[f]["dominate"]["scale"], 4)) for f in range(first_d, LAST + 1)]
    dom_chars = [dict(index=i, keyframes=[dict(frame=f, opacity=(F[f]["dominate"]["opac"][i] if f >= first_d else 0.0))
                                          for f in range(0, LAST + 1)]) for i in range(8)]
    layers = [
        dict(id="lets", type="text", group="line", text="LET'S", color="text_off_white", box=box(wb), keyframes=lets_kf, chars=lets_chars),
        dict(id="dominate", type="text", group="line", text="DOMINATE", color="text_green", box=box(gb), keyframes=dom_kf, chars=dom_chars),
        dict(id="echo", type="echo", group="line",
             copies=[dict(dy_pct=round(k * ECHO_STEP, 3),
                          keyframes=[dict(frame=f, opacity=F[f]["echo"].get(k, 0.0)) for f in range(0, LAST + 1)]) for k in (-3, -2, -1, 1, 2, 3)]),
    ]
    # ---- acentos: sprite = recorte de la referencia en el frame asentado mas nitido
    ref_sprite = cv2.imread(f"{ASSETS}/accent_white.png", cv2.IMREAD_UNCHANGED)
    for aid, (cls, ax, ay, first, last) in ACCENTS.items():
        ms = {f: F[f][aid] for f in range(first, last + 1)}
        full = [f for f in ms if ms[f]["opacity"] >= 0.95]
        wmed = float(np.median([ms[f]["w"] for f in full]))
        fs = min(full, key=lambda f: abs(ms[f]["w"] - wmed))
        x, y, w, h = ms[fs]["box"]; pad = 6
        img = load(ref_dir, fs); c = chan(img, cls)[y - pad:y + h + pad, x - pad:x + w + pad]
        bg = A["levels"][2 if cls == "white" else 3]
        a = np.clip((c - bg) / max(1.0, c.max() - bg), 0, 1); a[a < 0.12] = 0
        canvas = np.zeros((H, W), np.float32)
        oy, ox = (H - a.shape[0]) // 2, (W - a.shape[1]) // 2
        canvas[oy:oy + a.shape[0], ox:ox + a.shape[1]] = a
        g8 = (canvas * 255).astype(np.uint8)
        spr = cv2.merge([g8] * ref_sprite.shape[2]) if ref_sprite.ndim == 3 else g8
        if ref_sprite.ndim == 3 and ref_sprite.shape[2] == 4:
            spr[:, :, 3] = 255 if ref_sprite[:, :, 3].min() == 255 else g8
        cv2.imwrite(f"{ASSETS}/t2_{aid}.png", spr)
        cxs = [ms[f]["cx"] for f in full]; cys = [ms[f]["cy"] for f in full]
        kf, last_w = [], None
        for f in range(0, LAST + 1):
            m = ms.get(f)
            if not m or m["opacity"] == 0:
                kf.append(dict(frame=f, size_pct=round(last_w or 0.2, 3), opacity=0.0)); continue
            last_w = m["w"]
            kf.append(dict(frame=f, size_pct=round(m["w"], 3), opacity=m["opacity"]))
        layers.append(dict(id=aid, type="accent", sprite=f"accents/t2_{aid}.png", sprite_width_pct=round(ms[fs]["w"], 3),
                           sprite_source_frame=fs, color="text_off_white" if cls == "white" else "text_green",
                           position=dict(x_pct=round(float(np.median(cxs)), 3), y_pct=round(float(np.median(cys)), 3)),
                           rotation_deg_clockwise=0, keyframes=kf))
    spec = {
        "schema_version": "2.0",
        "source": {"filename": "60838340.mp4", "fps": 30, "frame_start": SRC0, "frame_end": SRC0 + LAST},
        "composition": {"width": W, "height": H, "fps": 30, "frame_start": 0, "frame_end": LAST,
                        "coordinates": "origen arriba-izquierda; % del frame; x_pct/y_pct = centro de la caja de tinta; scale relativo a box",
                        "measurement": "segmentacion por color a 1920x1080, todos los frames; f000-f003 de LET'S extrapolados (fondo = metraje de la escena anterior, aqui negro); la cortina de entrada/salida sobre metraje no se recrea"},
        "palette": palette,
        # iter1: con el 0.95 de GAME TIME las mayusculas salian 4.1 % bajas (L: 6.30 % vs 6.57 %) -> 0.95 * 6.57 / 6.30
        "calibration": {"text_height": 0.991},
        "texture": {"sequence": "texture_sequence_v7/tex.0000.png", "blend": 0.55},
        "layers": layers,
    }
    json.dump(spec, open(out_path, "w", encoding="utf-8"), indent=1)
    print("spec:", out_path, "| paleta", palette, "| cajas", box(wb), box(gb), "| ratio zoom", round(ratio, 3))
    for l in layers[3:]:
        print(l["id"], l["position"], "sprite f%03d w=%.2f%%" % (l["sprite_source_frame"], l["sprite_width_pct"]))

def audit(ref_dir, my_dir, out_md):
    frames = range(0, LAST + 1)
    R, M = analyse(ref_dir, frames)["frames"], analyse(my_dir, frames)["frames"]
    rows, worst = [], {}
    for f in frames:
        if f not in M:
            continue
        for key in ("lets", "dominate"):
            r, m = R[f].get(key), M[f].get(key)
            if r and m:
                d = dict(dcx=m["cx"] - r["cx"], dcy=m["cy"] - r["cy"], dw=m["w"] - r["w"], dh=m["h"] - r["h"])
                dop = max(abs(a - b) for a, b in zip(r["opac"], m["opac"]))
                rows.append((f, key, f"cx {r['cx']:.2f} cy {r['cy']:.2f} w {r['w']:.2f} h {r['h']:.2f}",
                             f"cx {m['cx']:.2f} cy {m['cy']:.2f} w {m['w']:.2f} h {m['h']:.2f}",
                             " ".join(f"{k} {v:+.2f}" for k, v in d.items()) + f" | dop_max {dop:.2f}"))
                for k, v in d.items():
                    worst[(key, k)] = max(worst.get((key, k), 0), abs(v))
                worst[(key, "dop")] = max(worst.get((key, "dop"), 0), dop)
            elif r or m:
                rows.append((f, key, "presente" if r else "-", "presente" if m else "-", "PRESENCIA DISTINTA"))
        if R[f]["echo"] or M[f]["echo"]:
            de = max(abs(R[f]["echo"].get(k, 0) - M[f]["echo"].get(k, 0)) for k in (-3, -2, -1, 1, 2, 3))
            rows.append((f, "echo", str(R[f]["echo"]), str(M[f]["echo"]), f"dop_max {de:.2f}"))
            worst[("echo", "dop")] = max(worst.get(("echo", "dop"), 0), de)
        for aid in ACCENTS:
            r, m = R[f].get(aid), M[f].get(aid)
            if not r or not m:
                continue
            if r["w"] and m["w"]:
                d = dict(dcx=m["cx"] - r["cx"], dcy=m["cy"] - r["cy"], dw=m["w"] - r["w"], dop=m["opacity"] - r["opacity"])
                rows.append((f, aid, f"w {r['w']:.2f} op {r['opacity']:.2f}", f"w {m['w']:.2f} op {m['opacity']:.2f}",
                             " ".join(f"{k} {v:+.2f}" for k, v in d.items())))
                for k, v in d.items():
                    worst[(aid, k)] = max(worst.get((aid, k), 0), abs(v))
            elif (r["opacity"] > 0.3) != (m["opacity"] > 0.3):
                rows.append((f, aid, f"op {r['opacity']:.2f}", f"op {m['opacity']:.2f}", "PRESENCIA DISTINTA"))
    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write("| frame | item | referencia | motor | delta (motor-ref) |\n|---|---|---|---|---|\n")
        for r in rows:
            fh.write("| " + " | ".join(str(x) for x in r) + " |\n")
        fh.write("\n## Peor error absoluto por item (pp del frame / opacidad)\n\n")
        for (k, d), v in sorted(worst.items()):
            fh.write(f"- {k} {d}: {v:.2f}\n")
    for r in rows:
        if r[1] in ("lets", "dominate") or "PRESENCIA" in r[4]:
            print(f"f{r[0]:02d} {r[1]:8s} | REF {r[2]:40s} | MIO {r[3]:40s} | {r[4]}")
    print("PEOR:", {f"{k}.{d}": round(v, 2) for (k, d), v in sorted(worst.items())})

if __name__ == "__main__":
    if sys.argv[1] == "spec":
        make_spec(sys.argv[2], sys.argv[3])
    else:
        audit(sys.argv[2], sys.argv[3], sys.argv[4])
