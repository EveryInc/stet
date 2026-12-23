import sys
from marks import Font
F = Font()
YES = """We {utilize} it.|{Utilize} it.|He came {in order to} help.|It grew {40%} fast.|about {10k} users|raised {$5M} today|had {3} engineers|found {ten} bugs|so {folks} left|wait{!}|it was late {-} very|{less} than 20 people|said it on {Twitter}.|our {Head of} Sales|a {co-founder} left|code {,} then|notes {&} more|{over} 40 people|the {plug-in} works|{It is important to note that} we|the end{”,} he said|{and then} it|use {AI native} apps|{Less} than 20 people|on {Twitter}?|it {just} works|late {—} nobody|{he or she} wants|at {9pm} we"""
NO = """Opus 5 is here.|Fable 5 and Sol|justice was served|the understudy|AI & I is a show|Johnson & Johnson|less than 5 percent|the 10:15 standup|at 9 p.m. sharp|a 5-year-old|chapter 3 is|$8 a month|4 million users|Yahoo! is|“Stop!” he said|tension and tents|at ten o'clock|startup Twitter was|the information desk|The Internet Archive|a well-placed—and rare—win|user inputs|the Internet Archive|it reuses info2|foxes in borders|5.6 miles|v3 is out|x-ray|adjust it|a 50 percent decline|\u2060folks|on April 1st we|the 5th of May|on 5th Avenue|a family-owned shop|an early-stage startup|in 2026 we|order #25000 shipped|call 5551234567 now|id_25000 is|New York, NY 10001 is|I think that that works|what makes you you|version 1.25000 is|I am here|breathe the air|25,000 people|the 1990s were|at 9 p.m. we|lathe the wood|Kit segment 584074, includes|put money in in the first place"""
bad = 0
for c in YES.split("|"):
    t = c.replace("{", "").replace("}", ""); m = F.marks(t); 
    if not m: bad += 1; print("MISSED ", c)
for c in NO.split("|"):
    m = F.marks(c)
    if m: bad += 1; print("FALSE  ", repr(c), m)
print(len(YES.split("|")), "should mark,", len(NO.split("|")), "should not,", bad, "wrong"); sys.exit(bool(bad))
