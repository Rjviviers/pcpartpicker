@echo off
cd /d "%~dp0"
py -3 -c "" >nul 2>nul && (
  py -3 app.py
  goto end
)
python -c "" >nul 2>nul && (
  python app.py
  goto end
)
echo Python 3 is needed to run this app. Get it from https://www.python.org/downloads/
echo Then open this file again.
:end
pause
