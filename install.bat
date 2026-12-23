@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
echo ==============================================
echo   Ni Zhan English translation - install
echo ==============================================
echo.
rem Install.bat of the game puts this folder in <game>\_english\translation with its own Python next to it
set "PY=py -3.12"
if exist "%~dp0..\python\python.exe" set PY="%~dp0..\python\python.exe"
%PY% -c "import sys" >nul 2>&1
if errorlevel 1 (
  echo Python 3.12 was not found.
  echo Download it from https://www.python.org/downloads/release/python-3120/
  echo During setup tick "Add python.exe to PATH" and "py launcher", then run this file again.
  echo.
  pause
  exit /b 1
)
rem Get the newest translations first, then start this file again, because the update may have replaced it.
rem The brackets matter: Windows reads everything inside them before the file is replaced.
if not defined NZTR_UPDATED (
  set "NZTR_UPDATED=1"
  %PY% -X utf8 "%~dp0tools\self_update.py"
  "%~f0" %*
)
set "GAMEDIR="
if exist "%~dp0..\python\python.exe" if exist "%~dp0..\..\TGame\Config" set "GAMEDIR=%~dp0..\..\TGame"
if not defined GAMEDIR if exist "D:\WeGameApps\逆战\TGame\Config" set "GAMEDIR=D:\WeGameApps\逆战\TGame"
if not defined GAMEDIR if exist "C:\WeGameApps\逆战\TGame\Config" set "GAMEDIR=C:\WeGameApps\逆战\TGame"
if not defined GAMEDIR if exist "E:\WeGameApps\逆战\TGame\Config" set "GAMEDIR=E:\WeGameApps\逆战\TGame"
if not defined GAMEDIR if exist "%~dp0game-dir.txt" set /p GAMEDIR=<"%~dp0game-dir.txt"
if not defined GAMEDIR goto ask
if not exist "%GAMEDIR%\Config" goto ask
goto run
:ask
echo Could not find the game automatically.
echo Type or paste the full path of the TGame folder
echo (example: D:\WeGameApps\逆战\TGame)
set /p GAMEDIR=TGame folder: 
set "GAMEDIR=%GAMEDIR:"=%"
if not exist "%GAMEDIR%\Config" (
  echo That folder does not look like TGame ^(no Config folder inside^).
  pause
  exit /b 1
)
:run
echo Game folder: %GAMEDIR%
echo.
rem Pillow draws the English loading screens; if it cannot be installed that part is skipped, the rest still works
%PY% -c "import PIL" >nul 2>&1 || %PY% -m pip install --disable-pip-version-check --user -q -r "%~dp0requirements.txt" >nul 2>&1
if errorlevel 1 echo Note: could not install Pillow, so the loading screens will be skipped.
%PY% -X utf8 "%~dp0tools\player_install.py" install --game-dir "%GAMEDIR%" %*
set RC=%ERRORLEVEL%
echo.
pause
exit /b %RC%
