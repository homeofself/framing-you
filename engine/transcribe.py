"""Transcription (Whisper, word timestamps) of work/clean16.wav -> tx_clean.json. usage: transcribe.py clean|verbatim
Backend: engine/asr.py (mlx-whisper on a Mac with Apple Silicon, faster-whisper elsewhere; style key transcribe.backend).
Language settings in engine/lang/<language>.yaml (model, character fixes, the filler prompt of the verbatim pass)."""
import json, sys
import asr, config
L = config.LANG["transcribe"]
audio = "clean16.wav"
model = L.get("model", "mlx-community/whisper-large-v3-mlx")
def norm(s):
    for a, b in L.get("normalise", {}).items():
        s = s.replace(a, b)
    return s
def run(prompt, out):
    kw = dict(language=config.LANG["code"]) if config.S("transcribe.force_language") else {}
    r = asr.transcribe(audio, model=model, choice=config.S("transcribe.backend", "auto"), faster=config.S("transcribe.faster_model", None) or None,
        word_timestamps=True,
        initial_prompt=prompt, condition_on_previous_text=False, temperature=0.0,
        no_speech_threshold=0.3, hallucination_silence_threshold=1.0, **kw)
    for seg in r["segments"]:
        seg["text"] = norm(seg["text"])
        for w in seg.get("words", []):
            w["word"] = norm(w["word"])
    json.dump(r, open(out,"w"), ensure_ascii=False, indent=1)
    for seg in r["segments"]:
        print(f'{seg["start"]:7.2f}-{seg["end"]:7.2f} {seg["text"]}')
which = sys.argv[1] if len(sys.argv) > 1 else "clean"
if which == "clean":
    run(None, "tx_clean.json")
else:
    run(L.get("verbatim_prompt"), "tx_verbatim.json")
