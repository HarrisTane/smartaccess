#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="2.0.0"
UPSTREAM="$(cat "$DIR/patches/upstream-commit.txt")"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "=== OpenStandia Connector herunterladen ==="

git clone --branch "v${VERSION}" --depth 1 \
  https://github.com/openstandia/connector-keycloak.git \
  "$WORK/source"

cd "$WORK/source"

test "$(git rev-parse HEAD)" = "$UPSTREAM"

echo "=== SmartAccess-Patch anwenden ==="

git apply --check \
  "$DIR/patches/keycloak-2.0.0-full-user-representation.patch"

git apply \
  "$DIR/patches/keycloak-2.0.0-full-user-representation.patch"

echo "=== Connector bauen ==="

docker run --rm \
  -v "$WORK/source:/workspace" \
  -v smartaccess-maven-cache:/root/.m2 \
  -w /workspace \
  maven:3.9-eclipse-temurin-21@sha256:99e61abcff91a9b1333463bd8451fb18495d6eba9250ac66a338b518f8278320 \
  sh -ec '
    trap '\''chown -R "$1:$2" /workspace/target'\'' EXIT
    mvn -B clean package -DskipTests -DskipITs
  ' sh "$(id -u)" "$(id -g)"

JAR="target/connector-keycloak-${VERSION}.jar"

test -s "$JAR"
unzip -tq "$JAR"

mkdir -p "$DIR/../connector-build"

cp "$JAR" "$DIR/../connector-build/"

echo "=== BUILD SUCCESS ==="

shasum -a 256 "$DIR/../connector-build/connector-keycloak-${VERSION}.jar"

echo "Der laufende Connector wurde nicht ersetzt."
