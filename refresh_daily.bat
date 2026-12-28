@echo off
rem Daily update: fresh prices, retrain the prediction model, refresh the
rem momentum rules, rebuild the page.
cd /d "%~dp0"
".venv\Scripts\python.exe" -m src.predict --no-site
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m src.momentum
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m src.site
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m src.deploy_after_run
if errorlevel 1 exit /b 1
