@echo off
cd /d "%~dp0"
echo.
echo Assure-toi d etre DANS LA VOITURE (en piste) avant de continuer.
pause
if exist "python\python.exe" (
  "python\python.exe" ac1_diag.py
) else (
  py -3.12 ac1_diag.py
)
echo.
echo Le texte est aussi dans le fichier diagnostic_ac1.txt (dossier d Apex Radio). Copie-le et envoie-le moi.
pause
