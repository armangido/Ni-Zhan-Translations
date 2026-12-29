@echo off
rem Starts the game in English: gets new translations, installs them if there are any, then opens the launcher.
rem The "Ni Zhan" shortcuts run tools\start.py, which opens this file only when there is something to install.
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title Ni Zhan English
for %%I in ("%~dp0..\..") do set "GAME=%%~fI"
if not exist "%GAME%\TCLS\Client.exe" (
  echo This file only works in the _english folder that the game's Install.bat makes.
  echo Use install.bat or update.bat instead.
  pause
  exit /b 1
)
set PY="%~dp0..\python\python.exe"
tasklist /fi "imagename eq TGame.exe" 2>nul | find /i "TGame.exe" >nul && goto start
rem The brackets matter: Windows reads everything inside them before the file is replaced.
if not defined NZTR_UPDATED (
  set "NZTR_UPDATED=1"
  echo Checking for new translations. The game starts by itself after this.
  %PY% -X utf8 "%~dp0tools\self_update.py"
  "%~f0" %*
)
%PY% -X utf8 "%~dp0tools\player_install.py" install --game-dir "%GAME%\TGame" %*
if errorlevel 1 (
  echo.
  echo The English translation could not be updated ^(see above^). The game starts anyway in 15 seconds.
  if not defined NZTR_NO_START timeout /t 15 >nul
)
rem Once: installs from before 29 December 2026 had a separate "Ni Zhan English" shortcut and nothing in the Start menu
if not exist "%~dp0..\shortcuts-2.txt" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\shortcuts.ps1"
:start
if defined NZTR_NO_START exit /b 0
start "" /d "%GAME%\TCLS" "%GAME%\TCLS\Client.exe"
exit /b 0
