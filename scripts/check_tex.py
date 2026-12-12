"""
check_tex.py: static checks of the paper source, for machines without a TeX engine.

Checks: every \\includegraphics file exists (searched as LaTeX does: next to the .tex,
then each \\graphicspath directory); every \\ref and \\eqref has a \\label, and every
label is unique; every citation key has a \\bibitem, and every \\bibitem is cited;
\\begin/\\end environments nest correctly; braces balance outside comments and verbatim;
em dashes in the text, outside the bibliography (a warning: the project rule covers
presentations and scripts); highlights are at most 85 characters (Elsevier limit) after
stripping simple math markup.

Parsing: verbatim, Verbatim, lstlisting and minted bodies and \\verb arguments are blanked
before any check (line numbers kept). A %, { or } is escaped only after an odd number of
backslashes, so \\\\% (line break, then comment) and \\\\{ (line break, then group) are
read as LaTeX reads them.

This is not a substitute for compiling. It catches the errors that most often break a
compile or leave "??" in the PDF.

Usage:  python -I scripts/check_tex.py [path/to/paper.tex]     (exit code 1 on any problem)
build_overleaf.py imports clean_source(), figure_dirs() and find_figure() from here, so the
two scripts always look for figures in the same places.
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG_EXTS = ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps")   # pdfLaTeX tries .pdf before .png
VERBATIM_ENVS = ("verbatim", "verbatim*", "Verbatim", "lstlisting", "minted")
COMMENT_RE = re.compile(r"(?<!\\)((?:\\\\)*)%.*")   # % after an even run of backslashes


def strip_comment(line):
    """Drop a LaTeX comment: % is escaped only after an odd number of backslashes."""
    return COMMENT_RE.sub(r"\1", line)


def _blank(text):
    return re.sub(r"[^\n]", " ", text)


def clean_source(raw):
    """Blank verbatim bodies and \\verb arguments, then drop comments. Line numbers are kept."""
    envs = "|".join(re.escape(e) for e in VERBATIM_ENVS)
    raw = re.sub(r"(\\begin\{(" + envs + r")\}(?:\{[^}\n]*\})?)(.*?)(\\end\{\2\})",
                 lambda m: m.group(1) + _blank(m.group(3)) + m.group(4), raw, flags=re.S)
    raw = re.sub(r"\\verb\*?([^a-zA-Z\s*])(.*?)\1", lambda m: " " * len(m.group(0)), raw)
    return "\n".join(strip_comment(l) for l in raw.splitlines())


def figure_dirs(tex_path, src):
    """Directories LaTeX searches for \\includegraphics: the .tex's own folder, then \\graphicspath."""
    base = tex_path.parent
    gdirs = re.findall(r"\\graphicspath\{((?:\{[^}]*\})+)\}", src)
    extra = [base / g for g in re.findall(r"\{([^}]*)\}", gdirs[0])] if gdirs else []
    return [base] + [d for d in extra if d != base]


def find_figure(name, dirs):
    """First existing file for an \\includegraphics name (extension outer, directory inner, as graphicx)."""
    for ext in FIG_EXTS:
        for d in dirs:
            f = d / (name + ext)
            if f.is_file():
                return f
    return None


def show(p):
    """Path for messages: repo-relative inside the repo, else as given; never raises."""
    p = Path(os.path.normpath(str(p)))
    try:
        return p.relative_to(ROOT).as_posix() or "."
    except ValueError:   # outside the repo (e.g. a test .tex in a scratch folder)
        return str(p)


def main():
    tex_path = (Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "cme_frl_submission.tex").resolve()
    raw = tex_path.read_text()
    src = clean_source(raw)
    problems = []

    def lineno(pos):
        return src.count("\n", 0, pos) + 1

    dirs = figure_dirs(tex_path, src)
    for m in re.finditer(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", src):
        name = m.group(1)
        if find_figure(name, dirs) is None:
            problems.append(f"line {lineno(m.start())}: figure '{name}' not found in {[show(d) for d in dirs]}")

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
            opened = ("\\begin{" + stack[-1][0] + "} at line " + str(lineno(stack[-1][1]))) if stack else "nothing open"
            problems.append(f"line {lineno(m.start())}: \\end{{{env}}} does not match {opened}")
        else:
            stack.pop()
    for env, pos in stack:
        problems.append(f"line {lineno(pos)}: \\begin{{{env}}} never closed")

    open_pos = []
    for i, ch in enumerate(src):
        if ch in "{}":
            j = i
            while j > 0 and src[j - 1] == "\\":
                j -= 1
            if (i - j) % 2:   # odd run of backslashes: \{ or \}, an escaped brace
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


if __name__ == "__main__":
    main()
