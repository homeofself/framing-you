"""The layers and the XML (the export step), with one correction: no thin white line over the hair where a half screen ends.

The layer of the head faded out over the same 4 rows as the paper under it, so a quarter of the white paper came through the hair there (only in the
XML, the MP4 never had it). The head stays whole down to the end of those rows: speaker + paper + head is then the frame of the MP4 again.
    .venv/bin/python profiles/me/serie_ai/straturi.py projects/video6        after ./fyem run … --to render"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); ENGINE = os.path.join(ROOT, "engine")
if os.environ.get("STRATURI") == "half":           # the patched part, also in its worker processes (they import this file again)
    sys.path.insert(0, ENGINE); import export_half as E
    def head(w, rgb, alpha): return rgb, alpha * (E.edge(int(w["cut"])) > 0)
    E.head = head
    if __name__ == "__main__": E.main()
elif __name__ == "__main__":
    p = os.path.abspath(sys.argv[1]); env = dict(os.environ, FYEM_PROJECT=p, PYTHONPATH=ENGINE + os.pathsep + os.environ.get("PYTHONPATH", "")); cwd = os.path.join(p, "work")
    for c, e in ((os.path.join(ENGINE, "export_layers.py"), {}), (os.path.abspath(__file__), {"STRATURI": "half"}), (os.path.join(ENGINE, "export_xml.py"), {})):
        r = subprocess.run([sys.executable, c], cwd=cwd, env=dict(env, **e))
        if r.returncode: raise SystemExit(f"{os.path.basename(c)}: exit {r.returncode}")
