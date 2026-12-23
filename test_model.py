"""The font must make the same serial-comma call as the learned patterns run in Python. Usage: test_model.py cases.json"""
import json, re, sys
from marks import Font
F = Font(); R = json.load(open("comma_rules.json")); ART = set("a an the our my your their his her its".split()); roles = set(R["roles"])
W = r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*"
def model(t):
    out = set()
    for m in re.finditer(rf"(?<![A-Za-z0-9'’-])(?=({W}), ((?:{W} ){{0,2}}{W}) (and|or) ({W})(.?))", t):
        pre, item, nxt, aft = m[1], m[2].split(), m[4], m[5]; f = item[0]; L = item[-1]
        if max(map(len, [pre, nxt, *item])) > 14 or f.lower() in roles: continue
        chain = re.search(rf", (?:{W} ){{0,2}}$", t[:m.start()]); w = re.search(rf", (?:{W} )*$", t[:m.start()])
        if chain and any(len(x) > 14 for x in chain[0][2:].split()): continue
        kind = lambda x: "art" if x.lower() in ART else "cap" if x[0].isupper() else "low"
        s = L.endswith("s") and len(L) > 1; one = len(item) == 1; k = kind(f)
        hit = (one and k == "low" and s) or (one and not s and aft in tuple('.,:)?!;—”"')) or (one and aft == "" and not s) or (chain and k == "cap" and pre[0].isupper()) \
            or (one and k == "low" and pre.endswith("ing") and len(pre) > 3) or (len(item) == 2 and k == "art" and nxt.lower() in ART)
        if hit: out.add(m.end(1) + 2 + len(m[2]))
    return out
P = json.load(open(sys.argv[1])); cand = agree = marks = 0; bad = []
for t in P:
    a = model(t); b = {i for i, j, k, x in F.marks(t) if k == "comma"}; marks += len(a); cand += 1; agree += a == b
    if a != b: bad.append((sorted(a ^ b), a > b, [t[max(0, i - 45):i + 20] for i in sorted(a ^ b)][:2]))
print(f"{agree}/{cand} paragraphs identical, {marks} commas marked"); [print("  ", x) for x in bad[:12]]; sys.exit(bool(bad))
