"""The records, read at build time and parsed strictly: a file or a line that is not as expected raises, so the
generator prints ERROR and the build fails (docs/adr/0015-generated-diagrams.md, "Code as a check").

Paths are relative to the repository root. Every read is of the working tree: no source is pinned at a
commit (docs/adr/0016-public-repository-and-ci.md, "Still left").
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]


class RecordError(Exception):
    """A record or a file no longer says what a diagram expects."""


def read(rel):
    p = ROOT / rel
    if not p.is_file():
        raise RecordError(f"{rel}: no such file")
    return p.read_text(encoding="utf-8")


def expect(what, found, expected):
    """Compare what a file says with what the diagram records, both ways."""
    if found != expected:
        raise RecordError(f"{what}: the file says {found!r}, the diagram expects {expected!r}")


_ADR_FILE = re.compile(r"(\d{4})-[a-z0-9-]+\.md")
_ADR_TITLE = re.compile(r"# (\d+)\. (.+)")
_ADR_STATUS = re.compile(r"- \*\*Status:\*\* (Accepted|Proposed|Superseded|Rejected)\b(.*)")
_ADR_DATE = re.compile(r"- \*\*Date:\*\* (\d{4}-\d{2}-\d{2})")
_ADR_LINK = re.compile(r"\[ADR (\d+)\]\(")


def adrs():
    """Every ADR in docs/adr, in order: number, title, status, the rest of its status line, date, and the other
    ADRs its text links to."""
    out = []
    for p in sorted((ROOT / "docs/adr").glob("*.md")):
        rel = f"docs/adr/{p.name}"
        m = _ADR_FILE.fullmatch(p.name)
        if not m:
            raise RecordError(f"{rel}: not named NNNN-slug.md")
        lines = p.read_text(encoding="utf-8").split("\n")
        t = _ADR_TITLE.fullmatch(lines[0])
        if not t or int(t.group(1)) != int(m.group(1)):
            raise RecordError(f"{rel}: its first line is not '# {int(m.group(1))}. <title>'")
        s = _ADR_STATUS.fullmatch(lines[2]) if len(lines) > 2 else None
        d = _ADR_DATE.fullmatch(lines[3]) if len(lines) > 3 else None
        if not s or not d:
            raise RecordError(f"{rel}: lines 3 and 4 are not its Status and its Date")
        n = int(t.group(1))
        cites = sorted({int(x) for x in _ADR_LINK.findall("\n".join(lines))} - {n})
        out.append({"n": n, "title": t.group(2), "status": s.group(1), "status_note": s.group(2).strip(" .()"),
                    "date": d.group(1), "cites": cites, "file": rel})
    if [a["n"] for a in out] != list(range(1, len(out) + 1)):
        raise RecordError("docs/adr: the records are not numbered 1 to n without a gap")
    return out


def md_table(rel, heading):
    """The rows of the first table under `heading` (a full heading line) of a Markdown file, cells stripped."""
    lines = read(rel).split("\n")
    if heading not in lines:
        raise RecordError(f"{rel}: no heading {heading!r}")
    rows = []
    for ln in lines[lines.index(heading) + 1:]:
        if ln.startswith("|"):
            rows.append([c.strip() for c in ln.strip().strip("|").split("|")])
        elif rows:
            break
        elif ln.startswith("#"):
            break
    if len(rows) < 3 or not set("".join(rows[1])) <= set("-: "):
        raise RecordError(f"{rel}: no table under {heading!r}")
    return rows[0], rows[2:]


def plain(md):
    """A Markdown cell as the library's rich text: links become their text; bold and code stay."""
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", md)
