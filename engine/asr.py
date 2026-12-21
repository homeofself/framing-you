"""Speech recognition with one interface on every computer.

backend (style key `transcribe.backend`, default auto):
  mlx             mlx-whisper (Apple Silicon). auto picks it on a Mac with Apple Silicon: the same call as before, so the owner's
                  transcripts don't change.
  faster-whisper  CTranslate2 (Windows, Linux, Intel Macs): CUDA float16 when an NVIDIA card works, else the processor in int8.

transcribe() returns the same shape whichever backend runs: {"text", "language", "segments": [{"id", "seek", "start", "end", "text",
"tokens", "temperature", "avg_logprob", "compression_ratio", "no_speech_prob", ["words": [{"word", "start", "end", "probability"}]]}]}.
Word timing for the edit comes from the CTC aligner (align_auto.py) either way."""
import os, platform, sys

MLX_DEFAULT = "mlx-community/whisper-large-v3-mlx"


def backend(choice="auto"):
    if choice and choice != "auto":
        return choice
    if sys.platform == "darwin" and platform.machine() == "arm64":
        try:
            import mlx_whisper  # noqa: F401
            return "mlx"
        except ImportError:
            pass
    return "faster-whisper"


def faster_model(model):
    """an mlx model id -> the faster-whisper name: mlx-community/whisper-large-v3-mlx -> large-v3 (downloaded once, no account)"""
    m = model or MLX_DEFAULT
    if m.startswith("mlx-community/whisper-"):
        m = m[len("mlx-community/whisper-"):]
        m = m[:-len("-mlx")] if m.endswith("-mlx") else m
    return m


_MODELS = {}
FORCED = os.environ.get("FYEM_ASR_DEVICE", "auto")          # auto | cuda | cpu


def _cuda_libs_present():
    """Windows: CTranslate2 needs NVIDIA's cuBLAS 12 and cuDNN 9 besides the driver, and its package ships neither. Without them it
    can stop the whole program at the first sentence, with no error to catch, so they are looked for first, where CTranslate2 looks:
    its own folder and PATH."""
    if os.name != "nt":
        return True
    import ctranslate2
    dirs = [os.path.dirname(ctranslate2.__file__)] + [d for d in os.environ.get("PATH", "").split(os.pathsep) if d]
    return all(any(os.path.isfile(os.path.join(d, n)) for d in dirs)
               for n in ("cublas64_12.dll", "cublasLt64_12.dll", "cudnn_ops64_9.dll"))


def _device():
    """cuda when forced, or (auto) when there is an NVIDIA card AND its libraries; else the processor"""
    if FORCED in ("cuda", "cpu"):
        return FORCED
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() < 1:
            return "cpu"
    except Exception:
        return "cpu"
    if not _cuda_libs_present():
        print("asr: NVIDIA card found, but not its cuBLAS/cuDNN libraries: transcribing on the processor (slower)", flush=True)
        return "cpu"
    return "cuda"


def _load(name, dev):
    """(model, device actually used)"""
    from faster_whisper import WhisperModel
    if dev == "cuda":
        if (name, "cuda") not in _MODELS:
            try:
                _MODELS[(name, "cuda")] = WhisperModel(name, device="cuda", compute_type="float16")
            except Exception as e:                           # the card or its libraries failed: use the processor
                if FORCED == "cuda":
                    raise
                print(f"asr: the graphics card could not load the model ({type(e).__name__}): using the processor (slower)", flush=True)
                dev = "cpu"
        if dev == "cuda":
            return _MODELS[(name, "cuda")], "cuda"
    if (name, "cpu") not in _MODELS:
        _MODELS[(name, "cpu")] = WhisperModel(name, device="cpu", compute_type="int8")
    return _MODELS[(name, "cpu")], "cpu"


def _run(model, audio, words, kw):
    segs, info = model.transcribe(audio, word_timestamps=words, beam_size=1, vad_filter=False, **kw)  # greedy, as mlx-whisper
    out = []
    f = lambda x: None if x is None else float(x)                  # plain floats, as mlx-whisper writes them
    for i, s in enumerate(segs):
        d = {"id": i, "seek": int(s.seek), "start": round(f(s.start), 3), "end": round(f(s.end), 3), "text": s.text,
             "tokens": [int(t) for t in s.tokens], "temperature": f(s.temperature), "avg_logprob": f(s.avg_logprob),
             "compression_ratio": f(s.compression_ratio), "no_speech_prob": f(s.no_speech_prob)}
        if words:
            d["words"] = [{"word": w.word, "start": round(f(w.start), 3), "end": round(f(w.end), 3), "probability": f(w.probability)}
                          for w in (s.words or [])]
        out.append(d)
    return {"text": "".join(s["text"] for s in out), "segments": out, "language": info.language}


def transcribe(audio, model=None, choice="auto", faster=None, **opts):
    """opts as mlx_whisper.transcribe: language, initial_prompt, word_timestamps, condition_on_previous_text, temperature,
    no_speech_threshold, hallucination_silence_threshold. `faster` overrides the faster-whisper model name."""
    b = backend(choice)
    if b == "mlx":
        import mlx_whisper
        return mlx_whisper.transcribe(audio, path_or_hf_repo=model or MLX_DEFAULT, **opts)
    if b != "faster-whisper":
        raise SystemExit(f"unknown transcribe.backend {b!r} (auto | mlx | faster-whisper)")
    words = bool(opts.pop("word_timestamps", False))
    kw = {k: opts[k] for k in ("language", "initial_prompt", "condition_on_previous_text", "temperature", "no_speech_threshold",
                                "hallucination_silence_threshold") if opts.get(k) is not None}
    name = faster or faster_model(model)
    m, dev = _load(name, _device())
    try:
        return _run(m, audio, words, kw)
    except RuntimeError as e:                                # e.g. a cuBLAS library missing, found only at the first sentence
        if dev != "cuda" or FORCED == "cuda":
            raise
        print(f"asr: the graphics card failed ({str(e)[:120]}): starting again on the processor (slower)", flush=True)
        return _run(_load(name, "cpu")[0], audio, words, kw)
