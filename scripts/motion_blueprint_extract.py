#!/usr/bin/env python3
"""Fase A: high-granularity analysis of the first 90 frames (3.00s) of the
reference video. Produces, per frame:
  - histogram correlation + MSE vs previous frame (micro-transition detector,
    catches composition changes INSIDE a single PySceneDetect scene)
  - dominant background color (corner sampling, avoids text/graphics)
  - white-text-mask bbox (position/scale proxy for white typography)
  - green-mask bbox and green area fraction (position/scale proxy for green
    typography/graphics, and "how green is the frame" for full-green cards)
  - edge-density (rough proxy for texture/grunge/noise presence)
Then clusters frames into visually-distinct segments via the diff signal
(deduplication instead of blind full-resolution OCR on all 90 frames).
"""
import argparse
import json
import os

import cv2
import numpy as np


def white_mask(frame_bgr):
    b, g, r = frame_bgr[..., 0].astype(int), frame_bgr[..., 1].astype(int), frame_bgr[..., 2].astype(int)
    bright = (r > 180) & (g > 180) & (b > 180)
    return bright.astype(np.uint8) * 255


def green_mask(frame_bgr):
    b, g, r = frame_bgr[..., 0].astype(int), frame_bgr[..., 1].astype(int), frame_bgr[..., 2].astype(int)
    greenish = (g > 120) & (g > r + 30) & (g > b + 30)
    return greenish.astype(np.uint8) * 255


def mask_bbox_and_area(mask):
    ys, xs = np.where(mask > 0)
    if len(xs) == 0:
        return None
    return {
        "x0": int(xs.min()), "x1": int(xs.max()),
        "y0": int(ys.min()), "y1": int(ys.max()),
        "width": int(xs.max() - xs.min()), "height": int(ys.max() - ys.min()),
        "pixel_count": int(len(xs)),
        "area_fraction": round(len(xs) / mask.size, 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--num-frames", type=int, default=90)
    ap.add_argument("--frames-dir", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    os.makedirs(args.frames_dir, exist_ok=True)
    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS)

    per_frame = []
    prev_gray = None
    prev_hist = None
    for i in range(args.num_frames):
        ok, frame = cap.read()
        if not ok:
            break
        path = os.path.join(args.frames_dir, f"f{i:03d}.jpg")
        cv2.imwrite(path, frame, [cv2.IMWRITE_JPEG_QUALITY, 92])

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        hist = cv2.calcHist([frame], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])

        mse = None
        hist_corr = None
        if prev_gray is not None:
            mse = float(np.mean((gray.astype("float32") - prev_gray.astype("float32")) ** 2))
            hist_corr = float(cv2.compareHist(hist, prev_hist, cv2.HISTCMP_CORREL))
        prev_gray, prev_hist = gray, hist

        edges = cv2.Canny(gray, 100, 200)
        edge_density = round(float((edges > 0).mean()), 5)

        h, w = frame.shape[:2]
        corners = [frame[0:20, 0:20], frame[0:20, w - 20:w], frame[h - 20:h, 0:20], frame[h - 20:h, w - 20:w]]
        bg_bgr = np.mean(np.concatenate([c.reshape(-1, 3) for c in corners]), axis=0)

        wm = mask_bbox_and_area(white_mask(frame))
        gm = mask_bbox_and_area(green_mask(frame))

        per_frame.append({
            "frame": i, "time_s": round(i / fps, 3), "path": path,
            "diff_vs_prev": {"mse": mse, "hist_correlation": hist_corr},
            "bg_color_bgr": [round(float(x), 1) for x in bg_bgr],
            "edge_density": edge_density,
            "white_mask_bbox": wm,
            "green_mask_bbox": gm,
        })
    cap.release()

    # Visual-state clustering: a new state starts where hist correlation drops
    # sharply or MSE spikes -- independent of (and finer-grained than) PySceneDetect.
    states = []
    cur_state_start = 0
    for i, f in enumerate(per_frame):
        if i == 0:
            continue
        corr = f["diff_vs_prev"]["hist_correlation"]
        mse = f["diff_vs_prev"]["mse"]
        if (corr is not None and corr < 0.85) or (mse is not None and mse > 900):
            states.append({"start_frame": cur_state_start, "end_frame": i - 1,
                            "start_s": per_frame[cur_state_start]["time_s"],
                            "end_s": per_frame[i - 1]["time_s"]})
            cur_state_start = i
    states.append({"start_frame": cur_state_start, "end_frame": len(per_frame) - 1,
                    "start_s": per_frame[cur_state_start]["time_s"],
                    "end_s": per_frame[-1]["time_s"]})

    out = {"video": args.video, "fps": fps, "frame_count": len(per_frame),
           "per_frame": per_frame, "visual_states_detected": states,
           "visual_state_count": len(states)}
    with open(args.report, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps({"frame_count": len(per_frame), "visual_state_count": len(states),
                       "visual_states_detected": states}, indent=2))


if __name__ == "__main__":
    main()
