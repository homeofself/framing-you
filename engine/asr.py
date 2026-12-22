"""Speech recognition with one interface on every computer.

backend (style key `transcribe.backend`, default auto):
  mlx             mlx-whisper (Apple Silicon). auto picks it on a Mac with Apple Silicon: the same call as before, so the owner's
                  transcripts don't change.
  faster-whisper  CTranslate2 (Windows, Linux, Intel Macs): CUDA float16 when an NVIDIA card works, else the processor in int8.

transcribe() returns the same shape whichever backend runs: {"text", "language", "segments": [{"id", "seek", "start", "end", "text",
"tokens", "temperature", "avg_logprob", "compression_ratio", "no_speech_prob", ["words": [{"word", "start", "end", "probability"}]]}]}.
Word timing for the edit comes from the CTC aligner (align_auto.py) either way. A block that lost its diacritics gets them back."""
import difflib, os, platform, re, sys, unicodedata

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


def _transcribe(audio, model=None, choice="auto", faster=None, **opts):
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


# ---- lost diacritics. Whisper sometimes writes a whole 30 s block of Romanian without them ("saptamana", "Si"), mostly in short clips,
# and the captions would show it. `sure` = spellings that are only ever a stripped word (never "sa", "ca", "la": those are real words).
DIACRITICS = {"ro": {
    "letters": "ăâîșțşţ",
    "sure": set("si in intr dintr printr asa pana fara cand daca stiu inainte inca fiindca astazi dupa saptamana facut tara".split()),
    "prompt": "Transcriere corectă în limba română, cu diacritice: ă, â, î, ș, ț. Și, să, că, în, așa, până, fără, când, dacă, știu, săptămână, făcut, față, înainte.",
}}


def _plain(t):
    t = unicodedata.normalize("NFD", t.lower())
    return re.sub(r"[^a-z0-9]+", "", "".join(c for c in t if not unicodedata.combining(c)))


def lost_diacritics(text, lang):
    """True when a text in this language was written without any of its diacritics (and holds words that need them)"""
    d = DIACRITICS.get(lang)
    if not d or any(c in d["letters"] for c in text.lower()): return False
    return any(_plain(t) in d["sure"] for t in re.split(r"[\s\-]+", text))


def _respell(old, new):
    """the tokens of `old` with the spelling of `new` wherever both are the same word; nothing is added, removed or moved"""
    out = list(old); a, b = [_plain(t) for t in old], [_plain(t) for t in new]
    for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(n):
            if not a[i + k]: continue
            o, w = re.fullmatch(r"(\W*)(.*?)(\W*)", old[i + k], re.S), re.fullmatch(r"(\W*)(.*?)(\W*)", new[j + k], re.S)[2]
            if w[:1].isupper() != o[2][:1].isupper(): w = (w[:1].upper() if o[2][:1].isupper() else w[:1].lower()) + w[1:]
            out[i + k] = o[1] + w + o[3]                         # the old punctuation and capital, the new letters
    return out


def restore_diacritics(r, audio, run):
    """transcribes again, with a hint, only the blocks that lost their diacritics; takes the letters from it, keeps words and times"""
    lang = r.get("language"); d = DIACRITICS.get(lang); segs = r.get("segments") or []
    if not d or not segs: return r
    seeks = sorted({s["seek"] for s in segs}); changed = False
    for n, seek in enumerate(seeks):
        block = [s for s in segs if s["seek"] == seek]
        if not lost_diacritics(" ".join(s["text"] for s in block), lang): continue
        import soundfile as sf
        info = sf.info(audio)
        if info.samplerate != 16000: continue                    # both backends take 16 kHz samples (our wavs are)
        t0 = seek / 100.0; t1 = seeks[n + 1] / 100.0 if n + 1 < len(seeks) else t0 + 30.0
        x, _ = sf.read(audio, start=int(t0 * 16000), stop=min(info.frames, int(t1 * 16000)), dtype="float32", always_2d=True)
        new = run(x.mean(1), language=lang, initial_prompt=d["prompt"])["text"].split()
        flat = _respell([t for s in block for t in s["text"].split(" ")], new); k = 0      # the block as one text, then shared out again
        for s in block: m = len(s["text"].split(" ")); s["text"] = " ".join(flat[k:k + m]); k += m
        words = [w for s in block for w in s.get("words") or []]
        for w, t in zip(words, _respell([w["word"] for w in words], new)): w["word"] = t
        ok = not lost_diacritics(" ".join(s["text"] for s in block), lang); changed = True
        print(f"asr: {t0:.0f}-{t1:.0f} s came back without diacritics: " + ("spelling restored" if ok else "could not restore it, check the captions"), flush=True)
    if changed: r["text"] = "".join(s["text"] for s in segs)
    return r


def transcribe(audio, model=None, choice="auto", faster=None, **opts):
    """the transcript (see _transcribe), with the diacritics back where the model dropped them; anything else is returned untouched"""
    r = _transcribe(audio, model=model, choice=choice, faster=faster, **opts)
    keep = {k: v for k, v in opts.items() if k not in ("language", "initial_prompt")}      # the same settings: without them the model may invent a sentence
    return restore_diacritics(r, audio, lambda x, **kw: _transcribe(x, model=model, choice=choice, faster=faster, **keep, **kw))
