"""Kate's rules, in the subset a font can carry.

FIX   red strike + the correction drawn above   (safe, near-mechanical)
CUT   red strike, nothing above                 (delete it)
ASK   blue dotted underline, no correction      (Kate decides case by case)
Pattern syntax: {a|b} expands. Case of the first letter carries to the correction.
"""
from itertools import product
import re

FIX = """
SK-LE-VERB | utilize=use; utilizes=uses; utilized=used; utilizing=using; facilitate=help; facilitates=helps; facilitated=helped; demonstrates=shows; demonstrated=showed
SK-LE-WORDY | {is|am|are} able to=can; was able to=could; were able to=could; due to the fact that=because; make a decision=decide; made a decision=decided; the reason is because=because; there are many teams that=many teams
SK-LE-REDUNDANT | in order to=to; at this point in time=now; whether or not=whether; each and every=every; end result=result; end results=results; all of the time=all the time; the same kind of approach=the same approach; new innovation=innovation; new innovations=innovations
SK-LE-SHORTHAND | info=information; convo=conversation; convos=conversations; w/=with
J-FOLKS | folks=people
J-QUANT | lots of=many; a ton of=many; tons of=many
J-PRESPERF | over the last=over the past; in the last few=in the past few
SG-003 | vs.=versus; vs=versus
SG-098 | and/or=or
SG-106 | AI native=AI-native; co-founder{|s}=cofounder{|s}; co-worker{|s}=coworker{|s}; plug-in{|s}=plugin{|s}; start-up{|s}=startup{|s}; health care=healthcare; non-profit{|s}=nonprofit{|s}; e-mail{|s}=email{|s}; web site{|s}=website{|s}; home page=homepage; Wi-Fi=WiFi; multistep=multi-step; nontechnical=non-technical; companywide=company-wide; editor-in-chief=editor in chief; ecommerce=e-commerce; dropdown=drop-down; work space=workspace; to login=to log in; to signup=to sign up; to opt-in=to opt in; to catch-up=to catch up; open-sourced=open sourced; Web3=web3; wellbeing=well-being; on-line=online; hash tag{|s}=hashtag{|s}; user name{|s}=username{|s}
SG-099 | colour{|s}=color{|s}; favourite{|s}=favorite{|s}; behaviour{|s}=behavior{|s}; organise{|s|d}=organize{|s|d}; realise{|s|d}=realize{|s|d}; towards=toward; amongst=among; whilst=while; grey=gray
SG-101 | Chat GPT=ChatGPT; Youtube=YouTube; Github=GitHub; Linkedin=LinkedIn; Paypal=PayPal; NVIDIA=Nvidia; LEGO=Lego; WHOOP=Whoop; Whatsapp=WhatsApp; Tiktok=TikTok; Tik Tok=TikTok; Iphone=iPhone; IPhone=iPhone; Ebay=eBay; Buzzfeed=BuzzFeed; Powerpoint=PowerPoint; Deepseek=DeepSeek; Open AI=OpenAI; OpenAi=OpenAI; MacOS=macOS; Mac OS=macOS; All-Access=All Access
SG-081 | he or she is=they are; he or she has=they have; he or she was=they were; he or she {can|could|will|would|should|must|may|might}=they {can|could|will|would|should|must|may|might}; him or her=them; his or her=their; himself or herself=themselves; his/her=their; him/her=them
PPL-NAMES | Kieran Klassen=Kieran Klaassen; Kieran Klaasen=Kieran Klaassen; Katie Parrot=Katie Parrott; Brandon Gel=Brandon Gell
PPL-COINED | compound engineering=Compound Engineering; compound writing=Compound Writing
"""
CUT = """
SK-LE-THROAT | it is important to note that; it's important to note that; it's worth noting that; it is worth noting that; what's interesting here is that; it turns out that; the thing is,; needless to say,
"""
ASK = """
SG-081 | he or she; he/she
SK-LE-HEDGE | sort of a; kind of a; in some ways; a bit
SK-LE-VERB | leverage; leveraging; leveraged
SG-096 | {the|this|see} {example|section|image|video|chart|table|figure} {above|below}; in the {example|section|image|video|chart|table|figure} {above|below}
SK-LE-REDUNDANT | , and then; and then
J-PHRASAL | figure out; come up with; look into
J-CONCEPT-LOWER | Vibe Coding; Context Engineering; Prompt Engineering
"""

# SG-044: no hyphen after an -ly adverb. A list, because "family-owned" and "early-stage" keep theirs.
ADVERBS = """newly highly fully widely recently closely poorly previously freshly carefully clearly completely constantly deeply directly easily
entirely equally extremely fairly frequently generally heavily incredibly largely locally loosely mostly naturally nearly neatly officially openly
overly partially particularly perfectly personally potentially privately properly publicly purely quickly rapidly readily relatively remarkably
rigorously roughly seemingly seriously severely slightly slowly specially specifically strongly strictly tightly truly typically unusually utterly
virtually wildly visually manually automatically""".split()
# SK-ERR-GRAMMAR: words that are never doubled on purpose ("that that", "had had" "in in" and "you you" can be)
DOUBLED = "the a an and to of for with at from by as or we our your their this be".split()
TITLES = """Head of;Vice President;General Manager;Senior Editor;Staff Writer;Chief Executive;Product Manager;Managing Editor;Creative Director;Software Engineer;Director of;
Engineering Manager;Project Manager;Program Manager;Marketing Manager;Account Executive;Executive Assistant;Executive Editor;Editorial Director;Research Scientist;Data Scientist;Product Designer;Cofounder""".replace("\n", "").split(";")

# J-FILLER-ADV: a filler adverb padding a vague verb. Marked by default, unless "not"/"n't" gives it contrast.
FILLER_RULE = "J-FILLER-ADV"
PADDING = "actually really basically just".split()
VAGUE = [v + e for v in "help work need want get make use look seem allow let give keep".split() for e in ("", "s")] + "do does did got made went goes go has have".split()
# SG-105 and SK-LE-FILLER: "don't overuse". Marked only when the reader turns on ss02.
OVERUSED = "just actually very really basically simply truly literally definitely quite".split()

def expand(p):
    parts = [x.split("|") for x in re.split(r"[{}]", p)]
    return ["".join(c) for c in product(*parts)]

def phrases():
    """yield (rule id, kind, pattern, correction or None)"""
    for kind, block in (("fix", FIX), ("cut", CUT), ("ask", ASK)):
        for line in block.strip().splitlines():
            rid, body = line.split(" | ", 1)
            for item in body.split(";"):
                item = item.strip()
                if kind != "fix":
                    for p in expand(item): yield rid, kind, p, None
                    continue
                a, b = item.split("=")
                A, B = expand(a), expand(b)
                if len(B) == 1: B = B * len(A)
                for x, y in zip(A, B, strict=True): yield rid, kind, x, y
