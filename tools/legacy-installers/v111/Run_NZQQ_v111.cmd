@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Python 3.10+ is required. Install Python and retry.
  pause
  exit /b 1
)
echo.
echo NZQQ v111 - EXPERIMENTAL ARMORY STAT LABELS
echo ------------------------------------------------
echo Tests only two candidate label tables in TGameGfxUI.u.
echo Replaces Chinese labels with PW FR AC MB ST AM.
echo This may not affect the active on-screen weapon tooltip.
echo Source hash checks, original backup, and rollback included.
echo.
echo IMPORTANT: Exit Ni Zhan / TGame.exe for Apply and Restore.
echo Do not delete the NZQQ_v111_Backups folder.
echo v108 is separate: it targets different UI package files.
echo.
echo [1] Scan (READ ONLY, works while the game runs)
echo [2] Apply experimental stat-label patch (game must be closed)
echo [3] Restore original TGameGfxUI.u (game must be closed)
echo [4] Exit
echo.
set /p ACTION=Enter 1, 2, 3, or 4: 
if "%ACTION%"=="1" (
  python "%~dp0nzqq_armory_stat_labels_v111.py" --scan
) else if "%ACTION%"=="2" (
  python "%~dp0nzqq_armory_stat_labels_v111.py" --apply
) else if "%ACTION%"=="3" (
  python "%~dp0nzqq_armory_stat_labels_v111.py" --restore
) else (
  exit /b 0
)
echo.
echo Review any BLOCKED or ERROR messages above.
pause
