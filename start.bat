@echo off
setlocal
cd /d "%~dp0"

echo.
echo ===== Gemini maintenance recommendations =====
if not exist .env (
    copy /y .env.example .env >nul
)

set "EXISTING_LLM_API_KEY="
for /f "tokens=1,* delims==" %%A in ('findstr /b "LLM_API_KEY=" .env 2^>nul') do (
    set "EXISTING_LLM_API_KEY=%%B"
)

set "LLM_API_KEY="
if defined EXISTING_LLM_API_KEY (
    echo A Gemini API key is already stored locally in .env.
)
set /p "LLM_API_KEY=Enter Gemini API key (press Enter to keep/use template fallback): "

if defined LLM_API_KEY (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$p='.env'; $key=$env:LLM_API_KEY; $lines=@(); $found=$false; foreach($line in Get-Content -LiteralPath $p){ if($line -match '^LLM_API_KEY='){ $lines += 'LLM_API_KEY=' + $key; $found=$true } else { $lines += $line } }; if(-not $found){ $lines += 'LLM_API_KEY=' + $key }; Set-Content -LiteralPath $p -Value $lines -Encoding ascii"
    if errorlevel 1 goto :error
    echo Gemini API key saved locally in .env.
) else (
    if defined EXISTING_LLM_API_KEY (
        set "LLM_API_KEY=%EXISTING_LLM_API_KEY%"
        echo Using the Gemini API key stored locally in .env.
    ) else (
        echo No API key entered. Template maintenance recommendations will be used.
    )
)

echo.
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
echo ===== Step 3: Preparing demo database =====
if not exist asset_health.db (
    venv\Scripts\alembic.exe upgrade head
    if errorlevel 1 goto :error
    venv\Scripts\python.exe scripts\seed.py
    if errorlevel 1 goto :error
)

echo.
echo ===== Step 4: Starting backend and frontend =====
if exist app\main.py (
    start "AI Asset Health API" cmd /k "cd /d ""%~dp0"" && call venv\Scripts\activate.bat && venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000"
) else (
    echo Backend files are missing.
    goto :error
)

if exist frontend\package.json (
    if not exist frontend\node_modules (
        echo Installing frontend dependencies...
        cd /d "%~dp0\frontend"
        call npm install
        if errorlevel 1 goto :error
    )
    cd /d "%~dp0"
    start "AI Asset Health Frontend" cmd /k "cd /d ""%~dp0\frontend"" && npm run dev"
)

echo.
echo Backend:  http://127.0.0.1:8000
echo API docs: http://127.0.0.1:8000/docs
echo Frontend: http://127.0.0.1:5173
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:5173"

pause
exit /b 0

:error
echo.
echo Something went wrong. Read the message above.
pause
exit /b 1
