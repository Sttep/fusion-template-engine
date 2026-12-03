import json
import librosa

y, sr = librosa.load("/mnt/c/Users/creynoso/AudiovisualLab/tests/ref_audio_16k_mono.wav", sr=None, mono=True)
onsets = librosa.onset.onset_detect(y=y, sr=sr, units="time")
tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
tempo_val = float(tempo) if not hasattr(tempo, "__len__") else float(tempo[0])

out = {
    "onsets": [round(float(x), 3) for x in onsets],
    "beats": [round(float(x), 3) for x in beats],
    "tempo_bpm": round(tempo_val, 3),
    "beat_interval_s": round(60.0 / tempo_val, 4),
}
with open("/mnt/c/Users/creynoso/AudiovisualLab/reports/EXP-002_librosa_full_onsets_beats.json", "w") as f:
    json.dump(out, f, indent=2)
print(json.dumps(out, indent=2))
