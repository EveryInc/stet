"""Build index.html and copy the fonts beside it, under the names people download."""
import re, base64, json, shutil, os, rules, glue
L = open("draft.txt").read().strip().split("\n")
def styled(t, *pairs):
    for a, b in pairs: assert t.count(a) == 1, a; t = t.replace(a, b)
    return t
essay = styled("# " + "\n\n".join(L), ("nobody had noticed", "*nobody had noticed*"), ("85% of the outdated pages.", "85% of the outdated pages.[^1]"), ("very good docs with basically no meetings", "**very good docs** with basically no meetings"))
email = """Hi folks!

We just launched Relay, our newest plug-in, and over 25000 people signed up in the first 3 days. It works with Github, Powerpoint and Slack.

Join us on Thursday at 9pm. Our Product Manager will show the the newly-redesigned editor, answer questions and share what we learned in the 1st month. If someone on your team is busy, he or she can watch the recording.

Prices go up 20% next week — but it's worth noting that current customers keep their plan. Relay actually helps small teams most, and we are able to offer them a discount.

Have questions? Reply to this e-mail & we will get back to you."""
R = [("Wordy phrases", "He was able to help due to the fact that he asked."), ("Plain words", "They utilize lots of tools to help folks."), ("Numbers and times", "It grew 40% in 6 weeks, to 10k users, by 9pm."), ("Dates and amounts", "In the 1990's, over 25000 people came in 1st place."),
     ("Standard spellings", "The co-founder built an AI native plug-in."), ("Names and brands", "Read about compound engineering on Github and Twitter."), ("Job titles", "She met our Head of Growth and a Product Manager."), ("Pronouns", "If a user is stuck, he or she can ask his or her editor."),
     ("Punctuation", "It was fast - very fast ! We shipped docs & code."), ("Slips", "We read the the newly-launched site.")]
PARAS = [p for p in (essay + "\n" + email).split("\n") if p] + [b for _, b in R]
if __name__ == "__main__":
    h = open("page.html").read(); READ = open("dist/read-Regular.json").read(); assert all(open(f"dist/read-{s}.json").read() == READ for s in ("Bold", "Italic")), "rebuild all three styles"
    for k, v in {"__TEXTS__": json.dumps({"essay": essay, "email": email, "own": ""}), "__GROUPS__": json.dumps(re.findall(r'"([^"]+)"', next(l for l in open("build.py") if l.startswith("GROUPS = ")))), "__READ__": READ, "__ACCEPT__": open("accept.js").read(), "__GLUE__": json.dumps(glue.patterns()), "__LIST__": json.dumps(glue.LIST), "__RULES__": json.dumps([(a, b.replace("&", "&amp;")) for a, b in R]), "__PHRASES__": str(len(list(rules.phrases()))), "__FONT__": base64.b64encode(open("dist/kate.woff2", "rb").read()).decode()}.items():
        assert k in h, k; h = h.replace(k, v)
    open("index.html", "w").write(h)
    for st, stem in (("Regular", "kate"), ("Bold", "kate-bold"), ("Italic", "kate-italic")):
        for e in ("ttf", "woff2"): shutil.copy(f"dist/{stem}.{e}", f"Stet-{st}.{e}")
