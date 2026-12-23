"""Shape text with HarfBuzz and report what the font marked."""
import os
import uharfbuzz as hb
class Font:
    def __init__(s, p=None, **axes):
        p = p or os.environ.get("STET_FONT", "dist/kate.ttf")
        s.f = hb.Font(hb.Face(hb.Blob.from_file_path(p)))
        if axes: s.f.set_variations(axes)
    def shape(s, t, **feat):
        b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(s.f, b, {"calt": True, **feat})
        return [(g.cluster, s.f.glyph_to_string(g.codepoint)) for g in b.glyph_infos]
    def marks(s, t, strict=False):
        b = hb.Buffer(); b.add_str(t); b.guess_segment_properties()
        hb.shape(s.f, b, {"calt": True, "ss02": strict})
        st = {}
        for g in b.glyph_infos:
            n = s.f.glyph_to_string(g.codepoint)
            if n.startswith("note"): st[g.cluster] = "end"
            elif n == "thousand": st[g.cluster] = "t"
            elif n[-2:] in (".s", ".q", ".c", ".i", ".g"): st.setdefault(g.cluster, n[-1])
        out, i = [], 0
        while i < len(t):
            if i in st:
                k = st[i]; j = i
                while j in st and (st[j] == k or (k == "s" and st[j] == "end")):
                    j += 1
                    if st[j-1] == "end": break
                out.append((i, j, {"s": "cut", "q": "ask", "c": "close", "i": "comma", "g": "space", "t": "thousand", "end": "fix"}[st[j-1]], t[i:j])); i = max(j, i + 1)
            else: i += 1
        return out
