@echo off
cd /d "%~dp0"
if exist "python\python.exe" (
  "python\python.exe" ac1_install_app.py
) else (
  py -3.12 ac1_install_app.py
)
echo.
pause
