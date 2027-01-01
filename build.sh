#!/usr/bin/env bash
# Build script — dijalankan Railway/Render sebelum server start
set -e

echo "=== Installing dependencies ==="
pip install -r requirements.txt

echo "=== Building database from dataset ==="
python scripts/import_dataset.py

echo "=== Build complete ==="
