#!/bin/bash

# ADIM 3B — LOCAL BACKEND: check + commit + push

set -euo pipefail
cd /Users/apple/Desktop/apps/backend

git status -sb
git diff --stat

# Güvenlik: tracked env varsa DUR

git ls-files | egrep '(^\.env$|^\.env\.|env\.local$|env\.production$)' && { echo "STOP: env tracked"; exit 1; } || true

# Güvenlik: untracked/staged dump/sql/env varsa DUR

git status --porcelain | egrep '\.sql$|dump|(^\?\? \.env$)|(^\?\? \.env\.)' && { echo "STOP: dump/sql/env göründü"; exit 1; } || true

# venv zorunlu

[ -d .venv ] || { echo "STOP: .venv yok"; exit 1; }
source .venv/bin/activate

python -m pip install -r requirements.txt
python manage.py check
python manage.py makemigrations --check --dry-run

git add -A

# staged dump/sql/env kontrol (çıktı varsa DUR)

git diff --cached --name-only | egrep '(^\.env$|^\.env\.|\.sql$|dump)' && { echo "STOP: env/dump staged"; exit 1; } || true

git commit -m "feat: realtime chat + livekit v1" || true
git push origin main

git status -sb
git log -1 --oneline
echo "READY_FOR_ADIM_4"

