@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
    echo Python 3.10 or newer is required. Install it and retry.
    pause
    exit /b 1
)
echo.
echo NZQQ v108 - SOURCE-GUARDED UI PATCH
echo ---------------------------------
echo Works only with the audited TGame client files.
echo Close TGame.exe completely before applying/restoring.
echo Original UPKs will be backed up before any file changes.
echo This does NOT fix all Skills names, artwork or GFX layouts.
echo.
echo [1] Scan only (safe while game runs)
echo [2] Apply experimental fixed-size UI translations
echo [3] Restore the original UPKs from v108 backups
echo [4] Exit
echo.
set /p CHOICE=Choose 1, 2, 3, or 4: 
if "%CHOICE%"=="1" (
    python "%~dp0nzqq_apply_reviewed_ui_v108.py" --scan
) else if "%CHOICE%"=="2" (
    python "%~dp0nzqq_apply_reviewed_ui_v108.py" --apply
) else if "%CHOICE%"=="3" (
    python "%~dp0nzqq_apply_reviewed_ui_v108.py" --restore
) else (
    exit /b 0
)
echo.
echo Please read any ERROR or BLOCKED messages above.
pause
