"""Caption lines that break where the meaning does (style key `captions.break_by: meaning`, phrase mode; off by default).

Every way of cutting the words into lines gets a cost and the cheapest wins: a line never ends on a word that leans on the next one
("și", "de", "the"; the `glue:` list of engine/lang/<code>.yaml), never leaves a lonely word behind, stays up long enough to be
read, and breaks at commas, pauses and sentence ends when it can. captions.py calls lines()."""
import re

END = re.compile(r"[.?!…][\"”’)]*$"); COMMA = re.compile(r"[,;:–—][\"”’)]*$")
MIN_S = 0.8          # a line that stays up less than this is hard to read


def _key(w): return re.sub(r"^\W+|\W+$", "", w.lower())


def lines(words, max_chars, max_words=99, pause=0.5, glue=(), fits=None, keep=(), marks=False):
    """words = [{w, s, e}] -> [(first, last)] indexes, last included. fits(text) = the text is not too wide for the frame;
    keep = indexes i that must stay on the same line as i + 1 (project.yaml `groups`);
    marks = no comma, full stop or other mark ever stands inside a line, and a word stands alone mostly next to one (captions.break_at_marks)"""
    n = len(words); glue = set(glue); keep = set(keep)
    if not n: return []
    leans = [_key(w["w"]) in glue or _key(w["w"]).split("-")[-1] in glue and "-" in _key(w["w"]) for w in words]
    gap = [words[i + 1]["s"] - words[i]["e"] if i + 1 < n else 9.0 for i in range(n)]
    stop = [bool(END.search(w["w"])) for w in words]; comma = [bool(COMMA.search(w["w"])) for w in words]

    def cost(i, j):
        text = " ".join(w["w"] for w in words[i:j + 1])
        if j > i and (len(text) > max_chars or j - i + 1 > max_words or (fits and not fits(text))): return None
        if marks and any(stop[k] or comma[k] for k in range(i, j)): return None
        c = 0.0
        for k in range(i, j):                                    # what the line runs across
            c += 40 if gap[k] > pause else 12 if stop[k] else 0
            if comma[k] and not stop[k]:                         # "… | nou, o pisică": one word left over from the clause before (or taken from the next)
                left = k == i and not (i == 0 or stop[i - 1] or comma[i - 1] or gap[i - 1] > pause)
                right = k == j - 1 and not (stop[j] or comma[j] or gap[j] > pause)
                c += 8 if left or right else 1.5
        if j < n - 1:                                            # how good the break after it is
            if j in keep: c += 60
            if not (stop[j] or gap[j] > pause):
                c += 0 if comma[j] else 9 if leans[j] else 1.5 if leans[j + 1] or gap[j] > 0.25 else 3.5
        whole = (i == 0 or stop[i - 1] or gap[i - 1] > pause) and (stop[j] or gap[j] > pause)      # a sentence of its own
        if i == j and not whole: c += 5 if not marks or i == 0 or stop[i - 1] or comma[i - 1] or stop[j] or comma[j] else 11
        up = (words[j + 1]["s"] if j + 1 < n and gap[j] <= pause else words[j]["e"] + min(gap[j], 0.4)) - words[i]["s"]
        if up < MIN_S: c += (MIN_S - up) * 16
        return c + 2.0 * (1 - min(1.0, len(text) / max_chars)) ** 2 + 0.6

    best = [(0.0, -1)] + [None] * n
    for j in range(n):
        for i in range(j, -1, -1):
            c = cost(i, j)
            if c is None: break
            t = best[i][0] + c
            if best[j + 1] is None or t < best[j + 1][0]: best[j + 1] = (t, i)
    out, j = [], n
    while j > 0: i = best[j][1]; out.append((i, j - 1)); j = i
    return out[::-1]


def sentence(words, a, b, pause=0.5):
    """True when words a..b are a whole sentence (or a stretch between two pauses), so the line can be left out without breaking one"""
    edge = lambda i: i < 0 or i >= len(words) - 1 or bool(END.search(words[i]["w"])) or words[i + 1]["s"] - words[i]["e"] > pause
    return edge(a - 1) and edge(b)
