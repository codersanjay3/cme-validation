"""
build_overleaf.py: rebuild overleaf_upload/ from the current paper source, so the upload
folder can never drift from cme_frl_submission.tex again.

Steps: run scripts/check_tex.py (stop on any problem); empty overleaf_upload/; copy the .tex;
copy every figure the .tex includes into overleaf_upload/figures/ (the .tex sets
\\graphicspath{{figures/}}); write highlights.txt from the \\begin{highlights} block with
simple math markup turned into plain text.

Upload the folder's contents to an Overleaf project (elsarticle is built in) and compile with
pdfLaTeX. Deterministic, no seed.

Usage:  python -I scripts/build_overleaf.py
"""
import re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "cme_frl_submission.tex"
OUT = ROOT / "overleaf_upload"

if subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "check_tex.py"), str(TEX)]).returncode:
    sys.exit("check_tex.py found problems; not building")

src = "\n".join(re.sub(r"(?<!\\)%.*", "", l) for l in TEX.read_text().splitlines())
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / "figures").mkdir(parents=True)
shutil.copy2(TEX, OUT / TEX.name)

copied = []
for name in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", src):
    for ext in ("", ".pdf", ".png", ".jpg", ".eps"):
        f = ROOT / "figures" / (name + ext)
        if f.is_file():
            shutil.copy2(f, OUT / "figures" / f.name)
            copied.append(f.name)
            break


def plain(t):
    t = " ".join(t.split())
    t = re.sub(r"\$([^$]*)\$", lambda m: re.sub(r"\\(hat|mathrm|text)\{([^}]*)\}", r"\2", m.group(1)), t)
    t = t.replace("\\times", "x").replace("\\kappa", "kappa").replace("\\tau", "tau")
    return t.replace("{", "").replace("}", "").replace("\\", "").replace("--", "-").strip()


hl = re.search(r"\\begin\{highlights\}(.*?)\\end\{highlights\}", src, re.S)
items = [plain(i) for i in re.split(r"\\item", hl.group(1))[1:]] if hl else []
(OUT / "highlights.txt").write_text("Highlights\n\n" + "".join(f"- {i}\n" for i in items))
print(f"overleaf_upload/: {TEX.name}, {len(copied)} figures ({', '.join(copied)}), {len(items)} highlights")
