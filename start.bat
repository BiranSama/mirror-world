@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
pushd "%SCRIPT_DIR%" >nul || (
    echo Error: unable to change to script directory
    exit /b 1
)

echo ==================================
echo Mirror World - 启动中...
echo ==================================

if not exist "backend" (
    echo Error: please run this script from the project root
    popd
    exit /b 1
)

if not exist "backend\.env" (
    echo Warning: backend\.env was not found
    echo Copy backend\.env.example and configure an API key
    popd
    exit /b 1
)

python scripts\validate_startup_env.py --env-file backend\.env
if errorlevel 1 (
    popd
    pause
    exit /b 1
)

if not exist "backend\venv" (
    echo Installing dependencies for the first run...
    cd backend
    python -m venv venv
    call venv\Scripts\activate
    pip install -r requirements.txt
    cd ..
)

echo Starting FastAPI server...
cd backend
call venv\Scripts\activate
uvicorn app.main:app --reload

popd
