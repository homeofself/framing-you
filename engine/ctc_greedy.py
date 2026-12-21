"""greedy CTC decode (MMS_FA, romanised letters) of a window: usage ctc_greedy.py t0 t1"""
import sys, torch, torchaudio, soundfile as sf
B = torchaudio.pipelines.MMS_FA; model = B.get_model(with_star=False).eval(); lab = B.get_labels(star=None)
y, sr = sf.read("clean16.wav", dtype="float32")
for a, b in zip(sys.argv[1::2], sys.argv[2::2]):
    seg = torch.from_numpy(y[int(float(a) * sr):int(float(b) * sr)])[None]
    with torch.inference_mode(): em, _ = model(seg)
    ids = em[0].argmax(-1).tolist(); out = []; prev = None
    for i in ids:
        if i != prev and i != 0: out.append(lab[i])
        prev = i
    print(a, b, "".join(out).replace("|", " "))
