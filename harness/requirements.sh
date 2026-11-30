#!/usr/bin/env bash
set -euo pipefail

VENV_DIR="${1:-.venv}"

echo "==> Creating virtual environment ($VENV_DIR)..."
python3 -m venv "$VENV_DIR"

echo "==> Activating..."
source "$VENV_DIR/bin/activate"

echo "==> Upgrading pip..."
pip install --upgrade pip --quiet

echo "==> Installing prompt_toolkit..."
pip install "prompt_toolkit>=3.0" --quiet

echo "==> Done. Activate with: source $VENV_DIR/bin/activate"
