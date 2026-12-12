@echo off
REM ===== Sedix Macro : cree SedixMacro.exe (double-clique ce fichier sur Windows) =====
REM Il faut Python 3.9+ installe UNE FOIS sur ce PC (python.org, coche "Add to PATH").
REM Apres la creation, l'exe tourne sur n'importe quel PC Windows SANS Python.
cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
  echo Python est introuvable. Installe-le depuis https://www.python.org/downloads/ ^(coche "Add python.exe to PATH"^).
  pause
  exit /b 1
)

echo [1/3] Installation des outils...
python -m pip install --upgrade pip
python -m pip install pynput pillow pyinstaller
if errorlevel 1 goto :fail

echo [2/3] Creation de l'application...
python -m PyInstaller --noconfirm --clean --onefile --windowed --name SedixMacro ^
  --icon assets\icon.ico ^
  --add-data "assets;assets" --add-data "macros;macros" ^
  --hidden-import PIL._tkinter_finder ^
  --hidden-import sedix_license ^
  --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 ^
  sedix_macro.py
if errorlevel 1 goto :fail

echo [3/3] Termine !
echo.
echo Ton application : %~dp0dist\SedixMacro.exe
echo Copie SedixMacro.exe ou tu veux : au 1er lancement il cree les dossiers macros\ et assets\ a cote de lui.
explorer dist
pause
exit /b 0

:fail
echo.
echo Une erreur est survenue : copie le message ci-dessus et envoie-le moi.
pause
exit /b 1
