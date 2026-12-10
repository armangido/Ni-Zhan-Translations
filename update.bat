@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
echo ==============================================
echo   Ni Zhan English translation - update
echo ==============================================
echo.
py -3.12 -c "import sys" >nul 2>&1
if errorlevel 1 (
  echo Python 3.12 was not found.
  echo Download it from https://www.python.org/downloads/release/python-3120/
  echo During setup tick "Add python.exe to PATH" and "py launcher", then run this file again.
  echo.
  pause
  exit /b 1
)
set "GAMEDIR="
if exist "D:\WeGameApps\逆战\TGame\Config" set "GAMEDIR=D:\WeGameApps\逆战\TGame"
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
where git >nul 2>&1
if errorlevel 1 goto nogit
if not exist "%~dp0.git" goto nogit
echo Getting the latest translations...
git -C "%~dp0." pull
if errorlevel 1 (
  echo Could not download the latest translations. Check your internet connection.
  set RC=1
  goto done
)
goto build
:nogit
echo Note: this folder is not a git checkout, so I cannot download updates.
echo If you want the newest translations, download the repo again and replace this folder first.
echo.
:build
rem Pillow draws the English loading screens; if it cannot be installed that part is skipped, the rest still works
py -3.12 -m pip install --disable-pip-version-check --user -q -r "%~dp0requirements.txt" >nul 2>&1
if errorlevel 1 echo Note: could not install Pillow, so the loading screens will be skipped.
py -3.12 -X utf8 "%~dp0tools\player_install.py" update --game-dir "%GAMEDIR%" %*
set RC=%ERRORLEVEL%
:done
echo.
pause
exit /b %RC%
