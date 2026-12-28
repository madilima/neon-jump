#!/bin/sh
# Abre o jogo. Na primeira vez, instala o Pygame e o numpy dentro desta pasta (.venv).
cd "$(dirname "$0")" || exit 1
if ! .venv/bin/python -c "import numpy, pygame" >/dev/null 2>&1; then
    echo "Preparando o jogo pela primeira vez..."
    python3 -m venv --clear .venv || exit 1
    .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt || exit 1
fi
exec .venv/bin/python jogo.py
