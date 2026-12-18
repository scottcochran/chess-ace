"""Builds the policy bundle with OPA. Run with ``uv run ace-policies``."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCES = ROOT / "policies"
BUNDLE = ROOT / "build" / "bundle.tar.gz"
LEFT_OUT = ("cases", "tests")


def checks(agent: str) -> tuple[str, ...]:
    """What an agent's policy decides. Only chat draws on the board."""
    return {"chat": ("pre", "post", "marks"), "bot": ("pre", "choose", "post")}.get(
        agent, ("pre", "post")
    )


def entrypoints(sources: Path = SOURCES) -> list[str]:
    """Each agent's decisions: before and after its model call, and on drawings."""
    agents = sorted(path.stem for path in (sources / "agents").glob("*.rego"))
    return [f"ace/agents/{agent}/{check}" for agent in agents for check in checks(agent)]


def revision(sources: Path = SOURCES) -> str:
    """A hash of everything that goes into the bundle."""
    digest = hashlib.sha256()
    for path in sorted(sources.rglob("*")):
        name = path.relative_to(sources)
        if path.suffix in (".rego", ".json") and name.parts[0] not in LEFT_OUT:
            digest.update(name.as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()[:16]


def build(sources: Path = SOURCES, target: Path = BUNDLE, tested: bool = True) -> None:
    """Test the policies, then compile them.

    ``tested`` is False only for policies that were broken on purpose, to see
    that the backend's own tests catch them (ADR 19).
    """
    opa = shutil.which("opa")
    if opa is None:
        raise SystemExit("OPA was not found. Install it with: brew install opa")
    # Run beside the folder, so that the bundle holds no paths from this machine.
    folder, name = sources.parent, sources.name
    if tested:
        _run(folder, opa, "check", "--strict", name)
        # The bot's policy finds every legal move, which takes seconds in OPA's interpreter.
        _run(folder, opa, "test", "--timeout", "120s", name)
    target.parent.mkdir(parents=True, exist_ok=True)
    options = [
        "--target",
        "wasm",
        "--revision",
        revision(sources),
        "--output",
        str(target.resolve()),
    ]
    for ignored in LEFT_OUT:
        options += ["--ignore", ignored]
    for entrypoint in entrypoints(sources):
        options += ["--entrypoint", entrypoint]
    _run(folder, opa, "build", *options, name)


def _run(folder: Path, *command: str) -> None:
    result = subprocess.run(command, cwd=folder, capture_output=True, text=True)
    if result.returncode:
        sys.stderr.write(result.stdout + result.stderr)
        raise SystemExit(f"opa {command[1]} failed.")


def main() -> None:
    build()
    print(json.dumps({"bundle": str(BUNDLE), "revision": revision()}))


if __name__ == "__main__":
    main()
