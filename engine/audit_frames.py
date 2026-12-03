import cv2, numpy as np, os, sys, json

BASE = "/mnt/c/Users/creynoso/AudiovisualLab/reports"
TAG = sys.argv[1] if len(sys.argv) > 1 else "v6"
AUD = f"{BASE}/audit_{TAG}"
REF = f"{AUD}/ref"
MINE = f"{AUD}/{TAG}"
OUT = f"{AUD}/out"
os.makedirs(OUT, exist_ok=True)

W, H = 1920, 1080

def masks(img):
    b, g, r = [c.astype(np.int16) for c in cv2.split(img)]
    # umbral bajo para capturar contornos finos antialiasados; el verde queda excluido por g-b
    white = (r > 100) & (g > 100) & (b > 80) & (np.abs(r - g) < 60) & (g - b < 90)
    green = (g > 140) & (g - r > 40) & (g - b > 80)
    dark = (r < 90) & (g < 90) & (b < 90)
    return white, green, dark

def comp_bbox(mask, roi=None, min_rel=0.12, min_abs=150):
    m = mask.astype(np.uint8)
    if roi is not None:
        x0, x1, y0, y1 = roi
        keep = np.zeros_like(m)
        keep[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 1
        m = m * keep
    # contornos finos: cerrar (dilatar+erosionar) para que cada letra sea un blob; luego quitar motas
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return None
    areas = stats[1:, cv2.CC_STAT_AREA]
    big = areas.max()
    sel = [i + 1 for i, a in enumerate(areas) if a >= max(min_abs, min_rel * big)]
    if not sel:
        return None
    xs0 = stats[sel, cv2.CC_STAT_LEFT]; ys0 = stats[sel, cv2.CC_STAT_TOP]
    xs1 = xs0 + stats[sel, cv2.CC_STAT_WIDTH]; ys1 = ys0 + stats[sel, cv2.CC_STAT_HEIGHT]
    x0, y0, x1, y1 = xs0.min(), ys0.min(), xs1.max(), ys1.max()
    return dict(cx=(x0 + x1) / 2 / W * 100, cy=(y0 + y1) / 2 / H * 100,
                w=(x1 - x0) / W * 100, h=(y1 - y0) / H * 100)

def measure(img, f):
    white, green, dark = masks(img)
    out = {}
    green_frac = green.mean() * 100
    out["green_area_pct"] = round(green_frac, 2)
    if green_frac < 45:
        roi_w = None if f < 12 else (0.30, 0.70, 0.0, 1.0)
        out["GAME"] = comp_bbox(white, roi_w)
        out["TIME"] = comp_bbox(green, (0.32, 0.68, 0.30, 0.85))
    else:
        out["NOEXC"] = comp_bbox(dark, (0.0, 1.0, 0.38, 0.62))
    return out

def fmt(b):
    if not b:
        return "-"
    return f"cx {b['cx']:.1f} cy {b['cy']:.1f} w {b['w']:.2f} h {b['h']:.2f}"

frames = sorted(int(fn[1:4]) for fn in os.listdir(REF) if fn.startswith("f"))
rows = []
report = {}
for f in frames:
    rp = f"{REF}/f{f:03d}.png"; mp = f"{MINE}/f{f:03d}.png"
    ri = cv2.imread(rp); mi = cv2.imread(mp)
    if ri is None or mi is None:
        continue
    rm = measure(ri, f); mm = measure(mi, f)
    report[f] = {"ref": rm, TAG: mm}
    for key in ["GAME", "TIME", "NOEXC"]:
        if key in rm or key in mm:
            rb, mb = rm.get(key), mm.get(key)
            d = ""
            if rb and mb:
                d = f"dcx {mb['cx']-rb['cx']:+.1f} dcy {mb['cy']-rb['cy']:+.1f} dw {mb['w']-rb['w']:+.2f} dh {mb['h']-rb['h']:+.2f}"
            rows.append((f, key, fmt(rb), fmt(mb), d))
    if 48 <= f <= 66:
        rows.append((f, "WIPE%", f"{rm['green_area_pct']:.2f}", f"{mm['green_area_pct']:.2f}",
                     f"d {mm['green_area_pct']-rm['green_area_pct']:+.2f}"))
    # overlay + diff
    ov = cv2.addWeighted(ri, 0.5, mi, 0.5, 0)
    diff = cv2.absdiff(ri, mi)
    cv2.imwrite(f"{OUT}/overlay_f{f:03d}.jpg", ov, [cv2.IMWRITE_JPEG_QUALITY, 85])
    cv2.imwrite(f"{OUT}/diff_f{f:03d}.jpg", diff, [cv2.IMWRITE_JPEG_QUALITY, 85])

with open(f"{AUD}/errors_{TAG}.md", "w") as fh:
    fh.write(f"| frame | item | referencia | {TAG} | delta ({TAG}-ref) |\n|---|---|---|---|---|\n")
    for r in rows:
        fh.write("| " + " | ".join(str(x) for x in r) + " |\n")
with open(f"{AUD}/measurements_{TAG}.json", "w") as fh:
    json.dump(report, fh, indent=1)

for r in rows:
    print(f"f{r[0]:02d} {r[1]:6s} | REF {r[2]:44s} | {TAG.upper()} {r[3]:44s} | {r[4]}")
