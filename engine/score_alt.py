"""compare candidate transcriptions of a window by CTC forced-alignment score (MMS_FA): usage score_alt.py t0 t1 "cand 1" "cand 2" ..."""
import sys, unicodedata, torch, torchaudio, soundfile as sf
B = torchaudio.pipelines.MMS_FA; model = B.get_model(with_star=False).eval(); lab = B.get_labels(star=None); d = {c: i for i, c in enumerate(lab)}
y, sr = sf.read("clean16.wav", dtype="float32"); t0, t1 = float(sys.argv[1]), float(sys.argv[2])
with torch.inference_mode(): em, _ = model(torch.from_numpy(y[int(t0 * sr):int(t1 * sr)])[None])
em = torch.log_softmax(em, -1)
def roman(s): s = unicodedata.normalize("NFD", s.lower()); return "".join(c for c in s.replace(" ", "|").replace("-", "|") if c in d)
for cand in sys.argv[3:]:
    toks = [d[c] for c in roman(cand)]
    ali, sc = torchaudio.functional.forced_align(em, torch.tensor([toks], dtype=torch.int32), blank=0)
    print(f"{float(sc.sum()) / len(toks):7.3f}  {cand}")
