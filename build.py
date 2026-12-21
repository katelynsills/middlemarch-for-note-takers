#!/usr/bin/env python3
"""Build print-ready US Letter PDFs of Middlemarch with wide margins for notes.

Source text: Standard Ebooks single-page edition (public domain), in source/se.html.

Usage:
    python3 build.py                 # 2 paperback volumes of four Books each (default)
    python3 build.py --volumes 8     # 8 volumes, one per Book (as first published)
    python3 build.py --volumes 4     # 4 volumes, two Books each (as the 1872 collected edition)
    python3 build.py --volumes 1     # everything in one volume
    python3 build.py --only 1        # build just volume 1 (handy while tweaking)
"""

import argparse
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source" / "se.html"
BUILD = ROOT / "build"
OUTPUT = ROOT / "output"

XHTML = "{http://www.w3.org/1999/xhtml}"
EPUB_TYPE = "{http://www.idpf.org/2007/ops}type"

ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
WORDS = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"]

# How many blank ruled "Notes" pages follow each Book (one more is added if needed so the
# next Book starts on a right-hand page).
NOTES_PAGES = 4

warnings = set()


# ---------------------------------------------------------------- helpers

def tag(el):
    return el.tag.replace(XHTML, "")


def etype(el):
    return el.get(EPUB_TYPE, "")


def cls(el):
    return el.get("class", "")


def escape(text):
    """Escape plain text for LaTeX and normalise a few Unicode spaces."""
    text = re.sub(r"\s+", " ", text.replace("\u00a0", "\x00NBSP\x00"))
    out = []
    for ch in text:
        if ch in "&%$#_{}":
            out.append("\\" + ch)
        elif ch == "~":
            out.append(r"\textasciitilde{}")
        elif ch == "^":
            out.append(r"\textasciicircum{}")
        elif ch == "\\":
            out.append(r"\textbackslash{}")
        elif ch == "\u2060":  # word joiner: LaTeX won't break at an em dash without a space anyway
            continue
        elif ch == "\u200a":  # hair space between nested quote marks
            out.append(r"\,")
        else:
            out.append(ch)
    return "".join(out).replace("\x00NBSP\x00", "~")


def inline(el):
    """Render the inline content of an element (its text and children)."""
    parts = [escape(el.text or "")]
    for child in el:
        parts.append(inline_el(child))
        parts.append(escape(child.tail or ""))
    return "".join(parts)


def inline_el(el):
    t = tag(el)
    if t in ("em", "i", "cite"):
        return r"\emph{" + inline(el) + "}"
    if t == "b":
        return r"\textbf{" + inline(el) + "}"
    if t == "br":
        return "\\\\\n"
    if t in ("abbr", "span", "time", "a"):
        if "z3998:salutation" in etype(el):
            return r"\textsc{" + inline(el) + "}"
        return inline(el)
    warnings.add(f"inline <{t}> rendered as plain text")
    return inline(el)


# ---------------------------------------------------------------- blocks

def verse_lines(p):
    """A <p> of verse: <span> lines separated by <br/>; class i1/i2/... is indentation."""
    lines = []
    for child in p:
        if tag(child) == "span":
            indent = 0
            m = re.match(r"i(\d)", cls(child))
            if m:
                indent = int(m.group(1))
            if "elision" in cls(child):  # omitted lines (a vertical ellipsis in the source)
                lines.append(r"\verseline{\hspace*{3em}.\hspace{1em}.\hspace{1em}.\hspace{1em}.\hspace{1em}.}")
                continue
            pre = rf"\hspace*{{{indent}em}}" if indent else ""
            lines.append(r"\verseline{" + pre + inline(child).strip() + "}")
    if not lines:  # prose epigraph
        return r"\noindent " + inline(p).strip() + r"\par"
    return "\n".join(lines)


def epigraph(bq):
    out = [r"\begin{mmepigraph}"]
    stanzas = []
    for child in bq:
        t = tag(child)
        if t == "p":
            stanzas.append(verse_lines(child))
        elif t == "table":
            rows = []
            for tr in child.iter(XHTML + "tr"):
                tds = [td for td in tr if tag(td) == "td"]
                who = inline(tds[0]).strip()
                speech = "\n".join(verse_lines(p) for p in tds[1] if tag(p) == "p")
                rows.append(r"\speaker{" + who + "}\n" + speech)
            stanzas.append("\n".join(rows))
        elif t == "cite":
            out.append("\n\\stanzabreak\n".join(stanzas))
            stanzas = []
            out.append(r"\epicite{" + inline(child).strip() + "}")
        else:
            warnings.add(f"<{t}> in epigraph skipped")
    if stanzas:
        out.append("\n\\stanzabreak\n".join(stanzas))
    out.append(r"\end{mmepigraph}")
    return "\n".join(out)


def para(p):
    text = inline(p).strip()
    t = etype(p)
    if "z3998:valediction" in t or "z3998:signature" in t or "z3998:sender" in t:
        return r"\signoff{" + text + "}"
    return text + "\n"


def block(el):
    t = tag(el)
    et = etype(el)
    if t == "p":
        return para(el)
    if t == "blockquote":
        if "epigraph" in et:
            return epigraph(el)
        if "z3998:letter" in et:
            return r"\begin{mmletter}" + "\n" + "\n".join(block(c) for c in el) + "\n" + r"\end{mmletter}"
        if "z3998:verse" in et or "z3998:poem" in et:
            ps = [verse_lines(c) for c in el if tag(c) == "p"]
            return r"\begin{mmverse}" + "\n" + "\n\\stanzabreak\n".join(ps) + "\n" + r"\end{mmverse}"
        return r"\begin{quote}" + "\n" + "\n".join(block(c) for c in el) + "\n" + r"\end{quote}"
    if t == "br":  # stray line break between blocks in the source
        return ""
    if t == "hr":  # scene break
        return r"\scenebreak"
    if t in ("footer", "header", "div"):
        return "\n".join(block(c) for c in el)
    warnings.add(f"block <{t}> rendered inline")
    return inline(el) + "\n"


# ---------------------------------------------------------------- structure

def chapter(sec, book_mark):
    numeral = None
    body = []
    for child in sec:
        if tag(child) == "header":
            for h in child:
                if tag(h) == "h3":
                    numeral = "".join(h.itertext()).strip()
                elif tag(h) == "blockquote":
                    body.append(epigraph(h))
        else:
            body.append(block(child))
    head = rf"\mmchapter{{{numeral}}}{{{book_mark}}}"
    # The epigraph sits between the heading and the text.
    return head + "\n" + "\n".join(body)


def book(sec, n):
    title = sec.find(XHTML + "hgroup").find(XHTML + "p").text.strip()
    mark = rf"Book {ROMAN[n]}\enspace·\enspace {escape(title)}"
    out = [rf"\mmbook{{{ROMAN[n]}}}{{{escape(title)}}}"]
    for child in sec:
        if tag(child) == "section":
            out.append(chapter(child, mark))
    return title, "\n\n".join(out)


def prose_section(sec, heading_cmd):
    h = sec.find(XHTML + "h2")
    title = "".join(h.itertext()).strip()
    paras = [block(c) for c in sec if tag(c) != "h2"]
    return rf"{heading_cmd}{{{title}}}" + "\n" + "\n".join(paras)


def parse():
    root = ET.parse(SOURCE).getroot()
    body = root.find(XHTML + "body")
    sections = {s.get("id"): s for s in body.iter(XHTML + "section")}
    parts = {}
    ded = sections["dedication"].find(XHTML + "p")
    parts["dedication"] = inline(ded).strip()
    parts["prelude"] = prose_section(sections["preface"], r"\mmprose")
    parts["finale"] = prose_section(sections["epilogue"], r"\mmprose")
    parts["books"] = {}
    for n in range(1, 9):
        parts["books"][n] = book(sections[f"book-{n}"], n)
    return parts


# ---------------------------------------------------------------- volumes

def plan(volumes):
    if volumes == 8:
        return [[n] for n in range(1, 9)]
    if volumes == 2:
        return [[1, 2, 3, 4], [5, 6, 7, 8]]
    if volumes == 4:
        return [[1, 2], [3, 4], [5, 6], [7, 8]]
    if volumes == 1:
        return [list(range(1, 9))]
    sys.exit("--volumes must be 1, 2, 4 or 8")


def volume_tex(parts, books, vol_no, vol_count):
    first, last = books[0], books[-1]
    if len(books) == 1:
        subtitle = rf"Book {ROMAN[first]}\\[0.4em]\emph{{{parts['books'][first][0]}}}"
    else:
        subtitle = rf"Books {ROMAN[first]}–{ROMAN[last]}"
    vol_line = "" if vol_count == 1 else rf"Volume {WORDS[vol_no]} of {WORDS[vol_count]}"

    body = []
    if first == 1:
        body.append(parts["prelude"])
    # Each Book ends with its own notes pages and the next Book starts on a right-hand page,
    # so a bound volume can be cut apart cleanly at the Book boundaries.
    for n in books:
        body.append(parts["books"][n][1])
        if n == 8:
            body.append(parts["finale"])
        body.append(rf"\mmbookend{{{n}}}" + "\n" + rf"\mmnotes{{{NOTES_PAGES}}}")

    preamble = (ROOT / "template.tex").read_text(encoding="utf-8")
    return (preamble
            .replace("<<FONTPATH>>", (ROOT / "fonts").as_posix() + "/")
            .replace("<<SUBTITLE>>", subtitle)
            .replace("<<VOLUME>>", vol_line)
            .replace("<<DEDICATION>>", r"\mmdedication{" + parts["dedication"] + "}" if first == 1 else "")
            .replace("<<BODY>>", "\n\n".join(body)))


def run_latex(texfile):
    for _ in range(2):  # second pass fills in the contents page numbers
        r = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error", texfile.name],
            cwd=texfile.parent, capture_output=True, text=True)
        if r.returncode != 0:
            log = texfile.with_suffix(".log").read_text(errors="replace")
            err = log[log.find("\n!"):][:2000] if "\n!" in log else r.stdout[-2000:]
            sys.exit(f"LaTeX failed on {texfile.name}:\n{err}")


def spine_width(binding, pages, override=None):
    """Lulu: coil-bound covers have no spine; paperback spine = pages / 444 + 0.06 in."""
    if override is not None:
        return override
    return 0.0 if binding == "coil" else round(pages / 444 + 0.06, 3)


def cover_tex(parts, books, vol_no, vol_count, spine):
    first, last = books[0], books[-1]
    titles = [parts["books"][n][0] for n in books]
    if len(books) == 1:
        label, title, title_font = f"Book {ROMAN[first]}", titles[0], r"\fontsize{36}{42}\selectfont"
        label_y, title_y = 4.45, 3.65
    else:
        label = f"Books {ROMAN[first]}–{ROMAN[last]}"
        title = r"\\".join(titles)
        if len(books) == 2:
            title_font, label_y, title_y = r"\fontsize{26}{36}\selectfont", 4.5, 3.55
        else:
            title_font, label_y, title_y = r"\fontsize{20}{28}\selectfont", 4.6, 3.3
    vol_line = "" if vol_count == 1 else f"Volume {WORDS[vol_no]} of {WORDS[vol_count]}"
    # Back cover: all eight Books, with this volume's in gold.
    rows = []
    for n in range(1, 9):
        colour = "gilt" if n in books else "ink"
        rows.append(rf"\textcolor{{{colour}}}{{{{\scshape Book {ROMAN[n]}}}\enspace·\enspace\emph{{{parts['books'][n][0]}}}}}")
    spine_text = ""
    if spine >= 0.5:  # Lulu wants 0.125in clear on each side of spine text
        spine_label = f"Middlemarch\\enspace·\\enspace {label}"
        spine_text = (rf"\node[ink, rotate=-90, font=\fontsize{{12}}{{14}}\selectfont] "
                      rf"at ({8.625 + spine / 2:.4f}, 5.625) {{\spaced{{\scshape {spine_label}}}}};")
    width = 17.25 + spine
    return ((ROOT / "cover.tex").read_text(encoding="utf-8")
            .replace("<<FONTPATH>>", (ROOT / "fonts").as_posix() + "/")
            .replace("<<WIDTH>>", f"{width:.4f}")
            .replace("<<SPINE>>", f"{spine:.4f}")
            .replace("<<BOOKLABEL>>", label)
            .replace("<<BOOKTITLE>>", title)
            .replace("<<TITLEFONT>>", title_font)
            .replace("<<LABELY>>", str(label_y))
            .replace("<<TITLEY>>", str(title_y))
            .replace("<<VOLUME>>", vol_line)
            .replace("<<BOOKLIST>>", r"\\".join(rows))
            .replace("<<SPINETEXT>>", spine_text))


def page_count(pdf):
    """Read the page count from XeLaTeX's log ("Output written on ... (N pages)")."""
    log = pdf.with_suffix(".log").read_text(errors="replace")
    m = re.search(r"Output written on .*?\((\d+) pages?", log, re.S)
    if not m:
        sys.exit(f"Could not find the page count in {pdf.with_suffix('.log').name}")
    return int(m.group(1))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--volumes", type=int, choices=[1, 2, 4, 8], default=2,
                    help="how many volumes to split the eight Books into (default 2)")
    ap.add_argument("--only", type=int, metavar="N", help="build only volume N")
    ap.add_argument("--binding", choices=["coil", "paperback"], default="paperback",
                    help="sets the cover's spine width (coil-bound covers have none)")
    ap.add_argument("--spine", type=float, metavar="INCHES",
                    help="use this spine width instead of the formula (to match Lulu's cover template)")
    args = ap.parse_args()

    parts = parse()
    BUILD.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)
    vols = plan(args.volumes)
    if args.only is not None and not 1 <= args.only <= len(vols):
        sys.exit(f"--only must be between 1 and {len(vols)} for a {len(vols)}-volume edition")
    for i, books in enumerate(vols, 1):
        if args.only is not None and i != args.only:
            continue
        name = (f"Middlemarch-Vol{i}-of-{len(vols)}" if len(vols) > 1 else "Middlemarch")
        tex = BUILD / f"{name}.tex"
        tex.write_text(volume_tex(parts, books, i, len(vols)), encoding="utf-8")
        run_latex(tex)
        pdf = OUTPUT / f"{name}.pdf"
        shutil.copy(tex.with_suffix(".pdf"), pdf)
        pages = page_count(tex.with_suffix(".pdf"))
        spine = spine_width(args.binding, pages, args.spine)
        ctex = BUILD / f"{name}-cover.tex"
        ctex.write_text(cover_tex(parts, books, i, len(vols), spine), encoding="utf-8")
        run_latex(ctex)
        cpdf = OUTPUT / f"{name}-cover.pdf"
        shutil.copy(ctex.with_suffix(".pdf"), cpdf)
        print(f"{pdf.name}: {pages} pages; cover {17.25 + spine:.3f} x 11.25 in "
              f"({args.binding}, spine {spine:.3f} in)")
    for w in sorted(warnings):
        print("warning:", w)


if __name__ == "__main__":
    main()
