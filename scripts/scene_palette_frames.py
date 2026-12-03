#!/usr/bin/env python3
"""Fase 6: per-scene representative frame + dominant color palette.

Reads the scene list already measured by vision_smoketest.py (scenedetect),
extracts the mid-point frame of each real detected scene, and computes a
5-color dominant palette (k-means in RGB) for each. All values are measured
from the actual reference video -- nothing here is inferred/guessed.

Run with the vision venv interpreter:
    /home/lizfer/venvs/vision/bin/python scene_palette_frames.py \
        --video .../references/60838340.mp4 \
        --scenes-json .../reports/EXP-002_Fase2_Vision_SmokeTest.json \
        --out-dir .../references/frames/scenes \
        --report .../reports/EXP-002_Fase6_Scenes_Palette.json
"""
import argparse
import json
import os

import cv2
import numpy as np


def dominant_colors(frame_bgr, k=5):
    small = cv2.resize(frame_bgr, (160, 90))
    data = small.reshape(-1, 3).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.5)
    _, labels, centers = cv2.kmeans(data, k, None, criteria, 5, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=k)
    order = np.argsort(-counts)
    out = []
    total = counts.sum()
    for i in order:
        b, g, r = centers[i]
        out.append({
            "hex": f"#{int(r):02x}{int(g):02x}{int(b):02x}",
            "weight": round(float(counts[i]) / float(total), 3),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--scenes-json", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    with open(args.scenes_json) as f:
        src = json.load(f)
    scenes = src["steps"]["scene_detection"]["scenes"]
    fps = src["steps"]["decode_open"]["fps"]

    cap = cv2.VideoCapture(args.video)
    out_scenes = []
    for i, sc in enumerate(scenes):
        mid_s = (sc["start_s"] + sc["end_s"]) / 2.0
        frame_idx = int(mid_s * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ok, frame = cap.read()
        entry = {
            "scene_index": i, "start_s": sc["start_s"], "end_s": sc["end_s"],
            "duration_s": round(sc["end_s"] - sc["start_s"], 2),
            "mid_frame_index": frame_idx,
        }
        if ok:
            path = os.path.join(args.out_dir, f"scene_{i:02d}_{sc['start_s']:.2f}s-{sc['end_s']:.2f}s.jpg")
            cv2.imwrite(path, frame)
            entry["frame_path"] = path
            entry["dominant_colors"] = dominant_colors(frame)
        else:
            entry["error"] = "frame_read_failed"
        out_scenes.append(entry)
    cap.release()

    with open(args.report, "w") as f:
        json.dump({"video": args.video, "scene_count": len(out_scenes), "scenes": out_scenes}, f, indent=2)
    print(json.dumps({"scene_count": len(out_scenes)}, indent=2))


if __name__ == "__main__":
    main()
