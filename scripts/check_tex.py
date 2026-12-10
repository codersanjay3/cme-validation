"""
check_tex.py: static checks of the paper source, for machines without a TeX engine.

Checks: every \\includegraphics file exists under figures/; every \\ref and \\eqref has a
\\label, and every label is unique; every citation key has a \\bibitem, and every
\\bibitem is cited; \\begin/\\end environments nest correctly; braces balance outside
comments and verbatim; em dashes in the text, outside the bibliography (a warning:
the project rule covers presentations and scripts); highlights are at most 85 characters
(Elsevier limit) after stripping simple math markup.

This is not a substitute for compiling. It catches the errors that most often break a
compile or leave "??" in the PDF.

Usage:  python -I scripts/check_tex.py [path/to/paper.tex]     (exit code 1 on any problem)
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
tex_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "cme_frl_submission.tex"
raw = tex_path.read_text()
# drop comments (unescaped %) but keep line numbers
lines = [re.sub(r"(?<!\\)%.*", "", l) for l in raw.splitlines()]
src = "\n".join(lines)
problems = []


def lineno(pos):
    return src.count("\n", 0, pos) + 1


gdirs = re.findall(r"\\graphicspath\{((?:\{[^}]*\})+)\}", src)
gpaths = [tex_path.parent / g for g in re.findall(r"\{([^}]*)\}", gdirs[0])] if gdirs else [tex_path.parent]
for m in re.finditer(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", src):
    name = m.group(1)
    hits = [p / (name + ext) for p in gpaths + [tex_path.parent] for ext in ("", ".png", ".pdf", ".jpg", ".eps")]
    if not any(h.is_file() for h in hits):
        problems.append(f"line {lineno(m.start())}: figure '{name}' not found in {[str(p.relative_to(ROOT)) for p in gpaths]}")

labels = [(m.group(1), m.start()) for m in re.finditer(r"\\label\{([^}]+)\}", src)]
seen = {}
for k, pos in labels:
    if k in seen:
        problems.append(f"line {lineno(pos)}: duplicate label '{k}' (first at line {lineno(seen[k])})")
    seen.setdefault(k, pos)
for m in re.finditer(r"\\(?:eq|auto|c|C)?ref\{([^}]+)\}", src):
    for k in m.group(1).split(","):
        if k.strip() not in seen:
            problems.append(f"line {lineno(m.start())}: \\ref to undefined label '{k.strip()}'")

items = {m.group(1).strip(): m.start() for m in re.finditer(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", src)}
cited = set()
for m in re.finditer(r"\\cite[a-zA-Z]*\*?(?:\[[^\]]*\]){0,2}\{([^}]+)\}", src):
    for k in m.group(1).split(","):
        k = k.strip()
        cited.add(k)
        if k not in items:
            problems.append(f"line {lineno(m.start())}: citation '{k}' has no \\bibitem")
for k, pos in items.items():
    if k not in cited:
        problems.append(f"line {lineno(pos)}: \\bibitem '{k}' is never cited (warning)")

stack = []
for m in re.finditer(r"\\(begin|end)\{([^}]+)\}", src):
    kind, env = m.groups()
    if kind == "begin":
        stack.append((env, m.start()))
    elif not stack or stack[-1][0] != env:
        problems.append(f"line {lineno(m.start())}: \\end{{{env}}} does not match "
                        f"{'\\\\begin{' + stack[-1][0] + '} at line ' + str(lineno(stack[-1][1])) if stack else 'nothing open'}")
    else:
        stack.pop()
for env, pos in stack:
    problems.append(f"line {lineno(pos)}: \\begin{{{env}}} never closed")

depth, open_pos = 0, []
for i, ch in enumerate(src):
    if ch in "{}" and i > 0 and src[i - 1] == "\\":
        continue
    if ch == "{":
        open_pos.append(i)
    elif ch == "}":
        if not open_pos:
            problems.append(f"line {lineno(i)}: unmatched closing brace")
        else:
            open_pos.pop()
for i in open_pos:
    problems.append(f"line {lineno(i)}: unclosed opening brace")

bib_start = raw.find("\\begin{thebibliography}")
n_dash = [raw.count(chr(10), 0, m.start()) + 1 for m in re.finditer("\u2014|(?<!-)---(?!-)", raw)
          if bib_start < 0 or m.start() < bib_start]
if n_dash:
    problems.append(f"{len(n_dash)} em dash(es) in the text, lines {n_dash} (warning)")

hl = re.search(r"\\begin\{highlights\}(.*?)\\end\{highlights\}", src, re.S)
if hl:
    for it in re.split(r"\\item", hl.group(1))[1:]:
        t = " ".join(it.split())
        t = re.sub(r"\$([^$]*)\$", lambda m: re.sub(r"\\(hat|mathrm|text)\{([^}]*)\}", r"\2", m.group(1)), t)
        t = re.sub(r"\\times", "x", t).replace("{", "").replace("}", "").replace("\\", "").replace("--", "-")
        if len(t) > 85:
            problems.append(f"highlight over 85 characters ({len(t)}): {t}")

warn = [p for p in problems if p.endswith("(warning)")]
err = [p for p in problems if p not in warn]
print(f"{tex_path.name}: {len(err)} problem(s), {len(warn)} warning(s)")
for p in err + warn:
    print("  " + p)
sys.exit(1 if err else 0)
