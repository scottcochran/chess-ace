"""Download the OPA program for the image's policies stage and check it (ADR 20).

    python -I fetch_opa.py VERSION ARCH TARGET

ARCH is Docker's name for the processor, amd64 or arm64. The sha256 expected for
each is read from OPA_SHA256_AMD64 and OPA_SHA256_ARM64, which the Dockerfile
states. A file that does not match is not written.
"""

import hashlib
import os
import sys
import urllib.request
from pathlib import Path

RELEASES = "https://github.com/open-policy-agent/opa/releases/download"


def main(version: str, arch: str, target: str) -> None:
    if arch not in ("amd64", "arm64"):
        raise SystemExit(f"fetch_opa: no OPA is pinned for {arch!r}")
    expected = os.environ.get(f"OPA_SHA256_{arch.upper()}", "")
    if len(expected) != 64:
        raise SystemExit(f"fetch_opa: OPA_SHA256_{arch.upper()} is not a sha256")
    url = f"{RELEASES}/v{version}/opa_linux_{arch}_static"
    with urllib.request.urlopen(url, timeout=120) as response:
        program = response.read()
    found = hashlib.sha256(program).hexdigest()
    if found != expected:
        raise SystemExit(f"fetch_opa: {url} has sha256 {found}, not {expected}")
    path = Path(target)
    path.write_bytes(program)
    path.chmod(0o755)
    print(f"fetch_opa: OPA {version} for {arch}, sha256 {found}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
