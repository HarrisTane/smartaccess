#!/usr/bin/env bash

set -euo pipefail

APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$APP"

PROJECT="${COMPOSE_PROJECT_NAME:-}"

if [[ "$PROJECT" != smartaccess-iam-test-* ]]; then
    echo "Setup nur fuer isolierte Testprojekte erlaubt." >&2
    echo "COMPOSE_PROJECT_NAME muss mit smartaccess-iam-test- beginnen." >&2
    exit 1
fi

if [[ ! -f .env ]]; then
    echo "Lokale .env fehlt." >&2
    exit 1
fi

for cmd in docker python3 git unzip; do
    command -v "$cmd" >/dev/null
done

python3 -c 'from lxml import etree'

echo "=== Konfiguration validieren ==="

python3 scripts/validate-iam.py

docker compose config --quiet

echo "=== Bestehende Installation schuetzen ==="

if [[ -n "$(docker compose ps -aq)" ]]; then
    echo "Testprojekt enthaelt bereits Container." >&2
    exit 1
fi

if [[ -n "$(docker volume ls -q \
    --filter "label=com.docker.compose.project=$PROJECT")" ]]; then
    echo "Testprojekt enthaelt bereits Volumes." >&2
    exit 1
fi

python3 - <<'PY'
import socket
import time

ports = (8080, 8081, 9000)

for attempt in range(30):
    blocked = []

    for port in ports:
        with socket.socket() as sock:
            sock.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_REUSEADDR,
                1
            )

            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                blocked.append(port)

    if not blocked:
        print("OK: Alle benoetigten Ports frei")
        break

    print(f"Warte auf Portfreigabe: {blocked}")
    time.sleep(2)

else:
    raise SystemExit(
        f"Ports weiterhin belegt: {blocked}"
    )
PY

echo "=== Connector bereitstellen ==="

JAR="midpoint/connectors/connector-keycloak-2.0.0.jar"
BUILD="midpoint/connector-build/connector-keycloak-2.0.0.jar"

if [[ ! -s "$JAR" ]]; then
    bash midpoint/connectors/build-connector.sh
    test -s "$BUILD"
    cp "$BUILD" "$JAR"
fi

unzip -tq "$JAR"

echo "OK: Connector vorhanden und ZIP-Integritaet bestaetigt"

echo "=== Container starten ==="

docker compose up -d --build

echo "=== Dienste pruefen ==="
python3 scripts/wait-ready.py

echo "=== Keycloak initialisieren ==="

python3 scripts/init-keycloak.py

echo "=== midPoint initialisieren ==="

python3 scripts/init-midpoint.py

echo "=== Funktionale IAM-Abnahmetests ==="

python3 -u scripts/test-iam.py

echo "=== Secret-Pruefung ==="

python3 scripts/check-secrets.py

echo "=== Containerstatus ==="

docker compose ps

echo "=== SMARTACCESS IAM SETUP SUCCESS ==="
