@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
 echo Python 3.10+ is required.
 pause
 exit /b 1
)
echo.
echo ======================================================
echo  NI ZHAN - ONE RUN v121 (v119 UI + v120 Skills label)
echo ======================================================
echo Already-installed v108, v111, v112 patches are preserved.
echo Install only after fully closing TGame.exe.
echo All source scans occur BEFORE any game file is modified.
echo.
echo [1] Read-only scan while game runs
echo [2] Apply BOTH prepared patches after exiting game
echo [3] Restore BOTH new patches after exiting game
echo [4] Status
echo [5] Exit
echo.
set /p CHOICE=Choose 1,2,3,4,5:
if "%CHOICE%"=="1" (
 python "%~dp0nzqq_apply_remaining_once_v121.py" --scan
) else if "%CHOICE%"=="2" (
 python "%~dp0nzqq_apply_remaining_once_v121.py" --apply
) else if "%CHOICE%"=="3" (
 python "%~dp0nzqq_apply_remaining_once_v121.py" --restore
) else if "%CHOICE%"=="4" (
 python "%~dp0nzqq_apply_remaining_once_v121.py" --status
) else (
 exit /b 0
)
echo.
echo Restore v121 before any v108 rollback.
echo Review all error messages before launching the game.
pause
