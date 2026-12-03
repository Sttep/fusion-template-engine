#!/usr/bin/env python3
"""Functional smoke test for the .venv-audio environment (Fase 3).

Run with the audio venv interpreter, e.g.:
    /home/lizfer/venvs/audio/bin/python audio_smoketest.py \
        --wav /mnt/c/Users/creynoso/AudiovisualLab/tests/ref_audio_16k_mono.wav \
        --report /mnt/c/Users/creynoso/AudiovisualLab/reports/EXP-002_Fase3_Audio_SmokeTest.json

GPU is attempted FIRST for faster-whisper and explicitly verified (not assumed
inherited from the PyTorch venv, which is a separate process entirely). If GPU
init fails for any CUDA/cuDNN/CTranslate2 reason, it is caught and CPU is used
as fallback, and the failure reason is recorded verbatim in the report.
"""
import argparse
import json
import time
import traceback

import librosa
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--srt", default=None)
    ap.add_argument("--whisper-model", default="small")
    ap.add_argument("--language", default="es")
    args = ap.parse_args()

    result = {"wav": args.wav, "steps": {}}

    # 1. Load
    t0 = time.time()
    y, sr = librosa.load(args.wav, sr=None, mono=True)
    result["steps"]["load"] = {
        "sample_rate": sr, "duration_s": round(len(y) / sr, 3),
        "elapsed_ms": round((time.time() - t0) * 1000, 1),
    }

    # 2. BPM (tempo)
    t0 = time.time()
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
    tempo_val = float(tempo) if np.isscalar(tempo) else float(tempo[0])
    result["steps"]["bpm"] = {
        "tempo_bpm": round(tempo_val, 2), "beat_count": len(beats),
        "elapsed_ms": round((time.time() - t0) * 1000, 1),
    }

    # 3. Onsets
    t0 = time.time()
    onset_frames = librosa.onset.onset_detect(y=y, sr=sr, units="time")
    result["steps"]["onsets"] = {
        "onset_count": len(onset_frames),
        "first_10_onsets_s": [round(float(x), 3) for x in onset_frames[:10]],
        "elapsed_ms": round((time.time() - t0) * 1000, 1),
    }

    # 4. Spectral analysis
    t0 = time.time()
    centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
    rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)
    rms = librosa.feature.rms(y=y)
    result["steps"]["spectral"] = {
        "centroid_hz_mean": round(float(centroid.mean()), 2),
        "rolloff_hz_mean": round(float(rolloff.mean()), 2),
        "rms_mean": round(float(rms.mean()), 5),
        "elapsed_ms": round((time.time() - t0) * 1000, 1),
    }

    # 5. faster-whisper: try GPU first, explicit fallback to CPU, record WHY if it falls back
    from faster_whisper import WhisperModel

    device_used = None
    gpu_error = None
    model = None
    t0 = time.time()
    try:
        model = WhisperModel(args.whisper_model, device="cuda", compute_type="float16")
        device_used = "cuda:float16"
    except Exception as e:
        gpu_error = f"{type(e).__name__}: {e}"
        try:
            model = WhisperModel(args.whisper_model, device="cuda", compute_type="int8_float16")
            device_used = "cuda:int8_float16"
            gpu_error = None
        except Exception as e2:
            gpu_error = (gpu_error or "") + f" | second attempt: {type(e2).__name__}: {e2}"
            model = WhisperModel(args.whisper_model, device="cpu", compute_type="int8")
            device_used = "cpu:int8"
    load_elapsed_ms = round((time.time() - t0) * 1000, 1)

    t0 = time.time()
    segments, info = model.transcribe(args.wav, language=args.language, word_timestamps=True)
    seg_list = []
    for seg in segments:
        seg_list.append({
            "start": round(seg.start, 2), "end": round(seg.end, 2), "text": seg.text.strip(),
        })
    transcribe_elapsed_ms = round((time.time() - t0) * 1000, 1)

    result["steps"]["faster_whisper"] = {
        "model": args.whisper_model,
        "device_used": device_used,
        "gpu_fallback_reason": gpu_error,
        "detected_language": info.language,
        "language_probability": round(info.language_probability, 3),
        "segment_count": len(seg_list),
        "segments": seg_list,
        "model_load_elapsed_ms": load_elapsed_ms,
        "transcribe_elapsed_ms": transcribe_elapsed_ms,
    }

    if args.srt and seg_list:
        def to_srt_ts(t):
            h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
            return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")
        with open(args.srt, "w", encoding="utf-8") as f:
            for i, seg in enumerate(seg_list, 1):
                f.write(f"{i}\n{to_srt_ts(seg['start'])} --> {to_srt_ts(seg['end'])}\n{seg['text']}\n\n")
        result["steps"]["srt_export"] = {"path": args.srt, "cue_count": len(seg_list)}

    result["versions"] = {}
    try:
        import ctranslate2
        result["versions"]["ctranslate2"] = ctranslate2.__version__
    except Exception:
        pass
    try:
        import faster_whisper
        result["versions"]["faster_whisper"] = getattr(faster_whisper, "__version__", "unknown")
    except Exception:
        pass
    result["versions"]["librosa"] = librosa.__version__

    with open(args.report, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
