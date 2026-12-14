@echo off
setlocal

set "ROOT_DIR=%~dp0"
set "BACKEND_DIR=%ROOT_DIR%backend"
set "FRONTEND_DIR=%ROOT_DIR%frontend"
set "PYTHON_EXE=%BACKEND_DIR%\.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Backend virtual environment not found at: %PYTHON_EXE%
    echo Please create it and install dependencies from backend\requirements.txt first.
    pause
    exit /b 1
)

if not exist "%FRONTEND_DIR%\node_modules" (
    echo [ERROR] Frontend node_modules not found in: %FRONTEND_DIR%
    echo Please run "npm install" inside the frontend directory first.
    pause
    exit /b 1
)

echo ==================================================
echo   Starting METROFLOW Development Servers
echo ==================================================
echo   Backend API : http://127.0.0.1:8000
echo   Swagger UI  : http://127.0.0.1:8000/docs
echo   Frontend UI : http://localhost:5173
echo ==================================================

start "METROFLOW Backend" cmd /k "cd /d "%BACKEND_DIR%" && "%PYTHON_EXE%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
start "METROFLOW Frontend" cmd /k "cd /d "%FRONTEND_DIR%" && npm run dev"

echo Both servers are launching in separate windows.
echo Close those windows to stop the servers.
endlocal
