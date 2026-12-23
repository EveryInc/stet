"""Read the clean-copy view (ss01) back as text."""
import sys
from fontTools.ttLib import TTFont
from marks import Font
F = Font(); U = {g: chr(c) for c, g in TTFont("dist/kate.ttf").getBestCmap().items() if c not in (160, 0x2005, 0x2011, 0x2215, 0x2420, 0x2421, 0x2422)}
def clean(t):
    return "".join("".join(chr(int(x, 16)) for x in g[4:].split("_")) if g.startswith("fix_") else "" if g in ("gone", "uni2060") else U.get(g, f"<{g}>") for _, g in F.shape(t, ss01=True, liga=False))
CASES = {"We met at 9pm.": "We met at 9 p.m.", "Doors open at 9 AM, not 10pm sharp.": "Doors open at 9 a.m., not 10 p.m. sharp.", "It took 1st place in the 3rd round.": "It took first place in the third round.",
 "It reached 25000 people and $140000 in sales.": "It reached 25,000 people and $140,000 in sales.", "In the 1990's, a newly-launched site won.": "In the 1990s, a newly launched site won.", "When a user is stuck, he or she can ask his or her editor.": "When a user is stuck, they can ask their editor.",
 "He or she is right.": "They are right.", "We sent the the draft to to Kate.": "We sent the draft to Kate.", "The the end.": "The end.", "Open AI is on Tiktok and Whatsapp.": "OpenAI is on TikTok and WhatsApp.", "Kate is our Editorial Director now.": "Kate is our editorial director now.", "Compound Engineering, or compound engineering": "Compound Engineering, or Compound Engineering",
 "We utilize folks in order to win.": "We use people to win.", "Our Head of Growth said it on Twitter!": "Our head of Growth said it on X.",
 "One - with a hyphen, one — with a dash.": "One—with a hyphen, one—with a dash.", "It grew 40% in 6 weeks, raised $5M, and has 10k users.": "It grew 40 percent in six weeks, raised $5 million, and has 10,000 users.",
 "It is important to note that we read docs, guides and changelogs.": "We read docs, guides, and changelogs.", "It ended. The thing is, nobody came.": "It ended. Nobody came.",
 "Utilize it. It just works.": "Use it. It just works.", "He said “go”, and left": "He said “go,” and left", "Read the code , then ship": "Read the code, then ship", "Josh is founder and CEO, and AI & I is a show": "Josh is founder and CEO, and AI & I is a show"}
if __name__ == "__main__":
  bad = [(a, clean(a)) for a, b in CASES.items() if clean(a) != b]
  print(len(CASES), "clean copies,", len(bad), "wrong"); [print("  ", x) for x in bad]; sys.exit(bool(bad))
