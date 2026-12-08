@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv || goto failed
.venv\Scripts\python -m pip install -r requirements-dev.txt || goto failed
.venv\Scripts\python -m scripts.seed_demo || goto failed
.venv\Scripts\python -m streamlit run app.py
goto end
:failed
echo.
echo Setup failed. Check that Python 3.10 or newer is installed and the internet is on.
:end
pause
