#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -B sources/build.py
python -B sources/specimens.py
