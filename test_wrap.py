"""Break each paragraph at every place a line could wrap, and compare its marks with the unbroken paragraph."""
import sys, json, random, re, functools
from marks import Font
import glue
F = Font()
def M(t, **k):
    return {(c, "note" if n.startswith("note") else n[-2:] if n[-2:] in (".s", ".q", ".c", ".i", ".g") else n) for c, n in F.shape(t, **k) if n.startswith("note") or n == "thousand" or n[-2:] in (".s", ".q", ".c", ".i", ".g")}
def run(paras, on, col=10**6, show=0):
    breaks = bad = 0; ex = []
    for p in paras:
        whole = M(p); g = glue.glue(p, col, lambda t, i: (i, ".i") in whole) if on else p
        assert glue.plain(g) == p and M(g) == whole, ("gluing changed the marks", p[:80], M(g) ^ whole)
        for i, c in enumerate(g):
            if c not in " \u2005-/—" or i + 1 == len(g) or g[i + 1] in " \u00a0": continue
            breaks += 1; got = M(g[:i + 1]) | {(a + i + 1, b) for a, b in M(g[i + 1:])}
            if got != whole:
                bad += 1
                if len(ex) < show: ex.append((p[max(0, i - 30):i] + "⏎" + p[i + 1:i + 30], sorted(got ^ whole)[:4]))
    return breaks, bad, ex
if __name__ == "__main__":
    import make_page
    T = make_page.PARAS
    if len(sys.argv) > 1:
        d = json.load(open(sys.argv[1])); d = d if isinstance(d, list) else [x for v in d.values() for x in v]
        d = [x if isinstance(x, str) else next(y for y in x if isinstance(y, str) and " " in y) for x in d]
        d = [p for x in d for p in x.split("\n") if 40 < len(p) < 900 and glue.plain(p) == p]
        random.seed(int(sys.argv[3]) if len(sys.argv) > 3 else 1); T = random.sample(d, min(len(d), int(sys.argv[2]) if len(sys.argv) > 2 else 300))
    for on in (False, True): b, x, ex = run(T, on, show=25); print("glued" if on else "before", f"{len(T)} paragraphs, {b} possible breaks, {x} change the marks")
    for e in ex: print("  ", *e)
