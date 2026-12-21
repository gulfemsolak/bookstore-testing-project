"""Build report/Bookstore_Test_Report.docx from report/report.md.

Pre-processing (written to report/report_expanded.md, so the converted text can be inspected):
- `{{include:<path>}}` inserts a document from the repository with its H1 removed and every heading demoted one
  level; `{{include:<path>|# Heading}}` replaces the removed H1 with the given heading.
- `{{traceability_summary}}` inserts requirement -> #tests -> design IDs from docs/02_traceability.md.
- Images whose file does not exist are replaced by a visible `[MISSING SCREENSHOT Sxx]` placeholder and listed.
- After the title-page table: page break, a Word TOC field (marked dirty, so Word offers to update it), page break.
Post-processing: grid borders are added to every table (pandoc's default table style has none).

Requires: pip install -r requirements-report.txt  (pypandoc_binary bundles pandoc)
Usage:    python tools/build_report.py
"""
import re
import sys
import zipfile
from pathlib import Path

import pypandoc

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "report"
SRC, EXPANDED, OUT = REPORT / "report.md", REPORT / "report_expanded.md", REPORT / "Bookstore_Test_Report.docx"
PAGE_BREAK = '\n```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```\n'


BORDERS = ('<w:tblBorders>' + "".join(
    f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
    for side in ("top", "left", "bottom", "right", "insideH", "insideV")) + '</w:tblBorders>')


TOC = ('\n```{=openxml}\n<w:sdt><w:sdtPr><w:docPartObj><w:docPartGallery w:val="Table of Contents"/>'
       '<w:docPartUnique/></w:docPartObj></w:sdtPr><w:sdtContent>'
       '<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>Table of Contents</w:t></w:r></w:p>'
       '<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
       '<w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r>'
       '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
       '<w:r><w:t>Open in Word and choose Update Field (or press F9) to build the table of contents.</w:t></w:r>'
       '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:sdtContent></w:sdt>\n```\n')


def add_table_borders(docx):
    """Give every table grid borders. tblBorders must precede tblLayout/tblLook in w:tblPr (OOXML order)."""
    tmp = docx.with_suffix(".tmp")
    with zipfile.ZipFile(docx) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                xml = data.decode("utf-8")
                xml = re.sub(r"(<w:tblPr>(?:(?!</w:tblPr>).)*?)(<w:tblLayout|<w:tblCellMar|<w:tblLook|</w:tblPr>)",
                             lambda m: m.group(1) + BORDERS + m.group(2), xml, flags=re.S)
                data = xml.encode("utf-8")
            zout.writestr(item, data)
    tmp.replace(docx)


def include(path, heading):
    text = (ROOT / path).read_text(encoding="utf-8")
    out, in_code, dropped_h1 = [], False, False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
            if line.strip() == "```mermaid":
                line = "```text"  # Mermaid is not rendered in DOCX; the source is kept as text
        elif not in_code and re.match(r"#+ ", line):
            if line.startswith("# ") and not dropped_h1:
                dropped_h1 = True
                if heading:
                    out.append(heading)
                continue
            line = "#" + line
        out.append(line)
    return "\n".join(out)


def traceability_summary():
    text = (ROOT / "docs" / "02_traceability.md").read_text(encoding="utf-8")
    section = text.split("## 1.", 1)[1].split("## 2.", 1)[0]
    rows = ["| Requirement | # tests | Design IDs exercised |", "|---|---|---|"]
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0].startswith("REQ-"):
            rows.append(f"| {cells[0]} | {cells[1]} | {cells[2]} |")
    return "\n".join(rows)


def main():
    text = SRC.read_text(encoding="utf-8")
    text = re.sub(r"\{\{include:([^}|]+)(?:\|([^}]+))?\}\}", lambda m: include(m.group(1), m.group(2)), text)
    text = text.replace("{{traceability_summary}}", traceability_summary())
    text = text.replace("<br>", "; ")
    text = text.replace("\n# 1. ", PAGE_BREAK + TOC + PAGE_BREAK + "\n# 1. ", 1)

    missing, figures = [], []

    def image(m):
        caption, rel = m.group(1), m.group(2)
        if (REPORT / rel).exists():
            # "S08 — text" -> "Figure N: text (S08)"; the S-id links the figure to evidence/screenshots/
            sid, _, text_ = caption.partition(" — ")
            figures.append(sid)
            text_ = text_[:1].upper() + text_[1:]
            return f"![Figure {len(figures)}: {text_ or sid} ({sid})]({rel}){{width=100%}}"
        sid = re.search(r"S\d+[a-z]?", Path(rel).name)
        missing.append(Path(rel).name)
        return f"**[MISSING SCREENSHOT {sid.group(0) if sid else rel}]** — {caption}"

    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", image, text)
    EXPANDED.write_text(text, encoding="utf-8")
    pypandoc.convert_file(str(EXPANDED), "docx", outputfile=str(OUT), format="markdown",
                          extra_args=[f"--resource-path={REPORT}"])
    add_table_borders(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KiB) from {EXPANDED.relative_to(ROOT)}")
    print(f"figures: {len(figures)} ({', '.join(figures)})")
    print("missing screenshots: " + (", ".join(missing) if missing else "none"))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
