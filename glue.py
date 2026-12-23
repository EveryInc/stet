"""Which spaces must not break, so that a line wrap never splits a marked phrase from the words its rule needs.

Browsers shape each line on its own, so a rule can't see past a wrap. The page swaps the spaces inside these matches for
no-break spaces (same length, same glyph), hyphens and slashes for forms that don't break, and the space before a missing serial comma for CARET, which always draws the caret.
The patterns are plain enough to mean the same thing in Python and JavaScript.
"""
import re, rules
NB, CARET = "\u00a0", "\u2005"
HOLD = {" ": NB, "-": "\u2011", "/": "\u2215"}
alt = lambda ws: "(?:" + "|".join(sorted({re.escape(w).replace("\\ ", " ").replace("\\-", "-").replace("\\&", "&") for w in ws}, key=len, reverse=True)) + ")"
def first(p): return p if not p[0].isalpha() else f"[{p[0].lower()}{p[0].upper()}]" + re.escape(p[1:]).replace("\\ ", " ").replace("\\-", "-")
MONTHS = "January February March April May June July August September October November December Jan Feb Mar Apr Jun Jul Aug Sept Sep Oct Nov Dec".split()
COUNT = "ten eleven twelve thirteen fourteen fifteen sixteen eighteen twenty thirty forty fifty".split()
CODES = "segment ID id order ticket issue invoice number code ref case room".split()
LABELS = "chapter version step page level grade phase part day age".split()
def patterns():
    ph = sorted({p for _, _, p, _ in rules.phrases() if re.search("[ /-]", p.rstrip("/"))}, key=len, reverse=True)
    pad = alt(rules.PADDING)[3:-1]; padi = "(?:" + "|".join(first(w) for w in pad.split("|")) + ")"
    return [
        "(?<![A-Za-z0-9-])(?:" + "|".join(first(p) for p in ph if p[0].isalpha()) + ")(?![A-Za-z0-9])", ", and then(?![A-Za-z0-9])", "(?:" + "|".join(first(w) for w in rules.ADVERBS) + ")-[a-z]",
        "[a-z] " + alt(rules.TITLES) + "(?![A-Za-z0-9])",
        "[a-z] " + alt(COUNT) + "(?: thousand| o['’]clock)?(?![A-Za-z0-9])",
        "[a-z] [1-9] [A-Za-z.]+", "[A-Z][a-z]* [0-9](?![0-9])", alt(LABELS) + " [0-9](?![0-9])",
        "[Ll]ess than [0-9]{1,2} [a-z]+", "[Oo]ver [0-9]", "[0-9] (?:pm|am|PM|AM)(?![A-Za-z0-9-])",
        "[a-z] [1-9](?:st|nd|rd|th) [a-z]+(?: [A-Z])?", alt(MONTHS) + " [0-9](?:st|nd|rd|th)",
        "[A-Z] [0-9]{5,6}", alt(CODES) + " [0-9]{5,6}", "startup Twitter", "[a-z] Internet(?: [A-Z])?", "[a-z] & [a-z]",
        " —", "[a-z] - [a-z]", "[A-Za-z0-9\"”] [,;!?]", "[A-Za-z0-9] [.] ", "[A-Za-z0-9.,]  +[A-Za-z0-9\"”]",
        "(?<![A-Za-z0-9'’.-])(?:" + "|".join(f"{first(w)} {w}" for w in rules.DOUBLED) + ")(?= )",
        f"(?:(?:not|n['’]t) )?{padi}(?: {alt(rules.VAGUE)})?(?![A-Za-z0-9])",
    ]
# where a missing serial comma could be; the font itself says whether it is
LIST = "[A-Za-z0-9'’-], [^,.;:!?\\n]{1,80}?( )(?:and|or) "
def glue(t, col=10**6, is_caret=lambda t, i: False):
    out = list(t)
    for p in patterns():
        for m in re.finditer(p, t):
            new = [i for i in range(*m.span()) if t[i] in HOLD]
            if not new: continue
            trial = out[:]
            for i in new: trial[i] = HOLD[t[i]]
            a, b = m.span()
            while a > 0 and trial[a - 1] not in " \n": a -= 1
            while b < len(trial) and trial[b] not in " \n": b += 1
            if b - a <= col: out = trial
    for m in re.finditer(LIST, t):
        i = m.start(1)
        if is_caret(t, i): out[i] = CARET
    return "".join(out)
plain = lambda s: s.translate({0xa0: " ", 0x2005: " ", 0x2011: "-", 0x2215: "/"})
