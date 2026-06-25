@echo off
title DocMind Automated Startup
color 0F

echo ==================================================
echo      _____             __  __ _           _ 
echo     ^|  __ \           ^|  \/  (_)         ^| ^|
echo     ^| ^|  ^| ^| ___   ___^| \  / ^|_ _ __   __^| ^|
echo     ^| ^|  ^| ^|/ _ \ / __^| ^|\/^| ^| ^| '_ \ / _` ^|
echo     ^| ^|__^| ^| (_) ^| (__^| ^|  ^| ^| ^| ^| ^| ^| (_^| ^|
echo     ^|_____/ \___/ \___^|_^|  ^|_^|_^|_^| ^|_^|\__,_^|
echo                                             
echo         Production-grade RAG System
echo ==================================================
echo.

:: 1. Check Python
echo [1/5] Checking Python installation...
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in your system PATH.
    echo Please install Python 3.11+ and try again.
    pause
    exit /b 1
)
for /f "tokens=2" %%I in ('python --version 2^>^&1') do set PY_VER=%%I
echo [SUCCESS] Found Python %PY_VER%
echo.

:: 2. Check Environment Configuration
echo [2/5] Checking environment configuration...
if not exist .env (
    echo [INFO] .env file not found. Copying from .env.example...
    copy .env.example .env >nul
)

:: Check if GROQ_API_KEY needs to be configured
findstr /C:"GROQ_API_KEY=your_groq_api_key_here" .env >nul
if %errorlevel% equ 0 (
    echo [WARNING] GROQ_API_KEY is not set in your .env file!
    echo Opening .env in Notepad. Please paste your Groq API key, save, and close Notepad.
    notepad .env
    echo.
    echo Please press any key once you have updated and saved the .env file...
    pause >nul
) else (
    echo [SUCCESS] Environment file configured.
)
echo.

:: 3. Setup Virtual Environment
echo [3/5] Checking Python virtual environment...
set INSTALL_REQS=0
if not exist .venv (
    echo [INFO] Creating virtual environment (.venv)...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [SUCCESS] Virtual environment created.
    set INSTALL_REQS=1
) else (
    echo [SUCCESS] Virtual environment (.venv) already exists.
)

:: Verify if key dependencies are actually installed in the existing venv
if "%INSTALL_REQS%"=="0" (
    .venv\Scripts\python.exe -c "import uvicorn, streamlit" >nul 2>nul
    if %errorlevel% neq 0 (
        echo [INFO] Required packages are missing in the virtual environment.
        set INSTALL_REQS=1
    ) else (
        echo [SUCCESS] Virtual environment has all required packages.
    )
)

if "%INSTALL_REQS%"=="1" (
    echo [INFO] Installing required packages from requirements.txt...
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
    echo [SUCCESS] All packages installed.
)
echo.

:: 4. Start Backend and Frontend
echo [4/5] Starting services...
echo [INFO] Starting FastAPI Backend on port 8000...
start "DocMind Backend" cmd /k "call .venv\Scripts\activate && uvicorn api.main:app --port 8000"

echo [INFO] Starting Streamlit Frontend on port 8501...
start "DocMind Frontend" cmd /k "call .venv\Scripts\activate && streamlit run app.py"
echo.

:: 5. Open Web Browser
echo [5/5] Launching applications in browser...
echo [INFO] Waiting 5 seconds for servers to initialize...
timeout /t 5 /nobreak >nul

echo [INFO] Opening Streamlit Chat UI (http://localhost:8501)...
start http://localhost:8501

echo [INFO] Opening FastAPI Docs (http://localhost:8000/docs)...
start http://localhost:8000/docs
echo.

echo ==================================================
echo  DocMind is running!
echo  To stop the servers, close the spawned command windows.
echo ==================================================
pause
