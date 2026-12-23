# Stet: KatePass in a font

Sick of waiting for a full KatePass run? Stet marks the mechanical fixes while you type. The font does it: no server, no AI call, no waiting.

![The sentence "We utilize docs, guides and tools in order to ship 40% faster," with the font's corrections drawn above it](docs/images/hero.png)

The text above is plain text. The typeface finds the slips, strikes them out, and draws the correction. "Stet" is the proofreader's word for "let it stand."

**Try it:** [the live editor](https://claude.ai/artifact/4AVgNbVg6DcPJMWSkU2SvQ) (you need access to the artifact), or clone this repo, run `python3 -m http.server`, and open `http://localhost:8000`.

## The experiment

**Question:** how much of Kate Lee's copy editing fits inside a single font file?

**Answer so far:** most of the mechanical rules, plus one small learned model. Anything that depends on meaning still needs KatePass or Kate.

KatePass takes 3 to 4 minutes in Quick mode and about 30 in Full. That is fine for a finished draft, and too slow while you're writing one. Stet covers the part that doesn't need a language model, so the draft is cleaner before KatePass sees it.

### How it works

A font can swap one letter shape for another depending on the letters around it. That is how "fi" becomes a joined letter. Stet uses the same OpenType feature (`calt`) to spot "utilize" and swap in letters with a strike through them and "use" drawn above.

- **Hand-written rules** cover wordy phrases, numbers and dates, spelling and hyphens, names, job titles, pronouns, punctuation, and fillers. Red marks are fixes. Blue marks are questions.
- **One learned model** finds missing serial commas. It is five word patterns learned from past edited drafts, not a neural network. The font remembers how a list began and decides at "and" or "or."
- **The editor page** adds what a font can't do: click a mark to accept the fix or let it stand, or accept all fixes at once. The page has no rules of its own. It asks the font which fix it drew.

![The editor with a mark opened, offering Accept and Let it stand](docs/images/editor.png)

### Results

| Check | Result |
|---|---|
| Made-up rough draft, compared with one KatePass Quick run | 40 of KatePass's 52 edits got a mark (33 red, 7 blue), with no extra marks |
| Missing serial commas, 32 newer drafts kept out of training | 20 of 22 marks right, 20 of 32 missing commas found |
| The same drafts with a simple hand-written comma rule | 10 of 12 marks right, 10 of 32 found |
| Accepting every fix on about 3,000 real paragraphs | Same text as the font's own clean copy |

Read these with care. The rough draft was written with the rules in mind, and a mark in the same place isn't always the same fix. The comma answers were judged against the house rule, not by Kate, and the model had small adjustments after the first look at those drafts.

### What didn't work

- **A model for filler words.** Editors cut only about 9% of words like "just" and "actually," and nothing around the word predicted which. Stet uses a written rule instead: it marks a filler before a vague verb, as in "actually helps."
- **Google Docs.** It doesn't accept custom fonts.

### Limits

- It marks text inside quotes, which Kate leaves alone.
- It can't judge unclear pronouns, tense, repeated ideas, or rewrites.
- Outside this editor, a mark can vanish when its phrase wraps across two lines.
- A phrase that is only partly bold or italic isn't marked.
- Not tested in Safari, on a real phone, or in Word, Pages, or Obsidian.

### Before this goes public

The rules come from Every's house style, and the font corrects misspellings of three teammates' names. Check with Kate, and take the names out of `rules.py`, before sharing this outside Every.

### Credits

Inspired by [Slop Sans](https://github.com/context-dot-dev/slopsans) and [Geist Mono Highlight](https://geist-mono-highlight.vercel.app). Letters are from [Newsreader](https://github.com/productiontype/Newsreader). The fonts here are under the SIL Open Font License, in [OFL.txt](OFL.txt). Built by Jannik Jung with Claude.

## Technical notes

`Stet-*.woff2` are for the web, `Stet-*.ttf` to install. `index.html` is the built editor. The compiler writes to `dist/`, which is not checked in.

- `rules.py`: the phrase rules. Context rules (numbers, dashes, titles) are in `build.py`.
- `comma_rules.json`: the serial-comma patterns, learned from existing edited drafts. They hold word shapes only, no draft text.
- Rule groups: `cv01` to `cv09` each turn one group off: wordy phrases, numbers and dates, spelling and hyphens, names and terms, job titles, pronouns, punctuation and typos, serial commas, fillers and hedges.
- Stylistic sets: `ss01` clean copy, `ss02` flag every filler word, `ss03` fixes only, `ss04` hand-drawn, `ss05` highlighter, `ss06` score (each mark becomes a step 0.06 em wide, everything else has no width), `ss07` one long stroke per phrase (for the drawing animation), `ss08` read-out (see below).
- Axes, all 0 to 100: `MARK` fades the ink, `DRAW` draws each stroke and then raises the correction, `STRC` sets strictness (0 clear mistakes, 30 all fixes, 50 standard, 100 every filler word). Don't combine `MARK` 0 with `DRAW` below 100.
- Text: `liga` joined letters, `pnum` natural number spacing, `sups` footnote numbers.
- Palettes: 0 red, 1 red on dark, 2 green, 3 green on dark. Colors in each: fix, question, fix highlight, question highlight.
- Styles: Regular, Bold, Italic. The page's editor uses them for light Markdown.
- Build: `uv pip install fonttools brotli uharfbuzz`, then `python build.py Stet Regular` (also `Bold`, `Italic`) and `python make_page.py`
- Checks: set `STET_FONT` to test another style. `test_features.py`, `test_rules.py`, `test_clean.py`, `test_model.py <json>` (font = learned patterns), `test_katepass.py` (overlap with one KatePass run), `test_articles.py <json>` (marks on published copy)

Outlines: Newsreader, SIL Open Font License. Keep that license with any copy.

### Line wraps
Browsers shape each line on its own, so a rule can't see a phrase that wraps. `glue.py` lists the spaces, hyphens, and slashes
that must hold. The page swaps them for no-break forms of the same length, and marks a missing serial comma with U+2005, which
the font always draws as a caret. Copy, cut, and saved text get the normal characters back. `test_wrap.py` breaks paragraphs at
every possible place and compares the marks. Other apps don't do this, so a mark can still vanish there.

### Accepting fixes
`ss08` gives every character a width that spells a number: the last digit says how it is marked, the rest names an entry in
`dist/read-<style>.json`, which `build.py` writes. The page shapes a hidden copy of each line with `ss08`, measures the letters, and
`accept.js` turns the numbers into edits. So the page holds the text of each fix but no rules of its own. "Let it stand" puts U+2060 in
front of a phrase, and copying removes it. `test_accept.py [paragraphs.json count]` runs `accept.js` on the font's read-out and
compares the result with the clean copy (`ss01`) and the score (`ss06`). Rebuild all three styles together.

### Training data

The comma patterns were learned from private edited drafts. Neither the drafts nor the training scripts are in this repo. `test_model.py` and `test_articles.py` need your own JSON file of paragraphs.
