@echo off
echo Starting Trading Simulator Backend...
set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo Virtual environment not found. Run "uv sync" in the backend directory first.
    exit /b 1
)

for /f "tokens=5" %%P in ('netstat -ano ^| findstr /R /C:":8000 .*LISTENING"') do (
    taskkill /PID %%P /F >nul 2>nul
)

for /f "tokens=2 delims== " %%P in ('wmic process where "name='python.exe' and commandline like '%%run_server.py%%'" get processid /value 2^>nul ^| find "="') do (
    taskkill /PID %%P /F >nul 2>nul
)

"%PYTHON%" "%~dp0run_server.py"
