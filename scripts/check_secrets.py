"""CI guard for common secret formats in tracked text. Not a full DLP system."""

import re
import subprocess
import sys
from pathlib import Path

patterns = [
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{36,}"),
    re.compile(rb"sk-(?:proj-)?[A-Za-z0-9_-]{32,}"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]
failed = []
for name in subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0"):
    if not name:
        continue
    path = Path(name)
    if path.suffix.lower() in [".png", ".jpg", ".gif", ".webp", ".pdf"]:
        continue
    data = path.read_bytes()
    if name == ".env" or any(p.search(data) for p in patterns):
        failed.append(name)
if failed:
    print("Potential secret material in: " + ", ".join(failed))
    sys.exit(1)
print("Tracked-file secret format check passed.")
