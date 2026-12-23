"""Overlap with the production KatePass run (quick mode) on draft.txt."""
from marks import Font
F = Font(); D = open("draft.txt").read().strip().split("\n")
K = """0|we stopped Writing Documentation by hand;1|Last spring our;1|3 engineers;1|a backlog that was growing;1|40%;1|utilize;1|in order to;1|folks;1|just stopped;1|The thing is, nobody;1|is going to be wrong;2|a small agent;2|code ,;2|and then posts;2|Slack - usually;2|It was really surprising how quickly the team started to trust it;2|!;3|co-founder;3|"I have seen a lot of demos",;3|Due to the fact that;3|start-up;3|ten repositories;3|the last two months;3|85%;3|The remaining pages;3|tutorials and changelogs;4|There are many teams that use;4|AI native;4|for this now;4|What is different here is that the agent;4|is able to;4|&;4|In the example above,;4|6 weeks;4|earlier — nobody;5|The whole thing;5|cost us around $5M in saved engineering time;5|Head of Engineering;5|Twitter;5|The real number is;5|10k;5|Whether or not;5|it holds up;5|for less than 20 people;5|it is important to note that the;5|end result;5|very good;5|docs;5|basically no meetings;6|login;6|plug-in;6|info""".split(";")
M = {i: F.marks(p, True) for i, p in enumerate(D)}; used = set(); red = blue = 0; miss = []
for k in K:
    i, s = k.split("|", 1); i = int(i); a = D[i].index(s) if s != "info" else D[i].rindex(s); b = a + len(s)
    h = [m for m in M[i] if m[0] < b and m[1] > a]; used |= {(i, m[0]) for m in h}
    if any(m[2] in ("fix", "cut", "close") for m in h): red += 1
    elif h: blue += 1
    else: miss.append(s)
tot = sum(map(len, M.values()))
print(f"{len(K)} KatePass edits: {red} overlap a red mark, {blue} overlap blue only, {len(miss)} not marked"); print("not marked:", miss)
print(f"{tot} font marks, {tot-len(used)} with no KatePass edit:", [m for i in M for m in M[i] if (i, m[0]) not in used])
