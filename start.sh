#!/bin/bash
SCRIPT_DIR="$(cd -- "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

echo "=================================="
echo "Mirror World - 启动中..."
echo "=================================="

if [ ! -d "backend" ]; then
    echo "Error: please run this script from the project root"
    exit 1
fi

if [ ! -f "backend/.env" ]; then
    echo "Warning: backend/.env was not found"
    echo "Copy backend/.env.example and configure an API key"
    exit 1
fi

python scripts/validate_startup_env.py --env-file backend/.env || exit $?

if [ ! -d "backend/venv" ]; then
    echo "Installing dependencies for the first run..."
    cd backend
    python -m venv venv
    source venv/bin/activate || source venv/Scripts/activate
    pip install -r requirements.txt
    cd ..
fi

echo "Starting FastAPI server..."
cd backend
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null
uvicorn app.main:app --reload
