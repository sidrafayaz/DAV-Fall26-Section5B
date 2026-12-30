#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python_bin="${CITYLIGHT_PYTHON:-python3}"
if [[ -z "${CITYLIGHT_PYTHON:-}" && -x ../.venv/bin/python ]]; then
  python_bin=../.venv/bin/python
fi
# Exported data are supplied. Rebuild only when explicitly requested.
if [[ "${1:-}" == '--rebuild' ]]; then
  "$python_bin" pipeline.py > output/rebuild.log
  "$python_bin" model/build_model.py
fi
port="${CITYLIGHT_PORT:-8766}"
printf 'CityLight opens at http://127.0.0.1:%s/web/\nPress Ctrl+C to stop.\n' "$port"
exec "$python_bin" -m http.server "$port" --bind 127.0.0.1
