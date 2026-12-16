#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
  server|agent) rke2_type="$1" ;;
  *) printf 'Usage: %s server|agent\n' "$0" >&2; exit 2 ;;
esac

rke2_version='v1.37.3+rke2r1'
installer="$(mktemp)"
trap 'rm -f -- "$installer"' EXIT

curl -fsSL https://get.rke2.io -o "$installer"
sudo env INSTALL_RKE2_VERSION="$rke2_version" \
  INSTALL_RKE2_TYPE="$rke2_type" sh "$installer"

rke2 --version
