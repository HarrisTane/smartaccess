#!/usr/bin/env python3

import subprocess
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def git(*args):
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT
    )

files = set(
    git(
        "ls-files", "-z",
        "--cached", "--others",
        "--exclude-standard"
    ).decode().split("\0")
)

patterns = {
    "Private Key": re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
    ),
    "AWS Access Key": re.compile(
        r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    ),
    "GitHub Token": re.compile(
        r"\b(?:ghp_|gho_|ghu_|ghs_|ghr_|github_pat_)"
        r"[A-Za-z0-9_]{20,}\b"
    )
}

errors = []
scanned = 0

for name in sorted(files):
    if not name:
        continue

    path = ROOT / name

    if not path.is_file():
        continue

    if (
        path.name == ".env"
        or (
            path.name.startswith(".env.")
            and not path.name.endswith(".example")
        )
        or path.suffix in {".jar", ".tfstate", ".tfplan", ".key"}
    ):
        errors.append((name, "Nicht versionierbare Datei"))
        continue

    if path.stat().st_size > 5_000_000:
        print("HINWEIS: Datei zu gross:", name)
        continue

    try:
        text = path.read_text()
    except UnicodeError:
        continue

    scanned += 1

    for number, line in enumerate(text.splitlines(), 1):
        for kind, pattern in patterns.items():
            if pattern.search(line):
                errors.append((f"{name}:{number}", kind))

if errors:
    for location, kind in errors:
        print(f"FAIL: {location}: {kind}")

    raise SystemExit("Secret-Pruefung fehlgeschlagen")

print(f"PASS: {scanned} Textdateien geprueft")
print("PASS: Keine verbotenen Dateitypen erkannt")
print("PASS: Keine erkannten Token- oder Schluesselmuster")
print("=== SECRET CHECK SUCCESS ===")
