"""The image's health check: does the backend answer on its own port? (ADR 20)

The backend refuses a caller whose Host header is not on its list (ADR 1). When
ACE_ALLOWED_HOSTS replaces the list, this asks under the first name on it, so
the check passes however the container's port is published.
"""

import os
import sys
import urllib.request

port = os.environ.get("ACE_PORT", "").strip() or "8000"
allowed = [name.strip() for name in os.environ.get("ACE_ALLOWED_HOSTS", "").split(",")]
host = next((name for name in allowed if name), f"127.0.0.1:{port}")
request = urllib.request.Request(f"http://127.0.0.1:{port}/api/v1/health", headers={"Host": host})
try:
    with urllib.request.urlopen(request, timeout=4) as response:
        sys.exit(0 if response.status == 200 else 1)
except OSError as error:
    print(f"healthcheck: {error}")
    sys.exit(1)
