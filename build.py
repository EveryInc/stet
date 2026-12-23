"""Compile rules.py into an OpenType color font. No script runs when the font is used."""
import sys, string, collections, pathlib, json, math, random
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.otlLib.builder import buildStatTable
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
import rules

pathlib.Path("dist").mkdir(exist_ok=True)
NAME = sys.argv[1] if len(sys.argv) > 1 else "Stet"
STYLE = sys.argv[2] if len(sys.argv) > 2 else "Regular"
SRC = f"source/Newsreader-{STYLE}.ttf"
f = TTFont(SRC, recalcTimestamp=False)
for t in f["cmap"].tables:
    if t.isUnicode(): 
        for a, b in ((0xa0, 0x20), (0x2420, 0x20), (0x2421, 0x2014), (0x2422, 0x2013), (0x2011, 0x2d), (0x2215, 0x2f)): t.cmap[a] = t.cmap[b]      # to every rule, the no-break forms are a space, a hyphen, and a slash. U+2420 to U+2422 are a space and two dashes to measure with: Safari ignores the font's width for real spaces, and measures each side of a dash on its own
cmap = f.getBestCmap(); glyf = f["glyf"]; hmtx = f["hmtx"]
CH = string.ascii_letters + string.digits + " .,;:!?'\"()&%$/-–—‘’“”\u00a0"
base = {c: cmap[ord(c)] for c in CH if ord(c) in cmap}
names = sorted(set(base.values()))
adv = lambda g: hmtx[g][0]
width = lambda s: sum(adv(base[c]) for c in s)
span = lambda s: width(s) + sum(kern[base[a]].get(base[b], 0) for a, b in zip(s, s[1:]))   # as set, with kerning

# ---- kerning: measure the original font, then re-emit it for plain and marked glyphs
face = hb.Face(hb.Blob.from_file_path(SRC)); hbf = hb.Font(face)
def advances(s):
    b = hb.Buffer(); b.add_str(s); b.guess_segment_properties()
    hb.shape(hbf, b, {"liga": False}); return b.glyph_positions[0].x_advance
kern = collections.defaultdict(dict); seen = set()
for a in base:
    for b in base:
        k = base[a], base[b]
        if k in seen or "\u00a0" in (a, b): continue
        seen.add(k); v = advances(a + b) - adv(base[a])
        if v: kern[k[0]][k[1]] = v
kept = collections.defaultdict(dict)
for rec in f["GSUB"].table.FeatureList.FeatureRecord:
    for i in rec.Feature.LookupListIndex:
        for sub in f["GSUB"].table.LookupList.Lookup[i].SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if rec.FeatureTag == "pnum" and hasattr(sub, "mapping"): kept["pnum"].update({a: b for a, b in sub.mapping.items() if a in names})
            if rec.FeatureTag == "liga" and hasattr(sub, "ligatures"): kept["liga"].update({(a, *l.Component): l.LigGlyph for a, ls in sub.ligatures.items() for l in ls})
for t in ("GSUB", "GPOS", "GDEF", "STAT"):
    if t in f: del f[t]

# ---- marked glyphs
RED, BLUE, REDWASH, BLUEWASH, FG = 0, 1, 2, 3, 0xFFFF
layers = {}
def add(name, pen, w):
    glyf[name] = g = pen.glyph(); g.recalcBounds(glyf); hmtx[name] = (w, g.xMin)
def rect(p, x0, y0, x1, y1):
    p.moveTo((x0, y0)); p.lineTo((x0, y1)); p.lineTo((x1, y1)); p.lineTo((x1, y0)); p.closePath()
def variant(g, suffix, draw, colour, keep=True):
    w = adv(g); p = TTGlyphPen(None); draw(p, w); mark = f"{g}.{suffix}mark"; add(mark, p, w)
    p = TTGlyphPen(glyf); ink = keep and glyf[g].numberOfContours != 0
    if ink: p.addComponent(g, (1, 0, 0, 1, 0, 0))
    p.addComponent(mark, (1, 0, 0, 1, 0, 0)); add(f"{g}.{suffix}", p, w)
    layers[f"{g}.{suffix}"] = ([(g, FG)] if ink else []) + [(mark, colour)]
def strike(p, w): rect(p, -14, 380, w + 14, 462)
def dots(p, w):
    n = max(1, round(w / 190)); s = w / n
    for i in range(n):
        c = s * (i + .5); rect(p, round(c - 48), -330, round(c + 48), -234)
# ---- two more looks for the same marks, chosen with a stylistic set
def ribbon(p, x0, x1, top, bottom, step):
    """a smooth stroke between two edges; every glyph starts and ends at the same height, so strokes join up"""
    n = max(2, round((x1 - x0) / step)); xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    p.moveTo((round(x0), round(top(0)))); p.qCurveTo(*[(round(x), round(top(i / n))) for i, x in enumerate(xs)][1:]); p.lineTo((round(x1), round(bottom(1))))
    p.qCurveTo(*[(round(x), round(bottom(i / n))) for i, x in enumerate(xs)][::-1][1:]); p.closePath()
def hand(seed, left=0, right=0):
    """a quick double stroke: two loose lines that wander inside each letter but meet the next letter exactly"""
    def draw(p, w):
        R = random.Random(f"{seed}{w}")
        for y, thick, reach in ((505, 50, 1), (315, 40, .55)):
            a, c, t = R.uniform(35, 80) * R.choice((-1, 1)), R.uniform(-30, 30), R.uniform(-16, 14)
            lift = lambda u: (70 * (1 - u) ** 2 if left else 0) - (95 * u ** 2 if right else 0)
            mid = lambda u: y + a * math.sin(math.pi * u) + c * math.sin(2 * math.pi * u) + lift(u)
            half = lambda u: thick + t * math.sin(math.pi * u) - (thick * .75 * max(0, 1 - u * 3) if left else 0) - (thick * .8 * max(0, u * 3 - 2) if right else 0)
            ribbon(p, -left * reach - (0 if left else 6), w + right * reach + (0 if right else 6), lambda u: mid(u) + half(u), lambda u: mid(u) - half(u), 110)
    return draw
def squiggle(p, w):
    k = max(1, round(w / 250)); y = lambda u: -285 + 48 * math.sin(2 * math.pi * k * u)
    ribbon(p, -4, w + 4, lambda u: y(u) + 32, lambda u: y(u) - 32, max(1, w) / k / 8)
def wash(g, suffix, colour):
    """highlighter: a pale block painted under the letter"""
    variant(g, suffix, lambda p, w: rect(p, 0, -330, w + 10, 1330), colour); layers[f"{g}.{suffix}"].reverse()
HAND = {"h0": hand("start", left=130), "h1": hand("a"), "h2": hand("b"), "h9": hand("end", right=150)}
# paint plain glyphs as color glyphs too, or Chrome renders marked words bolder than the rest
for g in names:
    if glyf[g].numberOfContours: layers[g] = [(g, FG)]
    variant(g, "s", strike, RED); variant(g, "q", dots, BLUE)
    for s, d in HAND.items(): variant(g, s, d, RED)
    for s in "zu":      # z: struck, but the line is one long stroke drawn by the end glyph (ss07). u: about to be unmarked
        q = TTGlyphPen(glyf)
        if glyf[g].numberOfContours and s == "z": q.addComponent(g, (1, 0, 0, 1, 0, 0)); layers[f"{g}.z"] = [(g, FG)]
        add(f"{g}.{s}", q, adv(g))
    variant(g, "w", squiggle, BLUE); wash(g, "m", REDWASH); wash(g, "n", BLUEWASH)
# the proofreader's close-up mark: an arc over and under the space
def close(p, w):
    for y, d in ((900, 1), (-120, -1)):
        a, b = -120, w + 120; m = (a + b) / 2
        p.moveTo((a, y)); p.qCurveTo((m, y + d * 330), (b, y)); p.lineTo((b, y + d * 80)) if 0 else None
        p.qCurveTo((m, y + d * 190), (a, y)); p.closePath()
sp = base[" "]; variant(sp, "c", close, RED)
# caret for a missing comma
def caret(p, w):
    m = w / 2
    p.moveTo((round(m - 190), -420)); p.lineTo((round(m), -60)); p.lineTo((round(m + 190), -420))
    p.lineTo((round(m + 100), -420)); p.lineTo((round(m), -230)); p.lineTo((round(m - 100), -420)); p.closePath()
variant(sp, "i", caret, BLUE)
def bar(p, w): rect(p, w / 2 - 41, -250, w / 2 + 41, 1250)
variant(base["-"], "g", bar, RED)     # a line through a hyphen that should be a space
rec = DecomposingRecordingPen(f.getGlyphSet()); f.getGlyphSet()[base[","]].draw(rec); p = TTGlyphPen(None); rec.replay(TransformPen(p, (1, 0, 0, 1, round(-adv(base[","]) / 2), 0))); add("thousand", p, 0); layers["thousand"] = [("thousand", RED)]
add("gone", TTGlyphPen(None), 0)      # what a deleted glyph becomes in the clean copy
# ---- rule groups. Each has a switch, cv01 to cv09, that turns it off.
GROUPS = ["Wordy phrases", "Numbers and dates", "Spelling and hyphens", "Names and terms", "Job titles", "Pronouns", "Punctuation and typos", "Serial commas", "Fillers and hedges"]
RULE_GROUP = {"SG-106": 3, "SG-099": 3, "SG-101": 4, "PPL-NAMES": 4, "PPL-COINED": 4, "J-CONCEPT-LOWER": 4, "SG-081": 6, "SK-LE-HEDGE": 9}   # the rest are 1
G = [1]                                # the group being compiled
ends = collections.defaultdict(list)   # every marked run ends in an invisible or correction glyph that names its group
strokes = {}
def stroke(over):
    if over not in strokes:
        n = strokes[over] = f"stroke{over}"; p = TTGlyphPen(None); rect(p, -over - 14, 380, 14, 462); add(n, p, 0); layers[n] = [(n, RED)]
    return strokes[over]
def end(kind, over=0):
    n = f"{kind}{G[0]}x{over}"
    if n not in ends[kind, G[0]]: add(n, TTGlyphPen(None), 0); ends[kind, G[0]].append(n)
    return n
for n, c in (("segr", RED), ("segb", BLUE)): p = TTGlyphPen(None); rect(p, 0, 0, 90, 260); add(n, p, 120); layers[n] = [(n, c)]    # one step of the score meter

# ---- corrections: small slanted text, zero advance, hung back over the struck words
notes, clean = {}, {}
gs = f.getGlyphSet()
def inline(text):
    """the correction at full size, for the clean copy (ss01)"""
    n = "fix_" + "_".join(f"{ord(c):x}" for c in text)
    if n in f.getReverseGlyphMap(): return n
    if n in glyf.glyphs: return n
    p = TTGlyphPen(None); x = 0
    for i, c in enumerate(text):
        rec = DecomposingRecordingPen(gs); gs[base[c]].draw(rec); rec.replay(TransformPen(p, (1, 0, 0, 1, x, 0)))
        x += adv(base[c]) + (kern[base[c]].get(base[text[i + 1]], 0) if i + 1 < len(text) else 0)
    add(n, p, x); layers[n] = [(n, FG)]; return n
def note(text, over):
    key = (text, over, G[0])
    if key in notes: return notes[key]
    s = .60; tw = width(text) * s; x = -over / 2 - tw / 2 - 60; p = TTGlyphPen(None)
    for c in text:
        rec = DecomposingRecordingPen(gs); gs[base[c]].draw(rec)
        rec.replay(TransformPen(p, (s, 0, s * .2, s, round(x), 1560))); x += adv(base[c]) * s
    n = f"note{len(notes):03d}"; add(n, p, 0); layers[n] = [(n, RED)]; notes[key] = n; clean[n] = inline(text); ends["note", G[0]].append(n); stroke(over); return n

# ---- layout rules
lk, main = [], []
uid = [0]
def cls(c, first=False):
    if c in " \u00a0": return "@sp"
    if c in "'’": return "@apos"
    if c == '"': return "@quo"
    if first and c.isalpha(): return f"[{base[c.lower()]} {base[c.upper()]}]"
    return base[c]
def tail(ch, text, over):
    """lookup that strikes the last glyph and hangs the correction from it"""
    n = note(text, over); uid[0] += 1; L = f"N{uid[0]}"
    gl = sorted({base[c] for c in ({" ", "\u00a0"} if ch == " " else {ch})})
    lk.append(f"lookup {L} {{ " + " ".join(f"sub {g} by {g}.s {n};" for g in gl) + f" }} {L};"); return L
def end_tail(ch, kind, over=0):
    """lookup that marks the last glyph of a cut or a question. "cap": the sentence now starts with the next word"""
    n = end(kind, over); uid[0] += 1; L = f"N{uid[0]}"; sfx = "q" if kind == "ask" else "s"
    if kind != "ask": stroke(over)
    lk.append(f"lookup {L} {{ " + " ".join(f"sub {g} by {g}.{sfx} {n};" for g in sorted({base[c] for c in ch})) + f" }} {L};"); return L
def emit(out, pat, kind, fix=None, before="", after="", guards=(), anycase=False):
    toks = [cls(c, i == 0 and anycase) for i, c in enumerate(pat)]
    q = " ".join(t + "'" for t in toks)
    if pat[-1].isalpha() and not after: out.append(f"ignore sub {before} {q} @word;")
    for b, a in guards: out.append(f"ignore sub {b or before} {q} {a or after};")
    look = {"ask": "ASK"}.get(kind, "STRIKE"); ls = [look] * len(toks)
    if fix: ls[-1] = tail(pat[-1], fix, span(pat))
    elif kind == 'cut': ls[-1] = end_tail(pat[-1], 'cap' if pat[0].isupper() else 'cut', span(pat))
    else: ls[-1] = end_tail(pat[-1], 'ask')
    out.append(f"sub {before} " + " ".join(f"{t}' lookup {l}" for t, l in zip(toks, ls)) + f" {after};")
seq = lambda s: " ".join(cls(c) for c in s)

words, manifest = [], []
for rid, kind, p, fix in rules.phrases():
    manifest.append((rid, kind, p, fix))
    g = RULE_GROUP.get(rid, 1)
    if fix and p[0].islower() and fix[0].islower():
        words += [(p, kind, fix, False, g), (p[0].upper() + p[1:], kind, fix[0].upper() + fix[1:], False, g)]
    elif kind == 'cut': words += [(p, kind, None, False, g), (p[0].upper() + p[1:], kind, None, False, g)]
    else: words.append((p, kind, fix, p[0].islower(), g))
W = ["ignore sub @wj @any';", "ignore sub [@word hyphen] @word';", "ignore sub period @word';"]
# contextual words: titles, countables, X, numerals for ten and up
num = dict(ten="10", eleven="11", twelve="12", thirteen="13", fourteen="14", fifteen="15", sixteen="16", eighteen="18", twenty="20", thirty="30", forty="40", fifty="50")
G[0] = 2
for w, n in num.items():
    emit(W, w, "fix", n, before="@low @sp", after="@sp", guards=[("", "@sp " + seq("o'clock")), ("", "@sp " + seq("thousand"))])
for n in (1, 2):
    dg = "@dig " * n
    for w, x in (("less", "fewer"), ("Less", "Fewer")): emit(W, w, "fix", x, after="@sp " + seq("than ") + " " + dg + "@sp @low",
         guards=[("", "@sp " + seq("than ") + " " + dg + "@sp " + seq(u)) for u in ("percent", "million", "billion", "minute", "hour", "second", "mile", "year")])
for w, x in (("over", "more than"), ("Over", "More than")): emit(W, w, "fix", x, after="@sp @dig")
G[0] = 4
emit(W, "Twitter", "fix", "X", after="[@sp period comma exclam exclam.s question]", guards=[(seq("startup "), "")])
G[0] = 5
for t in rules.TITLES:
    emit(W, t, "fix", t.lower(), before="@low @sp")
G[0] = 4
emit(W, "Internet", "fix", "internet", before="@low @sp", guards=[("", "@sp @cap")])
for p, kind, fix, anyc, G[0] in sorted(words, key=lambda x: -len(x[0])): emit(W, p, kind, fix, anycase=anyc)

G[0] = 9
for w in rules.PADDING:
    W += [f"ignore sub {seq('not ')} {' '.join(cls(c) + chr(39) for c in w)};", f"ignore sub n @apos t @sp {' '.join(cls(c) + chr(39) for c in w)};"]
    for v in sorted(rules.VAGUE, key=len, reverse=True): emit(W, w, "ask", after="@sp " + seq(v), guards=[("", "@sp " + seq(v) + " [@word @apos hyphen]")], anycase=True)
STRICT = list(W[:3])
for w in rules.OVERUSED: emit(STRICT, w, "ask", anycase=True)

G[0] = 7
for w in rules.DOUBLED:
    W.append(f"ignore sub [@word hyphen @apos period] {seq(w)} @sp {cls(w[0])}';")
    emit(W, w, "cut", before=cls(w[0], True) + " " + seq(w[1:]) + " @sp", after="@sp")

P = ["ignore sub @wj @any';"]
G[0] = 2
# SG-068: 9pm, 9 pm -> 9 p.m. A full stop that is already there does double duty.
for w, x in (("pm", "p.m"), ("PM", "p.m"), ("am", "a.m"), ("AM", "a.m")):
    for gap, lead in (("@dig", " "), ("@dig @sp", "")):
        P.append(f"ignore sub {gap} {cls(w[0])}' {cls(w[1])} [@word hyphen];")
        emit(P, w, "fix", lead + x, before=gap, after="period"); emit(P, w, "fix", lead + x + ".", before=gap, after="[@sp comma semicolon colon exclam question parenright @quo endash emdash hyphen]")
        P.append(f"sub {gap} " + " ".join(f"{cls(c)}' lookup {l}" for c, l in zip(w, ("STRIKE", tail(w[1], lead + x + ".", width(w))))) + ";")
# SG-063: 1st -> first, but not dates (April 1st, the 1st of May) or streets
MON = "January February March April May June July August September October November December Jan Feb Mar Apr Jun Jul Aug Sept Sep Oct Nov Dec".split()
for m in MON: P.append(f"ignore sub {seq(m)} @sp @dig' [s n r t] [t d h];")
for n, w in {"1st": "first", "2nd": "second", "3rd": "third", "4th": "fourth", "5th": "fifth", "6th": "sixth", "7th": "seventh", "8th": "eighth", "9th": "ninth"}.items():
    emit(P, n, "fix", w, before="@low @sp", after="@sp @low", guards=[("", "@sp o f @sp @cap")])
# SG-070: 25000 -> 25,000. Four digits could be a year; longer runs and codes are left alone.
X = "[@low @cap hyphen period comma numbersign underscore at equal slash]"
P += ["ignore sub @dig @dig @dig @dig' @dig @dig @dig;", "ignore sub @dig' @dig @dig @dig @dig;", f"ignore sub @dig' @dig @dig @dig [@low @cap hyphen underscore slash @apos];", "ignore sub @dig' @dig @dig @dig [period comma] @dig;",
      f"ignore sub {X} @dig @dig' @dig @dig @dig;", f"ignore sub {X} @dig @dig @dig' @dig @dig @dig;", "ignore sub @cap @sp @dig @dig' @dig @dig @dig;", "ignore sub @cap @sp @dig @dig @dig' @dig @dig @dig;",
      *(f"ignore sub {seq(w)} @sp {'@dig ' * k}@dig' @dig @dig @dig;" for w in "segment ID id order ticket issue invoice number code ref case room".split() for k in (1, 2)),
      "sub @dig @dig' lookup THOUSAND @dig @dig @dig;"]
# SG-080: 1990's -> 1990s
P.append(f"sub [{base['1']} {base['2']}] @dig @dig {base['0']} @apos' lookup {end_tail("'’", "cut", width("’"))} s [@sp period comma semicolon];")
for w in rules.ADVERBS: P.append(f"sub {cls(w[0], True)} {seq(w[1:])} hyphen' lookup GAP @low;")
emit(P, "%", "fix", " percent", before="@dig")
emit(P, "k", "fix", ",000", before="@dig", after="[@sp period comma]")
for k in (1, 2, 3, 4, 5):
    for c, w in (("M", " million"), ("B", " billion")):
        emit(P, c, "fix", w, before="dollar " + "[@dig period] " * k, after="[@sp period comma]")
small = "one two three four five six seven eight nine".split()
units = ["pm", "am", "PM", "AM", "percent", "million", "billion", "trillion", "p.m", "a.m", "mph", "km", "x "]
for n in range(1, 15): P.append(f"ignore sub @cap {'@low ' * (n - 1)}@sp @dig' @sp;")    # Opus 5, Part 2
for w in ("chapter", "version", "step", "page", "level", "grade", "phase", "part", "day", "age"): P.append(f"ignore sub {seq(w + ' ')} @dig' @sp;")
for i, w in enumerate(small, 1):
    emit(P, str(i), "fix", w, before="@low @sp", after="@sp @low", guards=[("", "@sp " + seq(u)) for u in units])
G[0] = 7
P.append(f"ignore sub {seq('Yahoo')} exclam';")
emit(P, "!", "fix", ".", before="[@low @cap]", guards=[("", "[@quo exclam question]")])
emit(P, "&", "fix", "and", before="@low @sp", after="@sp @low")
for c in ",.":
    n = tail(c, c + "”", width("”" + c)); P.append(f"sub [@word period] @quo' lookup STRIKE {base[c]}' lookup {n};")
P.append(f"sub @sp' lookup CLOSE emdash' @sp' lookup CLOSE;")
P.append(f"sub @low @sp' lookup CLOSE hyphen' lookup {tail('-', '—', width('-'))} @sp @low;"); P.append(f"sub {note('—', width('-'))} @sp' lookup CLOSE @low;")
P.append("sub [@word @quo] @sp' lookup CLOSE [comma semicolon exclam question];"); P.append("sub @word @sp' lookup CLOSE period @sp;")
P.append("sub [@word period comma] @sp @sp' lookup CLOSE [@word @quo];")

# ---- serial comma: patterns learned from edited drafts (comma_rules.json).
# The font needs memory for this. After a comma, each space glyph becomes a state glyph that remembers how the
# list began and how many words have passed; the space before "and"/"or" then decides, and states turn back into spaces.
model = json.load(open("comma_rules.json"))
LEARNED = [["first=low", "lastS=True", "len=1"], ["lastS=False", "len=1", "stop=True"], ["chain=True", "first=cap", "pre=cap"],
           ["first=low", "len=1", "presuf=ing"], ["first=art", "len=2", "next=art"]]
assert model["patterns"] == LEARNED, "the learned patterns changed: update the compiler below"
KIND = ["low", "ing", "cap", "chain", "art", "role"]
st = lambda k, n: f"{sp}.{k}{n}"
for k in KIND:
    for n in range(1, 5):
        p = TTGlyphPen(None); add(st(k, n), p, adv(sp)); lk.append(f"lookup TO_{k}{n} {{ sub {sp} by {st(k, n)}; }} TO_{k}{n};")
ARTS = "a an the our my your their his her its".split()
allst = [st(k, n) for k in KIND for n in range(1, 5)]
A = ["ignore sub @wj @sp';"]
start = {"role": [seq(w) for w in model["roles"]], "art": [cls(w[0], True) + " " + seq(w[1:]) if w[1:] else cls(w[0], True) for w in ARTS]}
start["role"] = [cls(w[0], True) + " " + seq(w[1:]) for w in model["roles"]]
for k in ("role", "art"):
    for w in start[k]: A += [f"sub @tok comma {sp}' lookup TO_{k}1 {w} {e};" for e in ("@sp", "comma")]
for n in range(1, 15): A.append(f"sub [@s1 @s2 @s3] @cap {'@tok ' * (n - 1)}comma {sp}' lookup TO_chain1 @cap;")
A += [f"sub @tok i n g comma {sp}' lookup TO_ing1 [@low @dig];", f"sub @tok comma {sp}' lookup TO_low1 [@low @dig];", f"sub @tok comma {sp}' lookup TO_cap1 @cap;"]
for n in range(1, 15):
    for k in KIND:
        for m in (1, 2, 3): A.append(f"sub {st(k, m)} {'@tok ' * n}{sp}' lookup TO_{k}{m + 1} @tok;")
yes = lambda left, g, right="@tok": [f"sub {left} {g}' lookup CARET {c} @anysp {right};" for c in ("[a] n d", "[o] r")]
B = []
B += yes(f"@tok {base['s']}", f"[{st('low', 2)} {st('ing', 2)}]")
for n in (2, 3, 4): B += yes("@tok", st("chain", n))
B += yes("@tok", st("ing", 2))
for w in start["art"]: B += yes("@tok", st("art", 3), w + " @anysp")
two = "[" + " ".join(st(k, 2) for k in KIND if k != "role") + "]"
B += [f"ignore sub @tok {base['s']} {two}' {c} @anysp;" for c in ("a n d", "o r")]
for n in range(1, 15): B += [f"ignore sub @tok {two}' {c} @anysp {'@tok ' * n}@go;" for c in ("a n d", "o r")]
B += [f"ignore sub @tok {two}' {c} @anysp {'@tok ' * 15};" for c in ("a n d", "o r")]
B += yes("@tok", two)

g3 = lambda n: f"[{n} {n}.s {n}.q " + " ".join(f"{n}.{s}" for s in (*HAND, "w", "m", "n", "z")) + "]"
fea = ["languagesystem DFLT dflt; languagesystem latn dflt;",
 "@low=[" + " ".join(base[c] for c in string.ascii_lowercase) + "];", "@cap=[" + " ".join(base[c] for c in string.ascii_uppercase) + "];",
 "@dig=[" + " ".join(base[c] for c in string.digits) + "];", "@word=[@low @cap @dig];", f"@sp=[{sp} {base[chr(160)]} {sp}.i];", f"@tok=[@low @cap @dig hyphen {base[chr(39)]} {base['’']}];",
 f"@anysp=[@sp {' '.join(allst)}];", "@s1=[" + " ".join(st(k, 1) for k in KIND) + "];", "@s2=[" + " ".join(st(k, 2) for k in KIND) + "];", "@s3=[" + " ".join(st(k, 3) for k in KIND) + "];",
 "@go=[" + " ".join(allst) + " " + " ".join(sorted({base[c] for c in " (&%$/–‘“\u00a0" if c in base})) + "];",
 f"@apos=[{base[chr(39)]} {base['’']}];", f"@quo=[{base[chr(34)]} {base['”']}];", "@any=[" + " ".join(names) + "];",
 "@wj=[uni2060];",
 "lookup STRIKE { " + " ".join(f"sub {g} by {g}.s;" for g in names) + f" sub {sp}.i by {sp}.s; }} STRIKE;",
 "lookup ASK { " + " ".join(f"sub {g} by {g}.q;" for g in names) + f" sub {sp}.i by {sp}.q; }} ASK;",
 f"lookup CLOSE {{ sub {sp} by {sp}.c; }} CLOSE; lookup CARET {{ " + " ".join(f"sub {g} by {sp}.i;" for g in allst) + " } CARET;", f"lookup GAP {{ sub {base['-']} by {base['-']}.g; }} GAP; lookup THOUSAND {{ " + " ".join(f"sub {base[c]} by {base[c]} thousand;" for c in string.digits) + " } THOUSAND;"]
p = TTGlyphPen(None)
if 0x2060 not in cmap:
    add("uni2060", p, 0)
    for t in f["cmap"].tables:
        if t.isUnicode(): t.cmap[0x2060] = "uni2060"; t.cmap[0x2005] = f"{sp}.i"      # U+2005: a space that always asks for a serial comma
fea += lk
fea += ["feature calt { lookup LIST useExtension {", *A, "} LIST; lookup COMMA useExtension {", *B, "} COMMA; lookup REST {", *(f"sub {g} by {sp};" for g in allst), "} REST; lookup PUNCT useExtension {", *P, "} PUNCT; lookup WORDS useExtension {", *W, "} WORDS; } calt;"]
label = lambda t: f'featureNames {{ name "{t}"; }};'
al = lambda k, *kinds: [n for kind in kinds for n in ends[kind, k]]
every = lambda *kinds: [n for k in range(1, 10) for n in al(k, *kinds)]
cl = lambda xs: "[" + " ".join(xs) + "]"
sfx = lambda s: cl(f"{g}.{s}" for g in names)
fea += ["feature ss02 {", label("Flag every filler word"), "lookup STRICT useExtension {", *STRICT, "} STRICT; } ss02;"]
# a switch walks each run backward from its end glyph, so it only unmarks runs of its own group
for k, name in enumerate(GROUPS, 1):
    fea += [f'feature cv{k:02d} {{ cvParameters {{ FeatUILabelNameID {{ name "Ignore: {name}"; }}; }};']
    red, blue = al(k, "note", "cut", "cap"), al(k, "ask")
    if red or blue:
        fea.append(f"lookup BACK{k} {{")
        if red: fea.append(f"rsub {sfx('s')}' [{' '.join(red)} {sfx('u')[1:-1]}] by {sfx('u')};")
        if blue: fea.append(f"rsub {sfx('q')}' [{' '.join(blue)} {sfx('u')[1:-1]}] by {sfx('u')};")
        fea.append(f"}} BACK{k};")
    one = [f"sub {g}.u by {g};" for g in names] + [f"sub {n} by gone;" for n in red + blue]
    one += {2: ["sub thousand by gone;"], 3: [f"sub {base['-']}.g by {base['-']};"], 7: [f"sub {sp}.c by {sp};"], 8: [f"sub {sp}.i by {sp};"]}.get(k, [])
    fea += [f"lookup OFF{k} {{", *one, f"}} OFF{k}; }} cv{k:02d};"]
fea += ["feature ss03 {", label("Fixes only, no questions"), "lookup QUIET {", *(f"sub {g}.q by {g};" for g in names), *(f"sub {n} by gone;" for n in every("ask")), f"sub {sp}.i by {sp};", "} QUIET; } ss03;"]
# the score: every mark becomes one step of a meter, and everything else takes no room
reds, asks = every("note", "cut", "cap"), every("ask")
allg = sorted(({g for g in f.getBestCmap().values()} | set(names) | {f"{g}.{s}" for g in names for s in "sq"} | {f"{sp}.c", f"{sp}.i", f"{base['-']}.g"}) - {".notdef"})
fea += [f"lookup SEG {{ sub {sp}.c by segr; }} SEG;", "feature ss06 {", label("Score: one step for each mark"), "lookup SCORE {",
 f"ignore sub {sp}.c' [{base['—']} {base['-']}.s]; ignore sub {cl(reds)} {sp}.c'; sub {sp}.c' lookup SEG;", "} SCORE; lookup METER {",
 *(f"sub {n} by segr;" for n in reds + ["thousand", f"{base['-']}.g"]), *(f"sub {n} by segb;" for n in asks + [f"{sp}.i"]), *(f"sub {g} by gone;" for g in allg if g not in (f"{base['-']}.g", f"{sp}.i")), "} METER; } ss06;"]
# the read-out: each character's width spells how it is marked and which correction it carries, so a page can apply the fix (see accept.js)
UNIT = 10
def rd(n):
    if f"rd{n}" not in glyf.glyphs: add(f"rd{n}", TTGlyphPen(None), n * UNIT)
    return f"rd{n}"
text_of, table = {n: k[0] for k, n in notes.items()}, []
out_ = {g: "gone" for g in allg}
for g in names: out_[f"{g}.s"], out_[f"{g}.q"] = rd(1), rd(2)
out_ |= {f"{sp}.c": rd(3), f"{sp}.i": rd(4), f"{base['-']}.g": rd(5), "thousand": rd(6)}
for k in range(1, 10):
    for kind in ("note", "cut", "cap", "ask"):
        for n in al(k, kind):
            e = ["fix", k, text_of[n]] if kind == "note" else [kind, k]
            if e not in table: table.append(e)
            out_[n] = rd(10 * (table.index(e) + 1))
assert (10 * len(table) + 12) * UNIT < 65536
json.dump(table, open(f"dist/read-{STYLE}.json", "w"), ensure_ascii=False)
fea += ["feature ss08 {", label("Read-out: widths name each fix"), "lookup READOUT {", *(f"sub {a} by {c};" for a, c in out_.items() if a != c), "} READOUT; } ss08;"]
inline(", "); inline(" "); inline(",")
cuts, caps = every("cut"), every("cap")
fea += ["lookup GONE { " + f"sub {sp} by gone; }} GONE; lookup UPPER {{ " + " ".join(f"sub {base[c]} by {base[c.upper()]};" for c in string.ascii_lowercase) + " } UPPER;",
 "feature ss01 {", label("Clean copy: show the fixes applied"),
 f"lookup JOIN {{ sub {cl(caps)} {sp}' lookup GONE @low' lookup UPPER; sub {cl(cuts)} {sp}' lookup GONE; }} JOIN;",
 "lookup CLEAN {", *(f"sub {g}.s by gone; sub {g}.q by {g};" for g in names), *(f"sub {n} by gone;" for n in cuts + caps + asks), f"sub {sp}.c by gone; sub {sp}.i by {inline(', ')}; sub {base['-']}.g by {inline(' ')}; sub thousand by {inline(',')};", *(f"sub {a} by {c};" for a, c in clean.items()), "} CLEAN; } ss01;"]
fea += ["@S=" + sfx("s") + ";", *(f"lookup TO_{s} {{ " + " ".join(f"sub {g}.s by {g}.{s};" for g in names) + f" }} TO_{s};" for s in HAND),
 "feature ss04 {", label("Hand-drawn marks"), "lookup HAND {",
 f"sub [{sfx('h0')[1:-1]} {sfx('h2')[1:-1]}] @S' lookup TO_h1 @S; sub {sfx('h1')} @S' lookup TO_h2 @S;", f"sub [{' '.join(sfx(s)[1:-1] for s in ('h0', 'h1', 'h2'))}] @S' lookup TO_h9; sub @S' lookup TO_h0;",
 "} HAND; lookup SQUIGGLE {", *(f"sub {g}.q by {g}.w;" for g in names), "} SQUIGGLE; } ss04;",
 "feature ss05 {", label("Highlighter"), "lookup WASH {", *(f"sub {g}.s by {g}.m; sub {g}.q by {g}.n;" for g in names), "} WASH; } ss05;"]
# one stroke for a whole phrase, so the DRAW axis can sweep it from left to right
over = {n: k[1] for k, n in notes.items()} | {n: int(n.split("x")[1]) for n in cuts + caps}
fea += ["feature ss07 {", label("One stroke for each phrase"), "lookup LONG {", *(f"sub {g}.s by {g}.z;" for g in names), "} LONG; lookup STROKE {", *(f"sub {n} by {strokes[o]} {n};" for n, o in over.items()), "} STROKE; } ss07;"]
# Newsreader's own features, for letters the rules left alone
for a, b in kept["pnum"].items(): layers[b] = [(b, FG)]
for l in kept["liga"].values(): layers[l] = [(l, FG)]
for c in string.digits:
    rec = DecomposingRecordingPen(gs); gs[base[c]].draw(rec); q = TTGlyphPen(None); rec.replay(TransformPen(q, (.62, 0, 0, .62, 0, 620))); add(base[c] + ".sup", q, round(adv(base[c]) * .62)); layers[base[c] + ".sup"] = [(base[c] + ".sup", FG)]
fea += ["feature sups {", *(f"sub {base[c]} by {base[c]}.sup;" for c in string.digits), "} sups; feature pnum {", *(f"sub {a} by {b};" for a, b in kept["pnum"].items()), "} pnum;",
 "feature liga {", *(f"sub {' '.join(k)} by {l};" for k, l in sorted(kept["liga"].items(), key=lambda x: -len(x[0]))), "} liga;"]
ligs = kept["liga"].items()
gl = lambda a: g3(a)[:-1] + " " + " ".join(l for k, l in ligs if k[-1] == a) + "]"
gr = lambda b: g3(b)[:-1] + " " + " ".join(l for k, l in ligs if k[0] == b) + "]"
rows = collections.defaultdict(list)
for a in kern: rows[tuple(sorted(kern[a].items()))].append(a)
# corrections and end glyphs count as marks, so kerning looks straight past them
zero = sorted({*every("note", "cut", "cap", "ask"), *strokes.values(), "gone", "thousand", "uni2060"})
others = [g for g in f.getGlyphOrder() if g not in set(zero) and g != ".notdef"]
fea.append(f"table GDEF {{ GlyphClassDef {cl(others)}, , {cl(zero)}, ; }} GDEF;")
fea.append("feature kern { lookup K useExtension { lookupflag IgnoreMarks;")
for row, lefts in rows.items():
    by = collections.defaultdict(list)
    for b, v in row: by[v].append(b)
    for v, bs in by.items():
        for a in lefts:
            for b in bs: fea.append(f"enum pos {gl(a)} {gr(b)} {v};")
fea.append("} K; } kern;")
f.setGlyphOrder(f.getGlyphOrder()); f.getReverseGlyphMap(rebuild=True)
f["COLR"] = buildCOLR(layers, version=0, glyphMap=f.getReverseGlyphMap())
rgb = lambda h: tuple(int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)) + (1,)
PALETTES = ["cc2921 2966c7 ffd8d2 d3e4ff", "ff786b 80b8ff 6b2822 1f4270", "0b7a55 8a3fb0 c9f0de eedcf8", "5fd6a8 d49bf0 17503c 4b2a5e"]   # red light, red dark, green light, green dark
f["CPAL"] = buildCPAL([[rgb(c) for c in p.split()] for p in PALETTES], paletteTypes=None)
nm = f["name"]; nm.names = [n for n in nm.names if n.nameID in (0, 13, 14)]
for i, v in {1: NAME, 2: STYLE, 3: f"{NAME} {STYLE} 0.3", 4: NAME if STYLE == "Regular" else f"{NAME} {STYLE}", 5: "Version 0.3", 6: NAME.replace(" ", "") + "-" + STYLE}.items(): nm.setName(v, i, 3, 1, 0x409)
# three variation axes. MARK fades the ink, DRAW draws the marks in, STRC sets how much is questioned.
fv = f["fvar"] = newTable("fvar"); fv.axes, fv.instances = [], []
for tag, lo, d, hi, name in (("MARK", 0, 100, 100, "Pencil"), ("DRAW", 0, 100, 100, "Draw in"), ("STRC", 0, 50, 100, "Strictness")):
    ax = Axis(); ax.axisTag, ax.minValue, ax.defaultValue, ax.maxValue = tag, lo, d, hi; ax.axisNameID = nm.addMultilingualName({"en": name}, f); fv.axes.append(ax)
gv = f["gvar"] = newTable("gvar"); gv.version, gv.reserved, gv.variations = 1, 0, collections.defaultdict(list)
def move(g, region, fn):
    pts, _, _ = glyf[g].getCoordinates(glyf); gv.variations[g].append(TupleVariation(region, [tuple(map(round, fn(x, y))) for x, y in pts] + [(0, 0)] * 4))
flat = lambda g, y: move(g, {"MARK": (-1, -1, 0)}, lambda a, b: (0, y - b))
STROKES = {"DRAW": (-1, -1, -.4)}                                      # the line is finished at 60
NOTES = [{"DRAW": (-1, -1, -.45)}, {"DRAW": (-1, -.45, 0)}]            # corrections stay hidden until 55, then rise
for g in list(f.getGlyphOrder()):
    q = glyf[g]
    if q.numberOfContours <= 0: continue
    if g.endswith("mark") or g == "thousand" or g in strokes.values():
        flat(g, (q.yMin + q.yMax) / 2); move(g, STROKES, lambda x, y, x0=q.xMin: (x0 - x, 0))
    elif g in clean:
        flat(g, 1560)
        for region in NOTES: move(g, region, lambda x, y: (0, 1560 - y))
gv.variations = dict(gv.variations)
buildStatTable(f, [dict(tag="MARK", name="Pencil", values=[dict(value=100, name="Full", flags=2), dict(value=0, name="None")]), dict(tag="DRAW", name="Draw in", values=[dict(value=100, name="Drawn", flags=2)]), dict(tag="STRC", name="Strictness", values=[dict(value=50, name="Standard", flags=2)])], elidedFallbackName=2)
# default line height with room for a correction above the line
for t, a, d in (("hhea", "ascent", "descent"), ("OS/2", "sTypoAscender", "sTypoDescender")): setattr(f[t], a, 2420); setattr(f[t], d, -530)
f["OS/2"].usWinAscent, f["OS/2"].usWinDescent = 2420, 530
addOpenTypeFeaturesFromString(f, "\n".join(fea))
# the strictness axis: the same lookups as the switches, swapped into calt by feature variations
gs_ = f["GSUB"].table; idx = {r.FeatureTag: r.Feature.LookupListIndex for r in gs_.FeatureList.FeatureRecord}
def level(lo, hi, extra):
    rec = ot.FeatureVariationRecord(); rec.ConditionSet = ot.ConditionSet(); c = ot.ConditionTable(); c.Format, c.AxisIndex, c.FilterRangeMinValue, c.FilterRangeMaxValue = 1, 2, lo, hi
    rec.ConditionSet.ConditionTable = [c]; rec.ConditionSet.ConditionCount = 1; t = rec.FeatureTableSubstitution = ot.FeatureTableSubstitution(); t.Version, t.SubstitutionRecord = 0x10000, []
    for i, r in enumerate(gs_.FeatureList.FeatureRecord):
        if r.FeatureTag != "calt": continue
        x = ot.FeatureTableSubstitutionRecord(); x.FeatureIndex = i; x.Feature = ot.Feature(); x.Feature.FeatureParams = None
        x.Feature.LookupListIndex = sorted({*r.Feature.LookupListIndex, *extra}); x.Feature.LookupCount = len(x.Feature.LookupListIndex); t.SubstitutionRecord.append(x)
    t.SubstitutionCount = len(t.SubstitutionRecord); return rec
V = gs_.FeatureVariations = ot.FeatureVariations(); V.Version = 0x10000
V.FeatureVariationRecord = [level(-1, -.7, [*idx["cv01"], *idx["cv09"], *idx["ss03"]]), level(-.69, -.2, idx["ss03"]), level(.5, 1, idx["ss02"])]   # 0 clear mistakes, 30 all fixes, 100 every filler
V.FeatureVariationCount = 3; gs_.Version = 0x10001
if STYLE == "Italic": f["head"].macStyle |= 2; f["OS/2"].fsSelection = f["OS/2"].fsSelection & ~64 | 1
if STYLE == "Bold": f["head"].macStyle |= 1; f["OS/2"].fsSelection = f["OS/2"].fsSelection & ~64 | 32; f["OS/2"].usWeightClass = 700
out = pathlib.Path("dist"); out.mkdir(exist_ok=True)
stem = "kate" if STYLE == "Regular" else f"kate-{STYLE.lower()}"
f.save(out / f"{stem}.ttf"); f.flavor = "woff2"; f.save(out / f"{stem}.woff2")
print(NAME, len(manifest), "phrases,", len({m[0] for m in manifest}), "phrase rule ids,", len(notes), "corrections,", len(f.getGlyphOrder()), "glyphs,", *(f"{p.name} {p.stat().st_size//1024}KB" for p in sorted(out.glob(stem + '.*'))))
