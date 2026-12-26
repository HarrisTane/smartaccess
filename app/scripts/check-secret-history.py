#!/usr/bin/env python3

import subprocess
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

patterns = {
    "Private Key": re.compile(
        rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
    ),
    "AWS Access Key": re.compile(
        rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    ),
    "GitHub Token": re.compile(
        rb"\b(?:ghp_|gho_|ghu_|ghs_|ghr_|github_pat_)"
        rb"[A-Za-z0-9_]{20,}\b"
    )
}

def git(*args):
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT
    )

objects = git("rev-list", "--objects", "--all")

scanned = 0
findings = []
skipped = 0

for entry in objects.splitlines():
    parts = entry.split(b" ", 1)

    if len(parts) != 2:
        continue

    oid = parts[0].decode()
    name = parts[1].decode(errors="replace")

    kind = git("cat-file", "-t", oid).strip()

    if kind != b"blob":
        continue

    size = int(git("cat-file", "-s", oid))

    if size > 5_000_000:
        skipped += 1
        print("REVIEW: Grosses Git-Objekt:", name)
        continue

    path = Path(name)

    forbidden = (
        path.name == ".env"
        or path.suffix in {
            ".key", ".tfstate", ".tfplan", ".jar"
        }
        or (
            path.name.startswith(".env.")
            and not path.name.endswith(".example")
        )
    )

    if forbidden:
        findings.append(
            (name, oid, "Sensibler Dateityp")
        )

    content = git("cat-file", "blob", oid)

    scanned += 1

    for category, pattern in patterns.items():
        if pattern.search(content):
            findings.append((name, oid, category))

print("Gepruefte historische Git-Blobs:", scanned)
print("Uebersprungene grosse Blobs:", skipped)

if findings:
    for name, oid, category in findings:
        print("FAIL:", category, name, oid[:12])

    raise SystemExit("SECRET HISTORY CHECK FAILED")

if skipped:
    print("REVIEW: Historienpruefung nicht vollstaendig")
else:
    print("PASS: Keine erkannten Geheimnismuster in Git-Historie")

print("=== SECRET HISTORY CHECK FINISHED ===")
