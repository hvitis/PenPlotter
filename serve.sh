#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${1:-8000}"

python3 "${ROOT_DIR}/scripts/build_site.py"
exec python3 "${ROOT_DIR}/scripts/serve.py" --dir _site --port "${PORT}"
