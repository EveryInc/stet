import json, sys, collections
from marks import Font
F = Font(); A = json.load(open(sys.argv[1])); c = collections.Counter(); w = 0; ser = 0; ex = collections.defaultdict(list)
for n, ps in A.items():
    for p in ps:
        w += len(p.split())
        for a, b, k, t in F.marks(p): c[k] += 1; ex[k].append(p[max(0, a-28):a] + "[" + t + "]" + p[b:b+22])
        s = [m for m in F.marks(p, True) if m[2] == "comma"]; ser += len(s)
        for a, b, k, t in s: ex["comma"].append(p[max(0, a-35):b+18])
print(w, "words", dict(c), "serial-comma", ser)
for k in ex:
    print("==", k); [print("  ", e) for e in ex[k][:45]]
