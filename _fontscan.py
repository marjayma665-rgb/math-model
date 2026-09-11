# -*- coding: utf-8 -*-
"""临时脚本：扫描系统字体对代码清单中缺失字符的覆盖情况。用完即删。"""
import glob
import os
from fontTools.ttLib import TTFont

CHARS = "∩ᵢ⟺↔⁶φ∀∈θ⇒≥⁴"
TARGET = [ord(c) for c in CHARS]

roots = [r"C:\Windows\Fonts", os.path.expanduser(r"~\AppData\Local\Microsoft\Windows\Fonts")]
files = []
for r in roots:
    if os.path.isdir(r):
        files += glob.glob(os.path.join(r, "*.ttf")) + glob.glob(os.path.join(r, "*.otf"))

rows = []
for f in files:
    try:
        tt = TTFont(f, fontNumber=0, lazy=True)
        cmap = tt.getBestCmap()
        missing = [chr(c) for c in TARGET if c not in cmap]
        fixed = False
        try:
            fixed = bool(tt["post"].isFixedPitch)
        except Exception:
            pass
        name = ""
        try:
            for rec in tt["name"].names:
                if rec.nameID == 1:
                    name = rec.toUnicode()
                    break
        except Exception:
            name = os.path.basename(f)
        rows.append((len(missing), fixed, name, os.path.basename(f), "".join(missing)))
        tt.close()
    except Exception:
        pass

rows.sort(key=lambda x: (x[0], not x[1]))
out = []
out.append("missing_count | fixed | name | file | missing_chars")
for r in rows[:60]:
    out.append(" | ".join(str(x) for x in r))
out.append("---- FONTS COVERING ALL (mono first) ----")
full = [r for r in rows if r[0] == 0]
full.sort(key=lambda x: not x[1])
for r in full:
    out.append(" | ".join(str(x) for x in r))
with open("_fontscan_result.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print("done", len(rows))
