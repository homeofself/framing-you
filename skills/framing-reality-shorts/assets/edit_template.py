"""<Video name>: <what it is about>. What appears when; every time comes from a spoken word. The shared moves: profiles/me/serie_ai/kit.py; the reasons: decisions.md."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../profiles/me/serie_ai"))
from kit import *

# --- the hook: them alone for 1-2 s, then the subject on its word (inside the first 3 s) ---
hook(T("subject"))
show(T("subject"), stop(T("subject")), [photo("01_*", (0.5, 0.45, 1.0), name="the subject")])

# --- only in an episode of „Părțile bune ale AI-ului”: the card, from the cut before „Bine” to the cut after the number ---
# c = J(T("Bine")); d = stop(T("episodul"))
# show(T("subject"), c - BURN, [photo(...)])            # this one in place of the show above
# card(c, d, 10)

# --- the body: pictures and the person by turns; half a screen, then a card on paper, then half a screen again ---
# push(a, stop(a), 1.12)                                  # the first plain sentence
# light(J(T("word")))                                     # once: where the explanation begins
# show(T("word"), stop(T("word")), [photo("02_*", name="..."), shot("clip", 3.0, 5.0, at=T("other"), name="...")], paper=True)
# show(J(T("word")), stop(T("figure")), [photo("03_*", name="...")], draw=number("256", T("figure") - 0.05, (40, 70), 210))
# word(J(T("word")), stop(T("word")), "ideea")            # 0-2 in a video

# t = T("word"); fit(t, t + 0.3, "marker_line", "underlined")      # only when something is written or underlined on screen: its sound, very quiet and as long as the drawing

# --- the end: 2 pictures or more in the last 15 s, then them alone ---
# next_episode(T("follow"), END, 11)                      # only in the series
finish()
