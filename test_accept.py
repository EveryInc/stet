"""Accepting fixes: the page's code, fed the font's read-out, must give the font's own clean copy. Optional: a JSON list of paragraphs, a count."""
import sys, json, subprocess, random
import uharfbuzz as hb
from marks import Font
from make_page import PARAS
from test_clean import CASES, clean
F = Font(); READ = json.load(open("dist/read-Regular.json")); WJ = "\u2060"
def widths(t, **k):
    b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(F.f, b, {"calt": True, **k}); w = [0] * len(t)
    for g, p in zip(b.glyph_infos, b.glyph_positions): w[g.cluster] += p.x_advance
    return w
def run(texts, strict=False):
    k = {"ss02": True} if strict else {}
    rows = [dict(t=t, codes=[w // 10 for w in widths(t, ss08=True, **k)], clean=clean(t)) for t in texts]
    return json.loads(subprocess.run(["node", "test_accept.js"], input=json.dumps(dict(READ=READ, rows=rows)), capture_output=True, text=True, check=True).stdout)
P = PARAS + list(CASES)
if len(sys.argv) > 1:
    D = [t for t in json.load(open(sys.argv[1])) if all(31 < ord(c) < 0x2100 for c in t)]; random.seed(1); P += random.sample(D, min(len(D), int(sys.argv[2])))
show = len(sys.argv) < 2; res = run(P); bad = [(t, r) for t, r in zip(P, res) if not r["same"]]
print(len(P), "paragraphs,", sum(r["red"] for r in res), "fixes,", sum(r["blue"] for r in res), "questions;", len(bad), "differ from the clean copy")
if show: [print("  ", r["got"][:150], "\n   want", clean(t)[:150]) for t, r in bad[:8]]
sc = [(sum(widths(t, ss06=True)) // 120, r["red"] + r["blue"]) for t, r in zip(P, res)]; print(sum(a != b for a, b in sc), "disagree with the score")
# letting one mark stand must clear that mark and leave the others (the loop is standIn in accept.js)
jobs = [dict(t=t[:m["at"]] + WJ + t[m["at"]:], a=m["a"], z=m["z"] + 1, kind=m["kind"], want=[x["kind"] for j, x in enumerate(r["marks"]) if j != i]) for t, r in zip(P, res) for i, m in enumerate(r["marks"])]
live = jobs
for n in range(5):
    again = []
    for J, r in zip(live, run([J["t"] for J in live])):
        J["now"] = [x["kind"] for x in r["marks"]]; x = next((x for x in r["marks"] if x["a"] >= J["a"] and x["z"] <= J["z"] and (n or x["kind"] == J["kind"])), None); J["stuck"] = bool(x)
        if x: J["t"] = J["t"][:x["at"]] + WJ + J["t"][x["at"]:]; J["z"] += 1; again.append(J)
    live = again
    if not live: break
stuck = [J for J in jobs if J["stuck"]]; off = [J for J in jobs if J["now"] != J["want"] and not J["stuck"]]
print(len(jobs), "marks left to stand,", len(stuck), "still marked,", len(off), "changed another mark")
if show: [print("  ", J["t"].replace(WJ, "|")[:160], J["now"], J["want"]) for J in (stuck + off)[:6]]
# accept again until nothing is left
cur, n = [r["got"] for r in res], 1
while n < 6:
    q = run(cur); left = sum(x["red"] for x in q)
    if not left: break
    if show: print("   round", n + 1, [(x["edit"], c[max(0, x["a"] - 20):x["z"] + 10]) for c, r in zip(cur, q) for x in r["marks"] if x["kind"] not in ("ask", "comma")][:6])
    cur = [x["got"] for x in q]; n += 1
print("no fixes left after", n, "rounds" if n < 6 else "rounds: NOT SETTLED")
sys.exit(bool(bad or stuck or n == 6 or any(a != b for a, b in sc)))
