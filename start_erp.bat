@echo off
setlocal enabledelayedexpansion
title Vanguard AI ERP - Launcher

set "ROOT_DIR=%~dp0"
set "BACKEND_DIR=%ROOT_DIR%backend"
set "FRONTEND_DIR=%ROOT_DIR%frontend"

echo ============================================================
echo   Vanguard AI ERP - One-Click Local Launcher
echo ============================================================
echo.

:: 1. Ensure frontend/.env exists
if not exist "%FRONTEND_DIR%\.env" (
    echo [INFO] Creating default frontend\.env ...
    > "%FRONTEND_DIR%\.env" echo VITE_API_URL=http://localhost:8000
)

:: 2. Warn if backend/.env is missing
if not exist "%BACKEND_DIR%\.env" (
    echo [WARNING] backend\.env not found!
    echo           Live DB and OpenRouter AI queries require backend\.env.
    echo           You can still use Frontend Demo Mode ^(admin@vanguard.com / admin123^).
    echo.
)

:: 3. Setup Backend virtual environment if needed
set "BACKEND_OK=1"
set "PYTHON_EXE=python"

:: Prefer Python 3.12 or 3.13 if available (best ML compatibility)
:: Falls back to whatever python is on PATH (3.14/3.15)
set "REQUIREMENTS_FILE=requirements.txt"

if exist "C:\Python313\python.exe" (
    set "PYTHON_EXE=C:\Python313\python.exe"
    echo [INFO] Using Python 3.13 for best ML compatibility.
) else if exist "C:\Python312\python.exe" (
    set "PYTHON_EXE=C:\Python312\python.exe"
    echo [INFO] Using Python 3.12 for best ML compatibility.
) else (
    for /f "tokens=2 delims= " %%v in ('python --version 2^>^&1') do set "PY_VER=%%v"
    echo [INFO] Using system Python !PY_VER!.
    echo [WARNING] Python 3.14/3.15 detected. Using lite requirements ^(no torch/chromadb^).
    echo           NL-to-SQL and Image Search require Python 3.12/3.13 for full functionality.
    set "REQUIREMENTS_FILE=requirements-lite.txt"
)

:: If venv exists but uvicorn is missing (failed previous install), wipe and retry
if exist "%BACKEND_DIR%\venv\Scripts\python.exe" if not exist "%BACKEND_DIR%\venv\Scripts\uvicorn.exe" (
    echo [INFO] Previous backend install was incomplete. Cleaning up and retrying...
    rmdir /s /q "%BACKEND_DIR%\venv"
)

if not exist "%BACKEND_DIR%\venv\Scripts\python.exe" (
    echo [INFO] Setting up Python virtual environment in backend\venv ...
    pushd "%BACKEND_DIR%"
    "!PYTHON_EXE!" -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create Python virtual environment.
        set "BACKEND_OK=0"
    )
    popd
)

if "%BACKEND_OK%"=="1" if not exist "%BACKEND_DIR%\venv\Scripts\uvicorn.exe" (
    echo [INFO] Installing backend dependencies from !REQUIREMENTS_FILE! ^(first-run, may take a few minutes^)...
    pushd "%BACKEND_DIR%"
    "%BACKEND_DIR%\venv\Scripts\python.exe" -m pip install --upgrade pip
    "%BACKEND_DIR%\venv\Scripts\pip.exe" install -r "!REQUIREMENTS_FILE!"
    if errorlevel 1 (
        echo [ERROR] Failed to install backend dependencies.
        echo         Falling back to lite requirements...
        "%BACKEND_DIR%\venv\Scripts\pip.exe" install -r requirements-lite.txt
        if errorlevel 1 (
            echo [ERROR] Even lite install failed. Backend will be skipped.
            set "BACKEND_OK=0"
        )
    )
    popd
)

:: 4. Setup Frontend node_modules if needed
if not exist "%FRONTEND_DIR%\node_modules\vite\bin\vite.js" (
    echo [INFO] Installing frontend dependencies ...
    pushd "%FRONTEND_DIR%"
    call npm.cmd install
    if errorlevel 1 (
        echo [ERROR] Failed to install frontend dependencies. Ensure Node.js 20+ is installed.
        popd
        pause
        exit /b 1
    )
    popd
)

:: 5. Start Backend in a new window (if ready)
if "%BACKEND_OK%"=="1" (
    echo [START] Launching FastAPI Backend on http://localhost:8000 ...
    start "Vanguard ERP - Backend (Port 8000)" cmd /k "cd /d "%BACKEND_DIR%" && call venv\Scripts\activate.bat && uvicorn main:app --reload --port 8000"
) else (
    echo [SKIP] Backend skipped due to setup error. Starting Frontend only ^(Demo Mode^)...
)

:: 6. Start Frontend in a new window
echo [START] Launching Vite Frontend on http://localhost:5173 ...
start "Vanguard ERP - Frontend (Port 5173)" cmd /k "cd /d "%FRONTEND_DIR%" && npm.cmd run dev"

:: 7. Wait for Frontend port 5173 to listen before opening browser
echo [INFO] Waiting for Frontend server on port 5173...
set "FRONTEND_READY=0"
for /l %%i in (1,1,15) do (
    netstat -ano | findstr /r ":5173 .*LISTENING" >nul 2>&1
    if not errorlevel 1 (
        set "FRONTEND_READY=1"
        goto :open_browser
    )
    timeout /t 1 /nobreak >nul
)

:open_browser
if "%FRONTEND_READY%"=="1" (
    start "" "http://localhost:5173"
    echo.
    echo ============================================================
    echo   Launched!
    echo   - Frontend UI : http://localhost:5173
    echo   - Backend API : http://localhost:8000/docs
    echo   Close the opened terminal windows to stop the servers.
    echo ============================================================
) else (
    echo.
    echo [WARNING] Frontend did not start listening on port 5173 within 15 seconds.
    echo           Check the "Vanguard ERP - Frontend (Port 5173)" window for errors.
)
echo.
pause
