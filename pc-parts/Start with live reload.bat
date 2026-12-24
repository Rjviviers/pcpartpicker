@echo off
cd /d "%~dp0ui"
where npm >nul 2>nul || (
  echo Node.js is needed for live reload. Get it from https://nodejs.org/
  pause
  exit /b
)
if not exist node_modules call npm install
call npm run dev -- --open
pause
