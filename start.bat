@echo off
echo BIST Tracker baslatiliyor...

:: Backend — FastAPI
start "BIST Backend" cmd /k "cd /d %~dp0backend && uvicorn main:app --reload --port 8000"

:: Frontend — Vite dev server (2 saniye sonra ac)
timeout /t 2 /nobreak >nul
start "BIST Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

:: Tarayiciyi ac
timeout /t 4 /nobreak >nul
start http://localhost:5173

echo Servisler baslatildi.
echo Backend : http://localhost:8000
echo Frontend: http://localhost:5173
