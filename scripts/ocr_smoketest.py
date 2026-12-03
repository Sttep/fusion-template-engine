#!/usr/bin/env python3
"""Functional smoke test for the .venv-ocr environment (Fase 4), CPU only.

Run with the ocr venv interpreter, e.g.:
    /home/lizfer/venvs/ocr/bin/python ocr_smoketest.py \
        --frames-dir /mnt/c/Users/creynoso/AudiovisualLab/references/frames \
        --report /mnt/c/Users/creynoso/AudiovisualLab/reports/EXP-002_Fase4_OCR_SmokeTest.json
"""
import argparse
import glob
import json
import os
import time

from paddleocr import PaddleOCR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames-dir", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    # enable_mkldnn=False works around a confirmed incompatibility between
    # paddlepaddle 3.3.1's new PIR executor and the oneDNN conv pass used by
    # PP-OCRv6 on this CPU build: NotImplementedError
    # "ConvertPirAttribute2RuntimeAttribute not support [pir::ArrayAttribute<pir::DoubleAttribute>]".
    # See reports/EXP-002_Fase4_OCR_SmokeTest.json for the incompatibility note.
    t0 = time.time()
    ocr = PaddleOCR(use_doc_orientation_classify=False, use_doc_unwarping=False,
                     use_textline_orientation=False, lang="es", enable_mkldnn=False)
    init_ms = round((time.time() - t0) * 1000, 1)

    frames = sorted(glob.glob(os.path.join(args.frames_dir, "sample_*.jpg")))
    result = {"frames_dir": args.frames_dir, "init_elapsed_ms": init_ms, "per_frame": []}

    for fp in frames:
        t0 = time.time()
        out = ocr.predict(fp)
        elapsed = round((time.time() - t0) * 1000, 1)
        entries = []
        for page in out:
            texts = page.get("rec_texts", []) if hasattr(page, "get") else getattr(page, "rec_texts", [])
            scores = page.get("rec_scores", []) if hasattr(page, "get") else getattr(page, "rec_scores", [])
            polys = page.get("rec_polys", []) if hasattr(page, "get") else getattr(page, "rec_polys", [])
            for i, text in enumerate(texts):
                box = polys[i].tolist() if i < len(polys) and hasattr(polys[i], "tolist") else None
                entries.append({
                    "text": text,
                    "confidence": round(float(scores[i]), 4) if i < len(scores) else None,
                    "box": box,
                })
        result["per_frame"].append({"frame": fp, "elapsed_ms": elapsed, "detections": entries})

    result["total_detections"] = sum(len(f["detections"]) for f in result["per_frame"])
    try:
        import paddle
        result["versions"] = {"paddlepaddle": paddle.__version__, "compiled_with_cuda": paddle.is_compiled_with_cuda()}
    except Exception:
        pass
    import paddleocr
    result.setdefault("versions", {})["paddleocr"] = getattr(paddleocr, "__version__", "unknown")

    with open(args.report, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
