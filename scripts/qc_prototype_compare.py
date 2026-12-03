#!/usr/bin/env python3
"""Fase 4 QC: quantitative verification that keyframes are reflected in the
REAL rendered output of EXP_002_PROTOTYPE_01.mp4 (not just node/keyframe
existence). Measures the pixel width of the text block at several frames and
confirms it changes the way the authored Size keyframes say it should
(overshoot at the attack frame, settle afterward, small pulses on beats).
"""
import argparse
import json

import cv2
import numpy as np


def text_bbox_width(frame_bgr, roi_y=(380, 650)):
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    roi = gray[roi_y[0]:roi_y[1], :]
    _, mask = cv2.threshold(roi, 140, 255, cv2.THRESH_BINARY)
    cols = np.where(mask.max(axis=0) > 0)[0]
    if len(cols) == 0:
        return 0, 0
    return int(cols.min()), int(cols.max())


def green_bar_present(frame_bgr, x_range=(125, 180)):
    strip = frame_bgr[:, x_range[0]:x_range[1]]
    b, g, r = strip[..., 0].astype(int), strip[..., 1].astype(int), strip[..., 2].astype(int)
    green_mask = (g > 150) & (g > r + 40) & (g > b + 40)
    return int(green_mask.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--contact-sheet", required=True)
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    sample_frames = [0, 3, 6, 8, 11, 13, 32, 45, 55, 78, 89]
    sample_frames = [f for f in sample_frames if f < frame_count]

    results = []
    thumbs = []
    for f in sample_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, frame = cap.read()
        if not ok:
            continue
        x0, x1 = text_bbox_width(frame)
        width_px = (x1 - x0) if x1 > x0 else 0
        green_px = green_bar_present(frame)
        results.append({
            "frame": f, "time_s": round(f / fps, 3),
            "text_bbox_x0": x0, "text_bbox_x1": x1, "text_bbox_width_px": width_px,
            "green_accent_pixel_count": green_px,
        })
        thumb = cv2.resize(frame, (480, 270))
        cv2.putText(thumb, f"f{f}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        thumbs.append(thumb)
    cap.release()

    cols = 4
    rows = (len(thumbs) + cols - 1) // cols
    sheet = np.zeros((rows * 270, cols * 480, 3), dtype=np.uint8)
    for i, th in enumerate(thumbs):
        y, x = (i // cols) * 270, (i % cols) * 480
        sheet[y:y + 270, x:x + 480] = th
    cv2.imwrite(args.contact_sheet, sheet)

    # Sanity checks against the authored keyframe design (frame 3 = 1.08 overshoot,
    # frame 8/13/34/57/80 = settled 1.0, frame 11/32/55/78 = 1.05 pulse peak).
    by_frame = {r["frame"]: r["text_bbox_width_px"] for r in results}
    checks = {
        "attack_overshoot_gt_settle": by_frame.get(3, 0) > by_frame.get(8, 0),
        "pulse_11_gt_settle_13": by_frame.get(11, 0) > by_frame.get(13, 0),
        "pulse_32_gt_mid": by_frame.get(32, 0) >= by_frame.get(45, 0),
        "green_accent_visible_all_frames": all(r["green_accent_pixel_count"] > 0 for r in results),
    }

    out = {"video": args.video, "fps": fps, "frame_count": frame_count,
           "samples": results, "keyframe_reflected_checks": checks,
           "contact_sheet": args.contact_sheet}
    with open(args.report, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
