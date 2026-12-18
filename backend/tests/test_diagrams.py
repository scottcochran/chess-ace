"""The committed diagrams are the ones the tree produces (ADR 15).

Regenerates the diagram family and fails if any SVG or the manifest differs from the committed
bytes, or if the generator reports a warning, an error or moved anchors. A diagram reads records
and code when it is built, so a change to something a diagram draws fails here until the diagram
is amended:

    uv run --no-project --python 3.13 python diagrams/gen-ace-family.py

The generator writes in place, so the test puts back the bytes it found, whatever the result.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAMILY = ROOT / "diagrams" / "ace"
GENERATOR = ROOT / "diagrams" / "gen-ace-family.py"


def outputs() -> dict[Path, bytes]:
    return {p: p.read_bytes() for p in sorted([*FAMILY.glob("*.svg"), FAMILY / "manifest.json"])}


def test_the_family_is_pinned_to_this_python():
    assert sys.version_info[:2] == (3, 13), "the diagram family is generated under Python 3.13"


def test_committed_diagrams_are_what_the_tree_produces():
    before = outputs()
    assert len(before) > 1, "no diagrams found"
    try:
        run = subprocess.run(
            [sys.executable, "-B", str(GENERATOR)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=300,
        )
        after = outputs()
    finally:
        for path in FAMILY.glob("*.svg"):
            if path not in before:
                path.unlink()
        for path, data in before.items():
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)

    report = run.stdout + run.stderr
    flagged = [
        line
        for line in report.splitlines()
        if line.lstrip().startswith(("WARNING", "ERROR", "NOTE ", "Traceback"))
    ]
    assert not flagged, "the generator reported:\n" + "\n".join(flagged)
    assert run.returncode == 0, report

    new = sorted(p.name for p in after if p not in before)
    changed = sorted(p.name for p in before if after.get(p) != before[p])
    assert not new, f"diagrams that are not committed: {new}"
    assert not changed, (
        f"out of date: {changed}. Something these diagrams read has changed; "
        "amend the diagram and regenerate (diagrams/README.md)."
    )
