"""Rhythm check (engine/rhythm.py): the zoom shapes, snapping to cuts, the spacing rules, and the defaults.yaml block.
Run: .venv/bin/python setup/test_rhythm.py"""
import os, sys, yaml
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "engine"))
import rhythm as RH
cfg = yaml.safe_load(open(os.path.join(R, "engine", "defaults.yaml")))["rhythm"]
assert cfg["key_zoom"] == "none" and set(RH.DEFAULTS) <= set(cfg), "defaults.yaml must carry the rhythm block"
ideas = [{"t0": 4.1, "t1": 7.0}, {"t0": 7.5, "t1": 9.0}, {"t0": 12.0, "t1": 12.3}, {"t0": 20.0, "t1": 23.0}]
cuts = [4.0, 7.1, 20.2]
assert RH.plan(ideas, "none", cuts, cfg) == ([], []) and RH.plan(ideas, None, cuts, cfg) == ([], [])
z, d = RH.plan(ideas, "punch_in", cuts, cfg)
assert z == [(4.0, 7.1, 1.08, 1.08), (20.2, 23.0, 1.08, 1.08)], z          # lands on the cuts, a hard step
assert [x[1] for x in d] == ["less than 1.5 s after the previous zoom", "shorter than 0.6 s"], d
z, _ = RH.plan(ideas, "push_in", cuts, cfg)
assert z[0] == (4.1, 7.1, 1.0, 1.03)                                          # slow push, ends on the cut: no ease back
assert any(a >= 23.0 and s0 > s1 for a, _, s0, s1 in z)                       # the last idea has no cut near its end: it eases back
assert max(max(x[2], x[3]) for x in z) <= 1.0301
z, _ = RH.plan([{"t0": 1.0, "t1": 5.0}], "push_return", [], cfg)
assert abs(z[0][2] - 1.0) < 1e-9 and abs(max(x[3] for x in z) - 1.06) < 1e-9 and abs(z[-1][3] - 1.0) < 1e-9
assert all(a[1] == b[0] for a, b in zip(z, z[1:])), "pieces must join"
z, d = RH.plan([{"t0": 1.0, "t1": 20.0}], "punch_in", [], cfg); assert z == [(1.0, 6.0, 1.08, 1.08)]        # held at most punch_max
try: RH.plan(ideas, "spin", cuts, cfg); raise SystemExit("bad mode accepted")
except ValueError: pass
RH.IDEAS[:] = [{"t0": 1.0, "t1": 3.0, "note": "a"}, {"t0": 5.0, "t1": 7.0, "note": "b"}]
import tempfile; p = os.path.join(tempfile.mkdtemp(), "k.json"); dr = RH.save([(6.0, 6.5)], p)
assert [i["note"] for i in RH.load(p)] == ["a"] and dr[0][0]["note"] == "b"
print("rhythm OK")
