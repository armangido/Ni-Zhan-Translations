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
echo =========================================================
echo   NI ZHAN - APPLY ALL CURRENTLY READY UI FIXES IN ONE RUN
echo =========================================================
echo Installs v108 UI text plus v112 shorter Skills item names.
echo Existing v111 Armory tooltip patch is LEFT UNCHANGED.
echo.
echo [1] Read-only preflight scans
echo [2] Apply BOTH ready patches - EXIT TGame.exe first
echo [3] Restore BOTH ready patches - EXIT TGame.exe first
echo [4] Show status
echo [5] Exit
echo.
set /p CHOICE=Choose 1, 2, 3, 4 or 5:
if "%CHOICE%"=="1" (
    python "%~dp0nzqq_apply_ready_once_v113.py" --scan
) else if "%CHOICE%"=="2" (
    python "%~dp0nzqq_apply_ready_once_v113.py" --apply
) else if "%CHOICE%"=="3" (
    python "%~dp0nzqq_apply_ready_once_v113.py" --restore
) else if "%CHOICE%"=="4" (
    python "%~dp0nzqq_apply_ready_once_v113.py" --status
) else (
    exit /b 0
)
echo.
echo Review the final SUCCESS or ERROR status before launching the game.
echo.
pause
