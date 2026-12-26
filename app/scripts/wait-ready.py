#!/usr/bin/env python3

import subprocess
import urllib.request
import time

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({})
)

for attempt in range(60):
    try:
        with opener.open(
            "http://127.0.0.1:9000/health/ready",
            timeout=3
        ) as response:
            if response.status == 200:
                print("OK: Keycloak ready", flush=True)
                break
    except Exception:
        pass

    time.sleep(3)
else:
    raise SystemExit("Keycloak nicht bereit")

container = subprocess.check_output(
    ["docker", "compose", "ps", "-q", "midpoint"],
    text=True
).strip()

assert container, "midPoint-Container fehlt"

for attempt in range(60):
    status = subprocess.check_output(
        [
            "docker", "inspect",
            "--format", "{{.State.Health.Status}}",
            container
        ],
        text=True
    ).strip()

    if status == "healthy":
        print("OK: midPoint healthy", flush=True)
        break

    if attempt % 5 == 0:
        print("midPoint Health:", status, flush=True)

    time.sleep(3)
else:
    raise SystemExit("midPoint nicht healthy")

print("=== SERVICES READY ===")
