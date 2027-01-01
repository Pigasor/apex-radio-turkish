@echo off
cd /d "%~dp0"
echo.
echo Lance Assetto Corsa et mets-toi en piste AVANT de continuer.
pause
if exist "python\python.exe" (
  "python\python.exe" ac1_diag_reglages.py
) else (
  py -3.12 ac1_diag_reglages.py
)
echo.
echo Le texte est aussi dans le fichier diagnostic_reglages_ac1.txt (dossier d Apex Radio). Copie-le et envoie-le moi.
pause
