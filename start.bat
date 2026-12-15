@echo off
cd /d "%~dp0"

echo ===== Step 1: Virtual environment =====
if not exist venv\Scripts\activate.bat (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 goto :error
) else (
    echo Virtual environment already exists, skipping.
)

call venv\Scripts\activate.bat

echo.
echo ===== Step 2: Installing requirements =====
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto :error

echo.
echo ===== Step 3: Starting the app =====
if exist app\main.py (
    uvicorn app.main:app --reload --port 8000
) else (
    echo No backend found yet, so running the smoke test instead.
    python smoke_test.py
)

pause
exit /b 0

:error
echo.
echo Something went wrong. Read the message above.
pause
exit /b 1