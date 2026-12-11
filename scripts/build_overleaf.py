"""
build_overleaf.py: rebuild overleaf_upload/ from the current paper source, so the upload
folder can never drift from cme_frl_submission.tex again.

Steps: run scripts/check_tex.py (stop on any problem); empty overleaf_upload/; copy the .tex;
copy every figure the .tex includes into overleaf_upload/, at the same path relative to the
.tex (figures/ for this paper, which sets \\graphicspath{{figures/}}). Figures are looked up
with check_tex.py's own functions (the .tex folder, then each \\graphicspath directory), so a
figure check_tex accepts is always copied; the build stops if any included figure is missing
or lies outside the .tex folder. Write highlights.txt from the \\begin{highlights} block with
simple math markup turned into plain text.

Upload the folder's contents to an Overleaf project (elsarticle is built in) and compile with
pdfLaTeX. Deterministic, no seed.

Usage:  python -I scripts/build_overleaf.py
"""
import os, re, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # -I drops the script folder
from check_tex import clean_source, figure_dirs, find_figure   # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "cme_frl_submission.tex"
OUT = ROOT / "overleaf_upload"

if subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "check_tex.py"), str(TEX)]).returncode:
    sys.exit("check_tex.py found problems; not building")

src = clean_source(TEX.read_text())
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / "figures").mkdir(parents=True)
shutil.copy2(TEX, OUT / TEX.name)

copied, missing = [], []
dirs = figure_dirs(TEX, src)
for name in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", src):
    f = find_figure(name, dirs)
    if f is None:
        missing.append(name)
        continue
    try:
        rel = Path(os.path.normpath(str(f))).relative_to(TEX.parent)
    except ValueError:   # a \graphicspath entry outside the .tex folder
        missing.append(f"{name} (outside {TEX.parent.name}/)")
        continue
    (OUT / rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(f, OUT / rel)
    copied.append(rel.as_posix())
if missing:
    sys.exit(f"figures not copied: {missing}")


def plain(t):
    t = " ".join(t.split())
    t = re.sub(r"\$([^$]*)\$", lambda m: re.sub(r"\\(hat|mathrm|text)\{([^}]*)\}", r"\2", m.group(1)), t)
    t = t.replace("\\times", "x").replace("\\kappa", "kappa").replace("\\tau", "tau")
    return t.replace("{", "").replace("}", "").replace("\\", "").replace("--", "-").strip()


hl = re.search(r"\\begin\{highlights\}(.*?)\\end\{highlights\}", src, re.S)
items = [plain(i) for i in re.split(r"\\item", hl.group(1))[1:]] if hl else []
(OUT / "highlights.txt").write_text("Highlights\n\n" + "".join(f"- {i}\n" for i in items))
print(f"overleaf_upload/: {TEX.name}, {len(copied)} figures ({', '.join(copied)}), {len(items)} highlights")
