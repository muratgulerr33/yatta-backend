#!/bin/bash
# Daphne ASGI server ile Django Channels'ı çalıştır
# WebSocket desteği için gerekli

cd "$(dirname "$0")"

# Virtual environment'i aktif et (eğer varsa)
if [ -d ".venv" ]; then
    source .venv/bin/activate
elif [ -d "venv" ]; then
    source venv/bin/activate
fi

# Daphne ile ASGI application'ı çalıştır
daphne -b 127.0.0.1 -p 8000 core.asgi:application
