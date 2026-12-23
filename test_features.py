"""Switches, strictness, score, long strokes, and Newsreader's own features. STET_FONT picks the font file."""
import uharfbuzz as hb, sys, collections
from marks import Font
F = Font(); bad = 0
def ok(c, *m):
    global bad
    if not c: bad += 1; print("FAIL", *m)
def adv(t, font=F, **k):
    b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(font.f, b, {"calt": True, **k}); return [(font.f.glyph_to_string(g.codepoint), p.x_advance) for g, p in zip(b.glyph_infos, b.glyph_positions)]
ink = lambda t, font=F, **k: [n for _, n in font.shape(t, **k) if n.startswith(("note", "cut", "cap", "ask", "thousand")) or n[-2:] in (".s", ".q", ".c", ".i", ".g", ".u")]
# one sentence per rule group; its switch must clear it and no other switch may touch it
G = {1: "We utilize it in order to win. It turns out that it works.", 2: "It grew 40% in 6 weeks to 10k users by 9pm in the 1990's, over 25000 people.", 3: "A co-founder of a newly-launched health care firm.", 4: "Read compound engineering on Github and Twitter.",
     5: "She met our Head of Growth and a Product Manager.", 6: "If stuck, he or she can ask his or her editor.", 7: "It was fast - very fast ! We ship docs & code — the the end.", 8: "They read docs, guides and tools.", 9: "It actually helps, and it is sort of a mess."}
for k, t in G.items():
    base = ink(t); ok(base, k, "no marks at all")
    for j in G:
        got = ink(t, **{f"cv{j:02d}": True})
        if j == k: ok(not got, f"cv{j:02d} left", got, "in", t)
        else: ok(got == base, f"cv{j:02d} changed", t)
    ok(sum(a for _, a in adv(t, **{f"cv{k:02d}": True})) - sum(a for _, a in adv(t, calt=False)) == 0, "switch", k, "changes the width")
# neighbours from two groups: only one goes
ok([n for n in ink("Hi folks!", cv07=True) if n.startswith("note")] == [n for n in ink("Hi folks") if n.startswith("note")], "folks! with punctuation off")
ok(not [n for n in ink("Hi folks!", cv01=True) if n[0] == "f"], "folks! with wording off")
# strictness axis against the features it stands for
T = " ".join(G.values()) + " It is just very good."
for v, feats in ((0, dict(cv01=True, cv09=True, ss03=True)), (30, dict(ss03=True)), (50, {}), (100, dict(ss02=True))):
    ok(Font(STRC=v).shape(T) == F.shape(T, **feats), "strictness", v)
# the score: one step per mark
N = {"We utilize it in order to win.": (2, 0), "The thing is, it works.": (1, 0), "Docs — here": (1, 0), "docs - here": (1, 0), "Hi folks!": (2, 0), "It grew 40% in 6 weeks": (2, 0), "over 25000 people": (2, 0), "the the end": (1, 0), "in the 1990's.": (1, 0),
     "docs, guides and tools": (0, 1), "It actually helps": (0, 1), "a newly-launched site": (1, 0), "code , writes": (1, 0), "nothing here": (0, 0), 'demos", she': (1, 0), "**bold** # [^1] {x}": (0, 0)}
for t, want in N.items():
    a = adv(t, ss06=True); c = collections.Counter(n for n, _ in a); got = c["segr"], c["segb"]
    ok(got == want and sum(w for _, w in a) == 120 * sum(got), "score", t, got, "want", want, [x for x in a if x[1] and not x[0].startswith("seg")])
# one stroke per phrase, as wide as the phrase
for t, p in (("we go in order to win", "in order to"), ("we utilize it", "utilize"), ("so due to the fact that it", "due to the fact that")):
    a = adv(t, ss07=True); s = [n for n, _ in a if n.startswith("stroke")]; w = sum(x for _, x in adv(p, calt=False))
    ok(len(s) == 1 and abs(int(s[0][6:]) - w) <= 12 and not any(n.endswith(".s") for n, _ in a), "stroke", p, s, w)
# base features leave marked letters alone
ok("fi" in [n for n, _ in adv("first five", liga=True)] and "fi" not in [n for n, _ in adv("we figure out it", liga=True)], "ligatures", adv("first", liga=True))
ok(all(".lf" in n for n, _ in adv("2024", pnum=True)), "proportional figures", adv("2024", pnum=True)); ok(all(n.endswith(".sup") for n, _ in adv("12", sups=True)), "superscripts")
print(len(G) ** 2 + len(N) + 15, "checks,", bad, "failed"); sys.exit(bad > 0)
