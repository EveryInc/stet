# Stet: KatePass in a font

[![Every Frontier: Experiment](https://frontier.every.to/badge/v2/experiment.svg)](https://frontier.every.to/experiments/stet-katepass-in-a-font?utm_source=frontier&utm_medium=readme&utm_content=stet_badge)

Instant copy edits while you draft. Stet marks the mechanical fixes as you type, and the font does all of it: no server, no AI call, no waiting.

![The sentence "We utilize docs, guides and tools in order to ship 40% faster," with the font's corrections drawn above it](docs/images/hero.png)

The text above is plain text. The typeface finds the slips, strikes them out, and draws the correction. "Stet" is the proofreader's word for "let it stand."

**Try it:** [the live editor](https://claude.ai/artifact/4AVgNbVg6DcPJMWSkU2SvQ), or clone this repo, run `python3 -m http.server`, and open `http://localhost:8000`.

> [!NOTE]
> This is an experiment, provided as is, with no support, maintenance, or guarantees. Check its suggestions before you accept them.

## The experiment

**Question:** how much of Kate Lee's copy editing fits inside a single font file?

**Answer so far:** many of the mechanical rules, plus one small learned model. Anything that depends on meaning still needs KatePass or Kate.

KatePass takes 3 to 4 minutes in Quick mode and about 30 in Full. That is fine for a finished draft, and too slow while you're writing one. Stet covers the part that doesn't need a language model, so the draft is cleaner before KatePass sees it.

### What's in the font

Red marks are fixes. Blue marks are questions, where the answer depends on the sentence.

| Rule group | What it catches |
|---|---|
| Wordy phrases | "in order to" → "to," "due to the fact that" → "because" |
| Numbers and dates | "3 engineers" → "three engineers," "40%" → "40 percent," "9pm" → "9 p.m." |
| Spelling and hyphens | "co-founder" → "cofounder," "to login" → "to log in" |
| Names and terms | "Tiktok" → "TikTok," "Github" → "GitHub" |
| Job titles | "our Head of Sales" → "our head of Sales" |
| Pronouns | "he or she can" → "they can" |
| Punctuation and typos | exclamation points, stray spaces, doubled words, and dashes |
| Serial commas | "docs, guides and tools" gets a caret where the comma is missing |
| Fillers and hedges | "actually helps," "sort of a" |

### What it makes possible

- **Fix small things as you write them,** so the draft is cleaner before KatePass or an editor sees it.
- **Keep the draft on your machine.** The font needs no server, account, or API key, and it works offline.
- **Add marks to a web editor without building a checker.** No code scans what you type.
- **Choose how strict it is,** from clear mistakes only to every filler word, and turn each rule group on or off.
- **Accept fixes with a click,** using the editor page in this repo.

![The editor with a mark opened, offering Accept and Let it stand](docs/images/editor.png)

### How this is possible: a little OpenType

A font file is more than a set of drawings. OpenType, the format behind most fonts, also lets it carry rules for which drawing to use when. Before text appears, the browser or operating system runs those rules on the line. That is how "f" followed by "i" becomes one joined letter. The characters you typed never change, only the shapes drawn for them.

This is the whole trick, in the language fonts use for it:

```
feature calt {
  sub u t i l i z e by utilize_marked;
} calt;
```

When these seven letters appear in a row, draw this other shape instead. If that shape is the word with a line through it and "use" on top, the font has made an edit. The real rules also check where words begin and end, and carry over a capital letter.

| Feature | What it normally does | What Stet does with it |
|---|---|---|
| Contextual alternates (`calt`) | Smooths how letters connect | Runs every editing rule |
| Color layers (`COLR`, `CPAL`) | Makes multicolored letters and emoji | Draws red and blue marks over black text |
| Stylistic sets (`ss01` to `ss08`) | Offers alternate letter styles | Switches to clean copy, highlighter, or hand-drawn marks |
| Character variants (`cv01` to `cv09`) | Swaps single letters | Turns each rule group on or off |
| Variable axes (`fvar`) | Makes a font bolder or wider | Sets strictness, and animates the marks |

**Finding a missing comma** takes memory, and fonts have none. So after a comma, Stet swaps the space for an identical-looking one that stands for "a list may have started here." Each following space passes that note along, and at "and" or "or" the last one decides whether to draw the caret. The five patterns behind that decision are the only learned part, and they are not a neural network. Everything else is a hand-written rule.

**Telling the page what to fix** uses one more stylistic set, which gives each marked phrase a width that works like a code number. The page measures it on a hidden copy of the text and looks up the fix, so a click always applies what the font drew.

### Use it on your own page

```css
@font-face {
  font-family: Stet;
  src: url(Stet-Regular.woff2) format("woff2");
}

.draft {
  font-family: Stet, serif;
  line-height: 2;
}

/* Only clear mistakes. 100 marks every filler word. */
.draft.relaxed { font-variation-settings: "STRC" 0; }

/* Highlighter style */
.draft.highlighter { font-feature-settings: "ss05"; }
```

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
- The editor works in Chrome and in Safari's engine on a Mac. Not tested on a real phone, or in Word, Pages, or Obsidian.

### Credits

Inspired by [Slop Sans](https://github.com/context-dot-dev/slopsans) and [Geist Mono Highlight](https://geist-mono-highlight.vercel.app). Letters are from [Newsreader](https://github.com/productiontype/Newsreader). Built by Jannik Jung with Claude.

### License

- **Code:** MIT, in [LICENSE](LICENSE).
- **Fonts:** SIL Open Font License 1.1, in [OFL.txt](OFL.txt). This covers the `Stet-*` files, the files in `source/`, and the font embedded in `index.html`. Fonts you build from Newsreader must stay under it too.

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

Safari needs a few workarounds. It gives real spaces their normal width whatever the font says, and measures each side of a dash
separately, so the hidden copy uses U+2420, U+2421, and U+2422, which the font treats as a space, an em dash, and an en dash. It also
rounds each letter's box outward by up to a pixel, so the page measures at 1,000 px, where one code step is 5 px. In editable text it
breaks up phrases at no-break spaces unless `-webkit-nbsp-mode: normal` is set.

### Training data

The comma patterns were learned from private edited drafts. Neither the drafts nor the training scripts are in this repo. `test_model.py` and `test_articles.py` need your own JSON file of paragraphs.

[![Every Frontier. Made by Every's Frontier team. Subscribe to Every](https://frontier.every.to/badge/v2/strip.svg)](https://every.to/subscribe?utm_source=frontier&utm_medium=readme&utm_content=stet_footer)
