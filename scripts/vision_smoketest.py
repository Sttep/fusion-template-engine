#!/usr/bin/env python3
"""Functional smoke test for the .venv-vision environment (Fase 2).

Run with the vision venv interpreter, e.g.:
    /home/lizfer/venvs/vision/bin/python vision_smoketest.py \
        --video /mnt/c/Users/creynoso/AudiovisualLab/references/60838340.mp4 \
        --frames-dir /mnt/c/Users/creynoso/AudiovisualLab/references/frames \
        --report /mnt/c/Users/creynoso/AudiovisualLab/reports/EXP-002_Fase2_Vision_SmokeTest.json

Exercises: MP4 decode, frame extraction, scene detection, optical flow,
point tracking, contour detection, image comparison, contact sheet.
Every value in the JSON output is MEASURED by this run, not assumed.
"""
import argparse
import json
import os
import sys
import time

import cv2
import numpy as np
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--frames-dir", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--num-samples", type=int, default=8)
    args = ap.parse_args()

    os.makedirs(args.frames_dir, exist_ok=True)
    os.makedirs(os.path.dirname(args.report), exist_ok=True)

    result = {"video": args.video, "steps": {}}

    # 1. Decode / open
    t0 = time.time()
    cap = cv2.VideoCapture(args.video)
    opened = cap.isOpened()
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    result["steps"]["decode_open"] = {
        "opened": opened, "fps": fps, "frame_count": frame_count,
        "width": width, "height": height,
        "duration_s": round(frame_count / fps, 2) if fps else None,
        "elapsed_ms": round((time.time() - t0) * 1000, 1),
    }
    if not opened:
        json.dump(result, open(args.report, "w"), indent=2)
        print(json.dumps(result, indent=2))
        sys.exit(1)

    # 2. Frame extraction (evenly spaced samples)
    t0 = time.time()
    sample_indices = np.linspace(0, max(frame_count - 1, 0), args.num_samples, dtype=int)
    sample_paths = []
    sample_frames_bgr = []
    for i, idx in enumerate(sample_indices):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
        ok, frame = cap.read()
        if not ok:
            continue
        path = os.path.join(args.frames_dir, f"sample_{i:02d}_f{idx:05d}.jpg")
        cv2.imwrite(path, frame)
        sample_paths.append(path)
        sample_frames_bgr.append(frame)
    result["steps"]["frame_extraction"] = {
        "requested": args.num_samples, "extracted": len(sample_paths),
        "paths": sample_paths, "elapsed_ms": round((time.time() - t0) * 1000, 1),
    }
    cap.release()

    # 3. Scene detection (scenedetect ContentDetector convenience API)
    t0 = time.time()
    try:
        from scenedetect import detect, ContentDetector
        scene_list = detect(args.video, ContentDetector())
        scenes = [
            {"start_s": round(s[0].get_seconds(), 2), "end_s": round(s[1].get_seconds(), 2)}
            for s in scene_list
        ]
        result["steps"]["scene_detection"] = {
            "scene_count": len(scenes), "scenes": scenes,
            "elapsed_ms": round((time.time() - t0) * 1000, 1),
        }
    except Exception as e:
        result["steps"]["scene_detection"] = {"error": f"{type(e).__name__}: {e}"}

    # 4. Optical flow (dense, Farneback) between first two extracted samples
    if len(sample_frames_bgr) >= 2:
        t0 = time.time()
        g1 = cv2.cvtColor(sample_frames_bgr[0], cv2.COLOR_BGR2GRAY)
        g2 = cv2.cvtColor(sample_frames_bgr[1], cv2.COLOR_BGR2GRAY)
        flow = cv2.calcOpticalFlowFarneback(g1, g2, None, 0.5, 3, 15, 3, 5, 1.2, 0)
        mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
        result["steps"]["optical_flow_dense"] = {
            "mean_magnitude_px": round(float(mag.mean()), 4),
            "max_magnitude_px": round(float(mag.max()), 4),
            "elapsed_ms": round((time.time() - t0) * 1000, 1),
        }

        # 5. Point tracking (goodFeaturesToTrack + Lucas-Kanade)
        t0 = time.time()
        pts0 = cv2.goodFeaturesToTrack(g1, maxCorners=200, qualityLevel=0.01, minDistance=7)
        tracked = 0
        if pts0 is not None:
            pts1, st, err = cv2.calcOpticalFlowPyrLK(g1, g2, pts0, None)
            tracked = int(st.sum()) if st is not None else 0
        result["steps"]["point_tracking"] = {
            "seed_points": 0 if pts0 is None else len(pts0),
            "tracked_successfully": tracked,
            "elapsed_ms": round((time.time() - t0) * 1000, 1),
        }

        # 6. Contour detection (Canny + findContours on first sample)
        t0 = time.time()
        edges = cv2.Canny(g1, 100, 200)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        result["steps"]["contour_detection"] = {
            "contour_count": len(contours),
            "elapsed_ms": round((time.time() - t0) * 1000, 1),
        }

        # 7. Image comparison (MSE + histogram correlation) between sample 0 and 1
        t0 = time.time()
        mse = float(np.mean((sample_frames_bgr[0].astype("float32") - sample_frames_bgr[1].astype("float32")) ** 2))
        hist1 = cv2.calcHist([sample_frames_bgr[0]], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
        hist2 = cv2.calcHist([sample_frames_bgr[1]], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
        hist_corr = float(cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL))
        result["steps"]["image_comparison"] = {
            "mse_sample0_vs_sample1": round(mse, 3),
            "hist_correlation_sample0_vs_sample1": round(hist_corr, 4),
            "elapsed_ms": round((time.time() - t0) * 1000, 1),
        }

    # 8. Contact sheet
    if sample_frames_bgr:
        t0 = time.time()
        thumbs = [Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)).resize((320, 180)) for f in sample_frames_bgr]
        cols = 4
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 320, rows * 180), "black")
        for i, th in enumerate(thumbs):
            sheet.paste(th, ((i % cols) * 320, (i // cols) * 180))
        sheet_path = os.path.join(args.frames_dir, "contact_sheet.jpg")
        sheet.save(sheet_path, quality=85)
        result["steps"]["contact_sheet"] = {
            "path": sheet_path, "thumbnail_count": len(thumbs),
            "elapsed_ms": round((time.time() - t0) * 1000, 1),
        }

    result["versions"] = {
        "cv2": cv2.__version__, "numpy": np.__version__,
        "pillow": Image.__version__ if hasattr(Image, "__version__") else "unknown",
    }
    try:
        import scenedetect
        result["versions"]["scenedetect"] = scenedetect.__version__
    except Exception:
        pass

    with open(args.report, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
